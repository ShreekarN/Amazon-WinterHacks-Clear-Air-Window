import dayjs, { type Dayjs } from "dayjs";

/** Showcase window used by DEMO_VALUES.txt: 20 Dec 2026, 3:00 PM to 21 Dec 2026, 1:00 AM IST. */
export const SHOWCASE_EARLIEST_ISO = "2026-12-20T15:00:00+05:30";
export const SHOWCASE_LATEST_ISO = "2026-12-21T01:00:00+05:30";

export function defaultPlannerWindow(now: Dayjs = dayjs()): { start: Dayjs; end: Dayjs } {
  const start = dayjs(SHOWCASE_EARLIEST_ISO);
  const end = dayjs(SHOWCASE_LATEST_ISO);
  if (end.isAfter(now)) {
    return { start, end };
  }
  const fallbackStart = now.minute(0).second(0).millisecond(0);
  return { start: fallbackStart, end: fallbackStart.add(10, "hour") };
}
