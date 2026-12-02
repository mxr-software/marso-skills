"""Check and set up Blender for Marso: the Marso add-on, the Blender MCP add-on and server, and their settings.

Run it with Blender's own Python, from a shell, while no Blender window is open:

    blender --background --python setup_blender.py -- check
    blender --background --python setup_blender.py -- apply [--cache DIR] [--downloads DIR] [--server-dir DIR]
                                                            [--marso-zip FILE] [--mcp-zip FILE]
    blender --background --python setup_blender.py -- verify
    blender --python setup_blender.py -- open-prefs

`check` changes nothing. `apply` installs what is missing and sets what is unset, then saves the preferences.
`verify` adds one read of the account's credit balance, which spends nothing. `open-prefs` (without
`--background`) starts Blender with its Preferences open at the Marso add-on, ready for the API key.

Every mode except `open-prefs` prints one line starting `SETUP_JSON ` followed by a JSON report. The API key
is never printed: the report says only whether one is stored and, after `verify`, whether Marso accepted it.
"""
from __future__ import annotations

import json
import os
import pathlib
import platform
import shutil
import subprocess
import sys
import tempfile
import urllib.request

MARSO_REPOSITORY = "https://marso.app/plugins/blender/repo/index.json"
MARSO_REPOSITORY_ID = "marso_app"
MCP_RELEASES = "https://projects.blender.org/api/v1/repos/lab/blender_mcp/releases?limit=1&pre-release=false&draft=false"
MCP_GIT = "https://projects.blender.org/lab/blender_mcp.git"
MCP_SERVER_DIR = "blender_mcp"
MCP_PORT = 9876
CONTROL_SERVER_PORT = 9885
REPORT_PREFIX = "SETUP_JSON "
MODES = ("check", "apply", "verify", "open-prefs")


# ---------------------------------------------------------------------------
# Pure helpers: no Blender needed, so they are unit-tested on their own.
# ---------------------------------------------------------------------------

def parse_args(argv: list[str]) -> dict:
    """Read the arguments after Blender's `--`. Unknown or missing values raise ValueError."""
    if not argv or argv[0] not in MODES:
        raise ValueError(f"mode must be one of {', '.join(MODES)}")
    args = {"mode": argv[0], "cache": "", "downloads": "", "server_dir": "", "marso_zip": "", "mcp_zip": ""}
    flags = {"--cache": "cache", "--downloads": "downloads", "--server-dir": "server_dir",
             "--marso-zip": "marso_zip", "--mcp-zip": "mcp_zip"}
    rest = argv[1:]
    while rest:
        flag = rest.pop(0)
        if flag not in flags:
            raise ValueError(f"unknown option {flag}")
        if not rest or rest[0].startswith("--"):
            raise ValueError(f"{flag} needs a value")
        args[flags[flag]] = rest.pop(0)
    return args


def documents_dir(system: str, home: str, env: dict) -> str:
    """The user's Documents folder, or their home folder when there is none."""
    if system == "Windows":
        profile = env.get("USERPROFILE") or home
        return str(pathlib.PureWindowsPath(profile, "Documents"))
    documents = pathlib.PurePosixPath(home, "Documents")
    return str(documents)


def default_folders(system: str, home: str, env: dict) -> tuple[str, str]:
    """Where new Cache and Downloads folders go: Documents/Marso/Cache and Documents/Marso/Downloads."""
    base = documents_dir(system, home, env)
    join = pathlib.PureWindowsPath if system == "Windows" else pathlib.PurePosixPath
    return str(join(base, "Marso", "Cache")), str(join(base, "Marso", "Downloads"))


def choose_folder(current: str, requested: str, default: str) -> tuple[str, str]:
    """Keep a folder the user already set. Returns (folder, where it came from)."""
    if current.strip():
        return current, "kept"
    if requested.strip():
        return requested, "requested"
    return default, "default"


