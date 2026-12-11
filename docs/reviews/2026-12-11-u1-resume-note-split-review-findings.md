# Review findings: cleanup unit U1, the resume-note split and corrections, 2026-12-11

Recorded before any repair. Subject: `054fedc` and `f0c9e49`, and through them `dc714e3`, which
had no review until now. Prompt: `2026-12-11-u1-resume-note-split-review-prompt.md` (`39c571b`).
Raw replies, verbatim: `2026-12-11-u1-resume-note-split-codex-raw.md` and
`2026-12-11-u1-resume-note-split-antigravity-raw.md`.

Both reviewers ran read-only and neither saw the other's reply. Both say they read all eight
archived ranges in full. Each finding says who found it and what the review session checked.

## Verdict

**The split is sound and the numbers are right. The new list of standing decisions is not
trustworthy yet, and one published claim is measured on the wrong layer.**

Sound, by both reviewers and the review session:

* The split is a pure move. The review session checked it from git objects: 2,468 source lines,
  941 kept, 1,527 moved, in order, nothing lost; the only added lines are 8 pointers, the archive
  header and its markers.
* All ten table sizes match the modules (both reviewers imported them). 77 ledger instances.
  2,299 tests collected. Next ask 38. Asks 29 and 30 open.
* The archive is identical in both commits. Nothing under `docs/reviews/`, `docs/experiments/`,
  `docs/research/` or V2 code changed.
* The three copied notes match the machine-local originals; all 76 notes are indexed.

Neither reviewer could check the passed, failed and skipped counts. They rest on the coding
session's run.

## P1

### U1-1. "One household in twenty" was measured on a layer the page does not open on

*Both reviewers, independently. Checked by me.*

The resume note says that with the Census geocoder "about one household in twenty is given the
wrong yes or no at the 20-minute threshold the page opens on -- 4.93%". `dc714e3` wrote it.
`f0c9e49` kept it and copied it into `docs/s3-decision-report.md`, dropping "structure-weighted"
on the way.

* `docs/experiments/s3-20-what-a-geocoder-costs.json` line 3: `"layer":
  "own_triangle_grocery_walk"`.
* The published manifest has `default_on: true` on `own_triangle_supermarket_walk` only. The
  grocery layer is off by default.

So 4.93% is a figure for the switchable grocery layer. The rate on the view a household opens is
**unmeasured**. It is unlikely to be the same: `s3-19` measured both layers for a one-cell error,
and Antigravity reads from it 7.80% on the supermarket layer against 5.49% on grocery at 20
minutes (not checked by me beyond confirming that `s3-19` holds both layers). The 5.5%, 16.4% and
28.4% figures in the same paragraph are the grocery layer's too.

This is the defect ask 26 repaired on 2026-12-01 for `measure_drawn_pixel.py`: a measurement
left reading the old default layer after the default changed. It is also the headline of commit
`8e36260`, which has had no review.

**What should change:** in the resume note and the decision report, name the layer and say
"structures". State the opening view's rate as unmeasured. Whether to run `s3-20` on the
supermarket layer is a measurement, not a document fix, and belongs with the review of
`8e36260`.

Two smaller errors in the same paragraph, both from `dc714e3` (Antigravity): the caveat about the
truth set is attributed to the "first line" of `data/geocode_bench.json`, which is raw JSON; the
sentence is in `docs/experiments/geocoding.md`. And `dc714e3`'s message said two asks were open
while naming three.

### U1-2. The standing-decisions list leaves out live items

*Both reviewers. Four source passages checked by me.*

The note now says "everything in those lines that was still in force has one line" in the new
section. It does not. Missing:

| source lines | item | found by |
|---|---|---|
| 2134-2138 | **The slider budget with every criterion on is unmeasured, "and that is still an owner item."** The note now treats Auto-bench as done because a real pointer pressed it on 2026-12-02; that run had one criterion on. | Codex; checked |
| 403, 473-474 | Ask 17: grocery scope is a choice. "Criteria are INTERSECTED, so alternative scopes must never both be on." | both; checked |
| 554-559, 1009-1017 | Owner decision 2026-11-19: collection bays come out together with their replacement parent stores or not at all. Three are still held. | Antigravity |
| 540-542 | "Never write a bare 'published grocery is N'": say selected or published, and give the build date. | Antigravity |
| 512 | Run reports through the `plain-english` skill. The list says this is repeated elsewhere in the live note; the repeat does not name the skill. | both |
| 1585-1586 | "Predict a number before believing a mechanism", and name the number that would refute it. | Codex; checked |

### U1-3. The list gives the owner decisions the owner did not make, and widens one

*Both reviewers. Three checked by me.*

Under "Owner decisions in force":

* **"Do not open a Yelp account for the V2 job."** The source (2335-2337) is the author's licence
  conclusion. No owner statement is recorded. *(Both; checked.)*
