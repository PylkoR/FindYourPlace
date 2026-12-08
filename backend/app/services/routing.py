"""Driving times and geometries: OSRM when reachable, otherwise a calibrated heuristic.

Free-flow durations are multiplied by a time-of-day congestion factor because OSRM
has no live traffic.
"""

import logging
from dataclasses import dataclass
from datetime import datetime

import httpx

from app.config import Settings
from app.services.geo import haversine_km

log = logging.getLogger(__name__)

ROAD_DETOUR = 1.35  # road distance / straight-line distance in Warsaw
URBAN_SPEED_KMH = 30.0

Point = tuple[float, float]  # (lat, lng)


@dataclass(frozen=True)
class Drive:
    minutes: float
    km: float


def congestion_factor(at: datetime) -> float:
    if at.weekday() >= 5:
        return 1.1
    h = at.hour + at.minute / 60
    if 7 <= h < 9.5 or 15.5 <= h < 18.5:
        return 1.45
    return 1.15


def heuristic_drive(a: Point, b: Point) -> Drive:
    km = haversine_km(*a, *b) * ROAD_DETOUR
    return Drive(minutes=km / URBAN_SPEED_KMH * 60, km=km)


class Router:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self.last_source: str = settings.routing_provider

    @property
    def _osrm(self) -> bool:
        return self._settings.routing_provider == "osrm"

    async def _get(self, path: str, params: dict) -> dict:
        async with httpx.AsyncClient(timeout=self._settings.http_timeout_seconds) as client:
            resp = await client.get(
                f"{self._settings.osrm_url}{path}",
                params=params,
                headers={"User-Agent": self._settings.http_user_agent},
            )
            resp.raise_for_status()
            data = resp.json()
            if data.get("code") != "Ok":
                raise ValueError(data.get("message", "OSRM error"))
            return data

    async def drive_table(self, origin: Point, targets: list[Point], at: datetime) -> list[Drive]:
        """Driving time/distance from one origin to many targets (single OSRM call)."""
        factor = congestion_factor(at)
        if self._osrm and targets:
            coords = ";".join(f"{lng},{lat}" for lat, lng in [origin, *targets])
            try:
                data = await self._get(
                    f"/table/v1/driving/{coords}",
                    {"sources": "0", "annotations": "duration,distance"},
                )
                durations, distances = data["durations"][0][1:], data["distances"][0][1:]
                self.last_source = "osrm"
                return [
                    Drive(minutes=(du or 0) / 60 * factor, km=(di or 0) / 1000)
                    for du, di in zip(durations, distances, strict=True)
                ]
            except (httpx.HTTPError, ValueError, KeyError) as exc:
                log.warning("OSRM table unavailable, using heuristic: %s", exc)
        self.last_source = "heuristic"
        return [
            Drive(minutes=d.minutes * factor, km=d.km)
            for d in (heuristic_drive(origin, t) for t in targets)
        ]

    async def drive_geometry(self, a: Point, b: Point) -> list[Point]:
        if self._osrm and self.last_source == "osrm":
            try:
                data = await self._get(
                    f"/route/v1/driving/{a[1]},{a[0]};{b[1]},{b[0]}",
                    {"overview": "simplified", "geometries": "geojson"},
                )
                coords = data["routes"][0]["geometry"]["coordinates"]
                return [(lat, lng) for lng, lat in coords]
            except (httpx.HTTPError, ValueError, KeyError, IndexError) as exc:
                log.warning("OSRM route unavailable: %s", exc)
        return [a, b]
