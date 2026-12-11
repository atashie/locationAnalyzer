---
name: feedback-reply-style
description: "How the owner wants replies written - plain English via the plain-english skill, bullets, numbered asks that each carry their own context, and next steps split into mine vs theirs"
metadata:
  type: feedback
---

*Copied on 2026-12-11 from the machine-local memory store, where it was the only copy (cleanup
plan D-4). The text is unchanged except for links to notes that exist only in that store.*

Write reports in plain English, with bullets where possible. Always separate **steps I intend to
implement and why** from **steps the owner needs to implement or approve**.

**Number every ask** (2026-11-17). They reply by number.

**Every ask must stand on its own** (2026-11-23). One sentence on what is being asked, one on what
goes wrong if it is left alone, then the recommendation. If an ask only makes sense after reading
the section above it, it is not written yet.

**Run reports through the `plain-english` skill**, or `simple-english` for documentation, never
both on one text. Give any term this project invented a plain gloss the first time it appears, or
leave the term out. Shorthand belongs in the code and the notes, not in a report to the owner.

**Why:** the owner has corrected this three times. 2026-11-16: "I don't like how we are
communicating with each other... always delineate planned or possible next steps by plans that I
intend to implement and why vs steps that I'd need to implement or approve". 2026-11-17: "Please
start numbering your asks to make responses easier". 2026-11-23: "We do not communicate well with
each other. Please try using plain-english / simple-english when communicating, and (succinctly)
contextualize each ask." The first two fixes were adopted and the prose stayed dense, which is why
a third correction came.

**How to apply:** before sending, read the asks alone with the rest of the message hidden. If one
cannot be answered from its own text, rewrite it. Full write-up in
`docs/engineering-notes/feedback-write-for-a-reader-who-was-not-here.md`. See
[[project-phase1-s3-progress]].
