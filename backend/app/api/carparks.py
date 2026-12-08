from datetime import date, time, timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, Query

from app.api.deps import CarParkDep, ClockDep, SessionDep
from app.models import DemandReport
from app.schemas import CarParkOut, DemandIn, DemandOut, ForecastOut, HistoryPoint
from app.services import forecast as forecast_service
from app.services import repository

router = APIRouter(prefix="/carparks", tags=["car parks"])


@router.get("", response_model=list[CarParkOut])
def list_car_parks(
    session: SessionDep, type: Literal["pr", "city"] | None = None
) -> list[CarParkOut]:
    """All car parks with their latest occupancy and colour-coded status."""
    return repository.car_parks_with_status(session, type)


@router.get("/{car_park_id}", response_model=CarParkOut)
def get_car_park(park: CarParkDep, session: SessionDep) -> CarParkOut:
    return repository.to_out(session, park, repository.latest_snapshots(session).get(park.id))


@router.get("/{car_park_id}/history", response_model=list[HistoryPoint])
def get_history(
    park: CarParkDep,
    session: SessionDep,
    clock: ClockDep,
    hours: Annotated[int, Query(ge=1, le=24 * 31)] = 24,
) -> list[HistoryPoint]:
    return repository.history(session, park.id, clock() - timedelta(hours=hours))


@router.get("/{car_park_id}/forecast", response_model=ForecastOut)
def get_forecast(
    park: CarParkDep,
    session: SessionDep,
    clock: ClockDep,
    day: Annotated[date | None, Query(alias="date")] = None,
    start: time = time(8, 0),
    end: time = time(10, 0),
) -> ForecastOut:
    now = clock()
    return forecast_service.forecast(session, park, day or now.date(), start, end, now)


@router.post("/{car_park_id}/demand", response_model=DemandOut, status_code=201)
def report_demand(
    park: CarParkDep, body: DemandIn, session: SessionDep, clock: ClockDep
) -> DemandOut:
    """A driver declares they will park here (improves the forecast for others)."""
    session.add(
        DemandReport(
            car_park_id=park.id,
            arrival_date=body.date,
            arrival_time=body.arrival_time,
            created_at=clock(),
        )
    )
    session.commit()
    return DemandOut(
        car_park_id=park.id,
        date=body.date,
        arrival_time=body.arrival_time,
        reports_for_slot=forecast_service.count_demand(
            session, park.id, body.date, body.arrival_time
        ),
    )
