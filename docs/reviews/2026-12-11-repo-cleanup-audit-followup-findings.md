# Follow-up check: the cleanup audit after repair, 2026-12-11

Recorded before any further repair. Subject: the plan at `8139712`, repaired from `df0cc9f`
against R1 to R15. Prompt: `2026-12-11-repo-cleanup-audit-followup-prompt.md` (`42c50c2`). Raw
replies, verbatim: `...-followup-codex-raw.md` and `...-followup-antigravity-raw.md`.

**This is the one follow-up check the protocol allows. No further reviewer pass follows it.** The
remaining items below are corrections to wording and scope in a plan nobody has acted on. The
review session will read the diff of their repair and close the review.

## Verdict

**The repair held.** No finding is unrepaired, and the repair damaged nothing it touched. Ten of
fifteen findings are repaired by both reviewers' reading; the rest are partly repaired, and the
two reviewers name the same gaps. Every new fact the repair added and I asked about checked out:
the two hand-made trip inputs, all six record-to-generator attributions, the order for the
`skills` merge, and the figures 61, 115, 73 and 253.

**The plan is not yet ready for the owner's answers**, because of F1 and F2 below.

| | Codex | Antigravity |
|---|---|---|
| R1, R3, R4, R7, R8, R9, R10, R12, R15 | repaired | repaired |
| R2 | partly | partly |
| R5 | partly | repaired, with new defects |
| R6 | partly | repaired, with a new defect |
| R11 | partly | partly |
| R13 | partly | partly |
| R14 | partly | repaired |

## What is left

### F1. Appendix A still archives live items, and two of its labels are wrong (R2)

*Both reviewers. Four of the cited passages checked by me at `021fd89`.*

The ranges are now disjoint and cover lines 1 to 2,468: 859 stay, 1,609 move. But:

* **66 to 90 is labelled "all applied".** Line 73 records ask 22 as REFUSED. Lines 82 to 84 hold
  a decision "nobody has made", about a third `Save-A-Lot` record at 101 Reed St.
* **1651 to 2446 is labelled "the finished queue items 0-3m".** It also holds item 3j
  (2415 to 2446), marked WORKING, with the loopback server command and three sandbox facts.
* Live items inside "moves" ranges that appear nowhere in "stays": three deletions marked "still
  not done, and still the owner's" (1749 to 1752); the standing restriction "Do not open a Yelp
  account for the V2 job" (2335 to 2336). Codex also cites standing rules at 509 to 512, 572 to
  577 and 877 to 889, and untaken decisions at 2247 to 2269 and 2360 to 2363; I did not check
  those.
* The plan defers the list of open decisions and standing rules to the time the unit runs. R2
  asked for the list in the plan. Antigravity read only part of the "moves" ranges, so the list
  above is not complete.

**The plan should say:** correct the two labels, and write the list of live items now, so the
owner approves a split whose contents they can see.

### F2. If U5 is struck, two commits get no review (R13)

*Both reviewers.*

Rule 5 gives `8e36260` to U5 alone, and `bc1a739` to S-4 and U5. Both reviewers advised striking
U5. With U5 gone, none of the four files of `8e36260` has a reviewing unit, and eight of the nine
files of `bc1a739` have none.

**This is the review session's to fix, not the plan's.** Review coverage should not hang on
whether an optional unit runs. The plan should say only that those two commits are reviewed
separately; the review session will put the question to the owner.

### F3. Asks 32 and 33 state things about Vercel the repository does not support (R5)

*Both reviewers. Two lines checked by me.*

* Ask 33 says nothing in the repository records Vercel's branch or folder and that two documents
  contradict each other. For Vercel that is wrong: `frontend/README.md:81` says "automatic
  deploys from the `master` branch" and `DEPLOYMENT.md:59` says root directory `frontend`. The
  contradiction is about Railway. What is unknown is whether the dashboard still matches.
* "Vercel keeps the last good page" is stated as fact. Nothing in the repository supports it.
* "Production is paused" generalises a paused backend to the frontend, which is live.
* U11 step 1 offers setting Vercel's root to `v1/frontend` before the merge. `origin/master` has
  no such folder until the merge lands, so that setting would break the build it is meant to
  protect (Codex).

### F4. S-7 still misses path classes (R6)

*Both reviewers.*

S-7 names `v2/scripts/...` and bare `scripts/...` and `spikes/...`. It omits `tests/...` and
`locfinder/...`, bare and prefixed, which S-12 and P-13 move. The figure 157 counted all four
bare roots; for `scripts/` and `spikes/` alone Antigravity counts 101. A lookup table also does
not make a committed script with a hard-coded path run again, and the plan implies it does.

### F5. Small

* Ask 32 cites "section 4". There is none; it means U11. (Both; I had noted it too.)
* The U5 proof paragraph cites "S-7's table". S-7 is a test; the table is `v2/MOVED.tsv`. (Codex.)
* S-1 and S-3 still run before U5 and edit paths it moves. Only matters if U5 is kept. (Both, R11.)
* The link count is 339 by one reviewer's method and 340 by the other's. Not worth resolving.

## What this check did not cover

No network, test, script or render was run. Neither reviewer read every line of the "moves"
ranges. The second working folder and the machine-local notes were not inspected. Parts of the
plan the repair left alone were out of scope by design.

## Closure, 2026-12-11

Added after the repair; nothing above this line was changed.

The coding session repaired F1 to F5 in `236bdb4`, which changes only the plan. The review session
read the diff and ran no reviewer, as the protocol says.

* **F1 repaired.** The ranges were re-added by hand from the plan's two tables: lines 1 to 133
  stay, 134 to 155 move, 156 to 385 stay, 386 to 1080 move, 1081 to 1559 stay, 1560 to 1605 move,
  1606 to 1650 stay, 1651 to 2414 move, 2415 to 2468 stay. Disjoint and complete. The plan now
  lists the live items inside the moved ranges with source lines. That list is the coding
  session's reading and was not re-read here.
* **F2 repaired**, with one caution. Rule 5 now says the review session reviews `bc1a739` and
  `8e36260` separately. The owner has not yet agreed to that; on 2026-12-11 they chose to wait.
  The rule states the review session's recommendation, not a decision.
* **F3, F4, F5 repaired** as asked.

The repair's line-by-line reading surfaced three things that are not review findings and belong
to the owner: an `ALDI` question that fell off the ask list (1076 to 1079); no record that pass
57's decision 1, the donut holes, was ever taken (2247 to 2269); and the 30-second-unit decision
recorded as "not taken" at 887 to 889 while two live passages still list it as open.

**This review is closed.** The plan at `236bdb4` is the version for the owner to approve or
strike. Each approved unit is reviewed once when it is finished.
