from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app

FIXED_NOW = datetime(2026, 12, 8, 8, 30)  # Tuesday morning rush hour


@pytest.fixture
def settings() -> Settings:
    return Settings(
        database_url="sqlite:///:memory:",
        collector_enabled=False,
        seed_history_days=14,
        seed_interval_minutes=30,
        routing_provider="heuristic",
        geocoding_provider="offline",
    )


@pytest.fixture
def client(settings: Settings):
    app = create_app(settings, clock=lambda: FIXED_NOW)
    with TestClient(app) as c:
        yield c


@pytest.fixture
def session(client):
    yield from client.app.state.db.session()
