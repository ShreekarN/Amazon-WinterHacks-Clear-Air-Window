import dayjs from "dayjs";
import utc from "dayjs/plugin/utc";
import timezone from "dayjs/plugin/timezone";

dayjs.extend(utc);
dayjs.extend(timezone);

export function formatLocal(iso: string | null | undefined, tz = "Asia/Kolkata"): string {
  if (!iso) return "—";
  return dayjs(iso).tz(tz).format("DD MMM, HH:mm");
}

export function formatPm(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  return `${value.toFixed(1)} µg/m³`;
}

export function reliabilityLabel(value: string): string {
  return value.replaceAll("_", " ");
}

export const DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
