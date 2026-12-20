# Clear Air Window — site demonstration walkthrough

**Live app:** https://main.d1anw8g8n7whsm.amplifyapp.com/

**Mode:** live (OpenAQ stations + Open-Meteo forecasts)

**Time:** about 5 minutes

Hard-refresh once before you start (Ctrl+F5). Confirm the UI does **not** say “Demonstration data”.

---

## 0:00–0:40 — Problem (talk only)

People cannot plan outdoor activity from a single AQI number.

The hard part: one place may have a station next door with a fresh reading; another may only have a distant reading from hours ago. Forecasts are regional (~45 km), so nearby grounds can look identical.

---

## 0:40–1:50 — Activity planner (main demo)

Open **Activity planner** (`/`).

1. Activity: **Cricket practice** (or Outdoor event)
2. Duration: **2 hours**
3. Threshold: leave **60** µg/m³ (or your preferred value)
4. Pick **1–2 Delhi NCR presets** (e.g. Central Delhi, then Gurugram or Noida)
5. Click **Recommend a window**

Show and say:

- Best continuous window (not just the lowest single hour)
- Average / max PM2.5 for that window
- Station **distance** and **reading age**
- Observation reliability (high / medium / low)
- Any warning that forecasts cannot tell grounds apart

**Hard-part line to say:**  
“A lower reported number is not useful if the station is far away or the reading is old.”

Optional: add a third location and compare side by side.

---

## 1:50–2:40 — Recovery

Open **Recovery** (`/recovery`).

1. Keep the same location
2. Threshold 60, sustained hours **12**

Show:

- Temporary lower-pollution dips that bounce back
- Any sustained improvement lasting ≥ 12 hours
- That today’s dip may not mean the episode is over

---

## 2:40–3:20 — Historical patterns

Open **History** (`/history`).

Show:

- Typical hourly pattern (afternoon often cleaner)
- Weekly pattern / heatmap if coverage allows
- Whether today’s recommendation matches “what usually happens here”
- Coverage warning if history is thin

Say these are **past station measurements**, not forecasts.

---

## 3:20–4:10 — Reliability

Open **Reliability** (`/reliability`).

Show:

- Nearest station distance and freshness
- Forecast evaluation (MAE / RMSE / bias) **if enough matched samples exist**
- If it says insufficient data: that is correct — live forecast checking needs time to accumulate

Do **not** invent a “92% accurate” claim.

---

## 4:10–5:00 — Methodology + close

Open **Methodology** (`/methodology`).

Say:

- Measured data, forecasts, and historical patterns are kept distinct
- Relatively lower pollution is **not** a guarantee of safe outdoor conditions
- Built on AWS: EventBridge, Lambda, DynamoDB, Amplify
- Data: OpenAQ (stations) + Open-Meteo (forecasts)

Close with the Amplify URL again.

---

## Quick backup if live APIs rate-limit

If a page errors or rate-limits mid-demo:

1. Wait ~30–60 seconds and retry Recommend
2. Or switch to a single location instead of three
3. Talk through Methodology / Reliability cards already loaded

---

## One-line pitch

Clear Air Window helps you pick **when and where** for outdoor activity by combining live station readings, forecasts, history, and **how reliable that evidence is**.
