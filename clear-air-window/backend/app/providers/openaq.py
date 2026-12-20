from __future__ import annotations

from datetime import datetime
from typing import Any

from app.clock import now_utc, utc_iso
from app.config import get_settings
from app.errors import AppError
from app.http_client import request_json
from app.services.cleaning import (
    dedupe_observations,
    normalize_pollutant,
    parse_timestamp,
    units_compatible,
    valid_concentration,
)


def _headers() -> dict[str, str]:
    settings = get_settings()
    if not settings.openaq_api_key:
        raise AppError(
            "OPENAQ_KEY_MISSING",
            "Live mode requires an OpenAQ API key in backend configuration.",
            503,
        )
    return {"X-API-Key": settings.openaq_api_key, "Accept": "application/json"}


def _results(payload: Any) -> list[dict[str, Any]]:
    if not isinstance(payload, dict):
        raise AppError("INVALID_OBSERVATION_PAYLOAD", "OpenAQ returned an unexpected payload.", 502)
    results = payload.get("results")
    if results is None:
        raise AppError("INVALID_OBSERVATION_PAYLOAD", "OpenAQ payload did not include results.", 502)
    return list(results)


def _paginate(path: str, params: dict[str, Any], max_pages: int = 5) -> list[dict[str, Any]]:
    settings = get_settings()
    collected: list[dict[str, Any]] = []
    page = 1
    while page <= max_pages:
        query = dict(params)
        query["page"] = page
        query.setdefault("limit", 100)
        payload = request_json("GET", f"{settings.openaq_base_url}{path}", headers=_headers(), params=query)
        batch = _results(payload)
        collected.extend(batch)
        meta = payload.get("meta") or {}
        found = int(meta.get("found") or 0)
        limit = int(query["limit"])
        if not batch or (found and page * limit >= found) or len(batch) < limit:
            break
        page += 1
    return collected


def discover_stations(latitude: float, longitude: float, radius_meters: int) -> list[dict[str, Any]]:
    radius = min(max(radius_meters, 1000), 25000)
    raw = _paginate(
        "/locations",
        {
            "coordinates": f"{latitude},{longitude}",
            "radius": radius,
            "limit": 100,
        },
        max_pages=3,
    )
    stations: list[dict[str, Any]] = []
    now = utc_iso(now_utc())
    for item in raw:
        coords = item.get("coordinates") or {}
        lat = coords.get("latitude")
        lon = coords.get("longitude")
        if lat is None or lon is None:
            continue
        sensors = item.get("sensors") or []
        sensor_ids: list[str] = []
        pollutants: list[str] = []
        for sensor in sensors:
            parameter = sensor.get("parameter") or {}
            pollutant = normalize_pollutant(str(parameter.get("name") or sensor.get("name") or ""))
            units = parameter.get("units")
            if pollutant and (units is None or units_compatible(str(units))):
                sensor_ids.append(str(sensor.get("id")))
                if pollutant not in pollutants:
                    pollutants.append(pollutant)
        stations.append(
            {
                "station_id": str(item.get("id")),
                "source": "openaq",
                "name": item.get("name") or item.get("locality") or f"OpenAQ {item.get('id')}",
                "latitude": float(lat),
                "longitude": float(lon),
                "provider": (item.get("provider") or {}).get("name")
                if isinstance(item.get("provider"), dict)
                else item.get("provider"),
                "timezone": item.get("timezone"),
                "sensor_ids": sensor_ids,
                "available_pollutants": pollutants,
                "last_checked_at": now,
                "sensors": sensors,
            }
        )
    return stations


def _sensor_index(station_id: str) -> dict[str, dict[str, Any]]:
    settings = get_settings()
    payload = request_json(
        "GET",
        f"{settings.openaq_base_url}/locations/{station_id}/sensors",
        headers=_headers(),
    )
    index: dict[str, dict[str, Any]] = {}
    for sensor in _results(payload):
        parameter = sensor.get("parameter") or {}
        pollutant = normalize_pollutant(str(parameter.get("name") or ""))
        index[str(sensor.get("id"))] = {
            "pollutant": pollutant,
            "units": parameter.get("units"),
            "name": sensor.get("name"),
        }
    return index