def setting_source(stored: str, environment: str) -> tuple[str, str]:
    """The value the add-on uses and where it comes from: preferences, then the environment, else none."""
    if stored.strip():
        return stored, "preferences"
    if environment.strip():
        return environment, "environment"
    return "", "none"


def missing_steps(report: dict) -> list[str]:
    """What is still not set up, in the order the skill finishes it."""
    missing = []
    marso, mcp, server = report["marso"], report["mcp"], report["mcp_server"]
    if not report["online_access"]:
        missing.append("online_access")
    if not marso["enabled"]:
        missing.append("marso_addon")
    else:
        if not (marso["cache_dir"] and marso["downloads_dir"] and marso.get("folders_exist", True)):
            missing.append("folders")
        if not (marso["agent_connection"] and marso["control_server"] and marso["start_with_blender"]):
            missing.append("connection_switches")
        if not marso["api_key_set"]:
            missing.append("api_key")
    if not mcp["enabled"]:
        missing.append("mcp_addon")
    elif not mcp["auto_start"]:
        missing.append("mcp_auto_start")
    if not server["present"]:
        missing.append("mcp_server")
    if not server["uv"]:
        missing.append("uv")
    return missing


def server_command(server_dir: str) -> list[str]:
    """The command a host runs to start the Blender MCP server, as Blender Lab documents it."""
    return ["uv", "--directory", str(pathlib.Path(server_dir, "mcp")), "run", "blender-mcp"]


def emit(report: dict) -> None:
    print(REPORT_PREFIX + json.dumps(report, sort_keys=True), flush=True)


# ---------------------------------------------------------------------------
# Blender side.
# ---------------------------------------------------------------------------

def _manifest(module) -> dict:
    """The extension manifest beside an add-on module, or {} when it has none."""
    try:
        import tomllib
        folder = pathlib.Path(module.__file__).parent
        with open(folder / "blender_manifest.toml", "rb") as handle:
            return tomllib.load(handle)
    except (OSError, ValueError, AttributeError, TypeError):
        return {}


def _find_addons() -> dict:
    """Installed copies of the Marso and Blender MCP add-ons, by module name, with their manifests."""
    import addon_utils
    found = {"marso": [], "mcp": []}
    for module in addon_utils.modules(refresh=True):
        manifest = _manifest(module)
        maintainer = str(manifest.get("maintainer", ""))
        if manifest.get("id") == "marso" and "M-XR" in maintainer:
            found["marso"].append((module.__name__, manifest))
        elif not manifest and module.__name__.split(".")[-1] == "marso":
            found["marso"].append((module.__name__, {}))  # a copy without a readable manifest still counts
        elif manifest.get("id") == "mcp" and "Blender Lab" in maintainer:
            found["mcp"].append((module.__name__, manifest))
    return found


def _enabled(names: list[str]) -> str:
    import bpy
    for name in names:
        if name in bpy.context.preferences.addons:
            return name
    return ""


def _prefs(module_name: str):
    import bpy
    addon = bpy.context.preferences.addons.get(module_name)
    return addon.preferences if addon else None


def default_server_dir() -> str:
    return str(pathlib.Path.home() / MCP_SERVER_DIR)


