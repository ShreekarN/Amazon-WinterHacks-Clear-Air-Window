from __future__ import annotations

import json
from datetime import timedelta
from typing import Any

from app.clock import now_utc, parse_iso, utc_iso
from app.config import BACKEND_ROOT, REPO_ROOT, get_settings
from app.errors import AppError
from app.providers import demo, open_meteo, openaq
from app.providers.open_meteo import parse_open_meteo_time
from app.repositories.dynamodb import DynamoDBRepository
from app.repositories.sqlite import SQLiteRepository
from app.services.cleaning import dedupe_observations
from app.services.forecast_evaluation import evaluate
from app.services.geography import haversine_km, location_id_from_coords, model_grid_coords

_REPO = None


def namespace() -> str:
    return get_settings().data_mode


def pk(raw: str) -> str:
    return f"{namespace()}#{raw}"


def get_repository():
    global _REPO
    if _REPO is not None:
        return _REPO
    settings = get_settings()
    if settings.storage_backend == "dynamodb":
        _REPO = DynamoDBRepository(settings.dynamodb_table, settings.aws_region)
    else:
        _REPO = SQLiteRepository(settings.sqlite_file)
    return _REPO


def reset_repository() -> None:
    global _REPO
    _REPO = None


def load_presets() -> dict[str, Any]:
    candidates = [
        REPO_ROOT / "config" / "demo_locations.json",
        BACKEND_ROOT / "config" / "demo_locations.json",
    ]
    for path in candidates:
        if path.is_file():
            return json.loads(path.read_text(encoding="utf-8"))
    raise FileNotFoundError(
        "demo_locations.json not found under repo or backend config/"
    )


def retention_epoch(days: int) -> int:
    return int((now_utc() + timedelta(days=days)).timestamp())


def store_station(station: dict[str, Any]) -> None:
    settings = get_settings()
    item = {
        "PK": pk(f"STATION#{station['station_id']}"),
        "SK": "METADATA",
        "expires_at": retention_epoch(settings.observation_retention_days),
        **station,
    }
    get_repository().put_item(item)


def store_latest(observation: dict[str, Any]) -> None:
    settings = get_settings()
    item = {
        "PK": pk(f"STATION#{observation['station_id']}"),
        "SK": f"LATEST#{observation['pollutant']}",
        "expires_at": retention_epoch(settings.observation_retention_days),
        **observation,
    }
    get_repository().put_if_newer(item, "measurement_timestamp")


def store_hourly(observation: dict[str, Any]) -> None:
    settings = get_settings()
    ts = observation["measurement_timestamp"]
    item = {
        "PK": pk(f"SENSOR#{observation['sensor_id']}"),
        "SK": f"OBS#{observation['pollutant']}#{ts}",
        "expires_at": retention_epoch(settings.observation_retention_days),
        **observation,
    }
    get_repository().put_item(item, overwrite=True)


def store_forecast_snapshot(forecast: dict[str, Any]) -> None:
    settings = get_settings()
    item = {
        "PK": pk(f"FORECAST#{forecast['location_id']}#{forecast['pollutant']}"),
        "SK": f"SNAPSHOT#{forecast['retrieved_at']}#{forecast['valid_time']}",
        "expires_at": retention_epoch(settings.forecast_retention_days),
        **forecast,
    }
    get_repository().put_item(item, overwrite=False)


def store_latest_forecast(location_id: str, payload: dict[str, Any]) -> None:
    item = {
        "PK": pk(f"LOCATION#{location_id}"),
        "SK": "FORECAST#LATEST",
        "expires_at": retention_epoch(1),
        "cached_at": utc_iso(now_utc()),
        **payload,
    }
    get_repository().put_item(item)


def discover_stations(latitude: float, longitude: float) -> list[dict[str, Any]]:
    settings = get_settings()
    if settings.data_mode == "demo":
        stations = demo.discover_stations(latitude, longitude, settings.initial_station_radius_meters)
        if not stations:
            stations = demo.discover_stations(latitude, longitude, settings.max_station_radius_meters)
        return stations[: settings.max_stations_per_location + 3]
    stations = openaq.discover_stations(latitude, longitude, settings.initial_station_radius_meters)
    if not stations:
        stations = openaq.discover_stations(latitude, longitude, settings.max_station_radius_meters)
    stations.sort(key=lambda row: haversine_km(latitude, longitude, float(row["latitude"]), float(row["longitude"])))
    return stations[: max(settings.max_stations_per_location, 8)]


