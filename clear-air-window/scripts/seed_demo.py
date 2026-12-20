from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.data_access import discover_stations, forecast_for_location, history_for_station, load_presets, latest_for_station


def main() -> None:
    data = load_presets()
    locations = data["presets"] + data["demo_grounds"]
    for location in locations:
        stations = discover_stations(location["latitude"], location["longitude"])
        forecast_for_location(location["latitude"], location["longitude"], location["id"])
        for station in stations[:2]:
            latest_for_station(station["station_id"])
            history_for_station(station, "pm25", 30)
        print(f"Seeded {location['id']}")


if __name__ == "__main__":
    main()
