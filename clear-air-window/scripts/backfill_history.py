from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.data_access import discover_stations, history_for_station, load_presets


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=int, default=30, choices=[7, 30, 90])
    args = parser.parse_args()
    data = load_presets()
    for location in data["presets"]:
        stations = discover_stations(location["latitude"], location["longitude"])
        if not stations:
            print(f"No stations for {location['id']}")
            continue
        rows = history_for_station(stations[0], "pm25", args.days)
        print(f"{location['id']}: {len(rows)} hourly records")


if __name__ == "__main__":
    main()
