export const CPCB_PM25_BANDS = [
  { id: "good", label: "Good", range: "0–30", max: 30 },
  { id: "satisfactory", label: "Satisfactory", range: "31–60", max: 60 },
  { id: "moderate", label: "Moderate", range: "61–90", max: 90 },
  { id: "poor", label: "Poor", range: "91–120", max: 120 },
  { id: "very-poor", label: "Very Poor", range: "121–250", max: 250 },
  { id: "severe", label: "Severe", range: "above 250", max: 1000 },
] as const;

export const COMPARISON_MODES = [
  {
    id: "automatic",
    label: "Find the lowest available window",
    hint: "No PM2.5 number is required. The app compares complete windows and shows the lowest available forecast.",
  },
  {
    id: "stricter",
    label: "Stricter comparison (60 µg/m³)",
    hint: "Prefer windows that stay at or below 60 µg/m³ for the whole activity. This follows the top of the CPCB Satisfactory 24-hour band. It is not an hourly safety limit.",
  },
  {
    id: "custom",
    label: "Custom PM2.5 comparison",
    hint: "Type your own comparison number. Invalid, empty, negative or out-of-range values cannot be submitted.",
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
    hint: "Running compares parks and venues, highlights the forecast peak during the run, and can offer a shorter hour. It is not a street-by-street route.",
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
  return CPCB_PM25_BANDS.find((band) => value <= band.max) || CPCB_PM25_BANDS[5];
}

export function parsePm25Input(raw: string): { ok: true; value: number } | { ok: false; message: string } {
  const text = raw.trim();
  if (!text) return { ok: false, message: "Enter a PM2.5 number, or switch back to automatic comparison." };
  const parsed = Number(text);
  if (!Number.isFinite(parsed)) return { ok: false, message: "PM2.5 must be a real number." };
  if (parsed <= 0) return { ok: false, message: "PM2.5 comparison must be greater than 0." };
  if (parsed > 1000) return { ok: false, message: "PM2.5 comparison must be 1000 µg/m³ or lower." };
  return { ok: true, value: parsed };
}
