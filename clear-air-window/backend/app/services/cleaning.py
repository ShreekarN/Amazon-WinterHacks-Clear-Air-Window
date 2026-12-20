from __future__ import annotations

import math
from datetime import UTC, datetime, timedelta
from typing import Any

from app.clock import now_utc, parse_iso, to_utc

MASS_UNITS = {
    "µg/m³",
    "ug/m3",
    "ug/m³",
    "µg/m3",
    "μg/m³",
    "μg/m3",
    "micrograms/m3",
    "micrograms per cubic meter",
}

PM25_NAMES = {"pm25", "pm2.5", "pm2_5", "pm2.5 "}
PM10_NAMES = {"pm10"}


def normalize_pollutant(name: str | None) -> str | None:
    if not name:
        return None
    key = name.strip().lower().replace(" ", "")
    if key in {"pm25", "pm2.5", "pm2_5"}:
        return "pm25"
    if key == "pm10":
        return "pm10"
    return None


def units_compatible(units: str | None) -> bool:
    if not units:
        return False
    compact = units.strip().lower().replace(" ", "")
    return compact in {item.lower().replace(" ", "") for item in MASS_UNITS} or "g/m" in compact


def parse_timestamp(value: Any) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)
    if isinstance(value, dict):
        raw = value.get("utc") or value.get("local")
        return parse_timestamp(raw)
    if isinstance(value, str) and value:
        try:
            return parse_iso(value)
        except ValueError:
            try:
                parsed = datetime.fromisoformat(value)
            except ValueError:
                return None
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=UTC)
            return parsed.astimezone(UTC)
    return None


def valid_concentration(value: Any) -> float | None:
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(number) or number < 0:
        return None
    return number


def suspicious_flags(value: float, pollutant: str) -> list[str]:
    flags: list[str] = []
    if pollutant == "pm25" and value > 500:
        flags.append("extreme_pm25")
    if pollutant == "pm10" and value > 800:
        flags.append("extreme_pm10")
    return flags


def reject_future(timestamp: datetime, slack_minutes: int = 30) -> bool:
    return timestamp > now_utc() + timedelta(minutes=slack_minutes)


def dedupe_key(source: str, sensor_id: str, pollutant: str, timestamp: datetime) -> str:
    return f"{source}|{sensor_id}|{pollutant}|{to_utc(timestamp).isoformat()}"


def dedupe_observations(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Keep the last record for each source, sensor, pollutant and measurement timestamp."""
    unique: dict[str, dict[str, Any]] = {}
    for record in records:
        pollutant = str(record.get("pollutant") or "")
        timestamp = parse_timestamp(record.get("measurement_timestamp") or record.get("timestamp"))
        if timestamp is None:
            continue
        key = dedupe_key(
            str(record.get("source") or ""),
            str(record.get("sensor_id") or ""),
            pollutant,
            timestamp,
        )
        unique[key] = record
    return list(unique.values())


def clean_observation_record(record: dict[str, Any]) -> dict[str, Any] | None:
    pollutant = normalize_pollutant(str(record.get("pollutant") or ""))
    if pollutant not in {"pm25", "pm10"}:
        return None
    units = record.get("units")
    if units and not units_compatible(str(units)):
        return None
    value = valid_concentration(record.get("value"))
    if value is None:
        return None
    timestamp = parse_timestamp(record.get("timestamp") or record.get("measurement_timestamp"))
    if timestamp is None or reject_future(timestamp):
        return None
    cleaned = dict(record)
    cleaned["pollutant"] = pollutant
    cleaned["value_ug_m3"] = value
    cleaned["measurement_timestamp"] = timestamp
    cleaned["quality_flags"] = list(record.get("quality_flags") or []) + suspicious_flags(value, pollutant)
    return cleaned
