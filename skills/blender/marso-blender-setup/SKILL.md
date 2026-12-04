---
name: marso-blender-setup
description: "Use when setting up Blender for Marso (first install, the Blender MCP, the add-on, its settings or API key), updating the add-on, or fixing a missing panel or broken connection."
license: Apache-2.0
---

# Set up Blender for Marso

## Overview

This skill gets a user's Blender ready for every Marso skill, doing as much as it can itself. It installs and turns on:

- Blender itself, when it is missing or older than 5.2, after the user agrees;
- the official Blender MCP: its Blender add-on (with Auto Start) and its server, registered with the host;
- Blender's **Allow Online Access**;
- the Marso add-on, with its Cache Path and Downloads Path set, and **Connect to Marso Agents**, **Allow Control Server** and **Start With Blender** on.

The user does one thing: create a Marso API key and paste it into Blender. The skill walks them through it and waits for "next".

It keeps what the user already has: an installed copy, chosen folders, a key, an endpoint, a port. It never asks for the key in chat, never prints it, and never generates or imports an asset. Marso work then runs through the Blender MCP and the add-on. Updates and repairs are in [Update or repair](#update-or-repair).

`scripts/setup_blender.py` does the Blender side. Run it with Blender's own Python from a shell; run `check` and `apply` while no Blender window is open:

```text
<blender> --background --python <skill>/scripts/setup_blender.py -- check
```

It prints one line starting `SETUP_JSON ` with a JSON report: `missing` lists what is left, `actions` what it changed, `problems` what stopped it, and `ready` is true when nothing is left. `<blender>` is the Blender executable: `blender` on the PATH; on Windows, `C:\Program Files\Blender Foundation\Blender <version>\blender.exe`; on macOS, `/Applications/Blender.app/Contents/MacOS/Blender`.

## Quick reference

| Request | Do this | Read first |
| --- | --- | --- |
| Set up Blender for Marso, or "connect you to Marso" | All of [Check](#1-check-what-is-there) to [Verify and report](#5-verify-and-report) | [installation](references/installation.md) |
| Blender is missing or older than 5.2 | [Check](#1-check-what-is-there), step 1 | [install Blender](references/installation.md#install-blender) |
| Only check a setup | [Check](#1-check-what-is-there), then [Verify and report](#5-verify-and-report) | nothing |
| The host cannot see Blender | [Connect the host](#3-connect-the-host-to-the-blender-mcp) | [connect the host](references/connect-agent.md) |
| No API key, or the key is refused | [Get the API key](#4-get-the-api-key) | [API key](references/api-key.md) |
| Settings, folders, project destination | [configuration](references/configuration.md) | nothing |
| Update the add-on | [updates](references/updates.md) | nothing |
| Something is broken | [troubleshooting](references/troubleshooting.md) | nothing |

## 1. Check what is there

1. Find the Blender executable: `blender` on the PATH, else the newest `Blender <version>` folder in the default place. If there is none, or `check` reports Blender older than 5.2, [install Blender](references/installation.md#install-blender) after the user agrees, then use the new executable. With nobody to answer, install nothing: report that Blender 5.2 or later is needed and stop.
2. Run `check`. Read `missing`, `problems` and the versions.
3. If `problems` names two copies of an add-on, stop and ask the user which to keep ([troubleshooting](references/troubleshooting.md)). With nobody to answer, report both copies and change nothing.
4. If `ready` is true, go to [Verify and report](#5-verify-and-report).

Done when the `check` report is recorded.

## 2. Install and set up Blender

1. If a Blender window is open, ask the user to save their work and close Blender: Blender saves its own preferences when it quits and would undo these changes. With nobody to answer, stop and report that Blender must be closed first.
2. Tell the user what `apply` downloads: the Marso add-on from `marso.app`, and Blender Lab's MCP add-on and server from `projects.blender.org`.
3. Run `apply`, adding `--cache` and `--downloads` only for folders the user named; a named folder fills only an empty setting, and `problems` says when one was kept. It does only what `check` found missing:
   - installs whichever add-on is missing and turns on Online Access;
   - sets each empty folder to `Documents/Marso/Cache` or `Documents/Marso/Downloads`;
   - turns on the three Marso switches and the Blender MCP's Auto Start;
   - downloads the Blender MCP server to `~/blender_mcp`, then saves the preferences.
4. Read the new report. Each item left in `missing` other than `api_key` or `uv` needs [troubleshooting](references/troubleshooting.md); `problems` gives the exact error. If `mcp_server` is missing because `git` is not installed, ask before installing it, then run `apply` again; with nobody to answer, report it and skip [Connect the host](#3-connect-the-host-to-the-blender-mcp).

Done when `missing` holds at most `api_key` and `uv` (or `mcp_server` with its reason reported), and each `actions` line is recorded.

## 3. Connect the host to the Blender MCP

When `mcp_server.present` is true, register the server in `mcp_server.command` with the host you are running in, under the name `blender`, as [connect the host](references/connect-agent.md) shows. It needs `uv`; if `uv` is missing, ask before installing it. With nobody to answer, skip this step and report the command for the user to add.

The host loads new tools only in a new session or after a restart. Carry on with the key meanwhile; the Blender MCP check happens in [Verify and report](#5-verify-and-report).

Done when the host's server list shows `blender` with that command, or the report names the step left to the user.

## 4. Get the API key

1. Start Blender on the Marso preferences as a detached process, without `--background`, so the shell returns: `<blender> --python <skill>/scripts/setup_blender.py -- open-prefs` (on Windows through `Start-Process`; elsewhere end the line with ` &`). Blender opens with Preferences showing the Marso add-on, and its MCP and Control Server start by themselves.
2. Give the user the steps in [API key](references/api-key.md): create or sign in to a marso.app account, create a key, paste it into **API Key**, save the preferences, then click **Connect** under **Agent Connection**. End with: "Say **next** when the key is in."
3. Stop and wait. With nobody to answer, finish the report with "API key: waiting for the user" and stop.
4. If the user pastes a key into the chat, do not store or repeat it. Ask them to paste it into Blender instead, and to delete that key and make a new one if the chat is shared.

Done when the user says the key is in, or the report says the key is awaited.

## 5. Verify and report

1. Run `verify` (Blender may stay open; it only reads the saved preferences). It adds `api_key`: `valid`, `refused`, `offline`, `unreachable` or `no_key`. Only `valid` passes. For `no_key`, the key was not saved: ask the user to use **Save Preferences** and say next again. For `refused`, see [API key](references/api-key.md). With nobody to answer, report the `api_key` status and stop.
2. When the host has the Blender MCP tools, read the scene's name and Blender version through them, to prove they reach this Blender. Then, through an authorised Blender Python tool, find the enabled Marso module in `bpy.context.preferences.addons` (it may be `bl_ext.<repository>.marso`; do not assume `import marso`). Import its `bridge.commands`, read `all_commands()` and the command's `describe()` schema, then call `execute(name, params)`: run `get_configuration` and check `online_access`, `api_key_set` and `storage_configured`.
3. When the tools are not there yet, tell the user to start a new session (or restart the host) and say "check my Marso setup"; this skill then repeats [Check](#1-check-what-is-there) and this step.
4. Report:
   - the Blender, Marso and Blender MCP versions, and each change made;
   - the folders, and where the Blender MCP server is;
   - the key status (never the key), and whether the Blender MCP reached Blender;
   - the Agent Connection state, from the add-on panel's **Agents connected** line;
   - what the user still has to do. Note that the Control Server has no token, so any program on this computer can control Blender; the user can set one with the regenerate button next to **Token** in the add-on's preferences.

When setup runs as part of an asset or scene task, also save this report as `setup-report.md` in the task's run folder.

Done when `verify` reports `ready` true and the Blender MCP reached this Blender, or the report names each step still open and who does it.

## Update or repair

- **Update the add-on:** follow [updates](references/updates.md), then run [Verify and report](#5-verify-and-report).
- **A fault:** read [troubleshooting](references/troubleshooting.md). Run `check` first; it names what is wrong without changing anything.
- **A settings question or the Studio project for a task:** see [configuration](references/configuration.md).

Done when the fault or update is resolved and verified, or the report names the exact remaining blocker.

## Worked example: a new Windows PC, from Claude Code

1. The user types `/marso-blender-setup`. `where blender` finds nothing; `C:\Program Files\Blender Foundation\Blender 5.2\blender.exe` exists. No Blender window is open.
2. `check` reports `missing`: `online_access`, `marso_addon`, `mcp_addon`, `mcp_server`. The agent says it will download the Marso add-on and Blender Lab's MCP, then runs `apply`.
3. The new report lists ten actions and `missing: ["api_key"]`. The folders are `C:\Users\<user>\Documents\Marso\Cache` and `...\Downloads`.
4. `uv --version` answers. The agent runs `claude mcp add --scope user blender -- uv --directory C:\Users\<user>\blender_mcp\mcp run blender-mcp`, and `claude mcp list` shows `blender`.
5. It starts Blender with `open-prefs`, gives the marso.app steps, and ends "Say next when the key is in." The user pastes the key into Blender, saves the preferences and types "next".
6. `verify` reports `api_key: valid` and `ready: true`. The host has no Blender tools yet, so the agent asks the user to start a new session and say "check my Marso setup".
7. In the new session, the Blender MCP returns the scene name and `get_configuration` shows `api_key_set: true`. The report lists versions, folders, the token note, and nothing left to do.

## Common mistakes

- Installing Blender without asking, or with nobody to answer: say what will be installed and wait for a yes.
- Asking for the API key in chat, or storing one pasted there: the user pastes it into Blender's **API Key** field.
- Running `apply` with Blender open: ask the user to save and close Blender first.
- Replacing folders, a key or an endpoint the user already set: `apply` fills only empty settings; keep it that way.
- Installing Marso again when a copy is only disabled, or enabling two copies: `check` shows every copy; enable the one there.
- Calling setup finished on a stored key: only `verify` reporting `valid` proves it.
- Waiting for the host restart before the key: carry on, and check the Blender MCP in the next session.
- Generating or importing an asset to test the setup: `verify` and `get_configuration` spend nothing.
