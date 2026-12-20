from __future__ import annotations

import math
from datetime import datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from app.clock import hour_floor, now_utc, utc_iso
from app.config import get_settings
from app.services.geography import haversine_km, model_grid_coords

IST = ZoneInfo("Asia/Kolkata")

DEMO_STATIONS: list[dict[str, Any]] = [
    {
        "station_id": "demo-st-ito",
        "name": "Demo ITO Monitor",
        "latitude": 28.6289,
        "longitude": 77.2410,
        "provider": "Clear Air Window demonstration fixtures",
        "timezone": "Asia/Kolkata",
        "fresh_minutes": 28,
        "pm25": 94.0,
        "pm10": 151.0,
        "sensor_ids": ["demo-sensor-ito-pm25", "demo-sensor-ito-pm10"],
        "available_pollutants": ["pm25", "pm10"],
        "history_offset": 0.0,
    },
    {
        "station_id": "demo-st-ito-east",
        "name": "Demo ITO East Monitor",
        "latitude": 28.6312,
        "longitude": 77.2485,
        "provider": "Clear Air Window demonstration fixtures",
        "timezone": "Asia/Kolkata",
        "fresh_minutes": 35,
        "pm25": 142.0,
        "pm10": 188.0,
        "sensor_ids": ["demo-sensor-ito-east-pm25"],
        "available_pollutants": ["pm25"],
        "history_offset": 8.0,
    },
    {
        "station_id": "demo-st-anand",
        "name": "Demo Anand Vihar Monitor",
        "latitude": 28.6468,
        "longitude": 77.3160,
        "provider": "Clear Air Window demonstration fixtures",
        "timezone": "Asia/Kolkata",
        "fresh_minutes": 42,
        "pm25": 121.0,
        "pm10": 176.0,
        "sensor_ids": ["demo-sensor-anand-pm25", "demo-sensor-anand-pm10"],
        "available_pollutants": ["pm25", "pm10"],
        "history_offset": 12.0,
    },
    {
        "station_id": "demo-st-north",
        "name": "Demo North Campus Monitor",
        "latitude": 28.6894,
        "longitude": 77.2105,
        "provider": "Clear Air Window demonstration fixtures",
        "timezone": "Asia/Kolkata",
        "fresh_minutes": 210,
        "pm25": 108.0,
        "pm10": 160.0,
        "sensor_ids": ["demo-sensor-north-pm25"],
        "available_pollutants": ["pm25"],
        "history_offset": 6.0,
    },
    {
        "station_id": "demo-st-gurugram",
        "name": "Demo Gurugram Sector Monitor",
        "latitude": 28.4599,
        "longitude": 77.0725,
        "provider": "Clear Air Window demonstration fixtures",
        "timezone": "Asia/Kolkata",
        "fresh_minutes": 50,
        "pm25": 86.0,
        "pm10": 140.0,
        "sensor_ids": ["demo-sensor-gurgaon-pm25"],
        "available_pollutants": ["pm25", "pm10"],
        "history_offset": -6.0,
    },
    {
        "station_id": "demo-st-noida",
        "name": "Demo Noida Sector Monitor",
        "latitude": 28.5358,
        "longitude": 77.3912,
        "provider": "Clear Air Window demonstration fixtures",
        "timezone": "Asia/Kolkata",
        "fresh_minutes": 55,
        "pm25": 99.0,
        "pm10": 155.0,
        "sensor_ids": ["demo-sensor-noida-pm25"],
        "available_pollutants": ["pm25"],
        "history_offset": 3.0,
    },
    {
        "station_id": "demo-st-dwarka-stale",
        "name": "Demo Dwarka Distant Monitor",
        "latitude": 28.6800,
        "longitude": 77.1400,
        "provider": "Clear Air Window demonstration fixtures",
        "timezone": "Asia/Kolkata",
        "fresh_minutes": 430,
        "pm25": 77.0,
        "pm10": 130.0,
        "sensor_ids": ["demo-sensor-dwarka-pm25"],
        "available_pollutants": ["pm25"],
        "history_offset": -10.0,
    },
]


