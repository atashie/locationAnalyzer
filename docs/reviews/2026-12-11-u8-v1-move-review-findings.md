# Review findings: cleanup unit U8, V1 moved into `v1/` and a new root CLAUDE.md, 2026-12-11

Recorded before any repair. Subject: `195cdb8`. Prompt:
`2026-12-11-u8-v1-move-review-prompt.md` (`abf4251`). Raw replies, verbatim:
`2026-12-11-u8-v1-move-codex-raw.md` and `2026-12-11-u8-v1-move-antigravity-raw.md`.

Both reviewers ran read-only and neither saw the other's reply. Neither ran the V1 tests, `tsc`
or a build, by the prompt's rules.

## Verdict

**The move is clean. The new root `CLAUDE.md` carries one instruction with no owner statement
behind it, and that is the finding that matters.**

Sound, by both reviewers:

* 71 renames, 70 of them exact (checked by the review session). No live document or code outside
  `v1/` still names an old V1 path. What remains is in dated records, left on purpose.
* V1 holds together under `v1/`: `v1/Dockerfile` and `v1/railway.toml` resolve with `v1/` as the
  build root; the backend pair resolves with `v1/backend/`; no Python builds a path that the move
  breaks; there is no `vercel.json`.
* Every correction in `v1/CLAUDE.md` and `v1/README.md` matches the code: the `/analyze` fields,
  the `/poi-types` shape, `npm test` having no script, `/pois` using OSM, no `PLACES_PROVIDER`.
* `v1/DEPLOYMENT.md`'s new statements are true, including that only the root Dockerfile carries
  the `$PORT` fix.
* Root `CLAUDE.md`: every folder, command and `uv` extra exists. The Code Style section and the
  Documentation prose are byte-identical to the old file. Nothing repository-wide was dropped.
* The five V1 slash commands are referred to nowhere as available.
* The ignore rules still cover `.env`, `dist`, `cache`, the virtual environment and
  `node_modules` at their new paths.

Not checked by anyone but the author: V1 backend tests 20 of 20 (both reviewers count 20 test
functions and see nothing that makes it doubtful), `tsc` exit 0, and the identical `pip freeze`,
for which no before-and-after record was kept.

## P1

### U8-1. "Commit and push freely" is now a standing instruction with no owner statement on record

*Both reviewers, independently. Source chain checked by me.*

Root `CLAUDE.md:71`: *"Git: commit and push freely on `v2-rethink`; merging into `master` is the
owner's."* Every session loads this.

The chain behind it:

* The only owner decision on record is `docs/plans/2026-11-03-v2-rethink-decisions.md:17`,
  decision 8: **"Branch and commit freely; never push."**
* `feedback-autonomous-work-style.md:12-14`, rewritten by a session in `b37ed59` on 2026-11-14,
  says that policy "was **overridden** during S3 and pushing is authorized". It quotes nobody and
  gives no date.
* The one owner quotation Antigravity found is from 2026-11-17: "commit and push all changes then
  prepare for compaction". That is an instruction for one moment.

**This does not show the owner never authorised it.** Sessions have pushed for a month without
objection, and the owner approved pushes inside U0 today. It shows the authorisation is not
written down, and a new file has just made it the first thing every session reads.

**What should change:** the owner says, in one line, whether pushing to `v2-rethink` without
asking is the standing rule. The answer goes into the autonomy note with its date, and
`CLAUDE.md:71` either stays or changes to match. The review session has put the question to the
owner. Until then the line stays as it is; it reflects current practice.

### U8-2. "Frozen" in the root file against "V1 fixes are worth making" in the resume note

*Both reviewers. Antigravity P1, Codex P3.*

Root `CLAUDE.md:12` calls V1 "Frozen", and `v1/CLAUDE.md:65` declines a fix "because V1 is
frozen". The resume note that the root file sends every session to says, under standing
constraints (926-927): "V1 fixes are worth making for the code and for the lesson; the Railway
and Vercel URLs in `CLAUDE.md` are V1's". The first half contradicts "frozen". The second half
points at URLs this commit moved to `v1/CLAUDE.md`.

**My judgement: P2.** A session would not do harm either way, but it would not know whether it
may edit `v1/`. "Frozen" came from the cleanup plan, which the owner approved; the resume note's
line is older.

**What should change:** one sentence in both places that says the same thing. Suggested: V1 is
not developed further and is not deployed; fix it only when the owner asks. Correct the URL
pointer.

## P2

### U8-3. The two V1 debug profiles now start V2's interpreter

*Both reviewers, executed.*

`.vscode/settings.json:3` now defaults to `v2/.venv`. The launch entries "V1 Backend: FastAPI"
and "V1 Backend: Current File" name no interpreter, so they inherit it. `v2/.venv` has neither
`uvicorn` nor `fastapi` (both reviewers checked the folders). The V1 tasks name V1's interpreter
and are fine.

**What should change:** add `"python": "${workspaceFolder}/v1/backend/.venv/Scripts/python.exe"`
to both entries.

### U8-4. `v1/.claude/settings.local.json` is not ignored by this repository

*Antigravity, executed. Checked by me.*

The move makes `v1/` a folder Claude Code can be started in, with its own `.claude/commands/`.
Root `.gitignore:106` is `.claude/settings.local.json`, anchored to the root by its slash.
`git check-ignore`, with the machine's global ignore file switched off, matches the root path and
does not match `v1/.claude/settings.local.json`. On this machine a global rule hides the gap. A
clone on another machine has no such rule, and that file records approved shell commands
verbatim, which is how a key reached it before (`reference-where-secrets-hide.md`).

This is the fault U7-1 found in the secrets rule, in the line next to it.

**What should change:** `**/.claude/settings.local.json`.

### U8-5. `v1/README.md` calls Vercel inactive

*Codex.* Line 139: "Railway (backend), Vercel (frontend), both inactive". Lines 9-10 of the same
file say the frontend is live and its searches fail.

## P3

* The root `CLAUDE.md` standing rules leave out the reply format the owner has corrected three
  times: plain English, bullets, next steps split into mine and theirs. It is in the resume note.
  One line would carry it (Antigravity).
* The command block uses a Windows path without saying so; `v2/README.md` does say so
  (Antigravity).
* `reference-where-secrets-hide.md`'s dated line names `backend/` and `frontend/` and omits
  `.env.example`, which also moved (Antigravity).
* The renamed `v1/poc/.gitignore` now also ignores `v1/poc/.vscode/`, which the commit message
  does not mention. No tracked file is affected (both).
* The commit message says the Repository section is kept word for word apart from the PoC path;
  the default-branch line was also expanded. And it says "both JSON files parse" of three files.
  The commit is pushed; noted here, no action (both).
* The deployment quotation drops a final full stop inside the quotation marks (Codex).

## The unreviewed commits

This commit changes one line of the resume note that `bc1a739` and `dc714e3` also edited, and
nothing else of theirs. It touches nothing of `8e36260`. **This review does not cover those
commits.**

## What this review did not cover

* Any test, type-check, build, Docker build or debugger launch.
* Railway, Vercel and GitHub settings.
* Whether the rebuilt V1 environment matches the old one.
