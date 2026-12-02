# Decisions (ADRs)

Two kinds of documents, kept apart on purpose:

| | Rules, guidelines, conventions | Decisions (ADRs, this folder) |
|---|---|---|
| Say | **what** applies | **why** it applies, and what was rejected |
| Change | in place, whenever needed | never rewritten; replaced by a new ADR or amended |
| Read | during daily work | when you want to change or question a rule |

If both are merged, one property is lost: either the rejected alternatives disappear at the next
rewrite, or the rules turn into an archive nobody reads.

## New ADR, amendment, or nothing

Check in this order:

1. **New ADR** (next number, from `0000-template.md`): the answer reverses the core of an accepted
   ADR, or the old ADR is no longer readable because of its amendments. The old one gets
   `status: superseded` and `superseded_by`.
2. **Amendment** to the existing ADR: the answer extends, refines or corrects single points and the
   core stays. Add a section `## Amendment YYYY-MM-DD: <title>` at the end, with its own
   "Decided by ... on ...", alternatives and consequences. Delete and rewrite nothing above it.
3. **No ADR**: the question is local to one object or ticket and never touched a rule. The ticket
   or the object's notes are the record.

## Habits

- Cite an ADR by number in running text ("ADR 0007"), not by path. Numbers survive moving a file.
- Front matter holds status, date, decision maker and what it affects; the text does not repeat them.
- `accepted` needs a named person in `decided_by`. A decision without a name is a guess.
- Every open point of an accepted ADR has a ticket or question; otherwise nobody plans it.
- An AI session drafts ADRs with `status: proposed` and `decided_by: null`, with evidence, options
  and a recommendation. It sets `accepted` only on explicit instruction, with the name it was given.
