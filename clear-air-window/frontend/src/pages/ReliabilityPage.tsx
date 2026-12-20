import {
  Alert,
  Card,
  CardContent,
  FormControl,
  Grid,
  InputLabel,
  MenuItem,
  Select,
  Skeleton,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  Typography,
} from "@mui/material";
import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiGet } from "../api/client";
import { StationReliabilityCard } from "../components/StationReliabilityCard";
import { usePresets } from "../hooks/useAppConfig";
import type { EvaluationResult, ReliabilityAssessment, Station } from "../types";
import { formatLocal, formatPm } from "../utils/format";

export function ReliabilityPage() {
  const presets = usePresets();
  const places = [...(presets.data?.demo_grounds || []), ...(presets.data?.presets || [])];
  const [locationId, setLocationId] = useState("demo-ground-a");
  const location = places.find((row) => row.id === locationId) || places[0];
  const query = useQuery({
    queryKey: ["reliability", location?.id],
    enabled: Boolean(location),
    queryFn: () =>
      apiGet<{
        assessment: ReliabilityAssessment;
        evaluation: EvaluationResult;
        stations: Station[];
        data_mode: string;
      }>("/api/v1/reliability", {
        latitude: location!.latitude,
        longitude: location!.longitude,
      }),
  });
  const evaluation = query.data?.evaluation;
  const pairs = evaluation?.matched_pairs || [];
  const series = pairs.slice(0, 72).map((row) => ({
    time: formatLocal(row.valid_time),
    forecast: row.forecast,
    observation: row.observation,
    error: row.error,
  }));

  return (
    <Stack spacing={2}>
      <Typography variant="h1">How much evidence supports the forecast?</Typography>
      <Typography color="text.secondary">
        Station reliability and forecast-versus-station performance are shown separately. No combined confidence
        percentage is calculated.
      </Typography>
      <FormControl size="small" sx={{ maxWidth: 280 }}>
        <InputLabel>Location</InputLabel>
        <Select label="Location" value={location?.id || ""} onChange={(e) => setLocationId(e.target.value)}>
          {places.map((row) => (
            <MenuItem key={row.id} value={row.id}>
              {row.name}
            </MenuItem>
          ))}
        </Select>
      </FormControl>
      {query.isLoading && <Skeleton height={220} />}
      {query.isError && <Alert severity="error">{(query.error as Error).message}</Alert>}
      {query.data && (
        <Grid container spacing={2}>
          <Grid item xs={12} md={5}>
            <StationReliabilityCard assessment={query.data.assessment} />
          </Grid>
          <Grid item xs={12} md={7}>
            <Card>
              <CardContent>
                <Typography variant="h3">Forecast evaluation</Typography>
                {evaluation?.labelled_demonstration && (
                  <Alert severity="warning" sx={{ mt: 1 }}>
                    Demonstration evaluation fixtures. These are not live forecast verification results.
                  </Alert>
                )}
                {evaluation?.status !== "sufficient_data" && (
                  <Alert severity="info" sx={{ mt: 1 }}>
                    {evaluation?.message ||
                      "Forecast evaluation is collecting data. Insufficient matched historical forecasts are currently available."}
                  </Alert>
                )}
                <Typography sx={{ mt: 1 }}>Matched samples: {evaluation?.sample_count ?? 0}</Typography>
                <Typography>MAE: {evaluation?.mae ?? "—"} µg/m³</Typography>
                <Typography>RMSE: {evaluation?.rmse ?? "—"} µg/m³</Typography>
                <Typography>Mean bias: {evaluation?.mean_bias ?? "—"} µg/m³</Typography>
                <Typography>
                  Underestimation frequency: {evaluation?.underestimation_percentage ?? "—"}
                  {evaluation?.underestimation_percentage != null ? "%" : ""}
                </Typography>
              </CardContent>
            </Card>
          </Grid>
          <Grid item xs={12}>
            <Alert severity="info">
              CAMS global forecasts used for India have coarse geographical resolution, about 45 km. Nearby grounds may
              share identical model values.
            </Alert>
          </Grid>
          <Grid item xs={12}>
            <Card>
              <CardContent>
                <Typography variant="h3">Nearby stations</Typography>
                <Table size="small">
                  <TableHead>
                    <TableRow>
                      <TableCell>Station</TableCell>
                      <TableCell>Distance</TableCell>
                      <TableCell>Latest PM2.5</TableCell>
                      <TableCell>Timestamp</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {query.data.stations.map((station) => (
                      <TableRow key={station.station_id}>
                        <TableCell>{station.name}</TableCell>
                        <TableCell>{station.distance_km} km</TableCell>
                        <TableCell>{formatPm(station.latest_pm25)}</TableCell>
                        <TableCell>{formatLocal(station.measurement_timestamp)}</TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </CardContent>
            </Card>
          </Grid>
          {series.length > 0 && (
            <>
              <Grid item xs={12} md={7}>
                <Card>
                  <CardContent>
                    <Typography variant="h3">Forecast vs observation</Typography>
                    <ResponsiveContainer width="100%" height={280}>
                      <LineChart data={series}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="time" hide />
                        <YAxis />
                        <Tooltip />
                        <Legend />
                        <Line dataKey="forecast" name="Forecast µg/m³" stroke="#2563EB" dot={false} connectNulls={false} />
                        <Line
                          dataKey="observation"
                          name="Observation µg/m³"
                          stroke="#0F766E"
                          dot={false}
                          connectNulls={false}
                        />
                      </LineChart>
                    </ResponsiveContainer>
                  </CardContent>
                </Card>
              </Grid>
              <Grid item xs={12} md={5}>
                <Card>
                  <CardContent>
                    <Typography variant="h3">Signed forecast error</Typography>
                    <ResponsiveContainer width="100%" height={280}>
                      <BarChart data={series}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="time" hide />
                        <YAxis />
                        <Tooltip />
                        <Bar dataKey="error" name="Forecast − observation" fill="#B45309" />
                      </BarChart>
                    </ResponsiveContainer>
                  </CardContent>
                </Card>
              </Grid>
            </>
          )}
          <Grid item xs={12}>
            <Card>
              <CardContent>
                <Typography variant="h3">Lead-time metrics</Typography>
                <Table size="small">
                  <TableHead>
                    <TableRow>
                      <TableCell>Bucket</TableCell>
                      <TableCell>Samples</TableCell>
                      <TableCell>MAE</TableCell>
                      <TableCell>RMSE</TableCell>
                      <TableCell>Bias</TableCell>
                      <TableCell>Status</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {(evaluation?.buckets || []).map((bucket) => (
                      <TableRow key={bucket.lead_time_bucket}>
                        <TableCell>{bucket.lead_time_bucket}</TableCell>
                        <TableCell>{bucket.sample_count}</TableCell>
                        <TableCell>{bucket.mae ?? "—"}</TableCell>
                        <TableCell>{bucket.rmse ?? "—"}</TableCell>
                        <TableCell>{bucket.mean_bias ?? "—"}</TableCell>
                        <TableCell>{bucket.status}</TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </CardContent>
            </Card>
          </Grid>
        </Grid>
      )}
    </Stack>
  );
}
