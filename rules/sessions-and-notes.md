# Sessions and notes

The project folder is the memory that survives sessions, machines and AI tools. A session is
disposable; the notes are not. Do this without being asked.

## Write as you go, in the project folder
- After every meaningful step (a finding, a root cause, a decision, a working build, a dead end)
  update the file that owns the topic, in the same turn:
  support case -> `support/cases/<id>/case.md`; product -> `products/<p>/STATUS.md` (+ decisions);
  implementation or spike -> `implementations/<topic>/README.md`; defect -> `bugs/<ticket>-<slug>.md`.
  No topic file yet: create it from the structure in `guidelines/notes.md`.
- Keep *established* and *assumed / not verified* separate. Mark uncertainty in the file itself
  ("not verified", "observed once", "documented, not tested"), not only in the chat; a placeholder
  must not look like a finished statement.
- **Every finding goes to exactly one place**, filed when you find it, not at the end:
  a platform fact (true on any system of that release) -> the project's `support/kb/` or knowledge
  notes, with its evidence; a decision -> `decisions/` (ADR); an open question -> a ticket or the
  topic file, with who must answer it; how a component is built or operated -> its `README.md`;
  a pattern that worked -> a candidate rule in the topic file, promoted to the project `AGENTS.md`
  or the kit only after a second, independent case. A change somebody made by hand in the SAP
  system is a finding too; otherwise the next session overwrites it.
- Before the session ends, or when the user switches topic: write **Now / Next** (where we stopped,
  the first concrete step to resume, open questions) in the topic file or `.claude/CONTINUITY.md`.
  The next session must be able to start from the notes alone.

## Never write back from a stale copy
When you work on a copy (an export, a staged working copy, a file you read earlier in the session,
a bridge to another machine), the original may have changed since. Immediately before you write,
read the current state again and apply your change to that state. If it differs in places you did
not mean to change, do not write: report the difference. Overwriting a newer state undoes
someone's work, and nobody notices.

## One session, one topic
- Start a new session for a new task or topic, after a task is finished, and when the context is
  more than about half full or has been compacted once. Say so when you notice it ("good point to
  start a new session; Now/Next is written in X").
- At session start in a project: read `AGENTS.md`, `.claude/CONTINUITY.md` if present, and the
  topic file of the task before doing anything else.

## Notes vs memory
- Project knowledge (facts about systems, code, cases, decisions) goes into project notes:
  readable by every AI tool, versioned in the project's local git, available on the next machine.
- Tool memory (Claude auto-memory and similar) is only for short preferences and corrections about
  how to work, and pointers to notes. Do not keep project knowledge only in memory.
- A lesson true in every project goes into the kit (`rules/` or `guidelines/`), not into memory.
