"""Data pipeline: reference-data seeding, history back-fill and periodic collection."""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.models import CarPark, OccupancySnapshot
from app.providers.base import OccupancyProvider, ProviderError, Reading
from app.providers.simulated import reading_for
from app.services.repository import as_refs, list_car_parks

log = logging.getLogger(__name__)
CAR_PARKS_FILE = Path(__file__).resolve().parent.parent / "data" / "car_parks.json"


def seed_car_parks(session: Session, path: Path = CAR_PARKS_FILE) -> int:
    """Upsert the reference list of car parks. Returns number of car parks."""
    data = json.loads(path.read_text(encoding="utf-8"))["car_parks"]
    for item in data:
        session.merge(CarPark(**item))
    session.commit()
    return len(data)


def seed_history(session: Session, now: datetime, days: int, step_minutes: int) -> int:
    """Back-fill simulated history so trends/forecasts work on a fresh database."""
    if session.scalar(select(func.count(OccupancySnapshot.id))):
        return 0
    refs = as_refs(list_car_parks(session))
    start = (now - timedelta(days=days)).replace(minute=0, second=0)
    rows: list[dict] = []
    moment = start
    while moment < now:
        for ref in refs:
            r = reading_for(ref, moment)
            rows.append(
                {
                    "car_park_id": r.car_park_id,
                    "observed_at": r.observed_at,
                    "free_spaces": r.free_spaces,
                    "capacity": r.capacity,
                    "source": "seed",
                }
            )
        moment += timedelta(minutes=step_minutes)
    session.execute(OccupancySnapshot.__table__.insert(), rows)
    session.commit()
    log.info("Seeded %d historical snapshots (%d days)", len(rows), days)
    return len(rows)


def store_readings(session: Session, readings: list[Reading], source: str) -> int:
    session.add_all(
        OccupancySnapshot(
            car_park_id=r.car_park_id,
            observed_at=r.observed_at,
            free_spaces=r.free_spaces,
            capacity=r.capacity,
            source=source,
        )
        for r in readings
    )
    session.commit()
    return len(readings)


async def collect_once(
    session_factory: sessionmaker, provider: OccupancyProvider, now: datetime
) -> int:
    with session_factory() as session:
        refs = as_refs(list_car_parks(session))
        readings = await provider.fetch(refs, now)
        return store_readings(session, readings, provider.name)


async def run_collector(
    session_factory: sessionmaker,
    provider: OccupancyProvider,
    clock,
    interval_seconds: int,
) -> None:
    """Poll the provider forever; failures are logged and retried on the next tick."""
    while True:
        try:
            count = await collect_once(session_factory, provider, clock())
            log.debug("Collected %d readings from %s", count, provider.name)
        except ProviderError as exc:
            log.warning("Provider error, keeping last known data: %s", exc)
        except Exception:  # pragma: no cover - defensive: never kill the loop
            log.exception("Unexpected collector failure")
        await asyncio.sleep(interval_seconds)
