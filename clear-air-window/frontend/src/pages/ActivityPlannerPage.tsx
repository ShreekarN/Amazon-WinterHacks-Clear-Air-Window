import { Alert, Box, Button, Card, CardContent, Grid, Skeleton, Snackbar, Stack, Typography } from "@mui/material";
import { LocalizationProvider } from "@mui/x-date-pickers/LocalizationProvider";
import { AdapterDayjs } from "@mui/x-date-pickers/AdapterDayjs";
import { useMutation } from "@tanstack/react-query";
import { useEffect, useMemo, useState } from "react";
import { apiPost } from "../api/client";
import { LocationMap } from "../components/LocationMap";
import {
  ActivityDurationSelector,
  ActivitySpecificControls,
  ActivityTypeSelector,
  LocationSelector,
  PollutionThresholdSelector,
  TimeWindowPicker,
} from "../components/planner/Controls";
import {
  ActivityWindowChart,
  AlternativeWindowsTable,
  LocationComparisonTable,
  RecommendationCard,
  RecommendationExplanation,
} from "../components/planner/Results";
import { ActivityWorkflow } from "../components/planner/ActivityWorkflow";
import { StationReliabilityCard } from "../components/StationReliabilityCard";
import { useAppConfig, usePresets } from "../hooks/useAppConfig";
import type { CandidateLocation, RecommendationResponse } from "../types";
import { activityMeta, comparisonMeta } from "../utils/airQuality";
import { allPlaces } from "../utils/places";
import { formatLocal } from "../utils/format";
import { defaultPlannerWindow } from "../utils/plannerWindow";

