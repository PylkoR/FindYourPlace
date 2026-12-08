"""Application configuration, loaded from environment variables / `.env` (prefix ``FYP_``)."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="FYP_", env_file=BASE_DIR / ".env", extra="ignore")

    # Storage
    database_url: str = f"sqlite:///{(BASE_DIR / 'findyourplace.db').as_posix()}"

    # Data source: "simulated" works offline; "warsaw" needs an API key from api.um.warszawa.pl
    data_provider: Literal["simulated", "warsaw"] = "simulated"
    warsaw_api_url: str = "https://api.um.warszawa.pl/api/action/datastore_search"
    warsaw_api_key: str = ""
    warsaw_resource_id: str = ""

    # Collector
    poll_interval_seconds: int = 60
    collector_enabled: bool = True
    seed_history_days: int = 28
    seed_interval_minutes: int = 15

    # Routing / geocoding (both degrade gracefully to offline heuristics)
    routing_provider: Literal["osrm", "heuristic"] = "osrm"
    osrm_url: str = "https://router.project-osrm.org"
    geocoding_provider: Literal["nominatim", "offline"] = "nominatim"
    nominatim_url: str = "https://nominatim.openstreetmap.org"
    http_timeout_seconds: float = 4.0
    http_user_agent: str = "FindYourPlace-prototype/0.1 (student project)"

    # API
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    timezone: str = "Europe/Warsaw"


@lru_cache
def get_settings() -> Settings:
    return Settings()
