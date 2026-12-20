# Clear Air Window — under 3 minute video narration

**App to show:** https://main.d1anw8g8n7whsm.amplifyapp.com/  
**Target length:** about 2 minutes 30 seconds (stay under 3:00)  
**Tip:** hard-refresh once, then start recording. Speak calmly. Click while you talk.

---

## Full script (say this)

### [0:00–0:25] Open the home page — Activity planner

“Hi — this is Clear Air Window. During winter smog, people need to know when and where outdoor activity is relatively better — but one AQI number is not enough. The hard part is unreliable data: a nearby fresh station versus a distant reading from hours ago.”

### [0:25–1:15] Run a recommendation

*(Leave automatic comparison on. Click Running, show duration becomes 1 hour. Switch back to Cricket practice, 2 hours. Add India Gate, then Leisure Valley Gurugram — the map should jump. Click Recommend.)*

“I don’t need to know what a PM2.5 number means. Automatic comparison finds the lowest available window. If I want a stricter check, I can use India’s 24-hour PM2.5 categories, which are not hourly safety limits.

I’m planning cricket practice. Changing the activity changes the outdoor length and the kind of venues and alternatives. For running, it compares times and places — it does not invent a street route, because the forecast is regional.

The map jumps to the place I pick. The app finds the best continuous window, shows average and peak PM2.5, and tells me how far the nearest station is and how old the last reading is.”

### [1:15–1:40] Point at reliability / comparison bits on the same page

“If one place looks cleaner but the station is far away or stale, the app will not call that place definitively better. Nearby places can also share the same regional forecast, so we report a tie instead of inventing a winner. The chart labels the time and the PM2.5 level.”

### [1:40–2:05] Open Recovery

*(Click Recovery.)*

“On Recovery, I can see whether a cleaner period is just a temporary dip, or a longer stretch that stays nearer my comparison level. Missing forecast hours are not treated as cleaner air.”

### [2:05–2:25] Open History

*(Click History.)*

“History shows what pollution usually looks like by hour and weekday. The green line is the typical middle reading. The shaded band is the middle half of past readings. On the heatmap, colour follows the numbers shown. Grey squares mean no reading yet, not clean air.”

### [2:25–2:45] Open Reliability (brief)

*(Click Reliability.)*

“Reliability compares earlier forecasts with later station readings, using unique matched hours. If the station line stays far above the forecast line, the regional forecast was too low. A local adjustment is used only if it helped on later unseen hours. We do not retrain the global model, and we do not invent an accuracy score.”

### [2:45–2:55] Close on Methodology or back to planner

“Built on AWS with EventBridge, Lambda, DynamoDB, and Amplify. Clear Air Window helps you choose a better outdoor window — with evidence, and with clear limits. Lower pollution is not a guarantee of safe air. Thanks.”

---

## Ultra-short backup (if you are running long) — ~90 seconds

“Clear Air Window helps people pick the best time and place for outdoor activity during winter smog.

I choose cricket or running, pick real Delhi NCR places, and the map jumps there. Automatic comparison means I do not need to invent a PM2.5 number. The app uses live station data and forecasts, finds the best continuous window, and shows station distance and reading freshness — because a lower number from a distant stale sensor can be misleading.

Recovery shows whether improvement is temporary or sustained. History shows typical patterns. Reliability explains when the forecast missed the station.

AWS backend, live OpenAQ and Open-Meteo data. Relatively lower pollution is not medical safety. That’s Clear Air Window.”

---

## Click checklist while speaking

1. Activity planner → Running, then cricket / 2 hours → automatic comparison → India Gate + Gurugram → Recommend  
2. Point at window, chart labels, station distance/age, any tie or uncertainty  
3. Recovery  
4. History: hourly chart + heatmap  
5. Reliability: unique hours and forecast vs station gap  
6. End on planner or Methodology  

---

## Words to avoid

- “Safe air” / “healthy to go out”  
- “92% accurate”  
- “We retrained the forecast”  
- “We guarantee cleaner air”
- “Street-level cleanest route”
