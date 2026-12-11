# Review prompt: the repository cleanup audit, 2026-12-11

Committed before the run. Sent unchanged to two reviewers, Codex and Antigravity, who do not see
each other's reply.

## What you are reviewing

One document: `docs/plans/2026-12-11-repo-cleanup-audit.md`, added by commit `df0cc9f` on branch
`v2-rethink`. It is a **plan awaiting the owner's approval**, not a change. It proposes eleven
units of cleanup work (U1 to U11) and six owner asks (32 to 37). Nothing in it has been carried
out.

The owner will approve or strike items by ID on the strength of this document. So the review
question is: **what in this plan would the owner regret approving, and what does it state as fact
that is not so?**

## Rules for this review

* **Read-only.** Change no file, create no file, make no commit, touch no branch. Reply on
  stdout only.
* You may run read-only commands: `git log`, `git branch`, `git diff`, `git ls-files`,
  `git grep`, file reads, and the test collector
  (`v2/.venv/Scripts/python.exe -m pytest --collect-only -q` run from `v2/`). Do not run the suite.
* One network request is allowed, a GET of
  `https://locationanalyzer-production.up.railway.app/api/v1/health`, to check section 0. If you
  cannot make it, say so.
* For every finding say whether you **executed** the check or only **read** for it. An
  unexecuted claim is welcome and must be labelled.
* Context you should read first: `CLAUDE.md` (the "Documentation" section),
  `docs/engineering-notes/reference-review-session-protocol.md`, and lines 1 to 132 and 345 to
  382 of `docs/engineering-notes/project-phase1-s3-progress.md`.

## A. Are the stated facts true?

The plan's author says the main claims were re-checked by hand. Check them again, independently.
Do not sample only the easy ones. At least these:

1. Section 0: the Railway address returns `404 {"message":"Application not found"}`, and the
   Vercel bundle still calls it.
2. Ask 33: `DEPLOYMENT.md:23` and the root `Dockerfile` with commit `f5fd1f7` contradict each
   other on what Railway builds from.
3. Ask 34 and U11: `skills` holds 12 commits on neither `master` nor `v2-rethink`, 7 of them
   unpushed; three files changed on both sides; local `master` is 5 behind `origin/master`;
   `master` has nothing `v2-rethink` lacks.
4. Ask 35: the trip branch carries the generator that
   `docs/trips/carolina-pitstop/README.md:7` says was never committed; its "other 5 commits are
   duplicates already on this branch".
5. Ask 36 and D-7: 2,299 tests collected today.
6. Ask 37: the resume note says the `a2a12800` question "is in the owner asks" and no ask holds it.
7. D-1: every self-contradiction listed, at the line given.
8. D-5 and D-8: 39 of 69 notes indexed; 32 of 339 `[[...]]` links fail the documented rule and
   1 points at nothing.
9. U4, every "nothing calls it" and "never imported" claim: P-1, P-2, P-4, P-6, P-7, S-2, and the
   line numbers given. A deletion justified by "unused" is only safe if the search covered
   `v2/scripts/`, `v2/spikes/`, `v2/tests/` and string or dynamic references as well as the
   library.
10. U5: `_common.py` is imported by 60 scripts; 91 code lines name `g3-render`; "all 113 scripts
    and spikes are live or cited evidence".
11. U6: S-13's three Web Mercator copies "give different answers"; P-11's three `except Exception`
    lines; P-10's `"nan"` behaviour.
12. U3 appendix: do the line ranges for the resume-note split cover the file with no gap and no
    overlap, and does anything marked "moves to the archive" still hold live state?

Report each as CONFIRMED, WRONG (with the true figure) or NOT CHECKED.

## B. What could an approved item break?

The plan gives itself two rules: no published number moves without approval, and committed
evidence is never rewritten. For each unit, look for a way to carry it out exactly as written and
still break one of these, or lose data, or break a deploy. Places to press:

* **G-2**, a root `.gitattributes` with `* text=auto eol=lf`. The working copy is CRLF today and
  this project has mutation scripts whose anchors, and digests whose inputs, depend on bytes on
  disk. What changes on the next checkout, and does anything fingerprint a text file?
* **U5**, the moves. Is "same suite, same card self-test, one republish dry run, same digests"
  enough to prove nothing changed? What reads a path as a string and would pass every one of
  those checks while being broken: runbooks, evidence records' generator lines, the headless
  render scripts, anything outside `v2/`?
* **S-7 and `MOVED.tsv`**. Can the proposed test pass while a cited path is unfollowable?
* **P-8, P-10, P-11, P-13, P-14, S-13**. Each claims a gate. Is the gate able to fail? Would
  the gate notice the specific way that change could go wrong?
* **S-6, V-2, V-4, G-3** delete things. The owner's rule is archive, never delete, for anything
  cited. Is each deletion really of something uncited?
* **U8**. "Moving files on `v2-rethink` cannot affect production on its own" rests on an
  unanswered ask. What else reads the V1 paths: `.claude/`, `skills/`, hooks, CI, the Vercel or
  Railway config files themselves?
* **G-5, G-6, ask 35**. An untracked `oneoff/` folder with a 61 MB cache and two inputs that
  cannot be rebuilt; a second working folder to be removed; 7 unpushed commits. Is there any
  ordering of these steps in which something that exists nowhere else is lost?
* **D-11, D-12**, splitting the two longest notes. Other documents link into them by `[[name]]`
  and by quoted phrase. What stops resolving?
* **U11**. Is the merge plan safe if the answer to ask 32 is "revive"?

## C. What is missing or in the wrong order?

* Cleanup the audit should have found and did not.
* Units whose order creates rework: for example U1 corrects lines that U3 then moves; U4 edits
  files that U5 then moves; U2's tests are written before U5 changes every path.
* Items that are decisions and are presented as cleanup, or the reverse.
* Three commits, `bc1a739`, `8e36260` and `dc714e3`, have had no review. Say plainly whether
  anything in this plan touches the code they changed.

## D. Is it proportionate?

Review pass 25 and pass 54 of this project both judged a body of careful work "disproportionate"
to the product's purpose, which is to tell a household truthfully what is within reach of an
address. Apply the same question here. Which units retire a real risk to that product or to the
next person who clones the repository, and which are tidiness that costs review time and risks
breakage for little return? Name the items you would strike and the ones you would do first.

## E. The six asks

For each of asks 32 to 37: can the owner answer it from the text alone; is what goes wrong if it
is left alone stated truthfully; is the recommendation sound; is anything the owner needs to
decide missing from it?

## Reply format

Plain text or markdown on stdout.

1. A one-paragraph verdict.
2. Findings, most severe first. Each with: an ID (`F1`, `F2`, ...), severity (**P1** the owner
   would be misled or data could be lost; **P2** a real defect in the plan; **P3** minor), the
   plan item it concerns, the evidence (command and output, or `file:line`), executed or read,
   and what the plan should say instead.
3. The section A table.
4. Items to strike, items to do first.
5. What you did not check.