export function ActivityPlannerPage() {
  const config = useAppConfig();
  const presets = usePresets();
  const [activity, setActivity] = useState("cricket");
  const [duration, setDuration] = useState(2);
  const [comparisonMode, setComparisonMode] = useState("automatic");
  const [preferredRouteKm, setPreferredRouteKm] = useState(5);
  const threshold = comparisonMeta(comparisonMode).threshold;
  const [start, setStart] = useState(() => defaultPlannerWindow().start);
  const [end, setEnd] = useState(() => defaultPlannerWindow().end);
  const [selected, setSelected] = useState<CandidateLocation[]>([]);
  const [focused, setFocused] = useState<CandidateLocation | null>(null);
  const [lat, setLat] = useState("28.6129");
  const [lon, setLon] = useState("77.2295");
  const [error, setError] = useState<string | null>(null);
  const [resultKey, setResultKey] = useState<string | null>(null);

  const inputKey = useMemo(
    () =>
      JSON.stringify({
        selected: selected.map((row) => row.id),
        activity,
        duration,
        comparisonMode,
        threshold,
        preferredRouteKm: activity === "running" ? preferredRouteKm : null,
        start: start.isValid() ? start.toISOString() : "invalid-start",
        end: end.isValid() ? end.toISOString() : "invalid-end",
      }),
    [selected, activity, duration, comparisonMode, threshold, preferredRouteKm, start, end],
  );

  const mutation = useMutation({
    mutationFn: () =>
      apiPost<RecommendationResponse>("/api/v1/recommendations", {
        locations: selected,
        activity_type: activity,
        duration_hours: duration,
        earliest_start: start.toISOString(),
        latest_finish: end.toISOString(),
        timezone: config.data?.default_timezone || "Asia/Kolkata",
        comparison_mode: comparisonMode,
        threshold_pm25: threshold,
        preferred_route_km: activity === "running" ? preferredRouteKm : null,
        minimum_recovery_hours: 12,
        allow_postponement: true,
      }),
    onSuccess: () => setResultKey(inputKey),
    onError: (err: Error) => setError(err.message),
  });

  const stale = Boolean(mutation.data && resultKey && resultKey !== inputKey);

  useEffect(() => {
    if (!mutation.data || stale) return;
    const timer = window.setInterval(() => mutation.mutate(), 300000);
    return () => window.clearInterval(timer);
  }, [mutation.data, stale, mutation]);

  const addLocation = (location: CandidateLocation) => {
    setSelected((current) => {
      if (current.some((row) => row.id === location.id)) {
        setFocused(location);
        return current;
      }
      if (current.length >= 3) {
        setError("You can compare up to three places. Remove one before adding another.");
        return current;
      }
      setFocused(location);
      return [...current, location];
    });
  };

  const winner = useMemo(() => {
    const data = mutation.data;
    if (!data?.locations) return undefined;
    if (!data.recommended_location_id) return data.locations[0];
    return data.locations.find((row) => row.location.id === data.recommended_location_id);
  }, [mutation.data]);

  return (
    <LocalizationProvider dateAdapter={AdapterDayjs}>
      <Stack spacing={2.5}>
        <Box>
          <Typography variant="h1">When and where is pollution relatively lower?</Typography>
          <Typography color="text.secondary" sx={{ mt: 1, maxWidth: 820 }}>
            Compare up to three places. The result names where and when forecast pollution is relatively lower. This is
            not a medical safety judgement.
          </Typography>
        </Box>
        <Grid container spacing={2}>
          <Grid item xs={12} md={5}>
            <Card>
              <CardContent>
                <Stack spacing={2}>
                  <ActivityTypeSelector
                    value={activity}
                    onChange={(next) => {
                      setActivity(next);
                      setDuration(activityMeta(next).defaultHours);
                    }}
                  />
                  <ActivityDurationSelector value={duration} onChange={setDuration} activity={activity} />
                  <ActivitySpecificControls
                    activity={activity}
                    preferredRouteKm={preferredRouteKm}
                    onPreferredRouteKm={setPreferredRouteKm}
                  />
                  <PollutionThresholdSelector mode={comparisonMode} onMode={setComparisonMode} />
                  <TimeWindowPicker start={start} end={end} onStart={setStart} onEnd={setEnd} />
                  {presets.isLoading ? (
                    <Skeleton height={80} />
                  ) : (
                    <LocationSelector
                      presets={allPlaces(presets.data)}
                      grounds={[]}
                      selected={selected}
                      onAdd={addLocation}
                      onRemove={(id) => {
                        setSelected((rows) => rows.filter((row) => row.id !== id));
                        setFocused((current) => (current?.id === id ? null : current));
                      }}
                      latitude={lat}
                      longitude={lon}
                      onLat={setLat}
                      onLon={setLon}
                      activity={activity}
                      onError={setError}
                    />
                  )}
                  <LocationMap
                    locations={selected}
                    focusLocation={focused}
                    stations={stale ? undefined : winner?.stations}
                    routes={stale ? undefined : mutation.data?.activity_plan?.routes}
                    onPick={(pickedLat, pickedLon) =>
                      addLocation({
                        id: `map-${pickedLat.toFixed(4)}-${pickedLon.toFixed(4)}`,
                        name: `Map pin ${pickedLat.toFixed(3)}, ${pickedLon.toFixed(3)}`,
                        latitude: pickedLat,
                        longitude: pickedLon,
                      })
                    }
                  />
                  {!start.isBefore(end) && (
                    <Alert severity="error">Earliest start must be before latest finish.</Alert>
                  )}
                  <Button
                    variant="contained"
                    size="large"
                    disabled={
                      selected.length === 0 ||
                      mutation.isPending ||
                      !start.isBefore(end)
                    }
                    onClick={() => mutation.mutate()}
                  >
                    {mutation.isPending ? "Assessing evidence…" : "Recommend a window"}
                  </Button>
                </Stack>
              </CardContent>
            </Card>
          </Grid>
          <Grid item xs={12} md={7}>
            <Stack spacing={2}>
              {mutation.isPending && <Skeleton variant="rounded" height={180} />}
              {stale && (
                <Alert severity="warning">
                  These results belong to earlier choices. Recalculate before using the chart or recommendation.
                </Alert>
              )}
              {mutation.data && !stale && <RecommendationCard data={mutation.data} />}
              {mutation.data && !stale && <ActivityWorkflow data={mutation.data} />}
              {mutation.data && !stale && <RecommendationExplanation data={mutation.data} />}
              {mutation.data?.generated_at && !stale && (
                <Typography variant="caption" color="text.secondary">
                  Last updated {formatLocal(mutation.data.generated_at)}. Results refresh about every 5 minutes while
                  these choices stay the same.
                </Typography>
              )}
              {winner && !stale && <StationReliabilityCard assessment={winner.reliability} />}
              {!mutation.data && !mutation.isPending && (
                <Alert severity="info">
                  Choose places such as India Gate and Leisure Valley, Gurugram, then recommend a window.
                </Alert>
              )}
            </Stack>
          </Grid>
        </Grid>
        {winner && !stale && (
          <ActivityWindowChart
            analysis={winner}
            threshold={threshold ?? undefined}
            activity={activity}
            duration={duration}
          />
        )}
        {mutation.data && !stale && (
          <Grid container spacing={2}>
            <Grid item xs={12} md={6}>
              <AlternativeWindowsTable windows={mutation.data.alternatives || winner?.alternatives || []} />
            </Grid>
            <Grid item xs={12} md={6}>
              <LocationComparisonTable rows={mutation.data.comparison || []} />
            </Grid>
          </Grid>
        )}
      </Stack>
      <Snackbar open={Boolean(error)} autoHideDuration={6000} onClose={() => setError(null)} message={error} />
    </LocalizationProvider>
  );
}
