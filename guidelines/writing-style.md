# Writing style: plain English for project documents

For documentation, guidelines, ADRs, tickets and notes that other people read. Most readers of SAP
project documents are not native speakers: write correct and precise, but as simple as possible,
at about level B2. The model is Simplified Technical English (ASD-STE100), without its full rule set.

1. **One sentence, one statement.** 25 words at most. Split long sentences. Put an aside in its own
   sentence, not between dashes.
2. **Active voice, present tense.** "The job writes the log", not "the log is written by the job".
3. **Common words.** "use", "before", "after", "about", "if", "to". Not "utilise", "prior to",
   "subsequently", "with regard to", "in the event that", "in order to".
4. **No idioms, no vague phrasal verbs.** "simple test", not "rule of thumb"; "do", not "carry out".
5. **Obligation words.** "must" is an obligation, "must not" a prohibition, "may" a permission,
   "should" a recommendation. Never "shall" or "is to be".
6. **One term, one word.** Pick the established term (SAP documentation, the specification) and keep
   it. No synonyms for variety; a glossary helps when the project has its own terms.
7. **Short noun chains.** Two nouns in a row at most: "the rule that checks the mapping", not
   "mapping status validation rule".
8. **Lists instead of semicolon chains** when a sentence has three or more conditions.
9. **Mark uncertainty in the document**, not only in the chat: "not verified", "observed once",
   "documented, not tested". A placeholder must not look like a finished statement.
10. **Do not change** quotes, SAP message texts or UI labels: they must stay searchable as they are.

Check a file: `python scripts/docs/plain_english.py --max 25 <file>`. It reports long sentences
and words to avoid; it never blocks.
