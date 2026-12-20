from __future__ import annotations

import json
import logging
from typing import Any

from app.clock import now_utc, utc_iso
from app.config import get_settings
from app.data_access import (
    discover_stations,
    forecast_for_location,
    history_for_station,
    latest_for_station,
    load_presets,
    store_station,
)

logger = logging.getLogger(__name__)


def _locations() -> list[dict[str, Any]]:
    data = load_presets()
    return list(data.get("presets") or []) + list(data.get("demo_grounds") or [])[:3]


def refresh_observations() -> dict[str, Any]:
    refreshed = 0
    errors = 0
    for location in _locations():
        try:
            stations = discover_stations(float(location["latitude"]), float(location["longitude"]), refresh=True)
            for station in stations[: get_settings().max_stations_per_location]:
                store_station(station)
                latest_for_station(str(station["station_id"]), refresh=True)
                refreshed += 1
        except Exception:
            logger.exception("Observation refresh failed for a configured location")
            errors += 1
    return {"job": "refresh_observations", "stations_refreshed": refreshed, "errors": errors, "at": utc_iso(now_utc())}


def archive_forecasts() -> dict[str, Any]:
    archived = 0
    errors = 0
    for location in _locations():
        try:
            stations = discover_stations(float(location["latitude"]), float(location["longitude"]), refresh=True)
            forecast_for_location(float(location["latitude"]), float(location["longitude"]), location["id"])
            archived += 1
            for station in stations[:2]:
                forecast_for_location(
                    float(station["latitude"]),
                    float(station["longitude"]),
                    str(station["station_id"]),
                )
                archived += 1
        except Exception:
            logger.exception("Forecast archival failed for a configured location")
            errors += 1
    return {"job": "archive_forecasts", "forecasts_archived": archived, "errors": errors, "at": utc_iso(now_utc())}


def handler(event: dict[str, Any] | None, _context: Any = None) -> dict[str, Any]:
    event = event or {}
    if isinstance(event.get("body"), str):
        try:
            event = {**event, **json.loads(event["body"])}
        except json.JSONDecodeError:
            pass
    job = event.get("job") or "refresh_observations"
    if job == "archive_forecasts":
        result = archive_forecasts()
    else:
        result = refresh_observations()
        # Bounded history warm-up for configured stations.
        try:
            location = _locations()[0]
            stations = discover_stations(float(location["latitude"]), float(location["longitude"]))
            if stations:
                history_for_station(stations[0], "pm25", 7)
        except Exception:
            logger.exception("History warm-up skipped")
    return {"statusCode": 200, "body": result}
