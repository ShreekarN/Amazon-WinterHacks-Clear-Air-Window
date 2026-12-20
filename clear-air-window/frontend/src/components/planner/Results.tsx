import {
  Alert,
  Card,
  CardContent,
  Chip,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  Typography,
} from "@mui/material";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ReferenceArea,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { ActivityWindow, LocationAnalysis, RecommendationResponse } from "../../types";
import { activityMeta } from "../../utils/airQuality";
import { formatLocal, formatPm, reliabilityLabel } from "../../utils/format";

export function RecommendationCard({ data }: { data: RecommendationResponse }) {
  const window = data.recommended_window;
  return (
    <Card sx={{ background: "linear-gradient(180deg, #F0FDFA 0%, #FFFFFF 55%)" }}>
      <CardContent>
        <Stack direction="row" justifyContent="space-between" alignItems="center" flexWrap="wrap" gap={1}>
          <Typography variant="h2">Recommended window</Typography>
          <Chip label={`Observation reliability: ${reliabilityLabel(data.observation_reliability)}`} />
        </Stack>
        {data.recommended_location && (
          <Typography sx={{ mt: 1 }} color="text.secondary">
            {data.recommended_location.name}
            {data.activity_type ? ` · ${activityMeta(data.activity_type).label}` : ""}
          </Typography>
        )}
        {data.recommendation_status === "tied" && (
          <Typography sx={{ mt: 1 }} color="text.secondary">
            Tied places: {(data.tied_locations || []).map((row) => row.name).join(", ") || data.ties.join(", ")}
          </Typography>
        )}
        {data.recommendation_status === "uncertain" && (
          <Alert severity="warning" sx={{ mt: 2 }}>
            Supporting evidence is not strong enough for a definitive place recommendation. The lowest forecast window is
            shown as a comparison only.
          </Alert>
        )}
        {window ? (
          <>
            <Typography variant="h1" sx={{ mt: 1, color: "primary.main" }}>
              {formatLocal(window.start)} – {formatLocal(window.end)}
            </Typography>
            <Typography sx={{ mt: 1 }}>
              Forecast average {formatPm(window.average_pm25)} · peak {formatPm(window.maximum_pm25)}
            </Typography>
          </>
        ) : (
          <Alert severity="warning" sx={{ mt: 2 }}>
            A complete activity window could not be calculated.
          </Alert>
        )}
        {data.threshold_notice && (
          <Alert severity="warning" sx={{ mt: 2 }}>
            {data.threshold_notice} The lowest available window is not described as safe.
          </Alert>
        )}
        {data.ties?.length > 0 && (
          <Alert severity="info" sx={{ mt: 2 }}>
            Forecasts cannot distinguish some venues. Treat the comparison as a tie or insufficient differentiation.
          </Alert>
        )}
        {data.postponement?.suggested && (
          <Alert severity="info" sx={{ mt: 2 }}>
            {data.postponement.reason}
            {data.postponement.outside_selected_range
              ? " This later period is outside the time range you originally selected."
              : ""}
          </Alert>
        )}
        {data.activity_plan?.shorter_duration_alternative && (
          <Alert severity="info" sx={{ mt: 2 }}>
            Shorter alternative: {data.activity_plan.shorter_duration_alternative.location_name || "selected place"} for{" "}
            {data.activity_plan.shorter_duration_alternative.duration_hours} hour(s), forecast average{" "}
            {data.activity_plan.shorter_duration_alternative.average_pm25} µg/m³.
          </Alert>
        )}
        {data.activity_plan?.exposure_proxy_note && (
          <Typography variant="caption" display="block" sx={{ mt: 1 }}>
            {data.activity_plan.exposure_proxy_note}
          </Typography>
        )}
        <Typography variant="caption" display="block" sx={{ mt: 2 }}>
          {data.disclaimer}
        </Typography>
      </CardContent>
    </Card>
  );
}

export function RecommendationExplanation({ data }: { data: RecommendationResponse }) {
  return (
    <Card>
      <CardContent>
        <Typography variant="h3">Why this window</Typography>
        <Stack spacing={1} sx={{ mt: 1.5 }}>
          {data.reasons.map((reason) => (
            <Typography key={reason}>• {reason}</Typography>
          ))}
        </Stack>
        <Typography variant="h3" sx={{ mt: 2 }}>
          Limitations
        </Typography>
        <Stack spacing={1} sx={{ mt: 1 }}>
          {data.limitations.map((item) => (
            <Typography key={item} color="text.secondary">
              • {item}
            </Typography>
          ))}
        </Stack>
      </CardContent>
    </Card>
  );
}

