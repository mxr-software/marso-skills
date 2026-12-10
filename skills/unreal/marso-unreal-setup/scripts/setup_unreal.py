"""Check, install and connect the Marso Unreal plugin for one Unreal project.

Run it with any Python 3.9 or later. Unreal Engine ships one, so nothing else is needed:

    <engine>/Engine/Binaries/ThirdParty/Python3/Win64/python.exe setup_unreal.py engines
    ... setup_unreal.py check --project <project>
    ... setup_unreal.py latest [--project <project> | --engine 5.7]
    ... setup_unreal.py install --project <project> [--update] [--zip FILE]
    ... setup_unreal.py open --project <project>
    ... setup_unreal.py connect --project <project> --host claude-code [--scope user] [--name marso-unreal] [--replace]

`<project>` is a `.uproject` file or the folder that holds one. `--engine-root DIR` names the engine folder when
the project's engine is not found by itself.

The release page links either one build for one engine, or a bundle ZIP that holds one build ZIP for each engine.
The script opens a bundle and takes the build for the project's engine; `--zip` accepts either kind too. A
download is kept in the temporary folder until the next release, so the modes fetch it once.

`engines` needs no project: it lists the installed Unreal Engines and says whether the release page has a build
for one. Every other mode stops when no engine opens the project. `engines`, `check` and `latest` change nothing. `install` reads the release page, downloads the ZIP for the project's
engine and puts it in the project's `Plugins` folder; it replaces an installed copy only with `--update`, and
keeps the old copy under `Saved/Marso/plugin-backup`. `open` starts the Unreal editor on the project.
`connect` registers the plugin's MCP server with a host from the project's token file.

Every mode prints one line starting `SETUP_JSON ` followed by a JSON report. The MCP token is never printed.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import pathlib
import platform
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
import zipfile

RELEASE_PAGE = "https://marso.app/plugins/unreal"
# The page links either one build (`Marso_v<version>_Unreal_v<engine>.zip`) or a bundle
# (`Marso_v<version>_Unreal.zip`) that holds one build ZIP for each engine.
ZIP_NAME = re.compile(r"Marso_v(\d+(?:\.\d+)+)_Unreal(?:_v(\d+\.\d+))?\.zip", re.IGNORECASE)
BUILD_NAME = re.compile(r"Marso_v(\d+(?:\.\d+)+)_Unreal_v(\d+\.\d+)\.zip", re.IGNORECASE)
LINK = re.compile(r"""(?:href|src)\s*=\s*["']([^"']+)["']""", re.IGNORECASE)
DESCRIPTOR = "Marso.uplugin"
PLUGIN_FOLDER = "Marso"
SUPPORTED_PLATFORM = "Win64"
USER_STATE_INI = ("Saved", "Config", "WindowsEditor", "EditorPerProjectUserSettings.ini")
USER_STATE_SECTION = "[/Script/MarsoCore.MarsoProjectUserState]"
TOKEN_FILE = ("Saved", "Marso", "mcp_token.txt")
LAUNCHER_DAT = r"C:\ProgramData\Epic\UnrealEngineLauncher\LauncherInstalled.dat"
MAX_ZIP_BYTES = 1024 ** 3
DOWNLOAD_SECONDS = 15 * 60
ENGINE_PYTHON = ("Engine", "Binaries", "ThirdParty", "Python3", "Win64", "python.exe")
NO_ENGINE = "No Unreal Engine is installed on this computer"
REPORT_PREFIX = "SETUP_JSON "
USER_AGENT = "marso-skills-setup"
HOSTS = ("claude-code",)
WRONG_ENGINE = "The installed Marso Unreal plugin is built for Unreal Engine"


class SetupError(Exception):
    """A fault that stops the mode; its text goes into `problems`."""


# ---------------------------------------------------------------------------
# Pure helpers: no Unreal needed, so they are unit-tested on their own.
# ---------------------------------------------------------------------------

def version_key(text: str) -> tuple:
    """`0.1.25` -> (0, 1, 25). Parts that are not numbers count as 0."""
    return tuple(int(part) if part.isdigit() else 0 for part in str(text).split("."))


def minor(text: str) -> str:
    """`5.7.4` -> `5.7`."""
    parts = str(text).split(".")
    return ".".join(parts[:2]) if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit() else ""


def find_releases(page_html: str, page_url: str = RELEASE_PAGE) -> list[dict]:
    """Every plugin ZIP the release page links to, found by its file name and nothing else."""
    found, seen = [], set()
    for raw in LINK.findall(page_html):
        link = urllib.parse.urljoin(page_url, html.unescape(raw).strip())
        parts = urllib.parse.urlsplit(link)
        name = urllib.parse.unquote(parts.path.rsplit("/", 1)[-1])
        match = ZIP_NAME.fullmatch(name)
        if not match or parts.scheme != "https" or link in seen:
            continue
        seen.add(link)
        found.append({"version": match.group(1), "engine": match.group(2) or "", "bundle": not match.group(2),
                      "file": name, "url": link})
    return found


def release_engines(release: dict) -> list[str] | None:
    """The engines a release has a build for; None for a bundle that has not been opened yet."""
    if not release.get("bundle"):
        return [release["engine"]]
    return release.get("engines")


def choose_release(releases: list[dict], engine: str) -> dict | None:
    """The newest release with a build for this engine (`5.7`), or None. A bundle not yet opened may have one."""
    def fits(release: dict) -> bool:
        engines = release_engines(release)
        return engines is None or minor(engine) in engines

    found = [release for release in releases if fits(release)]
    # At the same version, a single build is a smaller download than a bundle.
    return max(found, key=lambda release: (version_key(release["version"]), not release.get("bundle"))) \
        if found else None


def offered_engines(releases: list[dict]) -> list[str]:
    """Every engine the page's releases have a build for, as far as is known."""
    return sorted({engine for release in releases for engine in (release_engines(release) or [])})


