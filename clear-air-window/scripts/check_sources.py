from __future__ import annotations

import json
import sys
from datetime import timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.clock import now_utc  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.providers import open_meteo, openaq  # noqa: E402
from app.services.geography import haversine_km  # noqa: E402
from app.services.station_reliability import reading_age_minutes  # noqa: E402


def main() -> int:
    settings = get_settings()
    locations = json.loads((ROOT / "config" / "demo_locations.json").read_text(encoding="utf-8"))
    report = ["# Data source check", "", f"Data mode context: `{settings.data_mode}`", ""]
    status = 0

    report.append("## OpenAQ")
    if not settings.openaq_api_key:
        report.append("- Status: unverified (OPENAQ_API_KEY is not set).")
        status = 2
    else:
        try:
            loc = locations["presets"][0]
            stations = openaq.discover_stations(loc["latitude"], loc["longitude"], 10000)
            report.append(f"- Stations discovered near {loc['name']}: {len(stations)}")
            pm_stations = [row for row in stations if "pm25" in row.get("available_pollutants", [])]
            report.append(f"- Stations with PM2.5 sensors: {len(pm_stations)}")
            if pm_stations:
                station = pm_stations[0]
                distance = haversine_km(loc["latitude"], loc["longitude"], station["latitude"], station["longitude"])
                latest = openaq.latest_observations(station["station_id"])
                pm25 = next((row for row in latest if row["pollutant"] == "pm25"), None)
                age = reading_age_minutes(pm25["measurement_timestamp"]) if pm25 else None
                report.append(f"- Example station distance: {distance:.2f} km")
                report.append(f"- Example reading freshness: {age if age is not None else 'unavailable'} minutes")
                history = openaq.hourly_history(
                    station["station_id"],
                    "pm25",
                    now_utc() - timedelta(days=2),
                    now_utc(),
                )
                report.append(f"- Historical hourly records in 2-day sample: {len(history)}")
            report.append("- Status: verified")
        except Exception as exc:
            report.append(f"- Status: unverified ({type(exc).__name__})")
            status = 2

    report.append("")
    report.append("## Open-Meteo")
    try:
        loc = locations["presets"][0]
        forecast = open_meteo.hourly_forecast(loc["latitude"], loc["longitude"], 5)
        hours = len(forecast["hourly"]["time"])
        report.append(f"- Forecast hours returned: {hours}")
        report.append(f"- Model coordinates: {forecast['latitude']}, {forecast['longitude']}")
        report.append("- Status: verified")
    except Exception as exc:
        report.append(f"- Status: unverified ({type(exc).__name__})")
        status = max(status, 2)

    text = "\n".join(report) + "\n"
    out = ROOT / "docs" / "DATA_SOURCE_CHECK.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(text)
    return status


if __name__ == "__main__":
    raise SystemExit(main())
