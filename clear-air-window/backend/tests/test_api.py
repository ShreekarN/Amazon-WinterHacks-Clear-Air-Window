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
