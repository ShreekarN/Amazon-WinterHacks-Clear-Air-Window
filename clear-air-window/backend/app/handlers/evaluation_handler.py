from __future__ import annotations

import json
import logging
from typing import Any

from app.clock import now_utc, utc_iso
from app.data_access import discover_stations, evaluation_for_station, load_presets

logger = logging.getLogger(__name__)


def evaluate_forecasts() -> dict[str, Any]:
    data = load_presets()
    locations = list(data.get("presets") or [])[:4]
    evaluated = 0
    insufficient = 0
    errors = 0
    summaries = []
    for location in locations:
        try:
            stations = discover_stations(float(location["latitude"]), float(location["longitude"]))
            if not stations:
                insufficient += 1
                continue
            result = evaluation_for_station(stations[0], refresh=True)
            evaluated += 1
            if result.get("status") != "sufficient_data":
                insufficient += 1
            summaries.append(
                {
                    "station_id": result.get("station_id"),
                    "status": result.get("status"),
                    "sample_count": result.get("sample_count"),
                    "mae": result.get("mae"),
                }
            )
        except Exception:
            logger.exception("Forecast evaluation failed for a configured location")
            errors += 1
    return {
        "job": "evaluate_forecasts",
        "evaluated": evaluated,
        "insufficient": insufficient,
        "errors": errors,
        "summaries": summaries,
        "at": utc_iso(now_utc()),
    }


def handler(event: dict[str, Any] | None, _context: Any = None) -> dict[str, Any]:
    event = event or {}
    if isinstance(event.get("body"), str):
        try:
            event = {**event, **json.loads(event["body"])}
        except json.JSONDecodeError:
            pass
    result = evaluate_forecasts()
    return {"statusCode": 200, "body": result}
