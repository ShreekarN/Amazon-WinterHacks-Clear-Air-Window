# API reference

Local base URL: `http://localhost:8000`  
OpenAPI: `http://localhost:8000/docs`

Errors use:

```json
{ "error": { "code": "STRING", "message": "STRING", "details": {} } }
```

## `GET /health`

Returns `status`, `app`, `data_mode`, `storage_backend`, `time`.

## `GET /api/v1/config`

Public app configuration for the frontend. No secrets.

## `GET /api/v1/locations/presets`

Preset places and demonstration grounds from `config/demo_locations.json`.

## `GET /api/v1/locations/search`

Query: `q` (2–120 characters).  
Place-name search through Nominatim / OpenStreetMap. Attribution is required.

## `GET /api/v1/locations/venues`

Query: `activity_type`.  
Real venue suggestions tagged for the selected activity.

## `GET /api/v1/standards`

Optional `latitude`, `longitude`.  
CPCB PM2.5 24-hour concentration breakpoints for India, or a limitation notice outside that coverage.

## `GET /api/v1/stations/nearby`

Query: `latitude`, `longitude`.  
Returns nearby stations with distance, latest PM2.5 and measurement time.

## `GET /api/v1/observations/current`

Query: `latitude`, `longitude`.  
Current station observations around the location.

## `GET /api/v1/forecasts`

Query: `latitude`, `longitude`, optional `location_id`.  
Hourly forecast payload and model coordinates.

## `GET /api/v1/history/patterns`

Query: `latitude`, `longitude`, `days` (7/30/90), optional `timezone`.  
Hourly, weekly and heatmap summaries.

## `GET /api/v1/recovery`

Query: `latitude`, `longitude`, `threshold_pm25`, `minimum_recovery_hours` (6/12/24), optional `location_id`.

## `GET /api/v1/reliability`

Query: `latitude`, `longitude`.  
Station reliability assessment plus forecast evaluation.

## `GET /api/v1/forecast-evaluation`

Query: `latitude`, `longitude`.  
Evaluation object and reliability assessment.

## `POST /api/v1/recommendations`

Body:

```json
{
  "locations": [{ "id": "demo-ground-a", "name": "Yamuna Practice Ground (demo)", "latitude": 28.621, "longitude": 77.232 }],
  "activity_type": "cricket",
  "duration_hours": 2,
  "earliest_start": "2026-12-17T08:00:00+05:30",
  "latest_finish": "2026-12-17T18:00:00+05:30",
  "timezone": "Asia/Kolkata",
  "comparison_mode": "automatic",
  "threshold_pm25": null,
  "minimum_recovery_hours": 12,
  "allow_postponement": true,
  "history_days": 30
}
```

Constraints: 1–3 locations, duration 1–6 hours, timezone-aware timestamps, earliest start before latest finish. `comparison_mode` may be `automatic`, `stricter` or `custom`. Automatic mode ignores a hidden threshold. Custom mode requires a finite PM2.5 value between 0 and 1000. A live multi-location request may take longer on a cold cache; the deployed API timeout is 90 seconds.

## Lambda handlers

- API: `app.handlers.api_handler.handler`
- Ingestion jobs: `refresh_observations`, `archive_forecasts`
- Evaluation job: `evaluate_forecasts`