export function ActivityWindowChart({
  analysis,
  threshold,
  activity,
  duration,
}: {
  analysis?: LocationAnalysis;
  threshold?: number;
  activity?: string;
  duration?: number;
}) {
  const hourly = analysis?.forecast.hourly || [];
  const window = analysis?.best_window;
  const chartData = hourly.map((row) => ({
    time: formatLocal(row.valid_time),
    pm25: row.value_ug_m3 ?? row.pm25,
    iso: row.valid_time,
  }));
  const activityLabel = activity ? activityMeta(activity).label : "outdoor activity";
  return (
    <Card>
      <CardContent>
        <Typography variant="h3">Hourly pollution forecast</Typography>
        <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
          PM2.5 is the fine dust in smog. The green line is the forecast dust level for each hour. Lower is
          relatively cleaner. The green shaded block is the suggested {duration || ""}-hour window for {activityLabel}.
          {threshold != null
            ? `The dashed brown line is your comparison level (${threshold} µg/m³).`
            : "Automatic comparison does not draw a hidden PM2.5 cutoff line."}
        </Typography>
        <Typography variant="caption" color="text.secondary" display="block" sx={{ mb: 1 }}>
          Bottom axis: time in India. Left axis: PM2.5 in µg/m³.
        </Typography>
        <ResponsiveContainer width="100%" height={300}>
          <LineChart data={chartData} margin={{ top: 8, right: 16, left: 0, bottom: 8 }}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="time" interval="preserveStartEnd" minTickGap={28} tick={{ fontSize: 11 }} />
            <YAxis width={48} tick={{ fontSize: 11 }} />
            <Tooltip formatter={(value) => [`${value} µg/m³`, "Forecast PM2.5"]} />
            <Legend verticalAlign="top" height={28} />
            {window && (
              <ReferenceArea
                x1={formatLocal(window.start)}
                x2={formatLocal(window.end)}
                fill="#99F6E4"
                fillOpacity={0.35}
              />
            )}
            {threshold != null && <ReferenceLine y={threshold} stroke="#B45309" strokeDasharray="4 4" />}
            <Line type="monotone" dataKey="pm25" name="Forecast PM2.5" stroke="#0F766E" dot={false} strokeWidth={2} />
          </LineChart>
        </ResponsiveContainer>
      </CardContent>
    </Card>
  );
}

export function AlternativeWindowsTable({ windows }: { windows: ActivityWindow[] }) {
  return (
    <Card>
      <CardContent>
        <Typography variant="h3">Alternative windows</Typography>
        <Table size="small" sx={{ mt: 1 }}>
          <TableHead>
            <TableRow>
              <TableCell>Start</TableCell>
              <TableCell>End</TableCell>
              <TableCell>Average</TableCell>
              <TableCell>Peak</TableCell>
              <TableCell>Meets threshold</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {windows.map((row) => (
              <TableRow key={row.start}>
                <TableCell>{formatLocal(row.start)}</TableCell>
                <TableCell>{formatLocal(row.end)}</TableCell>
                <TableCell>{formatPm(row.average_pm25)}</TableCell>
                <TableCell>{formatPm(row.maximum_pm25)}</TableCell>
                <TableCell>{row.meets_threshold ? "Yes" : "No"}</TableCell>
              </TableRow>
            ))}
            {windows.length === 0 && (
              <TableRow>
                <TableCell colSpan={5}>No alternative complete windows were available.</TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </CardContent>
    </Card>
  );
}

export function LocationComparisonTable({ rows }: { rows: Record<string, unknown>[] }) {
  return (
    <Card>
      <CardContent>
        <Typography variant="h3">Location comparison</Typography>
        <Table size="small" sx={{ mt: 1 }}>
          <TableHead>
            <TableRow>
              <TableCell>Location</TableCell>
              <TableCell>Best forecast average</TableCell>
              <TableCell>Station PM2.5</TableCell>
              <TableCell>Distance</TableCell>
              <TableCell>Freshness</TableCell>
              <TableCell>Reliability</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {rows.map((row) => (
              <TableRow key={String(row.location_id)}>
                <TableCell>{String(row.name)}</TableCell>
                <TableCell>{formatPm(row.best_average_pm25 as number)}</TableCell>
                <TableCell>{formatPm(row.observation_pm25 as number)}</TableCell>
                <TableCell>{row.distance_km == null ? "—" : `${row.distance_km} km`}</TableCell>
                <TableCell>
                  {row.reading_age_minutes == null ? "—" : `${Math.round(Number(row.reading_age_minutes))} min`}
                </TableCell>
                <TableCell>{String(row.observation_reliability || "unavailable")}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </CardContent>
    </Card>
  );
}
