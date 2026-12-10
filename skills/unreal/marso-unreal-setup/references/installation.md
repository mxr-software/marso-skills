# Installation

## The pieces

| Piece | Its job | Where it comes from |
| --- | --- | --- |
| Unreal Engine | Runs the project. The Marso Unreal plugin loads only in the engine version it was built for. It must be installed before setup starts. | The Epic Games Launcher, with the user's own Epic account. This skill checks for it first and never installs it. |
| Marso Unreal plugin | The Marso tab, the library, Create, Retexture and Auto PBR, and the MCP server the Unreal skills use. Windows 64-bit. | The ZIP linked from `https://marso.app/plugins/unreal`. Installing needs no account or key. |
| The host's server entry | Tells the host where the plugin's MCP server is and gives it the project's token. | `connect`, or the entries **Connect an agent...** shows in the Marso tab. |

The release page shows one download, `Marso_v<plugin version>_Unreal.zip`. It is a bundle: it holds a `README.txt` and one build ZIP for each engine, named `Marso_v<plugin version>_Unreal_v<engine>.zip` (for example `..._Unreal_v5.7.zip` and `..._Unreal_v5.8.zip`). Each build ZIP holds one `Marso` folder. The name and address change with every release. `latest` finds the link by the shape of the name, downloads the bundle to see which engines it has builds for, and names the one for the project's engine as `release.build`; nothing else about the page is relied on. A page that links a single build ZIP by the inner name is read the same way. The download is kept in the temporary folder, so `install` does not fetch it again. Reports give the file name and version, never the address.

## Is Unreal Engine installed?

Run this first. It needs no Python, changes nothing, and works from `cmd`, PowerShell and a bash shell alike:

```text
powershell -NoProfile -ExecutionPolicy Bypass -File "<skill>/scripts/list_engines.ps1"
```

- Each engine prints `ENGINE | <version> | <folder> | <python>`. The last line is always `ENGINES_FOUND <count>`.
- `ENGINES_FOUND 0` means no Unreal Engine is installed: setup stops there.
- **No `ENGINES_FOUND` line** means the listing failed (PowerShell blocked, for example). That is "unknown", not "none": ask the user whether Unreal Engine is installed and where, and take its folder as `--engine-root`. With nobody to answer, report that the check could not run and stop.
- `<python>` is the engine's own Python. Use it to run `scripts/setup_unreal.py`; `engines` then says whether the release page has a build for each engine. `no python` there means that engine cannot run the script: use a `python` on the PATH, or [the steps by hand](#without-a-shell-the-steps-by-hand).
- An engine the launcher lists but that is no longer on disk is left out.
- An engine copied in by hand is not listed. The user names its folder, passed as `--engine-root`.

## What `install` does

`install` changes one thing: the Marso Unreal plugin's folder in the project. In order:

1. It runs the same checks as `check` and stops on any problem: a system other than Windows, no engine for the project, an `--engine-root` of another version than the project's, a project folder it cannot write to, two copies, or a copy in the engine folder. A copy built for another engine stops it too, unless `--update` is given: the update replaces that copy.
2. It stops if the Unreal editor has this project open, or if an editor is running and its project cannot be read.
3. With a copy already installed and no `--update`, it changes nothing and says which version is there.
4. It reads the release page and chooses the newest release with a build for the project's engine. The project's engine decides, from its `.uproject` and the installed engines: never the newest engine in the bundle. With `--update`, it changes nothing when the page's version is not newer than the installed one.
5. It downloads the ZIP to a temporary folder (two tries, 15 minutes at most; the report gives the size). From a bundle it takes out the build ZIP for the project's engine, and `source.build` names it. It stops when the bundle has no build for that engine, saying which it has. Then it checks the build:
   - every path is inside one `Marso` folder;
   - the plugin's descriptor gives the version in the file name and the project's engine version;
   - prebuilt Windows binaries are present, so no compiler is needed.
6. It unpacks the ZIP under the project's `Saved/Marso`, then moves the `Marso` folder into `Plugins`. An update moves the old copy to `Saved/Marso/plugin-backup/Marso_v<old version>-<time>` first, and puts it back if the new one cannot be placed. Each move is a rename of the whole folder: if any file is in use, the copy stays whole where it was.
7. It reads the result from disk and reports `plugin.version`.

The project's content, config, `.uproject` file, token and saved settings are not touched. A plugin in a project's `Plugins` folder is enabled by default, so the project opens with Marso on. The API key is kept by Windows for the user, outside the project, so an update keeps it.

## Update

- Run `latest --project <project>`. `update_available` true means the page has a newer build for this engine.
- The plugin's own update notice in the Marso tab may say "No update available" when the page has a newer build. Trust `latest`.
- Let running Marso jobs finish and save the level before the user closes the editor.
- After `install --update`, open the project and run [Check without spending](../SKILL.md#5-check-without-spending). The port and token stay the same.
- The old copy stays in `Saved/Marso/plugin-backup` until the user deletes it. To go back, close the editor and swap the two folders by hand.

## Two copies

Unreal loads one copy and may warn about the other. `check` lists every copy under `plugin.copies`, each with `where` (`project` or `engine`), `path` and `version`.

- Ask the user which to keep. A copy in the engine folder serves every project on that engine; a copy in the project serves that project alone.
- The user removes the other copy with the editor closed. This skill removes no plugin folder, and never writes to the engine folder.
- With nobody to answer, report both copies and stop.

## Without a shell: the steps by hand

When the host cannot run commands, or the release page shows no ZIP link the script can read, give the user these steps and record each result as user-confirmed.

1. Check Unreal Engine is installed: the Epic Games Launcher lists it under **Unreal Engine > Library**. Without it, install it there first.
2. Find the project's Unreal Engine version: right-click the `.uproject` file and open it in a text editor; `EngineAssociation` gives it, for example `5.7`.
3. Open `https://marso.app/plugins/unreal` and check that the release supports that version.
4. Download the ZIP, then close the Unreal editor. Right-click the ZIP, open **Properties**, tick **Unblock** if it is there, and press OK.
5. Open the download. It holds one ZIP for each Unreal Engine version: take the one whose name ends in the project's version, such as `_Unreal_v5.7.zip`. Do not extract the outer ZIP into `Plugins`.
6. Extract the `Marso` folder from that inner ZIP into the project's `Plugins` folder. Create the `Plugins` folder if it is missing. For an update, move the old `Marso` folder out of `Plugins` first.
7. Open the project. If there is no **Marso** button on the toolbar, enable Marso in Edit > Plugins and restart the editor when asked.
