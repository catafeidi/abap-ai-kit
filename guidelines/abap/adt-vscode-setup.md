# ABAP Development Tools for VS Code + MCP: setup on a machine

Gives every AI tool the SAP systems of a project through SAP's official ADT MCP server:
Copilot in VS Code directly, Claude Code through the project's `.mcp.json`. One run per project
and machine; safe to repeat.

**AI assistants:** when the user asks to set up SAP / ADT access, run step 3 for the project,
show the user the [MANUAL] lines of the output, and stop at the password: never ask for it.

## Steps

| # | Step | Who | How |
|---|---|---|---|
| 1 | Network to the SAP systems (VPN, Cloud Connector, ...) | **MANUAL** | As your company requires. Without it the logon in step 5 fails, nothing else does. |
| 2 | Kit installed | AUTO, once per machine | `powershell -ExecutionPolicy Bypass -File <kit>\scripts\install.ps1` |
| 3 | Run the setup for the project | **MANUAL** start, then AUTO | `python <kit>\scripts\adt-vscode\setup_adt_vscode.py --project <project folder> --sap-user <YOUR_SAP_USER>` (add `--dry-run` first to see what it will do) |
| 3a | VS Code present, version ≥ 1.109.5 | AUTO check | If missing or old the script says [MANUAL]: install VS Code from code.visualstudio.com with "Add to PATH", or Help > Check for Updates; run step 3 again. |
| 3b | Extension `sapse.adt-vscode` | AUTO | `code --install-extension sapse.adt-vscode`; on failure [MANUAL]: Extensions view, search "ABAP Development Tools". |
| 3c | Destinations (system, client, user; **no password**) | AUTO | From `<project>/tools/adt-destinations.json` into `%USERPROFILE%\.adtls\destinations.json`; existing ones kept, file backed up. No project file: [MANUAL] Command Palette > "ABAP: New Destination" (RFC for on-premise). |
| 3d | MCP server on, port, allow list for object changes | AUTO | VS Code user settings `adt.mcpServer.*`, packages from `<project>/tools/adt-access.json`; backed up. Settings file with comments: [MANUAL], the script prints the values. |
| 3e | Claude Code registration | AUTO | `<project>/.mcp.json` server `adt-vscode` (HTTP on localhost, token read at connect by `scripts/adt-vscode/adt_mcp_headers.py`, never stored). |
| 3f | Read-only systems for the AI | AUTO | `readOnlyDestinations` of `adt-access.json` into `<project>/.claude/sap-guard.json` (kit hook `sap-guard.py`). |
| 4 | Open VS Code | **MANUAL** | Open the project's `*.code-workspace` (File > Open Workspace from File) or the folder. The extension starts the MCP server; it runs only while VS Code is open. |
| 5 | Log on to each destination you need | **MANUAL**, once per destination | Open the destination (workspace folder `abap:/...` or the ABAP view); VS Code asks for the password and keeps the session. **Never give the password to an AI.** |
| 6 | Claude Code | **MANUAL** | Start `claude` in the project folder, approve the project server `adt-vscode` when asked, `/mcp` shows it connected. Not connected: VS Code closed (step 4) or `/mcp` > reconnect. |
| 7 | Copilot | none | VS Code Chat > Agent mode > tools: "ADT MCP Server" is provided by the extension. |
| 8 | Test | **MANUAL** | Ask the AI: "list the ADT destinations I am logged on to". Only logged-on destinations appear. |

## Project files (templates in kit `templates/project/tools/`)
- `tools/adt-destinations.json`: export of `%USERPROFILE%\.adtls\destinations.json` with your
  user replaced by `{{SAP_USER}}`. No passwords are in that file.
- `tools/adt-access.json`: `port`, `packages` (object changes allowed only there; the allow list
  is global in VS Code, not per destination), `readOnlyDestinations` (id prefixes the AI must
  not change, enforced by the hook).

## Optional: the claude-code-abap plugin (Claude Code only)
[claude-code-abap](https://github.com/albertmink/claude-code-abap) (MIT) makes Claude Code's own
`Read`, `Grep`, `Glob`, `Edit` and `Write` work on `abap:` paths through the official ADT MCP server
above, as on local files: `Grep` across a package with context lines, `@abap:ZCL_FOO` attaches an
object to the prompt, `Write` creates a class, interface or program in one call. It also adds
`/abap-destination`, `/abap-status` and running an `IF_OO_ADT_CLASSRUN` class. In the author's
measurement, explaining a method and finding its uses took 4 tool calls instead of 109.

Requirements:
- Claude Code 2.1.339 or later, and Node.js 22.18 or later.
- ADT for VS Code 1.2.1: its MCP server and its language server `adt-ls`.
- macOS or Linux. Windows is not tested yet: use the dev container.
- A destination that logs on without a dialog.

1. Install: `/plugin install abap --marketplace albertmink/claude-code-abap` (checked with 0.1.0).
   A plugin has no version pin; the weekly `check-updates` workflow reports a newer version. Read
   its changes before you update it, then change the version on this line.
2. The plugin looks for an MCP server named `adt-dev`; step 3e registers `adt-vscode`. Set
   `adt-vscode` in `/config` → **abap** → **ADT MCP server**.
3. Start Claude Code with `claude --allowedTools Grep,Glob`, every time: without the flag, `Grep`
   and `Glob` on `abap:` paths are missing.
4. `/abap-destination <ID>` binds the session to one system; `/abap-status` checks everything.

**What it does not protect:** plan mode, accept-edits and `Edit(abap:*)` permission rules do not
stop a remote `Edit`, and `sap-guard.py` does not see it (the plugin calls the server itself).
There is no `/diff` and no undo. Bind only destinations where the project allows changes; a
read-only system stays read-only through the SAP user's authorizations, not through the plugin.
`Write`, activation, `run` and creating a transport do go through the permission check. The
working rules it follows are in "Working on a system as on a Git checkout",
`guidelines/abap/sap-systems.md`.

## In a dev container
The official server runs inside the VS Code extension. For an MCP server that runs in the
container itself (and for SAP BTP ABAP environment with a service key), use ARC-1:
`guidelines/devcontainer.md`.

## What stays with vsp (or another ADT HTTP client)
Table reads, RFC calls, reports, where-used and source grep, until the official server has them.
Configure those servers per project, passwords from environment variables, and list read-only
ones in `.claude/sap-guard.json` (`read_only_servers`).
