<p align="center"><img src=".github/assets/hero-abap-fiori.jpg" alt="ABAP AI Kit: make Claude, Copilot and Codex write ABAP and Fiori like a senior SAP developer" width="100%"></p>

<h1 align="center">ABAP AI Kit</h1>

<p align="center"><b>Make Claude, Copilot and Codex write ABAP and Fiori like a senior SAP developer.</b></p>

<p align="center">
Clean ABAP, clean core (levels A-D), ABAP Cloud, Fiori elements, legacy-free UI5 and the
launchpad, independent code review and unit tests with test doubles: as rules your AI follows on
every prompt, with guardrails it cannot skip.
</p>

<p align="center">
<a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/github/license/catafeidi/abap-ai-kit"></a>
<img alt="Last commit" src="https://img.shields.io/github/last-commit/catafeidi/abap-ai-kit">
<img alt="Works with" src="https://img.shields.io/badge/works%20with-Claude%20Code%20%7C%20GitHub%20Copilot%20%7C%20Codex-1f6feb">
<img alt="Built on" src="https://img.shields.io/badge/built%20on-Clean%20ABAP%20%7C%20SAP%20cheat%20sheets%20%7C%20Cloudification%20Repository-0a7d4f">
</p>

---

## Why

AI assistants write ABAP that compiles and still fails review: `SELECT` on `MARA` in a classic
package (it activates, and quietly makes the extension clean core level C), no `AUTHORITY-CHECK`,
`sy-subrc` read after a functional call, no tests, syntax that does not exist on the 7.40 system it
has to run on. In ABAP Cloud packages the compiler stops the worst of it, and the assistant spends
rounds guessing the released API instead. This kit gives your assistant the standards a senior ABAP
developer applies without thinking, and checks it cannot talk its way around.

## Built on

The rules are the kit's own; the knowledge behind them comes from these sources (full list,
licences and pinned commits: `SOURCES.md`, `THIRD-PARTY-NOTICES.md`, `SOURCES.json`):

