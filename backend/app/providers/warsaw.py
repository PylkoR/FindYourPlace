"""Adapter for the City of Warsaw open data platform (api.um.warszawa.pl, CKAN-based).

The exact P+R occupancy resource id and field names have to be confirmed after obtaining an API
key (project step 01 "Data access"). Field names are therefore isolated in ``FIELD_MAP`` so the
adapter can be finished without touching the rest of the system.
"""

from datetime import datetime

import httpx

from app.config import Settings
from app.providers.base import CarParkRef, ProviderError, Reading

# upstream field -> our meaning. TODO(data-audit): verify against the real dataset schema.
FIELD_MAP = {
    "id": "id",
    "free": "wolne_miejsca",
    "capacity": "liczba_miejsc",
}


class WarsawOpenDataProvider:
    name = "warsaw"

    def __init__(self, settings: Settings) -> None:
        if not settings.warsaw_api_key or not settings.warsaw_resource_id:
            raise ProviderError("FYP_WARSAW_API_KEY and FYP_WARSAW_RESOURCE_ID must be set")
        self._settings = settings

    async def fetch(self, car_parks: list[CarParkRef], now: datetime) -> list[Reading]:
        params = {
            "resource_id": self._settings.warsaw_resource_id,
            "apikey": self._settings.warsaw_api_key,
        }
        try:
            async with httpx.AsyncClient(timeout=self._settings.http_timeout_seconds) as client:
                resp = await client.get(self._settings.warsaw_api_url, params=params)
                resp.raise_for_status()
                records = resp.json()["result"]["records"]
        except (httpx.HTTPError, KeyError, ValueError) as exc:
            raise ProviderError(f"Warsaw API request failed: {exc}") from exc

        by_external = {p.external_id: p for p in car_parks if p.external_id}
        readings: list[Reading] = []
        for rec in records:
            park = by_external.get(str(rec.get(FIELD_MAP["id"])))
            if park is None:
                continue
            capacity = int(rec.get(FIELD_MAP["capacity"]) or park.capacity)
            free = int(rec[FIELD_MAP["free"]])
            readings.append(Reading(park.id, max(0, min(free, capacity)), capacity, now))
        return readings
