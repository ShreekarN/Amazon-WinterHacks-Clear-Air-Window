from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from app.clock import hour_ceil, utc_iso
from app.services.activity_planning import forecast_increases, later_window_postponement
from app.services.activity_windows import forecasts_effectively_identical, generate_windows
from app.services.forecast_calibration import validate_calibration
from app.services.forecast_evaluation import evaluate, representative_series
from app.services.historical_patterns import analyse_history, hourly_pm25_series, window_historical_context
from app.services.recommendation_engine import combine_recommendation
from app.services.recovery_detection import detect_recovery, recovery_comparison_threshold
from app.services.station_reliability import assess_location, reading_age_minutes


def _hourly(start: datetime, values: list[float | None]) -> list[dict]:
    rows = []
    for idx, value in enumerate(values):
        rows.append(
            {
                "valid_time": utc_iso(start + timedelta(hours=idx)),
                "value_ug_m3": value,
                "pollutant": "pm25",
            }
        )
    return rows


def _location_result(location_id: str, name: str, windows: list[dict], reliability: str = "high", bias: float = -2):
    best = windows[0] if windows else None
    return {
        "location": {"id": location_id, "name": name, "latitude": 28.6, "longitude": 77.2},
        "windows": windows,
        "best_window": best,
        "alternatives": windows[1:3],
        "reliability": {
            "observation_reliability": reliability,
            "pm25": 70,
            "distance_km": 1.2,
            "reading_age_minutes": 20,
            "disagreement_warning": False,
        },
        "historical_context": "within_typical_range",
        "recovery": {"temporary_windows": [], "first_sustained": None, "currently_above_threshold": True},
        "evaluation": {"mean_bias": bias, "underestimation_percentage": 40, "status": "sufficient_data"},
        "forecast_evaluation_status": "sufficient_data",
        "identical_forecast_with": [],
        "forecast": {"hourly": []},
    }


def test_non_hour_aligned_start_does_not_round_down():
    start = datetime(2026, 12, 17, 8, 0, tzinfo=UTC)
    requested = datetime(2026, 12, 17, 8, 30, tzinfo=UTC)
    windows = generate_windows(
        location_id="a",
        forecasts=_hourly(start, [40, 41, 42, 43]),
        duration_hours=1,
        earliest_start=requested,
        latest_finish=start + timedelta(hours=4),
        threshold_pm25=None,
        now=start,
    )
    assert windows
    assert windows[0]["start"] >= utc_iso(hour_ceil(requested))
    assert all(row["start"] != utc_iso(start) for row in windows)


def test_india_half_hour_timezone_alignment():
    local = datetime(2026, 12, 17, 14, 0, tzinfo=ZoneInfo("Asia/Kolkata"))
    assert utc_iso(local) == "2026-12-17T08:30:00Z"
    assert utc_iso(hour_ceil(local)) == "2026-12-17T09:00:00Z"


def test_missing_forecast_interval_rejected():
    start = datetime(2026, 12, 17, 8, 0, tzinfo=UTC)
    windows = generate_windows(
        location_id="a",
        forecasts=_hourly(start, [40, None, 42, 43]),
        duration_hours=2,
        earliest_start=start,
        latest_finish=start + timedelta(hours=4),
        threshold_pm25=60,
        now=start,
    )
    assert all(row["start"] != utc_iso(start) for row in windows)


def test_expired_forecast_periods_are_rejected():
    start = datetime(2026, 12, 17, 6, 0, tzinfo=UTC)
    now = datetime(2026, 12, 17, 8, 0, tzinfo=UTC)
    windows = generate_windows(
        location_id="a",
        forecasts=_hourly(start, [40, 41, 42, 43, 44]),
        duration_hours=1,
        earliest_start=start,
        latest_finish=start + timedelta(hours=5),
        threshold_pm25=None,
        now=now,
    )
    assert windows
    assert all(row["start"] >= utc_iso(now) for row in windows)


