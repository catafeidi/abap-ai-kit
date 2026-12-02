# ABAP object orientation and architecture

Applies to every ABAP project. Style details: `clean-abap.md` (and the full guide in skill
`clean-abap`, chapters Classes, Methods, Error Handling, Testing). Patterns with ABAP code:
cheat sheets `04_ABAP_Object_Orientation` and `34_OO_Design_Patterns` (skill `sap-abap`).

## Principles
- **Classes over function modules and forms** for new logic; function modules only where the
  technology needs them (RFC, update task, classic BAdI shells) and then as a thin shell that
  delegates to a class.
- **Program to interfaces.** Every dependency that touches the outside world (database, RFC,
  HTTP, files, time, user, other components) sits behind an interface. The class receives it in
  the constructor (constructor injection); a factory or a composition root creates the real
  objects. Tests pass doubles.
- **One responsibility per class**; small public interfaces; members `PRIVATE` by default; classes
  `FINAL` unless built for inheritance (prefer composition to inheritance).
- **Layers that only call downward:** entry point (report, RFC shell, HTTP handler, RAP behaviour)
  -> application service / use case -> domain logic -> adapters (persistence, remote calls). Domain
  logic does not know about HTTP, ALV or JSON.
- **Exceptions:** one exception super class per component (`CX_STATIC_CHECK` for expected errors the
  caller must handle, `CX_NO_CHECK` for programming errors), message classes or T100 texts, and
  `previous` kept when you wrap.
- **Immutable values** where possible (`READ-ONLY` attributes set in the constructor, value objects
  for keys and money); avoid global state and static attributes that hold data.
- **No hidden LUW control:** reusable classes do not `COMMIT WORK`; the entry point owns the
  transaction (in RAP the framework does).

## Patterns that pay off in ABAP
| Need | Pattern |
|---|---|
| Choose an implementation by platform / customizing | strategy + factory (or BAdI) |
| One entry point, many operations (HTTP endpoints, commands) | command objects + a dispatcher |
| Replace a dependency in tests | interface + constructor injection (test double) |
| Expensive or remote reads | repository class behind an interface, with a cache if needed |
| Legacy code without seams | extract an interface around the legacy call (adapter), test the new code |
| Notify several consumers | events (`RAISE EVENT` / RAP business events) instead of direct calls |

Avoid: singletons that hold state, utility classes with dozens of static methods, deep
inheritance, "manager" god classes, boolean parameters that switch behaviour.

## For RAP (ABAP Cloud projects)
Follow the RAP reference scenario (SAP Flight reference, see `SOURCES.md`): CDS data model ->
behaviour definition -> behaviour implementation -> projection -> service definition / binding;
determinations and validations instead of logic in the UI; one RAP BO per business object.
Names: `naming.md`. Implementation rules and platform facts: `rap.md`.

**Build the layers one after another, only as far as requested:**
1. `R_<Name>TP` with the behavior definition: always first, also when no extension is planned.
   With it, the BO works from ABAP through EML; a backend-only order can stop here.
2. `I_<Name>TP` (BO interface): only when other BOs or programs need a stable API.
3. `C_<Name>TP` and metadata extensions: only when the presentation is clarified and asked for.
   Not "for completeness". If the root gets a projection, each composition child with its own UI
   gets one too; leaving one out is a decision with a written reason.
4. Service definition and binding: a separate step, once the consumption channel is known.
5. Extensibility (`E_` view, `@AbapCatalog.extensibility`): only for a real need; it is a
   non-breaking addition to `R_` later.

**Draft follows from the consumption channel, not from technology.** Decide the channel first,
then draft, then the projection:

| Channel | Binding | Draft |
|---|---|---|
| Fiori Elements or the generic preview; users save and continue later | OData V4 - UI | yes; without draft, create and edit buttons are simply missing (no error) |
| Programmatic consumers only | OData V4 - Web API | optional; writes without draft work reliably only here |

As long as the channel is open, draft stays open too: a guessed "no draft" makes a later UI
projection useless.

**Persistence (ABAP Cloud).** Prefer a CDS table entity (`DEFINE TABLE ENTITY`) below `R_` where
the release offers it (BTP ABAP environment; check S/4HANA releases before relying on it): it is
the ABAP Cloud successor of the DDIC table and carries a full composition tree including draft.
Check per BO: SAP states that table entities cannot be extended and do not support analytics; a BO
that needs customer fields or feeds analytics keeps a classic table. Decide client handling
(`@ClientHandling.type`) per table explicitly and write down why; active and draft persistence
must have the same value, and changing it later can block activation.

**Reads never go through an adapter.** With managed persistence, `READ` and queries run as plain
SQL against the local table or its projection; no custom read handler that calls a remote system
per request. Remote calls belong in a replication job or in the save sequence of create / update.
A local copy exists to make joins and lists fast; a live call per read defeats it.

**Replicating data from another system** (master data from an ERP into a BTP app, and similar):
- **Prefer pull as the baseline** and let events only trigger a pull run. Event delivery is never
  fully guaranteed, so keep a periodic reconciliation as the fallback even in an event-driven
  design.
- **The source owns its fields.** For fields owned by the source, the source wins; local
  extension fields have no counterpart there and are never overwritten by a replication.
- **One mapping place.** A reader per source and API version converts everything (fields, types,
  keys, defaults for fields an older version lacks, truncation) into one canonical row type; the
  writer stays generic. Test the reader with sample rows of the source.
- **Write through the BO, not around it.** Writes go through RAP (EML) so the BO protects itself;
  Open SQL only after a measurement shows RAP is too slow, as a documented exception. Protect a
  replicated BO with `internal` standard operations, a dedicated action secured by its own
  authorization, and privileged mode switched off.
- **Write only what changed.** Compare each page with the stored rows (one read per page): create
  new rows, update changed ones, only stamp unchanged ones with the run id.
- **Deletion needs a complete read.** Delete only in a full reconciliation, only rows with an older
  run id, and only after a count check against the source proved the read complete (count again
  before the delete phase; a difference, a cancellation or a page error deletes nothing). Prefer a
  reversible deletion flag that the next delivery resets. When local records refer to a replicated
  record, decide what happens to them when the source deletes it (block the deletion, flag them too,
  or delete them with it) and test that case.
- **Duplicates in the source** (by the key in the target, after conversion): discard both rows,
  log one error per key, keep the existing target row and exclude it from the delete phase.
- **Delta** reads rows whose change marker is newer than the watermark minus an overlap and never
  deletes; a full run at a longer interval finds deletions and resets the watermark. A delta filter
  never sees physically deleted records. Only use a change marker that the source sets on every
  business change, and check its time zone.
- **Children** (texts and similar) replicate with their root in one transaction and are replaced as
  a whole.
