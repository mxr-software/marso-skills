# Connecting a host

The Marso Unreal plugin's MCP server speaks MCP over HTTP:

- URL: `http://127.0.0.1:<port>/mcp`. Before connecting, read the port from the line under **Agents on this computer** in the Marso tab (`MCP on 127.0.0.1:<port>`); once connected, `servers.port` in `marso_state` gives it. It is 9887 unless changed or busy.
- Header: `Authorization: Bearer <token>`, where the token is the open Unreal project's, mirrored to `<Project>/Saved/Marso/mcp_token.txt`.

The server accepts connections from this computer only. A host running elsewhere, such as a chat in a web browser, cannot reach it.

The token is a secret. The user pastes it, or the host reads it from an environment variable; it never appears in chat or a log.

**Connect an agent...**, under **Agents on this computer**, starts the server if it is off. It shows three ready-made entries with the port and token filled in: a one-line command for Claude Code, a `.mcp.json` entry for Claude Code or Cursor, and an entry for Claude Desktop. The user copies the one for their host.

## Claude Code

Run `scripts/setup_unreal.py connect --project <project> --host claude-code`. It reads the port the server last used and the project's token file, and registers the server as `marso-unreal` for the user, without printing the token. It needs the project open in Unreal with the server answering (`server.listening` true in `check`), and the `claude` command on the PATH.

- `--scope local` registers it for the current folder only; `--name` gives it another name.
- If the host already has a server of that name, `connect` stops. Ask the user before running it again with `--replace`.
- `host.registered` true in the report means the host accepted it. The tools appear in a new session.
- If the server later moves to another port, run `connect` again with `--replace`, after asking.

Without a shell, the user runs the one-line command from **Connect an agent...** in a terminal, or adds the `.mcp.json` entry to the project. The command has this form:

```text
claude mcp add --transport http marso-unreal http://127.0.0.1:<port>/mcp --header "Authorization: Bearer <token>"
```

## Claude Desktop

Claude Desktop reaches the server through a local bridge. The entry **Connect an agent...** shows for it runs `mcp-remote` through `npx`, so Node.js must be installed. The user adds that entry to Claude Desktop's MCP settings and restarts it.

## Codex

Add the server to Codex's `config.toml` and keep the token in an environment variable:

```toml
[mcp_servers.marso-unreal]
url = "http://127.0.0.1:<port>/mcp"
bearer_token_env_var = "MARSO_UNREAL_TOKEN"
startup_timeout_sec = 60
tool_timeout_sec = 120
```

Set `MARSO_UNREAL_TOKEN` from the token file in the shell that starts Codex. In PowerShell:

```powershell
$env:MARSO_UNREAL_TOKEN = (Get-Content -Raw "<Project>\Saved\Marso\mcp_token.txt").Trim()
```

`<port>` is `server.port` from `check`, read while the project is open; do not assume 9887. Start a new Codex session afterwards.

## Other hosts

A host that supports MCP servers over HTTP with a custom request header connects with the URL and header above, under the server name `marso-unreal`. After adding it, restart or reload the host's servers and call `marso_state`.