def read_state(server_dir: str = "") -> dict:
    """Everything `check` reports. Reads preferences only; changes nothing."""
    import bpy
    found = _find_addons()
    marso_names = [name for name, _ in found["marso"]]
    mcp_names = [name for name, _ in found["mcp"]]
    marso_module, mcp_module = _enabled(marso_names), _enabled(mcp_names)
    versions = {name: str(manifest.get("version", "")) for name, manifest in found["marso"] + found["mcp"]}

    marso = {"installed": marso_names, "enabled": marso_module, "version": versions.get(marso_module, ""),
             "cache_dir": "", "downloads_dir": "", "folders_exist": False, "api_key_set": False,
             "agent_connection": False, "control_server": False, "start_with_blender": False,
             "control_server_port": CONTROL_SERVER_PORT, "control_server_token_set": False}
    prefs = _prefs(marso_module) if marso_module else None
    if prefs is not None:
        # The add-on falls back to MARSO_* environment variables for an empty setting; report what it uses.
        cache, cache_source = setting_source(str(prefs.cache_dir or ""), os.environ.get("MARSO_CACHE_DIR", ""))
        downloads, downloads_source = setting_source(str(prefs.downloads_dir or ""),
                                                     os.environ.get("MARSO_DOWNLOADS_DIR", ""))
        key_set, key_source = setting_source(str(prefs.api_key or ""), os.environ.get("MARSO_API_KEY", ""))
        marso.update({
            "cache_dir": cache, "downloads_dir": downloads,
            "cache_dir_source": cache_source, "downloads_dir_source": downloads_source,
            "folders_exist": bool(cache and downloads and os.path.isdir(bpy.path.abspath(cache))
                                  and os.path.isdir(bpy.path.abspath(downloads))),
            "api_key_set": bool(key_set), "api_key_source": key_source,
            "agent_connection": bool(prefs.relay_enabled),
            "control_server": bool(prefs.bridge_enabled),
            "start_with_blender": bool(prefs.bridge_autostart),
            "control_server_port": int(prefs.bridge_port),
            "control_server_token_set": bool(str(prefs.bridge_token or "").strip()),
        })

    mcp = {"installed": mcp_names, "enabled": mcp_module, "version": versions.get(mcp_module, ""),
           "auto_start": False, "port": MCP_PORT}
    mcp_prefs = _prefs(mcp_module) if mcp_module else None
    if mcp_prefs is not None:
        mcp.update({"auto_start": bool(mcp_prefs.use_autostart), "port": int(mcp_prefs.port)})

    folder = server_dir or default_server_dir()
    report = {
        "blender": bpy.app.version_string,
        "blender_path": bpy.app.binary_path,
        "online_access": bool(bpy.context.preferences.system.use_online_access),
        "marso": marso,
        "mcp": mcp,
        "mcp_server": {"dir": folder, "present": os.path.isfile(os.path.join(folder, "mcp", "pyproject.toml")),
                       "uv": shutil.which("uv") or "", "command": server_command(folder)},
        "problems": [],
    }
    if len(marso_names) > 1:
        report["problems"].append(f"more than one Marso add-on is installed: {', '.join(marso_names)}")
    if len(mcp_names) > 1:
        report["problems"].append(f"more than one Blender MCP add-on is installed: {', '.join(mcp_names)}")
    if bpy.app.version < (5, 2, 0):
        report["problems"].append("Blender 5.2 or later is needed")
    report["missing"] = missing_steps(report)
    report["ready"] = not report["missing"] and not report["problems"]
    return report


def _blender_command(*args: str) -> subprocess.CompletedProcess:
    """Run Blender's own extension command line with the same user profile as this run."""
    import bpy
    return subprocess.run([bpy.app.binary_path, "--online-mode", "--command", "extension", *args],
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)


def _last_line(result: subprocess.CompletedProcess) -> str:
    lines = [line for line in (result.stdout + result.stderr).splitlines() if line.strip()]
    return lines[-1] if lines else f"exit {result.returncode}"


def _marso_repository() -> str:
    """The id of a repository already pointing at the Marso URL, or "" when none does."""
    import bpy
    for repo in bpy.context.preferences.extensions.repos:
        if repo.use_remote_url and repo.remote_url.rstrip("/") == MARSO_REPOSITORY:
            return repo.module
    return ""


