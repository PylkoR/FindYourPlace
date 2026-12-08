"""Geocoding: offline gazetteer first, OpenStreetMap Nominatim as fallback.

Nominatim's usage policy (max 1 req/s, identifying User-Agent) is respected by caching results
and only calling it on explicit searches, never on every keystroke.
"""

import json
import logging
import unicodedata
from pathlib import Path

import httpx

from app.config import Settings
from app.schemas import GeocodeResult

log = logging.getLogger(__name__)
PLACES_FILE = Path(__file__).resolve().parent.parent / "data" / "places.json"
WARSAW_VIEWBOX = "20.75,52.45,21.35,52.00"  # Warsaw + nearest suburbs


def _norm(text: str) -> str:
    text = text.replace("ł", "l").replace("Ł", "L")
    decomposed = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in decomposed if not unicodedata.combining(c)).strip()


def _short_name(display_name: str) -> str:
    """'10, Marszałkowska, Śródmieście, Warszawa, ...' -> 'Marszałkowska 10, Śródmieście'."""
    parts = [p.strip() for p in display_name.split(",")]
    if len(parts) > 1 and (parts[0].isdigit() or parts[0][:-1].isdigit()):
        parts = [f"{parts[1]} {parts[0]}", *parts[2:]]
    return ", ".join(parts[:3])


class Geocoder:
    def __init__(self, settings: Settings, places_path: Path = PLACES_FILE) -> None:
        self._settings = settings
        places = json.loads(places_path.read_text(encoding="utf-8"))["places"]
        self._places = [
            (p, [_norm(p["name"]), *(_norm(a) for a in p.get("aliases", []))]) for p in places
        ]
        self._cache: dict[str, list[GeocodeResult]] = {}

    def search_offline(self, query: str, limit: int = 5) -> list[GeocodeResult]:
        q = _norm(query)
        if not q:
            return []
        hits = [p for p, keys in self._places if any(q in k or k in q for k in keys)]
        return [
            GeocodeResult(name=p["name"], lat=p["lat"], lng=p["lng"], source="offline")
            for p in hits[:limit]
        ]

    async def search(self, query: str, limit: int = 5, online: bool = True) -> list[GeocodeResult]:
        results = self.search_offline(query, limit)
        if results or not online or self._settings.geocoding_provider != "nominatim":
            return results
        key = _norm(query)
        if key not in self._cache:
            self._cache[key] = await self._nominatim(query, limit)
        return self._cache[key]

    async def _nominatim(self, query: str, limit: int) -> list[GeocodeResult]:
        params = {
            "q": query,
            "format": "jsonv2",
            "limit": limit,
            "countrycodes": "pl",
            "viewbox": WARSAW_VIEWBOX,
            "bounded": 1,
            "accept-language": "pl",
        }
        headers = {"User-Agent": self._settings.http_user_agent}
        try:
            async with httpx.AsyncClient(timeout=self._settings.http_timeout_seconds) as client:
                resp = await client.get(
                    f"{self._settings.nominatim_url}/search", params=params, headers=headers
                )
                resp.raise_for_status()
                data = resp.json()
        except (httpx.HTTPError, ValueError) as exc:
            log.warning("Nominatim unavailable: %s", exc)
            return []
        return [
            GeocodeResult(
                name=_short_name(item.get("display_name", query)),
                lat=float(item["lat"]),
                lng=float(item["lon"]),
                source="nominatim",
            )
            for item in data
        ]
