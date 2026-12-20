# Clear Air Window — under 3 minute video narration

**App to show:** https://main.d1anw8g8n7whsm.amplifyapp.com/  
**Target length:** about 2 minutes 30 seconds (stay under 3:00)  
**Tip:** hard-refresh once, then start recording. Speak calmly. Click while you talk.

---

## Full script (say this)

### [0:00–0:25] Open the home page — Activity planner

“Hi — this is Clear Air Window. During winter smog, people need to know when and where outdoor activity is relatively better — but one AQI number is not enough. The hard part is unreliable data: a nearby fresh station versus a distant reading from hours ago.”

### [0:25–1:15] Run a recommendation

*(Click Running, show duration becomes 1 hour. Switch back to Cricket practice, 2 hours. Choose Low air pollution up to 60. Add India Gate, then Leisure Valley Gurugram — the map should jump. Click Recommend.)*

“I don’t need to know what a PM2.5 number means. The app explains it as fine dust in smog, and offers simple levels: low, medium, high, or very high winter smog for Delhi NCR.

I’m planning cricket practice. Changing the activity changes the outdoor length and the suggested window. For running, it compares times and places — it does not invent a street route, because the forecast is regional.

The map jumps to the place I pick. The app finds the best continuous window, shows average and peak PM2.5, and tells me how far the nearest station is and how old the last reading is.”

### [1:15–1:40] Point at reliability / comparison bits on the same page

“If one place looks cleaner but the station is far away or stale, the app warns me not to trust that comparison. Nearby places can also share the same regional forecast, so we don’t fake local differences. The chart labels the time and the PM2.5 level, and marks my comparison line.”

### [1:40–2:05] Open Recovery

*(Click Recovery.)*

“On Recovery, I can see whether a cleaner period is just a temporary dip, or a longer stretch that stays nearer my comparison level — so I know whether to go now or wait.”

### [2:05–2:25] Open History

*(Click History.)*

“History shows what pollution usually looks like by hour and weekday. The green line is the typical middle reading. The shaded band is the middle half of past readings. On the heatmap, darker green means higher typical dust. Grey squares mean no reading yet, not clean air.”

### [2:25–2:45] Open Reliability (brief)

*(Click Reliability.)*

“Reliability compares earlier forecasts with later station readings. If the station line stays far above the forecast line, the regional forecast was too low. We show that gap honestly. We do not retrain the global model, and we do not invent an accuracy score.”

### [2:45–2:55] Close on Methodology or back to planner

“Built on AWS with EventBridge, Lambda, DynamoDB, and Amplify. Clear Air Window helps you choose a better outdoor window — with evidence, and with clear limits. Lower pollution is not a guarantee of safe air. Thanks.”

---

## Ultra-short backup (if you are running long) — ~90 seconds

“Clear Air Window helps people pick the best time and place for outdoor activity during winter smog.

I choose cricket or running, pick real Delhi NCR places, and the map jumps there. Simple pollution levels replace expert PM2.5 numbers. The app uses live station data and forecasts, finds the best continuous window, and shows station distance and reading freshness — because a lower number from a distant stale sensor can be misleading.

Recovery shows whether improvement is temporary or sustained. History shows typical patterns. Reliability explains when the forecast missed the station.

AWS backend, live OpenAQ and Open-Meteo data. Relatively lower pollution is not medical safety. That’s Clear Air Window.”

---

## Click checklist while speaking

1. Activity planner → Running, then cricket / 2 hours → Low air pollution → India Gate + Gurugram → Recommend  
2. Point at window, chart labels, station distance/age  
3. Recovery  
4. History: hourly chart + heatmap  
5. Reliability: forecast vs station gap  
6. End on planner or Methodology  

---

## Words to avoid

- “Safe air” / “healthy to go out”  
- “92% accurate”  
- “We retrained the forecast”  
- “We guarantee cleaner air”
