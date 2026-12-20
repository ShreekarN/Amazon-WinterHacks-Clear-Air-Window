# Data dictionary

All persisted items are namespaced with the data mode: `demo#...` or `live#...`.

## Normalised observation

| Field | Meaning |
| --- | --- |
| `station_id` | Source station identifier |
| `sensor_id` | Sensor identifier |
| `pollutant` | `pm25` or `pm10` |
| `value_ug_m3` | Mass concentration |
| `measurement_start` | Interval start when the source provides it |
| `measurement_end` | Interval end |
| `measurement_timestamp` | Timestamp used for alignment and age |
| `ingested_at` | Time the application stored or received the record |
| `latitude` / `longitude` | Station coordinates |
| `source` | `openaq` or demonstration source |
| `quality_flags` | Non-destructive flags such as extreme values |
| `data_type` | Always `observation` |

## Normalised forecast hour

| Field | Meaning |
| --- | --- |
| `location_id` | Candidate venue id or coordinate-derived id |
| `requested_latitude` / `requested_longitude` | Venue coordinates |
| `model_latitude` / `model_longitude` | Model cell coordinates returned or snapped |
| `model_domain` | `cams_global` |
| `pollutant` | `pm25` or `pm10` |
| `value_ug_m3` | Forecast concentration |
| `valid_time` | Hour the forecast is for |
| `retrieved_at` | Hour the application retrieved the forecast |
| `model_initialised_at` | Model run time if the source provides it; otherwise null |
| `lead_hours` | `valid_time - retrieved_at` |
| `data_type` | Always `forecast` |

## Historical summary

Hour-of-day and day-of-week groups store median, mean, p25, p75, sample count, distinct days, coverage percentage, and a `sufficient` flag. Data type is `historical_summary`.

## Forecast evaluation

Stores sample count, MAE, RMSE, mean bias, underestimation percentage, lead-time bucket, status `sufficient_data` or `insufficient_data`, and matched pairs when requested.

## DynamoDB / SQLite item patterns

Table: `clear-air-window-data`. Partition key `PK`, sort key `SK`. TTL attribute `expires_at`.

| Item | PK | SK |
| --- | --- | --- |
| Station metadata | `{mode}#STATION#{station_id}` | `METADATA` |
| Latest observation | `{mode}#STATION#{station_id}` | `LATEST#{pollutant}` |
| Hourly observation | `{mode}#SENSOR#{sensor_id}` | `OBS#{pollutant}#{timestamp}` |
| Forecast snapshot | `{mode}#FORECAST#{location_id}#{pollutant}` | `SNAPSHOT#{retrieved_at}#{valid_time}` |
| Latest forecast cache | `{mode}#LOCATION#{location_id}` | `FORECAST#LATEST` |
| Station discovery cache | `{mode}#DISCOVERY#{lat}#{lon}` | `STATIONS` |
| History fetch metadata | `{mode}#STATION#{station_id}` | `HISTORYMETA#{pollutant}#{days}` |
| Evaluation summary | `{mode}#STATION#{station_id}` | `EVALUATION#pm25#overall#{date}` |
| Evaluation reuse cache | `{mode}#STATION#{station_id}` | `EVALUATION#pm25#CACHE` |

Latest observations use a conditional write so an older measurement cannot overwrite a newer one. Forecast snapshots are insert-only so a later retrieval cannot rewrite the archived prediction for that valid hour.
