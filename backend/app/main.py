"""FastAPI application factory."""

import asyncio
import contextlib
import logging
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import api_router
from app.clock import now_local
from app.config import Settings, get_settings
from app.db import Database
from app.providers import build_provider
from app.services.collector import collect_once, run_collector, seed_car_parks, seed_history
from app.services.geocoding import Geocoder

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("findyourplace")


def create_app(
    settings: Settings | None = None, clock: Callable[[], datetime] = now_local
) -> FastAPI:
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        db: Database = app.state.db
        db.create_all()
        provider = build_provider(settings)
        with db.session_factory() as session:
            seed_car_parks(session)
            if settings.seed_history_days > 0:
                seed_history(
                    session, clock(), settings.seed_history_days, settings.seed_interval_minutes
                )
        await collect_once(db.session_factory, provider, clock())

        task = None
        if settings.collector_enabled:
            task = asyncio.create_task(
                run_collector(db.session_factory, provider, clock, settings.poll_interval_seconds)
            )
        log.info("FindYourPlace API ready (provider=%s)", provider.name)
        yield
        if task:
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task

    app = FastAPI(
        title="FindYourPlace API",
        version="0.1.0",
        description="Real-time parking availability, forecasts and P+R trip planning for Warsaw.",
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.clock = clock
    app.state.db = Database(settings.database_url)
    app.state.geocoder = Geocoder(settings)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )
    app.include_router(api_router)
    return app


app = create_app()
