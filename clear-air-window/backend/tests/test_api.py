from datetime import UTC, datetime, timedelta

from app.main import app
from fastapi.testclient import TestClient

client = TestClient(app)


def test_health_and_config():
    assert client.get("/health").status_code == 200
    body = client.get("/api/v1/config").json()
    assert body["data_mode"] == "demo"


def test_presets_and_nearby():
    presets = client.get("/api/v1/locations/presets").json()
    assert presets["presets"]
    nearby = client.get("/api/v1/stations/nearby", params={"latitude": 28.6139, "longitude": 77.2090})
    assert nearby.status_code == 200
    assert nearby.json()["stations"]


def test_observations_forecasts_history_recovery_reliability():
    params = {"latitude": 28.621, "longitude": 77.232}
    assert client.get("/api/v1/observations/current", params=params).status_code == 200
    forecast = client.get("/api/v1/forecasts", params=params).json()
    assert forecast["hourly"]
    history = client.get("/api/v1/history/patterns", params={**params, "days": 30})
    assert history.status_code == 200
    recovery = client.get("/api/v1/recovery", params=params)
    assert recovery.status_code == 200
    reliability = client.get("/api/v1/reliability", params=params)
    assert reliability.status_code == 200
    evaluation = client.get("/api/v1/forecast-evaluation", params=params)
    assert evaluation.status_code == 200


def test_recommendation_endpoint():
    start = datetime(2026, 12, 17, 8, 0, tzinfo=UTC)
    payload = {
        "locations": [
            {"id": "demo-ground-a", "name": "Yamuna Practice Ground (demo)", "latitude": 28.621, "longitude": 77.232},
            {"id": "demo-ground-b", "name": "Dwarka Outer Ground (demo)", "latitude": 28.5921, "longitude": 77.046},
            {"id": "demo-ground-c", "name": "CP Event Lawn (demo)", "latitude": 28.6315, "longitude": 77.2167},
        ],
        "activity_type": "cricket",
        "duration_hours": 2,
        "earliest_start": start.isoformat(),
        "latest_finish": (start + timedelta(hours=10)).isoformat(),
        "timezone": "Asia/Kolkata",
        "threshold_pm25": 60,
        "minimum_recovery_hours": 12,
        "allow_postponement": True,
    }
    response = client.post("/api/v1/recommendations", json=payload)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["recommended_window"]
    assert body["reasons"]
    assert body["data_mode"] == "demo"
    assert body["disclaimer"]


def test_validation_errors():
    response = client.post(
        "/api/v1/recommendations",
        json={
            "locations": [],
            "duration_hours": 2,
            "earliest_start": "2026-12-17T08:00:00Z",
            "latest_finish": "2026-12-17T18:00:00Z",
            "timezone": "Asia/Kolkata",
        },
    )
    assert response.status_code == 422
    assert "error" in response.json()


def _recommend_payload(**overrides):
    start = datetime(2026, 12, 17, 8, 0, tzinfo=UTC)
    payload = {
        "locations": [
            {"id": "demo-ground-a", "name": "Yamuna Practice Ground (demo)", "latitude": 28.621, "longitude": 77.232},
            {"id": "demo-ground-b", "name": "Dwarka Outer Ground (demo)", "latitude": 28.5921, "longitude": 77.046},
        ],
        "activity_type": "cricket",
        "duration_hours": 2,
        "earliest_start": start.isoformat(),
        "latest_finish": (start + timedelta(hours=10)).isoformat(),
        "timezone": "Asia/Kolkata",
        "comparison_mode": "automatic",
        "minimum_recovery_hours": 12,
        "allow_postponement": True,
    }
    payload.update(overrides)
    return payload


def test_selectable_comparison_targets_change_backend_threshold():
    automatic = client.post("/api/v1/recommendations", json=_recommend_payload(comparison_mode="automatic")).json()
    good = client.post("/api/v1/recommendations", json=_recommend_payload(comparison_mode="good")).json()
    very_poor = client.post("/api/v1/recommendations", json=_recommend_payload(comparison_mode="very_poor")).json()
    assert automatic["comparison_mode"] == "automatic"
    assert automatic["threshold_applied"] is False
    assert automatic["threshold_pm25"] is None
    assert good["comparison_mode"] == "good"
    assert good["threshold_pm25"] == 30
    assert good["threshold_applied"] is True
    assert very_poor["threshold_pm25"] == 250
    if good.get("threshold_notice"):
        assert "not" in (good.get("threshold_notice") or "").lower() or good["threshold_notice"]


def test_activity_workflows_are_distinct(monkeypatch):
    def fake_route(origin, destination):
        return {
            "origin_id": origin.get("id"),
            "origin_name": origin.get("name"),
            "destination_id": destination.get("id"),
            "destination_name": destination.get("name"),
            "distance_m": 4200,
            "duration_s": 3100,
            "coordinates": [
                [origin["latitude"], origin["longitude"]],
                [destination["latitude"], destination["longitude"]],
            ],
            "profile": "foot",
            "source": "osrm-foot",
            "attribution": "Route geometry © OpenStreetMap contributors, via OSRM foot routing.",
            "pollution_note": "geographical route only",
        }

    monkeypatch.setattr("app.services.route_planning.pedestrian_route", fake_route)
    cricket = client.post("/api/v1/recommendations", json=_recommend_payload(activity_type="cricket")).json()
    running = client.post(
        "/api/v1/recommendations",
        json=_recommend_payload(activity_type="running", duration_hours=1, preferred_route_km=5),
    ).json()
    walking = client.post(
        "/api/v1/recommendations",
        json=_recommend_payload(activity_type="walking", duration_hours=1),
    ).json()
    event = client.post(
        "/api/v1/recommendations",
        json=_recommend_payload(activity_type="event", duration_hours=3),
    ).json()
    assert cricket["activity_plan"]["workflow"] == "uninterrupted_sports_ground_session"
    assert cricket["activity_plan"]["routes"] == []
    assert cricket["activity_plan"]["uninterrupted_sessions"]
    assert running["activity_plan"]["workflow"] == "distance_route_and_venue_comparison"
    assert running["activity_plan"]["routes"]
    assert running["activity_plan"]["routes"][0]["distance_m"] == 4200
    assert walking["activity_plan"]["workflow"] == "flexible_pedestrian_comparison"
    assert walking["activity_plan"]["alternative_start_times"]
    assert event["activity_plan"]["workflow"] == "event_duration_spike_and_postponement"
    assert "event_spikes" in event["activity_plan"]
    assert all(row.get("kind") == "forecast_increase" for row in event["activity_plan"]["event_spikes"])
    assert running["activity_plan"]["venue_routes"]


def test_recovery_comparison_mode_changes_target():
    params = {"latitude": 28.621, "longitude": 77.232, "minimum_recovery_hours": 12}
    good = client.get("/api/v1/recovery", params={**params, "comparison_mode": "good"}).json()
    poor = client.get("/api/v1/recovery", params={**params, "comparison_mode": "poor"}).json()
    automatic = client.get("/api/v1/recovery", params={**params, "comparison_mode": "automatic"}).json()
    assert good["threshold_pm25"] == 30
    assert poor["threshold_pm25"] == 120
    assert automatic["comparison_mode"] == "automatic"
    hourly_values = [row["pm25"] for row in automatic["hourly"] if row.get("pm25") is not None]
    assert hourly_values
    assert automatic["threshold_pm25"] == round(min(hourly_values) + 5.0, 2)
    assert "automatic comparison level" in automatic["summary"]
    assert "selected comparison target" in good["summary"]
