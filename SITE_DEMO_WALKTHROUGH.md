# Clear Air Window — site walkthrough

**Live app:** https://main.d1anw8g8n7whsm.amplifyapp.com/

**Mode:** live OpenAQ station readings + Open-Meteo / CAMS forecasts

**Time:** about 5 minutes

Hard-refresh once before you start (Ctrl+F5). Confirm the page does **not** say “Demonstration data”.

---

## 0:00–0:40 — Problem (talk only)

People cannot plan outdoor activity from a single AQI number.

The hard part: one place may have a nearby station with a fresh reading; another may only have a distant reading from hours ago. Forecasts are regional (about 45 km), so nearby places can look identical. Users should not need to invent a PM2.5 number before they can compare windows.

---

## 0:40–1:50 — Activity planner

Open **Activity planner** (`/`).

1. Leave comparison on **Find the lowest available window**. Point out that no PM2.5 expertise is required. Optionally open the CPCB 24-hour bands and say they are India concentration categories, not hourly safety limits.
2. Activity: **Cricket practice**. Notice duration becomes 2 hours. Click **Running** and show that duration becomes 1 hour. The hint says this compares parks and venues, not a street route.
3. Pick **India Gate**, then **Leisure Valley, Gurugram**. The map should jump to the latest place. Blue pins are places; brown dots are stations after a recommendation.
4. Click **Recommend a window**.

Show and say:

- Best continuous window for the chosen activity length
- Forecast average / peak PM2.5, explained as fine dust in smog
- Nearby station distance and reading age
- Whether evidence is strong enough for a definitive place choice, or whether places are tied
- Any warning that forecasts cannot tell nearby places apart
- Why this window, including the activity length
- If inputs change, the old result is marked out of date

**Hard-part line to say:**  
“A lower number is not useful if the station is far away or the reading is old. Relatively lower pollution is not a safety guarantee.”

---

## 1:50–2:40 — Recovery

Open **Recovery** (`/recovery`).

1. Keep India Gate
2. Comparison level: custom or 60 µg/m³
3. How long should cleaner air last: **12 hours**

Show:

- Temporary dips that bounce back
- Any longer stretch lasting at least 12 hours
- Missing hours are not treated as improvement
- The five-day chart labels: time on the bottom, PM2.5 on the left
- That today’s dip may not mean the smog episode is over

---

## 2:40–3:20 — Historical patterns

Open **History** (`/history`).

Show:

- Typical pollution by hour of day
- The green line is the median (the middle past reading)
- The shaded band is the middle half of past readings
- Weekly heatmap: colour follows the displayed numbers; faded squares are limited history; grey means no reading yet, not clean air

Say these are **past station measurements**, not forecasts.

---

## 3:20–4:10 — Reliability

Open **Reliability** (`/reliability`).

Show:

- Nearby station distance and freshness
- Unique matched observation hours, not just lead-time pair counts
- Earlier forecast vs later station reading, in time order
- If the green station line stays far above the blue forecast line, say the regional forecast was too low for that station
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
- Data: OpenAQ (stations) + Open-Meteo (forecasts)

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
