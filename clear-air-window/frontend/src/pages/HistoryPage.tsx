import {
  Alert,
  Box,
  Card,
  CardContent,
  FormControl,
  Grid,
  InputLabel,
  MenuItem,
  Select,
  Skeleton,
  Stack,
  Typography,
} from "@mui/material";
import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import {
  Area,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiGet } from "../api/client";
import { usePresets } from "../hooks/useAppConfig";
import type { HistorySummary } from "../types";
import { DAYS, formatLocal, formatPm } from "../utils/format";
import { allPlaces, DEFAULT_PLACE_ID, resolvePlace } from "../utils/places";

export function HistoryPage() {
  const presets = usePresets();
  const places = allPlaces(presets.data);
  const [locationId, setLocationId] = useState(DEFAULT_PLACE_ID);
  const [days, setDays] = useState(30);
  const [heatmapTip, setHeatmapTip] = useState<string | null>(null);
  const location = resolvePlace(places, locationId);
  const query = useQuery({
    queryKey: ["history", location?.id, days],
    enabled: Boolean(location),
    queryFn: () =>
      apiGet<HistorySummary>("/api/v1/history/patterns", {
        latitude: location!.latitude,
        longitude: location!.longitude,
        days,
        timezone: "Asia/Kolkata",
      }),
  });
  const data = query.data;
  const hourly = (data?.hourly || []).map((row) => ({
    hour: `${row.hour_of_day}:00`,
    median: row.median,
    mean: row.mean,
    p25: row.p25,
    p75: row.p75,
    iqr: row.p25 != null && row.p75 != null ? [row.p25, row.p75] : null,
    samples: row.sample_count,
    limited: !row.sufficient,
  }));

  return (
    <Stack spacing={2}>
      <Typography variant="h1">When is pollution typically lower?</Typography>
      <Typography color="text.secondary">
        Historical patterns use actual station observations, grouped in local time. Missing cells are left empty rather
        than filled with zero.
        {data?.station?.name ? ` These charts use ${data.station.name}.` : ""}
      </Typography>
      <Stack direction="row" spacing={1.5}>
        <FormControl size="small" sx={{ minWidth: 240 }}>
          <InputLabel id="history-location-label">Location</InputLabel>
          <Select
            labelId="history-location-label"
            label="Location"
            value={location?.id || ""}
            onChange={(e) => setLocationId(e.target.value)}
          >
            {(places.length ? places : [location]).map((row) => (
              <MenuItem key={row.id} value={row.id}>
                {row.name}
              </MenuItem>
            ))}
          </Select>
        </FormControl>
        <FormControl size="small" sx={{ minWidth: 140 }}>
          <InputLabel id="history-period-label">Period</InputLabel>
          <Select
            labelId="history-period-label"
            label="Period"
            value={days}
            onChange={(e) => setDays(Number(e.target.value))}
          >
            {[7, 30, 90].map((value) => (
              <MenuItem key={value} value={value}>
                {value} days
              </MenuItem>
            ))}
          </Select>
        </FormControl>
      </Stack>
      {query.isLoading && <Skeleton height={240} />}
      {query.isError && <Alert severity="error">{(query.error as Error).message}</Alert>}
      {data?.warning && <Alert severity="warning">{data.warning}</Alert>}
      {data?.history_station_differs_from_nearest && (
        <Alert severity="info">
          History uses {data.station?.name || "a nearby station"} because it has stronger hourly coverage.
          {data.nearest_current_station_name
            ? ` Current readings use ${data.nearest_current_station_name}.`
            : " That station can differ from the nearest current reading."}
        </Alert>
      )}
      {data?.pm25_24h_category && (
        <Alert severity="info">
          Last 24-hour station average: {formatPm(data.pm25_24h_average)} · CPCB PM2.5 category{" "}
          {data.pm25_24h_category.label}. This is not the overall official AQI.
        </Alert>
      )}
      {data && (
        <Grid container spacing={2}>
          <Grid item xs={12} md={4}>
            <Card>
              <CardContent>
                <Typography variant="h3">Coverage</Typography>
                <Typography variant="h1" color="primary">
                  {data.coverage_percentage}%
                </Typography>
                <Typography color="text.secondary">
                  {data.observation_count} unique hourly observations
                  {data.coverage_status ? ` · ${data.coverage_status} coverage` : ""}
                </Typography>
                {data.period_start && (
                  <Typography variant="caption" display="block">
                    Period used: {formatLocal(data.period_start)} to {formatLocal(data.period_end)}
                  </Typography>
                )}
              </CardContent>
            </Card>
          </Grid>
          <Grid item xs={12} md={4}>
            <Card>
              <CardContent>
                <Typography variant="h3">Typical hours</Typography>
                <Typography>Usually lowest: {data.lowest_typical_hour ? `${data.lowest_typical_hour.hour_of_day}:00` : "not enough history"}</Typography>
                <Typography>
                  Usually highest: {data.highest_typical_hour ? `${data.highest_typical_hour.hour_of_day}:00` : "not enough history"}
                </Typography>
                <Typography color="text.secondary">
                  Typical PM2.5 {formatPm(data.lowest_typical_hour?.median)} to {formatPm(data.highest_typical_hour?.median)}
                </Typography>
              </CardContent>
            </Card>
          </Grid>
          <Grid item xs={12} md={4}>
            <Card>
              <CardContent>
                <Typography variant="h3">Today compared with usual</Typography>
                <Typography sx={{ mt: 1 }}>
                  {(data.anomaly || "insufficient_history") === "insufficient_history"
                    ? "Not enough past readings yet to compare today with a usual range."
                    : (data.anomaly || "").replaceAll("_", " ")}
                </Typography>
              </CardContent>
            </Card>
          </Grid>
          <Grid item xs={12}>
            <Card>
              <CardContent>
                <Typography variant="h3">Typical pollution by hour of day</Typography>
                <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
                  PM2.5 is the fine dust in smog. The green line is the median: the middle past reading for that hour.
                  Half of the old readings sat above it and half sat below it. The shaded band is the middle half of
                  those past readings. A narrow band means that hour was usually similar from day to day.
                </Typography>
                <Typography variant="caption" color="text.secondary" display="block" sx={{ mb: 1 }}>
                  Bottom axis: hour of day in India time. Left axis: PM2.5 in µg/m³.
                </Typography>
                <ResponsiveContainer width="100%" height={320}>
                  <ComposedChart data={hourly} margin={{ top: 8, right: 16, left: 0, bottom: 8 }}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="hour" interval={1} tick={{ fontSize: 11 }} />
                    <YAxis width={48} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Legend verticalAlign="top" height={36} />
                    <Area dataKey="iqr" stroke="none" fill="#99F6E4" name="Middle half of past readings" />
                    <Line dataKey="median" stroke="#0F766E" name="Typical (median) PM2.5" dot={false} connectNulls={false} />
                    <Line dataKey="mean" stroke="#2563EB" name="Average PM2.5" dot={false} connectNulls={false} />
                  </ComposedChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>
          </Grid>
          <Grid item xs={12}>
            <Card>
              <CardContent>
                <Typography variant="h3">Weekly pattern heatmap</Typography>
                <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
                  Each square is one weekday and hour. Darker green means a higher typical PM2.5. Faded squares still
                  have a reading, but from fewer days, so treat them as limited history. Grey squares have no reading
                  yet. Grey does not mean clean air. Hover or tap a square to see the weekday, hour, median, observation
                  count and whether the history is limited.
                </Typography>
                <Typography variant="caption" color="text.secondary" display="block" sx={{ mt: 1 }}>
                  Columns: hour of day, 0 to 23. Rows: weekday.
                </Typography>
                <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap" sx={{ mt: 1, mb: 1 }}>
                  <Typography variant="caption">
                    Lower {data.heatmap_scale ? `${data.heatmap_scale.min}` : ""} µg/m³
                  </Typography>
                  <Box sx={{ width: 80, height: 10, borderRadius: 1, background: "linear-gradient(90deg, #CCFBF1, #0F766E)" }} />
                  <Typography variant="caption">
                    Higher {data.heatmap_scale ? `${data.heatmap_scale.max}` : ""} µg/m³
                  </Typography>
                  <Box sx={{ width: 16, height: 16, bgcolor: "rgba(15, 118, 110, 0.35)", borderRadius: 0.5, opacity: 0.55 }} />
                  <Typography variant="caption">Limited history</Typography>
                  <Box sx={{ width: 16, height: 16, bgcolor: "#E2E8F0", borderRadius: 0.5 }} />
                  <Typography variant="caption">No reading yet</Typography>
                </Stack>
                <Typography variant="caption" color="text.secondary" display="block">
                  The colour scale follows the numbers actually shown. A lighter square is relatively lower, not automatically
                  safe.
                </Typography>
                {heatmapTip && (
                  <Typography variant="body2" sx={{ mt: 1 }}>
                    {heatmapTip}
                  </Typography>
                )}
                <Box sx={{ overflowX: "auto", mt: 1 }}>
                  <Box
                    sx={{
                      display: "grid",
                      gridTemplateColumns: "64px repeat(24, minmax(28px, 1fr))",
                      gap: "2px",
                      minWidth: 760,
                    }}
                  >
                    <Box />
                    {Array.from({ length: 24 }).map((_, hour) => (
                      <Typography key={hour} variant="caption" align="center">
                        {hour}
                      </Typography>
                    ))}
                    {DAYS.map((label, dow) => (
                      <Box key={label} sx={{ display: "contents" }}>
                        <Typography variant="caption">{label}</Typography>
                        {Array.from({ length: 24 }).map((_, hour) => {
                          const cell = (data.heatmap || []).find((item) => item.day_of_week === dow && item.hour_of_day === hour);
                          const value = cell?.display_median ?? cell?.median ?? (cell?.sample_count ? cell.mean : null);
                          const scaleMin = data.heatmap_scale?.min ?? 0;
                          const scaleMax = Math.max(data.heatmap_scale?.max ?? 160, scaleMin + 1);
                          const intensity =
                            value == null ? 0 : Math.min(1, Math.max(0, (Number(value) - scaleMin) / (scaleMax - scaleMin)));
                          const limited = Boolean(cell?.limited || (value != null && !cell?.sufficient));
                          const tip =
                            value == null
                              ? `${label} ${hour}:00 · no reading yet`
                              : `${label} ${hour}:00 · median ${Number(value).toFixed(0)} µg/m³ · ${cell?.sample_count ?? 0} observations · ${cell?.distinct_days ?? 0} days${limited ? " · limited history" : ""}`;
                          return (
                            <Box
                              key={`${dow}-${hour}`}
                              title={tip}
                              onClick={() => setHeatmapTip(tip)}
                              sx={{
                                height: 22,
                                borderRadius: 0.5,
                                opacity: limited ? 0.55 : 1,
                                bgcolor: value == null ? "#E2E8F0" : `rgba(15, 118, 110, ${0.15 + intensity * 0.75})`,
                                cursor: "pointer",
                              }}
                            />
                          );
                        })}
                      </Box>
                    ))}
                  </Box>
                </Box>
              </CardContent>
            </Card>
          </Grid>
        </Grid>
      )}
    </Stack>
  );
}