def bundle_builds(names: list[str]) -> list[dict]:
    """The build ZIPs inside a bundle, by their file names: [{version, engine, member}]."""
    builds = []
    for name in names:
        parts = pathlib.PurePosixPath(name.replace("\\", "/")).parts
        match = BUILD_NAME.fullmatch(parts[-1]) if parts else None
        if match and ".." not in parts and len(parts) <= 2 and not name.startswith(("/", "\\")) and ":" not in name:
            builds.append({"version": match.group(1), "engine": match.group(2), "member": name})
    return builds


def read_descriptor(text: str) -> dict:
    """Version, engine and platforms from the text of a `Marso.uplugin`."""
    data = json.loads(text)
    if not isinstance(data, dict) or not data.get("VersionName"):
        raise SetupError("the plugin descriptor has no VersionName")
    return {"version": str(data["VersionName"]), "engine": minor(str(data.get("EngineVersion", ""))),
            "platforms": list(data.get("SupportedTargetPlatforms") or [])}


def check_zip(archive: zipfile.ZipFile, engine: str, expect_version: str = "") -> dict:
    """Refuse a ZIP that is not one packaged Marso Unreal plugin for this engine. Returns its descriptor."""
    names = [info.filename for info in archive.infolist()]
    if not names:
        raise SetupError("the ZIP is empty")
    for name in names:
        parts = pathlib.PurePosixPath(name.replace("\\", "/")).parts
        if not parts or parts[0] != PLUGIN_FOLDER or ".." in parts or ":" in name or name.startswith(("/", "\\")):
            raise SetupError(f"the ZIP holds a path outside its {PLUGIN_FOLDER} folder: {name[:80]}")
    if f"{PLUGIN_FOLDER}/{DESCRIPTOR}" not in names:
        raise SetupError(f"the ZIP has no {PLUGIN_FOLDER}/{DESCRIPTOR}")
    if sum(info.file_size for info in archive.infolist()) > 4 * MAX_ZIP_BYTES:
        raise SetupError("the ZIP unpacks to more than 4 GB")
    descriptor = read_descriptor(archive.read(f"{PLUGIN_FOLDER}/{DESCRIPTOR}").decode("utf-8-sig"))
    if expect_version and descriptor["version"] != expect_version:
        raise SetupError(f"the ZIP holds version {descriptor['version']}, not the {expect_version} its name gives")
    if descriptor["engine"] != minor(engine):
        raise SetupError(f"the ZIP is built for Unreal Engine {descriptor['engine'] or 'unknown'}, "
                         f"and the project uses {minor(engine)}")
    binaries = f"{PLUGIN_FOLDER}/Binaries/{SUPPORTED_PLATFORM}/"
    if not any(name.startswith(binaries) and name.lower().endswith(".dll") for name in names):
        raise SetupError("the ZIP has no prebuilt Windows binaries")
    return descriptor


def launcher_engines(dat_text: str) -> list[dict]:
    """Engines the Epic Games launcher installed, from the text of its `LauncherInstalled.dat`."""
    try:
        entries = json.loads(dat_text).get("InstallationList", [])
    except (ValueError, AttributeError):
        return []
    found = []
    for entry in entries:
        match = re.fullmatch(r"UE_(\d+\.\d+)", str(entry.get("AppName", "")))
        if match and entry.get("InstallLocation"):
            found.append({"version": match.group(1), "path": str(pathlib.Path(entry["InstallLocation"]))})
    return found


def last_port(ini_text: str) -> int | None:
    """The port the plugin's MCP server last listened on, from the project's user settings. Reads that line only."""
    inside = False
    for line in ini_text.splitlines():
        line = line.strip()
        if line.startswith("["):
            inside = line == USER_STATE_SECTION
        elif inside and line.startswith("LastMcpPort="):
            value = line.split("=", 1)[1].strip()
            return int(value) if value.isdigit() and int(value) > 0 else None
    return None


def disabled_in_project(uproject: dict) -> bool:
    """True when the `.uproject` switches the plugin off by name."""
    return any(isinstance(entry, dict) and entry.get("Name") == PLUGIN_FOLDER and entry.get("Enabled") is False
               for entry in uproject.get("Plugins") or [])


def editor_state(command_lines: list[str] | None, uproject: pathlib.Path) -> dict:
    """Whether an Unreal editor is running, and whether one has this project open. None means unknown."""
    if command_lines is None:
        return {"running": None, "this_project": None}
    if not command_lines:
        return {"running": False, "this_project": False}
    name, full = uproject.name.lower(), str(uproject).lower().replace("/", "\\")
    # An editor may be started with the project's name alone.
    bare = re.compile(r"(?<![\w.\\-])" + re.escape(uproject.stem.lower()) + r"(?![\w\\-])")
    known = [line.lower().replace("/", "\\") for line in command_lines if line]
    if any(full in line or name in line or bare.search(line) for line in known):
        return {"running": True, "this_project": True}
    # A command line that cannot be read might be this project.
    return {"running": True, "this_project": False if len(known) == len(command_lines) else None}


