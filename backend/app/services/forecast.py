"""Occupancy forecast.

Model (transparent and explainable, suitable for a prototype):
1. *Seasonal profile* - recency-weighted mean occupancy for the same day type
   (weekday / Saturday / Sunday-or-holiday) and 30-minute slot, built from stored sensor history.
2. *Live correction* - for today, the current deviation from the profile decays over ~90 min.
3. *User demand* - drivers' "I will park here" reports add expected cars to later slots.
"""

import math
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.calendar_pl import day_kind, holiday_name
from app.models import CarPark, DemandReport, OccupancySnapshot
from app.schemas import ForecastFactor, ForecastOut, ForecastPoint, Period

SLOT_MINUTES = 30
DAY_START, DAY_END = time(6, 0), time(22, 0)
RECENCY_DECAY_PER_WEEK = 0.85
LIVE_DECAY_MINUTES = 90
STAY_HOURS = {"pr": 9, "city": 2}

_KIND_LABEL = {
    "weekday": "Typical weekday",
    "saturday": "Typical Saturday",
    "sunday": "Typical Sunday",
}


def _slot_of(t: time) -> int:
    return (t.hour * 60 + t.minute) // SLOT_MINUTES


def _slot_time(slot: int) -> time:
    minutes = slot * SLOT_MINUTES
    return time(minutes // 60 % 24, minutes % 60)


@dataclass
class Profile:
    mean: dict[int, float]
    std: dict[int, float]
    samples: int
    history_days: int


def build_profile(session: Session, car_park_id: str, kind: str, now: datetime) -> Profile:
    stmt = select(
        OccupancySnapshot.observed_at, OccupancySnapshot.free_spaces, OccupancySnapshot.capacity
    ).where(OccupancySnapshot.car_park_id == car_park_id)
    acc: dict[int, list[tuple[float, float]]] = defaultdict(list)  # slot -> (value, weight)
    kinds: dict[date, str] = {}
    samples = 0
    oldest: datetime | None = None
    for observed_at, free, capacity in session.execute(stmt):
        d = observed_at.date()
        if kinds.setdefault(d, day_kind(d)) != kind or not capacity:
            continue
        weeks_ago = max(0.0, (now - observed_at).days / 7)
        acc[_slot_of(observed_at.time())].append(
            (1 - free / capacity, RECENCY_DECAY_PER_WEEK**weeks_ago)
        )
        samples += 1
        oldest = observed_at if oldest is None or observed_at < oldest else oldest

    mean, std = {}, {}
    for slot, values in acc.items():
        wsum = sum(w for _, w in values)
        m = sum(v * w for v, w in values) / wsum
        mean[slot] = m
        std[slot] = math.sqrt(sum(w * (v - m) ** 2 for v, w in values) / wsum)
    return Profile(mean, std, samples, (now - oldest).days if oldest else 0)


def _demand_by_slot(session: Session, park: CarPark, day: date) -> tuple[dict[int, int], int]:
    reports = session.scalars(
        select(DemandReport)
        .where(DemandReport.car_park_id == park.id)
        .where(DemandReport.arrival_date == day)
    ).all()
    stay_slots = STAY_HOURS.get(park.type, 2) * 60 // SLOT_MINUTES
    extra: dict[int, int] = defaultdict(int)
    for r in reports:
        start = _slot_of(r.arrival_time)
        for s in range(start, start + stay_slots):
            extra[s] += 1
    return extra, len(reports)


def _best_period(
    points: list[ForecastPoint], width: int, pick_max: bool, within: tuple[int, int] | None = None
) -> Period:
    lo, hi = within or (0, len(points))
    lo, hi = max(0, lo), min(len(points), hi)
    best_i, best_v = lo, None
    for i in range(lo, max(lo + 1, hi - width + 1)):
        chunk = points[i : i + width]
        v = sum(p.predicted for p in chunk) / len(chunk)
        if best_v is None or (v > best_v if pick_max else v < best_v):
            best_i, best_v = i, v
    chunk = points[best_i : best_i + width]
    end_slot = _slot_of(chunk[-1].time) + 1
    return Period(
        start=chunk[0].time,
        end=_slot_time(end_slot),
        occupancy=round(best_v or 0.0, 3),
        free_spaces=min(p.free_spaces for p in chunk),
    )


def forecast(
    session: Session,
    park: CarPark,
    day: date,
    window_start: time,
    window_end: time,
    now: datetime,
) -> ForecastOut:
    kind = day_kind(day)
    profile = build_profile(session, park.id, kind, now)
    demand, demand_count = _demand_by_slot(session, park, day)

    # live correction (only meaningful for today)
    live_dev, live_slot = 0.0, None
    if day == now.date():
        last = session.scalars(
            select(OccupancySnapshot)
            .where(OccupancySnapshot.car_park_id == park.id)
            .order_by(OccupancySnapshot.observed_at.desc())
            .limit(1)
        ).first()
        if last and (now - last.observed_at) < timedelta(hours=1):
            live_slot = _slot_of(last.observed_at.time())
            live_dev = last.occupancy - profile.mean.get(live_slot, last.occupancy)

    points: list[ForecastPoint] = []
    for slot in range(_slot_of(DAY_START), _slot_of(DAY_END) + 1):
        typical = profile.mean.get(slot, 0.0)
        predicted = typical + demand.get(slot, 0) / park.capacity
        if live_slot is not None and slot >= live_slot:
            minutes_ahead = (slot - live_slot) * SLOT_MINUTES
            predicted += live_dev * math.exp(-minutes_ahead / LIVE_DECAY_MINUTES)
        predicted = max(0.0, min(1.0, predicted))
        points.append(
            ForecastPoint(
                time=_slot_time(slot),
                predicted=round(predicted, 3),
                typical=round(typical, 3),
                free_spaces=round(park.capacity * (1 - predicted)),
            )
        )

    first = _slot_of(DAY_START)
    w_lo, w_hi = _slot_of(window_start) - first, _slot_of(window_end) - first
    w_hi = max(w_hi, w_lo + 1)
    window_pts = points[max(0, w_lo) : max(1, w_hi)] or points[:1]
    window_occ = sum(p.predicted for p in window_pts) / len(window_pts)

    spread = [profile.std[s] for s in profile.std] or [0.25]
    data_factor = min(1.0, profile.samples / 400)
    confidence = round(max(0.4, min(0.97, (1 - 2 * sum(spread) / len(spread)) * data_factor)), 2)

    weeks = max(1, round(profile.history_days / 7)) if profile.history_days else 0
    hol = holiday_name(day)
    factors = [
        ForecastFactor(key="history", label="Sensor history", value=f"~{weeks} weeks"),
        ForecastFactor(key="holiday", label="Public holidays", value=hol or "None"),
        ForecastFactor(
            key="live",
            label="Live correction",
            value=f"{live_dev * 100:+.0f} pp vs typical" if live_slot is not None else "n/a",
        ),
        ForecastFactor(key="demand", label="Driver reports", value=str(demand_count)),
        ForecastFactor(key="weather", label="Weather", value="Not connected (prototype)"),
    ]

    return ForecastOut(
        car_park_id=park.id,
        date=day,
        day_label=_KIND_LABEL[kind],
        window_start=window_start,
        window_end=window_end,
        confidence=confidence,
        samples=profile.samples,
        points=points,
        factors=factors,
        best_time=_best_period(points, 2, pick_max=False, within=(w_lo - 4, w_hi + 4)),
        busiest=_best_period(points, 2, pick_max=True),
        window=Period(
            start=window_start,
            end=window_end,
            occupancy=round(window_occ, 3),
            free_spaces=min(p.free_spaces for p in window_pts),
        ),
        demand_reports=demand_count,
    )


def predicted_free_at(session: Session, park: CarPark, moment: datetime, now: datetime) -> int:
    """Expected free spaces at an arbitrary moment (used by the trip planner)."""
    fc = forecast(session, park, moment.date(), moment.time(), moment.time(), now)
    slot = _slot_of(moment.time()) - _slot_of(DAY_START)
    slot = min(max(slot, 0), len(fc.points) - 1)
    return fc.points[slot].free_spaces


def count_demand(session: Session, car_park_id: str, day: date, at: time) -> int:
    lo = _slot_time(_slot_of(at))
    hi = _slot_time(_slot_of(at) + 1)
    stmt = (
        select(func.count(DemandReport.id))
        .where(DemandReport.car_park_id == car_park_id)
        .where(DemandReport.arrival_date == day)
        .where(DemandReport.arrival_time >= lo)
    )
    if hi > lo:
        stmt = stmt.where(DemandReport.arrival_time < hi)
    return session.scalar(stmt) or 0
