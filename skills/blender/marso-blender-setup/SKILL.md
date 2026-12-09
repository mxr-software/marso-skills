---
name: marso-blender-setup
description: "Use when setting up Blender for Marso (first install, the Blender MCP, the add-on, its settings or API key), updating the add-on, or fixing a missing panel or broken connection."
license: Apache-2.0
---

# Set up Blender for Marso

## Overview

This skill gets a user's Blender ready for every Marso skill, doing as much as it can itself. It installs and turns on:

- Blender 5.2.x, when no 5.2.x is installed, beside any older or newer Blender and after the user agrees;
- `uv` (by Astral) and Git, which the Blender MCP server needs;
- the official Blender MCP: its Blender add-on (with Auto Start) and its server, registered with the host;
- Blender's **Allow Online Access**;
- the Marso add-on, with its Cache Path and Downloads Path set, and **Connect to Marso Agents**, **Allow Control Server** and **Start With Blender** on.

The user does one thing: create a Marso API key and paste it into Blender. The skill walks them through it and waits for "next".

It keeps what the user already has: an installed copy, chosen folders, a key, an endpoint, a port. It never asks for the key in chat, never prints it, and never generates or imports an asset. Marso work then runs through the Blender MCP and the add-on. Updates and repairs are in [Update or repair](#update-or-repair).

`scripts/setup_blender.py` does the Blender side. Run it with Blender's own Python from a shell; run `check` and `apply` while no Blender window is open:

```text
<blender> --background --python <skill>/scripts/setup_blender.py -- check
```

It prints one line starting `SETUP_JSON ` with a JSON report: `missing` lists what is left, `actions` what it changed, `problems` what stopped it, and `ready` is true when nothing is left. `<blender>` is the full path of a Blender 5.2.x executable, found in [Check](#1-check-what-is-there). Marso is set up on Blender 5.2.x only: on any other version the report holds `missing: ["blender_version"]` and nothing else. Paths here hold spaces: quote every path in a command ([how, for each shell](references/installation.md#install-blender)).

## Quick reference

| Request | Do this | Read first |
| --- | --- | --- |
| Set up Blender for Marso, or "connect you to Marso" | All of [Check](#1-check-what-is-there) to [Verify and report](#5-verify-and-report) | [installation](references/installation.md) |
| No Blender, or only a version other than 5.2.x | [Check](#1-check-what-is-there), step 1 | [find Blender](references/installation.md#find-blender), [install Blender](references/installation.md#install-blender) |
| The computer has WSL (Blender may be on the Linux side, the Windows side or both) | [Check](#1-check-what-is-there), step 1 | [Blender in WSL](references/installation.md#blender-in-wsl) |
| `uv` or Git is missing | [Install and set up](#2-install-and-set-up-blender), step 2 | [install uv and Git](references/installation.md#install-uv-and-git) |
| Only check a setup | [Check](#1-check-what-is-there), then [Verify and report](#5-verify-and-report) | nothing |
| The host cannot see Blender | [Connect the host](#3-connect-the-host-to-the-blender-mcp) | [connect the host](references/connect-agent.md) |
| No API key, or the key is refused | [Get the API key](#4-get-the-api-key) | [API key](references/api-key.md) |
| Settings, folders, project destination | [configuration](references/configuration.md) | nothing |
| Update the add-on | [updates](references/updates.md) | nothing |
| Something is broken | [troubleshooting](references/troubleshooting.md) | nothing |

## 1. Check what is there

1. [Find every installed Blender](references/installation.md#find-blender) and take the newest 5.2.x. A `blender` on the PATH counts only if `--version` says 5.2.x. On Windows, also look inside WSL (`wsl.exe -l -q`); inside WSL, also look on the Windows side: a 5.2.x on the other side is used where it is, and the wrong version on this side is no reason to install another ([Blender in WSL](references/installation.md#blender-in-wsl)). If there is no 5.2.x on either side, [install Blender](references/installation.md#install-blender) 5.2.x after the user agrees, and use that executable by its full path from here on. With nobody to answer, install nothing: report which versions are there, that Blender 5.2.x is needed, and stop.
2. Run `check`. Read `missing`, `problems` and the versions.
   - `missing: ["blender_version"]`: this executable is not 5.2.x. Go back to step 1; do not run `apply` on it.
   - `problems` names a Microsoft Store, snap or Flatpak copy: such a copy keeps its files in a sandbox. Install the standard 5.2.x beside it (step 1) and use that.
3. If `problems` names two copies of an add-on, stop and ask the user which to keep ([troubleshooting](references/troubleshooting.md)). With nobody to answer, report both copies and change nothing.
4. If `ready` is true, go to [Verify and report](#5-verify-and-report).

Done when the `check` report is recorded.

## 2. Install and set up Blender

1. If `blender_running` lists a process, ask the user to save their work and close Blender: Blender saves its own preferences when it quits and would undo these changes. With nobody to answer, stop and report that Blender must be closed first. `apply` refuses while a Blender runs; add `--allow-open` only after the user confirms no Blender window is open (a background render, for example).
2. Tell the user, in one message, everything this setup downloads, and wait for one yes:
   - the Marso add-on from `marso.app`;
   - Blender Lab's MCP add-on and server from `projects.blender.org`;
   - `uv` and Git, when `mcp_server.uv` or `mcp_server.git` is empty.

   Then [install uv and Git](references/installation.md#install-uv-and-git), whichever is missing, and run `check` again: `mcp_server.uv` must hold a full path. With nobody to answer, install `uv` (it needs no administrator rights) and report anything that does.
3. Run `apply`, adding `--cache` and `--downloads` only for folders the user named; a named folder fills only an empty setting, and `problems` says when one was kept. It does only what `check` found missing:
   - installs whichever add-on is missing and turns on Online Access;
   - sets each empty folder to `Documents/Marso/Cache` or `Documents/Marso/Downloads`;
   - turns on the three Marso switches and the Blender MCP's Auto Start;
   - downloads the Blender MCP server to `~/blender_mcp`, then saves the preferences.
4. Read the new report. Each item left in `missing` other than `api_key` needs [troubleshooting](references/troubleshooting.md); `problems` gives the exact error. `git` or `uv` still in `missing` means step 2 did not finish: install it, then run `apply` again. With nobody to answer and Git needing administrator rights, report it and skip [Connect the host](#3-connect-the-host-to-the-blender-mcp).

Done when `missing` holds at most `api_key` (or `git` and `mcp_server` with the reason reported), and each `actions` line is recorded.

## 3. Connect the host to the Blender MCP

When `mcp_server.present` is true and `mcp_server.uv` holds a path, register the server in `mcp_server.command` with the host you are running in, under the name `blender`, as [connect the host](references/connect-agent.md) shows. Use the command exactly as reported: it starts with the full path of `uv`, so it works in a host whose PATH does not have `uv` yet. For a Blender in WSL and a host on Windows, register `mcp_server.command_from_windows` instead.

The host loads new tools only in a new session or after a restart. Carry on with the key meanwhile; the Blender MCP check happens in [Verify and report](#5-verify-and-report).

Done when the host's server list shows `blender` with that command, or the report names the step left to the user.

## 4. Get the API key

1. Start Blender on the Marso preferences as a detached process, without `--background`, so the shell returns: `<blender> --python <skill>/scripts/setup_blender.py -- open-prefs`. Elsewhere than Windows, end the line with ` &`. On Windows use `Start-Process -FilePath "<blender>" -ArgumentList '--python', '"<skill>\scripts\setup_blender.py"', '--', 'open-prefs'`; the inner double quotes keep a script path with a space whole. Blender opens with Preferences showing the Marso add-on, and its MCP and Control Server start by themselves.
2. Give the user the steps in [API key](references/api-key.md): open `https://marso.app/dashboard/api-keys` (sign in or sign up there), create a key, paste it into **API Key**, save the preferences, then click **Connect** under **Agent Connection**. End with: "Say **next** when the key is in."
3. Stop and wait. With nobody to answer, finish the report with "API key: waiting for the user" and stop.
4. If the user pastes a key into the chat, do not store or repeat it. Ask them to paste it into Blender instead, and to delete that key and make a new one if the chat is shared.

Done when the user says the key is in, or the report says the key is awaited.

## 5. Verify and report

1. Run `verify` (Blender may stay open; it only reads the saved preferences). Pass the same `--uv`, `--git` and `--server-dir` as before, if any were used. It adds `api_key`: `valid`, `refused`, `offline`, `unreachable`, `incompatible` or `no_key`. Only `valid` passes. For `no_key`, the key was not saved: ask the user to use **Save Preferences** and say next again. For `refused`, see [API key](references/api-key.md). With nobody to answer, report the `api_key` status and stop.
2. When the host has the Blender MCP tools, read the scene's name and Blender version through them, to prove they reach this Blender. Then, through an authorised Blender Python tool, find the enabled Marso module in `bpy.context.preferences.addons` (it may be `bl_ext.<repository>.marso`; do not assume `import marso`). Import its `bridge.commands`, read `all_commands()` and the command's `describe()` schema, then call `execute(name, params)`: run `get_configuration` and check `online_access`, `api_key_set` and `storage_configured`.
3. When the tools are not there yet, tell the user to start a new session (or restart the host) and say "check my Marso setup"; this skill then repeats [Check](#1-check-what-is-there) and this step.
4. Report:
   - the Blender, Marso and Blender MCP versions, and each change made; on a computer with WSL, which side was set up and which Blender on the other side was left alone;
   - the folders, and where the Blender MCP server is;
   - the key status (never the key), and whether the Blender MCP reached Blender;
   - the Agent Connection state, from the add-on panel's **Agents connected** line;
   - what the user still has to do. Note that the Control Server has no token, so any program on this computer can control Blender; the user can set one with the regenerate button next to **Token** in the add-on's preferences.
   - last line, whenever this run registered the server or installed `uv`: "Start a new session (or restart this app) so the Blender tools load."

When setup runs as part of an asset or scene task, also save this report as `setup-report.md` in the task's run folder.

Done when `verify` reports `ready` true and the Blender MCP reached this Blender, or the report names each step still open and who does it.

## Update or repair

- **Update the add-on:** follow [updates](references/updates.md), then run [Verify and report](#5-verify-and-report).
- **A fault:** read [troubleshooting](references/troubleshooting.md). Run `check` first; it names what is wrong without changing anything.
- **A settings question or the Studio project for a task:** see [configuration](references/configuration.md).

Done when the fault or update is resolved and verified, or the report names the exact remaining blocker.

## Worked example: a new Windows PC, from Claude Code

1. The user types `/marso-blender-setup`. The only Blender is 4.5, which is also the `blender` on the PATH. The agent says Marso needs Blender 5.2.x and that it will install 5.2.3 beside 4.5; the user says yes. `winget install ... --version 5.2.3` finishes, and `C:\Program Files\Blender Foundation\Blender 5.2\blender.exe --version` answers 5.2.3.
2. `check` reports `missing`: `online_access`, `marso_addon`, `mcp_addon`, `mcp_server`, `uv`; `blender_running` is empty. The agent lists the downloads (the Marso add-on, Blender Lab's MCP, `uv`) and the user says yes. It installs `uv` with winget, and `check` now shows `mcp_server.uv` as `C:\Users\<user>\AppData\Local\Microsoft\WinGet\Links\uv.exe`.
3. `apply` lists ten actions and leaves `missing: ["api_key"]`. The folders are `C:\Users\<user>\Documents\Marso\Cache` and `...\Downloads`.
4. The agent runs `claude mcp add --scope user blender -- <the reported command>`, which starts with that full `uv.exe` path, and `claude mcp list` shows `blender`.
5. It starts Blender with `open-prefs`, gives the steps with `https://marso.app/dashboard/api-keys`, and ends "Say next when the key is in." The user pastes the key into Blender, saves the preferences and types "next".
6. `verify` reports `api_key: valid` and `ready: true`. The host has no Blender tools yet, so the agent asks the user to start a new session and say "check my Marso setup".
7. In the new session, the Blender MCP returns the scene name and `get_configuration` shows `api_key_set: true`. The report lists versions, folders, the token note, and nothing left to do.

## Common mistakes

- Installing Blender without asking, or with nobody to answer: say what will be installed and wait for a yes.
- Setting up a Blender that is not 5.2.x because it is the one on the PATH, or installing "the newest Blender": find or install 5.2.x and call it by its full path.
- On a computer with WSL, looking on one side only, or installing Blender on Windows when 5.2.x is already in WSL: check both sides, and keep Blender, `uv`, Git and the server on the side that has it.
- Registering the server as a bare `uv`: use `mcp_server.command`, which holds the full path.
- Asking for the API key in chat, or storing one pasted there: the user pastes it into Blender's **API Key** field.
- Running `apply` with Blender open: ask the user to save and close Blender first.
- Replacing folders, a key or an endpoint the user already set: `apply` fills only empty settings; keep it that way.
- Installing Marso again when a copy is only disabled, or enabling two copies: `check` shows every copy; enable the one there.
- Calling setup finished on a stored key: only `verify` reporting `valid` proves it.
- Waiting for the host restart before the key: carry on, and check the Blender MCP in the next session.
- Generating or importing an asset to test the setup: `verify` and `get_configuration` spend nothing.
