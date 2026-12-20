from datetime import UTC, datetime

from app.services.cleaning import clean_observation_record, dedupe_observations, valid_concentration
from app.services.geography import distance_rating, freshness_rating, haversine_km
from app.services.station_reliability import observation_reliability, reading_age_minutes


def test_haversine_delhi_noida():
    distance = haversine_km(28.6139, 77.2090, 28.5355, 77.3910)
    assert 18 < distance < 25


def test_distance_boundaries():
    assert distance_rating(2.0) == "Near"
    assert distance_rating(2.01) == "Moderate"
    assert distance_rating(5.0) == "Moderate"
    assert distance_rating(5.01) == "Distant"
    assert distance_rating(10.0) == "Distant"
    assert distance_rating(10.01) == "Very distant"


def test_freshness_boundaries():
    assert freshness_rating(60) == "Recent"
    assert freshness_rating(61) == "Aging"
    assert freshness_rating(180) == "Aging"
    assert freshness_rating(181) == "Stale"
    assert freshness_rating(360) == "Stale"
    assert freshness_rating(361) == "Very stale"


def test_reliability_rules():
    assert observation_reliability(has_pm25=True, distance_km=1.5, age_minutes=40) == "high"
    assert observation_reliability(has_pm25=True, distance_km=4.0, age_minutes=90) == "medium"
    assert observation_reliability(has_pm25=True, distance_km=8.0, age_minutes=20) == "low"
    assert observation_reliability(has_pm25=False, distance_km=1.0, age_minutes=10) == "unavailable"


def test_stale_and_missing_station():
    now = datetime(2026, 12, 17, 8, 0, tzinfo=UTC)
    assert reading_age_minutes(None, now) is None
    age = reading_age_minutes(datetime(2026, 12, 17, 0, 0, tzinfo=UTC), now)
    assert age == 480


def test_reject_invalid_concentrations():
    assert valid_concentration(None) is None
    assert valid_concentration(-1) is None
    assert valid_concentration("x") is None
    assert valid_concentration(0) == 0


def test_incompatible_units_rejected():
    record = clean_observation_record(
        {
            "pollutant": "pm25",
            "value": 40,
            "units": "ppm",
            "timestamp": "2026-12-17T07:00:00Z",
        }
    )
    assert record is None


def test_duplicate_observations_are_removed():
    rows = [
        {
            "source": "openaq",
            "sensor_id": "s1",
            "pollutant": "pm25",
            "measurement_timestamp": "2026-12-17T07:00:00Z",
            "value_ug_m3": 40,
        },
        {
            "source": "openaq",
            "sensor_id": "s1",
            "pollutant": "pm25",
            "measurement_timestamp": "2026-12-17T07:00:00Z",
            "value_ug_m3": 41,
        },
        {
            "source": "openaq",
            "sensor_id": "s1",
            "pollutant": "pm25",
            "measurement_timestamp": "2026-12-17T08:00:00Z",
            "value_ug_m3": 42,
        },
    ]
    unique = dedupe_observations(rows)
    assert len(unique) == 2
    by_time = {row["measurement_timestamp"]: row["value_ug_m3"] for row in unique}
    assert by_time["2026-12-17T07:00:00Z"] == 41


def test_zero_kept_and_negative_rejected():
    ok = clean_observation_record(
        {
            "pollutant": "pm2.5",
            "value": 0,
            "units": "µg/m³",
            "timestamp": "2026-12-17T07:00:00Z",
        }
    )
    assert ok is not None
    bad = clean_observation_record(
        {
            "pollutant": "pm25",
            "value": -3,
            "units": "µg/m³",
            "timestamp": "2026-12-17T07:00:00Z",
        }
    )
    assert bad is None
