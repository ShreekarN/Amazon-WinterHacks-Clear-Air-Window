# Data source check

Data mode context: live deployment, with local tests still using labelled demonstration fixtures.

## OpenAQ
- Status: verified on the deployed live API.
- India Gate nearby stations returned current PM2.5 readings during live checks.
- History queries for India Gate returned date-filtered hourly observations.

## Open-Meteo
- Status: verified.
- Live forecasts are retrieved for selected coordinates and labelled as regional CAMS estimates.

## Notes
- Demonstration fixtures remain available only when `DATA_MODE=demo`.
- Live mode does not silently fall back to those fixtures.
