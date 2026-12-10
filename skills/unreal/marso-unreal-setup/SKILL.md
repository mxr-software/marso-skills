---
name: marso-unreal-setup
description: "Use when setting up Unreal Engine for Marso (installing or updating the Marso Unreal plugin, connecting an agent, the API key), checking the connection, or fixing a fault."
license: Apache-2.0
---

# Set up Unreal Engine for Marso

## Overview

This skill gets one Unreal project ready for every Marso Unreal skill, doing as much as it can itself:

- installs the Marso Unreal plugin (beta) into the project's `Plugins` folder, or updates it, from the release page `https://marso.app/plugins/unreal`;
- opens the project, where the Marso Unreal plugin starts its own MCP server;
- connects the host to that server;
- checks the connection, the Marso account and the project without spending credits, and fixes connection faults.

Unreal Engine must already be installed: the skill checks that first and stops when it is not. The user does two things: closes the Unreal editor before an install, and pastes a Marso API key into the editor. The skill walks them through both and waits for "next".

Hard rules:

- **Unreal Engine first.** Before anything else, confirm an Unreal Engine the Marso Unreal plugin is built for is installed. With none, say which version is needed and stop: nothing is downloaded, opened or connected.
- **The release page is the only source.** The ZIP's name and address change with every release, so read the page each time through `scripts/setup_unreal.py`. Never keep, guess or reuse a ZIP address.
- **Windows and the page's engine only.** The Marso Unreal plugin is built for Windows 64-bit and for the Unreal Engine version the page names. Report any other system or engine and install nothing. This skill never installs or changes Unreal Engine itself, and never changes a project's engine version.
- **One project, and only its `Plugins` folder.** The skill keeps the project's content, settings and open level as they are. An update keeps the old copy.
- **Secrets stay hidden.** Never show the MCP token or the API key in chat, logs or screenshots; report only whether each is set and where it comes from.

Level work after setup belongs to `marso-unreal-level`, and library work to `marso-unreal-library`, each when installed. Without them, hand back a checked connection and name what is left.

