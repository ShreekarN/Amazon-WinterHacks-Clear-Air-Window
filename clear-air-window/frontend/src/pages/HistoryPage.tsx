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
import { DAYS, formatPm } from "../utils/format";

export function HistoryPage() {
  const presets = usePresets();
  const places = [...(presets.data?.demo_grounds || []), ...(presets.data?.presets || [])];
  const [locationId, setLocationId] = useState("demo-ground-a");
  const [days, setDays] = useState(30);
  const location = places.find((row) => row.id === locationId) || places[0];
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
    median: row.sufficient ? row.median : null,
    mean: row.sufficient ? row.mean : null,
    p25: row.sufficient ? row.p25 : null,
    p75: row.sufficient ? row.p75 : null,
    samples: row.sample_count,
  }));

  return (
    <Stack spacing={2}>
      <Typography variant="h1">When is pollution typically lower?</Typography>
      <Typography color="text.secondary">
        Historical patterns use actual station observations, grouped in local time. Missing cells are left empty rather
        than filled with zero.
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
            {places.map((row) => (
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
      {data && (
        <Grid container spacing={2}>
          <Grid item xs={12} md={4}>
            <Card>
              <CardContent>
                <Typography variant="h3">Coverage</Typography>
                <Typography variant="h1" color="primary">
                  {data.coverage_percentage}%
                </Typography>
                <Typography color="text.secondary">{data.observation_count} hourly observations</Typography>
              </CardContent>
            </Card>
          </Grid>
          <Grid item xs={12} md={4}>
            <Card>
              <CardContent>
                <Typography variant="h3">Typical hours</Typography>
                <Typography>Lowest: {data.lowest_typical_hour ? `${data.lowest_typical_hour.hour_of_day}:00` : "insufficient"}</Typography>
                <Typography>
                  Highest: {data.highest_typical_hour ? `${data.highest_typical_hour.hour_of_day}:00` : "insufficient"}
                </Typography>
                <Typography color="text.secondary">
                  Median {formatPm(data.lowest_typical_hour?.median)} to {formatPm(data.highest_typical_hour?.median)}
                </Typography>
              </CardContent>
            </Card>
          </Grid>
          <Grid item xs={12} md={4}>
            <Card>
              <CardContent>
                <Typography variant="h3">Current vs history</Typography>
                <Typography sx={{ mt: 1 }}>{(data.anomaly || "insufficient_history").replaceAll("_", " ")}</Typography>
              </CardContent>
            </Card>
          </Grid>
          <Grid item xs={12}>
            <Card>
              <CardContent>
                <Typography variant="h3">Hourly median and interquartile range</Typography>
                <ResponsiveContainer width="100%" height={300}>
                  <ComposedChart data={hourly}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="hour" />
                    <YAxis />
                    <Tooltip />
                    <Legend />
                    <Area dataKey="p75" stroke="none" fill="#99F6E4" name="P75" />
                    <Area dataKey="p25" stroke="none" fill="#F8FAFC" name="P25" />
                    <Line dataKey="median" stroke="#0F766E" name="Median PM2.5" dot={false} connectNulls={false} />
                    <Line dataKey="mean" stroke="#2563EB" name="Mean PM2.5" dot={false} connectNulls={false} />
                  </ComposedChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>
          </Grid>
          <Grid item xs={12}>
            <Card>
              <CardContent>
                <Typography variant="h3">Weekly pattern heatmap</Typography>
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
                          const cell = data.heatmap.find((item) => item.day_of_week === dow && item.hour_of_day === hour);
                          const value = cell?.sufficient ? cell.median : null;
                          const intensity = value == null ? 0 : Math.min(1, value / 160);
                          return (
                            <Box
                              key={`${dow}-${hour}`}
                              title={value == null ? "Insufficient samples" : `${value} µg/m³`}
                              sx={{
                                height: 22,
                                borderRadius: 0.5,
                                bgcolor: value == null ? "#E2E8F0" : `rgba(15, 118, 110, ${0.15 + intensity * 0.75})`,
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
