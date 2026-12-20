from __future__ import annotations

from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from app.config import get_settings

_FROZEN: datetime | None = None


def freeze(moment: datetime | None) -> None:
    global _FROZEN
    _FROZEN = moment.astimezone(UTC) if moment else None


def now_utc() -> datetime:
    if _FROZEN is not None:
        return _FROZEN
    settings = get_settings()
    raw = (settings.demo_reference_time or "").strip()
    if raw:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=ZoneInfo(settings.default_timezone))
        return parsed.astimezone(UTC).replace(microsecond=0)
    return datetime.now(UTC).replace(microsecond=0)


def to_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        raise ValueError("Naive datetime is not allowed")
    return value.astimezone(UTC)


def local_tz(name: str | None = None) -> ZoneInfo:
    return ZoneInfo(name or get_settings().default_timezone)


def utc_iso(value: datetime) -> str:
    return to_utc(value).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_iso(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def hour_floor(value: datetime) -> datetime:
    value = to_utc(value)
    return value.replace(minute=0, second=0, microsecond=0)


def hour_ceil(value: datetime) -> datetime:
    """Round up to the next forecast hour unless already aligned.

    Forecast intervals are hourly UTC timestamps. A 9:30 request must not start
    at 9:00. Asia/Kolkata is UTC+05:30, so local half-hours land on UTC hours.
    """
    value = to_utc(value)
    floored = hour_floor(value)
    if value == floored:
        return floored
    from datetime import timedelta

    return floored + timedelta(hours=1)