def install_marso(zip_path: str, actions: list, problems: list) -> None:
    """Add Marso's extension repository and install from it, or install a given ZIP."""
    if zip_path:
        result = _blender_command("install-file", "--repo", "user_default", "--enable", zip_path)
        step = f"installed the Marso add-on from {zip_path}"
    else:
        repo_id = _marso_repository()
        if not repo_id:
            repo_id = MARSO_REPOSITORY_ID
            added = _blender_command("repo-add", "--name", "marso.app", "--url", MARSO_REPOSITORY, repo_id)
            if added.returncode != 0:
                problems.append(f"could not add the Marso repository: {_last_line(added)}")
                return
            actions.append(f"added the extension repository {MARSO_REPOSITORY}")
        result = _blender_command("install", "marso", "--sync", "--enable")
        step = "installed the Marso add-on from its repository"
    if result.returncode == 0:
        actions.append(step)
    else:
        problems.append(f"could not install the Marso add-on: {_last_line(result)}")


def _download(url: str, folder: str) -> str:
    target = os.path.join(folder, url.rsplit("/", 1)[-1])
    request = urllib.request.Request(url, headers={"User-Agent": "marso-blender-setup"})
    with urllib.request.urlopen(request, timeout=120) as response, open(target, "wb") as handle:
        shutil.copyfileobj(response, handle)
    return target


def latest_mcp_release() -> tuple[str, str]:
    """The newest Blender MCP release tag and its add-on ZIP URL."""
    request = urllib.request.Request(MCP_RELEASES, headers={"User-Agent": "marso-blender-setup"})
    with urllib.request.urlopen(request, timeout=60) as response:
        release = json.load(response)[0]
    zips = [asset["browser_download_url"] for asset in release.get("assets", [])
            if asset.get("name", "").startswith("mcp-") and asset.get("name", "").endswith(".zip")]
    if not zips:
        raise ValueError(f"release {release.get('tag_name')} has no add-on ZIP")
    return str(release["tag_name"]), zips[0]


def install_mcp_addon(zip_path: str, release: tuple[str, str] | None, work: str, actions: list,
                      problems: list) -> None:
    """Install and enable Blender Lab's MCP add-on from its release ZIP."""
    try:
        source = zip_path or _download(release[1], work)
    except (OSError, ValueError, TypeError) as error:
        problems.append(f"could not download the Blender MCP add-on: {error}")
        return
    result = _blender_command("install-file", "--repo", "user_default", "--enable", source)
    if result.returncode == 0:
        actions.append(f"installed the Blender MCP add-on from {zip_path or release[1]}")
    else:
        problems.append(f"could not install the Blender MCP add-on: {_last_line(result)}")


