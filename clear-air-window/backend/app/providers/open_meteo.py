from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from app.clock import now_utc, utc_iso
from app.config import get_settings
from app.errors import AppError
from app.http_client import request_json
from app.services.cleaning import valid_concentration


def hourly_forecast(latitude: float, longitude: float, forecast_days: int = 5) -> dict[str, Any]:
    settings = get_settings()
    days = max(1, min(forecast_days, 7))
    payload = request_json(
        "GET",
        settings.open_meteo_base_url,
        params={
            "latitude": latitude,
            "longitude": longitude,
            "hourly": "pm2_5,pm10",
            "forecast_days": days,
            "timezone": "GMT",
            "domains": "cams_global",
        },
    )
    if not isinstance(payload, dict) or "hourly" not in payload:
        raise AppError("INVALID_FORECAST_PAYLOAD", "Open-Meteo returned an unexpected forecast structure.", 502)
    hourly = payload["hourly"]
    times = hourly.get("time") or []
    pm25 = hourly.get("pm2_5") or []
    pm10 = hourly.get("pm10") or []
    if not times or len(times) != len(pm25):
        raise AppError("INVALID_FORECAST_PAYLOAD", "Open-Meteo hourly arrays were incomplete.", 502)
    units = payload.get("hourly_units") or {}
    pm25_unit = str(units.get("pm2_5") or "")
    if pm25_unit and "g/m" not in pm25_unit.replace("μ", "u").replace("µ", "u"):
        raise AppError("INCOMPATIBLE_UNITS", "Open-Meteo PM2.5 units were not mass concentration.", 502)
    cleaned_pm25: list[float | None] = []
    cleaned_pm10: list[float | None] = []
    for idx, _ in enumerate(times):
        cleaned_pm25.append(valid_concentration(pm25[idx] if idx < len(pm25) else None))
        cleaned_pm10.append(valid_concentration(pm10[idx] if idx < len(pm10) else None))
    retrieved = now_utc()
    return {
        "latitude": float(payload.get("latitude", latitude)),
        "longitude": float(payload.get("longitude", longitude)),
        "requested_latitude": latitude,
        "requested_longitude": longitude,
        "timezone": payload.get("timezone") or "GMT",
        "model_domain": "cams_global",
        "model_initialised_at": None,
        "retrieved_at": utc_iso(retrieved),
        "hourly_units": units,
        "hourly": {"time": times, "pm2_5": cleaned_pm25, "pm10": cleaned_pm10},
        "source": "open-meteo",
        "raw_generationtime_ms": payload.get("generationtime_ms"),
    }


def parse_open_meteo_time(value: str) -> datetime:
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)
