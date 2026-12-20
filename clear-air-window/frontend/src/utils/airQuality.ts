export const CPCB_PM25_BANDS = [
  { id: "good", label: "Good", range: "0–30", max: 30 },
  { id: "satisfactory", label: "Satisfactory", range: "31–60", max: 60 },
  { id: "moderate", label: "Moderate", range: "61–90", max: 90 },
  { id: "poor", label: "Poor", range: "91–120", max: 120 },
  { id: "very-poor", label: "Very Poor", range: "121–250", max: 250 },
  { id: "severe", label: "Severe", range: "above 250", max: null },
] as const;

export const COMPARISON_MODES = [
  {
    id: "automatic",
    label: "Lowest available pollution",
    hint: "Find the lowest available forecast window without a numerical target.",
    threshold: null,
  },
  {
    id: "good",
    label: "Good reference · up to 30 µg/m³",
    hint: "Prefer windows at or below 30 µg/m³. This uses the CPCB Good 24-hour upper limit as an hourly comparison target.",
    threshold: 30,
  },
  {
    id: "satisfactory",
    label: "Satisfactory reference · up to 60 µg/m³",
    hint: "Prefer windows at or below 60 µg/m³. This uses the CPCB Satisfactory 24-hour upper limit as an hourly comparison target.",
    threshold: 60,
  },
  {
    id: "moderate",
    label: "Moderate reference · up to 90 µg/m³",
    hint: "Prefer windows at or below 90 µg/m³. This uses the CPCB Moderate 24-hour upper limit as an hourly comparison target.",
    threshold: 90,
  },
  {
    id: "poor",
    label: "Poor reference · up to 120 µg/m³",
    hint: "Prefer windows at or below 120 µg/m³. This uses the CPCB Poor 24-hour upper limit as an hourly comparison target.",
    threshold: 120,
  },
  {
    id: "very_poor",
    label: "Very Poor reference · up to 250 µg/m³",
    hint: "Prefer windows at or below 250 µg/m³. This uses the CPCB Very Poor 24-hour upper limit as an hourly comparison target.",
    threshold: 250,
  },
] as const;

export const ACTIVITIES = [
  {
    id: "cricket",
    label: "Cricket practice",
    defaultHours: 2,
    hint: "Compare sports grounds and keep the practice session uninterrupted.",
  },
  {
    id: "running",
    label: "Running",
    defaultHours: 1,
    hint: "Compare running venues, forecast peaks and real pedestrian route distance.",
  },
  {
    id: "walking",
    label: "Walking",
    defaultHours: 1,
    hint: "Compare flexible walking starts, nearby venues and pedestrian routes.",
  },
  {
    id: "event",
    label: "Outdoor event",
    defaultHours: 3,
    hint: "Look for a longer uninterrupted outdoor period and flag forecast increases.",
  },
  {
    id: "other",
    label: "Other",
    defaultHours: 2,
    hint: "Choose duration and places freely.",
  },
] as const;

export function activityMeta(id: string) {
  return ACTIVITIES.find((item) => item.id === id) || ACTIVITIES[4];
}

export function comparisonMeta(id: string) {
  return COMPARISON_MODES.find((item) => item.id === id) || COMPARISON_MODES[0];
}

export function bandForThreshold(value: number) {
  return CPCB_PM25_BANDS.find((band) => band.max != null && value <= band.max) || CPCB_PM25_BANDS[5];
}