def engine_problem(association: str, engines: list[dict]) -> str:
    """Why no engine opens the project, said so the user knows what to install."""
    have = ", ".join(sorted({minor(engine["version"]) for engine in engines}))
    if not engines:
        return (NO_ENGINE + ". Unreal Engine comes from the Epic Games Launcher, with the user's own account; "
                "install it, then run setup again. An engine in an unusual place can be named with --engine-root.")
    if re.fullmatch(r"\d+\.\d+", association or ""):
        return (f"This project is made for Unreal Engine {association}, and this computer has {have}. Install "
                f"Unreal Engine {association} from the Epic Games Launcher, or name its folder with --engine-root.")
    return (f"No installed Unreal Engine matches this project (engine association '{association or 'none'}'); this "
            f"computer has {have}. Name the project's engine folder with --engine-root.")


def engine_root_problem(association: str, version: str) -> str:
    """A problem when --engine-root names an engine of another version than the project asks for, else ''."""
    if re.fullmatch(r"\d+\.\d+", association or "") and version and minor(version) != association:
        return (f"--engine-root is Unreal Engine {minor(version)}, and this project is made for {association}. "
                "Opening it there would convert the project, so nothing is done.")
    return ""


def engines_summary(engines: list[dict], offered: list[str]) -> tuple[list[str], list[str]]:
    """(missing, problems) for the engines mode: is there an engine, and one the release page has a build for."""
    have = sorted({minor(engine["version"]) for engine in engines})
    if not engines:
        return ["unreal_engine"], [engine_problem("", engines)]
    if offered and not set(have) & set(offered):
        return ["unreal_engine"], [f"This computer has Unreal Engine {', '.join(have)}, and the Marso Unreal plugin "
                                   f"is built for {', '.join(offered)}. Install that version from the Epic Games "
                                   "Launcher, then run setup again."]
    return [], []


def redact(text: str, secret: str) -> str:
    return text.replace(secret, "<token>") if secret else text


# ---------------------------------------------------------------------------
# The computer: engines, the project, processes.
# ---------------------------------------------------------------------------

def engine_version(root: pathlib.Path) -> str:
    """`5.7.4` from an engine folder, or '' when it is not one."""
    try:
        data = json.loads((root / "Engine" / "Build" / "Build.version").read_text(encoding="utf-8-sig"))
        return f"{data['MajorVersion']}.{data['MinorVersion']}.{data.get('PatchVersion', 0)}"
    except (OSError, ValueError, KeyError):
        return ""


def engine_python(root: pathlib.Path) -> str:
    """The Python that ships inside an engine folder, or '' when it is not there."""
    python = root.joinpath(*ENGINE_PYTHON)
    return str(python) if python.is_file() else ""


def writable(folder: pathlib.Path) -> bool:
    """True when a file can be made in the folder (or in its nearest parent that exists)."""
    while not folder.exists() and folder.parent != folder:
        folder = folder.parent
    try:
        with tempfile.NamedTemporaryFile(dir=folder, prefix="marso_write_test_"):
            return True
    except OSError:
        return False


def installed_build(root: pathlib.Path) -> bool:
    """True for an engine Epic Games built and installed; false for one built from source."""
    return (root / "Engine" / "Build" / "InstalledBuild.txt").is_file()


def registry_engines() -> tuple[list[dict], dict]:
    """Launcher engines and source builds the Windows registry lists: ([{version, path}], {guid: path})."""
    installed, builds = [], {}
    try:
        import winreg
    except ImportError:
        return installed, builds
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\EpicGames\Unreal Engine") as key:
            for index in range(winreg.QueryInfoKey(key)[0]):
                name = winreg.EnumKey(key, index)
                try:
                    with winreg.OpenKey(key, name) as sub:
                        installed.append({"version": name, "path": str(winreg.QueryValueEx(sub, "InstalledDirectory")[0])})
                except OSError:
                    continue
    except OSError:
        pass
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Epic Games\Unreal Engine\Builds") as key:
            for index in range(winreg.QueryInfoKey(key)[1]):
                name, value, _ = winreg.EnumValue(key, index)
                builds[name.strip("{}").lower()] = str(value)
    except OSError:
        pass
    return installed, builds


def find_engines() -> tuple[list[dict], dict]:
    """Every engine found on this computer, each checked to be a real engine folder, and the source builds."""
    candidates = []
    try:
        candidates += launcher_engines(pathlib.Path(LAUNCHER_DAT).read_text(encoding="utf-8-sig"))
    except OSError:
        pass
    installed, builds = registry_engines()
    candidates += installed
    engines, seen = [], set()
    for candidate in candidates:
        root = pathlib.Path(candidate["path"])
        version = engine_version(root)
        key = str(root).lower()
        if version and key not in seen:
            seen.add(key)
            engines.append({"version": version, "path": str(root), "launcher": installed_build(root),
                            "python": engine_python(root)})
    return sorted(engines, key=lambda engine: version_key(engine["version"]), reverse=True), builds


def find_project(given: str) -> pathlib.Path:
    """The `.uproject` file named, or the one in the folder named."""
    if not given:
        raise SetupError("name the project with --project: a .uproject file or its folder")
    path = pathlib.Path(given).expanduser()
    if path.is_file() and path.suffix.lower() == ".uproject":
        return path.resolve()
    if path.is_dir():
        found = sorted(path.glob("*.uproject"))
        if len(found) == 1:
            return found[0].resolve()
        raise SetupError(f"{path} holds {len(found)} .uproject files; name the one to use")
    raise SetupError(f"no Unreal project at {path}")


