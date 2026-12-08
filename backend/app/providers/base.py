"""Occupancy data provider abstraction (Strategy pattern)."""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol


@dataclass(frozen=True, slots=True)
class CarParkRef:
    id: str
    capacity: int
    type: str
    external_id: str | None = None


@dataclass(frozen=True, slots=True)
class Reading:
    car_park_id: str
    free_spaces: int
    capacity: int
    observed_at: datetime


class ProviderError(RuntimeError):
    """Raised when an upstream data source cannot be read."""


class OccupancyProvider(Protocol):
    name: str

    async def fetch(self, car_parks: list[CarParkRef], now: datetime) -> list[Reading]:
        """Return the current reading for every car park the source knows about."""
        ...
