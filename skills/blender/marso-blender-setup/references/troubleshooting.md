# Diagnose the observed failure

Use the exact error and current state to select a repair. Verify after each meaningful change; stop repeating an action when its cause has not changed.

| Symptom | Check | Repair or next step |
| --- | --- | --- |
| No Marso tab | Installed/enabled state; Blender compatibility; active editor. | Enable Marso, then open the `N` sidebar in a 3D Viewport. Install only if missing. |
| "Set your API key" | Key-presence status in effective configuration. | User enters the key in Marso preferences. Never request its value in chat. |
| Authentication failure | Endpoint and current non-generating request. | Preserve an intentional environment. Have the user correct the credential for that environment; re-test once. |
| "Set storage paths" | Both Cache and Downloads fields. | Set both, persist preferences, and verify write access. |
| Paths filled but files fail to write | Actual resolved locations, permissions, available drive and space. | Use a writable location or restore drive access. Changing Downloads does not move old assets. |
| Offline/network failure | Effective Online Access, launch mode, endpoint and network error. | Enable the requested online workflow through supported settings; report policy or network blocks rather than changing unrelated security settings. |
| Library appears populated while offline | Cached project data and request/job evidence. | Distinguish cached display from a fresh service response. Sync success can include a cache fallback. |
| Empty Library | Request success versus authentication/network errors. | An empty account is valid; do not generate a test asset. |
| Blender MCP cannot inspect Blender | `check`: Blender MCP add-on enabled with Auto Start; the host's `blender` server entry; Blender open. | Run `apply` (Blender closed), register the server, start a new host session. The add-on's Agent Connection does not give the host Blender tools. |
| Host has no local MCP support | Whether the host can run a local server at all. | A loaded skill is instructions, not Blender control, and a cloud connector cannot reach the user's `127.0.0.1`. Report it and give the steps in Blender. |
| `check` reports `missing: ["blender_version"]` | The `blender` and `blender_fit` fields: the executable is older or newer than 5.2. | [Find](installation.md#find-blender) a 5.2.x copy or [install](installation.md#install-blender) one beside it. Leave the other version alone. |
| Setup found the wrong Blender, or none, on a computer with WSL | Both sides: Windows and each WSL distribution. | [Blender in WSL](installation.md#blender-in-wsl): use the 5.2.x where it is, and keep `uv`, Git and the server on that side. |
| The host shows `blender` as failed after setting up a Blender in WSL | Whether the entry starts with `wsl.exe`. | A host on Windows registers `mcp_server.command_from_windows`; a host inside WSL registers `mcp_server.command`. |
| `check` inside WSL reports `uv` or `git` missing though the command answers | Whether it resolves under `/mnt/` or ends in `.exe`. | That is the Windows program. Install the Linux one inside WSL. |
| `check` reports a Microsoft Store, snap or Flatpak copy | `blender_source`. | Install the standard Blender 5.2.x beside it and run setup with that executable. |
| Installing Blender fails or is refused | The installer's exit message; whether `winget` exists. | Use the ZIP or archive row in [install Blender](installation.md#install-blender), or give the user `https://download.blender.org/release/Blender5.2/` and the file name, then run `check` with the new executable. Never install a package manager. |
| `apply` reports that a Blender is running | `blender_running` (process ids). | The user saves and closes Blender, then run `apply` again. `--allow-open` only when the user confirms no window is open. |
| `missing` holds `git`, or `apply` reports `git is not installed` | `mcp_server.git`. | [Install Git](installation.md#install-uv-and-git), then run `apply` again. With nobody to answer and no rights to install it, report it: the host cannot be connected without the server. |
| `missing` holds `uv` after installing it | `mcp_server.uv`; where the installer put `uv`. | Name the file with `--uv <file>` on every later `check`, `apply` and `verify`. |
| The host shows `blender` as failed, or `uv` "not found" | The registered command: does it start with a bare `uv`? | Replace the entry with `mcp_server.command`, which holds the full path, then restart the host. |
| `apply` reports the server folder holds something else | What is in `~/blender_mcp`. | Run `apply`, and every later `check` and `verify`, with the `--server-dir` the problem names. Do not empty a folder that is not ours. |
| A download fails with a certificate error | Whether the network inspects https traffic with its own certificate. | Blender's Python does not know that certificate. Report it; the user downloads the add-on ZIPs in a browser (`--marso-zip`, `--mcp-zip`) and the network's owner allows `projects.blender.org` for the server. |
| A download fails behind a proxy or firewall | Which address failed: `marso.app`, `projects.blender.org`, `download.blender.org` or `astral.sh`. | Report the address so it can be allowed. Meanwhile the user can download the files in a browser: pass add-on ZIPs with `--marso-zip` and `--mcp-zip`. |
| `apply` reports two copies of an add-on | `check`'s `installed` list for Marso or the Blender MCP. | Ask which to keep; the user removes the other in **Get Extensions**. Back up a Downloads folder inside the old extension's directory first. |
| Settings from `apply` are gone after Blender restarts | Whether Blender was open during `apply`. | Blender saved its own preferences on quit. Close Blender and run `apply` again. |
| Control Server or Blender MCP port already in use | Another Blender or program on 9885 or 9876 (`/ping` names the add-on version that answered). | Close the other Blender, or give this one a different port in that add-on's preferences. |
| Agent is inspecting the wrong scene | Session/file identity and which Blender instance is connected. | Select/reconnect the intended session. With the add-on's Agent Connection on, a second Blender replaces the first. |
| Local Control Server unreachable | `check`: **Allow Control Server** and **Start With Blender**; actual port, token and caller location. | Start it with the panel's **Start** button or restart Blender, and correct the local caller. A remote cloud connector cannot reach the user's `127.0.0.1`. |
| An agent reaching Blender through Agent Connection is refused a setting | Command is outside that connection's allowlist. | Explain the specific preference the user must set in Blender. Respect the refusal. |
| Settings revert | Session overrides, stored preferences, preference saving. | Persist intended settings and save preferences. Report overriding setting names without secrets. |
| Check for Updates fails | Job error, Online Access, credential presence and endpoint. | Report update status as unknown; use the official download page if available. |
| Update downloaded but version unchanged | Loaded version, installation result, reload requirement. | Complete installation/reload, then verify the loaded version. |
| Job appears stuck after Python invocation | Whether a main-thread call is blocking while a worker waits for it. | Return control to Blender, then inspect the same job in a later call. Avoid blocking waits inside Blender Python. |

For a partial setup, report what works and the exact remaining blocker. With no desktop or MCP access, guide the user through the relevant UI and label the resulting evidence as user-confirmed.

A cache symptom needs a reproducible request and its outcome; an old summary without evidence is not a confirmed add-on defect.