def resolve_engine(association: str, project_dir: pathlib.Path, engines: list[dict], builds: dict,
                   engine_root: str = "") -> dict | None:
    """The engine a project opens in: a named folder, a launcher version, a registered source build, or a parent."""
    def described(root: pathlib.Path, launcher: bool) -> dict | None:
        version = engine_version(root)
        return {"version": version, "path": str(root), "launcher": installed_build(root)} if version else None

    if engine_root:
        return described(pathlib.Path(engine_root), False)
    association = (association or "").strip()
    if re.fullmatch(r"\d+\.\d+", association):
        return next((engine for engine in engines if minor(engine["version"]) == association), None)
    if association:
        path = builds.get(association.strip("{}").lower())
        return described(pathlib.Path(path), False) if path else None
    for parent in project_dir.parents:
        if (parent / "Engine" / "Build" / "Build.version").is_file():
            return described(parent, False)
    return None


def plugin_copies(project_dir: pathlib.Path, engine_dir: pathlib.Path | None) -> list[dict]:
    """Every installed copy of the plugin: in the project's Plugins folder and in the engine's."""
    copies = []

    def walk(root: pathlib.Path, where: str, depth: int) -> None:
        if not root.is_dir():
            return
        for folder, folders, files in os.walk(root):
            if DESCRIPTOR in files:
                path = pathlib.Path(folder)
                entry = {"where": where, "path": str(path), "version": "", "engine": ""}
                try:
                    entry.update(read_descriptor((path / DESCRIPTOR).read_text(encoding="utf-8-sig")))
                except (OSError, ValueError, SetupError):
                    entry["unreadable"] = True
                entry.pop("platforms", None)
                copies.append(entry)
                folders[:] = []
            elif len(pathlib.Path(folder).relative_to(root).parts) >= depth:
                folders[:] = []

    walk(project_dir / "Plugins", "project", 3)
    if engine_dir:
        walk(engine_dir / "Engine" / "Plugins", "engine", 2)
    return copies


def editor_command_lines() -> list[str] | None:
    """The command line of each running Unreal editor; None when this computer cannot say."""
    if platform.system() != "Windows":
        return None
    script = ("$p = @(Get-CimInstance Win32_Process -Filter \"Name='UnrealEditor.exe' OR "
              "Name='UnrealEditor-Cmd.exe'\" | "
              "ForEach-Object { [string]$_.CommandLine }); ConvertTo-Json -Compress -InputObject $p")
    try:
        done = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
                              capture_output=True, text=True, timeout=30)
        lines = json.loads(done.stdout.strip() or "[]")
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    if done.returncode != 0:
        return None
    return [str(line or "") for line in (lines if isinstance(lines, list) else [lines])]


def listening(port: int | None) -> bool:
    """True when something on this computer accepts a connection on the port. Sends nothing."""
    if not port:
        return False
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.5):
            return True
    except OSError:
        return False


# ---------------------------------------------------------------------------
# Modes.
# ---------------------------------------------------------------------------

def new_report(mode: str) -> dict:
    system = platform.system()
    return {"mode": mode, "system": {"os": system, "supported": system == "Windows"}, "missing": [], "actions": [],
            "problems": [], "notes": [], "ready": False}


