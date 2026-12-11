# Location Analyzer (Distance Finder)

A location finder that helps a household choose where to live by how close places are to what it
needs: a grocery store within a 20-minute walk, a park, a school, a drive to work.

## What is here

| Folder | What it is |
|---|---|
| [`v2/`](v2/README.md) | **The current version, in development.** Walk, bike and drive times to everyday destinations, computed in advance on a 100 m grid over the Research Triangle (North Carolina), and a browser page that shows the map and explains, cell by cell, what each answer was measured to and what it could not know. |
| [`v1/`](v1/README.md) | The first version, a React + FastAPI web app. Frozen; its backend is paused. |
| [`docs/`](docs/) | Engineering notes, plans, experiment records and reviews. Start with [`docs/engineering-notes/README.md`](docs/engineering-notes/README.md). |
| [`skills/`](skills/README.md) | Claude Code skills used alongside this project. |

Current work is on the `v2-rethink` branch.

## Getting started with V2

```bash
cd v2
uv sync --extra dev --extra data
.venv/Scripts/python.exe scripts/suite_counts.py
```

The build needs data that is not in git (about 3 GB under `v2/data/`); tests that need it skip
without it. [`v2/README.md`](v2/README.md) has the details.

## License

MIT
