# Working on live SAP systems (MCP, ADT, RFC)

- **Know which system you are on.** Call the connection or system info tool at the start of the
  session and name the system and client in every claim ("verified on XYZ client 100").
  The project `AGENTS.md` names the source of truth per namespace; a test system may hold an older
  version of the code.
- **Release level from `CVERS`**, never from an add-on version text.
- **Read before write.** Writes only in the packages and systems the project allows, always with
  an explicit transport request. Never write to a system the project marks read-only.
- **No passwords in tool calls, configs or files.** Logon happens in the client tool or through
  environment variables.
- **Live data is customer data.** Do not copy table contents into notes, tickets or prompts beyond
  what the task needs; anonymise in shared documents.
- **Releasing a transport is outward-facing** (it may push to Git or start imports): only when the
  user asks.
- When a tool cannot reach a system (VPN, port, handler missing), say so and say which fallback
  system you used instead. Do not conclude that something does not exist.

## Working on a system as on a Git checkout
A local repository keeps track of where you are and what you changed. An SAP system does not, so
keep these four facts yourself for the whole session, and say them when they change (idea and
rules from [claude-code-abap](https://github.com/albertmink/claude-code-abap)):

| Git | SAP | Rule |
|---|---|---|
| the checkout | the **system and client** | One system per session. Switch only when the user says so; never call another MCP server's tools as a fallback, it may reach another landscape. |
| the branch | the **transport request** | The user chooses it. Never pick or create one yourself; ask, and list the requests the system offers. Let the system's transport check decide whether a change is recorded at all, not the package name. |
| what you have read | the **source you have seen** | Change only lines you have read from the current saved source. If anyone saved the object since, read it again (ARC-1: `format="editable"` and `expectedSourceHash`). Before overwriting a whole object, read all of it. |
| the uncommitted diff | the **inactive objects** | Keep a list of what you saved and did not activate. The work is not done while it has entries; activate only when the user agrees. |

- **Read sparsely.** Search the system with context lines (a few lines before and after each hit)
  instead of reading objects one by one. For a large object, read its outline or the one method
  first (ARC-1: `methodView="signature"`, or the method name), then only the lines you need.
- **Save one object at a time.** Reads may run in parallel; a read of an object you are saving
  waits for the save.

## Evidence for SAP facts (do not guess)
- **Order of evidence:** the system itself (error message, code completion, generated code, ADT)
  -> SAP documentation (ABAP keyword documentation, SAP Help, through the `sap-docs` MCP server
  where available) -> other official SAP material (`/DMO/` scenarios, tutorials). Blog posts and
  forum answers often describe another API generation or release: use them for leads, not proof.
- **Search before you declare something blocked or impossible.** An open question that public SAP
  documentation already answers costs days for everyone waiting on it.
- **A roadmap page is not proof** that a feature is or is not available. The release you work on
  decides; try it there.
- **If a tool hint contradicts the documentation** (lint, an MCP server's preflight check), the
  activation on the target system decides. Say which one was wrong.
- Mark what kind of evidence a statement has: confirmed on a system, observed (cause unclear),
  documented, or extrapolated from a confirmed case.

## Investigating a short dump (ST22)
The question is usually: did the error start before or after a change? Answer it with dates, not
with the latest transport that happens to touch the object.
1. **Read the whole dump**, not only the title: runtime error, exception class, program, include
   and line, user, client, time, and the list of active calls. Name the system and client.
2. **Read the code** at the failing line and up the call stack, plus the data the dump shows
   (variable values). Many dumps come from data or customizing, not from code.
3. **Dump history:** search for the same runtime error in the same program over a time window.
   Note the first and last occurrence, how often it happened, and which users and clients.
   Write down where the history comes from and which window it covers. **On SAP_BASIS 7.50, ARC-1
   reads dumps from a feed that can leave out dumps older than 24 hours** (since 1.10.0 ARC-1
   says when this can happen). An empty list from the feed does not mean the error is new. Get
   the first occurrence from ST22 itself, filtered by date. ST22 also shows variable values
   that the feed can miss.
4. **Transports that touched the objects:** the failing program and class, the methods it calls,
   and the DDIC types it uses. Take the import time into *this* system from its import history
   (STMS), not the release date in the development system. Compare it with the first occurrence:
   - **dump before the import:** that transport did not cause it. Look at data, customizing or
     another change.
   - **dump after the import:** the transport is a suspect. Read its change at the failing line
     before you call it the cause.
5. **Hand over** in the case or ticket so that the next person can continue: the object and line,
   the dump history (first, last, count, window, source), the suspect transport and why, and what
   is not verified. Dumps contain user names and business data: anonymise before you share.

## Debugging with ADAM
When reading the code does not explain a wrong value, look at it in the debugger with the `adam`
MCP server (setup: `guidelines/devcontainer.md`) instead of guessing.
- **One-shot first:** one `abap_debug` call with breakpoints and the variables to record. The
  program runs once and is released. Use `hits` for several passes through a loop and a
  `condition` for one specific pass.
- **Trigger:** the object's ABAP Unit tests, if they reach the line. For a Fiori app: an OData
  `GET`. Otherwise `trigger: "none"`, and the user starts the report or app as the same SAP user. SAP GUI
  sessions opened from SAP Logon do not stop at these breakpoints (Eclipse's do not stop there
  either); a session opened through SM51 does.
- **Interactive sessions** (`interactive: true`) hold the program and an SAP work process until
  `end`. End them as soon as you have the answer. `terminate: true` aborts the program: only when
  the user asks.
- If Eclipse or VS Code is already debugging the same user, ADAM refuses: ask the user to stop
  that session. After a crash, `abap_breakpoints` lists and removes leftover breakpoints.
- Quote what you saw with the line and value ("line 42, `LV_TOTAL` = 0 on pass 3"). Leave
  business data out of notes and tickets beyond what the case needs.

## Translating objects (LISA, or XCO I18N without it)
Translations are written by the AI, not typed by hand in SE63. Use LISA where the project has it;
otherwise the XCO I18N runner below. Either way: read the target language first, write, read back.

With the `lisa` MCP server (setup: `guidelines/devcontainer.md`). LISA does not find objects or
transports: ARC-1 finds the object and the transport, LISA writes the texts.
1. `TranslateGetTexts` without a language: the texts in the original language. Then with the
   target language: slots with `populated: false` are still to translate.
2. Translate with the project's terminology: use the same term the SAP standard uses for the same
   field in that language, if there is one.
3. `TranslateSetTexts` with an explicit transport request, all fields of one object in one call.
4. Read the target language again and compare it with what you wrote.
- **CDS views:** use `target_type: "cds_entity"`. It covers the named view and its metadata
  extension (DDLX) together. It does not cover the views below it: in a RAP stack, do one pass for
  each view (`ZI_...` and `ZC_...`).
- Which object types a system supports depends on its release: each tool's description lists
  them, read from the system when LISA starts.

**Without LISA: XCO I18N runner.** Where the release has `XCO_CP_I18N` (ABAP Cloud, S/4HANA
2020+), write the translations from a `$TMP` runner (a report with a `RISK LEVEL HARMLESS` test
class, run as a unit test; delete it afterwards). It covers message classes, metadata extensions
(header info, facet / line item / field labels), data elements, domains, data definitions, text
pools and text tables, and records `LANG` entries in a new task of the request:
```abap
DATA(scenario) = xco_cp_cts=>change_scenario->transported( '<request>' ).
xco_cp_i18n=>target->message_class->message( iv_message_class_name = '<MSAG>'
                                             iv_message_number     = '012'
  )->set_translation(
    it_texts = VALUE #( ( xco_cp_message_class=>text_attribute->message_short_text->create_text(
                            xco_cp=>string( `German text` ) ) ) )
    io_language = xco_cp=>language( 'D' ) io_change_scenario = scenario ).
```
- `get_translation` raises when there is no translation yet: catch it in the read pass.
- A facet label is addressed by its 1-based position in the field's `@UI.facet` array. Inserting a
  facet shifts the positions, and existing translations then sit on the wrong facet: check them
  after every facet change.
- After translating an abstract entity used as an action parameter, re-activate it so the OData
  metadata shows the new language.

## How ADT and ADT-based MCP servers behave (verified in practice)
- **The syntax check is not the release check.** It stops at the first error (to validate code
  after a line that depends on a not-yet-activated object, remove that line and check again), and
  it passes code that uses objects the system blocks for ABAP Cloud. Only ATC with the clean core
  variant, or activation, shows those.
- **Activation and unit tests run in the development client.** A test client whose settings forbid
  repository changes (message `TK730`) is still the right place for data checks; mark it read-only
  in the project.
- **Server settings are read at start.** After changing an MCP server's environment (for example a
  switch that allows transportable edits) restart or reconnect that server; until then the old
  behaviour stays.
- **A blocked write can leave a lock.** Some servers take the ADT lock before checking whether the
  write is allowed. The next attempt then fails with "user X is currently editing"; a lock handle
  from another session cannot release it, the user deletes it in `SM12`.
- **Locks are stateful.** ADT keeps the lock in a stateful HTTP session. Where the client does not
  keep that session between LOCK and PUT (seen on SAP_BASIS 7.40), creating an object works but
  every source update fails with an invalid lock handle. Do not retry: plan the source as a file the
  user pastes.
- **Not every object type can be written.** If the server cannot create an object type (often
  domains, data elements, function groups), generate it with a report or class using the XCO
  library (`XCO_CP_GENERATION`) on releases that have it, or hand the definition to the user.
- **OData V4 service group publishing is per client** (`/IWFND/V4_ADMIN`). Published in the
  development client does not mean available in the test client: a Fiori app then fails with
  "Service group not published" and HTTP 404 on `$metadata`.
- **Cross-client reads:** `SELECT ... FROM ... USING CLIENT '<nnn>'`, with `USING CLIENT` after the
  whole `FROM` / `JOIN` clause.
- **Check the transport need before every write** to a package (the server's transport check, or
  ask); do not guess from the package name.
- **Write objects one after another.** Parallel writes collide in the object directory.
- **A create that stopped halfway** (preflight error, missing package, abort) can leave an object
  directory entry without source ("exists but has no source code stored"; a new create then fails
  with "Error when creating object directory entry"). Write the source with **update** under the
  same name instead of creating again; check the inactive objects first.
- **Batch activation can report "active" for an empty stub** (an interface without methods, an
  exception class without its super class), even when the batch failed. After every batch or
  abort, check the inactive objects and read the source back; otherwise tests and ATC run against
  the old active state.
- **"Implementation missing for method X" after activation is often a compile error** that the
  activation log does not show. Run the syntax check on the **inactive** version to see it;
  activating again does not help. At runtime the method is simply missing
  (`CALL_METHOD_NOT_IMPLEMENTED`).
- **The first activation or test run after a new object** sometimes reports stale errors or runs the
  old compiled version. Repeat once without a change before you debug; count a result only from the
  second run.
- **Where-used finds only static references.** Names held as text (class names in configuration,
  entity names in strings, dynamic calls) need a source text search as well.
- **Destructive activation** (removing or renaming columns of a table with data) only after a
  backup of the rows was made **and its output shown**, not after a message that it ran. Renaming
  all fields in one step can lose the content; change tables and dependent views in steps.
- **Some objects are created by hand in ADT**, not through a generator class or an MCP server:
  transportable objects that are not source code (application log object, authorization object,
  IAM app, business catalog, business role, job catalog entry and template). The AI stops and hands
  over type, name, package and full content, and continues after confirmation. Generator APIs for
  these have left orphan objects that could be neither deleted nor moved.
