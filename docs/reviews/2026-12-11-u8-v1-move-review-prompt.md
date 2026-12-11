# Review prompt: cleanup unit U8, V1 moved into `v1/` and a new root CLAUDE.md, 2026-12-11

Committed before the run. Sent unchanged to Codex and Antigravity, who do not see each other's
reply.

## What you are reviewing

One commit on `v2-rethink`, `195cdb8`. It moves the first version of the app (V1) into `v1/`,
writes a new root `CLAUDE.md` and `README.md` that describe V2, puts V1's corrected versions at
`v1/CLAUDE.md` and `v1/README.md`, and repoints `.vscode/`. Plan items V-1 to V-8 of
`docs/plans/2026-12-11-repo-cleanup-audit.md`, unit U8.

Standing owner instruction: **do not deploy.** The V1 backend on Railway is paused by the owner.
The V1 frontend on Vercel is live and, as far as the repository records, builds from `master`.
Nothing in this commit is merged into `master`.

**Already checked by the review session; do not repeat.** 70 of the 71 renames are exact
(`R100`); the 71st is `DEPLOYMENT.md` at 68% similarity. The commit adds 3 files, deletes 1 and
modifies 12.

## Rules

Read-only. Change no file, stage nothing, make no commit, fetch nothing, no network. Reply on
stdout. You may run read-only git commands and read files. Do not run the V1 or V2 tests, `npm`,
`tsc` or any build; say what you would have needed to run. For every statement say whether you
**executed** a check or only **read**.

## A. The root `CLAUDE.md`: read it as the file every session loads

Every Claude session in this repository gets this file as standing instructions. An error here
is repeated by every later session. Compare `git show 195cdb8~1:CLAUDE.md` with
`git show 195cdb8:CLAUDE.md`.

1. **Every factual statement**: the folder table, the layout table, the commands, the default
   branch, what `master` holds. Check each against the tree at `195cdb8`. Do the two commands
   exist and are the `uv` extras real?
2. **Every instruction** under "Standing rules". For each, find where the owner said it. In
   particular: *"Git: commit and push freely on `v2-rethink`; merging into `master` is the
   owner's."* Find the source for "push freely". If the only source is a note written by a
   session and not an owner statement, say so. Is the quoted deployment instruction quoted
   exactly, and does "This covers V1's Railway and Vercel too" go further than the owner did?
3. **What was dropped.** The old file held V1's architecture notes, API endpoints,
   troubleshooting and environment variables. Each should now be in `v1/CLAUDE.md`. Is anything
   that applied to the whole repository, not only V1, missing from the new root file? The old
   "Code Style" and "Documentation" sections are claimed kept word for word apart from two named
   changes. Check that claim by diff.
4. **What a new session would do wrong** after reading only this file and the resume note it
   points to. Name anything ambiguous enough to cause a wrong action: for example which
   interpreter, which branch, whether to push, whether `v1/` may be edited.
5. The five V1 slash commands moved from `.claude/commands/` to `v1/.claude/commands/`. They no
   longer load at the root, by design. Does anything still refer to them as available:
   `CLAUDE.md`, `skills/`, notes, `.claude/settings*.json`?

## B. Does V1 still hold together after the move?

V1 is frozen, but it must not be broken by a move that claims to change nothing.

1. Paths inside V1 that were relative to the repository root: `v1/Dockerfile` (`COPY` lines),
   `v1/railway.toml` and `v1/backend/railway.toml` (`dockerfilePath`, start command),
   `v1/backend/Dockerfile`, any `vercel.json`, `vite.config.*`, `tsconfig*.json`,
   `package.json` scripts, `pytest.ini` or `pyproject.toml`, `conftest.py`, and any Python that
   builds a path from `__file__` or the working directory (`.env` loading, cache folders). For
   each, does it still resolve when the build root is `v1/`?
2. `v1/DEPLOYMENT.md` is the one rename with edits. Read its diff. Is every new statement true:
   the two possible Railway roots, and "only the root Dockerfile carries the `$PORT` fix"?
3. `v1/CLAUDE.md` and `v1/README.md` claim corrections "against `schemas.py`": the output fields
   of `/analyze`, the shape `/poi-types` returns, `npm test` running nothing, the `/pois` diagram,
   a `PLACES_PROVIDER` variable that does not exist. Check each against the code.
4. The proof of concept is now `v1/poc/`, with `README.md.txt` and `.gitignore.txt` renamed.
   Does the renamed `.gitignore` now ignore anything tracked, or change what is ignored in a way
   the message does not say?

## C. What still names an old path

1. Search the whole tree at `195cdb8`, outside `v1/`, for `backend/`, `frontend/`,
   `distanceFinder/`, `DEPLOYMENT.md`, `project_spec.md`, `architecture.md`, `changelog.md`,
   `project_status.md`, `brainstorm.md`, `.env.example`, `Dockerfile` and `railway.toml` used as
   repository-root paths. Separate three kinds: **live** documents and code that should have
   been updated; **dated records** that are deliberately left (`docs/reviews/`,
   `docs/experiments/`, `docs/research/`, dated notes); and files where a dated line was added.
   List the first kind.
2. `.vscode/launch.json`, `settings.json`, `tasks.json`: does every path and command in them
   exist?
3. `.gitignore` files: does any rule that named a V1 path at the root now miss it under `v1/`?
   For example `.env`, `frontend/dist`, `backend/cache`. Run `git check-ignore -v` on the moved
   locations.
4. `.github/`, hooks, `skills/`, `.claude/`: anything that names a V1 path.

## D. The claims you cannot run

The author says: V1 backend tests 20 of 20, `tsc` exit 0, the V1 virtual environment rebuilt from
a `pip freeze` with an identical freeze. You are not asked to run these. Say whether anything you
read makes any of them doubtful.

## E. Unreviewed commits

Does this commit touch any file changed by `bc1a739`, `8e36260` or `dc714e3`? This review does
not cover those commits unless you say it does.

## Reply format

1. One-paragraph verdict.
2. Tables for A to E: each numbered item CONFIRMED, WRONG (with the truth) or NOT CHECKED, one
   line of evidence, executed or read.
3. Findings, most severe first: ID, severity (P1 a session would be led to a wrong action, V1 is
   broken, or the owner is misled; P2 a real defect; P3 minor), evidence, what should change.
4. What you did not check.

A finding without evidence is not wanted.