def test_cross_location_threshold_prefers_compliant_window():
    start = "2026-12-17T08:00:00Z"
    end = "2026-12-17T10:00:00Z"
    location_a = _location_result(
        "a",
        "A",
        [
            {
                "location_id": "a",
                "start": start,
                "end": end,
                "average_pm25": 40,
                "maximum_pm25": 70,
                "exposure_proxy": 80,
                "meets_threshold": False,
                "hourly_values": [],
            }
        ],
    )
    location_b = _location_result(
        "b",
        "B",
        [
            {
                "location_id": "b",
                "start": start,
                "end": end,
                "average_pm25": 50,
                "maximum_pm25": 50,
                "exposure_proxy": 100,
                "meets_threshold": True,
                "hourly_values": [],
            }
        ],
    )
    result = combine_recommendation(
        location_results=[location_a, location_b],
        threshold_pm25=60,
        allow_postponement=False,
        data_mode="demo",
        comparison_mode="custom",
    )
    assert result["recommended_location_id"] == "b"
    assert result["threshold_notice"] is None
    assert result["recommended_window"]["meets_threshold"] is True


def test_no_threshold_compliant_window_across_locations():
    start = "2026-12-17T08:00:00Z"
    end = "2026-12-17T10:00:00Z"
    rows = [
        _location_result(
            "a",
            "A",
            [
                {
                    "location_id": "a",
                    "start": start,
                    "end": end,
                    "average_pm25": 80,
                    "maximum_pm25": 90,
                    "exposure_proxy": 160,
                    "meets_threshold": False,
                    "hourly_values": [],
                }
            ],
        ),
        _location_result(
            "b",
            "B",
            [
                {
                    "location_id": "b",
                    "start": start,
                    "end": end,
                    "average_pm25": 85,
                    "maximum_pm25": 95,
                    "exposure_proxy": 170,
                    "meets_threshold": False,
                    "hourly_values": [],
                }
            ],
        ),
    ]
    result = combine_recommendation(
        location_results=rows,
        threshold_pm25=60,
        allow_postponement=False,
        data_mode="demo",
        comparison_mode="custom",
    )
    assert result["threshold_notice"]
    assert result["recommended_window"]["average_pm25"] == 80


def test_automatic_mode_does_not_apply_hidden_threshold():
    start = datetime(2026, 12, 17, 8, 0, tzinfo=UTC)
    windows = generate_windows(
        location_id="a",
        forecasts=_hourly(start, [80, 82, 84]),
        duration_hours=2,
        earliest_start=start,
        latest_finish=start + timedelta(hours=3),
        threshold_pm25=None,
        now=start,
    )
    assert windows
    assert all(row["threshold_applied"] is False for row in windows)
    result = combine_recommendation(
        location_results=[_location_result("a", "A", windows)],
        threshold_pm25=None,
        allow_postponement=False,
        data_mode="demo",
        comparison_mode="automatic",
    )
    assert result["threshold_applied"] is False
    assert result["threshold_notice"] is None


def test_reliability_does_not_crown_weaker_slightly_lower_forecast():
    start = "2026-12-17T08:00:00Z"
    end = "2026-12-17T09:00:00Z"
    weak = _location_result(
        "a",
        "A",
        [
            {
                "location_id": "a",
                "start": start,
                "end": end,
                "average_pm25": 45,
                "maximum_pm25": 45,
                "exposure_proxy": 45,
                "meets_threshold": True,
                "hourly_values": [],
            }
        ],
        reliability="low",
        bias=-40,
    )
    strong = _location_result(
        "b",
        "B",
        [
            {
                "location_id": "b",
                "start": start,
                "end": end,
                "average_pm25": 49,
                "maximum_pm25": 49,
                "exposure_proxy": 49,
                "meets_threshold": True,
                "hourly_values": [],
            }
        ],
        reliability="high",
        bias=-2,
    )
    result = combine_recommendation(
        location_results=[weak, strong],
        threshold_pm25=60,
        allow_postponement=False,
        data_mode="demo",
        comparison_mode="custom",
    )
    assert result["recommended_location_id"] == "b"
    assert result["recommendation_status"] == "stronger_supported_alternative"


def test_identical_and_partial_ties():
    start = datetime(2026, 12, 17, 8, 0, tzinfo=UTC)
    left = _hourly(start, [50, 51, 52, 53])
    right = _hourly(start, [50.2, 51.1, 52.0, 53.3])
    different = _hourly(start, [80, 82, 84, 86])
    missing = _hourly(start, [50, None, 52, 53])
    assert forecasts_effectively_identical(left, right, 0.5, start=start, end=start + timedelta(hours=4))
    assert not forecasts_effectively_identical(left, different, 0.5, start=start, end=start + timedelta(hours=4))
    assert not forecasts_effectively_identical(left, missing, 0.5, start=start, end=start + timedelta(hours=4))


