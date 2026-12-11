# Review prompt: cleanup unit U1, the resume-note split and corrections, 2026-12-11

Committed before the run. Sent unchanged to Codex and Antigravity, who do not see each other's
reply.

## What you are reviewing

Two commits on `v2-rethink`:

* `054fedc` splits `docs/engineering-notes/project-phase1-s3-progress.md` (the note a session
  resumes from). 1,527 superseded lines move to
  `docs/engineering-notes/archive/project-phase1-s3-progress-history.md`. It claims to be a pure
  move.
* `f0c9e49` corrects the live documents: the resume note, `docs/s3-decision-report.md`,
  `v2/README.md`, the notes index, one banner, and three notes copied in from a machine-local
  store.

The plan they carry out is `docs/plans/2026-12-11-repo-cleanup-audit.md`: unit U1, items D-1 to
D-7 and D-11, and appendix A.

**Already checked by the review session; do not repeat.** The split is a pure move: every one of
the 2,468 source lines at `021fd89` is in exactly one of the two files, in order, 941 kept and
1,527 moved, and the only added lines are 8 pointers, the archive header and its range markers.
The three copied notes match the machine-local originals except for a header line and repointed
links. All 76 notes are in the index.

So this review is about **`f0c9e49`: what it says is now true, and what it left out.**

## Rules

Read-only. Change no file, create no file, make no commit, fetch nothing. Reply on stdout. You
may run read-only git commands, read files, and run Python one-liners that import the project's
modules to read a table size (from `v2/`, with `v2/.venv/Scripts/python.exe` and
`PYTHONDONTWRITEBYTECODE=1`). You may run
`v2/.venv/Scripts/python.exe -m pytest --collect-only -q -p no:cacheprovider` from `v2/`. Do not
run the suite. For every statement say whether you **executed** a check or only **read**.

## A. Is each correction true?

`git diff 054fedc f0c9e49 -- docs/engineering-notes/project-phase1-s3-progress.md` shows every
correction. For each one, check the corrected statement against the repository, not against the
commit message. At least:

1. The next ask number is 38.
2. `EXCLUDED_PLACE_IDS` is 30, and every other table size in that paragraph, "re-measured from
   the modules". Measure them yourself.
3. The risk ledger `feedback-verify-the-shape-of-the-risk.md` has 77 instances.
4. The suite: 2,299 collected. (Passed, failed and skipped counts you cannot check; say so.)
5. The list of open asks, and that each open ask named is in fact open.
6. The 30-second-unit decision: the correction says it was taken on 2026-11-17 and was still
   listed as open in two places. Read the decision in the archive (source lines 887 to 889) and
   the two corrected passages. Does the correction say what the decision said?
7. "Codex cannot start a process", the 3j overlay quirk, the grocery classification "not built":
   each is corrected as superseded. Is each really superseded, and by what?
8. The new 2026-12-11 current-state block: is every statement in it true at `f0c9e49`?
9. A sentence "cut at a pointer" was rewritten on the kept side. Find it. Does the rewrite say
   what the original said?

## B. The new section "Standing decisions, rules and open questions"

It claims to hold one line for **every** item in the archive that is still in force or still
open, each with its source line.

1. For each line in the section, read the archive at the source line it names. Does the line
   say what the source says? Is any decision made stronger, weaker or wider in the retelling?
2. The other direction, which matters more: **read the archive for live items the section
   missed.** Standing owner instructions ("do not", "never", "always"), decisions marked as owed
   or untaken, operating commands, warnings. The eight archived ranges are marked in the archive
   file. Say which ranges you read in full and which you only searched.
3. Does the section present anything as an owner decision that the source records only as the
   author's recommendation?

## C. The other documents

1. `docs/s3-decision-report.md`: are the two dated corrections true, and in the style the report
   already uses?
2. `v2/README.md`: is every statement true? Run nothing it tells you to run; check that the
   commands, paths and "which spikes are live code" claims match the tree.
3. `feedback-codex-adversarial-review.md`: does the banner say correctly what
   `reference-review-session-protocol.md` replaces and what it does not?
4. The notes index: the four corrected descriptions. Does each now match its note?
5. `archive/split_progress_note.py`: it is committed as the audit trail. Does it do what the
   commit message says, and does it refuse to run on any other version of the note?

## D. What should not have changed

1. Is the archive file identical in `054fedc` and `f0c9e49`?
2. Did either commit change anything under `docs/reviews/`, `docs/experiments/`,
   `docs/research/`, or any code under `v2/` other than `v2/README.md`?
3. Links: does any `[[name]]` or relative link in the two changed notes now point at nothing?
   Other documents link to the resume note by a quoted phrase or a section name; name any you
   find whose target moved to the archive.

## E. The commit `dc714e3`

`dc714e3` was never reviewed. It edited this same resume note on 2026-12-07 (step 7's geocoding
half, two open asks). This review covers it. Read `git show dc714e3` and say whether what it
wrote into the note was true, and whether U1 kept, corrected or lost it.

## Reply format

1. One-paragraph verdict.
2. Tables for A, B, C, D and E: each numbered item CONFIRMED, WRONG (with the truth) or NOT
   CHECKED, one line of evidence, executed or read.
3. Findings, most severe first: ID, severity (P1 a live instruction or open decision is lost or
   misstated, or the owner is misled; P2 a real defect; P3 minor), evidence, what should change.
4. What you did not check.

A finding without evidence is not wanted.
