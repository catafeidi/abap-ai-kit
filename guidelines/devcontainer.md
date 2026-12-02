# Dev container: the kit and SAP access in a Linux container

A dev container gives every developer the same Linux toolchain (Python, Node, Claude Code,
gitleaks) with the kit already wired in, on Windows, macOS or Linux. Requirements on the host:
Docker (Docker Desktop on Windows / macOS), VS Code with the Dev Containers extension, and network
to your SAP systems from the host (VPN): the container uses the host's network.

**AI assistants:** when the user asks to set up a dev container, copy the template (below), fill
in the project name, show the user the MANUAL steps, and stop at passwords: never ask for one.

## Which container

| You work on | Use | The kit is |
|---|---|---|
| the kit itself, or projects kept in folders next to it | `.devcontainer/` of the kit: open the kit folder, *Dev Containers: Reopen in Container* | the workspace |
| a project that is its own repository | copy `templates/devcontainer/` to `<project>/.devcontainer/` | cloned to `~/.ai-kit` on every create |

Both run `scripts/devcontainer/post-create.sh` on create:

1. hands the `~/.claude` volume to the container user (a new Docker volume belongs to root);
2. makes the kit reachable at `~/.ai-kit`;
3. installs gitleaks (pinned version, checksum verified) for the pre-push hook;
4. runs `scripts/install.sh --with-hooks`: links rules, hooks, agents, templates and skills into
   `~/.claude`, writes `~/.claude/CLAUDE.md`, merges the kit hooks into
   `~/.claude/settings.json`, writes the Copilot and Codex copies.

`~/.claude` is a named Docker volume (`claude-code-config`), shared by every dev container that
mounts it: you log in to Claude Code once, and settings, memory and MCP servers you added
user-scoped survive rebuilds. That is why the kit sits at the same path, `~/.ai-kit`, in every
container: the links in the shared volume must resolve everywhere. Your personal overlay
(`<kit>/local/`: identity, own skills, internal-name gitleaks rule) exists only where the kit is a
real checkout; in a project container the kit is a fresh clone without it.

## SAP user and passwords

**SAP user**: not a secret, usually the same in all systems of a project. Set it once on the host;
the container reads it through `remoteEnv` (`"SAP_USER": "${localEnv:SAP_USER}"`).

- Windows: `setx SAP_USER <USER>`, then close VS Code **completely** (no `Code.exe` left in Task
  Manager) and start it again. VS Code reads `${localEnv:...}` from its own process environment,
  fixed when it started; `code .` from an older terminal has the old environment too.
- Project folder inside WSL: the container starts in the WSL context and does not see Windows
  variables. Also run `setx WSLENV "SAP_USER/u"` (this **overwrites** an existing `WSLENV`: check
  `echo %WSLENV%` first and join entries with `:`), then `wsl --shutdown`.
- Check in a new container terminal: `echo "$SAP_USER"`.

**Passwords** never go into `devcontainer.json`, `.mcp.json`, `containerEnv` or a file in the
repository. In order of preference:

1. **No password at all**: SAP BTP ABAP environment with a service key and browser logon (ARC-1,
   below). The OAuth redirect needs port 3000 forwarded (both templates do).
2. **A secret loader** that reads the host's credential store (Windows Credential Manager, macOS
   Keychain) when a terminal opens and exports the values only into process memory. Many
   organisations have one as a dev container feature; add it to `features`.
3. **Host environment variable** passed through `remoteEnv`
   (`"SAP_PASSWORD_DEV_100": "${localEnv:SAP_PASSWORD_DEV_100}"`). Works everywhere, but the
   password then sits in the host's user environment (on Windows: the registry, unencrypted).
   `remoteEnv` reaches the processes VS Code starts, not the container definition, so it does not
   show in `docker inspect`.

MCP servers inherit their environment when Claude Code starts. After a password or user changes:
open a new terminal, restart Claude Code.

## ARC-1: an ADT MCP server that runs anywhere

