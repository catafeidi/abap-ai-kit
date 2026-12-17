# Dev container: the kit and SAP access in a Linux container

A dev container gives every developer the same Linux toolchain (Python, Node, Claude Code,
gitleaks) with the kit already wired in, on Windows, macOS or Linux. Requirements on the host:
a container engine (Docker Engine in WSL2, Docker Desktop, Podman), VS Code with the Dev
Containers extension, and network to your SAP systems from the host (VPN).

It is also the safer way to run an AI assistant. Directly on Windows, a command you approved once
runs with the rights of your Windows user, on every drive. "Don't ask again" is saved per
repository and command, and Claude Code's own sandbox is not available on native Windows. In a container
the assistant sees the mounted repository and nothing else. Anthropic recommends this isolation in
the [Claude Code security documentation](https://code.claude.com/docs/en/security); its limits are
in the [dev container documentation](https://code.claude.com/docs/en/devcontainer).

**AI assistants:** the user asks to install the kit or to set up a dev container on Windows?
First ask how the containers should run: the three choices below, with the licence note for
Docker Desktop. Then run `scripts/setup-container.ps1 -Runtime <wsl|existing|none>`. Do not pick
for the user. The script opens windows that only the user can answer (administrator prompt, the
Ubuntu user name and password) and waits for them: give the user the command to run in their own
PowerShell window, as their normal user (not "Run as administrator": the script asks for
administrator rights itself, for the WSL step only). Run from your shell, it waits without showing
anything. Through Claude Code's `!` prefix (Git Bash) write the path with forward slashes:
`D:/ai-kit/scripts/setup-container.ps1`; Bash removes the backslashes. For a project repository, copy
the template (below), fill in the project name, show the user the MANUAL steps, and stop at
passwords: never ask for one.

## Setting up the machine (Windows, one script)

```powershell
git clone https://github.com/catafeidi/abap-ai-kit D:\ai-kit
powershell -ExecutionPolicy Bypass -File D:\ai-kit\scripts\setup-container.ps1
```

The script asks one question:

| Choice | When | What the script does |
|---|---|---|
| 1 Docker Engine in WSL2 (`-Runtime wsl`, recommended) | No container tool yet; you want something free for any company size | Installs WSL2 and Ubuntu if missing (administrator prompt; Windows may ask to restart, then run the script again), Docker Engine from Docker's apt repository (`scripts/devcontainer/wsl-docker.sh`), clones the kit to `~/ai-kit` in Ubuntu, installs the VS Code extensions WSL and Dev Containers, opens the kit in VS Code through WSL |
| 2 A tool you already have (`-Runtime existing`) | Docker Desktop, Podman Desktop or Rancher Desktop is installed, for example with your company's licence | Checks that `docker` or `podman` answers, installs Dev Containers, opens the kit in VS Code |
| 3 No container (`-Runtime none`) | You accept that the assistant runs with your Windows rights | Runs `install.ps1` |

Docker Engine is open source and free for everyone. Docker Desktop is free for personal use,
education and non-commercial open source. For companies it is free below 250 employees and
USD 10 million annual revenue; larger companies need a paid Docker subscription.

Then, in VS Code: *Reopen in Container*, wait for the first build, run `claude` and log in. With
`-DryRun` the script only shows what it would do. Run it again at any time: it only changes what is
missing.

Run the script as your normal user. It asks for administrator rights (UAC) itself, only for the
WSL2 / Ubuntu install. Run as administrator, it would set up VS Code and WSL for the administrator
account instead of yours.

WSL2 notes:

- **Ubuntu download stays at 0%:** the script installs with `wsl --install -d Ubuntu
  --web-download`, which downloads directly. Without `--web-download` the download goes through the
  Microsoft Store, which company policies, proxies or a VPN often block. If the direct download
  stays at 0% too, disconnect the VPN for the download.

- **WSL is not the isolation, the container is.** Ubuntu in WSL mounts your Windows drives under
  `/mnt/c`, `/mnt/d`. Start Claude Code in the container, not in the Ubuntu terminal.
- **Keep repositories inside Ubuntu** (`~/projects`), not under `/mnt/c`: builds are much faster
  and the container only mounts the project folder.
- **Docker Desktop installed as well:** turn off its WSL integration for Ubuntu, otherwise its
  `docker` command is used instead of Docker Engine.
- **Company VPN:** if the SAP systems are not reachable from Ubuntu with the VPN on, try mirrored
  networking: `[wsl2]` and `networkingMode=mirrored` in `%UserProfile%\.wslconfig`, then
  `wsl --shutdown`.

## Company proxy that inspects TLS

Symptom: `docker pull` or the first build fails with `x509: certificate signed by unknown
authority` (or "unable to get local issuer certificate"). The company proxy (Zscaler, Netskope,
Palo Alto, ...) re-signs HTTPS traffic with its own root certificate. Windows trusts it; Ubuntu,
Docker and the container do not. Check with
`echo | openssl s_client -connect mcr.microsoft.com:443 2>/dev/null | openssl x509 -noout -issuer`:
a proxy name as issuer confirms it. Often only some sites are inspected (in one case
`mcr.microsoft.com`, `ghcr.io` and `www.python.org`, but not GitHub or npm).

**`setup-container.ps1` does this for you.** It connects to a few of the hosts the container
needs. If Windows builds a chain that ends in a root missing from Microsoft's public root list
(`Cert:\LocalMachine\AuthRoot`), the company added that root: the script prints
`company root certificate found` with its name and then:

| Runtime | What the script does with the root certificate |
|---|---|
| `wsl` | saves it to `<kit>\local\certs\`, installs it in Ubuntu (`/usr/local/share/ca-certificates/`, `update-ca-certificates`, Docker restart) before Docker Engine is installed, and copies it to `~/ai-kit/local/certs/` |
| `existing` | saves it to `<kit>\local\certs\` (Docker Desktop itself pulls with the Windows certificate store) |
| `none` | nothing: no container |

Every image then trusts it. The kit's `.devcontainer/Dockerfile` adds every `*.crt` from
`local/certs/` before the features install. The project template's `Dockerfile` does the same
from `<project>/.devcontainer/certs/`. `NODE_EXTRA_CA_CERTS` and `REQUESTS_CA_BUNDLE` point Node
and Python at the system list.

**For a project repository:** copy the `.crt` files from `<kit>/local/certs/` to
`<project>/.devcontainer/certs/`. The template's `certs/.gitignore` keeps them out of Git. Then
run *Rebuild Container*.

**By hand** (the proxy came later, or you set up the machine without the script):

1. Export the root certificate from Windows (PowerShell; replace the name with the root from the
   check above):
   ```powershell
   $c = Get-ChildItem Cert:\LocalMachine\Root | Where-Object Subject -like '*CN=Zscaler Root CA*'
   "-----BEGIN CERTIFICATE-----`n" + [Convert]::ToBase64String($c.RawData, 'InsertLineBreaks') +
     "`n-----END CERTIFICATE-----" | Set-Content -Encoding ascii company-root-ca.crt
   ```
   Or run `setup-container.ps1` again: it only adds what is missing.
2. Ubuntu and Docker Engine: copy the file to `/usr/local/share/ca-certificates/`, run
   `sudo update-ca-certificates`, then `sudo systemctl restart docker`.
3. The container: put the file in `local/certs/` of the kit (or `.devcontainer/certs/` of the
   project), then *Rebuild Container*. Check in the container:
   `curl -sI https://www.python.org | head -1` answers `HTTP/2 200`.

The root certificate is public, not a secret. It still names your employer, so it stays in
`local/` or `.devcontainer/certs/` and out of public repositories.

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
      "args": ["-y", "arc-1@1.12.0"],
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
      "args": ["-y", "arc-1@1.12.0"],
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
      "args": ["-y", "mcp-remote@0.18.3", "https://mcp-sap-docs.marianzeis.de/mcp"]
    },
    "rosa": {
      "type": "stdio",
      "command": "npx",
      "args": ["-y", "@rosa-mcp/server@1.16.1"]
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
  read-only servers. If you keep your own deny list, check it after every upgrade. 1.12.0 can also
  create IAM business catalogs, external IAM apps and their catalog assignments in local BTP packages.
- **The service key path must be absolute.** ARC-1 reads the file relative to the working folder of
  the MCP process; `WORKSPACE_FOLDER` is set by both dev container templates. Outside a container
  the fallback `.` applies and Claude Code must be started in the project root.
- **A service key holds the OAuth client secret.** Keep `.credentials/` in `.gitignore` unless the
  team decided otherwise, knowing that everyone with access to the repository then has it.
- **Self-signed certificates**: point `NODE_EXTRA_CA_CERTS` at the company CA file in the server's
  `env` instead of switching certificate checks off.
- **Windows without a container: start ARC-1 through a launcher.** A `${SAP_PASSWORD_...}` reference in
  `.mcp.json` is resolved from the environment of the Claude Code process, which inherits it from the
  terminal host. A host started before the variable was set never sees it, and the server logs on with
  an empty password (HTTP 401). `templates/arc1/arc1.cmd` reads the password from `HKCU\Environment`
  when the server starts: set `"command"` to the launcher, put the variable *name* in
  `ARC1_PASSWORD_VAR` and leave `SAP_PASSWORD` out of `.mcp.json`.
- **Moving from another ADT MCP server to ARC-1:** keep the server names, so that
  `.claude/sap-guard.json` and the project notes stay valid. The tool names change (`SAPRead`,
  `SAPQuery`, `SAPWrite`, `SAPTransport`, ...): permission rules for the old tool names no longer
  match. Keep the old `.mcp.json` as a backup until the new servers have worked for a while. Test
  the logon of every system with the CLI first (`arc1 search Z*` with the same environment).
- `sap-docs` is a community MCP server that searches SAP Help, the ABAP keyword documentation and
  SAP community content: the first place to look before guessing an SAP fact.
- `rosa` ([ROSA](https://github.com/ClementRingot/ROSA), MIT) answers whether an SAP object is
  released for ABAP Cloud and names its successor. It reads SAP's Cloudification Repository, the
  same data as `scripts/abap/released-api.py`, and needs no SAP connection. Run it locally as
  above. A free public instance exists (`https://rosa.abaper.app/mcp`), but it has been offline
  before, and a compliance check would send your object names to someone else's server. How to
  use it: `guidelines/abap/abap-cloud.md`.

### Example: write in DEV, compare with QA

The usual setup for a project: the assistant changes code in DEV and reads the same object in QA,
to see what is already there. Nothing moves from DEV to QA through ARC-1: the change reaches QA
the way it always does, with the transport. QA stays read-only.

**ARC-1 in the container (one server per system).** Two entries in `<project>/.mcp.json`:

```json
{
  "mcpServers": {
    "sap-dev": {
      "type": "stdio",
      "command": "npx",
      "args": ["-y", "arc-1@1.12.0"],
      "env": {
        "SAP_URL": "https://<dev-host>:<port>",
        "SAP_CLIENT": "100",
        "SAP_USER": "${SAP_USER}",
        "SAP_PASSWORD": "${SAP_PASSWORD_DEV_100}",
        "SAP_ALLOW_WRITES": "true",
        "SAP_ALLOWED_PACKAGES": "$TMP,ZTEAM/**"
      }
    },
    "sap-qas": {
      "type": "stdio",
      "command": "npx",
      "args": ["-y", "arc-1@1.12.0"],
      "env": {
        "SAP_URL": "https://<qas-host>:<port>",
        "SAP_CLIENT": "100",
        "SAP_USER": "${SAP_USER}",
        "SAP_PASSWORD": "${SAP_PASSWORD_QAS_100}"
      }
    }
  }
}
```

and `<project>/.claude/sap-guard.json`:

```json
{"read_only_servers": ["sap-qas"]}
```

- `sap-dev` can write, but only in `$TMP` and in `ZTEAM` with its sub-packages (`ZTEAM/**` is
  the package and every package below it).
- `sap-qas` has no `SAP_ALLOW_WRITES`, so ARC-1 refuses every change there. `sap-guard.py` is the
  second lock: it denies write actions on `sap-qas` even if someone switches writes on by mistake.
- Transport changes stay off on both (`SAP_ALLOW_TRANSPORT_WRITES`). Releasing a transport always
  asks you first.
- The SAP user needs only display authorization in QA.

Then ask as usual: *"change the method GET_ITEMS of ZCL_ORDER_SERVICE in DEV, then compare it
with the version in QA"*. The assistant edits on `sap-dev`, reads on `sap-qas` and shows the
difference.

**One shared ARC-1 for the team (SAP BTP, experimental).** Since 1.11.0 one ARC-1 application on
SAP BTP Cloud Foundry can serve several systems, each on its own address (`/DEV/001/mcp`,
`/QAS/001/mcp`). It needs a deployment built from source, Principal Propagation (every change runs
under the developer's own SAP user) and target authorization. Writes need three switches to
agree: `SAP_ALLOW_WRITES` on the application, `arc1.allow_writes=true` on the BTP destination of
DEV, and a write grant for the user. A package must be allowed both in the application's
`SAP_ALLOWED_PACKAGES` and in the destination's `arc1.allowed_packages`. The QA destination has
none of the write properties. Writes work only on the address of one system, never on the shared
`/multi/mcp` address. Transport and Git management are not available in this mode, and neither is
the RAP generator. ARC-1 marks multi-system writes as experimental: setup and limits are in
ARC-1's `docs_page/multi-target-setup.md` and `docs_page/multi-target-writes.md`.

## Optional servers next to ARC-1: LISA (translations) and ADAM (debugger)

ARC-1 has no tools for translations or for the debugger. Two MIT-licensed servers by the author of
ROSA add them. Both are separate MCP servers and do not replace ARC-1. Add them only to projects
that need them, pinned like ARC-1, as more entries in `<project>/.mcp.json`:

```json
{
  "mcpServers": {
    "lisa-dev": {
      "type": "stdio",
      "command": "npx",
      "args": ["-y", "@lisa-mcp/server@0.9.7"],
      "env": {
        "MCP_TRANSPORT": "stdio",
        "SAP_URL": "https://<dev-host>:<port>",
        "SAP_CLIENT": "100",
        "SAP_USERNAME": "${SAP_USER}",
        "SAP_PASSWORD": "${SAP_PASSWORD_DEV_100}",
        "SAP_I18N_SERVICE_PATH": "/sap/bc/http/sap/zi18n_service"
      }
    },
    "adam-dev": {
      "type": "stdio",
      "command": "npx",
      "args": ["-y", "@adam-mcp/server@1.0.1"],
      "env": {
        "SAP_URL": "https://<dev-host>:<port>",
        "SAP_CLIENT": "100",
        "SAP_USER": "${SAP_USER}",
        "SAP_PASSWORD": "${SAP_PASSWORD_DEV_100}"
      }
    }
  }
}
```

**[LISA](https://github.com/ClementRingot/LISA)** reads and writes the translations of data
elements, domains, CDS views with their metadata extensions, message classes, text pools and
text tables (tools `TranslateListLanguages`, `TranslateGetTexts`, `TranslateSetTexts`).
- **It needs ABAP code in every system it serves.** Import the class `ZCL_I18N_SERVICE` from
  LISA's `abap/` folder for your release, and expose it as an HTTP service (on-premise and private
  cloud: also enable it in `UCON_HTTP_SERVICES`). It is third-party code in the customer's system:
  review it and transport it like your own code.
- **Only S/4HANA 2022 / ABAP Platform 2022 or later, the BTP ABAP environment and public cloud.**
  It uses SAP's XCO i18n APIs. Not on ECC or SAP_BASIS 7.5x.
- **Set `MCP_TRANSPORT` to `stdio`.** Without it LISA starts an HTTP server on port 8080 with no
  logon in front of it.
- **The user variable is `SAP_USERNAME`**, not `SAP_USER` as in ARC-1. LISA also reads a `.env`
  file in its working folder: never put a password there.
- **Run it as its own server, not as an ARC-1 plugin.** The plugin
  (`@lisa-mcp/arc1-extension`) needs `SAP_ALLOW_PLUGIN_RAW_WRITES=true` in ARC-1, even for the
  tools that only read, which weakens ARC-1's write switches. As its own server, `sap-guard.py`
  denies `TranslateSetTexts` on read-only servers (list `lisa-qas` in
  `.claude/sap-guard.json` like `sap-qas`).
- Usage: "Translating objects (LISA)" in `guidelines/abap/sap-systems.md`.

**[ADAM](https://github.com/ClementRingot/ADAM)** runs SAP's ABAP debugger through ADT, as Eclipse
does: breakpoints (lines, methods, conditions, hit counts, exceptions, messages), watchpoints,
steps, variables. Nothing is installed in the SAP system.
- **On-premise SAP_BASIS 7.50 or later (ECC included) and the BTP ABAP environment.** The SAP user
  needs `S_ADT_RES`, debug authorization (`S_DEVELOP` with `OBJTYPE = DEBUG`, `ACTVT = 03`) and,
  with several application servers, `S_RFC` for function group `SADT_REST`.
- **Development and test systems only.** Variable values are business data. A debug session in
  production needs the customer's approval, as it would in SAP GUI.
- Usage: "Debugging with ADAM" in `guidelines/abap/sap-systems.md`.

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
