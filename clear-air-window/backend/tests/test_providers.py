import httpx
import respx
from app.config import reset_settings_cache
from app.main import app
from app.providers import open_meteo, openaq
from fastapi.testclient import TestClient


@respx.mock
def test_open_meteo_parser(monkeypatch):
    monkeypatch.setenv("DATA_MODE", "live")
    reset_settings_cache()
    respx.get("https://air-quality-api.open-meteo.com/v1/air-quality").mock(
        return_value=httpx.Response(
            200,
            json={
                "latitude": 28.6,
                "longitude": 77.2,
                "hourly_units": {"pm2_5": "μg/m³", "pm10": "μg/m³"},
                "hourly": {
                    "time": ["2026-12-17T08:00", "2026-12-17T09:00"],
                    "pm2_5": [80.0, None],
                    "pm10": [120.0, 110.0],
                },
            },
        )
    )
    payload = open_meteo.hourly_forecast(28.6139, 77.2090, 5)
    assert payload["hourly"]["pm2_5"][0] == 80.0
    assert payload["hourly"]["pm2_5"][1] is None
    assert payload["model_initialised_at"] is None


@respx.mock
def test_openaq_auth_and_timeout(monkeypatch):
    monkeypatch.setenv("DATA_MODE", "live")
    monkeypatch.setenv("OPENAQ_API_KEY", "test-key")
    reset_settings_cache()
    respx.get("https://api.openaq.org/v3/locations").mock(return_value=httpx.Response(401, json={"error": "no"}))
    try:
        openaq.discover_stations(28.61, 77.21, 10000)
        raised = False
    except Exception as exc:
        raised = True
        assert "credentials" in str(exc).lower() or getattr(exc, "code", "") == "SOURCE_UNAUTHORIZED"
    assert raised


@respx.mock
def test_rate_limit(monkeypatch):
    monkeypatch.setenv("OPENAQ_API_KEY", "test-key")
    reset_settings_cache()
    respx.get("https://api.openaq.org/v3/locations").mock(return_value=httpx.Response(429, json={}))
    try:
        openaq.discover_stations(28.61, 77.21, 10000)
        ok = False
    except Exception as exc:
        ok = getattr(exc, "code", "") == "SOURCE_RATE_LIMITED"
    assert ok


def test_demo_mode_does_not_need_keys():
    client = TestClient(app)
    assert client.get("/health").json()["data_mode"] == "demo"


def _station(station_id: int, lat: float, lon: float) -> dict:
    return {
        "id": station_id,
        "name": f"Station {station_id}",
        "coordinates": {"latitude": lat, "longitude": lon},
        "sensors": [{"id": station_id + 100, "parameter": {"name": "pm25", "units": "µg/m³"}}],
    }


@respx.mock
def test_openaq_pagination_and_parser(monkeypatch):
    monkeypatch.setenv("DATA_MODE", "live")
    monkeypatch.setenv("OPENAQ_API_KEY", "test-key")
    reset_settings_cache()
    page_one = [_station(i, 28.61, 77.21) for i in range(1, 101)]
    respx.get("https://api.openaq.org/v3/locations").mock(
        side_effect=[
            httpx.Response(200, json={"meta": {"found": 101, "page": 1, "limit": 100}, "results": page_one}),
            httpx.Response(
                200, json={"meta": {"found": 101, "page": 2, "limit": 100}, "results": [_station(101, 28.62, 77.22)]}
            ),
        ]
    )
    stations = openaq.discover_stations(28.61, 77.21, 10000)
    assert len(stations) == 101
    assert {row["station_id"] for row in stations} >= {"1", "101"}


@respx.mock
def test_open_meteo_timeout(monkeypatch):
    monkeypatch.setenv("HTTP_MAX_RETRIES", "0")
    reset_settings_cache()
    respx.get("https://air-quality-api.open-meteo.com/v1/air-quality").mock(side_effect=httpx.TimeoutException("slow"))
    try:
        open_meteo.hourly_forecast(28.61, 77.21, 1)
        raised = False
    except Exception as exc:
        raised = True
        assert getattr(exc, "code", "") == "SOURCE_TIMEOUT"
    assert raised


@respx.mock
def test_provider_outage(monkeypatch):
    monkeypatch.setenv("HTTP_MAX_RETRIES", "0")
    reset_settings_cache()
    respx.get("https://air-quality-api.open-meteo.com/v1/air-quality").mock(return_value=httpx.Response(503, json={}))
    try:
        open_meteo.hourly_forecast(28.61, 77.21, 1)
        raised = False
    except Exception as exc:
        raised = True
        assert getattr(exc, "code", "") == "SOURCE_UNAVAILABLE"
    assert raised