def install_mcp_server(server_dir: str, release: tuple[str, str] | None, actions: list, problems: list) -> None:
    """Clone Blender Lab's MCP server, at the release tag, into `server_dir`, as Blender Lab documents."""
    if os.path.isfile(server_dir) or (os.path.isdir(server_dir) and os.listdir(server_dir)):
        problems.append(f"{server_dir} exists but holds no Blender MCP server; choose another --server-dir")
        return
    if release is None:
        problems.append("could not read the Blender MCP release, so its server was not downloaded")
        return
    git = shutil.which("git")
    if not git:
        problems.append("git is not installed, so the Blender MCP server was not downloaded")
        return
    result = subprocess.run([git, "clone", "--quiet", "--depth", "1", "--branch", release[0], MCP_GIT, server_dir],
                            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
    if result.returncode != 0:
        problems.append(f"could not download the Blender MCP server: {_last_line(result)}")
        return
    actions.append(f"downloaded the Blender MCP server {release[0]} to {server_dir}")


def configure(args: dict) -> tuple[list, list]:
    """Set what is unset in this Blender's preferences and save them. Runs in a fresh Blender process."""
    import bpy
    actions, problems = [], []
    preferences = bpy.context.preferences

    found = _find_addons()
    for kind in ("marso", "mcp"):
        names = [name for name, _ in found[kind]]
        if names and not _enabled(names):
            if len(names) == 1:
                bpy.ops.preferences.addon_enable(module=names[0])
                actions.append(f"enabled {names[0]}")
            else:
                problems.append(f"several {kind} add-ons are installed and none is enabled; enable one in "
                                "Preferences > Add-ons")

    marso = _prefs(_enabled([name for name, _ in found["marso"]]))
    if marso is not None:
        default_cache, default_downloads = default_folders(platform.system(), str(pathlib.Path.home()),
                                                           dict(os.environ))
        for prop, requested, default, variable in (
                ("cache_dir", args["cache"], default_cache, "MARSO_CACHE_DIR"),
                ("downloads_dir", args["downloads"], default_downloads, "MARSO_DOWNLOADS_DIR")):
            current, _source = setting_source(str(getattr(marso, prop) or ""), os.environ.get(variable, ""))
            folder, origin = choose_folder(current, requested, default)
            if origin == "kept" and requested.strip() and os.path.normpath(requested) != os.path.normpath(current):
                problems.append(f"kept {prop} {current}; it replaces a folder already set only after the user "
                                "confirms, by setting it in the add-on's preferences")
            if origin != "kept":
                os.makedirs(folder, exist_ok=True)
                setattr(marso, prop, folder)
                actions.append(f"set {prop} to {folder} ({origin})")
        for prop, label in (("relay_enabled", "Connect to Marso Agents"),
                            ("bridge_enabled", "Allow Control Server"),
                            ("bridge_autostart", "Start With Blender")):
            if not getattr(marso, prop):
                setattr(marso, prop, True)  # this run is offline, so Connect to Marso Agents cannot connect here
                actions.append(f"turned on {label}")

    mcp = _prefs(_enabled([name for name, _ in found["mcp"]]))
    if mcp is not None and not mcp.use_autostart:
        mcp.use_autostart = True
        actions.append("turned on the Blender MCP add-on's Auto Start")

    bpy.ops.wm.save_userpref()
    return actions, problems


def turn_on_online_access() -> tuple[list, list]:
    """Turn on Allow Online Access and save. Runs in its own Blender, after the offline settings run."""
    import bpy
    if bpy.context.preferences.system.use_online_access:
        return [], []
    bpy.context.preferences.system.use_online_access = True
    bpy.ops.wm.save_userpref()
    return ["turned on Allow Online Access"], []


def run_apply(args: dict) -> dict:
    """Install what is missing (each install in its own Blender process), then configure in a fresh one."""
    import bpy
    state = read_state(args["server_dir"])
    actions, problems = [], list(state["problems"])
    if problems:
        return {**state, "actions": actions, "problems": problems}
    server_dir = state["mcp_server"]["dir"]
    with tempfile.TemporaryDirectory() as work:
        if not state["marso"]["installed"]:
            install_marso(args["marso_zip"], actions, problems)
        release = None
        if not state["mcp"]["installed"] or not state["mcp_server"]["present"]:
            try:
                release = latest_mcp_release()
            except (OSError, ValueError, KeyError, IndexError) as error:
                if not args["mcp_zip"]:
                    problems.append(f"could not read the Blender MCP releases: {error}")
        if not state["mcp"]["installed"] and (args["mcp_zip"] or release):
            install_mcp_addon(args["mcp_zip"], release, work, actions, problems)
        if not state["mcp_server"]["present"]:
            if state["mcp"]["installed"] and state["mcp"]["version"]:
                release = (f"v{state['mcp']['version']}", "")  # the server matches the add-on already there
            install_mcp_server(server_dir, release, actions, problems)

    # This process loaded the preferences before the installs, so fresh Blenders set and save them, in two runs.
    # The first is offline: turning on Connect to Marso Agents would otherwise connect out from this short run
    # and replace the account's connected Blender. Offline mode locks Allow Online Access, so a second run turns
    # it on; a background run never fires the add-on's start-up connection.
    script = os.path.abspath(__file__)
    child = subprocess.run([bpy.app.binary_path, "--background", "--offline-mode", "--python", script, "--",
                            "configure-json", json.dumps(args)], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=600)
    online = subprocess.run([bpy.app.binary_path, "--background", "--python", script, "--", "online-json",
                             json.dumps(args)], capture_output=True, text=True, encoding="utf-8", errors="replace",
                            timeout=600)
    result = _report_from(online.stdout)
    settings = _report_from(child.stdout)
    if settings is None:
        problems.append(f"could not save the settings: {_last_line(child)}")
    else:
        actions += settings.get("actions", [])
        problems += [p for p in settings.get("problems", []) if p not in problems]
    if result is None:
        problems.append(f"could not turn on Allow Online Access: {_last_line(online)}")
        result = read_state(server_dir)
    actions += result.pop("actions", [])
    problems += [p for p in result.get("problems", []) if p not in problems]
    result.update({"actions": actions, "problems": problems})
    result["ready"] = not result["missing"] and not problems
    return result


def _report_from(output: str) -> dict | None:
    for line in output.splitlines():
        if line.startswith(REPORT_PREFIX):
            return json.loads(line[len(REPORT_PREFIX):])
    return None


def verify_key(report: dict) -> str:
    """One credit-balance read with the stored key: valid, refused, offline, unreachable, incompatible or no_key."""
    import importlib
    module = report["marso"]["enabled"]
    if not module or not report["marso"]["api_key_set"]:
        return "no_key"
    if not report["online_access"]:
        return "offline"
    try:
        preferences = importlib.import_module(f"{module}.preferences")
        account_api = importlib.import_module(f"{module}.core.account_api")
        http = importlib.import_module(f"{module}.core.http")
        settings = preferences.effective_preferences()
        account_api.fetch_credit_balance(settings.api_key, settings.api_endpoint)
    except ImportError:
        return "incompatible"
    except Exception as error:  # noqa: BLE001 - every failure is reported as a state, never with the key
        if isinstance(error, getattr(http, "MarsoPlanError", ())):
            return "valid"  # the key was accepted; the plan refused this read
        return "refused" if isinstance(error, getattr(http, "MarsoAuthError", ())) else "unreachable"
    return "valid"


def open_preferences() -> None:
    """In a Blender window, open Preferences at the Marso add-on once the window is ready."""
    import bpy

    def show():
        names = [name for name, _ in _find_addons()["marso"]]
        module = _enabled(names)
        if module:
            bpy.ops.preferences.addon_show(module=module)
        else:
            bpy.ops.screen.userpref_show(section="ADDONS")
        return None

    bpy.app.timers.register(show, first_interval=1.0)


def main(argv: list[str]) -> int:
    import bpy
    if argv[:1] in (["configure-json"], ["online-json"]):
        args = json.loads(argv[1])
        actions, problems = configure(args) if argv[0] == "configure-json" else turn_on_online_access()
        report = read_state(args["server_dir"])
        report.update({"actions": actions, "problems": report["problems"] + problems})
        emit(report)
        return 0
    try:
        args = parse_args(argv)
    except ValueError as error:
        emit({"error": str(error), "usage": __doc__.strip().splitlines()[2:7]})
        return 2
    if args["mode"] == "open-prefs":
        if bpy.app.background:
            emit({"error": "open-prefs needs a Blender window: run it without --background"})
            return 2
        open_preferences()
        return 0
    if not bpy.app.background:
        emit({"error": f"{args['mode']} runs in the background: add --background"})
        return 2
    if args["mode"] == "apply":
        report = run_apply(args)
    else:
        report = read_state(args["server_dir"])
        if args["mode"] == "verify":
            report["api_key"] = verify_key(report)
            if report["api_key"] != "valid":
                report["ready"] = False
    emit(report)
    return 0 if report.get("ready") else 1


def _blender_argv() -> list[str]:
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


if __name__ == "__main__":
    code = main(_blender_argv())
    try:
        import bpy
        if bpy.app.background:
            sys.exit(code)
    except ImportError:
        sys.exit(code)