def test_recovery_does_not_join_separated_hours():
    start = datetime(2026, 12, 17, 8, 0, tzinfo=UTC)
    values = [40] + [None] * 8 + [40]
    result = detect_recovery(_hourly(start, values), threshold_pm25=60, minimum_recovery_hours=2, now=start)
    assert result["temporary_windows"]
    assert all(period["duration_hours"] == 1 for period in result["temporary_windows"])
    assert result["unknown_periods"]


def test_recovery_ignores_expired_hours():
    start = datetime(2026, 12, 17, 6, 0, tzinfo=UTC)
    now = datetime(2026, 12, 17, 8, 0, tzinfo=UTC)
    result = detect_recovery(_hourly(start, [90, 90, 40, 40]), threshold_pm25=60, minimum_recovery_hours=2, now=now)
    assert result["hourly"][0]["valid_time"] == utc_iso(now)


def test_history_date_filter_and_duplicate_sensors():
    start = datetime(2026, 12, 10, 0, 0, tzinfo=UTC)
    observations = []
    for hour in range(10):
        ts = utc_iso(start + timedelta(hours=hour))
        observations.append({"pollutant": "pm25", "value_ug_m3": 40, "measurement_timestamp": ts, "sensor_id": "a"})
        observations.append({"pollutant": "pm25", "value_ug_m3": 50, "measurement_timestamp": ts, "sensor_id": "b"})
    observations.append(
        {
            "pollutant": "pm25",
            "value_ug_m3": 99,
            "measurement_timestamp": utc_iso(start - timedelta(days=10)),
            "sensor_id": "a",
        }
    )
    series = hourly_pm25_series(observations, start=start, end=start + timedelta(days=1))
    assert len(series) == 10
    summary = analyse_history(
        observations,
        timezone_name="UTC",
        history_days=1,
        period_start=start,
        period_end=start + timedelta(days=1),
    )
    assert summary["observation_count"] == 10
    assert summary["raw_record_count"] == 21


def test_history_anomaly_uses_measurement_hour_not_page_open_hour():
    start = datetime(2026, 12, 10, 3, 0, tzinfo=UTC)
    stats = [{"hour_of_day": 3, "sufficient": True, "p25": 30, "p75": 50}]
    context = window_historical_context(
        [{"valid_time": utc_iso(start), "pm25": 80}],
        stats,
        "UTC",
    )
    assert context == "higher_than_typical"


def test_evaluation_unique_hours_not_lead_pair_count():
    start = datetime(2026, 12, 10, 0, 0, tzinfo=UTC)
    snapshots = []
    observations = []
    for i in range(6):
        valid = start + timedelta(hours=i)
        observations.append({"pollutant": "pm25", "value_ug_m3": 80, "measurement_timestamp": utc_iso(valid)})
        for lead in (3, 12, 30, 60):
            snapshots.append(
                {
                    "retrieved_at": utc_iso(valid - timedelta(hours=lead)),
                    "valid_time": utc_iso(valid),
                    "value_ug_m3": 70,
                    "lead_hours": lead,
                    "pollutant": "pm25",
                }
            )
    result = evaluate(station_id="s1", pollutant="pm25", snapshots=snapshots, observations=observations)
    assert result["matched_pair_count"] == 24
    assert result["unique_observation_hours"] == 6
    assert result["status"] == "insufficient_data"
    series = representative_series(result["matched_pairs"])
    assert [row["valid_time"] for row in series] == sorted(row["valid_time"] for row in series)
    assert len(series) == 6


def test_calibration_disabled_without_enough_data():
    result = validate_calibration([])
    assert result["enabled"] is False
    assert result["status"] == "insufficient_data"


def test_calibration_disabled_when_not_better():
    start = datetime(2026, 12, 1, 0, 0, tzinfo=UTC)
    series = []
    for i in range(60):
        series.append(
            {
                "valid_time": utc_iso(start + timedelta(hours=i)),
                "forecast": 50 + (i % 3),
                "observation": 50 + (i % 3),
            }
        )
    result = validate_calibration(series)
    assert result["enabled"] is False
    assert result["status"] in {"not_beneficial", "insufficient_data"}


def test_future_station_timestamp_is_rejected():
    now = datetime(2026, 12, 17, 8, 0, tzinfo=UTC)
    assert reading_age_minutes(now + timedelta(hours=2), now) is None


