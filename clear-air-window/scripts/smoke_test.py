from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from urllib.request import Request, urlopen

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"


def get(path: str) -> dict:
    with urlopen(BASE + path, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def post(path: str, payload: dict) -> dict:
    data = json.dumps(payload).encode("utf-8")
    request = Request(BASE + path, data=data, headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=60) as response:
        return json.loads(response.read().decode("utf-8"))


def main() -> int:
    health = get("/health")
    assert health["status"] == "ok"
    start = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    rec = post(
        "/api/v1/recommendations",
        {
            "locations": [
                {"id": "demo-ground-a", "name": "Yamuna Practice Ground (demo)", "latitude": 28.621, "longitude": 77.232},
                {"id": "demo-ground-b", "name": "Dwarka Outer Ground (demo)", "latitude": 28.5921, "longitude": 77.046},
            ],
            "activity_type": "cricket",
            "duration_hours": 2,
            "earliest_start": start.isoformat(),
            "latest_finish": (start + timedelta(hours=10)).isoformat(),
            "timezone": "Asia/Kolkata",
            "threshold_pm25": 60,
            "minimum_recovery_hours": 12,
            "allow_postponement": True,
        },
    )
    assert rec.get("recommended_window")
    print("Smoke test passed:", rec["recommended_location_id"], rec["data_mode"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
