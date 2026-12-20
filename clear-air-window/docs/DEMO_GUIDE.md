# Five-minute live walkthrough

Use the live site: https://main.d1anw8g8n7whsm.amplifyapp.com/

The page must **not** say **Demonstration data**.

## Planner

1. Leave comparison on **Find the lowest available window**.
2. Choose **Cricket practice** (2 hours) or **Running** (1 hour).
3. Add **India Gate** and **Leisure Valley, Gurugram**. Confirm the map jumps.
4. Click **Recommend a window**.
5. Show the continuous window, PM2.5 chart labels, station distance, and reading age.
6. Change the activity and confirm the previous result is marked out of date.

## Hard-part scenario

Add a third nearby Delhi place if needed. If the regional forecasts cannot tell the places apart, the app reports a tie instead of inventing a local difference. If one forecast is only slightly lower but the supporting evidence is weaker, the app does not call that place definitively better.

## Recovery, history, reliability

- Recovery: missing forecast hours are not treated as improvement.
- History: median, middle-half band, and a heatmap whose colours follow the displayed numbers.
- Reliability: unique matched observation hours, chronological forecast-versus-station chart, and calibration status.

Relatively lower pollution is not a guarantee of safe outdoor conditions.
