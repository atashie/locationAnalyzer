# Review findings: cleanup unit U0, the `skills` merge, 2026-12-11

Recorded before any repair. Subject: `fabfd59..668bfcc` (`fcfabe2`, `d182f3e`, `668bfcc`).
Prompt: `2026-12-11-u0-skills-merge-review-prompt.md` (`553d494`). Raw replies, verbatim:
`2026-12-11-u0-skills-merge-codex-raw.md` and `2026-12-11-u0-skills-merge-antigravity-raw.md`.

Both reviewers ran read-only and neither saw the other's reply. Each finding says who found it
and what the review session checked for itself.

## Verdict

**The merge is clean. The defects are in what was written about it.** Both reviewers confirm:
two conflicts, both resolved by keeping both sides; no line from either parent lost; nothing
under `v2/`, `backend/` or `frontend/` touched; all twelve `skills` commits reachable from
`origin/v2-rethink`; `selftest.py` 42 of 42 and `doccheck.py` passing, run by both without
writing a file; no cache, credential or large file brought in (largest 300,598 bytes). I checked
the reachability and the combined diff myself.

Keeping the second working folder was the right call. I confirmed that
`~/.claude/skills/planning-route-stops` is a junction into `../distancefinder-skills`, and that
the folder holds ignored files that exist nowhere else (a route cache and five generated pages).

The reviewers differ on severity for U0-1. Antigravity rates it P1; Codex accepts most of the
readings. My judgement is below.

## Findings

### U0-1. `fcfabe2` records more than the owner's reply says (P2; needs the owner)

*Both reviewers; Antigravity P1. Read by me.*

The reply was one line: *"31-37 yes, approve U0, U1, U7, U8; defer U5, U6"*. Three readings in
`fcfabe2` go past it.

* **Ask 33.** Ask 33 asked the owner to confirm Vercel's settings against the dashboard. The
  plan now says the "yes" is "read as: Vercel still builds `master` from `frontend/`". A yes in a
  batch of seven is not a dashboard check. **Record it as unverified until U11 needs it.** Both
  reviewers agree on this one.
* **U9 and U10.** The plan lists them as approved "through the asks". Codex finds that
  reasonable, since asks 31 and 35 spelled out those actions. Antigravity does not: the owner
  named four units and left these two out, and U10 deletes a branch and a 61 MB cache. **My
  judgement: the reading is defensible and the cost of being wrong is not symmetric.** U10
  deletes things. It should wait for the owner to say "U9 and U10" in so many words. The review
  session has put that to the owner.
* **"B1 to B4".** The plan cites four questions by labels that exist only in a chat message.
  Nothing in git defines them. Codex notes the text does not actually settle them: three stay
  open and the fourth follows a decision already recorded. So the substance is right and the
  reference is dangling. **Name the four items in the plan instead of the labels.**

### U0-2. The installed skill can go stale, and already has by one file (P2)

*Both reviewers. Worktree state and the diff checked by me.*

The skill Claude loads is the copy in `../distancefinder-skills`, on branch `skills` at
`27799f6`. The merge edited `skills/README.md` on `v2-rethink` only. `668bfcc` then wrote the
rule "any later edit to `skills/` is made on one branch and merged into the other", which the
merge commit two commits earlier had already not followed.

From here on, an edit to `skills/` on `v2-rethink` does not reach the loaded skill, and
`selftest.py` run through the junction tests the old copy and reports green.
`skills/README.md:87` also still says `git worktree add ../distancefinder-skills master`.

**What should change:** say in the plan and in `skills/README.md` that the loaded copy is the
`skills` branch, and give the one command that brings it level. `skills` is an ancestor of
`v2-rethink`, so the branch can be fast-forwarded; no merge is needed. Whether to do that now is
the coding session's call with the owner, since it changes what the second folder has checked
out.

### U0-3. "On `master`" survives in five places the merge brought in (P2)

*Both reviewers. Lines checked by me at `f0c9e49`.*

The merge corrected two statements and left the same statement elsewhere:

* `docs/engineering-notes/README.md:103`, the index line for `reference-repo-identity`, still
  says "on master". U1 rewrote this index and kept it.
* `reference-repo-identity.md:36` tells a reader to check `git ls-tree origin/master` before
  concluding work is lost. `origin/master` has none of the `rain/` or `gp/` work (checked: 0
  matching paths).
* `skills/README.md:87`, as above.
* `build_page.py:1087` writes "master" into the Source footer of every page it generates. The
  project's own rule is that a published page names its source. A page built today would name a
  branch that does not hold its generator.
* The example's `README.md:16` says the same.

**What should change:** correct the three documents. For the generator, either make the footer
name the branch that holds the source, or record why it is left until U11. That is a change to
the skill, so it follows U0-2's rule about which copy is loaded.

### U0-4. "`skills/` is byte-identical to the branch" is not so (P3)

*Both reviewers. Checked by me.*

`skills/README.md` differs by four lines added and two removed, which is the correction made in
the same commit. `skills/planning-route-stops/` is identical. The commit is pushed, so the
message stays; the plan's U0 entry should state the fact correctly.

### U0-5. Two things unrecorded (P3)

*Antigravity.*

`668bfcc` is not pushed; `origin/v2-rethink` is at `d182f3e`. And ask 34 asked for a list of the
second folder's ignored files before any removal. The folder was kept, so nothing is at risk, but
the list is not written down. For the record, as listed by the review session: `__pycache__/`
twice, `.route-cache/`, `gp/gp-panel.html`, `gp/gp-script.js`, `rain/rain-generated.html`,
`route-options-published.html`, `route-options.html`.

## What this review did not cover

* The twelve merged commits as work in their own right.
* `bc1a739`, `8e36260` and `dc714e3`. This range touches none of their files (Antigravity
  intersected the file lists; zero overlap).
* GitHub itself: reachability was checked against the local remote-tracking ref, with no fetch.
* Neither reviewer could read outside the repository, so the junction and the second folder were
  checked only by the review session.

## Closure, 2026-12-11

Added after the repair; nothing above this line was changed.

Repaired in `1f7f2be`. The review session read the diff and ran no reviewer. U0-1: ask 33 is
recorded as unverified, U9 and U10 are held, and the four unanswered questions are named. U0-2:
the plan and `skills/README.md` say the loaded skill is `skills` at `27799f6` and give the
fast-forward command; the branch was not moved. U0-3: three documents corrected; the generator's
footer is left until U11, with the reason and its consequence stated. U0-4 and U0-5: recorded.
`doccheck.py` still reports "prose and code agree" after the README edits (run by the review
session). **Closed.** Open with the owner: whether to fast-forward `skills` (ask 39).