`scripts/setup_unreal.py` does the work on disk. Run it from a shell with the Python that ships inside Unreal Engine, `<engine>\Engine\Binaries\ThirdParty\Python3\Win64\python.exe`; [step 1](#1-check-what-is-there) finds `<engine>`. A `python` 3.9 or later on the PATH works too, but do not count on one being there:

```text
<python> <skill>/scripts/setup_unreal.py check --project <project>
```

`<project>` is the `.uproject` file or its folder. Each mode prints one line starting `SETUP_JSON ` with a JSON report: `missing` lists what is left, `actions` what it changed, `problems` what stopped it, `notes` what it left alone or wants passed on, and `ready` is true when nothing is left.

## Quick reference

| Request | Do this | Read first |
| --- | --- | --- |
| Any Unreal request in a new session | [Find the Marso Unreal plugin](#find-the-marso-unreal-plugin) | nothing |
| Is Unreal Engine installed? | [Check](#1-check-what-is-there), step 1 | nothing |
| Set up Unreal for Marso, or install the Marso Unreal plugin | All of [Check](#1-check-what-is-there) to [Check without spending](#5-check-without-spending) | [installation](references/installation.md) |
| Update the Marso Unreal plugin | [Install or update](#2-install-or-update-the-plugin) with `--update` | [installation](references/installation.md) |
| The host has no Marso Unreal tools | [Connect the host](#3-open-the-project-and-connect-the-host) | [hosts](references/hosts.md) |
| No API key, or the key is refused | [Get the API key](#4-get-the-api-key) | nothing |
| Is everything working? | [Check without spending](#5-check-without-spending) | nothing |
| No answer, refused token, no Marso tab, folder problems | [Fix a fault](#fix-a-fault) | [faults](references/faults.md) |

## Find the Marso Unreal plugin

Through the Marso Unreal plugin's MCP tools, call `marso_state` first. Find a command with `marso_search` and read its schema with `marso_describe`, then run it with `marso_run`. A command that returns `job_id` runs in the background: wait with `marso_wait`, at most 50 seconds a call, and never resubmit on a timeout.

1. If `marso_state` answers, go to [Check without spending](#5-check-without-spending).
2. If the tools exist but get no answer or are refused: [Fix a fault](#fix-a-fault).
3. If the host has no Marso Unreal tools, start at [Check what is there](#1-check-what-is-there). Reach the server only through the host's MCP tools; never call its URL yourself, which bypasses the host's approvals.

Done when `marso_state` answers, or the next section is named.

## 1. Check what is there

1. Confirm Unreal Engine is installed, before asking for a project. On Windows, run `powershell -NoProfile -ExecutionPolicy Bypass -File "<skill>/scripts/list_engines.ps1"`. [The script](scripts/list_engines.ps1) needs no Python, prints one `ENGINE | <version> | <folder> | <python>` line for each installed engine, and ends with `ENGINES_FOUND <count>` ([details](references/installation.md#is-unreal-engine-installed)).
   - **No `ENGINES_FOUND` line:** the listing failed, which is not the same as no engine. Ask the user whether Unreal Engine is installed and where; with nobody to answer, report that the check could not run and stop.
   - **`ENGINES_FOUND 0`:** no Unreal Engine is installed. Tell the user that Marso needs Unreal Engine, in the version the page `https://marso.app/plugins/unreal` names, and that it comes from the Epic Games Launcher with their own Epic account. Ask them to install it and run setup again. Stop: install nothing, and never drive the launcher. If the user says an engine is installed somewhere unusual (built from source, or copied in), take its folder as `--engine-root`.
   - **An `ENGINE` line:** run `engines` with the `<python>` it gives (no project needed), quoting the path, which holds spaces. Each entry in `engines` has `plugin_build`: true when the release page has a build for that engine. `missing` holding `unreal_engine` means no installed engine has one: give the user the `problems` line, which names the version to install, and stop.
   - Not Windows: the Marso Unreal plugin is built for Windows 64-bit only. Say so and stop.
2. Find the project: the `.uproject` the user named, else the one in the working folder. With neither, ask which project. If the user has no project yet, they create one in the Epic Games Launcher or the Unreal editor (any template, in an engine version from step 1) and run setup again. With nobody to answer, report that no Unreal project was named and stop.
3. Run `check`. Record `project.engine`, `plugin`, `editor` and `server`, and pass on each line in `notes`. With no shell, use [the steps by hand](references/installation.md#without-a-shell-the-steps-by-hand).
4. Act on what it reports:
   - `missing` holds `unreal_engine`: no installed engine opens this project. The `problems` line names the version the project is made for and the versions installed. Give it to the user and stop; never change the project's engine version to fit.
   - `problems` says the project folder cannot be written to: the user moves the project or fixes the folder. Stop.
   - `problems` names two copies: stop and ask the user which to keep ([installation](references/installation.md#two-copies)). With nobody to answer, report both and change nothing.
   - `missing` holds `marso_plugin`: go to [Install or update](#2-install-or-update-the-plugin).
   - `missing` holds `plugin_enabled`: the project switches the plugin off by name. The user enables it in Edit > Plugins; with nobody to answer, report it and stop.
   - `missing` holds only `server`: go to [Open the project and connect the host](#3-open-the-project-and-connect-the-host).

Done when the `check` report is recorded and the next step is chosen.

## 2. Install or update the plugin

1. Run `latest --project <project>`. It reads the release page and returns `release`: the newest release with a build for the project's engine, with its `version` and `file`. The page's download is one ZIP that holds a build ZIP for each engine (`engines` lists them); `release.build` names the one for this project, and the script takes it out itself. With no build for that engine, `problems` says which engines the page offers: report it and stop. For an update, `update_available` false means the installed copy is current: say so and stop.
2. Tell the user what will be downloaded: the file named in `release`, from the link on `https://marso.app/plugins/unreal`, into this project's `Plugins` folder. A request to set up, install or update is the go-ahead. When setup started inside another task, ask first; with nobody to answer, install nothing and report what is needed.
3. If `editor.this_project` is true, or `editor.running` is not false and the project cannot be read, ask the user to save their work and close the Unreal editor: Unreal holds the plugin's files while it runs. With nobody to answer, stop and report that the editor must be closed first.
4. Run `install --project <project>`, adding `--update` only for an update. It downloads the ZIP, takes out the build for the project's engine, checks that it holds one Marso Unreal plugin with prebuilt binaries for the project's engine, and puts it at `Plugins/Marso`. With `--update` it puts the new copy where the old one was, after moving the old copy to `Saved/Marso/plugin-backup`. An update is also the fix for a copy built for another engine. Use `--zip <file>` only for a ZIP the user downloaded from the release page themselves: pass it as downloaded, without opening it. Never choose a build by hand or extract the outer ZIP into `Plugins`.
5. Read the new report. `problems` gives the exact reason for any refusal, and `notes` says when a current copy was left alone; nothing is changed in either case. If the page shows no ZIP, give the user the page address and [the steps by hand](references/installation.md#without-a-shell-the-steps-by-hand).

Done when `plugin.version` equals the release's `version` and `plugin.copies` holds one copy, or the report names what stopped the install.

## 3. Open the project and connect the host

1. Run `open --project <project>`. It starts the Unreal editor on the project as its own process. The first start with the plugin takes a few minutes. If Unreal asks to rebuild Marso, the build does not match the engine: the user answers no, and the fault goes to [Fix a fault](#fix-a-fault).
2. Run `check` again until `server.listening` is true, waiting about 30 seconds between tries, for at most ten minutes. The MCP server is on by default and starts with the editor. If the editor is up and `server` is still missing, the user opens the Marso tab (the **Marso** toolbar button) and presses **Start** under **Agents on this computer**; with no Marso button, go to [Fix a fault](#fix-a-fault). With nobody to answer, or after ten minutes without `server.listening`, report the `editor` and `server` states and the step left to the user, and stop.
3. Connect the host you are running in, as [hosts](references/hosts.md) describes. For Claude Code, `connect --project <project> --host claude-code` registers the server as `marso-unreal` from the project's token file without showing the token. It refuses until `server.listening` is true, so the port it registers is the one in use. If the host already has a `marso-unreal` server, ask before replacing it with `--replace`; with nobody to answer, keep it and report the clash.
4. The host loads new tools only in a new session or after a restart. Carry on with the key meanwhile.

A host that cannot reach `127.0.0.1` on this computer cannot use the Marso Unreal plugin's MCP server: say so and stop. Connect only through the MCP server under **Agents on this computer**; leave the Marso tab's other connection switches as they are.

Done when the host's server list shows `marso-unreal` at the port in `server.port`, or the report names the step left to the user.

## 4. Get the API key

1. Give the user these steps as one message:
   1. Open `https://marso.app/dashboard/api-keys`. Sign in, or choose **Sign up** to create an account.
   2. Create a key, name it after this computer and copy it. The full key is shown only once.
   3. In Unreal, open Edit > Editor Preferences > Plugins > Marso. Paste the key into **API key** and press **Save**, then **Test connection**.
   4. Say **next** when the key is in.
2. Stop and wait. With nobody to answer, finish the report with "API key: waiting for the user" and stop.
3. If the user pastes a key into the chat, do not store or repeat it. Ask them to paste it into Unreal instead, and to delete that key and make a new one if the chat is shared.

Done when the user says the key is in, or the report says the key is awaited.

## 5. Check without spending

When the host has no Marso Unreal tools yet, tell the user to start a new session (or restart the host) and say "check my Marso Unreal setup"; this skill then starts again at [Find the Marso Unreal plugin](#find-the-marso-unreal-plugin).

1. From `marso_state`, record:
   - `version` (the Marso Unreal plugin) and `unreal_version`;
   - `editor.project`, `editor.level_name` and whether `editor.pie_running` is true;
   - `servers.port`;
   - `configuration.api_key_set` and `configuration.api_key_source`, never the key;
   - `configuration.storage_configured`, with `storage_problem` when it is false;
   - `commands`, the number of commands this build has.
2. Run `refresh_credits`. It is a live request to Marso that needs the key and spends nothing. A finished job proves the key works; a failed one goes to [Fix a fault](#fix-a-fault).
3. Run `list_studio_projects`, then `save_to_state`. Record how many Marso projects the account has and which one Create and Retexture runs save into (none until one is chosen). An empty account is not a fault. A setup-only request creates and changes no project.
4. If the task needs a particular command, look for it with `marso_search`. If it is missing, name the command and the installed `version`, and run `latest` to see whether the release page has a newer build. Offer the update; do not install it unasked.

Done when every item above has a recorded result, and each failure names its check.

## Fix a fault

Read [faults](references/faults.md) and work through the row that matches what was seen. Check one cause at a time and call `marso_state` again after each fix.

- An Unreal editor setting changes only when the user asks for it or the fault needs it. The user enters an API key in the editor themselves.
- With nobody to answer, apply no setting change: report the symptom, the checks made and the fix that needs the user.

Done when `marso_state` answers and the failed check passes, or the report names the fault, what was checked, and the user's next action.

## Report

Report:

- the Marso Unreal plugin `version`, `unreal_version`, the Unreal project and open level;
- each change made: the file installed and where, any old copy kept and where, the server registered with the host;
- the server port, whether the key is set and its source, and the account and project checks;
- which checks were not run, and what the user still has to do;
- last line, whenever this run connected the host: "Start a new session (or restart this app) so the Marso Unreal tools load."

Never include the token or the key. When setup runs as part of another task, also save this report as `setup-report.md` in the task's run folder.

Done when the final message holds each item above, or says why it is missing.

## Worked example: a project with no plugin, from Claude Code

1. The user asks to "set up Marso in my Harbour project" and names `D:\Work\Harbour`. The host has no Marso Unreal tools. The engine listing prints one `ENGINE | 5.7.4 | C:\Program Files\Epic Games\UE_5.7 | ...python.exe` line and `ENGINES_FOUND 1`, so the agent uses that Python; `engines` shows `plugin_build` true for 5.7.4.
2. `check` reports engine 5.7.4, `missing: ["marso_plugin"]`, and `editor.this_project` true. `latest` returns a `release` for 5.7. The agent names the file and asks the user to save and close Unreal.
3. The user says it is closed. `install` downloads the ZIP from the page's link and reports `Plugins\Marso` installed, with `missing: ["server"]`.
4. `open` starts the editor. The fourth `check`, two minutes later, shows `server.listening` true on port 9887.
5. `connect --host claude-code` reports `host.registered` true. The token never appears.
6. The agent gives the four key steps and ends "Say next when the key is in." The user pastes the key in Editor Preferences, presses **Save** and **Test connection**, and types "next".
7. The agent asks for a new session. There, `marso_state` answers: `editor.project` is Harbour, `api_key_set` is true. `refresh_credits` finishes; `list_studio_projects` lists 12 projects and `save_to_state` shows none chosen, which is reported, not changed.
8. The report gives the plugin and engine versions, the file installed, port 9887, the key's source, both checks, and nothing left to do.

## Common mistakes

- Extracting the downloaded ZIP straight into `Plugins`, or picking the inner ZIP by its name alone: the download holds one build ZIP for each engine, and the wrong one does not load. `install` picks by the project's engine and checks the descriptor.
- Asking for a project, reading the release page or looking for a Python before knowing Unreal Engine is installed: list the engines first, and stop when there is none.
- Reading a failed engine listing as "no engine": only `ENGINES_FOUND 0` means none.
- Reusing a ZIP address from an earlier run, a search result or memory: run `latest`; the page's link changes with each release.
- Installing while the editor has the project open: ask the user to save and close it first.
- Installing a build for another engine, or changing the project's engine to fit: report the engines the page offers and stop.
- Installing Unreal Engine, or a second copy beside one in the engine folder: report what `check` found.
- Updating unasked because `latest` shows a newer build: offer it and wait.
- Showing the token or API key to check it: report `api_key_set` and `server.token_file` only.
- Calling the server's URL from a script when the host's tools are missing: connect the host, or report and stop.
- Testing the account with a generation: `refresh_credits` proves the key and spends nothing.