def test_fresh_farther_station_preferred_over_stale_close_station():
    now = datetime(2026, 12, 17, 8, 0, tzinfo=UTC)
    stations = [
        {
            "station_id": "stale",
            "name": "Stale",
            "latitude": 28.6130,
            "longitude": 77.2296,
            "available_pollutants": ["pm25"],
        },
        {
            "station_id": "fresh",
            "name": "Fresh",
            "latitude": 28.6200,
            "longitude": 77.2350,
            "available_pollutants": ["pm25"],
        },
    ]
    observations = {
        "stale": [
            {
                "pollutant": "pm25",
                "value_ug_m3": 40,
                "measurement_timestamp": utc_iso(now - timedelta(days=20)),
            }
        ],
        "fresh": [
            {
                "pollutant": "pm25",
                "value_ug_m3": 70,
                "measurement_timestamp": utc_iso(now - timedelta(minutes=25)),
            }
        ],
    }
    result = assess_location(
        latitude=28.6129,
        longitude=77.2295,
        stations=stations,
        observations_by_station=observations,
        forecast_age_minutes=20,
        forecast_evaluation_status="insufficient_data",
        spatial_resolution_warning=False,
    )
    assert result["station_id"] == "fresh"
    assert result["disagreement_warning"] is False
    assert result["disagreement_evidence"]["triggered"] is False
    comparable_ids = {row["station_id"] for row in result["disagreement_evidence"]["comparable_stations"]}
    assert "stale" not in comparable_ids


def test_recent_nearby_stations_return_disagreement_evidence():
    now = datetime(2026, 12, 17, 8, 0, tzinfo=UTC)
    stations = [
        {
            "station_id": "left",
            "name": "Left Monitor",
            "latitude": 28.6130,
            "longitude": 77.2296,
            "available_pollutants": ["pm25"],
        },
        {
            "station_id": "right",
            "name": "Right Monitor",
            "latitude": 28.6150,
            "longitude": 77.2310,
            "available_pollutants": ["pm25"],
        },
    ]
    observations = {
        "left": [
            {
                "pollutant": "pm25",
                "value_ug_m3": 190,
                "measurement_timestamp": utc_iso(now - timedelta(minutes=20)),
            }
        ],
        "right": [
            {
                "pollutant": "pm25",
                "value_ug_m3": 90,
                "measurement_timestamp": utc_iso(now - timedelta(minutes=35)),
            }
        ],
    }
    result = assess_location(
        latitude=28.6129,
        longitude=77.2295,
        stations=stations,
        observations_by_station=observations,
        forecast_age_minutes=20,
        forecast_evaluation_status="insufficient_data",
        spatial_resolution_warning=False,
    )
    evidence = result["disagreement_evidence"]
    assert result["disagreement_warning"] is True
    assert evidence["triggered"] is True
    assert evidence["local_condition_uncertain"] is True
    assert evidence["pairs"][0]["absolute_difference_ug_m3"] == 100
    assert evidence["pairs"][0]["relative_difference"] > 0.3
    assert evidence["pairs"][0]["temporally_comparable"] is True
    names = {row["station_name"] for row in evidence["comparable_stations"]}
    assert names == {"Left Monitor", "Right Monitor"}
    assert evidence["selection_reason"]
    assert result["reasons"]
    assert all("disagree" not in reason.lower() for reason in result["reasons"])


def test_temporally_incompatible_readings_are_not_called_disagreement():
    now = datetime(2026, 12, 17, 8, 0, tzinfo=UTC)
    stations = [
        {
            "station_id": "left",
            "name": "Left Monitor",
            "latitude": 28.6130,
            "longitude": 77.2296,
            "available_pollutants": ["pm25"],
        },
        {
            "station_id": "right",
            "name": "Right Monitor",
            "latitude": 28.6150,
            "longitude": 77.2310,
            "available_pollutants": ["pm25"],
        },
    ]
    observations = {
        "left": [
            {
                "pollutant": "pm25",
                "value_ug_m3": 190,
                "measurement_timestamp": utc_iso(now - timedelta(minutes=20)),
            }
        ],
        "right": [
            {
                "pollutant": "pm25",
                "value_ug_m3": 90,
                "measurement_timestamp": utc_iso(now - timedelta(minutes=150)),
            }
        ],
    }
    result = assess_location(
        latitude=28.6129,
        longitude=77.2295,
        stations=stations,
        observations_by_station=observations,
        forecast_age_minutes=20,
        forecast_evaluation_status="insufficient_data",
        spatial_resolution_warning=False,
    )
    assert result["disagreement_warning"] is False
    assert result["disagreement_evidence"]["pairs"] == []