def latest_for_station(station_id: str) -> list[dict[str, Any]]:
    settings = get_settings()
    if settings.data_mode == "demo":
        rows = demo.latest_observations(station_id)
    else:
        rows = openaq.latest_observations(station_id)
    for row in rows:
        store_latest(row)
    return rows


def station_with_hourly_history(
    stations: list[dict[str, Any]],
    pollutant: str,
    days: int,
    max_stations: int = 4,
) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
    """Use the nearest station that actually has hourly history.

    Some nearby monitors publish a latest reading but no hourly archive. History
    and forecast checks should skip those instead of returning an empty chart.
    """
    fallback = stations[0] if stations else None
    for station in stations[:max_stations]:
        rows = history_for_station(station, pollutant, days)
        if rows:
            return station, rows
    return fallback, []


def history_for_station(station: dict[str, Any], pollutant: str, days: int) -> list[dict[str, Any]]:
    settings = get_settings()
    end = now_utc()
    start = end - timedelta(days=days)
    sensor_ids = station.get("sensor_ids") or []
    cached: list[dict[str, Any]] = []
    for sensor_id in sensor_ids:
        cached.extend(
            get_repository().query(
                pk(f"SENSOR#{sensor_id}"),
                sk_prefix=f"OBS#{pollutant}#",
                limit=days * 24 + 10,
            )
        )
    if len(cached) >= max(24, days * 8) and settings.data_mode == "live":
        return cached
    if settings.data_mode == "demo":
        rows = demo.hourly_history(str(station["station_id"]), pollutant, start, end)
    else:
        rows = openaq.hourly_history(str(station["station_id"]), pollutant, start, end)
    items = []
    settings = get_settings()
    for row in rows:
        if row.get("latitude") is None:
            row["latitude"] = station["latitude"]
        if row.get("longitude") is None:
            row["longitude"] = station["longitude"]
        items.append(
            {
                "PK": pk(f"SENSOR#{row['sensor_id']}"),
                "SK": f"OBS#{row['pollutant']}#{row['measurement_timestamp']}",
                "expires_at": retention_epoch(settings.observation_retention_days),
                **row,
            }
        )
    if items:
        get_repository().batch_put(items)
    return dedupe_observations(rows)


def _expand_forecast(location_id: str, raw: dict[str, Any]) -> list[dict[str, Any]]:
    retrieved = parse_iso(str(raw["retrieved_at"]))
    records: list[dict[str, Any]] = []
    times = raw["hourly"]["time"]
    pm25 = raw["hourly"]["pm2_5"]
    pm10 = raw["hourly"].get("pm10") or [None] * len(times)
    for idx, stamp in enumerate(times):
        if raw.get("source") == "demo":
            valid = parse_iso(stamp + "Z") if "Z" not in stamp and "+" not in stamp else parse_iso(stamp)
            if valid.tzinfo is None:
                valid = parse_open_meteo_time(stamp)
        else:
            valid = parse_open_meteo_time(stamp) if "T" in str(stamp) else parse_iso(str(stamp))
        lead = (valid - retrieved).total_seconds() / 3600
        for pollutant, series in (("pm25", pm25), ("pm10", pm10)):
            value = series[idx] if idx < len(series) else None
            if value is None:
                continue
            records.append(
                {
                    "forecast_id": f"{location_id}-{pollutant}-{raw['retrieved_at']}-{utc_iso(valid)}",
                    "location_id": location_id,
                    "requested_latitude": raw["requested_latitude"],
                    "requested_longitude": raw["requested_longitude"],
                    "model_latitude": raw["latitude"],
                    "model_longitude": raw["longitude"],
                    "model_domain": raw.get("model_domain") or "cams_global",
                    "pollutant": pollutant,
                    "value_ug_m3": float(value),
                    "valid_time": utc_iso(valid),
                    "retrieved_at": raw["retrieved_at"],
                    "model_initialised_at": raw.get("model_initialised_at"),
                    "lead_hours": round(lead, 2),
                    "source": raw.get("source"),
                    "data_type": "forecast",
                }
            )
    return records


