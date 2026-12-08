"""Read-side queries over car parks and occupancy snapshots."""

from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import CarPark, OccupancySnapshot
from app.providers.base import CarParkRef
from app.schemas import CarParkOut, HistoryPoint, Occupancy
from app.services.geo import walk_minutes
from app.services.status import classify


def list_car_parks(session: Session, type_: str | None = None) -> list[CarPark]:
    stmt = select(CarPark).order_by(CarPark.name)
    if type_:
        stmt = stmt.where(CarPark.type == type_)
    return list(session.scalars(stmt))


def get_car_park(session: Session, car_park_id: str) -> CarPark | None:
    return session.get(CarPark, car_park_id)


def as_refs(parks: list[CarPark]) -> list[CarParkRef]:
    return [CarParkRef(p.id, p.capacity, p.type, p.external_id) for p in parks]


def latest_snapshots(session: Session) -> dict[str, OccupancySnapshot]:
    latest = (
        select(OccupancySnapshot.car_park_id, func.max(OccupancySnapshot.observed_at).label("ts"))
        .group_by(OccupancySnapshot.car_park_id)
        .subquery()
    )
    stmt = select(OccupancySnapshot).join(
        latest,
        (OccupancySnapshot.car_park_id == latest.c.car_park_id)
        & (OccupancySnapshot.observed_at == latest.c.ts),
    )
    return {s.car_park_id: s for s in session.scalars(stmt)}


def _snapshot_near(
    session: Session, car_park_id: str, moment: datetime
) -> OccupancySnapshot | None:
    stmt = (
        select(OccupancySnapshot)
        .where(OccupancySnapshot.car_park_id == car_park_id)
        .where(OccupancySnapshot.observed_at <= moment)
        .order_by(OccupancySnapshot.observed_at.desc())
        .limit(1)
    )
    return session.scalars(stmt).first()


def to_occupancy(session: Session, snap: OccupancySnapshot | None) -> Occupancy | None:
    if snap is None:
        return None
    earlier = _snapshot_near(session, snap.car_park_id, snap.observed_at - timedelta(minutes=30))
    trend = round(snap.occupancy - earlier.occupancy, 3) if earlier else None
    return Occupancy(
        free_spaces=snap.free_spaces,
        capacity=snap.capacity,
        occupancy=round(snap.occupancy, 3),
        status=classify(snap.free_spaces, snap.capacity),
        observed_at=snap.observed_at,
        trend=trend,
    )


def to_out(session: Session, park: CarPark, snap: OccupancySnapshot | None) -> CarParkOut:
    return CarParkOut(
        id=park.id,
        name=park.name,
        type=park.type,  # type: ignore[arg-type]
        address=park.address,
        lat=park.lat,
        lng=park.lng,
        capacity=park.capacity,
        station_name=park.station_name,
        station_mode=park.station_mode,
        station_walk_m=park.station_walk_m,
        station_walk_min=walk_minutes(park.station_walk_m) if park.station_walk_m else None,
        current=to_occupancy(session, snap),
    )


def car_parks_with_status(session: Session, type_: str | None = None) -> list[CarParkOut]:
    latest = latest_snapshots(session)
    return [to_out(session, p, latest.get(p.id)) for p in list_car_parks(session, type_)]


def history(session: Session, car_park_id: str, since: datetime) -> list[HistoryPoint]:
    stmt = (
        select(OccupancySnapshot)
        .where(OccupancySnapshot.car_park_id == car_park_id)
        .where(OccupancySnapshot.observed_at >= since)
        .order_by(OccupancySnapshot.observed_at)
    )
    return [
        HistoryPoint(
            observed_at=s.observed_at, free_spaces=s.free_spaces, occupancy=round(s.occupancy, 3)
        )
        for s in session.scalars(stmt)
    ]
