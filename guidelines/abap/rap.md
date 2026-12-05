# RAP and EML: rules for writing behavior definitions, handlers and tests

Read this before you write or change a RAP business object: CDS entities of a BO, behavior
definitions (BDEF), behavior pools, savers, EML in any class, and their tests. It adds RAP rules to
`guidelines/abap/development.md`, whose definition of done still applies. The platform facts behind
these rules, with error messages word for word, are in the skill `rap-implementation`
(`references/platform-notes.md`). Open it when an activation or a dump surprises you.

## Reading and changing data

- **Read your own BO with EML in the transactional phase.** Validations, determinations, numbering,
  feature control and every handler use `READ ENTITIES … IN LOCAL MODE`; another BO is read with
  `READ ENTITIES OF <BO>`. `SELECT` on the BO's view or table does not see the transaction buffer, so
  changes of the current LUW are missing. The ADT warning "Unprivileged SQL … violates transactional
  contract" is a defect, not noise.
- **Exception: searching other instances.** EML reads only by key. To find *other* instances by a
  field (for example "at most one active record per X"), read the saved state with
  `SELECT … WITH PRIVILEGED ACCESS` on the BO's table, read only, and add a comment why. Instances
  changed in the same request are missing from that result: say so where it matters.
- **Code outside a RAP transaction** (jobs, console classes) may use `SELECT`; it sees saved data only.
- **No EML in a loop.** Read all needed instances with one `READ ENTITIES`; several entities of one BO
  go into one long-form statement (`READ ENTITIES OF <BO> ENTITY … ENTITY …`). If a read needs the
  result of an earlier one, read level by level, not instance by instance. Build the input tables of
  `CREATE`, `UPDATE`, `DELETE` and `EXECUTE` in the loop and send them after the loop with one
  `MODIFY ENTITIES`. Generic code uses `READ ENTITIES OPERATIONS` / `MODIFY ENTITIES OPERATIONS`.
- **One statement, no duplicates.** The same operation for the same entity appears once per
  statement (put all rows into one table). The same instance twice in `UPDATE`, `DELETE` or `EXECUTE`
  is a contract violation that dumps and cannot be caught; an `UPDATE` without a changed field is one
  too. Merge duplicates and drop unchanged rows before the call. Dependent requests (`%cid`,
  `%cid_ref`, create by association) go into the same statement; when the order of independent
  requests matters, use separate statements.
- **Evaluate the responses per instance.** Request `FAILED` and `REPORTED` and handle every entry.
  Never use the pragma `##EML_FAILED_MISSING_OK` to skip the handling. An action that changes data
  with an inner `MODIFY` passes its `failed` and `reported` on; otherwise a rejected change looks
  like a success.
- **A single instance on its own** (to keep its error away from the others) is the only reason for
  EML in a loop. Comment why.
- **After a failure, `ROLLBACK ENTITIES`.** A pending failed request makes the next `COMMIT WORK` of
  the session end in an uncatchable dump.

## Transaction phases

- **The handler has the MODIFY contract:** no database change, no `COMMIT` / `ROLLBACK`, no bgRFC,
  no application job API (`cl_apj_rt_api=>schedule_job` writes with `INSERT`), no bgPF
  `save_for_execution`. These belong in the late save phase: a saver (`with additional save`,
  `save_modified`), and there without `COMMIT` too.
- **An action that must start background work** records the request in a static buffer class; the
  saver schedules the job. Schedule the job with a start time (`is_start_info-timestamp`), never with
  `start_immediately`: that runs an implicit `COMMIT WORK`.
- **An action does not write its own tables in the interaction phase.** Put the result into a static
  buffer; the saver writes it. `save_modified` runs even when the action changed no instance.
- **Do not touch the instance to trigger a save** (for example by updating `LastChangedBy`): it moves
  the ETag, triggers follow-up logic and breaks the next click in the app.
- **A determination on save must not trigger itself.** Trigger it on the business fields it reads,
  not on fields it writes; otherwise the framework stops with "Infinite loop caused by cyclical
  triggering of on-save determinations".
- **Validations of a draft BO** go into `draft determine action Prepare { validation …; }`.

## Messages and Fiori Elements (OData V4)

- **An action that reports to the user returns its instance:** `result [1] $self` in the base BDEF;
  the handler reads the instances without `failed` (`READ ENTITIES … IN LOCAL MODE … ALL FIELDS`) and
  returns them unchanged as `%param`. The app then shows the message as a coloured line on the object
  page; without a result, a single success message is only a toast that disappears. Not needed for
  technical, `static` and `factory` actions, or for BOs without a Fiori Elements app.
- **Warning only before a step that changes data and deserves confirmation.** Fiori Elements sends
  `Prefer: handling=strict`: the backend treats a warning like an error (HTTP 412), the app asks
  "Proceed anyway?" and sends the request again, so the action runs twice. Use
  `severity-information` when nothing that changes data follows, or when the action stores its finding
  anyway. Use `severity-error` with `failed` when the step must not happen.
