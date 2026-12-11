# Distance Finder V1 - Claude Code Context

**V1 is frozen: it is not developed further and is not deployed, and a fix is made only when the
owner asks for one.** It is kept for reference; current work is V2, under `../v2/`, and the repository
root `CLAUDE.md` describes it. Do not deploy (standing owner instruction, 2026-11-17). The Railway
backend is on hiatus since 2026-12-11; the Vercel frontend is still live and its searches fail.
Paths below are relative to this `v1/` folder, which held the repository root until 2026-12-11.

## Project Overview

Location finder web app helping non-tech-savvy users find areas based on proximity criteria (distance, walk/bike/drive time) to amenities and specific places.

- **Frontend:** React + TypeScript + Vite + Leaflet + Tailwind CSS
- **Backend:** FastAPI + Python + GeoPandas + OSMnx + Shapely
- **Data Sources:** OpenStreetMap, Valhalla (isochrones). Premium search has **no provider**; see `../docs/engineering-notes/reference-places-provider-needed.md`

## Production URLs (inactive)

| Environment | URL |
|-------------|-----|
| **Frontend** | https://location-analyzer-three.vercel.app (live; searches fail) |
| **Backend API** | https://locationanalyzer-production.up.railway.app (paused: `404 Application not found`) |
| **API Docs** | https://locationanalyzer-production.up.railway.app/docs (paused) |

## Key Files

| File | Purpose |
|------|---------|
| `backend/app/services/location_analyzer.py` | Core geospatial logic (ported from the PoC in `poc/`) |
| `backend/app/services/valhalla.py` | Valhalla isochrone integration |
| `backend/app/services/places/` | Premium search provider seam -- no provider configured |
| `backend/app/routers/analysis.py` | API endpoints + smart query ordering |
| `backend/app/core/constants.py` | POI types, travel speeds, config |
| `frontend/src/components/Map/Map.tsx` | Leaflet map with dynamic updates |
| `frontend/src/components/SearchForm/SearchForm.tsx` | Criteria form + loading indicator |
| `frontend/src/components/PremiumSearchPanel/` | Premium search UI (awaiting a provider) |
| `Dockerfile` | Container config for Railway; its `COPY backend/...` paths are relative to this folder |
| `railway.toml` | Railway deployment configuration |
| `backend/Dockerfile`, `backend/railway.toml` | A second, older pair; which pair Railway used is unrecorded (see `DEPLOYMENT.md`) |

## Commands

```bash
# Backend (from v1/)
cd backend
python -m venv .venv
.venv\Scripts\activate  # Windows
source .venv/bin/activate  # Mac/Linux
pip install -r requirements.txt
uvicorn app.main:app --reload

# Frontend (from v1/)
cd frontend
npm install
npm run dev

# Checks
cd backend && python -m pytest                      # 20 tests
cd frontend && npx tsc --noEmit -p tsconfig.app.json  # no frontend test suite exists
```

## Architecture Notes

- **Progressive filtering:** Each criterion narrows the search area, making subsequent queries faster
- **Smart query ordering:** Backend reorders criteria (single location → POI, distance → walk → bike → drive)
- **Valhalla isochrones:** Travel time criteria use Valhalla for accurate road-network isochrones; falls back to buffered approximation if unavailable
- **Known defect:** a POI criterion ignores its travel mode and is computed as a distance in miles (`backend/app/routers/analysis.py`); not fixed, because V1 is frozen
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
  Output: { success, center, center_lat, center_lon, initial_area_sq_miles,
            final_area_sq_miles, area_reduction_percent, criteria_applied[], geojson }

POST /api/v1/premium-search
  Input: { geojson, category, subcategory?, max_locations }
  Output: { locations[], total_found, centroids_searched, api_calls_used }

POST /api/v1/pois
  Input: { polygon, poi_type }
  Output: { pois[] }

GET /api/v1/validate-location?q={query}
  Output: { valid, lat, lon, display_name, error_message }

GET /api/v1/poi-types
  Output: { poi_types: [ { name, tags } ] }

GET /api/v1/health
  Output: { status: "healthy" }
```

The `/analyze` and `/poi-types` outputs were corrected against `backend/app/models/schemas.py` on
2026-12-11.

## Common Tasks

### Adding a new POI type
Edit `backend/app/core/constants.py`:
```python
POI_TYPES = {
    "New Category": {"amenity": "new_type"},
    # ...
}
```

### Adding a new API endpoint
1. Create route in `backend/app/routers/`
2. Add Pydantic models in `backend/app/models/schemas.py`
3. Register router in `backend/app/main.py`

### Adding a new React component
1. Create component in `frontend/src/components/`
2. Add TypeScript interfaces in `frontend/src/types/`

## Environment Variables

See `.env.example` (in this folder) for all configuration options. Key variables:
- Premium Search takes **no** environment variable. A provider is registered in code via
  `app.services.places.register_provider`; until one is, the endpoint returns 503.
  (`TRIPADVISOR_API_KEY` is no longer read by anything.)
- `VALHALLA_URL` - Isochrone routing server (default: public OSM server)
- `MAX_SEARCH_RADIUS_MILES` - Limits query size for performance
- `CORS_ORIGINS` - Allowed frontend origins

## Features

| Feature | Status |
|---------|--------|
| Polygon visualization | Implemented |
| Distance-based criteria | Implemented |
| Travel-time criteria (Valhalla isochrones) | Implemented |
| Premium Search | Module only -- no data provider connected |
| POI Explorer (OSM) | Implemented |

## Troubleshooting

### OSMnx queries timing out
- Reduce `MAX_SEARCH_RADIUS_MILES` in `.env`
- Check internet connection (OSM API requires network access)
- Clear cache: delete `backend/cache/` folder

### CORS errors in browser
- Verify `CORS_ORIGINS` in backend `.env` includes frontend URL
- Ensure backend is running on expected port

### Geocoding failures
- Use specific format: "City, State" or "Address, City, State ZIP"
- Check OSM has coverage for the area (rural areas may have sparse data)

## V1 documents

| Document | Description |
|----------|-------------|
| [README.md](./README.md) | Status, setup and known issues |
| [project_spec.md](./project_spec.md) | Requirements, API specs, tech decisions (historical) |
| [architecture.md](./architecture.md) | System design and data flow (historical) |
| [changelog.md](./changelog.md) | Version history |
| [project_status.md](./project_status.md) | Progress as of 2026-01-06 (historical) |
| [DEPLOYMENT.md](./DEPLOYMENT.md) | How Railway and Vercel were set up |
| [brainstorm.md](./brainstorm.md) | Early ideas (historical) |
| [poc/](./poc/) | The original Streamlit proof of concept |
