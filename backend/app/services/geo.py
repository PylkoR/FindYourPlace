"""Small geodesic helpers."""

import math

EARTH_RADIUS_KM = 6371.0088
WALK_KMH = 4.8


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(a))


def walk_minutes(meters: float) -> int:
    return max(1, round(meters / 1000 / WALK_KMH * 60))
