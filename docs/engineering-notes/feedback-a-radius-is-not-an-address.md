---
name: feedback-a-radius-is-not-an-address
description: "When a spatial search comes back empty, compare the identifiers the record already carries before concluding anything; and name the geometry a distance was measured between"
metadata:
  type: feedback
---

*Copied on 2026-12-11 from the machine-local memory store, where it was the only copy (cleanup
plan D-4). The text is unchanged except for links to notes that exist only in that store.*

Two rules that cost three wrong write-ups of the same three records in one day (2026-11-19), all
in `docs/engineering-notes/feedback-verify-the-shape-of-the-risk.md` as instance **62**:

**A radius is not an address.** A record usually carries a street address, a store number or a
brand, and those are stronger evidence of identity than any distance. Compare them BEFORE trusting
a spatial search. A 250 m search said a Walmart pickup bay stood alone; an open Foursquare
`Walmart Supercenter` carrying that record's **own street address** sat 462.9 m away.

**A distance is not a number until the geometry it was measured between is named.** Point to
polygon, point to centroid and polygon to polygon are three different quantities. Measuring to OSM
feature centroids recorded a bay as 40 m from a shop it is **inside**, and another as having
nothing within 250 m when a shop was 209 m away.

**Why:** both failures look like evidence. An empty search and a measured distance both read as
facts about the world, and neither says which question it actually answered. The asymmetry is what
makes it dangerous: the conclusion "nothing is there" is the one that lets you stop looking.

**How to apply:** when a search comes back empty, say in the written record **how far it looked and
by what geometry**, as part of the claim. Then check the record's own identifiers. See
[[project-phase1-s3-progress]] and the Documentation section of `CLAUDE.md` — the full instance, with the
measurements, is instance 62 of [[feedback-verify-the-shape-of-the-risk]].
