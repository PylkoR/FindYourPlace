# Find Your Place

Live parking availability for Warsaw: a working prototype of the web app described in the
project proposal (Rafał Pyłko, Bartłomiej Janota, Kornelia Kołodziejska).

| Screen | What it does |
|---|---|
| **Map** | Live free spaces for P+R and city car parks, colour-coded markers (blue / amber / red), "best option right now" |
| **Forecast** | Predicted occupancy for a chosen day and arrival window, typical-day comparison, best/busiest time, driver reports |
| **My trips** | "Park, then ride": enter a destination and compare car parks by door-to-door time and expected free spaces |

Architecture diagram: open [`docs/architecture.drawio`](docs/architecture.drawio) in draw.io / the VS Code *Draw.io Integration* extension.

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | React 19, TypeScript, Vite 8, React Router 7, TanStack Query 5, Leaflet + react-leaflet, Recharts |
| Backend | Python 3.14, FastAPI, Pydantic v2 / pydantic-settings, SQLAlchemy 2.0, httpx, `holidays` |
| Storage | SQLite (swap via `FYP_DATABASE_URL`, e.g. PostgreSQL) |
| Tooling | `uv` (Python env + lockfile), `npm`, `pytest`, `ruff`, `vitest`, `tsc --strict` |
| External (optional) | api.um.warszawa.pl (P+R data, needs API key), OSRM (routing), Nominatim (geocoding), OpenStreetMap tiles |

## Quick start (Windows, PowerShell)

Prerequisites: **uv** (installs Python 3.14 automatically) and **Node.js ≥ 22**. Nothing else.

```powershell
# one command – opens backend + frontend in two windows and the browser
powershell -ExecutionPolicy Bypass -File scripts/dev.ps1
```

or manually, in two terminals:

```powershell
cd backend;  uv sync;  uv run uvicorn app.main:app --reload --port 8000
cd frontend; npm install; npm run dev
```

Open **http://localhost:5173**. API docs (Swagger): **http://localhost:8000/docs**.

On first start the backend creates `backend/findyourplace.db`, loads 16 car parks and generates
28 days of history, so charts and forecasts work immediately. Delete the file to start fresh.

### Alternative: Docker Compose

Needs only Docker Desktop (no uv/Node on the host):

```powershell
docker compose up --build -d   # first build ~1-2 min
```

Open **http://localhost:8080** (API docs: **http://localhost:8000/docs**).
`docker compose down` stops it; the SQLite database lives in the `fyp-data` volume
(`docker compose down -v` wipes it). Settings such as `FYP_DATA_PROVIDER` / `FYP_WARSAW_API_KEY`
can be put in a root `.env` file. Images: backend = multi-stage `python:3.14-slim` + uv-resolved
venv, non-root, healthcheck; frontend = Vite build served by nginx, which also proxies `/api`
to the backend (same origin, no CORS) and handles SPA routes.

### Demo script (≈3 min)
1. **Map** – show colours, click a card, filter *P+R* / *City*; header pill shows data freshness.
2. Type *Plac Defilad* in "Where are you going?" → **My trips** opens with ranked P+R options;
   switch *Car only*; try a real address, e.g. *Marszałkowska 100*.
3. **Forecast** – change date/time window, point at best/busiest period, click
   *"I'll park here"* and show the *Driver reports* factor increase.

## Configuration

Copy `backend/.env.example` to `backend/.env`. Key switches:

| Variable | Default | Meaning |
|---|---|---|
| `FYP_DATA_PROVIDER` | `simulated` | `warsaw` = real data from api.um.warszawa.pl (set `FYP_WARSAW_API_KEY`, `FYP_WARSAW_RESOURCE_ID`) |
| `FYP_POLL_INTERVAL_SECONDS` | `60` | collector polling interval |
| `FYP_ROUTING_PROVIDER` | `osrm` | `heuristic` = fully offline |
| `FYP_GEOCODING_PROVIDER` | `nominatim` | `offline` = built-in gazetteer only |

Every external call has an offline fallback, so the demo also works without internet
(except map tiles).

## Tests and quality

```powershell
cd backend;  uv run pytest; uv run ruff check .
cd frontend; npm test; npm run build      # build = strict type-check + bundle
```

## Project structure

```
backend/app/
  api/          FastAPI routers + dependencies (HTTP layer only)
  services/     business logic: repository, forecast, trips, routing, geocoding, collector, status
  providers/    OccupancyProvider interface + Simulated / Warsaw open-data adapters
  data/         reference car parks + offline gazetteer (JSON)
  models.py     SQLAlchemy models   schemas.py  API DTOs   config.py  settings
backend/tests/  pytest (unit + API, in-memory DB, fixed clock, offline mode)
frontend/src/
  api/          typed client, DTO types, TanStack Query hooks
  components/   Header, ParkingMap, CarParkCard, ForecastChart, PlaceSearch, ...
  pages/        MapPage, ForecastPage, TripsPage
  lib/          formatting helpers (+ tests), geolocation hook
docs/           architecture.drawio
compose.yaml    Docker stack (backend/Dockerfile, frontend/Dockerfile + nginx.conf)
```

## Known limitations

- Default data is **simulated**; car park locations/capacities are approximate. Connecting the
  real feed needs an API key and confirming the dataset field names (`providers/warsaw.py`, `FIELD_MAP`).
- Public OSRM / Nominatim demo servers are rate-limited; fine for a demo, not for production.
- Transit times are estimates (no GTFS timetable yet); weather is not yet a forecast factor.
- No user accounts.

## Notes
- `frontend/.npmrc` sets `legacy-peer-deps=true` to work around an npm 11 install crash; `react-is` is listed explicitly for Recharts.
