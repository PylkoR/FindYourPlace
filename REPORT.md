# FindYourPlace – prototype report

**Team:** Rafał Pyłko (data, testing, docs) · Bartłomiej Janota (backend, API) · Kornelia Kołodziejska (UI/UX)
**Status:** working prototype covering the three features from the proposal and the presentation · December 2026

## Goal
A web app showing free parking spaces in Warsaw's P+R and sensor-equipped city car parks in real
time, forecasting occupancy, and suggesting where to park for a given destination.

## What was built
| Feature | Implementation |
|---|---|
| **Live map** | 16 car parks on a Leaflet map with blue / amber / red markers (≥30% / 10–30% / <10% free), list sorted by distance, 30-second auto-refresh, "best option right now" banner |
| **Forecast** | 30-minute occupancy curve for 06:00–22:00 on any date, compared with a typical day. It shows confidence, best time to arrive, busiest period, the user's arrival window and the factors used |
| **Trip planning** | Destination is geocoded, then candidate car parks are ranked by door-to-door time (drive + walk + metro/train/tram) plus a penalty for car parks expected to be full on arrival. Includes a *Car only* mode and an estimated CO₂ saving |
| **User demand** | Drivers can report "I'll park here at 08:00". Reports raise the forecast for later slots, as presented on slide 6 |

## Architecture
A React + TypeScript single-page app talks to a FastAPI REST backend (OpenAPI docs at `/docs`).
The backend has layers: routers, then services, then the repository and an SQLite database.
A background **collector** polls an `OccupancyProvider` every 60 s and stores snapshots, which
gives the history needed for trends and forecasts. Providers use the Strategy pattern: a
deterministic **simulator** (default, works offline) and an adapter for the
**api.um.warszawa.pl** open-data platform (needs an API key). Routing uses OSRM and geocoding
uses Nominatim. Both fall back to offline heuristics when the service is unreachable.
See `docs/architecture.drawio`.

**Forecast model** (transparent by design): a recency-weighted average occupancy for the same day
type (weekday / Saturday / Sunday or public holiday) and 30-minute slot. For today it adds a live
correction that fades over about 90 minutes, plus cars from driver reports.

## Engineering practices
Typed end to end (Pydantic DTOs and strict TypeScript) · configuration in environment variables (`FYP_*`) ·
dependency injection, so tests use an in-memory database, a fixed clock and offline providers ·
**23 backend tests** (pytest) and frontend unit tests (vitest) · ruff lint/format ·
reproducible environments (`uv.lock`, `package-lock.json`) · code-split frontend bundle ·
graceful degradation: every external dependency has a fallback.

## Limitations and next steps
1. **Data access:** obtain the API key, audit the P+R occupancy dataset, map its fields
   (`FIELD_MAP`) and verify car park coordinates and capacities.
2. Run the collector against real data for several weeks, then evaluate forecast accuracy (MAE per
   car park) against the current baseline and consider a gradient-boosting model.
3. Add weather (Open-Meteo) and event calendars as forecast features. Use GTFS timetables for exact transit times.
4. Self-host OSRM and Nominatim, move to PostgreSQL, deploy the Docker Compose stack to a server and run user tests.
