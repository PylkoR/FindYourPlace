"""Trip planner: "park, then ride".

For every candidate car park the total door-to-door time is
  drive(origin -> car park) + walk to stop + wait + ride + egress walk
or, when the destination is within walking distance, drive + walk. Options are ranked by
total time plus a penalty for car parks expected to be full at arrival.
"""

from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.models import CarPark
from app.schemas import GeocodeResult, TripLeg, TripOption, TripPlan
from app.services import repository
from app.services.forecast import predicted_free_at
from app.services.geo import haversine_km, walk_minutes
from app.services.routing import Router
from app.services.status import classify

TRANSIT = {  # mode: (speed km/h, average wait min)
    "metro": (33.0, 3),
    "rail": (42.0, 8),
    "tram": (17.0, 5),
    "bus": (18.0, 6),
}
TRANSIT_DETOUR = 1.25
EGRESS_WALK_M = 400
MAX_WALK_KM = 1.3
CAR_ONLY_RADIUS_KM = 2.0
CO2_KG_PER_KM = 0.17
PENALTY_MIN = {"available": 0, "filling": 4, "full": 12, "unknown": 6}
LIVE_HORIZON = timedelta(minutes=20)


def _last_mile(park: CarPark, dest: GeocodeResult, walk_only: bool = False) -> list[TripLeg]:
    dist_km = haversine_km(park.lat, park.lng, dest.lat, dest.lng)
    if walk_only or dist_km <= MAX_WALK_KM or not park.station_mode:
        meters = dist_km * 1000 * 1.2
        return [
            TripLeg(
                kind="walk",
                minutes=walk_minutes(meters),
                distance_km=round(meters / 1000, 2),
                label=f"Walk {round(meters / 10) * 10:.0f} m",
                geometry=[(park.lat, park.lng), (dest.lat, dest.lng)],
            )
        ]
    speed, wait = TRANSIT.get(park.station_mode, TRANSIT["bus"])
    ride_km = dist_km * TRANSIT_DETOUR
    ride = ride_km / speed * 60 + wait
    access = walk_minutes(park.station_walk_m or 200)
    egress = walk_minutes(EGRESS_WALK_M)
    return [
        TripLeg(
            kind="walk",
            minutes=access,
            distance_km=round((park.station_walk_m or 200) / 1000, 2),
            label=f"{park.station_walk_m or 200} m walk to {park.station_name}",
            geometry=[],
        ),
        TripLeg(
            kind="transit",
            minutes=round(ride),
            distance_km=round(ride_km, 1),
            label=f"{park.station_mode.capitalize()} from {park.station_name}",
            geometry=[(park.lat, park.lng), (dest.lat, dest.lng)],
        ),
        TripLeg(
            kind="walk",
            minutes=egress,
            distance_km=EGRESS_WALK_M / 1000,
            label="Walk to destination",
            geometry=[],
        ),
    ]


async def plan_trip(
    session: Session,
    router: Router,
    origin: GeocodeResult,
    dest: GeocodeResult,
    mode: str,
    depart_at: datetime,
    now: datetime,
    limit: int = 3,
) -> TripPlan:
    if mode == "car_only":  # park close to the destination and walk
        parks = [
            p
            for p in repository.list_car_parks(session)
            if haversine_km(p.lat, p.lng, dest.lat, dest.lng) <= CAR_ONLY_RADIUS_KM
        ]
    else:  # park and ride: P+R car parks only (the goal is to fill P+R first)
        parks = repository.list_car_parks(session, "pr")
    o, d = (origin.lat, origin.lng), (dest.lat, dest.lng)
    drives = await router.drive_table(o, [*((p.lat, p.lng) for p in parks), d], depart_at)
    direct_km = drives[-1].km

    # rank by pure travel time first, then evaluate availability for the best few
    prelim = []
    for park, drive in zip(parks, drives[:-1], strict=True):
        tail = _last_mile(park, dest, walk_only=mode == "car_only")
        total = drive.minutes + sum(leg.minutes for leg in tail)
        prelim.append((total, park, drive, tail))
    prelim.sort(key=lambda x: x[0])

    latest = repository.latest_snapshots(session)
    options: list[TripOption] = []
    for total, park, drive, tail in prelim[: max(limit * 2, 6)]:
        arrive_park = depart_at + timedelta(minutes=drive.minutes)
        snap = latest.get(park.id)
        if snap and abs(arrive_park - now) <= LIVE_HORIZON:
            free = snap.free_spaces
        else:
            free = predicted_free_at(session, park, arrive_park, now)
        status = classify(free, park.capacity)
        drive_leg = TripLeg(
            kind="drive",
            minutes=round(drive.minutes),
            distance_km=round(drive.km, 1),
            label=f"Drive to {park.name}",
            geometry=[o, (park.lat, park.lng)],
        )
        options.append(
            TripOption(
                car_park=repository.to_out(session, park, snap),
                total_minutes=round(total),
                depart_at=depart_at,
                arrive_at=depart_at + timedelta(minutes=round(total)),
                legs=[drive_leg, *tail],
                expected_free_spaces=free,
                expected_status=status,
                score=round(total + PENALTY_MIN[status], 1),
                co2_saved_kg=round(max(0.0, direct_km - drive.km) * CO2_KG_PER_KM, 2),
            )
        )
    options.sort(key=lambda opt: opt.score)
    options = options[:limit]

    if options:  # real road geometry for the drive leg of the shown options
        for opt in options:
            p = opt.car_park
            opt.legs[0].geometry = await router.drive_geometry(o, (p.lat, p.lng))

    return TripPlan(
        origin=origin,
        destination=dest,
        mode=mode,
        options=options,
        routing_source="osrm" if router.last_source == "osrm" else "heuristic",
    )
