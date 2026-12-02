# Connect the host to the Blender MCP

Use the `command` from the `check` report's `mcp_server`, which is `uv --directory <server folder>/mcp run blender-mcp`. Name the server `blender`.

## Before adding it

- Run `uv --version`. If `uv` is missing, ask the user before installing it from `https://docs.astral.sh/uv/getting-started/installation/`; after installing, open a new shell so it is on the PATH. With nobody to answer, report the missing `uv` and the command to add later.
- List the host's servers first. If a `blender` entry already runs Blender Lab's `blender-mcp`, keep it. If it runs something else, ask which to keep; with nobody to answer, keep it and report the clash.

## By host

| Host | Add it | Check it |
| --- | --- | --- |
| Claude Code | `claude mcp add --scope user blender -- uv --directory <server folder>/mcp run blender-mcp` | `claude mcp list` shows `blender` |
| Codex | `codex mcp add blender -- uv --directory <server folder>/mcp run blender-mcp` | `codex mcp list` shows `blender` |
| Claude desktop app | The user opens **Settings → Extensions**, finds **Blender** by Blender Lab and installs it. Its Code tab uses it too. | The extension shows as enabled |
| Another host with MCP | Add a stdio server named `blender` with that command and arguments to its MCP configuration, as its documentation describes. | Its server list shows `blender` |

For a host that takes a JSON file, the entry is:

```json
{"mcpServers": {"blender": {"command": "uv", "args": ["--directory", "<server folder>/mcp", "run", "blender-mcp"]}}}
```

Write the real folder from the report; some hosts do not expand `~` or `$HOME`.

## After adding it

- The tools appear in a new session or after the host restarts. Say so, and carry on with the API key.
- The first start downloads the server's Python packages, so the first call can take a minute.
- With Blender open, the first Blender MCP call proves the link. If it cannot connect, the Blender MCP add-on's preferences show whether its server is running and on which port.
- Keep one Blender open while the agent works. Two Blenders on port 9876 do not report a clash, and the agent can reach either. To use two, give each a port in its Blender MCP preferences and set the same `BLENDER_MCP_PORT` in the matching server entry's environment. Claude's Blender extension has no port setting, so keep 9876 with it.
