---
status: proposed        # proposed | accepted | rejected | superseded
date: YYYY-MM-DD
decided_by: null        # the person who decided; required once status is accepted
superseded_by: null     # "NNNN" when status is superseded
affects:                # one entry per thing it governs: a rule, a package, an object, a process
  - ""
---

# ADR NNNN: <title>

> Copy this file as `NNNN-<slug>.md` with the next free number. Delete this note.
>
> An ADR says **why** something applies and what was rejected. What applies goes into the rules,
> guidelines or conventions of the project; the ADR is the rationale behind them. After it is
> accepted, an ADR is not rewritten: a changed decision gets a new ADR, and the old one becomes
> `superseded`. Small refinements go into an amendment at the end (see `README.md`).
>
> Status, date, decision maker and what it affects live in the front matter above, nowhere else.
> `decided_by` stays `null` until a person is named: an AI session proposes, a person decides.

## Context
What was the starting point? Which problem had to be solved, under which constraints?

## Decision
What applies from now on. One sentence if possible, then the details.

## Rationale
Why this option and not the others. Name the evidence: SAP documentation, a test on the system,
a measurement.

## Rejected alternatives
One short paragraph per alternative and why it lost. This is the most valuable section: it stops
the same discussion from starting again in six months.

## Consequences
What changes because of this decision: rules, code, effort, risks, follow-up work.

## Open points
What this ADR leaves open, each with a ticket or question so that it stays visible. Delete the
section when there are none.
