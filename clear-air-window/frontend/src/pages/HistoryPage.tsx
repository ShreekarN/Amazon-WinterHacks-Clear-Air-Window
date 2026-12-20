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
  Tooltip,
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
  Tooltip as ChartTooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiGet } from "../api/client";
import { CHART_MARGIN, axisTitle, heatmapColor } from "../components/charts/chartUtils";
import { usePresets } from "../hooks/useAppConfig";
import type { HistorySummary } from "../types";
import { DAYS, formatHour12, formatLocal, formatPm } from "../utils/format";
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
  const heatmapDisplayed = (data?.heatmap || [])
    .map((item) => item.display_median ?? item.median ?? item.mean)
    .filter((item): item is number => item != null);
  const hourly = (data?.hourly || []).map((row) => ({
    hour: formatHour12(row.hour_of_day),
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
                <Typography>Usually lowest: {data.lowest_typical_hour ? formatHour12(data.lowest_typical_hour.hour_of_day) : "not enough history"}</Typography>
                <Typography>
                  Usually highest: {data.highest_typical_hour ? formatHour12(data.highest_typical_hour.hour_of_day) : "not enough history"}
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
                <ResponsiveContainer width="100%" height={360}>
                  <ComposedChart data={hourly} margin={CHART_MARGIN}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="hour" interval="preserveStartEnd" minTickGap={16} tick={{ fontSize: 11 }} label={axisTitle("Hour of day (IST)", "x")} />
                    <YAxis width={92} tick={{ fontSize: 11 }} label={axisTitle("PM2.5 (µg/m³)", "y")} />
                    <ChartTooltip
                      formatter={(value, name) => [
                        value == null ? "Missing" : `${value} µg/m³`,
                        String(name),
                      ]}
                      labelFormatter={(label, payload) => {
                        const row = payload?.[0]?.payload as { samples?: number; limited?: boolean } | undefined;
                        const samples = row?.samples == null ? "" : ` · ${row.samples} observations`;
                        const limited = row?.limited ? " · limited history" : "";
                        return `${label}${samples}${limited}`;
                      }}
                    />
                    <Legend verticalAlign="top" height={36} />
                    <Area dataKey="iqr" stroke="none" fill="#99F6E4" name="Middle 50% of historical readings" connectNulls={false} />
                    <Line dataKey="median" stroke="#0F766E" name="Historical median" dot={false} connectNulls={false} />
                    <Line dataKey="mean" stroke="#2563EB" name="Historical average" dot={false} connectNulls={false} />
                  </ComposedChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>
          </Grid>
          <Grid item xs={12}>
            <Card>
              <CardContent>
                <Typography variant="h3">Weekly pattern heatmap</Typography>
                <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap" sx={{ mt: 1, mb: 1 }}>
                  {data.heatmap_scale &&
                    [0, 0.25, 0.5, 0.75, 1].map((step) => {
                      const value = data.heatmap_scale!.min + step * (data.heatmap_scale!.max - data.heatmap_scale!.min);
                      return (
                        <Stack key={step} direction="row" spacing={0.5} alignItems="center">
                          <Box
                            sx={{
                              width: 16,
                              height: 16,
                              borderRadius: 0.5,
                              bgcolor: heatmapColor(value, data.heatmap_scale!.min, data.heatmap_scale!.max),
                            }}
                          />
                          <Typography variant="caption">{value.toFixed(0)} µg/m³</Typography>
                        </Stack>
                      );
                    })}
                  <Box
                    sx={{
                      width: 16,
                      height: 16,
                      bgcolor: data.heatmap_scale
                        ? heatmapColor(
                            (data.heatmap_scale.min + data.heatmap_scale.max) / 2,
                            data.heatmap_scale.min,
                            data.heatmap_scale.max,
                          )
                        : "#F59E0B",
                      borderRadius: 0.5,
                      opacity: 0.55,
                    }}
                  />
                  <Typography variant="caption">Limited history</Typography>
                  <Box sx={{ width: 16, height: 16, bgcolor: "#E2E8F0", borderRadius: 0.5 }} />
                  <Typography variant="caption">No reading yet · not clean air</Typography>
                </Stack>
                {heatmapTip && (
                  <Typography variant="body2" sx={{ mt: 1 }}>
                    {heatmapTip}
                  </Typography>
                )}
                <Box sx={{ overflowX: "auto", mt: 1, display: "flex", gap: 1 }}>
                  <Typography
                    variant="body2"
                    sx={{ writingMode: "vertical-rl", transform: "rotate(180deg)", alignSelf: "center", fontWeight: 700 }}
                  >
                    Day of week
                  </Typography>
                  <Box
                    sx={{
                      display: "grid",
                      gridTemplateColumns: "64px repeat(24, minmax(28px, 1fr))",
                      gap: "2px",
                      minWidth: 760,
                      flex: 1,
                    }}
                  >
                    <Box />
                    {Array.from({ length: 24 }).map((_, hour) => (
                      <Typography key={hour} variant="caption" align="center">
                        {formatHour12(hour, true)}
                      </Typography>
                    ))}
                    {DAYS.map((label, dow) => (
                      <Box key={label} sx={{ display: "contents" }}>
                        <Typography variant="caption">{label}</Typography>
                        {Array.from({ length: 24 }).map((_, hour) => {
                          const cell = (data.heatmap || []).find((item) => item.day_of_week === dow && item.hour_of_day === hour);
                          const value = cell?.display_median ?? cell?.median ?? (cell?.sample_count ? cell.mean : null);
                          const scaleMin = data.heatmap_scale?.min ?? 0;
                          const fallbackMax = heatmapDisplayed.length ? Math.max(...heatmapDisplayed) : scaleMin + 1;
                          const scaleMax = Math.max(data.heatmap_scale?.max ?? fallbackMax, scaleMin + 1);
                          const limited = Boolean(cell?.limited || (value != null && !cell?.sufficient));
                          const tip =
                            value == null
                              ? `${label} ${formatHour12(hour)} · no reading yet`
                              : `${label} ${formatHour12(hour)} · median ${Number(value).toFixed(0)} µg/m³ · ${cell?.sample_count ?? 0} observations · ${cell?.distinct_days ?? 0} days${limited ? " · limited history" : ""}`;
                          return (
                            <Tooltip key={`${dow}-${hour}`} title={tip}>
                              <Box
                                onClick={() => setHeatmapTip(tip)}
                                sx={{
                                  height: 22,
                                  borderRadius: 0.5,
                                  opacity: limited ? 0.55 : 1,
                                  bgcolor:
                                    value == null
                                      ? "#E2E8F0"
                                      : heatmapColor(Number(value), scaleMin, scaleMax),
                                  cursor: "pointer",
                                }}
                              />
                            </Tooltip>
                          );
                        })}
                      </Box>
                    ))}
                  </Box>
                </Box>
                <Typography variant="body2" display="block" align="center" sx={{ mt: 1, fontWeight: 700 }}>
                  Hour of day (IST)
                </Typography>
              </CardContent>
            </Card>
          </Grid>
        </Grid>
      )}
    </Stack>
  );
}
