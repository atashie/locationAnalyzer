# Location Analyzer (Distance Finder), V1

> **Status, 2026-12-11: frozen** -- not developed further and not deployed; a fix is made only
> when the owner asks for one. This is the first version of the product, kept for reference.
> Current work is V2, under [`../v2/`](../v2/README.md). The owner's standing instruction is not to
> deploy: *"nobody is using our app, and we will completely redevelop it in the future anyway."*
>
> * **The backend is paused.** The Railway subscription was put on hiatus on 2026-12-11, so the
>   API address answers `404 Application not found`.
> * **The frontend is still live on Vercel**, so its searches fail. The repository records that
>   Vercel builds it from `master`; that has not been checked against the Vercel dashboard.
> * **`master` predates the 2026-11-17 removal of the TripAdvisor client.** What is deployed is the
>   older code; what is in this folder is newer and has never been deployed.
> * This folder moved here from the repository root on 2026-12-11 (cleanup plan
>   `../docs/plans/2026-12-11-repo-cleanup-audit.md`, unit U8). Deploying it again would need the
>   Railway and Vercel root directories changed; see [`DEPLOYMENT.md`](DEPLOYMENT.md).

A web application that helps users find locations based on proximity criteria to amenities and points of interest. Built with React, FastAPI, and geospatial analysis tools.

## Features

### Core Analysis
- **Multi-criteria search**: Combine up to 8 proximity criteria (distance, walk/bike/drive time)
- **POI-based filtering**: Find areas near restaurants, parks, schools, hospitals, etc.
- **Location-based filtering**: Specify exact addresses or landmarks
- **Travel time isochrones**: Accurate road-network routing via Valhalla
- **Interactive map**: View results as polygons on a Leaflet map

### Premium Search (no data provider connected)
- **Rich business data**: Ratings, reviews, price levels, photos
- **Category filtering**: Restaurants, hotels, attractions
- **Polygon-aware**: Only shows locations within your analysis area
- **Centroid search algorithm**: Searches up to 5 polygon areas for comprehensive coverage

> **Premium Search needs a data provider and none is connected.** It used the TripAdvisor
> Content API, which TripAdvisor retired in 2026; the client was removed on 2026-11-17 and the
> endpoint now returns **503** until a replacement is registered. The search itself, the polygon
> filtering and the UI are all kept. See
> [`docs/engineering-notes/reference-places-provider-needed.md`](../docs/engineering-notes/reference-places-provider-needed.md).

> **Note**: Premium Search is limited to 5 polygon centroids. Complex multi-polygon results may not cover all regions.

### POI Explorer
- **OSM data**: Browse OpenStreetMap points of interest within your results
- **Business details**: Names, addresses, hours, contact info

## Architecture

```
Frontend (React + Vite)     Backend (FastAPI)               External services
       |                          |                               |
       +--- /analyze -----------> +--- OSMnx/GeoPandas ---------> OSM
       |                          +--- travel-time criteria ----> Valhalla (isochrones)
       |                          |
       +--- /premium-search ----> +--- places provider ---------> (none configured -> 503)
       |                          |
       +--- /pois --------------> +--- OSMnx -------------------> OSM
```

## Getting Started

### Prerequisites
- Python 3.11+
- Node.js: the frontend uses Vite 7 (`package.json`: `^7.2.4`), which needs a recent Node; this
  README said "Node.js 18+" until 2026-12-11, and the true minimum has not been checked.

No API keys are required. Premium Search has no provider, and everything else runs against
public OSM and Valhalla endpoints.

### Backend Setup
```bash
cd v1/backend
python -m venv .venv
.venv\Scripts\activate  # Windows
source .venv/bin/activate  # Linux/Mac
pip install -r requirements.txt

# Create .env file (the example is one folder up)
cp ../.env.example .env

# Run
uvicorn app.main:app --reload --port 8000

# Tests (20)
python -m pytest
```

### Frontend Setup
```bash
cd v1/frontend
npm install

# Create .env file
echo "VITE_API_BASE_URL=http://localhost:8000/api/v1" > .env

# Run
npm run dev

# Type check (there is no frontend test suite)
npx tsc --noEmit -p tsconfig.app.json
```

### Production Deployment
Not active: see the status note at the top. How it was set up is in [`DEPLOYMENT.md`](DEPLOYMENT.md).

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/analyze` | POST | Run multi-criteria location analysis |
| `/api/v1/premium-search` | POST | Search a places provider within polygon (503: none configured) |
| `/api/v1/pois` | POST | Query OSM POIs within polygon |
| `/api/v1/poi-types` | GET | List available POI categories |
| `/api/v1/validate-location` | GET | Geocode/validate a location string |
| `/api/v1/health` | GET | Health check |

## Environment Variables

### Backend
| Variable | Description | Required |
|----------|-------------|----------|
| `VALHALLA_URL` | Valhalla routing server | Default: public OSM server |
| `CORS_ORIGINS` | Allowed frontend origins | Required |

Premium Search takes **no** environment variable: a provider is registered in code through
`app.services.places.register_provider`. (This table listed a `PLACES_PROVIDER` setting until
2026-12-11; no such setting exists.)

### Frontend
| Variable | Description |
|----------|-------------|
| `VITE_API_BASE_URL` | Backend API URL |
| `VITE_MAP_TILE_URL` | Map tile server URL |

## Technology Stack

- **Frontend**: React, TypeScript, Vite, Tailwind CSS, Leaflet
- **Backend**: FastAPI, Python, GeoPandas, Shapely, OSMnx
- **APIs**: OpenStreetMap, Valhalla
- **Deployment**: Railway (backend, paused) and Vercel (frontend, still live; its searches fail)

## Limitations and known issues

- **Premium Search has no data provider**: the endpoint returns 503. See
  [the note](../docs/engineering-notes/reference-places-provider-needed.md).
- **Premium Search centroid limit**: Searches up to 5 polygon areas. Complex multi-polygon results may miss some regions.
- **Search radius**: Maximum 25 miles to ensure performance
- **Isochrone accuracy**: Uses Valhalla for travel time; falls back to simple buffer if unavailable
- **A POI criterion ignores its travel mode.** `backend/app/routers/analysis.py` sends every POI
  criterion to a distance buffer, so "10 min walk to a park" is computed as 10 **miles**. Known
  since `docs/research/00-existing-assets-audit.md`; not fixed, because V1 is frozen.

## The proof of concept

[`poc/`](poc/) holds the original Streamlit proof of concept (a notebook and `app.py`), kept for
history. The separate GitHub repository `atashie/distanceFinder` holds the same thing.

## License

MIT
