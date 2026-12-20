# Test report

Date: 20 December 2026. Local Windows verification, then AWS live verification after deployment.

## Tests actually executed

Backend:

```text
.\backend\.venv\Scripts\python.exe -m pytest -q
.\backend\.venv\Scripts\python.exe -m ruff check app tests
.\backend\.venv\Scripts\python.exe -m ruff format --check app tests
```

Frontend:

```text
npm run test
npm run lint
npm run build
```

Local live API and browser checks used `http://127.0.0.1:8000` and `http://127.0.0.1:5173`.

## Passed tests

- Backend pytest: **65 passed**, 0 failed, 0 skipped.
- Frontend Vitest: **20 passed**, 0 failed.
- Frontend ESLint: passed with `--max-warnings=0`.
- Frontend production build: passed.
- Ruff lint and format on `app` and `tests`: passed.

## Issues corrected and covered by regression tests

- Cross-location threshold ranking prefers a compliant window at another location over a lower average that exceeds the selected comparison target.
- Automatic comparison does not apply a hidden threshold.
- Named comparison targets Good 30, Satisfactory 60, Moderate 90, Poor 120 and Very Poor 250 change the backend threshold. Severe above 250 is classification only.
- The ordinary planner and recovery screens use selectable comparison targets. Custom PM2.5 input is retained only for API compatibility.
- A missed selected target is reported and is not silently relaxed.
- Earliest start is rounded up; a 9:30 request does not begin at 09:00.
- Missing forecast hours are rejected in activity windows and break recovery periods.
- Historical queries are date-filtered; coverage uses unique hours.
- Forecast evaluation sufficiency uses unique observation hours rather than lead-time pair counts.
- Reliability can prefer a stronger-supported nearby alternative over a slightly lower but weakly supported forecast.
- Identical regional forecasts are reported as a tie, and the heading states that no single location could be reliably distinguished.
- Changing planner inputs marks the previous recommendation out of date and hides stale map routes.
- Nearby recent stations return structured disagreement evidence: station name, PM2.5, distance, timestamp, reading age, freshness, pairwise differences, primary station and selection reason.
- Stale or temporally incompatible readings are not treated as disagreement between recent stations.
- Duplicate station names are returned with a display name that includes the station id.
- Running and walking request real pedestrian routes. Regional forecasts are not treated as street-level pollution.
- Cricket results include an uninterrupted sports-ground session. Outdoor-event spikes are consecutive hourly forecast increases of at least 15 µg/m³.
- Later same-duration windows, including periods outside the originally selected range, can produce a postponement suggestion.
- Recovery automatic comparison uses the lowest forecast hour plus 5 µg/m³ and describes that automatic comparison level rather than a selected target.

## Local browser observations

- Cricket recommendation for Jawaharlal Nehru Stadium and Major Dhyan Chand National Stadium showed the place name as a large heading, Cricket practice as secondary text, and 20 Dec 14:30–16:30 underneath. Forecast average 67.0 µg/m³, peak 67.3 µg/m³ and reliability medium were shown as separate values.
- Station disagreement cards showed live measurements, including Jawaharlal Nehru Stadium DPCC station 6957 at 157.0 µg/m³, 0.284 km, 20 Dec 12:45, age about 86 minutes, freshness Aging, and Lodhi Road IMD at 61.1 µg/m³. Pairwise difference 95.9 µg/m³ (61%) was shown, with timestamps 15 minutes apart treated as comparable.
- Running for India Gate and Lodhi Garden showed preferred distance 5 km, pedestrian routes of 2.85 km and 2.95 km, and distance gaps from the preferred running distance.
- Walking for the same places showed flexible start times and pedestrian routes without the preferred-distance comparison used for running.
- Outdoor event showed a 3-hour window, hour-to-hour forecast increases such as India Gate 20 Dec 17:30 from 75.2 to 105.7 µg/m³, and a later postponement period on 22 Dec 13:30–16:30 outside the originally selected range.
- Planner, recovery, history hourly, heatmap, and reliability pages were opened locally. Axis titles rendered inside the charts. Heatmap colours followed the displayed 68–316 µg/m³ range. Heatmap tooltip showed actual median, observation count and day count.
- Changing recovery comparison from Lowest available pollution to Good reference changed the comparison target from 66.9 µg/m³ to 30.0 µg/m³ and changed temporary-improvement and upcoming-spike results.
- Local SQLite evaluation had 0 matched pairs, so forecast-versus-observation and forecast-error charts were not available on the local reliability page.
- Mobile 400×650 view showed the recommended place heading, disagreement cards, and chart axis titles. Tables now scroll horizontally instead of wrapping every column header.

## Live AWS verification

Live site: https://main.d1anw8g8n7whsm.amplifyapp.com/  
Live API: https://tx43ndts6grnwoe74apxui3u2i0qleiv.lambda-url.ap-south-1.on.aws/

- Live HTML served `/assets/index-DSBBRoTt.js` and `/assets/index-CPGaEKMX.css`, matching this pass’s local production build. The page did not say Demonstration data.
- `GET /health` returned `status=ok`, `data_mode=live`, `storage_backend=dynamodb`.
- Live cricket recommendation for Jawaharlal Nehru Stadium and Major Dhyan Chand National Stadium showed **Jawaharlal Nehru Stadium** as the large heading, Cricket practice as secondary text, and 20 Dec 15:30–17:30 underneath. Forecast average 71.7 µg/m³, peak 76.6 µg/m³ and reliability medium were separate values. The uninterrupted cricket table included forecast rise.
- Live disagreement cards showed real measurements: primary Jawaharlal Nehru Stadium DPCC station 6957 at 157.0 µg/m³, 0.284 km, 20 Dec 12:45, age 113 min, freshness Aging; compared Lodhi Road IMD 61.1 µg/m³, Lodhi Road IITM 82.1 µg/m³, Nehru Nagar DPCC 143.0 µg/m³, Anand Lok 176.8 µg/m³ and Major Dhyan Chand DPCC 128.0 µg/m³. Pairwise example: 157.0 vs 61.1, difference 95.9 µg/m³ (61% relative), timestamps 15 minutes apart and treated as comparable.
- The live API with `comparison_mode=good` and threshold 30 returned `COMPARISON_MODE good 30.0`, `No window meets your selected pollution comparison level.`, recommended window average 71.7 / peak 76.6 with `meets_threshold=false`, and disagreement evidence with 6 comparable stations and 8 pairwise differences.
- Recovery at India Gate used automatic comparison level 66.9 µg/m³. Switching to Good reference changed the live result to comparison target 30.0 µg/m³, no temporary improvement, and an upcoming spike of 100 hours.
- History India Gate 30 days showed 98.3% coverage and 708 unique hourly observations. The hourly chart labelled Hour of day (IST) and PM2.5 (µg/m³). The heatmap labelled Day of week and Hour of day (IST), with a colour legend from 68 to 316 µg/m³.
- Reliability India Gate showed 83 matched pairs, 37 unique hours and 3 dates. Forecast-versus-observation and forecast-error charts rendered with axis titles, legends, and a zero-error reference. Calibration remained `insufficient_data`.
- Live running, walking and outdoor-event workflows remained distinct: running compared pedestrian route distance with preferred distance; walking listed flexible starts without the running distance gap; outdoor events listed hour-to-hour forecast increases and a later postponement period.
- A 400×644 mobile view showed the place heading, disagreement cards with live PM2.5 values, and planner chart axis titles. Screenshots are in `docs/screenshots/`.
- No accuracy percentage is claimed.
- Live calibration remains dependent on held-out validation requirements and was not enabled.
