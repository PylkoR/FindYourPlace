"""API data-transfer objects (JSON is camelCase for the TypeScript client)."""

from datetime import date, datetime, time
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

Status = Literal["available", "filling", "full", "unknown"]
CarParkType = Literal["pr", "city"]


class ApiModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)


class LatLng(ApiModel):
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)


class Occupancy(ApiModel):
    free_spaces: int
    capacity: int
    occupancy: float
    status: Status
    observed_at: datetime
    trend: float | None = Field(None, description="Change of occupancy over the last 30 min")


class CarParkOut(ApiModel):
    id: str
    name: str
    type: CarParkType
    address: str
    lat: float
    lng: float
    capacity: int
    station_name: str | None
    station_mode: str | None
    station_walk_m: int | None
    station_walk_min: int | None
    current: Occupancy | None


class HistoryPoint(ApiModel):
    observed_at: datetime
    free_spaces: int
    occupancy: float


class ForecastPoint(ApiModel):
    time: time
    predicted: float
    typical: float
    free_spaces: int


class ForecastFactor(ApiModel):
    key: str
    label: str
    value: str


class Period(ApiModel):
    start: time
    end: time
    occupancy: float
    free_spaces: int


class ForecastOut(ApiModel):
    car_park_id: str
    date: date
    day_label: str
    window_start: time
    window_end: time
    confidence: float
    samples: int
    points: list[ForecastPoint]
    factors: list[ForecastFactor]
    best_time: Period
    busiest: Period
    window: Period
    demand_reports: int


class DemandIn(ApiModel):
    date: date
    arrival_time: time


class DemandOut(ApiModel):
    car_park_id: str
    date: date
    arrival_time: time
    reports_for_slot: int


class GeocodeResult(ApiModel):
    name: str
    lat: float
    lng: float
    source: Literal["offline", "nominatim"]


class PlaceQuery(ApiModel):
    query: str | None = None
    point: LatLng | None = None


class TripRequest(ApiModel):
    origin: PlaceQuery
    destination: PlaceQuery
    mode: Literal["park_and_ride", "car_only"] = "park_and_ride"
    depart_at: datetime | None = None
    limit: int = Field(3, ge=1, le=10)


class TripLeg(ApiModel):
    kind: Literal["drive", "transit", "walk"]
    minutes: int
    distance_km: float
    label: str
    geometry: list[tuple[float, float]]


class TripOption(ApiModel):
    car_park: CarParkOut
    total_minutes: int
    depart_at: datetime
    arrive_at: datetime
    legs: list[TripLeg]
    expected_free_spaces: int
    expected_status: Status
    score: float
    co2_saved_kg: float


class TripPlan(ApiModel):
    origin: GeocodeResult
    destination: GeocodeResult
    mode: str
    options: list[TripOption]
    routing_source: Literal["osrm", "heuristic"]


class MetaOut(ApiModel):
    data_provider: str
    poll_interval_seconds: int
    last_update: datetime | None
    car_parks: int
    snapshots: int
