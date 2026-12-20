import {
  Alert,
  Box,
  Button,
  Chip,
  FormControl,
  InputLabel,
  MenuItem,
  Select,
  Stack,
  TextField,
  ToggleButton,
  ToggleButtonGroup,
  Typography,
} from "@mui/material";
import { DateTimePicker } from "@mui/x-date-pickers/DateTimePicker";
import type { Dayjs } from "dayjs";
import { useEffect, useState } from "react";
import { apiGet } from "../../api/client";
import type { CandidateLocation, LocationPreset } from "../../types";
import { ACTIVITIES, COMPARISON_MODES, CPCB_PM25_BANDS, activityMeta, parsePm25Input } from "../../utils/airQuality";

export function ActivityTypeSelector({
  value,
  onChange,
}: {
  value: string;
  onChange: (value: string) => void;
}) {
  const meta = activityMeta(value);
  return (
    <Box>
      <Typography variant="subtitle2" sx={{ mb: 1 }}>
        Activity
      </Typography>
      <ToggleButtonGroup
        exclusive
        value={value}
        onChange={(_, next) => next && onChange(next)}
        size="small"
        sx={{ flexWrap: "wrap" }}
      >
        {ACTIVITIES.map((item) => (
          <ToggleButton key={item.id} value={item.id}>
            {item.label}
          </ToggleButton>
        ))}
      </ToggleButtonGroup>
      <Typography variant="caption" color="text.secondary" display="block" sx={{ mt: 1 }}>
        {meta.hint}
      </Typography>
    </Box>
  );
}

export function ActivityDurationSelector({
  value,
  onChange,
}: {
  value: number;
  onChange: (value: number) => void;
}) {
  return (
    <FormControl fullWidth size="small">
      <InputLabel id="duration-label">How long will you be outdoors?</InputLabel>
      <Select
        labelId="duration-label"
        label="How long will you be outdoors?"
        value={value}
        onChange={(event) => onChange(Number(event.target.value))}
      >
        {[1, 2, 3, 4, 5, 6].map((hours) => (
          <MenuItem key={hours} value={hours}>
            {hours} hour{hours > 1 ? "s" : ""}
          </MenuItem>
        ))}
      </Select>
    </FormControl>
  );
}

export function PollutionThresholdSelector({
  mode,
  value,
  onMode,
  onChange,
  onValidity,
}: {
  mode: string;
  value: number;
  onMode: (mode: string) => void;
  onChange: (value: number) => void;
  onValidity?: (ok: boolean, message?: string) => void;
}) {
  const [text, setText] = useState(String(value));
  const [error, setError] = useState<string | null>(null);
  const selected = COMPARISON_MODES.find((item) => item.id === mode) || COMPARISON_MODES[0];

  useEffect(() => {
    setText(String(value));
  }, [value]);

  const commit = (raw: string) => {
    const parsed = parsePm25Input(raw);
    if (!parsed.ok) {
      setError(parsed.message);
      onValidity?.(false, parsed.message);
      return;
    }
    setError(null);
    onValidity?.(true);
    onChange(parsed.value);
  };

  return (
    <Stack spacing={1}>
      <Typography variant="subtitle2">How should pollution be compared?</Typography>
      <Typography variant="caption" color="text.secondary">
        PM2.5 is extremely small airborne particles, measured in micrograms per cubic metre (µg/m³). You do not need to
        know a “good” number to start. Automatic mode finds the lowest available window. India’s CPCB bands below are
        24-hour concentration categories, not hourly safety limits and not the overall official AQI.
      </Typography>
      <ToggleButtonGroup
        exclusive
        fullWidth
        size="small"
        value={mode}
        onChange={(_, next) => {
          if (!next) return;
          onMode(next);
          setError(null);
          onValidity?.(true);
        }}
        sx={{ flexWrap: "wrap" }}
      >
        {COMPARISON_MODES.map((item) => (
          <ToggleButton key={item.id} value={item.id} sx={{ textTransform: "none", flex: "1 1 160px" }}>
            {item.label}
          </ToggleButton>
        ))}
      </ToggleButtonGroup>
      <Typography variant="caption" color="text.secondary">
        {selected.hint}
      </Typography>
      <Typography variant="caption" color="text.secondary">
        CPCB 24-hour PM2.5 bands for India: Good 0–30, Satisfactory 31–60, Moderate 61–90, Poor 91–120, Very Poor
        121–250, Severe above 250 µg/m³.
      </Typography>
      {mode === "custom" && (
        <TextField
          label="Custom PM2.5 number"
          size="small"
          fullWidth
          value={text}
          error={Boolean(error)}
          inputProps={{ inputMode: "decimal", "aria-label": "Custom PM2.5 number" }}
          onChange={(event) => setText(event.target.value.replace(/[^\d.]/g, ""))}
          onBlur={() => commit(text)}
          onKeyDown={(event) => {
            if (event.key === "Enter") commit(text);
          }}
          helperText={error || "Clear the box and type a number such as 60. Press Enter or leave the box to apply it."}
        />
      )}
      {mode !== "custom" && error && <Alert severity="error">{error}</Alert>}
      <Stack direction="row" flexWrap="wrap" gap={0.5}>
        {CPCB_PM25_BANDS.map((band) => (
          <Chip key={band.id} size="small" variant="outlined" label={`${band.label} ${band.range}`} />
        ))}
      </Stack>
    </Stack>
  );
}

