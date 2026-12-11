# Distance Finder - Claude Code Context

## Project Overview

Location finder web app helping non-tech-savvy users find areas based on proximity criteria (distance, walk/bike/drive time) to amenities and specific places.

- **Frontend:** React + TypeScript + Vite + Leaflet + Tailwind CSS
- **Backend:** FastAPI + Python + GeoPandas + OSMnx + Shapely
- **Data Sources:** OpenStreetMap, Valhalla (isochrones). Premium search has **no provider**; see `docs/engineering-notes/reference-places-provider-needed.md`

## Repository

- **GitHub:** git@github.com:atashie/locationAnalyzer.git
- **Default branch:** `master`

**The repo is `locationAnalyzer`, whatever the local folder is called.** Checkouts are usually
named `distancefinder`, and three other things answer to that name without being this:
`atashie/distanceFinder` is a separate repo holding an old Streamlit PoC, `distanceFinder/` in
this tree is that same PoC kept for history, and `atashie/cc-skills` is a real skills repo that
does not contain this project's skills. A session on a second machine pulled the wrong one and
reported committed work as missing — if something documented here looks absent, confirm the
remote before concluding anything is lost.

## Production URLs

| Environment | URL |
|-------------|-----|
| **Frontend** | https://location-analyzer-three.vercel.app |
| **Backend API** | https://locationanalyzer-production.up.railway.app |
| **API Docs** | https://locationanalyzer-production.up.railway.app/docs |

## Key Files

| File | Purpose |
|------|---------|
| `/backend/app/services/location_analyzer.py` | Core geospatial logic (ported from PoC) |
| `/backend/app/services/valhalla.py` | Valhalla isochrone integration |
| `/backend/app/services/places/` | Premium search provider seam -- no provider configured |
| `/backend/app/routers/analysis.py` | API endpoints + smart query ordering |
| `/backend/app/core/constants.py` | POI types, travel speeds, config |
| `/frontend/src/components/Map/Map.tsx` | Leaflet map with dynamic updates |
| `/frontend/src/components/SearchForm/SearchForm.tsx` | Criteria form + loading indicator |
| `/frontend/src/components/PremiumSearchPanel/` | Premium search UI (awaiting a provider) |
| `/Dockerfile` | Production container config for Railway |
| `/railway.toml` | Railway deployment configuration |

## Commands

```bash
# Backend
cd backend
python -m venv .venv
.venv\Scripts\activate  # Windows
source .venv/bin/activate  # Mac/Linux
pip install -r requirements.txt
uvicorn app.main:app --reload

# Frontend
cd frontend
npm install
npm run dev

# Tests
cd backend && pytest
cd frontend && npm test
```

## Architecture Notes

- **Progressive filtering:** Each criterion narrows the search area, making subsequent queries faster
- **Smart query ordering:** Backend reorders criteria (single location → POI, distance → walk → bike → drive)
- **Valhalla isochrones:** Travel time criteria use Valhalla for accurate road-network isochrones; falls back to buffered approximation if unavailable
- **Premium Search:** centroid-based search with polygon containment filtering, against whichever
  places provider is registered. **None is**, so the endpoint returns 503. The TripAdvisor Content
  API it used was retired in 2026 and its client removed on 2026-11-17
- **Provider failures are loud by contract:** a provider raises `ProviderUnavailable` and the
  result is **never cached**. 503 = no provider, 502 = provider unreachable, 200 + `[]` = nothing
  found. The removed client returned `None` for all three and cached the failure as a negative
- **Data flow:** User input → FastAPI → OSMnx/GeoPandas/Valhalla → GeoJSON → Leaflet map
- **Map updates:** Uses `useMap()` hook + dynamic `key` on GeoJSON to handle react-leaflet immutability
- **Performance:** OSM POI queries are the bottleneck (95%+ of time); use "Specific Place" when possible

## API Endpoints

```
POST /api/v1/analyze
  Input: { center, radius_miles, criteria[] }
  Output: { geojson, area_sq_miles, criteria_applied[], polygon }

POST /api/v1/premium-search
  Input: { geojson, category, subcategory?, max_locations }
  Output: { locations[], total_found, centroids_searched, api_calls_used }

POST /api/v1/pois
  Input: { polygon, poi_type }
  Output: { pois[] }

GET /api/v1/validate-location?q={query}
  Output: { valid, lat, lon, display_name, error_message }

GET /api/v1/poi-types
  Output: { category: { name, tags } }

GET /api/v1/health
  Output: { status: "healthy" }
```

## Code Style

- **Python:** Black formatter, type hints required, no bare `except:` clauses
- **TypeScript:** Strict mode, Prettier formatter
- **General:** Prefer explicit error handling over silent failures

## Common Tasks

### Adding a new POI type
Edit `/backend/app/core/constants.py`:
```python
POI_TYPES = {
    "New Category": {"amenity": "new_type"},
    # ...
}
```

### Adding a new API endpoint
1. Create route in `/backend/app/routers/`
2. Add Pydantic models in `/backend/app/models/schemas.py`
3. Register router in `/backend/app/main.py`

### Adding a new React component
1. Create component in `/frontend/src/components/`
2. Add TypeScript interfaces in `/frontend/src/types/`

## Environment Variables

See `.env.example` for all configuration options. Key variables:
- Premium Search takes **no** environment variable. A provider is registered in code via
  `app.services.places.register_provider`; until one is, the endpoint returns 503.
  (`TRIPADVISOR_API_KEY` is no longer read by anything; delete it from `.env` and from the
  Railway environment when convenient)
- `VALHALLA_URL` - Isochrone routing server (default: public OSM server)
- `MAX_SEARCH_RADIUS_MILES` - Limits query size for performance
- `CORS_ORIGINS` - Allowed frontend origins

## Current Features (V1 Complete)

| Feature | Status |
|---------|--------|
| Polygon visualization | Implemented |
| Distance-based criteria | Implemented |
| Travel-time criteria (Valhalla isochrones) | Implemented |
| Premium Search | Module only -- no data provider connected |
| POI Explorer (OSM) | Implemented |
| User accounts | Planned (V2) |
| Pre-computed isochrone tiles | Planned (V2) |

## Troubleshooting

### OSMnx queries timing out
- Reduce `MAX_SEARCH_RADIUS_MILES` in `.env`
- Check internet connection (OSM API requires network access)
- Clear cache: delete `./cache/osmnx/` folder

### CORS errors in browser
- Verify `CORS_ORIGINS` in backend `.env` includes frontend URL
- Ensure backend is running on expected port

### Geocoding failures
- Use specific format: "City, State" or "Address, City, State ZIP"
- Check OSM has coverage for the area (rural areas may have sparse data)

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
| [project_spec.md](./project_spec.md) | Full requirements, API specs, tech decisions, and setup checklist |
| [architecture.md](./architecture.md) | System design, component interactions, and data flow diagrams |
| [changelog.md](./changelog.md) | Version history and release notes |
| [project_status.md](./project_status.md) | Current progress, completed tasks, and next steps |
| [DEPLOYMENT.md](./DEPLOYMENT.md) | Step-by-step deployment guide for Railway and Vercel |
| [docs/engineering-notes/](./docs/engineering-notes/) | Working notes: decisions, failed methods, environment facts. Migrated out of the memory store so they travel with a clone. |
| [skills/README.md](./skills/README.md) | Version-controlled Claude Code skills, and how to link them on a new machine |