- **Field findings of a validation are state messages:** set `%state_area` (the validation name) and
  `%element-<field> = if_abap_behv=>mk-on`. First add one entry per instance with only `%tky` and
  `%state_area` to clear the old messages of that area; otherwise a fixed finding stays. A message on a
  child also needs `%path`.

## Texts

- **No user-visible text in the code.** Messages, error texts, validation messages, log entries,
  alerts, reasons and display values go into the message class of the area (placeholders `&1` to
  `&4`); a fixed text without parameters may be a text element. At most 73 characters per message and
  50 per placeholder; a long dynamic part is appended after the message, not put into a placeholder.
- **How to read them:** in RAP handlers `new_message( id number severity v1 … )`, not
  `new_message_with_text`; as a string through `MESSAGE … INTO` (allowed in ABAP Cloud; `MESSAGE`
  without `INTO` is not). Exception classes carry T100 messages, not free strings.
- **No logic on texts.** Compare technical codes, never display texts.
- **Technical strings are not texts:** constants, status codes, object, field and RTTI component
  names, keys and parameter names stay strings. Test classes and developer console classes are
  exempt; a test checks a text through its message, not through a literal.

## Objects the AI does not create

- **Transportable objects without source code are created by a person in ADT:** application log
  object, authorization object, IAM app, business catalog, business role, job catalog entry and job
  template. Do not call setup or generator classes (`CL_APJ_DT_CREATE_CONTENT`,
  `CL_BALI_OBJECT_HANDLER=>CREATE_OBJECT`) or write a helper program for it: such calls have left
  orphaned objects that could be neither deleted nor moved. Stop, deliver object type, name, package
  and the complete content, and continue after the user confirms.
- **Object types your tool cannot write** (for example CDS simple types `DEFINE TYPE`): stop and
  deliver the same instructions. Do not fall back to a weaker technique.
- Source objects (classes, interfaces, CDS, BDEF, tables) and everything created at runtime
  (scheduling a job from a template, configuration data) are not affected.

## Format and names

- **Format with the backend ADT formatter before you write:** `SAPLint format` in ARC-1, Ctrl+Shift+F
  in ADT. It uses the connection user's settings, so the result matches what a developer gets. Never
  use `lint_and_fix` to format: its keyword-case fix lowercases CamelCase names (`TravelId` becomes
  `travelid`).
- **Write CDS and BDEF names exactly as in the DDL:** entity names, aliases, elements, actions and
  determinations keep their CamelCase in ABAP source (`ENTITY Travel`, `<Root>-TravelId`). The
  formatter keeps CamelCase but cannot create it. Everything defined in ABAP stays lowercase.
- **Existing code** is reformatted only when it is rewritten anyway; no commit that only changes the
  format.

## Tests

- **`RISK LEVEL HARMLESS` tests never reach a real commit.** `COMMIT ENTITIES` in tested code writes
  to the database even in a unit test. Persistence cases go into a console run with clean-up, or use
  `COMMIT ENTITIES IN SIMULATION MODE` (validations and determinations run, nothing is written), then
  `ROLLBACK ENTITIES`.
- **Use `COMMIT ENTITIES RESPONSE OF <BDEF> FAILED … REPORTED …`** (typed, one table per entity). The
  generic `COMMIT ENTITIES RESPONSES …` returns tables a component loop cannot read, so a rejected
  validation goes unnoticed.
- **One key per test case** when SQL and EML touch the same table in one session; buffer, locks and
  draft administration interfere otherwise. Records created with SQL must be valid for the BO's
  validations.
- **Classes that implement framework interfaces** (SADL, RAP query providers) get a unit test that
  calls the method: "Implementation missing for method X" at activation often hides a compile error.
- **Repeat a surprising first run once** after activating a class or test method; count only the
  second run.

## When tools disagree

- **Activation on the target system decides.** When a lint or preflight hint contradicts SAP
  documentation, write it, activate it, and believe the activation. Lint and preflight have been wrong
  about the unnamed draft admin include, client handling and `authorization master ( none )`.
- **Batch results are not proof.** After a batch create or activation, cross-check inactive objects
  and read the sources; a batch can report "active" for an empty stub.
- **The where-used list finds static references only.** Names used as text (dynamic EML, RTTI,
  configuration) need a text search.
- **An emulator outside SAP is not evidence.**
  [Open RAP Runtime](https://github.com/ClementRingot/Open-RAP-Runtime) (MIT) runs a RAP BO
  without an SAP system: PostgreSQL, ABAP transpiled to JavaScript, OpenUI5. Use it only to learn
  RAP or to show a prototype before a system exists. Its own list of known gaps covers handler
  rules, EML forms, draft and `$metadata`. Never count a result there as passing: test and activate
  on the SAP system.

## Definition of done: RAP additions

On top of `guidelines/abap/development.md`: the activation of the whole BO stack is green (no
"Implementation missing" left), ATC with the system's cloud variant has no priority 1, no EML
statement sits in a loop without a comment, every `MODIFY` / `COMMIT ENTITIES` evaluates its
responses, and every user-visible text is in a message class.
