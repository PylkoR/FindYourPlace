def test_health_and_meta(client) -> None:
    assert client.get("/api/health").json() == {"status": "ok"}
    meta = client.get("/api/meta").json()
    assert meta["dataProvider"] == "simulated"
    assert meta["carParks"] == 16
    assert meta["snapshots"] > 0


def test_list_car_parks_with_live_status(client) -> None:
    parks = client.get("/api/carparks").json()
    assert len(parks) == 16
    for p in parks:
        assert p["current"]["status"] in {"available", "filling", "full"}
        assert 0 <= p["current"]["freeSpaces"] <= p["capacity"]
    pr_only = client.get("/api/carparks", params={"type": "pr"}).json()
    assert pr_only and all(p["type"] == "pr" for p in pr_only)


def test_unknown_car_park_returns_404(client) -> None:
    assert client.get("/api/carparks/nope").status_code == 404
    assert client.get("/api/carparks/nope/forecast").status_code == 404


def test_history_and_forecast_endpoints(client) -> None:
    hist = client.get("/api/carparks/pr-marymont/history", params={"hours": 6}).json()
    assert len(hist) >= 10
    fc = client.get(
        "/api/carparks/pr-marymont/forecast",
        params={"date": "2026-12-08", "start": "08:00", "end": "10:00"},
    ).json()
    assert fc["dayLabel"] == "Typical weekday"
    assert {"bestTime", "busiest", "window", "factors"} <= fc.keys()


def test_offline_geocoding(client) -> None:
    hits = client.get("/api/geocode", params={"q": "plac defilad", "online": False}).json()
    assert hits[0]["name"].startswith("Plac Defilad")


def test_park_and_ride_trip_plan(client) -> None:
    body = {"origin": {"query": "Ursynow"}, "destination": {"query": "Plac Defilad"}}
    plan = client.post("/api/trips/plan", json=body).json()
    options = plan["options"]
    assert plan["routingSource"] == "heuristic"
    assert 1 <= len(options) <= 3
    assert all(o["carPark"]["type"] == "pr" for o in options)
    assert [o["score"] for o in options] == sorted(o["score"] for o in options)
    first = options[0]
    assert first["legs"][0]["kind"] == "drive"
    legs_total = sum(leg["minutes"] for leg in first["legs"])
    assert abs(first["totalMinutes"] - legs_total) <= len(first["legs"])  # rounding per leg


def test_car_only_trip_uses_parks_near_destination(client) -> None:
    body = {
        "origin": {"point": {"lat": 52.29, "lng": 20.93}},
        "destination": {"query": "Politechnika"},
        "mode": "car_only",
    }
    options = client.post("/api/trips/plan", json=body).json()["options"]
    assert options
    assert all(o["legs"][-1]["kind"] == "walk" for o in options)


def test_unknown_destination_is_422(client) -> None:
    body = {"origin": {"query": "Ursynow"}, "destination": {"query": "zzzz-nowhere"}}
    assert client.post("/api/trips/plan", json=body).status_code == 422
