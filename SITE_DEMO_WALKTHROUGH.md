# Clear Air Window — site walkthrough

**Live app:** https://main.d1anw8g8n7whsm.amplifyapp.com/

**Mode:** live OpenAQ station readings + Open-Meteo / CAMS forecasts

**Time:** about 5 minutes

Hard-refresh once before you start (Ctrl+F5). Confirm the page does **not** say “Demonstration data”.

---

## 0:00–0:40 — Problem (talk only)

People cannot plan outdoor activity from a single AQI number.

The hard part: one place may have a nearby station with a fresh reading; another may only have a distant reading from hours ago. Nearby stations can also disagree, which makes the exact local condition uncertain. Forecasts are regional (about 45 km), so nearby places can look identical. Users should not need to invent a PM2.5 number before they can compare windows.

---

## 0:40–1:50 — Activity planner

Open **Activity planner** (`/`).

1. Leave comparison on **Lowest available pollution**. Point out that no PM2.5 expertise is required. Optionally open the CPCB 24-hour bands and say they are India concentration categories, not hourly safety limits.
2. Activity: **Cricket practice**. Notice duration becomes 2 hours and the result looks for an uninterrupted sports-ground session. Click **Running** and show preferred distance, venue comparison and real pedestrian route distance. Click **Walking** and show flexible start times. Click **Outdoor event** and show the 3-hour event, forecast increases and any postponement.
3. Pick **India Gate**, then **Lodhi Garden**. The map should jump to the latest place. Blue pins are places; brown dots are stations; blue lines are pedestrian routes after a running or walking recommendation.
4. Click **Recommend a window**.

Show and say:

- The recommended place name as the large heading, with the activity and time underneath
- Forecast average, forecast peak and evidence reliability as separate values
- If places cannot be distinguished, the heading says no single location could be reliably distinguished
- Nearby station distance and reading age, kept separate from whether nearby stations agree
- If stations disagree, each compared station card shows the name, PM2.5, distance, time, age, freshness, and the size of the difference
- Why this window, including the activity workflow
- If inputs change, the old result is marked out of date
- Chart axis titles: Date and time (IST) and PM2.5 (µg/m³)

**Hard-part line to say:**  
“A nearby station can still be usable while neighbouring stations disagree. Relatively lower pollution is not a safety guarantee.”

---

## 1:50–2:40 — Recovery

Open **Recovery** (`/recovery`).

1. Keep India Gate
2. Leave **Lowest available pollution**, then click **Satisfactory reference · up to 60** and show that the comparison target changes
3. How long should cleaner air last: **12 hours**

Show:

- Temporary dips that bounce back
- Any longer stretch lasting at least 12 hours
- Missing hours are not treated as improvement
- Chart axis titles and the comparison-target line
- That today’s dip may not mean the smog episode is over

---

## 2:40–3:20 — Historical patterns

Open **History** (`/history`).

Show:

- Typical pollution by hour of day, with Hour of day (IST) and PM2.5 (µg/m³) on the chart
- The green line is the median, the blue line is the average, and the shaded band is the middle half of past readings
- Weekly heatmap: Day of week and Hour of day (IST); colour follows the displayed numbers, including values above 160 µg/m³; faded squares are limited history; grey means no reading yet, not clean air

Say these are **past station measurements**, not forecasts.

---

## 3:20–4:10 — Reliability

Open **Reliability** (`/reliability`).

Show:

- Nearby station distance and freshness
- Structured disagreement evidence when neighbouring recent stations differ
- Unique matched observation hours, not just lead-time pair counts
- Earlier forecast vs later station reading, in time order, with axis titles
- Forecast error chart with a zero line; positive bars are overestimates and negative bars are underestimates
- Calibration status: used only if a held-out check improved the miss; otherwise the original forecast is kept
- MAE / bias if enough unique hours exist
- If it says insufficient data: that is honest — live checking needs matched history

Do **not** invent a “92% accurate” claim. Do **not** say the app retrained the global forecast model.

---

## 4:10–5:00 — Methodology + close

Open **Methodology** (`/methodology`).

Say:

- Measured data, forecasts, historical patterns and any calibrated estimate are kept distinct
- Automatic comparison does not require a PM2.5 number
- CPCB bands are India 24-hour PM2.5 categories, not hourly safety limits
- Relatively lower pollution is **not** a guarantee of safe outdoor conditions
- Built on AWS: EventBridge, Lambda, DynamoDB, Amplify
- Data: OpenAQ (stations) + Open-Meteo (forecasts) + OpenStreetMap routing for walking and running distance

Close with the Amplify URL again.

---

## Quick backup if live APIs rate-limit

If a page errors or rate-limits mid-walkthrough:

1. Wait ~30–60 seconds and retry Recommend
2. Or switch to a single location instead of three
3. Talk through Methodology / Reliability cards already loaded

---

## One-line pitch

Clear Air Window helps you pick **when and where** for outdoor activity by combining live station readings, forecasts, history, and **how reliable that evidence is**.
