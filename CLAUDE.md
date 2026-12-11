# Distance Finder - Claude Code Context

## What this repository is

A location finder that helps households find where to live by how close places are to what they
need: a grocery store within a 20-minute walk, a school, a park, a commute. Two generations live
here:

| Folder | What it is | State |
|---|---|---|
| `v2/` | **The current product.** Travel times to everyday destinations, precomputed on a 100 m grid over the Research Triangle and published as raster layers that a browser page reads and explains cell by cell. Python library `locfinder`, build and audit scripts, and the page in `v2/spikes/g3-render/`. | Active: Phase 1, step S3 |
| `v1/` | The first version: a FastAPI + React web app that drew polygons from live OSM queries and Valhalla isochrones. Its own `v1/CLAUDE.md` describes it. | **Frozen.** Backend paused, not to be deployed |

**To resume work, read `docs/engineering-notes/project-phase1-s3-progress.md` first.** It holds the
current state, the open owner decisions, and the standing constraints that live nowhere else.

## Repository

- **GitHub:** git@github.com:atashie/locationAnalyzer.git
- **Default branch:** `master`. Current work is on **`v2-rethink`**; `master` holds V1 and older
  copies of the rest until `v2-rethink` is merged, which is the owner's decision.

**The repo is `locationAnalyzer`, whatever the local folder is called.** Checkouts are usually
named `distancefinder`, and three other things answer to that name without being this:
`atashie/distanceFinder` is a separate repo holding an old Streamlit PoC, `v1/poc/` in this tree
is that same PoC kept for history (it was `distanceFinder/` at the root until 2026-12-11), and
`atashie/cc-skills` is a real skills repo that does not contain this project's skills. A session
on a second machine pulled the wrong one and reported committed work as missing — if something
documented here looks absent, confirm the remote before concluding anything is lost.

## Layout

| Path | Contents |
|---|---|
| `v2/locfinder/` | The library: grid, travel-time engine, places and grocery classification, wire format |
| `v2/scripts/` | Build, publish, audit and measurement scripts |
| `v2/spikes/` | Phase 0 and S1-S3 spikes, **and some live code**: `_common.py` (shared paths), the two layer builds, and the shipped page `g3-render/`. See `v2/README.md` |
| `v2/tests/` | The pytest suite |
| `v1/` | V1, frozen: `backend/`, `frontend/`, its docs, and the proof of concept in `poc/` |
| `docs/engineering-notes/` | Decisions, failed methods and environment facts, one note per idea; `README.md` indexes them |
| `docs/plans/` | Dated plans, including the V2 decisions log |
| `docs/experiments/` | Committed experiment records: the evidence behind every published figure |
| `docs/reviews/` | Review prompts, raw reviewer replies and judged findings, recorded before any repair |
| `docs/research/` | The V2 kickoff research (00-08) and the numbered Codex review passes |
| `docs/trips/` | A personal trip-planning page, not product documentation |
| `skills/` | Version-controlled Claude Code skills; `skills/README.md` says how they are linked |

## Commands (V2)

```bash
cd v2
uv sync --extra dev --extra data
.venv/Scripts/python.exe scripts/suite_counts.py   # the suite, with passed/failed/skipped counted separately
node spikes/g3-render/card_selftest.mjs            # the browser card's self-test
```

Run the suite with the venv's interpreter, **not `uv run pytest`**: `uv run` has resolved to an
interpreter without pytest, and `addopts = "-q"` hides the totals line, so a stale result can be
read as today's. Large data lives in `v2/data/` (gitignored, about 3 GB); tests that need it skip
without it.

## Standing rules

The full list, with reasons, is under "Standing constraints" in the resume note. The ones that
change what a session does:

- **Do not deploy.** *"forget about deployment - nobody is using our app, and we will completely
  redevelop it in the future anyway"* (owner, 2026-11-17). This covers V1's Railway and Vercel too.
- **Reviews** follow `docs/engineering-notes/reference-review-session-protocol.md`: a separate
  review session runs Codex and Antigravity once per finished unit of work.
- **Git:** commit and push freely on `v2-rethink`; merging into `master` is the owner's.
- **Owner asks are numbered** and each stands on its own; the next number is in the resume note.

## Code Style

- **Python:** Black formatter, type hints required, no bare `except:` clauses
- **TypeScript:** Strict mode, Prettier formatter
- **General:** Prefer explicit error handling over silent failures

---

## Documentation

**Write it down in git, never only in the session or in `~/.claude/projects/`.** Anything worth
knowing later — a decision, a measurement, a method that failed, an environment quirk, a setup
step — goes in a tracked file and is committed. The per-project memory store is machine-local:
it does not survive a clone, does not reach a second machine, and cannot be reviewed in a diff.
Treat it as a cache of what is already in git, not as the place knowledge lives.

Concretely, when finishing a piece of work:

- Durable lessons and decisions → `docs/engineering-notes/` (one note per idea, dated, with
  the evidence that produced it).
- What changed and why → the commit message. Long-form reasoning belongs there, not in chat.
- Anything needed to **rebuild a published artifact** → committed alongside it. The spec and
  generator for one live page once existed only in a session temp directory, one cleanup away
  from unrecoverable.
- Behavioural rules for a workflow → the relevant `SKILL.md`, so they load with the task, and
  encoded in a tool or test wherever a rule alone has already failed to hold.

| Document | Description |
|----------|-------------|
| [docs/engineering-notes/project-phase1-s3-progress.md](./docs/engineering-notes/project-phase1-s3-progress.md) | **Start here.** Current state, open owner decisions, standing constraints |
| [docs/engineering-notes/](./docs/engineering-notes/) | Working notes: decisions, failed methods, environment facts. Migrated out of the memory store so they travel with a clone. |
| [v2/README.md](./v2/README.md) | V2 layout, setup and tests |
| [docs/plans/2026-12-11-repo-cleanup-audit.md](./docs/plans/2026-12-11-repo-cleanup-audit.md) | The 2026-12-11 repository cleanup: what was proposed, reviewed, approved and deferred |
| [v1/README.md](./v1/README.md) | V1: status, setup, known issues; its other documents are listed in `v1/CLAUDE.md` |
| [skills/README.md](./skills/README.md) | Version-controlled Claude Code skills, and how to link them on a new machine |
