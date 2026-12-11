---
name: feedback-fix-the-claim-not-the-defect
description: "A fix to code is half a fix; the other half is every artifact that code already wrote. Grep for the sentence, not the symbol, and not the previous instance's sentence"
metadata:
  type: feedback
---

*Copied on 2026-12-11 from the machine-local memory store, where it was the only copy (cleanup
plan D-4). The text is unchanged except for links to notes that exist only in that store.*

Three times in four days (2026-11-19 to 2026-11-22) a repair landed on the thing that was wrong
and missed the **claim** that was wrong, which lives in more places:

- fixed three table entries, left the table header asserting what they had just retracted
- fixed the screen, left the twenty entries the broken screen had already written -- **ten of 23
  published-record admissions still named a pickup bay, a bakery or an optician as the evidence
  that a supermarket exists**
- the write-up of the lesson repeated the error in the paragraph announcing it

**Why:** code is re-run and self-corrects. A sentence written into a table, a sheet, a note or a
commit message is read by the next session as current, and it never re-derives itself. So an
artifact downstream of a fixed generator is stale the moment the generator changes, and nothing
announces it.

**How to apply:** after fixing anything, name the artifacts that thing has already produced -- the
tables it wrote, the sheets, the notes that quote its numbers -- and go and look at each one. Grep
for the **sentence**, across every tracked file, and check it is **this** instance's sentence: the
grep after the second repair searched for the first repair's phrase. Then ask whether any test
reads what a record *claims* rather than merely that it *exists*; rewriting all twenty reasons
broke none of fifty-one tests.

See [[feedback-a-radius-is-not-an-address]] for the sibling rule about absent evidence, and
the Documentation section of `CLAUDE.md` -- the full instance, with the ten records named, is in the repo
under `docs/engineering-notes/feedback-verify-the-shape-of-the-risk.md` as instance 63.
