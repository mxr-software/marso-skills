# Connect the host to the Blender MCP

Use the `command` from the `check` report's `mcp_server`, which is `<uv> --directory <server folder>/mcp run blender-mcp`. `<uv>` is the full path of `uv` from `mcp_server.uv`. Name the server `blender`.

## Before adding it

- `mcp_server.uv` must hold a path. If it is empty, [install uv](installation.md#install-uv-and-git) and run `check` again.
- When the Blender is in WSL and the host runs on Windows, use `mcp_server.command_from_windows` instead: the same command behind `wsl.exe -d <distro> -e`. Blender, `uv` and the server must be on one side ([Blender in WSL](installation.md#blender-in-wsl)).
- Register the full path, not a bare `uv`: the host was started before `uv` was installed, and may not have it on its PATH even after a restart.
- List the host's servers first. If a `blender` entry already runs Blender Lab's `blender-mcp`, keep it. If it runs something else, ask which to keep; with nobody to answer, keep it and report the clash.

## By host

| Host | Add it | Check it |
| --- | --- | --- |
| Claude Code | `claude mcp add --scope user blender -- <uv> --directory <server folder>/mcp run blender-mcp` | `claude mcp list` shows `blender` |
| Codex | `codex mcp add blender -- <uv> --directory <server folder>/mcp run blender-mcp` | `codex mcp list` shows `blender` |
| Claude desktop app | The user opens **Settings → Extensions**, finds **Blender** by Blender Lab and installs it. Its Code tab uses it too. | The extension shows as enabled |
| Another host with MCP | Add a stdio server named `blender` with that command and arguments to its MCP configuration, as its documentation describes. | Its server list shows `blender` |

For a host that takes a JSON file, the entry is:

```json
{"mcpServers": {"blender": {"command": "<uv>", "args": ["--directory", "<server folder>/mcp", "run", "blender-mcp"]}}}
```

Write the real `uv` path and folder from the report; some hosts do not expand `~` or `$HOME`. Quote a path that holds a space, and double each backslash inside JSON.

A home folder such as `C:\Users\First Last` puts a space in both paths. In a command, quote each one:

```text
claude mcp add --scope user blender -- "C:\Users\First Last\.local\bin\uv.exe" --directory "C:\Users\First Last\blender_mcp\mcp" run blender-mcp
```

In a bash shell use forward slashes inside the quotes, since bash drops a bare backslash. After adding, read the entry back (`claude mcp get blender`, `codex mcp list`) and check the command starts with the `uv` path and still holds `--directory`.

## After adding it

- The tools appear in a new session or after the host restarts. Say so, carry on with the API key, and say it again as the last line of the report.
- The first start downloads the server's Python packages, so the first call can take a minute.
- With Blender open, the first Blender MCP call proves the link. If it cannot connect, the Blender MCP add-on's preferences show whether its server is running and on which port.
- Keep one Blender open while the agent works. Two Blenders on port 9876 do not report a clash, and the agent can reach either. To use two, give each a port in its Blender MCP preferences and set the same `BLENDER_MCP_PORT` in the matching server entry's environment. Claude's Blender extension has no port setting, so keep 9876 with it.