| Area | Source |
|---|---|
| Style | [Clean ABAP](https://github.com/SAP/styleguides) (SAP, CC-BY-3.0), vendored in full |
| Code review | [SAP ABAP code review guide](https://github.com/SAP/styleguides/tree/main/abap-code-review) (SAP, CC-BY-3.0), vendored |
| Language, OO, design patterns, RAP/EML, ABAP Cloud, unit tests | [SAP ABAP cheat sheets](https://github.com/SAP-samples/abap-cheat-sheets) (SAP, Apache-2.0), 37 sheets vendored |
| Clean core levels A-D, released APIs | [SAP Cloudification Repository](https://github.com/SAP/abap-atc-cr-cv-s4hc) (queried live by `released-api.py` and the [ROSA](https://github.com/ClementRingot/ROSA) MCP server), [SAP clean core white paper](https://www.sap.com/documents/2024/09/20aece06-d87e-0010-bca6-c68f7e60039b.html) |
| ABAP Cloud, ATC cloud readiness, migration | [likweitan/abap-skills](https://github.com/likweitan/abap-skills) (MIT): `abap-cloud`, `atc-cloudification`, `abap-cloud-migration` |
| SAP development references (ABAP, CDS, UI5, Fiori, CAP, API style) | [secondsky/sap-skills](https://github.com/secondsky/sap-skills) (GPL-3.0) |
| RAP architecture | [SAP Flight reference scenario](https://github.com/SAP-samples/abap-platform-refscen-flight), [RAP workshops](https://github.com/SAP-samples/abap-platform-rap-workshops) |
| Object orientation | [SAP abap-oo-basics](https://github.com/SAP-samples/abap-oo-basics), [abap_oo_patterns](https://github.com/SchwarzIT/abap_oo_patterns) |
| SAP systems through MCP | [ARC-1](https://github.com/arc-mcp/arc-1) (ADT), [ADAM](https://github.com/ClementRingot/ADAM) (ABAP debugger), [LISA](https://github.com/ClementRingot/LISA) (translations), all MIT, set up in `guidelines/devcontainer.md`; [claude-code-abap](https://github.com/albertmink/claude-code-abap) (MIT, Claude Code plugin on SAP's ADT MCP server) and its working rules |
| Static checks | [abaplint](https://github.com/abaplint/abaplint) (configs in `templates/abaplint/`), [code pal for ABAP](https://github.com/SAP/code-pal-for-abap) |
| UI5 / Fiori | [UI5 official documentation](https://github.com/UI5/docs) (CC-BY-SA-4.0): best practices, performance checklist, CSP, security, accessibility, testing, vendored; [UI5 MCP server](https://github.com/UI5/mcp-server) and [Fiori MCP server](https://github.com/SAP/open-ux-tools/tree/main/packages/fiori-mcp-server), [UI5 linter](https://github.com/UI5/linter); [Fiori elements feature showcase](https://github.com/SAP-samples/abap-platform-fiori-feature-showcase); [Fiori design guidelines](https://experience.sap.com/fiori-design-web/) |

`python scripts/update-references.py` shows what changed upstream; `--apply` takes it.
`python scripts/check-updates.py` reports that and every pinned version that is behind (MCP servers,
abaplint CLI, gitleaks, GitHub Actions, the claude-code-abap plugin). The weekly `check-updates` workflow keeps one issue,
"Upstream updates for the kit", open while something is behind. Nothing updates itself: ask the
assistant to work through the issue; it reads the release notes and proposes a pull request.

## What changes when the kit is installed

| Situation | What the AI does with the kit | How |
|---|---|---|
| You ask for new code on S/4HANA 2022+ | Writes **ABAP for Cloud Development** (level A) and checks every SAP object it uses; classic only through a documented wrapper | rule + ROSA MCP server or `released-api.py` |
| It wants to read `MARA` | Finds out it is level C and uses the released successor | ROSA or `released-api.py` (below) |
| You target 7.40 | Writes 7.40 syntax (no `ENUM`, no `RAISE EXCEPTION NEW`), cloud-ready style | `guidelines/abap/development.md`; optional check: abaplint 7.40 config (GitHub Action, `npx`, or ATC) |
| A change is "done" | Only with ABAP Unit tests, test doubles for database / RFC / HTTP, checks green with real counts, and an independent review | definition of done |
| You ask for a review | Findings ranked Blocker / Should fix / Nit, each with file, line and a concrete failure scenario; a read-only reviewer agent gives a second opinion | `abap-code-review` skill + agent, SAP's code review guide |
| You build a Fiori app | Fiori elements first with annotations in the backend; legacy-free UI5 (async, no globals, no deprecated APIs); UI5 linter 0, QUnit / OPA5, performance checklist, independent review; launchpad content in the right layer | `guidelines/ui5/`, SAP's official UI5 pages, UI5 and Fiori MCP servers |
| It is about to change a system marked read-only, or release a transport | **Blocked** or asks you first, whatever the model decides (Claude Code) | hook `sap-guard.py` |
| It is about to push a secret or an internal name | **Blocked** (Claude Code hook; plus a git pre-push hook for any tool) | `gitleaks-pre-push.py` |

Real output of the clean core look-up (SAP's Cloudification Repository, private cloud / on-premise):

```text
$ python scripts/abap/released-api.py MARA BAPI_USER_GET_DETAIL RFC_READ_TABLE CL_ABAP_RANDOM_INT
MARA [TABL] state=notToBeReleased -> level C (S4CORE LO-MD-MM); successor: I_PRODUCT, I_PRODUCTPROCUREMENT, ...
BAPI_USER_GET_DETAIL [FUNC] state=classicAPI -> level B (SAP_BASIS BC-SEC-USR-ADM)
RFC_READ_TABLE [FUNC] state=noAPI -> level D (SAP_BASIS BC-SEC-AIS-TOO)
CL_ABAP_RANDOM_INT [CLAS] state=released -> level A (SAP_BASIS BC-ABA-LA)
```

## How you use it

You do not call the kit; you talk to your assistant as usual. The kit decides which rules,
guidelines and skills apply to the prompt.

**Every code change ends with the definition of done.** When you ask for new or changed ABAP, the
assistant does not stop at "it compiles":

```text
design  ->  code  ->  ABAP Unit tests with test doubles  ->  checks  ->  independent review  ->  notes
           (cloud first,   (happy path, negative cases,    (syntax, ATC,   (findings with file,     (what was
            released APIs)  the bug as a failing test)       abaplint,      line and failure         learned, ticket
                                                             real counts)   scenario; blockers       state)
                                                                            fixed, checks re-run)
```

If a step cannot be done (no system access, legacy code without seams), the assistant says which
and why instead of skipping it.

**Example prompts and what happens:**

| You write | What the kit makes the assistant do |
|---|---|
| *"Add a method that returns the open items of a customer"* | Designs behind an interface, writes the method for the project's release, adds ABAP Unit tests with a test double for the database access, runs the checks, then runs an independent review before calling it done |
| *"Fix: the export dumps when the table is empty"* | Writes a failing test that reproduces the dump first, fixes it, shows the test passing, reviews the change |
| *"Review this class"* / *"review my transport"* | Collects the change and its goal, checks facts on the system, hands the diff to the read-only `abap-reviewer` agent for a second opinion, reports Blocker / Should fix / Nit with file, line and a concrete failure scenario |
| *"Can I use MARA / BAPI_USER_GET_DETAIL in ABAP Cloud?"* | Asks the ROSA MCP server (or runs `released-api.py`): clean core level and the released successor (`I_PRODUCT`) |
| *"Make this report ABAP Cloud ready"* | Uses `abap-cloud-migration`: finds unreleased objects, proposes released replacements or a documented wrapper |
| *"Refactor this method to Clean ABAP"* | Pins the current behaviour with tests first, changes one thing per pass, asks before anything that could change behaviour |
| *"Write unit tests for ZCL_ORDER_SERVICE"* | Extracts seams (interfaces, constructor injection) where needed and writes tests with `cl_abap_testdouble` or local fakes on 7.40 SP08 |
| *"Set up abaplint for this repository"* | Copies the configs from `templates/abaplint/` (7.40 syntax, ABAP Cloud, Clean ABAP) and the pull request workflow |
| *"Start working on ticket ABC-123"* | Reads the ticket, creates the branch with the key, records open points as linked tickets, reports done / partly / decision needed at the end (`work-tracking`) |
| *"Read this spec and tell me what to build"* (a .docx) | Converts it without struck-through text and with the reviewers' comments, files it in the topic folder, lists objects and open questions, maps it to the tickets and proposes missing tasks (`spec-intake`) |
| *"Write the technical documentation for this development"* | Collects the active sources, transport and test results from the system, writes the as-built document in Markdown and builds the .docx on your company template (`tech-doc`) |
| *"Create a list report for the travel service"* | Uses the Fiori MCP server on your saved SAP system connection, puts the annotations in the backend, adds OPA5 tests, runs the UI5 linter, reviews before calling it done |
| *"Why is this UI5 app slow?"* / *"is this app legacy-free?"* | Walks SAP's performance checklist and legacy-free rules against the code; UI5 linter and manifest validation through the UI5 MCP server |
| *"Add a tile for this app to the launchpad"* | Target mapping, tile, catalog, space / page and role, in the transport layer that fits the delivery (`guidelines/ui5/launchpad.md`) |
| *"Where is CL_ABAP_TYPEDESCR=>DESCRIBE_BY_NAME used in package SAFF_CORE?"* | Searches the system with context lines instead of reading objects one by one, reads only the lines it needs, answers with line numbers; it keeps track of system, transport, what it has read and what is still inactive (`guidelines/abap/sap-systems.md`; with the claude-code-abap plugin as native `Grep` / `Read`) |
| *"Why does ZPROG dump since Monday?"* | Reads the whole ST22 dump, collects its history (first occurrence from ST22 itself), compares it with the import time of transports that touched the objects, hands over what is not verified (`guidelines/abap/sap-systems.md`) |
| *"Why is LV_TOTAL 0 in ZCL_ORDER=>GET_TOTAL?"* | Sets a breakpoint with the ADAM MCP server, runs the unit tests once, quotes the value on each pass instead of guessing |
| *"Translate the labels of ZI_ORDER into German"* | Finds the object and the transport with ARC-1, reads the original texts with LISA, writes the German texts in one call and reads them back |
| *"Investigate support case 0123456"* | Case folder, every attachment read, known issues searched, root cause with evidence, answer drafted for your approval (`support-case`) |

In Claude Code the independent review runs as a separate read-only agent; in Copilot and Codex
the assistant runs the same checklist itself. The read-only system and secret guards are Claude
Code hooks (plus a git pre-push hook for the secret scan).

## Quickstart (Windows, in a dev container: recommended)

```powershell
git clone https://github.com/catafeidi/abap-ai-kit D:\ai-kit
powershell -ExecutionPolicy Bypass -File D:\ai-kit\scripts\setup-container.ps1
```

Run it in a normal PowerShell window, as your normal user: it asks for administrator rights
itself, only to install WSL2 and Ubuntu.

The script asks how the containers should run. **Docker Engine in WSL2** is free for everyone,
also for companies, and the script installs WSL2, Ubuntu and Docker Engine for you. The other
choices are **a tool you already have**, such as your company's Docker Desktop or Podman, or
**no container**. Then it installs what is missing and
opens the kit in VS Code; click *Reopen in Container* and run `claude`.

Why a container: on Windows, a command you approve once with "don't ask again" runs with your
Windows rights on every drive, and Claude Code's sandbox is not available there. In the container
the assistant only sees the repository. Anthropic recommends this isolation in the
[Claude Code security documentation](https://code.claude.com/docs/en/security). Details and
pitfalls: `guidelines/devcontainer.md`.

**AI assistants installing the kit for someone:** ask that person the question above first (with
the Docker Desktop licence note from `guidelines/devcontainer.md`), then run
`scripts\setup-container.ps1 -Runtime <wsl|existing|none>`. Never choose for them. For `wsl`,
give them the command to run in their own PowerShell window: it waits for an administrator prompt
and the Ubuntu user name and password, which only they can answer.

## Quickstart (Windows, directly on the machine, 2 minutes)

```powershell
git clone https://github.com/catafeidi/abap-ai-kit D:\ai-kit
powershell -ExecutionPolicy Bypass -File D:\ai-kit\scripts\install.ps1
```

Then, in any ABAP project, ask your assistant: *"review this class"*, *"write a unit test with a
test double for this method"*, or *"can I use MARA in ABAP Cloud?"*.

`install.ps1` links the rules, skills, agents and hooks into Claude Code (`~/.claude`), writes the
instructions for GitHub Copilot (`~/.copilot`, VS Code user prompt files) and Codex
(`~/.codex/AGENTS.md`), and can be re-run after every `git pull`. For the hooks, merge the `hooks`
block of `templates/settings.example.json` into `~/.claude/settings.json` once. Needs Python 3 as
`python`.

## Quickstart (macOS / Linux)

```bash
git clone https://github.com/catafeidi/abap-ai-kit ~/ai-kit
bash ~/ai-kit/scripts/install.sh --dry-run      # shows what it changes
bash ~/ai-kit/scripts/install.sh --with-hooks
```

Same layout as `install.ps1`, with symlinks instead of junctions; `--with-hooks` also merges the
kit hooks into `~/.claude/settings.json` (existing settings kept, file backed up). Needs Python 3.

## Quickstart (dev container)

Open the kit folder in VS Code and run *Dev Containers: Reopen in Container*: Python, Node,
Claude Code and gitleaks are installed and the kit is wired in, hooks included. For a project that
is its own repository, copy `templates/devcontainer/` to `<project>/.devcontainer/`: the kit is
cloned into the container on create. SAP user, passwords, ARC-1 as an MCP server that runs in the
container (plus ROSA, ADAM and LISA where a project needs them), and the pitfalls: `guidelines/devcontainer.md`.

## Quickstart from your AI chat (you already work with an assistant)

Paste one of these into **Claude Code** or **GitHub Copilot Chat in Agent mode** (both run commands
on your machine; a browser-only chat cannot). Replace the `<...>` parts. Nothing is moved or
deleted: your current folder stays as it is until you delete it yourself.

**Install the kit and bring your current work into it** (the usual first prompt):

```text
Install the ABAP AI Kit on this machine and adopt my current work into it.
1. Clone https://github.com/catafeidi/abap-ai-kit to <D:\ai-kit>, read its README.md and AGENTS.md.
2. Ask me how to run it: Docker Engine in WSL2 (free), a container tool I already have (Docker
   Desktop, Podman), or no container (guidelines/devcontainer.md). For a container, run
   scripts\setup-container.ps1 -Runtime <wsl|existing> and tell me what to click. Without one, run
   scripts\install.ps1 -DryRun, show me what it changes, then run it and wire the hooks
   (templates/settings.example.json into ~/.claude/settings.json; install gitleaks if missing).
3. Adopt the folder <C:\path\to\my\work> as project <PROJECTNAME> by following
   guidelines/adopt-project.md: show me the mapping before copying, copy (never move or delete),
   keep my MCP servers, skills, agents and assistant memory working, fill the project AGENTS.md
   from what you find, and ask me only what you cannot find out.
```

**Adopt another folder later** (kit already installed):

```text
Adopt <C:\path\to\other\work> into the ABAP AI Kit as project <PROJECTNAME>,
following %AI_KIT_HOME%\guidelines\adopt-project.md.
```

**Start a project from scratch:**

```text
Set up a new ABAP AI Kit project <PROJECTNAME>: run new-project.ps1 (Windows) or new-project.sh
(macOS / Linux / dev container), then fill its AGENTS.md by
asking me about the systems, releases, namespace and ticket system.
```

**Update the kit:**

```text
Update the ABAP AI Kit: git pull in %AI_KIT_HOME%, show me what changed, re-run install.ps1.
```

Then start the assistant in the new project folder (`<D:\ai-kit>\<PROJECTNAME>`), so it loads the
project `AGENTS.md`, its MCP servers and its notes.

## What is inside

| Path | What | Loaded |
|---|---|---|
| `AGENTS.md` | Entry point: defaults, rules index, which guideline for which task | Always |
| `rules/` | Short always-on rules: security, decisions, estimation, model choice, sessions and notes, work tracking | Always |
| `guidelines/abap/` | development (cloud first, definition of done), rap (RAP / EML rules), naming (objects, packages, namespaces), clean-abap, code-review, unit-testing, architecture, security, abap-cloud, sap-systems, adt-vscode-setup | By task |
| `guidelines/ui5/` | development (Fiori elements first, legacy-free, definition of done), code-review, launchpad | By task |
| `guidelines/` | notes (project folder structure, decisions, knowledge with trust levels), writing-style (plain English), devcontainer, adopt-project (bring existing work into a project), integrations (GitHub / Azure DevOps, Jira / Azure Boards, Confluence, CI, Salesforce) | By task |
| `skills/` | `clean-abap`, `abap-code-review`, `abap-cloud`, `atc-cloudification`, `abap-cloud-migration`, `sap-abap` (37 SAP cheat sheets), `sap-abap-cds`, `rap-implementation` (RAP platform facts and pitfalls), `ui5-official-guidelines` (SAP's UI5 pages), `sapui5*`, `sap-fiori-tools`, `sap-cap-capire`, `sap-api-style`, `work-tracking`, `find-information`, `support-case`, `spec-intake`, `tech-doc` | When the prompt matches |
| `agents/` | `abap-reviewer`, `ui5-reviewer`: read-only independent reviewers | On demand (Claude Code) |
| `hooks/` | Guards: `rm -rf`, `.env` edits, injection shapes, gitleaks before push, read-only SAP systems, transport releases (with tests) | Every tool call |
| `scripts/` | `setup-container.ps1`, `install.ps1`, `install.sh`, `devcontainer/post-create.sh`, `devcontainer/wsl-docker.sh`, `new-project.ps1`, `new-project.sh`, `adt-vscode/setup_adt_vscode.py`, `setup-fiori.py`, `setup-integrations.py`, `abap/released-api.py`, `docs/docx_to_md.py`, `docs/md_to_docx.py`, `docs/check_links.py`, `docs/plain_english.py`, `update-references.py`, `check-updates.py` | By you |
| `.devcontainer/` | Dev container for the kit | Reopen in Container |
| `templates/` | Project skeleton (with an ADR template in `decisions/`), dev container for project repositories, abaplint configs (7.40, ABAP Cloud, Clean ABAP + GitHub workflow), settings example | By scripts |

Skills load when your prompt matches their description, so they cost nothing until needed.

## Works with your tools

Each project declares its platforms once in `integrations.json`; the skills `work-tracking`,
`find-information` and `support-case` then use them. You log in yourself; no token goes into a
file. Details and commands: `guidelines/integrations.md`; check a machine with
`python scripts/setup-integrations.py --project <folder>`.

| Area | Supported | Through |
|---|---|---|
| Code, pull requests | GitHub, Azure Repos, GitLab | `gh`, Azure DevOps MCP / `az repos`, `glab` |
| Tickets, boards | Jira, Azure Boards, GitHub Issues | Atlassian MCP, Azure DevOps MCP / `az boards`, `gh` |
| Wiki | Confluence, Azure DevOps Wiki | Atlassian MCP, Azure DevOps MCP |
| CI | GitHub Actions, Azure Pipelines | `gh`, Azure DevOps MCP / `az pipelines` |
| Test management | Azure Test Plans | Azure DevOps MCP |
| Support cases (CRM) | Salesforce | `sf` CLI |
| SAP systems | ADT for VS Code and its MCP server, or an ADT-based MCP server such as ARC-1 or vsp; optional: ADAM (debugger), LISA (translations), the claude-code-abap plugin for Claude Code | `guidelines/abap/adt-vscode-setup.md` (with the plugin), `guidelines/devcontainer.md` (ARC-1, ADAM, LISA); `sap-guard.py` blocks writes to read-only systems |
| Released SAP objects | SAP Cloudification Repository | ROSA MCP server, `released-api.py` |

Not built yet: Zephyr / Xray test management in Jira, SAP Cloud ALM, ServiceNow. Contributions
welcome (`CONTRIBUTING.md`).

## Projects and personal settings

Project folders sit next to the kit folders and stay out of its Git (whitelist `.gitignore`).
`scripts\new-project.ps1 -Name X` (Windows) or `bash scripts/new-project.sh X` (macOS, Linux, dev
container) creates one with `AGENTS.md`, notes structure, `decisions/`,
`integrations.json` and its own local Git. ABAP Cloud is the default wherever the system offers it;
a project can fix the language version per package.

Personal settings go into `<kit>\local\` (ignored by Git): `identity.md` (who you are, your
language; loaded after `AGENTS.md`), `skills/` (your own skills), `gitleaks-internal.toml` (names of
your employer and customers, so they can never be pushed). `install.ps1` and `install.sh` pick them up.

## Contributing

Ideas, fixes and new skills are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md). Good first
contributions: a tested Azure DevOps or GitLab adapter,
before/after examples from real reviews.

## Licence

MIT for the kit's own files; third-party material keeps its licence (CC-BY-3.0, Apache-2.0,
GPL-3.0, MIT), see `THIRD-PARTY-NOTICES.md`. Not affiliated with or endorsed by SAP SE; SAP and
ABAP are trademarks of SAP SE.
