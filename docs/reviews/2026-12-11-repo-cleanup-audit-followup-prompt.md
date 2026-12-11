# Follow-up check prompt: the cleanup audit after repair, 2026-12-11

Committed before the run. Sent unchanged to Codex and Antigravity. This is **one follow-up check,
not a new review pass**. Do not look for new defects in parts of the plan the repair left alone.

## What you are checking

`docs/plans/2026-12-11-repo-cleanup-audit.md` was reviewed at `df0cc9f`. The findings, R1 to R15,
are in `docs/reviews/2026-12-11-repo-cleanup-audit-review-findings.md`. The plan's author repaired
it in commit `8139712`. See the change with `git diff df0cc9f 8139712`.

The plan is still a proposal awaiting the owner. Nothing in it has been carried out.

## Rules

Read-only. Change no file, create no file, make no commit. Reply on stdout. You may run read-only
git commands and read files. No network. Say for each line of your reply whether you **executed**
a check or only **read**.

## The two questions

**1. Was each finding repaired?** For each of R1 to R15 answer REPAIRED, PARTLY (say what is
left) or NOT REPAIRED. Judge the plan's text against what the finding asked for, not against the
plan's own revision note.

**2. Did the repair introduce anything wrong?** The repair added statements that were not in the
reviewed plan. Check these in particular:

* Appendix A: are the "stays" and "moves" ranges disjoint, and do they cover lines 1 to 2,468 of
  `docs/engineering-notes/project-phase1-s3-progress.md` at `021fd89`? Is each "moves" range
  described truthfully? For example, is 66 to 90 "all applied", and does any "moves" range still
  hold an open decision or a standing rule?
* Ask 35: `states_raw.json` is "read by `build_map.py:123`, written by nothing", and
  `image_overrides.json` is hand-entered. Check on branch `oneoff/gnv-chapelhill-trip`.
* S-11: the six record-to-generator attributions. Does each named script write the named record?
* Ask 34: the five-step order. Is there still a step at which the seven unpushed commits have
  only one copy and something is deleted?
* Ask 32 and ask 33: do they now state anything about Vercel or Railway as fact that the
  repository cannot support?
* Rule 5 assigns the unreviewed commits `bc1a739` and `8e36260` to U5. Both reviewers advised
  striking U5. If U5 is struck, which of those commits' changes does no unit review?
* Any reference inside the plan that now points at a section, unit or item that no longer exists.
* Any figure changed by the repair: 61 importers, 115 scripts, 73 notes after U0, 253 lines, 157
  bare citations.

## Reply format

1. A table: R1 to R15, verdict, one line of evidence, executed or read.
2. New defects introduced by the repair, most severe first, each with evidence and what the plan
   should say instead. If there are none, say so.
3. What you did not check.

Keep it short. A finding without evidence is not wanted.
