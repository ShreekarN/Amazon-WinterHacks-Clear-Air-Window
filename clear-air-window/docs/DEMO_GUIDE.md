# Five-minute hackathon demonstration

Use demonstration mode. The banner must say **Demonstration data**.

Local URLs: frontend `http://127.0.0.1:5173`, API `http://127.0.0.1:8000`.

## 0:00–0:40 — Problem

Say that a current AQI number and a single forecast hour are not enough. The hard part is evidence quality: station distance, reading age, temporary dips, and coarse regional forecasts.

## 0:40–1:40 — Scenario 1 and 6: cricket comparison

On Activity planner, choose cricket, 2 hours, threshold 60.

Add **Yamuna Practice Ground (demo)** and **Dwarka Outer Ground (demo)**. Click **Recommend a window**.

Show:

- Current observations
- Station distance and reading freshness
- Best two-hour practice window and alternatives
- Forecast resolution warning
- Yamuna: nearby recent station
- Dwarka: distant stale station

Explain that a fresher reading does not prove the ground will stay cleaner.

Add **CP Event Lawn (demo)**. Show identical or nearly identical regional forecasts and the tie / insufficient differentiation message. This is the mandatory hard-part scenario.

## 1:40–2:30 — Scenarios 2 and 3: recovery

Open Recovery for Yamuna.

Show the temporary improvement followed by a spike. Explain why the lowest single hour is not automatically the best continuous window.

Show the later sustained improvement that stays at or below the threshold for at least 12 hours.

## 2:30–3:20 — Scenario 4: historical pattern

Open History. Show hourly medians, weekly pattern and heatmap. Note coverage. Compare the recommended window with typical observations for that hour. These are past measurements, not forecasts.

## 3:20–4:20 — Scenario 5: forecast reliability

Open Reliability. Show matched forecasts versus later station measurements, MAE, RMSE, bias and sample count. The page labels demonstration evaluation data. Do not quote a single “accuracy percent”.

## 4:20–5:00 — Limits and close

Mention Methodology. Repeat: relatively lower pollution is not a medical safety guarantee. AWS deployment is a separate step in `docs/AWS_SETUP_GUIDE.md`.