def _station(station_id: str) -> dict[str, Any]:
    for station in DEMO_STATIONS:
        if station["station_id"] == station_id:
            return station
    raise KeyError(station_id)


def _hour_pattern(local_hour: int, weekday: int, offset: float) -> float:
    morning = 28 * math.exp(-((local_hour - 8) ** 2) / 10)
    evening = 34 * math.exp(-((local_hour - 21) ** 2) / 12)
    afternoon_dip = -18 * math.exp(-((local_hour - 15) ** 2) / 8)
    weekend = -7 if weekday >= 5 else 0
    base = 78 + morning + evening + afternoon_dip + weekend + offset
    return round(max(18.0, base), 1)


def _forecast_pm25(model_lat: float, model_lon: float, valid: datetime, retrieved: datetime) -> float:
    local = valid.astimezone(IST)
    hours_ahead = max(0.0, (valid - retrieved).total_seconds() / 3600)
    pattern = _hour_pattern(local.hour, local.weekday(), (model_lat - 28.6) * 8 + (model_lon - 77.2) * 6)
    # Temporary improvement, later spike, then a sustained lower-pollution stretch.
    if 2 <= hours_ahead <= 5:
        pattern = min(pattern, 48.0)
    if 6 <= hours_ahead <= 11:
        pattern = max(pattern + 18, 86.0)
    if 30 <= hours_ahead <= 47:
        pattern = min(pattern, 44.0)
    if hours_ahead > 70:
        pattern -= 8
    return round(max(16.0, pattern), 1)


def discover_stations(latitude: float, longitude: float, radius_meters: int) -> list[dict[str, Any]]:
    now = now_utc()
    found: list[dict[str, Any]] = []
    for station in DEMO_STATIONS:
        distance_m = haversine_km(latitude, longitude, station["latitude"], station["longitude"]) * 1000
        if distance_m <= radius_meters:
            item = dict(station)
            item["source"] = "demo"
            item["last_checked_at"] = utc_iso(now)
            item["distance_km"] = round(distance_m / 1000, 3)
            found.append(item)
    found.sort(key=lambda row: row["distance_km"])
    return found


def latest_observations(station_id: str) -> list[dict[str, Any]]:
    station = _station(station_id)
    now = now_utc()
    measured = now - timedelta(minutes=int(station["fresh_minutes"]))
    ingested = now
    records = []
    for pollutant, value in (("pm25", station["pm25"]), ("pm10", station.get("pm10"))):
        if value is None:
            continue
        if pollutant == "pm10" and "pm10" not in station["available_pollutants"]:
            continue
        sensor = station["sensor_ids"][0] if pollutant == "pm25" else station["sensor_ids"][-1]
        records.append(
            {
                "station_id": station_id,
                "sensor_id": sensor,
                "pollutant": pollutant,
                "value_ug_m3": float(value),
                "measurement_start": utc_iso(measured.replace(minute=0, second=0, microsecond=0)),
                "measurement_end": utc_iso(measured),
                "measurement_timestamp": utc_iso(measured),
                "ingested_at": utc_iso(ingested),
                "latitude": station["latitude"],
                "longitude": station["longitude"],
                "source": "demo",
                "quality_flags": ["demonstration"],
                "data_type": "observation",
                "station_name": station["name"],
            }
        )
    return records