def test_automatic_recovery_threshold_does_not_use_hidden_sixty():
    start = datetime(2026, 12, 17, 8, 0, tzinfo=UTC)
    threshold = recovery_comparison_threshold(_hourly(start, [42, 48, 55]), None)
    assert threshold == 47
    assert threshold != 60


def test_identical_forecast_tie_does_not_name_a_winning_location():
    start = "2026-12-17T08:00:00Z"
    end = "2026-12-17T10:00:00Z"
    windows = [
        {
            "location_id": "a",
            "start": start,
            "end": end,
            "average_pm25": 50,
            "maximum_pm25": 52,
            "exposure_proxy": 100,
            "meets_threshold": True,
            "hourly_values": [],
        }
    ]
    left = _location_result("a", "India Gate", windows)
    right = _location_result(
        "b",
        "Lodhi Garden",
        [{**windows[0], "location_id": "b"}],
    )
    left["identical_forecast_with"] = ["b"]
    right["identical_forecast_with"] = ["a"]
    result = combine_recommendation(
        location_results=[left, right],
        threshold_pm25=None,
        allow_postponement=False,
        data_mode="demo",
        comparison_mode="automatic",
    )
    assert result["recommendation_status"] == "tied"
    assert result["recommended_location_id"] is None
    assert result["recommended_location"] is None
    assert {row["name"] for row in result["tied_locations"]} == {"India Gate", "Lodhi Garden"}
    assert all("disagree" not in item.lower() for item in result["limitations"])


def test_duplicate_station_names_are_disambiguated_in_evidence():
    now = datetime(2026, 12, 17, 8, 0, tzinfo=UTC)
    stations = [
        {
            "station_id": "5755",
            "name": "Shared Stadium",
            "display_name": "Shared Stadium (station 5755)",
            "latitude": 28.6130,
            "longitude": 77.2296,
            "available_pollutants": ["pm25"],
        },
        {
            "station_id": "6929",
            "name": "Shared Stadium",
            "display_name": "Shared Stadium (station 6929)",
            "latitude": 28.6140,
            "longitude": 77.2300,
            "available_pollutants": ["pm25"],
        },
    ]
    observations = {
        "5755": [
            {"pollutant": "pm25", "value_ug_m3": 160, "measurement_timestamp": utc_iso(now - timedelta(minutes=20))}
        ],
        "6929": [
            {"pollutant": "pm25", "value_ug_m3": 90, "measurement_timestamp": utc_iso(now - timedelta(minutes=25))}
        ],
    }
    result = assess_location(
        latitude=28.6129,
        longitude=77.2295,
        stations=stations,
        observations_by_station=observations,
        forecast_age_minutes=20,
        forecast_evaluation_status="insufficient_data",
        spatial_resolution_warning=False,
    )
    names = {row["station_name"] for row in result["disagreement_evidence"]["comparable_stations"]}
    assert names == {"Shared Stadium (station 5755)", "Shared Stadium (station 6929)"}
    assert result["disagreement_warning"] is True


def test_event_spikes_are_hourly_forecast_increases_not_long_elevated_periods():
    start = datetime(2026, 12, 17, 8, 0, tzinfo=UTC)
    spikes = forecast_increases(
        location_id="a",
        location_name="India Gate",
        forecasts=_hourly(start, [70, 72, 95, 96, 140]),
        earliest_start=start,
        latest_finish=start + timedelta(hours=5),
    )
    assert spikes
    assert all(row["kind"] == "forecast_increase" for row in spikes)
    assert spikes[0]["increase_ug_m3"] == 23
    assert all("duration_hours" not in row for row in spikes)


def test_later_lower_window_can_trigger_postponement():
    start = datetime(2026, 12, 17, 8, 0, tzinfo=UTC)
    forecasts = _hourly(start, [90, 92, 70, 68, 66, 64])
    result = later_window_postponement(
        location_results=[
            {
                "location": {"id": "a", "name": "Lodhi Garden"},
                "forecast": {"hourly": forecasts},
            }
        ],
        recommended_window={
            "start": utc_iso(start),
            "end": utc_iso(start + timedelta(hours=2)),
            "average_pm25": 91,
            "meets_threshold": False,
        },
        duration_hours=2,
        threshold_pm25=None,
        latest_finish=start + timedelta(hours=3),
        comparison_mode="automatic",
    )
    assert result is not None
    assert result["suggested"] is True
    assert result["period"]["average_pm25"] < 91
