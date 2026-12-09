# Set up Marso in Unreal Engine

The Marso Unreal plugin is in beta, for Unreal Engine 5.7 on Windows 64-bit. It is public: its release page is <https://marso.app/plugins/unreal>, and installing it needs no account. Your agent can install it into a project, connect itself and check the result.

## Let your agent do it

> Use marso-unreal-setup to set up Marso in my Unreal project at D:\Work\Harbour. Install the plugin, connect yourself and check it without spending credits.

Unreal Engine must already be installed, from the Epic Games Launcher with your own account. The agent then:

1. checks that Unreal Engine is installed in a version the plugin is built for, and stops with the version to install if it is not; then checks the project and whether the plugin is already there;
2. reads the release page, tells you which file it will download, and asks you to save your work and close the Unreal editor;
3. puts the plugin in the project's `Plugins` folder and opens the project again;
4. connects itself to the plugin's MCP server (in Claude Code it does this itself; for other agents, see [Connect by hand](#connect-by-hand));
5. asks you to create a Marso API key at [marso.app/dashboard/api-keys](https://marso.app/dashboard/api-keys) and paste it into Editor Preferences > Plugins > Marso;
6. in a new session, checks the connection, your account and your Marso projects without spending credits.

It changes only the plugin's folder in that one project. An update keeps the old copy under the project's `Saved/Marso/plugin-backup`. It never installs Unreal Engine: that comes from Epic Games, with your own account.

To update later, ask: "Update the Marso Unreal plugin in my Harbour project."

## Install by hand

1. On the release page, check the release is for your Unreal Engine version and download the ZIP. Close the Unreal editor. Right-click the ZIP, open **Properties** and tick **Unblock** if it is there.
2. Extract the `Marso` folder into your project's `Plugins` folder. Create `Plugins` if it is missing.
3. Open the project. If there is no **Marso** button on the toolbar, enable Marso in Edit > Plugins and restart the editor when asked.

## What connects to what

The Marso Unreal plugin runs its own MCP server inside the Unreal editor. Your agent connects to that server on your computer. The Unreal skills (`marso-unreal-setup`, `marso-unreal-level`, `marso-unreal-library`, `marso-unreal-set-piece`, `marso-unreal-blockout`, `marso-unreal-stage`) use it to read the level, import Marso library assets, place them and set pieces, fill a blocked-out level, and light and shoot it as stills.

Assets are made in Blender: generation, modelling and Retexture use the Blender skills. Unreal is where they are placed and arranged.

## Without the plugin

One skill works in any Unreal project: `marso-blender-to-unreal` takes one Blender model with its PBR maps into Unreal as a Static Mesh with materials. Its plain route uses Blender's FBX export and Unreal's own Python Editor Script Plugin, so it needs no Marso Unreal plugin. Your agent needs a way to run Python in the Unreal editor; without one, it gives you one line to type into the editor's console.

> Send the lantern in my Blender scene to my Unreal project under /Game/Props, and check how it arrived.

## Connect by hand

1. Open your project in Unreal Engine 5.7 and press the **Marso** button on the toolbar.
2. Under **Agents on this computer**, the line reads `MCP on 127.0.0.1:<port>` when the server is running. If it reads `Agent servers off`, press **Start**.
3. Press **Connect an agent...**. It shows ready-made entries for Claude Code (a command or a `.mcp.json` entry) and Claude Desktop, with your project's port and access token filled in. Claude Desktop's entry runs a small bridge through `npx`, so it needs Node.js.
4. For another agent, add an MCP server that uses HTTP at `http://127.0.0.1:<port>/mcp` with the header `Authorization: Bearer <token>`. The token belongs to your Unreal project and is kept in `<Project>/Saved/Marso/mcp_token.txt`. Treat it as a password.
5. Restart your agent, then ask:

> Use marso-unreal-setup to connect to Marso in my Unreal project and check it without spending credits. Tell me what is ready and what is missing.

The agent reports the Marso Unreal plugin and Unreal versions, the open level, whether your API key is set (never the key itself), and whether your Marso account and projects answer.

## When it does not connect

- **Two editors open:** the second takes the next free port (9888, and so on). Use the port shown under **Agents on this computer** in the editor you mean.
- **Another project:** each Unreal project has its own token. Give the agent the open project's token.
- **No Marso button:** the Marso Unreal plugin is not installed or not enabled in this project. Check the project's `Plugins` folder and Edit > Plugins.
- **No API key:** create one at [marso.app/dashboard/api-keys](https://marso.app/dashboard/api-keys) and enter it in Editor Preferences > Plugins > Marso, press **Save**, then **Test connection**.

`marso-unreal-setup` works through these checks with you.

## Compatibility

Checked against the Marso Unreal plugin's source for Unreal Engine 5.7 on Windows, and run live with an agent; see [compatibility](compatibility.md#unreal-engine-beta) for the build and what was run, and [Unreal setup](compatibility.md#unreal-setup) for the install runs.
