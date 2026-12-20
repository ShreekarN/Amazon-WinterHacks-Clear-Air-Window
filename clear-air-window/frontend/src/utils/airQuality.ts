export const CPCB_PM25_BANDS = [
  {
    id: "low",
    label: "Low air pollution",
    max: 60,
    range: "up to 60",
    cpcb: "Good to Satisfactory",
    hint: "Use this if you want a stricter comparison. In Delhi NCR winter, many hours are still above this.",
  },
  {
    id: "medium",
    label: "Medium air pollution",
    max: 90,
    range: "up to 90",
    cpcb: "Moderate",
    hint: "A middle comparison level based on India’s 24-hour Moderate category.",
  },
  {
    id: "high",
    label: "High air pollution",
    max: 120,
    range: "up to 120",
    cpcb: "Poor",
    hint: "A looser comparison level. Readings above 90 are already in the Poor category.",
  },
  {
    id: "very-high",
    label: "Very high winter smog",
    max: 250,
    range: "up to 250",
    cpcb: "Very Poor",
    hint: "Useful in Delhi NCR winter, when PM2.5 is often well above 120. This is still not a safety guarantee.",
  },
] as const;

export const ACTIVITIES = [
  {
    id: "cricket",
    label: "Cricket practice",
    defaultHours: 2,
    hint: "Cricket practice usually needs a continuous 2-hour outdoor window.",
  },
  {
    id: "running",
    label: "Running",
    defaultHours: 1,
    hint: "A typical run is about 1 hour. The app picks the cleaner continuous hour, not a street-by-street route.",
  },
  {
    id: "walking",
    label: "Walking",
    defaultHours: 1,
    hint: "A typical walk is about 1 hour. Shorter outdoor time usually means less exposure than a long session.",
  },
  {
    id: "event",
    label: "Outdoor event",
    defaultHours: 3,
    hint: "Outdoor events often last several hours, so the app looks for a longer continuous window.",
  },
  {
    id: "other",
    label: "Other",
    defaultHours: 2,
    hint: "Choose how long you will be outdoors. The app then finds the cleaner continuous window of that length.",
  },
] as const;

export function activityMeta(id: string) {
  return ACTIVITIES.find((item) => item.id === id) || ACTIVITIES[4];
}

export function bandForThreshold(value: number) {
  return CPCB_PM25_BANDS.find((band) => band.max === value) || null;
}