def forecast_for_location(latitude: float, longitude: float, location_id: str | None = None) -> dict[str, Any]:
    settings = get_settings()
    location_id = location_id or location_id_from_coords(latitude, longitude)
    cached = get_repository().get_item(pk(f"LOCATION#{location_id}"), "FORECAST#LATEST")
    if cached:
        cached_at = parse_iso(str(cached.get("cached_at") or cached.get("retrieved_at")))
        age = (now_utc() - cached_at).total_seconds() / 60
        if age <= settings.forecast_cache_minutes and cached.get("records"):
            return cached
    if settings.data_mode == "demo":
        raw = demo.hourly_forecast(latitude, longitude, settings.default_forecast_days)
    else:
        raw = open_meteo.hourly_forecast(latitude, longitude, settings.default_forecast_days)
    records = _expand_forecast(location_id, raw)
    payload = {
        "location_id": location_id,
        "retrieved_at": raw["retrieved_at"],
        "model_latitude": raw["latitude"],
        "model_longitude": raw["longitude"],
        "model_domain": raw.get("model_domain"),
        "source": raw.get("source"),
        "records": records,
        "data_type": "forecast",
    }
    store_latest_forecast(location_id, payload)
    settings = get_settings()
    snapshots = []
    for record in records:
        snapshots.append(
            {
                "PK": pk(f"FORECAST#{record['location_id']}#{record['pollutant']}"),
                "SK": f"SNAPSHOT#{record['retrieved_at']}#{record['valid_time']}",
                "expires_at": retention_epoch(settings.forecast_retention_days),
                **record,
            }
        )
    if snapshots:
        get_repository().batch_put(snapshots)
    return payload


def evaluation_for_station(station: dict[str, Any]) -> dict[str, Any]:
    settings = get_settings()
    station_id = str(station["station_id"])
    if settings.data_mode == "demo":
        fixtures = demo.evaluation_fixtures(station_id)
        history = history_for_station(station, "pm25", 7)
        result = evaluate(
            station_id=station_id,
            pollutant="pm25",
            snapshots=fixtures["snapshots"],
            observations=history,
        )
        result["data_mode"] = "demo"
        result["labelled_demonstration"] = True
        return result
    snapshots = get_repository().query(
        pk(f"FORECAST#{station_id}#pm25"),
        sk_prefix="SNAPSHOT#",
        limit=2000,
    )
    if not snapshots:
        snapshots = get_repository().query(
            pk(f"FORECAST#{location_id_from_coords(float(station['latitude']), float(station['longitude']))}#pm25"),
            sk_prefix="SNAPSHOT#",
            limit=2000,
        )
    history = history_for_station(station, "pm25", 14)
    result = evaluate(
        station_id=station_id,
        pollutant="pm25",
        snapshots=snapshots,
        observations=history,
    )
    result["data_mode"] = "live"
    result["labelled_demonstration"] = False
    get_repository().put_item(
        {
            "PK": pk(f"STATION#{station_id}"),
            "SK": f"EVALUATION#pm25#overall#{now_utc().date().isoformat()}",
            "expires_at": retention_epoch(settings.evaluation_retention_days),
            **{k: v for k, v in result.items() if k != "matched_pairs"},
        }
    )
    return result


def nearby_payload(latitude: float, longitude: float) -> dict[str, Any]:
    stations = discover_stations(latitude, longitude)
    enriched = []
    observations = {}
    for station in stations:
        store_station(station)
        try:
            latest = latest_for_station(str(station["station_id"]))
        except AppError:
            latest = []
        observations[str(station["station_id"])] = latest
        pm25 = next((row for row in latest if row["pollutant"] == "pm25"), None)
        distance = haversine_km(latitude, longitude, float(station["latitude"]), float(station["longitude"]))
        enriched.append(
            {
                **station,
                "distance_km": round(distance, 3),
                "latest_pm25": None if not pm25 else pm25["value_ug_m3"],
                "measurement_timestamp": None if not pm25 else pm25["measurement_timestamp"],
                "source": station.get("source"),
            }
        )
    return {"stations": enriched, "observations": observations}


def cache_fresh(cached_at: str | None, minutes: int) -> bool:
    if not cached_at:
        return False
    age = (now_utc() - parse_iso(cached_at)).total_seconds() / 60
    return age <= minutes


def model_cell(latitude: float, longitude: float) -> tuple[float, float]:
    return model_grid_coords(latitude, longitude, get_settings().cams_resolution_degrees)
