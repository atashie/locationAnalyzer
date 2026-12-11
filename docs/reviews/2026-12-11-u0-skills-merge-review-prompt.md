# Review prompt: cleanup unit U0, the `skills` merge, 2026-12-11

Committed before the run. Sent unchanged to Codex and Antigravity, who do not see each other's
reply.

## What you are reviewing

Three commits on `v2-rethink`, range `fabfd59..668bfcc`:

* `fcfabe2` records the owner's decisions on the cleanup plan in
  `docs/plans/2026-12-11-repo-cleanup-audit.md`.
* `d182f3e` merges branch `skills` (tip `27799f6`) into `v2-rethink`. This is unit U0 of that plan.
* `668bfcc` records in the plan that part of U0 was deliberately not done.

The work is a merge, so this is a short review. Do not review the content of the twelve merged
commits as new work. Review the **merge** and the **claims made about it**.

## Rules

Read-only. Change no file, create no file, make no commit, touch no branch, fetch nothing. Reply
on stdout. You may run read-only git commands and read files. You may run
`python skills/planning-route-stops/selftest.py` and
`python skills/planning-route-stops/doccheck.py` only if you can do so without writing any file
(set `PYTHONDONTWRITEBYTECODE=1`); if you cannot, say so. For every statement say whether you
**executed** a check or only **read**.

## The claims to test

The author's claims, from the commit messages and a message to the review session:

1. The merge has two conflicts, both resolved by keeping both sides, and nothing from either
   parent was lost. Check the merge result against **both** parents: is any line that either side
   added missing from `d182f3e`? Is anything in `d182f3e` that neither parent had (see
   `git show --cc d182f3e`), other than what claim 3 names?
2. "`skills/` after the merge is byte-identical to the `skills` branch."
3. Two statements that arrived with the merge were corrected inside the merge commit:
   `skills/README.md` ("Everything is on `master`") and the description line of
   `docs/engineering-notes/reference-repo-identity.md`. Are the corrected statements true now?
   Did the same stale statement survive anywhere else the merge brought in: `CLAUDE.md`, the
   notes index, the body of `reference-repo-identity.md`, `skills/README.md`, `SKILL.md`, the
   three new feedback notes, or the footer text the page generators write?
4. Every `skills` commit is reachable from `origin/v2-rethink` (use the local remote-tracking
   ref; do not fetch).
5. `selftest.py` passes 42 of 42 and `doccheck.py` passes, on this checkout's copy.
6. The second working folder `../distancefinder-skills` and the `skills` branch were **not**
   removed, although owner ask 34 proposed it, because
   `~/.claude/skills/planning-route-stops` is a junction into that folder and `skills/README.md`
   documents the folder as deliberate. Is that reasoning supported by what `skills/README.md`
   says? The plan now says the worktree "tracks `master`" by design but stays on `skills`: is the
   resulting state described truthfully, and what goes stale, and when, if someone edits
   `skills/` on `v2-rethink` only?
7. `fcfabe2` records the owner's one-line reply, *"31-37 yes, approve U0, U1, U7, U8; defer U5,
   U6"*, and then states how each part is read. Which of those readings go beyond what the reply
   says? In particular: that "yes" to ask 33 (a question about what Vercel builds) is a fact
   about Vercel; that asks 31 and 35 approve units U9 and U10; and that four questions the owner
   did not answer ("B1 to B4") are settled by following the author's own recommendation.

## Also say

* Whether the merge changed any file under `v2/`, `backend/` or `frontend/`. It should not have.
* Whether the merge brought in anything that should not be tracked: caches, generated pages,
  files over a few megabytes, anything that looks like a credential.
* Whether the earlier unreviewed commits `bc1a739`, `8e36260` or `dc714e3` are touched by this
  range. This review does not cover them unless you say it does.

## Reply format

1. One-paragraph verdict.
2. A table of claims 1 to 7: CONFIRMED, WRONG (with the truth) or NOT CHECKED, one line of
   evidence, executed or read.
3. Findings, most severe first: ID, severity (P1 something is lost or the owner is misled; P2 a
   real defect; P3 minor), evidence, what should change.
4. What you did not check.

Keep it short. A finding without evidence is not wanted.
