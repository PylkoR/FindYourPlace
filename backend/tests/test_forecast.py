from datetime import date, time

from app.models import CarPark
from app.services.forecast import forecast
from tests.conftest import FIXED_NOW


def test_forecast_shape_and_bounds(session) -> None:
    park = session.get(CarPark, "pr-wilanowska")
    fc = forecast(session, park, date(2026, 12, 9), time(8), time(10), FIXED_NOW)
    assert len(fc.points) == 33  # 06:00..22:00 every 30 min
    assert all(0 <= p.predicted <= 1 for p in fc.points)
    assert 0.4 <= fc.confidence <= 0.97
    # commuter car park: busier at noon than at 6 am
    by_time = {p.time: p.predicted for p in fc.points}
    assert by_time[time(12)] > by_time[time(6)]
    assert fc.busiest.occupancy >= fc.window.occupancy >= fc.best_time.occupancy - 1e-9


def test_driver_reports_raise_the_forecast(session, client) -> None:
    park = session.get(CarPark, "pr-stoklosy")
    day = date(2026, 12, 10)
    before = forecast(session, park, day, time(9), time(10), FIXED_NOW).window.occupancy
    for _ in range(10):
        r = client.post(
            "/api/carparks/pr-stoklosy/demand", json={"date": str(day), "arrivalTime": "09:00"}
        )
        assert r.status_code == 201
    assert r.json()["reportsForSlot"] == 10
    after = forecast(session, park, day, time(9), time(10), FIXED_NOW).window.occupancy
    assert after > before


def test_holiday_is_reported_as_factor(session) -> None:
    park = session.get(CarPark, "pr-mlociny")
    fc = forecast(session, park, date(2026, 12, 25), time(8), time(10), FIXED_NOW)
    holiday = next(f for f in fc.factors if f.key == "holiday")
    assert holiday.value != "None"
    assert fc.day_label == "Typical Sunday"
