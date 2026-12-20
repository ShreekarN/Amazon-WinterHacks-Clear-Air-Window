# Data sources

## OpenAQ v3

- Official URL: https://docs.openaq.org/
- Explore: https://explore.openaq.org/
- API endpoint: `https://api.openaq.org/v3`
- Authentication: `X-API-Key` header. The key is read from backend `OPENAQ_API_KEY` only. It is never sent to the frontend.
- Request parameters:
  - Station discovery: `GET /locations?coordinates={lat},{lon}&radius={metres}&limit=100&page={n}`. Radius is clamped to 1–25 km.
  - Sensors: `GET /locations/{id}/sensors`
  - Latest: `GET /locations/{id}/latest`
  - History: `GET /sensors/{sensor_id}/hours?datetime_from=&datetime_to=&limit=1000&page=`
  - Metadata: `GET /locations/{id}`
- Response format: JSON with `meta` and `results`.
- Fields used: location id, name, coordinates, provider, timezone, sensor id, parameter name, units, latest value, datetime, hourly period start/end.
- Units: mass concentration (`µg/m³` and equivalent spellings). Incompatible units such as `ppm` are rejected. No conversion factors are invented.
- Data cleaning: null, non-numeric, negative and non-finite values are dropped. Zero is kept. Future timestamps beyond a 30-minute slack are rejected. Duplicates are removed by source, sensor ID, pollutant and measurement timestamp.
- Rate-limit considerations: HTTP 429 retries with backoff, then returns `SOURCE_RATE_LIMITED`. Pagination is capped (3 pages for locations, 10 pages for hourly history).
- Attribution: observations retain `source=openaq` and provider name when present.
- Known limitations: station coverage is uneven. A nearest station may still be distant or stale. OpenAQ does not provide venue-level air for a cricket ground.
- Verification status: **verified** against the deployed live API. Station discovery, latest PM2.5 readings and hourly history are used in live mode. See `docs/DATA_SOURCE_CHECK.md`.

## Open-Meteo Air Quality

- Official URL: https://open-meteo.com/en/docs/air-quality-api
- API endpoint: `https://air-quality-api.open-meteo.com/v1/air-quality`
- Authentication: none for eligible non-commercial use.
- Request parameters: `latitude`, `longitude`, `hourly=pm2_5,pm10`, `forecast_days` (1–7), `timezone=GMT`, `domains=cams_global`.
- Response format: JSON with `latitude`, `longitude`, `hourly.time`, `hourly.pm2_5`, `hourly.pm10`, `hourly_units`.
- Fields used: model coordinates, hourly PM2.5 and PM10.
- Units: mass concentration. If `pm2_5` units are present and are not mass concentration, the payload is rejected.
- Data cleaning: null hourly values stay null. They are not interpolated.
- Rate-limit considerations: public API with no key. Timeouts retry, then fail with `SOURCE_TIMEOUT` or `SOURCE_UNAVAILABLE`.
- Attribution: forecasts are labelled as Open-Meteo / CAMS global.
- Known limitations: CAMS global for this region is coarse, about 0.4° / ~45 km. Nearby venues can share identical forecasts. Open-Meteo does not currently expose a model initialisation timestamp in the fields used here, so `model_initialised_at` remains null. Forecast retrieval time is stored separately from valid time.
- Verification status: **verified** live during local work. A 5-day request returned 120 hourly values. Model coordinates were 28.599998, 77.20001 for a Delhi request.

## OpenStreetMap map tiles and place search

- Official URL: https://www.openstreetmap.org/
- Map tiles are used for the Leaflet map background.
- Place-name search uses Nominatim (`https://nominatim.openstreetmap.org/`) through the backend, with an identifying User-Agent and a simple one-request-per-second limit.
- Attribution is shown in the map and search UI: © OpenStreetMap contributors.
- Nominatim results are geographical only. They are not pollution measurements.

## Pedestrian routing

- Running and walking workflows request real foot routes from the public OSRM service at `https://routing.openstreetmap.de/routed-foot/route/v1/foot`.
- Requests use User-Agent `ClearAirWindow/1.0` and are limited to about one request per second.
- Returned fields used: distance, duration and route geometry.
- Routes are geographical. They are not street-level pollution measurements. Regional CAMS forecasts cannot resolve pollution along a street.

## Live request reuse

Repeated user requests reuse cached latest readings for 15 minutes, station discovery for 60 minutes, recent history for up to 180 minutes and forecast-evaluation summaries for 60 minutes. Scheduled ingestion still refreshes observations and archives forecast snapshots. Live mode does not substitute demonstration fixtures when a provider request fails.

## Demonstration fixtures

When `DATA_MODE=demo`, stations, observations, history, forecasts and evaluation pairs come from labelled fixtures. The UI shows a **Demonstration data** banner. Live mode never silently falls back to these fixtures.
