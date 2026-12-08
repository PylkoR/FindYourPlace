from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from app.api.deps import ClockDep, GeocoderDep, RouterDep, SessionDep
from app.schemas import GeocodeResult, PlaceQuery, TripPlan, TripRequest
from app.services.geocoding import Geocoder
from app.services.trips import plan_trip

router = APIRouter(tags=["trips"])


@router.get("/geocode", response_model=list[GeocodeResult])
async def geocode(
    geocoder: GeocoderDep,
    q: Annotated[str, Query(min_length=2, max_length=200)],
    online: bool = True,
) -> list[GeocodeResult]:
    """Search places. Use ``online=false`` for keystroke autocomplete (offline gazetteer only)."""
    return await geocoder.search(q, online=online)


async def _resolve(geocoder: Geocoder, place: PlaceQuery, label: str) -> GeocodeResult:
    if place.point:
        return GeocodeResult(
            name=place.query or "My location",
            lat=place.point.lat,
            lng=place.point.lng,
            source="offline",
        )
    if place.query:
        hits = await geocoder.search(place.query, limit=1)
        if hits:
            return hits[0]
    raise HTTPException(status_code=422, detail=f"Could not find the {label} location")


@router.post("/trips/plan", response_model=TripPlan)
async def plan(
    body: TripRequest,
    session: SessionDep,
    geocoder: GeocoderDep,
    router_: RouterDep,
    clock: ClockDep,
) -> TripPlan:
    """Compare car parks for a trip and return the best options by door-to-door time."""
    origin = await _resolve(geocoder, body.origin, "origin")
    dest = await _resolve(geocoder, body.destination, "destination")
    now = clock()
    return await plan_trip(
        session, router_, origin, dest, body.mode, body.depart_at or now, now, body.limit
    )