[ARC-1](https://www.npmjs.com/package/arc-1) is an ADT-based MCP server started through `npx`. It
runs in the container (ADT for VS Code's MCP server runs inside the VS Code extension:
`guidelines/abap/adt-vscode-setup.md`). Project-scoped, in `<project>/.mcp.json`. Pin the version.
Change the pin only after you read the
[annotated release notes](https://docs.arc-1-mcp.com/release-notes/): their **Action** column says
what to do for each change. The changelog lists only pull requests.

```json
{
  "mcpServers": {
    "sap-dev": {
      "type": "stdio",
      "command": "npx",
      "args": ["-y", "arc-1@1.11.0"],
      "env": {
        "SAP_URL": "https://<host>:<port>",
        "SAP_CLIENT": "100",
        "SAP_LANGUAGE": "EN",
        "SAP_USER": "${SAP_USER}",
        "SAP_PASSWORD": "${SAP_PASSWORD_DEV_100}",
        "SAP_ALLOW_WRITES": "true",
        "SAP_ALLOWED_PACKAGES": "$TMP,Z*"
      }
    },
    "sap-btp": {
      "type": "stdio",
      "command": "npx",
      "args": ["-y", "arc-1@1.11.0"],
      "env": {
        "SAP_SYSTEM_TYPE": "btp",
        "SAP_BTP_SERVICE_KEY_FILE": "${WORKSPACE_FOLDER:-.}/.credentials/<SYS>.json",
        "SAP_ALLOW_WRITES": "true",
        "SAP_ALLOWED_PACKAGES": "$TMP,Z*"
      }
    },
    "sap-docs": {
      "type": "stdio",
      "command": "npx",
      "args": ["-y", "mcp-remote@0.16.6", "https://mcp-sap-docs.marianzeis.de/mcp"]
    }
  }
}
```

- **Writes are off unless you switch them on**, and then only in `SAP_ALLOWED_PACKAGES`.
  Transport changes (`SAP_ALLOW_TRANSPORT_WRITES`) and table previews (`SAP_ALLOW_DATA_PREVIEW`)
  have their own switches: leave them off until the project needs them.
- **Read-only systems** (quality, production, a reference client): leave `SAP_ALLOW_WRITES` off
  *and* list the server in `<project>/.claude/sap-guard.json`
  (`{"read_only_servers": ["sap-qas"]}`). The kit hook `sap-guard.py` then denies write actions of
  ARC-1's tools there and asks before every transport release or abapGit push on any system.
- **Use 1.11.0 or later.** 1.11.0 fixes a security issue (GHSA-r7hv-jxhp-8xh8): a crafted dump or
  trace id in `SAPDiagnose` could reach other ADT paths on the SAP system. Since 1.10.0, `npx`
  needs Node 22.23.4+, 24.22.1+ or 26.12.1+ on those major versions (`node --version`). The
  containers install the current LTS. After an upgrade, reconnect the server so that the client
  loads the new tool list.
- **New write actions come with new versions.** 1.11.0 added `SAPWrite` actions `edit_content`
  (replaces one text match in a program, include or table) and `generate` (runs SAP's RAP service
  generator; try `dryRun=true` first). Denying `SAPWrite.update` in `SAP_DENY_ACTIONS` does not
  deny `edit_content`. `sap-guard.py` matches the action by its words, so it blocks both on
  read-only servers. If you keep your own deny list, check it after every upgrade.
- **The service key path must be absolute.** ARC-1 reads the file relative to the working folder of
  the MCP process; `WORKSPACE_FOLDER` is set by both dev container templates. Outside a container
  the fallback `.` applies and Claude Code must be started in the project root.
- **A service key holds the OAuth client secret.** Keep `.credentials/` in `.gitignore` unless the
  team decided otherwise, knowing that everyone with access to the repository then has it.
- **Self-signed certificates**: point `NODE_EXTRA_CA_CERTS` at the company CA file in the server's
  `env` instead of switching certificate checks off.
- `sap-docs` is a community MCP server that searches SAP Help, the ABAP keyword documentation and
  SAP community content: the first place to look before guessing an SAP fact.

## Pitfalls

- **Git push uses the host's credentials.** VS Code forwards Git credential requests to the host's
  credential manager, so a push goes out under whichever account the host has stored for that
  server. The commit **author** is the container's `git config`: in a repository that belongs to a
  different identity (a personal open source project on a work machine), set `user.name` and
  `user.email` in that repository, not globally.
- **No `credential.helper=store`**, neither on the host nor in the container: it is a plain text
  file.
- **Line endings.** Shell scripts and Git hooks need LF; a CRLF shebang fails with
  `/bin/sh^M: bad interpreter`. The kit's `.gitattributes` enforces LF; keep it that way in
  projects too.
- **`pip install` fails with "externally managed environment"** on the system Python of Debian /
  Ubuntu images (PEP 668). Use the Python of the `python` feature (`/usr/local/python/current`),
  a venv, or the distribution's `python3-<package>` from apt.
- **Only in VS Code.** Values from `remoteEnv` and the forwarded Git credentials exist in
  terminals VS Code opens. Through `docker exec` or the devcontainer CLI they are missing: that is
  intended.