* **"Ask 22 was refused."** The owner said yes to ask 22. The session refused to apply its own
  recommendation, which was wrong. That is a session action the owner has not overturned, not an
  owner decision. *(Antigravity; consistent with the note's own table, "yes, apply ... REFUSED.
  My recommendation was wrong".)*
* **Parks.** The owner's words were about "parks on the Harris nuclear site". The list states a
  general rule for any site. *(Codex; checked: line 877 opens "Parks on the Harris nuclear
  site:".)*
* **30-second units.** The note quotes "30-second units: not taken. Document the rounding
  instead" as "the owner's words". That is the author's heading. The owner's recorded words are
  "this is fine, but note the upward rounding issue in documentation". *(Both.)*

And under "Open, and the owner's":

* **The ALDI at 4241 Louisburg Rd.** The live note itself, further down, records ask 2 of
  2026-11-18 as "ANSWERED: KEEP", with the doubt kept on the record. Whether the store moved is
  unresolved; what to do about it is decided. It is not an open owner item. *(Antigravity; Codex
  notes the same context.)*

### U1-4. The 3j retraction covers a page the retracting test did not open

*Antigravity; Codex confirmed the retraction without separating the two pages. Banner checked by
me.*

`f0c9e49` marks item 3j's quirk, "the overlay needs a scrollbar drag to paint", as retracted on
2026-12-01. The 2026-12-01 test drove the **local loopback spike**. Item 3j is the **standalone
review page** built by `make_review_page.py`, where the quirk was seen twice in fresh tabs. That
page was not re-tested, and its banner (`make_review_page.py:209-213`) still tells a reader to
drag the scrollbar.

**What should change:** say the retraction applies to the loopback spike, and that the review
page is untested since.

## P2

### U1-5. A retracted inference is restored as a known issue

*Both reviewers.* The list says two `Wal Mart` records "share one 3,943 m2 building: probably one
store". A later pass found that building is Europa Center, 67 to 81 m away; both records sit in
no building, and ask 4 closed them as "leave them unclassified".

### U1-6. Statuses left unconfirmed that the repository already answers

*Both reviewers.* The list says the Food House and the 78 uncorroborated records are "not
confirmed here". The plan told U1 to confirm before moving. Both reviewers searched the published
destination files and found neither Food House record. The live note already records 78 becoming
76.

### U1-7. Stale statements that survive in live documents

* Ask 31: line 390 is corrected to "checkout"; line 393 still says "it changes what a clone
  gets" (Antigravity).
* Ask 10's row still reads "still the owner's decision"; it was resolved on 2026-11-23
  (Antigravity).
* `feedback-autonomous-work-style.md:19-23` still calls "after every major plan" the standing
  review cadence. The banner went on one note and not this one (Codex).
* The live note cites "item 3k", "3l" and "3m", which are now in the archive, without saying so
  (Antigravity).
* The current-state block calls U0 done; it is done in part. It omits ask 36 from what was
  approved (Antigravity).

### U1-8. `v2/README.md`: two statements that do not match the tree

*Antigravity, executed.* `_common.py` "imported by most scripts": 34 of 82 files in `scripts/`
import it. `infra/` holds "the local Valhalla and transit servers": it holds Valhalla
configuration and a README; nothing for the transit server.

### U1-9. Three links in the archive no longer resolve

*Both reviewers.* Archive lines 1076, 1095 and 1132 link to `../experiments/...`, which from the
archive folder needs `../../`. The header says so. The moved text is verbatim by design, so the
fix is working links in the header, not in the body.

## P3

* `TRIPADVISOR_API_KEY`: the list cites archive 2295-2296 for "the owner said not to raise it";
  that sentence is in the live constraints.
* The commit message says two non-note `[[...]]` links remain in the resume note; there are five
  (184, 249, 495, 571, 652). Their repair is D-8, not approved.
* `split_progress_note.py` verifies each range is present and does not assert the archive's total
  line count. The review session's own check covers that.

## On `dc714e3`

This review covers it. It added one paragraph to the resume note. Its numbers match `s3-20`. Its
headline claim is U1-1. Nothing it wrote was lost in the split.

## What this review did not cover

* The suite's passed, failed and skipped counts, and which 24 tests skip.
* `8e36260` and `bc1a739` as commits. U1-1 is a finding about a claim that `8e36260` produced;
  the script and its tests have not been read.
* A re-run of any measurement.

## Closure, 2026-12-11

Added after the repair; nothing above this line was changed.

Repaired in `54f4ed5`. The review session read the diff and ran no reviewer.

* U1-1: both documents now name `own_triangle_grocery_walk`, say structures, and state the
  opening layer's rate as unmeasured. Nothing was re-run. **The measurement on the supermarket
  layer is still owed, and is the owner's to ask for.**
* U1-2: the six items are in the list with source lines. The coding session corrected one of the
  review's own citations: ask 17's row is source line 402, not 403. The claim that every live
  item has a line is narrowed to "an index, not a guarantee".
* U1-3: the Yelp and ask-22 lines sit under a new heading, "session conclusions in force, which
  are not owner decisions". Parks is scoped to the Harris site. The 30-second quotation is the
  owner's recorded words, in both places. The ALDI is listed as decided.
* U1-4 to U1-9: repaired as asked. The archive changed in its header only (three working links);
  the moved text is untouched.

One thing left, small: the archive's header still says every item still in force "has one line
in the live note", the claim the live note has now narrowed. Passed to the coding session.

**Closed.** Asks 38 (confirm U9 and U10) and 39 (fast-forward `skills`) are recorded in the
resume note as put to the owner; the next ask is 40.
