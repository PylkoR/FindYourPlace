"""Deterministic occupancy simulator.

Produces realistic daily patterns (commuter plateau for P+R, two peaks for city car parks,
quieter weekends and public holidays) with reproducible noise. Used for offline demos and to
seed history so that charts and forecasts work from the first run.
"""

import hashlib
import math
import random
from datetime import datetime

from app.calendar_pl import day_kind
from app.providers.base import CarParkRef, Reading


def _seed(*parts: object) -> int:
    digest = hashlib.sha256("|".join(map(str, parts)).encode()).digest()
    return int.from_bytes(digest[:8], "big")


def _gauss(x: float, mu: float, sigma: float) -> float:
    return math.exp(-((x - mu) ** 2) / (2 * sigma**2))


def _logistic(x: float) -> float:
    return 1 / (1 + math.exp(-x))


def expected_occupancy(park: CarParkRef, moment: datetime) -> float:
    """Noise-free occupancy (0..1) for a car park at a given local time."""
    rng = random.Random(_seed("profile", park.id))
    peak = rng.uniform(0.84, 1.0)
    shift = rng.uniform(-0.35, 0.35)  # hours
    h = moment.hour + moment.minute / 60 - shift
    kind = day_kind(moment.date())

    if park.type == "pr":
        if kind == "weekday":
            rise = _logistic((h - 7.7) / 0.45)
            fall = _logistic(-(h - 17.3) / 0.75)
            return 0.07 + (peak - 0.07) * rise * fall
        if kind == "saturday":
            return 0.05 + 0.33 * _gauss(h, 13, 3)
        return 0.04 + 0.18 * _gauss(h, 14, 3)

    # city car parks
    if kind == "weekday":
        occ = 0.1 + 0.6 * peak * _gauss(h, 10.8, 1.9) + 0.72 * peak * _gauss(h, 18.3, 2.0)
    else:
        occ = 0.08 + 0.75 * peak * _gauss(h, 15.0, 3.2)
    return min(occ, 0.98)


def simulated_occupancy(park: CarParkRef, moment: datetime) -> float:
    """Expected occupancy plus reproducible day-level and slot-level noise."""
    day_rng = random.Random(_seed("day", park.id, moment.date()))
    slot = moment.replace(second=0, microsecond=0, minute=moment.minute - moment.minute % 5)
    slot_rng = random.Random(_seed("slot", park.id, slot))
    day_factor = day_rng.uniform(-0.06, 0.06)
    noise = slot_rng.gauss(0, 0.018)
    return max(0.0, min(1.0, expected_occupancy(park, moment) + day_factor + noise))


def reading_for(park: CarParkRef, moment: datetime) -> Reading:
    occ = simulated_occupancy(park, moment)
    free = round(park.capacity * (1 - occ))
    return Reading(park.id, max(0, min(park.capacity, free)), park.capacity, moment)


class SimulatedProvider:
    name = "simulated"

    async def fetch(self, car_parks: list[CarParkRef], now: datetime) -> list[Reading]:
        return [reading_for(p, now) for p in car_parks]
