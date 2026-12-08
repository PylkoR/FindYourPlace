"""FastAPI dependencies (resolved from ``app.state`` so tests can swap implementations)."""

from collections.abc import Callable, Iterator
from datetime import datetime
from typing import Annotated

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.config import Settings
from app.models import CarPark
from app.services.geocoding import Geocoder
from app.services.routing import Router


def get_session(request: Request) -> Iterator[Session]:
    yield from request.app.state.db.session()


def get_clock(request: Request) -> Callable[[], datetime]:
    return request.app.state.clock


def get_settings_dep(request: Request) -> Settings:
    return request.app.state.settings


def get_geocoder(request: Request) -> Geocoder:
    return request.app.state.geocoder


def get_router(request: Request) -> Router:
    return Router(request.app.state.settings)


SessionDep = Annotated[Session, Depends(get_session)]
ClockDep = Annotated[Callable[[], datetime], Depends(get_clock)]
SettingsDep = Annotated[Settings, Depends(get_settings_dep)]
GeocoderDep = Annotated[Geocoder, Depends(get_geocoder)]
RouterDep = Annotated[Router, Depends(get_router)]


def get_car_park_or_404(car_park_id: str, session: SessionDep) -> CarPark:
    park = session.get(CarPark, car_park_id)
    if park is None:
        raise HTTPException(status_code=404, detail=f"Car park '{car_park_id}' not found")
    return park


CarParkDep = Annotated[CarPark, Depends(get_car_park_or_404)]
