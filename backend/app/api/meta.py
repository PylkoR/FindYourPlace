from fastapi import APIRouter
from sqlalchemy import func, select

from app.api.deps import SessionDep, SettingsDep
from app.models import CarPark, OccupancySnapshot
from app.schemas import MetaOut

router = APIRouter(tags=["meta"])


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/meta", response_model=MetaOut)
def meta(session: SessionDep, settings: SettingsDep) -> MetaOut:
    return MetaOut(
        data_provider=settings.data_provider,
        poll_interval_seconds=settings.poll_interval_seconds,
        last_update=session.scalar(select(func.max(OccupancySnapshot.observed_at))),
        car_parks=session.scalar(select(func.count(CarPark.id))) or 0,
        snapshots=session.scalar(select(func.count(OccupancySnapshot.id))) or 0,
    )
