import dayjs from "dayjs";
import utc from "dayjs/plugin/utc";
import timezone from "dayjs/plugin/timezone";

dayjs.extend(utc);
dayjs.extend(timezone);

export function formatLocal(iso: string | null | undefined, tz = "Asia/Kolkata"): string {
  if (!iso) return "—";
  return dayjs(iso).tz(tz).format("DD MMM, h:mm A");
}

export function formatHour12(hour: number | null | undefined, compact = false): string {
  if (hour == null || Number.isNaN(hour)) return "—";
  const normalized = ((Math.trunc(hour) % 24) + 24) % 24;
  const suffix = normalized < 12 ? "AM" : "PM";
  const twelve = normalized % 12 === 0 ? 12 : normalized % 12;
  return compact ? `${twelve}${suffix}` : `${twelve}:00 ${suffix}`;
}

export function formatPm(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  return `${value.toFixed(1)} µg/m³`;
}

export function reliabilityLabel(value: string): string {
  return value.replaceAll("_", " ");
}

export const DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