def inspect(args: argparse.Namespace, report: dict) -> dict:
    """Fill the report with what is on disk. Changes nothing. Returns the working paths."""
    if not report["system"]["supported"]:
        report["problems"].append("The Marso Unreal plugin is built for Windows 64-bit only.")
    engines, builds = find_engines()
    report["engines"] = engines
    uproject = find_project(args.project)
    project_dir = uproject.parent
    try:
        project_json = json.loads(uproject.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        raise SetupError(f"{uproject.name} cannot be read: {error}") from error
    association = str(project_json.get("EngineAssociation", ""))
    engine = resolve_engine(association, project_dir, engines, builds, args.engine_root)
    if args.engine_root and engine is None:
        raise SetupError(f"--engine-root {args.engine_root} is not an Unreal Engine folder")
    mismatch = engine_root_problem(association, engine["version"]) if args.engine_root and engine else ""
    cpp = bool(project_json.get("Modules")) or (project_dir / "Source").is_dir()
    report["project"] = {"path": str(uproject), "engine_association": association, "engine": engine, "cpp": cpp,
                         "engine_mismatch": bool(mismatch),
                         "writable": writable(project_dir / "Plugins") and writable(project_dir / "Saved")}
    if not report["project"]["writable"]:
        report["problems"].append(f"The project folder {project_dir} cannot be written to. It may be read-only, "
                                  "locked by a syncing service, or protected by Windows Security's Controlled "
                                  "folder access (which guards Documents). The user allows this program there, "
                                  "fixes the folder's permissions or moves the project.")
    elif "onedrive" in str(project_dir).lower():
        report["notes"].append("This project is inside a OneDrive folder. Syncing can lock the plugin's files "
                               "while Unreal runs; pause syncing if an install or update is refused.")
    if cpp:
        report["notes"].append("This is a C++ project. Unreal builds the project's own code when it opens; if it "
                               "asks to rebuild Marso as well, answer no and read the faults reference.")
    if mismatch:
        report["problems"].append(mismatch)
    if engine is None:
        report["missing"].append("unreal_engine")
        report["problems"].append(engine_problem(association, engines))
    else:
        engine["python"] = engine_python(pathlib.Path(engine["path"]))
        editor = pathlib.Path(engine["path"]) / "Engine" / "Binaries" / SUPPORTED_PLATFORM / "UnrealEditor.exe"
        engine["editor"] = str(editor) if editor.is_file() else ""
        if not engine["launcher"]:
            report["notes"].append("This engine is built from source. The release ZIP holds binaries for the "
                                      "Epic Games launcher's engine, so Unreal may ask to rebuild the plugin.")

    copies = plugin_copies(project_dir, pathlib.Path(engine["path"]) if engine else None)
    chosen = next((copy for copy in copies if copy["where"] == "project"), copies[0] if copies else None)
    report["plugin"] = {"installed": bool(copies), "version": chosen["version"] if chosen else "",
                        "engine": chosen["engine"] if chosen else "", "path": chosen["path"] if chosen else "",
                        "copies": copies, "disabled_in_project": disabled_in_project(project_json)}
    if not copies:
        report["missing"].append("marso_plugin")
    if len(copies) > 1:
        report["problems"].append("Two copies of the Marso Unreal plugin are installed: "
                                  + "; ".join(copy["path"] for copy in copies) + ". Keep one.")
    report["plugin"]["wrong_engine"] = bool(chosen and engine and chosen["engine"]
                                            and chosen["engine"] != minor(engine["version"]))
    if report["plugin"]["wrong_engine"]:
        report["problems"].append(WRONG_ENGINE + f" {chosen['engine']}, and the project uses {minor(engine['version'])}.")
    if copies and report["plugin"]["disabled_in_project"]:
        report["missing"].append("plugin_enabled")

    report["editor"] = editor_state(editor_command_lines(), uproject)
    token_file = project_dir.joinpath(*TOKEN_FILE)
    try:
        port = last_port(project_dir.joinpath(*USER_STATE_INI).read_text(encoding="utf-8", errors="replace"))
    except OSError:
        port = None
    has_token = token_file.is_file() and token_file.stat().st_size > 0
    report["server"] = {"token_file": has_token, "port": port,
                        "listening": bool(report["editor"]["this_project"] is not False and listening(port))}
    if copies and not (has_token and report["server"]["listening"]):
        report["missing"].append("server")
    return {"uproject": uproject, "project_dir": project_dir, "engine": engine, "chosen": chosen,
            "token_file": token_file}


def open_https(url: str):
    """Open an https address; refuse one that redirects off https."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    response = urllib.request.urlopen(request, timeout=60)
    if urllib.parse.urlsplit(response.geturl()).scheme != "https":
        response.close()
        raise SetupError("the address redirects away from https")
    return response


def fetch(url: str, limit: int) -> bytes:
    with open_https(url) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise SetupError("the release page is larger than expected")
    return data


def download(url: str, dest: pathlib.Path, limit: int, seconds: int = DOWNLOAD_SECONDS) -> int:
    """Stream a file to disk, stopping past the size limit or the time limit. Returns its size in bytes."""
    size, deadline = 0, time.monotonic() + seconds
    with open_https(url) as response, open(dest, "wb") as out:
        declared = response.headers.get("Content-Length", "")
        if declared.isdigit() and int(declared) > limit:
            raise SetupError(f"{dest.name} is larger than expected")
        read = response.read1 if hasattr(response, "read1") else response.read  # read1 returns what has arrived, so the clock is checked
        while True:
            chunk = read(256 * 1024)
            if not chunk:
                if declared.isdigit() and size != int(declared):
                    raise ConnectionError(f"{dest.name} stopped at {size} of {declared} bytes")
                return size
            size += len(chunk)
            if size > limit:
                raise SetupError(f"{dest.name} is larger than expected")
            if time.monotonic() > deadline:
                raise SetupError(f"{dest.name} did not finish downloading in {seconds // 60} minutes")
            out.write(chunk)


def download_twice(url: str, dest: pathlib.Path, limit: int) -> int:
    """Download, trying once more after a network fault."""
    try:
        return download(url, dest, limit)
    except OSError:
        time.sleep(3)
        return download(url, dest, limit)


def download_cache() -> pathlib.Path:
    """Where a downloaded release is kept between modes, so `latest` and `install` fetch it once."""
    return pathlib.Path(tempfile.gettempdir()) / "marso_unreal_downloads"


def release_zip(release: dict) -> tuple[pathlib.Path, int, bool]:
    """The release's ZIP on disk, downloaded unless this exact link was fetched before.

    Returns (path, bytes, whether it was downloaded now).
    """
    cache = download_cache()
    folder = cache / hashlib.sha256(release["url"].encode("utf-8")).hexdigest()[:16]
    target = folder / release["file"]
    if target.is_file() and zipfile.is_zipfile(target):
        return target, target.stat().st_size, False
    if cache.is_dir():  # one release is kept; older ones go
        for old in cache.iterdir():
            shutil.rmtree(old, ignore_errors=True)
    folder.mkdir(parents=True, exist_ok=True)
    part = folder / (release["file"] + ".part")
    try:
        download_twice(release["url"], part, MAX_ZIP_BYTES)
    except OSError as error:
        raise SetupError(f"{release['file']} could not be downloaded after two tries ({type(error).__name__}); "
                         "check the network, or let the user download it from the release page and pass it "
                         "with --zip") from error
    os.replace(part, target)
    return target, target.stat().st_size, True


def open_bundle(release: dict) -> None:
    """For a bundle, download it and record which engines it holds a build for. A single build needs nothing."""
    if not release.get("bundle") or release.get("engines") is not None:
        return
    path, size, _fresh = release_zip(release)
    try:
        with zipfile.ZipFile(path) as archive:
            builds = bundle_builds(archive.namelist())
    except zipfile.BadZipFile as error:
        raise SetupError(f"{release['file']} is not a ZIP file") from error
    release["engines"] = sorted({build["engine"] for build in builds})
    release["builds"] = sorted(pathlib.PurePosixPath(build["member"]).name for build in builds)
    release["size_mb"] = round(size / 1024 ** 2, 1)


def plugin_zip_for(zip_path: pathlib.Path, engine: str, work: pathlib.Path) -> tuple[pathlib.Path, dict]:
    """The one-plugin ZIP to install: `zip_path` itself, or the build for this engine taken out of a bundle.

    Returns (path, {bundle, build, engines}). Raises when a bundle holds no build for the engine.
    """
    try:
        with zipfile.ZipFile(zip_path) as archive:
            names = archive.namelist()
            if f"{PLUGIN_FOLDER}/{DESCRIPTOR}" in names:
                return zip_path, {"bundle": False, "build": zip_path.name, "engines": []}
            builds = bundle_builds(names)
            if not builds:
                raise SetupError(f"{zip_path.name} holds neither a Marso Unreal plugin nor a build ZIP for an "
                                 "Unreal Engine version")
            engines = sorted({build["engine"] for build in builds})
            fits = [build for build in builds if build["engine"] == minor(engine)]
            if not fits:
                raise SetupError(f"{zip_path.name} holds builds for Unreal Engine {', '.join(engines)}, and none "
                                 f"for {minor(engine)}")
            build = max(fits, key=lambda item: version_key(item["version"]))
            info = archive.getinfo(build["member"])
            if info.file_size > MAX_ZIP_BYTES:
                raise SetupError(f"{build['member']} is larger than expected")
            target = work / pathlib.PurePosixPath(build["member"]).name
            with archive.open(info) as source, open(target, "wb") as out:
                shutil.copyfileobj(source, out)
            return target, {"bundle": True, "build": target.name, "engines": engines, "version": build["version"]}
    except zipfile.BadZipFile as error:
        raise SetupError(f"{zip_path.name} is not a ZIP file") from error


def read_page(page: str) -> list[dict]:
    if urllib.parse.urlsplit(page).scheme != "https":
        raise SetupError("the release page must be an https address")
    try:
        text = fetch(page, 4 * 1024 * 1024).decode("utf-8", errors="replace")
    except OSError as error:
        raise SetupError(f"the release page {page} could not be read: {error}") from error
    return find_releases(text, page)


def offered(page: str, engine: str) -> tuple[list[dict], dict | None]:
    """The page's releases and the one to install for this engine. Opens bundles to see what they hold."""
    releases = read_page(page)
    if not releases:
        raise SetupError(f"the release page {page} shows no plugin ZIP; give the user the page")
    # Newest first, and stop at the first release that has this engine's build: older bundles stay unopened.
    for release in sorted(releases, key=lambda item: version_key(item["version"]), reverse=True):
        open_bundle(release)
        if engine and minor(engine) in (release_engines(release) or []):
            break
    known = [release for release in releases if release_engines(release) is not None]
    return releases, choose_release(known, engine) if engine else None


def shown(release: dict | None, engine: str = "") -> dict | None:
    """A release as the report prints it: without its address, which changes with every release."""
    if not release:
        return None
    out = {key: value for key, value in release.items() if key != "url"}
    if release.get("bundle") and engine:
        out["build"] = next((name for name in release.get("builds", [])
                             if BUILD_NAME.fullmatch(name).group(2) == minor(engine)), "")
    return out


def mode_latest(args: argparse.Namespace, report: dict) -> None:
    engine = args.engine
    if not engine and args.project:
        engine = (inspect(args, report)["engine"] or {}).get("version", "")
        if not engine or report["project"]["engine_mismatch"]:
            return  # no engine opens the project as it is: the page cannot help yet
    report["page"] = args.page
    if not read_page(args.page):
        report["releases"], report["release"] = [], None
        report["problems"].append(f"The release page {args.page} shows no plugin ZIP.")
        return
    releases, release = offered(args.page, engine)
    report["releases"] = [shown(item) for item in releases]
    report["release"] = shown(release, engine)
    if engine and release is None:
        report["problems"].append(f"The release page offers no build for Unreal Engine {minor(engine)}; it offers "
                                  + (", ".join(offered_engines(releases)) or "none that could be read") + ".")
    installed = report.get("plugin", {}).get("version", "")
    if report["release"] and installed:
        report["update_available"] = version_key(report["release"]["version"]) > version_key(installed)


def stamp() -> str:
    return time.strftime("%Y%m%d-%H%M%S")


def mode_install(args: argparse.Namespace, report: dict) -> None:
    found = inspect(args, report)
    engine, chosen, project_dir = found["engine"], found["chosen"], found["project_dir"]
    # An update is the one fix for a copy built for another engine.
    replace_wrong = bool(args.update and report["plugin"]["wrong_engine"])
    if [problem for problem in report["problems"] if not (replace_wrong and problem.startswith(WRONG_ENGINE))]:
        return
    if report["editor"]["this_project"] is not False:
        report["problems"].append("Close the Unreal editor on this project first." if report["editor"]["this_project"]
                                  else "An Unreal editor is running and its project cannot be read. Close it first.")
        return
    if chosen and chosen["where"] == "engine":
        report["problems"].append(f"The Marso Unreal plugin is installed in the engine folder ({chosen['path']}). "
                                  "This script changes only a project's Plugins folder.")
        return
    if chosen and not args.update:
        report["notes"].append(f"Marso Unreal plugin {chosen['version']} is already installed; nothing changed. "
                               "Pass --update to replace it with a newer release.")
        return

    work = pathlib.Path(tempfile.mkdtemp(prefix="marso_unreal_"))
    staging = project_dir / "Saved" / "Marso" / f"plugin-staging-{stamp()}"
    try:
        expect = ""
        if args.zip:
            zip_path = pathlib.Path(args.zip).expanduser()
            if not zip_path.is_file():
                raise SetupError(f"no ZIP at {zip_path}")
            report["source"] = {"file": zip_path.name}
        else:
            releases, release = offered(args.page, engine["version"])
            if release is None:
                raise SetupError(f"the release page offers no build for Unreal Engine {minor(engine['version'])}; it "
                                 "offers " + (", ".join(offered_engines(releases)) or "none that could be read"))
            report["source"] = shown(release, engine["version"])
            if chosen and not replace_wrong and version_key(release["version"]) <= version_key(chosen["version"]):
                report["notes"].append(f"Marso Unreal plugin {chosen['version']} is installed and the release page "
                                       f"offers {release['version']}; nothing changed.")
                return
            expect = release["version"]
            zip_path, size, fresh = release_zip(release)
            report["source"]["size_mb"] = round(size / 1024 ** 2, 1)
            if fresh:
                report["actions"].append(f"Downloaded {release['file']} ({report['source']['size_mb']} MB) from "
                                         f"the link on {args.page}.")
            else:
                report["notes"].append(f"Used the copy of {release['file']} already downloaded from the link on "
                                       f"{args.page}.")
        # A bundle holds one build ZIP for each engine: take this engine's.
        zip_path, taken = plugin_zip_for(zip_path, engine["version"], work)
        if taken["bundle"]:
            report["source"].update({"bundle": True, "build": taken["build"], "engines": taken["engines"]})
            report["actions"].append(f"Took {taken['build']}, the build for Unreal Engine "
                                     f"{minor(engine['version'])}, out of the download.")
            if expect and taken["version"] != expect:
                raise SetupError(f"the download is named for version {expect} and holds a build named for "
                                 f"{taken['version']}")
            expect = taken["version"]
        try:
            with zipfile.ZipFile(zip_path) as archive:
                descriptor = check_zip(archive, engine["version"], expect)
                if chosen and not replace_wrong and version_key(descriptor["version"]) <= version_key(chosen["version"]):
                    report["notes"].append(f"Marso Unreal plugin {chosen['version']} is installed and the ZIP holds "
                                           f"{descriptor['version']}; nothing changed.")
                    return
                staging.mkdir(parents=True)
                archive.extractall(staging)
        except zipfile.BadZipFile as error:
            raise SetupError(f"{zip_path.name} is not a ZIP file") from error

        target = pathlib.Path(chosen["path"]) if chosen else project_dir / "Plugins" / PLUGIN_FOLDER
        backup = None
        if target.exists():
            if not chosen:
                raise SetupError(f"{target} exists and is not a Marso Unreal plugin; nothing changed")
            backup = project_dir / "Saved" / "Marso" / "plugin-backup" / f"Marso_v{chosen['version']}-{stamp()}"
            backup.parent.mkdir(parents=True, exist_ok=True)
            # A rename moves the whole folder or nothing: a file in use leaves the installed copy as it was.
            try:
                os.rename(target, backup)
            except OSError as error:
                raise SetupError(f"the installed copy is in use and could not be moved ({error.strerror}); close "
                                 "Unreal and anything else using it, then run again. Nothing changed") from error
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            os.rename(staging / PLUGIN_FOLDER, target)
        except OSError as error:
            if not backup:
                raise SetupError(f"the new copy could not be put in place ({error.strerror}); nothing changed") from error
            try:
                os.rename(backup, target)
            except OSError:
                raise SetupError(f"the new copy could not be put in place, and the old copy could not be put back. "
                                 f"The old copy is at {backup}; move it to {target} by hand") from error
            raise SetupError(f"the new copy could not be put in place ({error.strerror}); the old copy is back") from error
        report["actions"].append(f"Installed Marso Unreal plugin {descriptor['version']} at {target}.")
        if backup:
            report["actions"].append(f"Kept the old copy ({chosen['version']}) at {backup}.")
    finally:
        shutil.rmtree(work, ignore_errors=True)
        shutil.rmtree(staging, ignore_errors=True)
    # Read the result again from disk.
    after = new_report("install")
    inspect(args, after)
    for key in ("plugin", "server", "missing", "problems"):
        report[key] = after[key]


def mode_open(args: argparse.Namespace, report: dict) -> None:
    found = inspect(args, report)
    engine = found["engine"]
    if report["editor"]["this_project"]:
        report["notes"].append("The Unreal editor already has this project open.")
        return
    if report["editor"]["this_project"] is None:
        report["problems"].append("An Unreal editor is running and its project cannot be read; this project may "
                                  "already be open.")
        return
    if report["problems"]:
        return
    if not engine or not engine.get("editor"):
        report["problems"].append("No Unreal editor executable was found for this project.")
        return
    flags = 0
    if platform.system() == "Windows":
        flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
    subprocess.Popen([engine["editor"], str(found["uproject"])], creationflags=flags, close_fds=True,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    report["actions"].append(f"Started the Unreal editor on {found['uproject'].name}.")


def mode_connect(args: argparse.Namespace, report: dict) -> None:
    found = inspect(args, report)
    server = report["server"]
    report["host"] = {"name": args.name, "host": args.host, "scope": args.scope, "registered": False}
    if "unreal_engine" in report["missing"] or report["project"]["engine_mismatch"]:
        return
    if not server["token_file"] or not server["port"]:
        report["problems"].append("The project has no MCP token or port yet: open it in Unreal with the Marso Unreal "
                                  "plugin enabled, then run connect again.")
        return
    if not server["listening"]:
        report["problems"].append(f"Nothing answers on port {server['port']} for this project: open it in Unreal, "
                                  "wait until check shows server.listening true, then run connect again.")
        return
    token = found["token_file"].read_text(encoding="utf-8-sig").strip()
    url = f"http://127.0.0.1:{server['port']}/mcp"
    report["host"]["url"] = url
    claude = shutil.which("claude")
    if not claude:
        report["problems"].append("The `claude` command is not on the PATH; add the server by hand.")
        return

    def run(*arguments: str) -> subprocess.CompletedProcess:
        # A timeout's own message repeats the arguments, token included, so it is replaced.
        try:
            return subprocess.run([claude, *arguments], capture_output=True, text=True, timeout=120)
        except subprocess.TimeoutExpired:
            raise SetupError(f"`claude mcp {arguments[1]}` did not answer in two minutes") from None
        except OSError as error:
            raise SetupError(f"`claude mcp {arguments[1]}` could not be run ({type(error).__name__})") from None

    if run("mcp", "get", args.name).returncode == 0:
        if not args.replace:
            report["problems"].append(f"The host already has a server named {args.name}. Pass --replace to point it "
                                      "at this project.")
            return
        if run("mcp", "remove", args.name, "--scope", args.scope).returncode != 0:
            report["problems"].append(f"The host's {args.name} server is not in the {args.scope} scope, so it was "
                                      "not replaced. Run connect with the scope it is in, or another --name.")
            return
        report["actions"].append(f"Removed the host's old {args.name} entry.")
    # The output may repeat the header, so it is never printed.
    done = run("mcp", "add", "--transport", "http", "--scope", args.scope, args.name, url,
               "--header", f"Authorization: Bearer {token}")
    if done.returncode != 0:
        report["problems"].append("`claude mcp add` failed: " + redact((done.stderr or done.stdout).strip(), token)[:300])
        return
    report["host"]["registered"] = True
    report["actions"].append(f"Registered {args.name} at {url} with the host ({args.scope} scope).")


def mode_engines(args: argparse.Namespace, report: dict) -> None:
    """Which Unreal Engines are installed, and whether the release page has a build for one. Needs no project."""
    if not report["system"]["supported"]:
        report["problems"].append("The Marso Unreal plugin is built for Windows 64-bit only.")
    engines, _builds = find_engines()
    if args.engine_root:
        root = pathlib.Path(args.engine_root)
        version = engine_version(root)
        if not version:
            raise SetupError(f"--engine-root {args.engine_root} is not an Unreal Engine folder")
        if str(root).lower() not in {engine["path"].lower() for engine in engines}:
            engines.insert(0, {"version": version, "path": str(root), "launcher": installed_build(root),
                               "python": engine_python(root)})
    report["engines"] = engines
    builds = []
    try:
        builds = offered_engines(offered(args.page, "")[0])
    except SetupError as error:
        report["notes"].append(f"{str(error)[:1].upper()}{str(error)[1:]}, so the engine could not be compared "
                               "with the plugin's builds.")
    report["plugin_engines"] = builds
    for engine in engines:
        engine["plugin_build"] = minor(engine["version"]) in builds if builds else None
    missing, problems = engines_summary(engines, builds)
    report["missing"] += missing
    report["problems"] += problems


def parse(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Check, install and connect the Marso Unreal plugin.")
    parser.add_argument("mode", choices=("engines", "check", "latest", "install", "open", "connect"))
    parser.add_argument("--project", default="", help="a .uproject file or the folder holding one")
    parser.add_argument("--engine-root", default="", help="the engine folder, when it is not found by itself")
    parser.add_argument("--engine", default="", help="latest: the engine version to choose a release for")
    parser.add_argument("--page", default=RELEASE_PAGE, help="the release page")
    parser.add_argument("--zip", default="", help="install: a plugin ZIP already on disk")
    parser.add_argument("--update", action="store_true", help="install: replace an older installed copy")
    parser.add_argument("--host", default="claude-code", choices=HOSTS)
    parser.add_argument("--scope", default="user", choices=("user", "local", "project"))
    parser.add_argument("--name", default="marso-unreal")
    parser.add_argument("--replace", action="store_true", help="connect: replace a server of the same name")
    return parser.parse_args(argv)


def run(argv: list[str]) -> dict:
    args = parse(argv)
    report = new_report(args.mode)
    try:
        if args.mode == "engines":
            mode_engines(args, report)
        elif args.mode == "check":
            inspect(args, report)
        elif args.mode == "latest":
            mode_latest(args, report)
        elif args.mode == "install":
            mode_install(args, report)
        elif args.mode == "open":
            mode_open(args, report)
        else:
            mode_connect(args, report)
    except SetupError as error:
        report["problems"].append(str(error)[:1].upper() + str(error)[1:] + ".")
    except OSError as error:
        report["problems"].append(f"{type(error).__name__}: {error.strerror or 'file error'}"
                                  + (f" ({error.filename})" if error.filename else "") + ".")
    except Exception as error:  # Never let a traceback carry a secret to the shell.
        report["problems"].append(f"Unexpected {type(error).__name__}; nothing more is shown.")
    report["ready"] = (not report["missing"] and not report["problems"]
                       and ("plugin" in report or args.mode == "engines"))
    return report


def main() -> int:
    report = run(sys.argv[1:])
    print(REPORT_PREFIX + json.dumps(report, sort_keys=True))
    return 0 if not report["problems"] else 1


if __name__ == "__main__":
    sys.exit(main())