export function TimeWindowPicker({
  start,
  end,
  onStart,
  onEnd,
}: {
  start: Dayjs;
  end: Dayjs;
  onStart: (value: Dayjs) => void;
  onEnd: (value: Dayjs) => void;
}) {
  return (
    <Stack direction={{ xs: "column", sm: "row" }} spacing={1.5}>
      <DateTimePicker label="Earliest start" value={start} onChange={(value) => value && onStart(value)} />
      <DateTimePicker label="Latest finish" value={end} onChange={(value) => value && onEnd(value)} />
    </Stack>
  );
}

export function LocationSelector({
  presets,
  grounds,
  selected,
  onAdd,
  onRemove,
  latitude,
  longitude,
  onLat,
  onLon,
  activity,
  onError,
}: {
  presets: LocationPreset[];
  grounds: LocationPreset[];
  selected: CandidateLocation[];
  onAdd: (location: CandidateLocation) => void;
  onRemove: (id: string) => void;
  latitude: string;
  longitude: string;
  onLat: (value: string) => void;
  onLon: (value: string) => void;
  activity?: string;
  onError?: (message: string) => void;
}) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<CandidateLocation[]>([]);
  const [searching, setSearching] = useState(false);

  const tryAdd = (location: CandidateLocation) => {
    if (selected.some((row) => row.id === location.id)) {
      onAdd(location);
      return;
    }
    if (selected.length >= 3) {
      onError?.("You can compare up to three places. Remove one before adding another.");
      return;
    }
    onAdd(location);
  };

  return (
    <Stack spacing={1.5}>
      <Typography variant="subtitle2">Places in Delhi NCR</Typography>
      <Typography variant="caption" color="text.secondary">
        Choose up to three real places. Search by name, click the map, or use coordinates. The map jumps to the latest
        accepted place.
      </Typography>
      <Stack direction={{ xs: "column", sm: "row" }} spacing={1}>
        <TextField
          size="small"
          fullWidth
          label="Search for a place"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
        />
        <Button
          variant="outlined"
          disabled={searching || query.trim().length < 2}
          onClick={async () => {
            setSearching(true);
            try {
              const payload = await apiGet<{ results: CandidateLocation[] }>("/api/v1/locations/search", {
                q: query.trim(),
              });
              setResults(payload.results || []);
              if (!(payload.results || []).length) onError?.("No matching place was found. Try a more specific name.");
            } catch (err) {
              onError?.(err instanceof Error ? err.message : "Place search failed.");
            } finally {
              setSearching(false);
            }
          }}
        >
          {searching ? "Searching…" : "Search"}
        </Button>
      </Stack>
      <Typography variant="caption" color="text.secondary">
        Place search © OpenStreetMap contributors, via Nominatim.
      </Typography>
      {results.length > 0 && (
        <Stack direction="row" flexWrap="wrap" gap={1}>
          {results.map((item) => (
            <Chip key={item.id} label={item.name} onClick={() => tryAdd(item)} variant="outlined" />
          ))}
        </Stack>
      )}
      <Stack direction="row" flexWrap="wrap" gap={1}>
        {[...grounds, ...presets].map((item) => (
          <Chip
            key={item.id}
            label={item.name}
            onClick={() =>
              tryAdd({ id: item.id, name: item.name, latitude: item.latitude, longitude: item.longitude })
            }
            color={selected.some((row) => row.id === item.id) ? "primary" : "default"}
            variant={selected.some((row) => row.id === item.id) ? "filled" : "outlined"}
          />
        ))}
      </Stack>
      {activity && (
        <Typography variant="caption" color="text.secondary">
          Suggested venues for this activity are the real places listed above. Stadiums suit cricket and events; parks
          suit walking and running.
        </Typography>
      )}
      <Stack direction={{ xs: "column", sm: "row" }} spacing={1}>
        <TextField size="small" label="Latitude" value={latitude} onChange={(e) => onLat(e.target.value)} />
        <TextField size="small" label="Longitude" value={longitude} onChange={(e) => onLon(e.target.value)} />
        <Button
          variant="outlined"
          onClick={() => {
            if (!latitude.trim() || !longitude.trim()) {
              onError?.("Enter both latitude and longitude. Empty coordinates are not treated as zero.");
              return;
            }
            const lat = Number(latitude);
            const lon = Number(longitude);
            if (!Number.isFinite(lat) || !Number.isFinite(lon) || lat < -90 || lat > 90 || lon < -180 || lon > 180) {
              onError?.("Latitude must be between -90 and 90, and longitude between -180 and 180.");
              return;
            }
            tryAdd({
              id: `custom-${lat.toFixed(4)}-${lon.toFixed(4)}`,
              name: `Custom ${lat.toFixed(3)}, ${lon.toFixed(3)}`,
              latitude: lat,
              longitude: lon,
            });
          }}
        >
          Add coordinates
        </Button>
        <Button
          variant="text"
          onClick={() => {
            if (!navigator.geolocation) {
              onError?.("This browser cannot share your current location.");
              return;
            }
            navigator.geolocation.getCurrentPosition(
              (pos) => {
                tryAdd({
                  id: "browser-location",
                  name: "My current location",
                  latitude: pos.coords.latitude,
                  longitude: pos.coords.longitude,
                });
              },
              () => onError?.("Location permission was denied or unavailable. You can still search or click the map."),
            );
          }}
        >
          Use my location
        </Button>
      </Stack>
      <CandidateLocationList selected={selected} onRemove={onRemove} />
    </Stack>
  );
}

export function CandidateLocationList({
  selected,
  onRemove,
}: {
  selected: CandidateLocation[];
  onRemove: (id: string) => void;
}) {
  return (
    <Stack direction="row" flexWrap="wrap" gap={1}>
      {selected.map((item) => (
        <Chip key={item.id} label={item.name} onDelete={() => onRemove(item.id)} color="secondary" />
      ))}
    </Stack>
  );
}
