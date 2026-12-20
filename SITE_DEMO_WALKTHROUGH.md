# Clear Air Window — site walkthrough

**Live app:** https://main.d1anw8g8n7whsm.amplifyapp.com/

**Mode:** live OpenAQ station readings + Open-Meteo / CAMS forecasts

**Time:** about 5 minutes

Hard-refresh once before you start (Ctrl+F5). Confirm the page does **not** say “Demonstration data”.

---

## 0:00–0:40 — Problem (talk only)

People cannot plan outdoor activity from a single AQI number.

The hard part: one place may have a nearby station with a fresh reading; another may only have a distant reading from hours ago. Forecasts are regional (about 45 km), so nearby places can look identical. In Delhi NCR winter, PM2.5 is often well above 60, so the app offers simple comparison levels instead of asking people to invent a number.

---

## 0:40–1:50 — Activity planner

Open **Activity planner** (`/`).

1. Activity: **Cricket practice**. Notice duration becomes 2 hours. Click **Running** and show that duration becomes 1 hour. The hint says this is a time-and-place comparison, not a street route.
2. Comparison level: **Low air pollution (up to 60)**. Point out Medium / High / Very high winter smog. Optionally clear the custom box and type **60**.
3. Pick **India Gate**, then **Leisure Valley, Gurugram**. The map should jump to the latest place.
4. Click **Recommend a window**.

Show and say:

- Best continuous window for the chosen activity length
- Forecast average / peak PM2.5, explained as fine dust in smog
- Nearby station distance and reading age
- Whether the station reading is nearby and recent, usable with caution, or far/old
- Any warning that forecasts cannot tell nearby places apart
- Why this window, including the activity length

**Hard-part line to say:**  
“A lower number is not useful if the station is far away or the reading is old. Relatively lower pollution is not a safety guarantee.”

---

## 1:50–2:40 — Recovery

Open **Recovery** (`/recovery`).

1. Keep India Gate
2. Comparison level: Low air pollution (up to 60)
3. How long should cleaner air last: **12 hours**

Show:

- Temporary dips that bounce back
- Any longer stretch lasting at least 12 hours
- The five-day chart labels: time on the bottom, PM2.5 on the left
- That today’s dip may not mean the smog episode is over

---

## 2:40–3:20 — Historical patterns

Open **History** (`/history`).

Show:

- Typical pollution by hour of day
- The green line is the median (the middle past reading)
- The shaded band is the middle half of past readings
- Weekly heatmap: darker green means higher typical PM2.5; faded squares are limited history; grey means no reading yet, not clean air

Say these are **past station measurements**, not forecasts.

---

## 3:20–4:10 — Reliability

Open **Reliability** (`/reliability`).

Show:

- Nearby station distance and freshness
- Earlier forecast vs later station reading
- If the green station line stays far above the blue forecast line, say the regional forecast was too low for that station
- MAE / bias if enough matched samples exist
- If it says insufficient data: that is honest — live checking needs matched history

Do **not** invent a “92% accurate” claim. Do **not** say the app retrained the global forecast model.

---

## 4:10–5:00 — Methodology + close

Open **Methodology** (`/methodology`).

Say:

- Measured data, forecasts, and historical patterns are kept distinct
- Comparison levels follow India CPCB categories for Delhi NCR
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
