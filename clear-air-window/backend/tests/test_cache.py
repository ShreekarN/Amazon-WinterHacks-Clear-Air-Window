from app.data_access import history_for_station, latest_for_station
from app.providers import demo


def test_latest_observations_are_reused_within_cache_window(monkeypatch):
    calls = {"n": 0}
    original = demo.latest_observations

    def wrapped(station_id: str):
        calls["n"] += 1
        return original(station_id)

    monkeypatch.setattr("app.data_access.demo.latest_observations", wrapped)
    first = latest_for_station("demo-st-ito")
    second = latest_for_station("demo-st-ito")
    assert first
    assert second
    assert calls["n"] == 1


def test_history_is_reused_within_cache_window(monkeypatch):
    calls = {"n": 0}
    original = demo.hourly_history

    def wrapped(station_id, pollutant, start, end):
        calls["n"] += 1
        return original(station_id, pollutant, start, end)

    monkeypatch.setattr("app.data_access.demo.hourly_history", wrapped)
    station = {
        "station_id": "demo-st-ito",
        "latitude": 28.6289,
        "longitude": 77.2410,
        "sensor_ids": ["demo-sensor-ito-pm25", "demo-sensor-ito-pm10"],
    }
    first = history_for_station(station, "pm25", 7)
    second = history_for_station(station, "pm25", 7)
    assert first
    assert len(second) == len(first)
    assert calls["n"] == 1
