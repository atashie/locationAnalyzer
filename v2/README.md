# locfinder v2

The V2 rebuild: travel times to everyday destinations, precomputed on a 100 m grid over the
Research Triangle and published as raster layers that a browser page reads and explains cell by
cell. Phase 0 (the experiments that chose the architecture) is finished; the work is in **Phase 1,
step S3**.

**To resume work, read `../docs/engineering-notes/project-phase1-s3-progress.md` first.** It holds
the current state, the open owner decisions and the standing constraints.

## Layout

| Folder | What is in it |
|---|---|
| `locfinder/` | The library: grid, travel-time engine, places and grocery classification, the wire format |
| `scripts/` | Build, publish, audit and measurement scripts |
| `spikes/` | Phase 0 and S1-S3 spikes, **and also live code**: `spikes/_common.py` (shared paths and config, named in about 35 of the 82 scripts and 29 of the 30 spike files), the two layer builds `g1_own_graph_layer.py` and `s2_building_weighted_coverage.py`, and the shipped browser page `spikes/g3-render/` |
| `tests/` | The pytest suite |
| `infra/` | The local Valhalla server's configuration (its README also names the transit server, whose configuration is not here) |
| `licences/` | Licence texts shipped with the published bundle |

Moving the live code out of `spikes/` was proposed and deferred on 2026-12-11
(`../docs/plans/2026-12-11-repo-cleanup-audit.md`, unit U5).

## Setup and tests (Windows, from this directory)

    uv sync --extra dev --extra data
    .venv/Scripts/python.exe scripts/suite_counts.py

Run the suite with the venv's interpreter, **not `uv run pytest`**: `uv run` has resolved to an
interpreter without pytest, and `pyproject.toml`'s `addopts = "-q"` hides the totals line, so a
stale result can be read as today's. `scripts/suite_counts.py` runs the suite and prints passed,
failed, errored and skipped separately. On 2026-12-11 it gave 2,275 passed, 0 failed, 0 errors and
24 skipped, of 2,299 collected. Tests that need local data skip without it; a fresh clone skips
more.

Heavy tooling runs in WSL2 Ubuntu (Docker, osmium). The repo is visible there at
`/mnt/c/Users/arikt/documents/github/distanceFinder`.

Large data lives under `data/` (gitignored). Results are committed under `../docs/experiments/`.
