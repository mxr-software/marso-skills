# Faults and their checks

Work down the row that matches the symptom. Call `marso_state` again after each fix.

| Symptom | Check, then fix |
| --- | --- |
| The host's Marso Unreal tools get no answer | Unreal is open with the intended project, and the line under **Agents on this computer** reads `MCP on 127.0.0.1:<port>`. |
| No answer, though that line shows a port | The port in the host matches it. See [The port](#the-port). |
| Refused with 401, or the token is rejected | The host has the open project's current token. See [The token](#the-token). |
| Refused with 403 | The host runs on this computer, connects to `127.0.0.1` or `localhost`, and is not a web page. |
| No **Marso** toolbar button or Marso tab | The Marso Unreal plugin is installed and enabled in this project. See [It does not load](#it-does-not-load). |
| Unreal asks to rebuild Marso, or says its modules are missing | The build matches the engine. See [It does not load](#it-does-not-load). |
| `check` or `engines` reports `unreal_engine` missing | The `problems` line: no engine at all, or not the version needed. See [No Unreal Engine](#no-unreal-engine). |
| Windows says the plugin's files are blocked, or Unreal cannot load a Marso module straight after a by-hand install | The ZIP was downloaded in a browser. See [It does not load](#it-does-not-load). |
| `install` reports the project folder cannot be written to, or a copy is in use | Read-only folder, a synced folder (OneDrive) holding a lock, Windows Security's Controlled folder access (it guards Documents, where Unreal keeps projects by default), or the editor still open. The user closes Unreal, pauses syncing, allows the program in Windows Security, or moves the project. |
| `Plugins` holds ZIP files or a `README.txt` and no `Marso` folder, or Unreal says the plugin was built for another engine version, after a by-hand install | The outer ZIP was extracted, or the wrong inner ZIP was used. The download holds one build ZIP for each engine. Remove what was extracted, then run `install` (with `--update` to replace a wrong build), or use the inner ZIP whose name ends in the project's engine version. |
| The release page or the ZIP cannot be downloaded | The network: `marso.app` and the address the page links to must be reachable over https. See [The download](#the-download). |
| `configuration.api_key_set` is false | The user enters a key. See [The API key](#the-api-key). |
| `refresh_credits` fails | The key is refused or Marso cannot be reached. See [The API key](#the-api-key). |
| `configuration.storage_configured` is false | The folders in `storage_problem`. See [Folders](#folders). |

## No Unreal Engine

- Unreal Engine comes from the Epic Games Launcher, with the user's own Epic account. This skill never installs it and never drives the launcher.
- The version must be one the release page has a build for: `engines` lists them under `plugin_engines`.
- A project made for another engine version stays as it is. The user installs that engine, or opens a project made in a supported one.
- An engine the launcher did not install (built from source, or copied in) is not listed: name its folder with `--engine-root`. A folder whose version differs from the project's is refused, because opening the project there would convert it.

## The download

- `install` tries the download twice and gives up after 15 minutes. The report names the file, never its address.
- Behind a proxy or a firewall that blocks it, the user opens `https://marso.app/plugins/unreal` in a browser, downloads the ZIP, and `install --zip <file>` installs it. Pass the file as downloaded: the script takes the right build out of it. A build ZIP already taken out of it works too.
- Report the address that failed (`marso.app`) so it can be allowed.

## The port

- The MCP port is set in Editor Preferences > Plugins > Marso > **MCP port** (9887 by default). The environment variable `MARSO_MCP_PORT`, set before Unreal starts, overrides it.
- When the port is busy, usually because another Unreal editor holds it, the server moves to the next free port, up to ten higher. The Output Log says so: "Port 9887 was busy; Marso server moved to 9888".
- `check` gives the port in use as `server.port`. When the host holds an older port, run `connect --replace` (Claude Code) after asking, or correct the host's entry, then start a new session.
- Before the host connects, read the port from the line under **Agents on this computer** or from **Connect an agent...**; after, `servers.port` gives it.
- Each open editor has its own server. Connect the host to the port of the editor the user means; `editor.project` confirms which one answered.

## The token

- Each Unreal project has its own token, mirrored to `<Project>/Saved/Marso/mcp_token.txt` when the server starts. Opening another project means another token.
- The environment variable `MARSO_MCP_TOKEN`, set before Unreal starts, replaces the project's token.
- Give the host the current token again, as when connecting, and reload its servers. Never print the token to compare it.

## It does not load

- Run `scripts/setup_unreal.py check --project <project>`. `plugin.installed` false means there is no copy: install it. `missing` holding `plugin_enabled` means the project switches it off by name.
- In Edit > Plugins, search for Marso: it must be enabled for this project. Enabling it asks for an editor restart.
- A question to rebuild Marso, or a message that its modules are missing or built with a different engine version, means the copy does not fit this engine. Answer no. Compare `plugin.engine` with `project.engine.version` in the `check` report, and report a mismatch. An engine built from source cannot load the release's prebuilt binaries; `notes` says when that is the case.
- A ZIP downloaded in a browser is marked by Windows as coming from the internet, and files extracted with Explorer keep that mark. Before extracting, the user right-clicks the ZIP, opens **Properties**, ticks **Unblock** and presses OK; or runs `Unblock-File` on the ZIP in PowerShell. `install` and `install --zip` do not leave the mark.
- A C++ project builds its own code when it opens. That is the project's build, not Marso's; a question about rebuilding **Marso** is still answered no.
- If it is enabled but does not load, the Output Log names the module that failed. Marso 0.1.20 does not load in a project without Geometry Script enabled; enable **Geometry Script** in Edit > Plugins.
- With files missing or damaged, report what the Output Log says and offer to install the current release again with `install --update`. It replaces the copy only when the release page has a newer version; for the same version, the user removes the `Marso` folder with the editor closed, then `install` puts a fresh copy in.

## The API key

- The user creates the key at `https://marso.app/dashboard/api-keys`.
- The user enters the key in Editor Preferences > Plugins > Marso > **API key**, presses **Save**, then **Test connection**, which tests the saved key. The Marso Unreal plugin keeps the key outside the project.
- A key can also come from the environment variable `MARSO_API_KEY`. `configuration.api_key_source` says which source is in use.
- `configure` can set a key for the session, but the key never passes through chat: the user enters it in the editor.
- When `refresh_credits` fails with the key set, report the job's error. A refused key is the user's to replace; an unreachable Marso is a network fault, with `configuration.api_endpoint` as the address tried.

## Folders

- The cache and downloads folders are in Editor Preferences > Plugins > Marso > **Cache folder** and **Downloads folder**. `storage_problem` names the one that is unusable.
- Change a folder only when the user asks or it is unusable. Keep folders the user already set.
