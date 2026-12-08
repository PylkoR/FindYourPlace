from datetime import date, datetime

from app.calendar_pl import day_kind
from app.providers.base import CarParkRef
from app.providers.simulated import reading_for, simulated_occupancy

PR = CarParkRef("pr-test", 200, "pr")
CITY = CarParkRef("city-test", 300, "city")


def test_pr_is_full_during_working_hours_and_empty_at_night() -> None:
    tuesday = date(2026, 12, 8)
    noon = simulated_occupancy(PR, datetime.combine(tuesday, datetime.min.time()).replace(hour=12))
    night = simulated_occupancy(PR, datetime.combine(tuesday, datetime.min.time()).replace(hour=3))
    assert noon > 0.7
    assert night < 0.25


def test_simulation_is_deterministic_and_bounded() -> None:
    moment = datetime(2026, 12, 8, 9, 15)
    a, b = reading_for(CITY, moment), reading_for(CITY, moment)
    assert a == b
    assert 0 <= a.free_spaces <= a.capacity


def test_public_holidays_behave_like_sundays() -> None:
    assert day_kind(date(2026, 12, 25)) == "sunday"  # Christmas, a Friday
    assert day_kind(date(2026, 12, 12)) == "saturday"
    assert day_kind(date(2026, 12, 8)) == "weekday"