def hourly_history(
    station_id: str,
    pollutant: str,
    start: datetime,
    end: datetime,
) -> list[dict[str, Any]]:
    station = _station(station_id)
    if pollutant not in station["available_pollutants"]:
        return []
    cursor = hour_floor(start)
    end_h = hour_floor(end)
    rows: list[dict[str, Any]] = []
    index = 0
    while cursor <= end_h:
        # Leave a few missing hours so coverage is realistic.
        if index % 37 != 11:
            local = cursor.astimezone(IST)
            value = _hour_pattern(local.hour, local.weekday(), float(station["history_offset"]))
            if pollutant == "pm10":
                value = round(value * 1.55, 1)
            sensor = station["sensor_ids"][0] if pollutant == "pm25" else station["sensor_ids"][-1]
            rows.append(
                {
                    "station_id": station_id,
                    "sensor_id": sensor,
                    "pollutant": pollutant,
                    "value_ug_m3": value,
                    "measurement_start": utc_iso(cursor),
                    "measurement_end": utc_iso(cursor + timedelta(hours=1)),
                    "measurement_timestamp": utc_iso(cursor),
                    "ingested_at": utc_iso(now_utc()),
                    "latitude": station["latitude"],
                    "longitude": station["longitude"],
                    "source": "demo",
                    "quality_flags": ["demonstration"],
                    "data_type": "observation",
                }
            )
        cursor += timedelta(hours=1)
        index += 1
    return rows


def hourly_forecast(latitude: float, longitude: float, forecast_days: int = 5) -> dict[str, Any]:
    settings = get_settings()
    retrieved = hour_floor(now_utc())
    model_lat, model_lon = model_grid_coords(latitude, longitude, settings.cams_resolution_degrees)
    # Force demo-ground-a and demo-ground-c onto the same CAMS-like cell.
    hours = max(24, min(forecast_days, 7) * 24)
    times: list[str] = []
    pm25: list[float] = []
    pm10: list[float] = []
    for step in range(hours):
        valid = retrieved + timedelta(hours=step)
        value = _forecast_pm25(model_lat, model_lon, valid, retrieved)
        times.append(valid.replace(tzinfo=None).isoformat(timespec="minutes"))
        pm25.append(value)
        pm10.append(round(value * 1.52, 1))
    return {
        "latitude": model_lat,
        "longitude": model_lon,
        "requested_latitude": latitude,
        "requested_longitude": longitude,
        "timezone": "GMT",
        "model_domain": "cams_global",
        "model_initialised_at": None,
        "retrieved_at": utc_iso(retrieved),
        "hourly_units": {"time": "iso8601", "pm2_5": "μg/m³", "pm10": "μg/m³"},
        "hourly": {"time": times, "pm2_5": pm25, "pm10": pm10},
        "source": "demo",
    }


def evaluation_fixtures(station_id: str) -> dict[str, Any]:
    station = _station(station_id)
    retrieved_base = hour_floor(now_utc()) - timedelta(days=7)
    pairs: list[dict[str, Any]] = []
    snapshots: list[dict[str, Any]] = []
    for day in range(7):
        for hour in range(0, 24, 1):
            valid = retrieved_base + timedelta(days=day, hours=hour)
            local = valid.astimezone(IST)
            observed = _hour_pattern(local.hour, local.weekday(), float(station["history_offset"]))
            for lead in (3, 12, 30, 60):
                retrieved = valid - timedelta(hours=lead)
                # Systematic underestimation of about 8-14 µg/m³.
                forecast_value = round(max(10.0, observed - 8 - (lead / 20)), 1)
                snapshots.append(
                    {
                        "station_id": station_id,
                        "pollutant": "pm25",
                        "retrieved_at": utc_iso(retrieved),
                        "valid_time": utc_iso(valid),
                        "value_ug_m3": forecast_value,
                        "lead_hours": float(lead),
                        "model_domain": "cams_global",
                        "source": "demo",
                    }
                )
            pairs.append(
                {
                    "valid_time": utc_iso(valid),
                    "observation": observed,
                    "forecast": round(max(10.0, observed - 10), 1),
                    "retrieved_at": utc_iso(valid - timedelta(hours=6)),
                    "lead_hours": 6.0,
                }
            )
    return {"station_id": station_id, "snapshots": snapshots, "pairs": pairs, "source": "demo"}
