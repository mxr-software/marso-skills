# Installation

## The pieces

| Piece | Its job | Where it comes from |
| --- | --- | --- |
| Marso add-on | Library, Auto PBR, Retexture, Create and Studio panels, and the commands the skills call. Needs Blender 5.2 or later. | The extension repository `https://marso.app/plugins/blender/repo/index.json` |
| Blender MCP add-on | Lets the host reach Blender, on port 9876. Its **Auto Start** starts it with Blender. | Blender Lab's release ZIP (`mcp-<version>.zip`) at `projects.blender.org/lab/blender_mcp/releases` |
| Blender MCP server | Runs beside the host and talks to that add-on. Started by the host as `uv --directory <folder>/mcp run blender-mcp`. | A clone of `https://projects.blender.org/lab/blender_mcp.git` at the release tag |

Other projects also call themselves "Blender MCP". These skills use Blender Lab's official one: keep a working copy of it, and do not mix one project's add-on with another's server.

## Install Blender

Do this only when no Blender is found, or the newest one is older than 5.2. First tell the user what will happen and wait for a yes: the newest Blender from the Blender Foundation is installed beside any older copy, and nothing of theirs is removed. With nobody to answer, install nothing; report what is needed.

| System | Command | Blender lands in |
| --- | --- | --- |
| Windows | `winget install --id BlenderFoundation.Blender --exact --source winget --accept-package-agreements --accept-source-agreements` | `C:\Program Files\Blender Foundation\Blender <version>\blender.exe` |
| macOS | `brew install --cask blender` | `/Applications/Blender.app/Contents/MacOS/Blender` |
| Linux | none: give the user the download from `https://www.blender.org/download/` | wherever the user unpacks it |

- On Windows, the installer asks for administrator rights; the user answers that prompt. If `winget` is missing, or the install fails, give the user the download page instead.
- On macOS without Homebrew, give the download page; do not install Homebrew.
- Blender is not on the PATH after these installs. Use the path in the table, and run Blender once from the shell with `--version` to confirm 5.2 or later. If the package source offers an older Blender, report it and give the download page.

Then go on with `check` using that executable.

## What `apply` does

`apply` changes only what `check` reports as missing, in this order:

1. If no Marso add-on is installed, it adds the Marso repository (id `marso_app`, no access token) unless one already points at that address, then installs and enables `marso` from it. With `--marso-zip <file>` it installs that official extension ZIP instead.
2. If no Blender MCP add-on is installed, it reads the newest Blender Lab release and installs and enables its add-on ZIP. With `--mcp-zip <file>` it uses that ZIP.
3. If the server folder (default `~/blender_mcp`, or `--server-dir`) has no server, it clones Blender Lab's server at the same release tag. It needs `git`. It refuses a folder that already holds something else.
4. In a fresh Blender process, it sets the preferences, then saves them:
   - turns on **Allow Online Access**, and enables an installed but disabled add-on;
   - fills an empty Cache Path or Downloads Path, creating the folder;
   - turns on **Connect to Marso Agents**, **Allow Control Server**, **Start With Blender** and the Blender MCP's **Auto Start**.

Installs use Blender's own extension command line (`blender --command extension`) on the same user profile. Two copies of an add-on stop `apply` before it changes anything.

## Without a shell: the steps in Blender

When the host cannot run commands, give the user these steps a few at a time, and record each result as user-confirmed.

1. **Edit → Preferences → System**: turn on **Allow Online Access**.
2. **Get Extensions**, then the repository menu (top right) → **Add Remote Repository**. Paste `https://marso.app/plugins/blender/repo/index.json`, leave **Access Token** empty, refresh, search **Marso**, **Install**.
3. Download Blender Lab's `mcp-<version>.zip` from its releases page and use **Install from Disk** from the same menu. In its preferences, check **Auto Start** is on.
4. **Add-ons → Marso**: set **Cache Path** and **Downloads Path**. Open **Advanced**: turn on **Connect to Marso Agents**, **Allow Control Server** and **Start With Blender**.
5. The ☰ menu at the bottom left of Preferences → **Save Preferences**.

If the repository cannot be reached, the Marso extension ZIP from `https://marso.app/plugins/blender` installs the same way as step 3. A ZIP copy is not subscribed to Blender's repository updates, but the add-on's own update button still updates it.

In a 3D Viewport, `N` opens the sidebar; the **Marso** tab's **Get started** card lists whatever is still missing.