def latest_observations(station_id: str) -> list[dict[str, Any]]:
    settings = get_settings()
    payload = request_json(
        "GET",
        f"{settings.openaq_base_url}/locations/{station_id}/latest",
        headers=_headers(),
    )
    sensors = _sensor_index(station_id)
    records: list[dict[str, Any]] = []
    ingested = utc_iso(now_utc())
    for item in _results(payload):
        sensor_id = str(item.get("sensorsId") or item.get("sensor_id") or "")
        meta = sensors.get(sensor_id) or {}
        pollutant = meta.get("pollutant")
        units = meta.get("units")
        if not pollutant:
            continue
        if units and not units_compatible(str(units)):
            continue
        value = valid_concentration(item.get("value"))
        timestamp = parse_timestamp(item.get("datetime"))
        coords = item.get("coordinates") or {}
        if value is None or timestamp is None:
            continue
        records.append(
            {
                "station_id": station_id,
                "sensor_id": sensor_id,
                "pollutant": pollutant,
                "value_ug_m3": value,
                "measurement_start": None,
                "measurement_end": utc_iso(timestamp),
                "measurement_timestamp": utc_iso(timestamp),
                "ingested_at": ingested,
                "latitude": coords.get("latitude"),
                "longitude": coords.get("longitude"),
                "source": "openaq",
                "quality_flags": [],
                "data_type": "observation",
            }
        )
    return records


def hourly_history(
    station_id: str,
    pollutant: str,
    start: datetime,
    end: datetime,
) -> list[dict[str, Any]]:
    settings = get_settings()
    sensors = _sensor_index(station_id)
    sensor_ids = [sid for sid, meta in sensors.items() if meta.get("pollutant") == pollutant]
    rows: list[dict[str, Any]] = []
    ingested = utc_iso(now_utc())
    for sensor_id in sensor_ids:
        units = sensors[sensor_id].get("units")
        if units and not units_compatible(str(units)):
            continue
        page = 1
        while page <= 10:
            payload = request_json(
                "GET",
                f"{settings.openaq_base_url}/sensors/{sensor_id}/hours",
                headers=_headers(),
                params={
                    "datetime_from": utc_iso(start),
                    "datetime_to": utc_iso(end),
                    "limit": 1000,
                    "page": page,
                },
            )
            batch = _results(payload)
            for item in batch:
                value = valid_concentration(item.get("value"))
                period = item.get("period") or {}
                start_ts = parse_timestamp(period.get("datetimeFrom") or item.get("datetime"))
                end_ts = parse_timestamp(period.get("datetimeTo") or item.get("datetime"))
                timestamp = start_ts or end_ts
                if value is None or timestamp is None:
                    continue
                coords = item.get("coordinates") or {}
                rows.append(
                    {
                        "station_id": station_id,
                        "sensor_id": sensor_id,
                        "pollutant": pollutant,
                        "value_ug_m3": value,
                        "measurement_start": utc_iso(start_ts) if start_ts else None,
                        "measurement_end": utc_iso(end_ts) if end_ts else utc_iso(timestamp),
                        "measurement_timestamp": utc_iso(timestamp),
                        "ingested_at": ingested,
                        "latitude": coords.get("latitude"),
                        "longitude": coords.get("longitude"),
                        "source": "openaq",
                        "quality_flags": [],
                        "data_type": "observation",
                    }
                )
            if len(batch) < 1000:
                break
            page += 1
    rows = dedupe_observations(rows)
    rows.sort(key=lambda row: row["measurement_timestamp"])
    return rows


def station_metadata(station_id: str) -> dict[str, Any]:
    settings = get_settings()
    payload = request_json(
        "GET",
        f"{settings.openaq_base_url}/locations/{station_id}",
        headers=_headers(),
    )
    results = _results(payload)
    if not results:
        raise AppError("STATION_NOT_FOUND", "The monitoring station was not found.", 404)
    return results[0]
