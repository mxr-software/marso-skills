# Installation

## The pieces

| Piece | Its job | Where it comes from |
| --- | --- | --- |
| Marso add-on | Library, Auto PBR, Retexture, Create and Studio panels, and the commands the skills call. Set up on Blender 5.2.x only. | The extension repository `https://marso.app/plugins/blender/repo/index.json` |
| Blender MCP add-on | Lets the host reach Blender, on port 9876. Its **Auto Start** starts it with Blender. | Blender Lab's release ZIP (`mcp-<version>.zip`) at `projects.blender.org/lab/blender_mcp/releases` |
| Blender MCP server | Runs beside the host and talks to that add-on. Started by the host as `<uv> --directory <folder>/mcp run blender-mcp`, where `<uv>` is the full path of `uv`. | A clone of `https://projects.blender.org/lab/blender_mcp.git` at the release tag |

Other projects also call themselves "Blender MCP". These skills use Blender Lab's official one: keep a working copy of it, and do not mix one project's add-on with another's server.

## Find Blender

List every Blender on the computer, run each candidate with `--version`, and take the newest 5.2.x. Other versions stay as they are and are not set up.

| System | Where to look |
| --- | --- |
| Windows | `C:\Program Files\Blender Foundation\Blender *\blender.exe`; `%LOCALAPPDATA%\Programs\Blender Foundation\Blender *\blender.exe`; then `where blender` |
| macOS | `/Applications/Blender*.app/Contents/MacOS/Blender`; `~/Applications/Blender*.app/Contents/MacOS/Blender`; then `which blender` |
| Linux | `~/blender-*/blender`; `/opt/blender*/blender`; then `which blender` |
| Windows with WSL, either side | Both sides: see [Blender in WSL](#blender-in-wsl) |

- A folder's name is not proof: `Blender 5.2` can hold 5.2.0 or 5.2.3. Trust `--version`.
- A `blender` on the PATH is often an older copy. Use it only when it answers 5.2.x.
- Skip a Microsoft Store copy (its path holds `WindowsApps`), a snap copy (`/snap/`) and a Flatpak copy: they keep their files in a sandbox, and `check` reports them as a problem. A Steam copy updates itself past 5.2; prefer a standard copy.

## Blender in WSL

A Windows computer with WSL has two sides: Windows itself, and Linux inside WSL. Blender can be installed on either, and each side has its own Blender, `uv`, Git, home folder and settings. Look on both sides before deciding anything. A wrong version on one side says nothing about the other.

**Look on the other side too**

- From a Windows shell, list the distributions with `wsl.exe -l -q`. No output, or an error, means no WSL: go on as plain Windows. Leave out `docker-desktop` and `docker-desktop-data`.
- For each distribution, list the Blenders there, then ask each one its version:

  ```text
  wsl.exe -d <distro> -e sh -c "ls -d ~/blender-*/blender /opt/blender*/blender 2>/dev/null; command -v blender"
  wsl.exe -d <distro> -e <blender path> --version
  ```

  Use `sh -c`, not a login shell: a broken profile line would hide the answer. No output means no Blender in that distribution.
- From inside WSL (`WSL_DISTRO_NAME` is set, or `/proc/version` holds `microsoft`), use the Linux row of [Find Blender](#find-blender) for this side, and `ls "/mnt/c/Program Files/Blender Foundation/"*/blender.exe` for the Windows side.
- Inside WSL, the PATH also holds Windows folders. A `blender`, `uv` or `git` that resolves under `/mnt/<drive>/`, or ends in `.exe`, is the Windows one: it does not count as installed on the Linux side. `check` already leaves those out.

**Choose the side**

| The agent runs on | Blender 5.2.x is on | Do this |
| --- | --- | --- |
| Windows | Windows | The usual steps. |
| Windows | WSL only | Set up the Blender in WSL, [through `wsl.exe`](#run-setup-in-wsl-from-windows). Do not install a second Blender on Windows because the one there is the wrong version. |
| WSL | WSL | The usual Linux steps, with the Linux Blender. Never the `.exe`. |
| WSL | Windows only | Ask the user: install Blender 5.2.x inside WSL too (the Linux archive in [Install Blender](#install-blender), no administrator rights), or run this setup from an agent on the Windows side. With nobody to answer, report both sides and stop. |
| either | both | Ask which side the user works in. With nobody to answer, use the side the agent runs on. |
| either | neither | Install on the side the agent runs on, after the user agrees. |

Tell the user which Blender was chosen and why, and name the other side's Blender in the report as left alone.

Everything then stays on the chosen side: Blender, `uv`, Git, the Blender MCP server folder, and the Cache and Downloads folders. The Blender MCP add-on listens inside that side, and a server on the other side cannot be relied on to reach it.

### Run setup in WSL from Windows

When the agent runs on Windows and the Blender is in WSL, every command goes through `wsl.exe -d <distro> -e`:

1. Turn the script's Windows path into a Linux one: `wsl.exe -d <distro> -e wslpath -a "<skill>\scripts\setup_blender.py"`. It answers a path under `/mnt/<drive>/`.
2. Run the modes with it: `wsl.exe -d <distro> -e <blender path> --background --python <linux script path> -- check`. The report holds `wsl.inside` true and the distribution's name.
3. Install `uv` and Git inside WSL when `mcp_server.uv` or `mcp_server.git` is empty, with the Linux commands in [Install uv and Git](#install-uv-and-git), each run as `wsl.exe -d <distro> -e sh -c "<command>"`. A Windows `uv` does not count.
4. Folders passed with `--cache`, `--downloads` or `--server-dir` are Linux paths. The defaults are in the WSL home folder.
5. Register the host with `mcp_server.command_from_windows`, not `mcp_server.command`: it is the same server started through `wsl.exe`, which a host on Windows can run.
6. For the API key, Blender has to open a window from WSL. Check `wsl.exe -d <distro> -e printenv WAYLAND_DISPLAY DISPLAY`: no output means this WSL cannot show windows, so report that and give the user the key steps to do when they next open Blender. Otherwise start `open-prefs` through `Start-Process -FilePath wsl.exe -ArgumentList '-d', '<distro>', '-e', '<blender path>', '--python', '<linux script path>', '--', 'open-prefs'`.
7. `blender_running` sees only the Blenders in WSL. A Blender open on Windows does not matter to this setup.

When the agent runs inside WSL, none of this is needed: it is a Linux computer, and `mcp_server.command` is the one to register.

## Install Blender

Do this only when no Blender 5.2.x is found on either side of a computer with WSL. First tell the user what will happen and wait for a yes: Blender 5.2.x from the Blender Foundation is installed beside any other Blender, and nothing of theirs is removed or updated. With nobody to answer, install nothing; report what is needed.

Never install "the newest Blender": package managers already offer a later series. Pin the version.

| System | Do this | Blender lands in |
| --- | --- | --- |
| Windows | Run `winget show --id BlenderFoundation.Blender --exact --source winget --versions` and take the highest `5.2.x`. Then `winget install --id BlenderFoundation.Blender --exact --source winget --version <5.2.x> --accept-package-agreements --accept-source-agreements` | `C:\Program Files\Blender Foundation\Blender 5.2\blender.exe` |
| Windows, when `winget` is missing, refuses or needs rights the user lacks | From the official folder (below), download `blender-<5.2.x>-windows-x64.zip` and unpack it into `%LOCALAPPDATA%\Programs\Blender Foundation\`; rename the unpacked folder `Blender 5.2`. No administrator rights are needed. | `%LOCALAPPDATA%\Programs\Blender Foundation\Blender 5.2\blender.exe` |
| macOS (Apple silicon) | From the official folder, download `blender-<5.2.x>-macos-arm64.dmg`, mount it (`hdiutil attach`), copy `Blender.app` to `/Applications/Blender 5.2.app`, then detach it. Do not use `brew install --cask blender`: it installs the newest series. | `/Applications/Blender 5.2.app/Contents/MacOS/Blender` |
| Linux (x64) | From the official folder, download `blender-<5.2.x>-linux-x64.tar.xz` and unpack it in the user's home folder (`tar -xf`). | `~/blender-<5.2.x>-linux-x64/blender` |

- **The official folder** is `https://download.blender.org/release/Blender5.2/`. Read its listing and take the highest `5.2.x` it holds for the system. Download only from that host, over https.
- On Windows the winget installer asks for administrator rights; the user answers that prompt. If it reports that a newer Blender is already installed, use the ZIP row: it never touches the other copy.
- An Intel Mac or a system the folder has no file for: report that Blender 5.2.x has no build for it, give the folder's address, and stop.
- If a download or install fails, give the user the folder's address and the file name, then go on once they say it is installed.
- Run the new executable with `--version` and confirm it answers 5.2.x. It is not on the PATH: use its full path in every later command, and give that path in the report.
- These paths hold spaces. Quote every path in a command: in PowerShell, `& "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --version`; in a bash shell, single quotes or forward slashes (`'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' --version`); in `cmd`, double quotes.

Then go on with `check` using that executable.

## Install uv and Git

The Blender MCP server is started with `uv` and downloaded with Git. `check` gives the full path of each under `mcp_server.uv` and `mcp_server.git`; an empty value means it was not found on the PATH or in the usual install places. Install what is missing as part of the one go-ahead in [Install and set up](../SKILL.md#2-install-and-set-up-blender).

| Tool | Windows | macOS | Linux |
| --- | --- | --- | --- |
| `uv` | `winget install --id astral-sh.uv --exact --source winget --accept-package-agreements --accept-source-agreements`; without winget, Astral's PowerShell installer (below) | Astral's shell installer (below) | Astral's shell installer (below) |
| Git | `winget install --id Git.Git --exact --source winget --accept-package-agreements --accept-source-agreements` | `xcode-select --install` (the user confirms the window that opens) | the distribution's `git` package; it needs administrator rights, so give the user the command |

Astral's installers, each one command:

```text
powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://astral.sh/uv/install.ps1 | iex"
```

```text
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Run the first from `cmd` or PowerShell, not from a bash shell, which would read the `$` and `|` itself.

- `uv` installs for the user alone and needs no administrator rights. Its installers come from Astral, at `astral.sh` and `docs.astral.sh/uv`.
- The shell that ran the install does not see the new tool on its PATH. Do not wait for a new shell: run `check` again, which also looks in the usual install places. If it still reports the tool missing, find the file and name it with `--uv <file>` or `--git <file>` on every later `check`, `apply` and `verify`.
- `mcp_server.command` then starts with the full path of `uv`. Register exactly that.
- On a Mac, `/usr/bin/git` exists before the Command Line Tools are installed but does nothing; `check` does not count it.
- If an install fails or is refused, report the tool and the page (`https://docs.astral.sh/uv/getting-started/installation/` or `https://git-scm.com/downloads`), and go on with the steps that do not need it.

## What `apply` does

`apply` changes only what `check` reports as missing, in this order:

1. If no Marso add-on is installed, it adds the Marso repository (id `marso_app`, no access token) unless one already points at that address, then installs and enables `marso` from it. With `--marso-zip <file>` it installs that official extension ZIP instead.
2. If no Blender MCP add-on is installed, it reads the newest Blender Lab release and installs and enables its add-on ZIP. With `--mcp-zip <file>` it uses that ZIP.
3. If the server folder (default `~/blender_mcp`, or `--server-dir`) has no server, it clones Blender Lab's server at the same release tag. It needs Git. A folder that already holds something else is left alone: the problem names a second folder to pass as `--server-dir`.
4. In a fresh Blender process, it sets the preferences, then saves them:
   - turns on **Allow Online Access**, and enables an installed but disabled add-on;
   - fills an empty Cache Path or Downloads Path, creating the folder;
   - turns on **Connect to Marso Agents**, **Allow Control Server**, **Start With Blender** and the Blender MCP's **Auto Start**.

Installs use Blender's own extension command line (`blender --command extension`) on the same user profile. `apply` stops before it changes anything when:

- the Blender is not 5.2.x, or is a Microsoft Store, snap or Flatpak copy;
- another Blender is running (`blender_running`), unless `--allow-open` is given;
- two copies of an add-on are installed.

## Without a shell: the steps in Blender

When the host cannot run commands, give the user these steps a few at a time, and record each result as user-confirmed. They need Blender 5.2.x (**Help → About** or the splash screen shows the version); with another version, the user installs 5.2.x from `https://download.blender.org/release/Blender5.2/` first.

1. **Edit → Preferences → System**: turn on **Allow Online Access**.
2. **Get Extensions**, then the repository menu (top right) → **Add Remote Repository**. Paste `https://marso.app/plugins/blender/repo/index.json`, leave **Access Token** empty, refresh, search **Marso**, **Install**.
3. Download Blender Lab's `mcp-<version>.zip` from its releases page and use **Install from Disk** from the same menu. In its preferences, check **Auto Start** is on.
4. **Add-ons → Marso**: set **Cache Path** and **Downloads Path**. Open **Advanced**: turn on **Connect to Marso Agents**, **Allow Control Server** and **Start With Blender**.
5. The ☰ menu at the bottom left of Preferences → **Save Preferences**.

If the repository cannot be reached, the Marso extension ZIP from `https://marso.app/plugins/blender` installs the same way as step 3. A ZIP copy is not subscribed to Blender's repository updates, but the add-on's own update button still updates it.

In a 3D Viewport, `N` opens the sidebar; the **Marso** tab's **Get started** card lists whatever is still missing.
