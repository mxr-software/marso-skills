# Installation

## The pieces

| Piece | Its job | Where it comes from |
| --- | --- | --- |
| Unreal Engine | Runs the project. The Marso Unreal plugin loads only in the engine version it was built for. | Epic Games, through the user's own Epic account. This skill never installs it. |
| Marso Unreal plugin | The Marso tab, the library, Create, Retexture and Auto PBR, and the MCP server the Unreal skills use. Windows 64-bit. | The ZIP linked from `https://marso.app/plugins/unreal`. Installing needs no account or key. |
| The host's server entry | Tells the host where the plugin's MCP server is and gives it the project's token. | `connect`, or the entries **Connect an agent...** shows in the Marso tab. |

The release page shows one **Download ZIP** link for each engine it supports. The file is named `Marso_v<plugin version>_Unreal_v<engine>.zip`, and both its name and its address change with every release. `latest` finds the link by that name; nothing else about the page is relied on. Reports give the file name and version, never the address.

## What `install` does

`install` changes one thing: the Marso Unreal plugin's folder in the project. In order:

1. It runs the same checks as `check` and stops on any problem: a system other than Windows, no engine for the project, two copies, or a copy in the engine folder. A copy built for another engine stops it too, unless `--update` is given: the update replaces that copy.
2. It stops if the Unreal editor has this project open, or if an editor is running and its project cannot be read.
3. With a copy already installed and no `--update`, it changes nothing and says which version is there.
4. It reads the release page and chooses the newest build for the project's engine. With `--update`, it changes nothing when the page's version is not newer than the installed one.
5. It downloads the ZIP to a temporary folder and checks it:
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

1. Open `https://marso.app/plugins/unreal` and check that the release is for the project's Unreal Engine version.
2. Download the ZIP, then close the Unreal editor.
3. Extract the `Marso` folder from the ZIP into the project's `Plugins` folder. Create the `Plugins` folder if it is missing. For an update, move the old `Marso` folder out of `Plugins` first.
4. Open the project. If there is no **Marso** button on the toolbar, enable Marso in Edit > Plugins and restart the editor when asked.
