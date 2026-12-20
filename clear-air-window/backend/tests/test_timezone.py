from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from app.clock import parse_iso, utc_iso


def test_timezone_conversion():
    local = datetime(2026, 12, 17, 13, 30, tzinfo=ZoneInfo("Asia/Kolkata"))
    assert utc_iso(local) == "2026-12-17T08:00:00Z"
    parsed = parse_iso("2026-12-17T08:00:00Z")
    assert parsed.tzinfo == UTC
    assert parsed.astimezone(ZoneInfo("Asia/Kolkata")).hour == 13
