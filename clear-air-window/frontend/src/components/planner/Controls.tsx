import {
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
import type { CandidateLocation, LocationPreset } from "../../types";
import { ACTIVITIES, CPCB_PM25_BANDS, activityMeta, bandForThreshold } from "../../utils/airQuality";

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
  value,
  onChange,
}: {
  value: number;
  onChange: (value: number) => void;
}) {
  const [text, setText] = useState(String(value));
  const selectedBand = bandForThreshold(value);

  useEffect(() => {
    setText(String(value));
  }, [value]);

  const commit = (raw: string) => {
    const parsed = Number(raw);
    if (!raw.trim() || !Number.isFinite(parsed) || parsed <= 0) {
      setText(String(value));
      return;
    }
    onChange(parsed);
  };

  return (
    <Stack spacing={1}>
      <Typography variant="subtitle2">How much air pollution should we compare against?</Typography>
      <Typography variant="caption" color="text.secondary">
        PM2.5 is the tiny dust that makes winter smog. The number is micrograms per cubic metre (µg/m³). Higher
        means more dust. For Delhi NCR these buttons follow India’s official 24-hour categories. They help you
        compare hours and places. They are not a personal safety limit.
      </Typography>
      <ToggleButtonGroup
        exclusive
        fullWidth
        size="small"
        value={selectedBand?.id || "custom"}
        onChange={(_, next) => {
          const band = CPCB_PM25_BANDS.find((item) => item.id === next);
          if (band) onChange(band.max);
        }}
        sx={{ flexWrap: "wrap" }}
      >
        {CPCB_PM25_BANDS.map((band) => (
          <ToggleButton key={band.id} value={band.id} sx={{ textTransform: "none", flex: "1 1 140px" }}>
            {band.label} ({band.range})
          </ToggleButton>
        ))}
      </ToggleButtonGroup>
      {selectedBand && (
        <Typography variant="caption" color="text.secondary">
          {selectedBand.hint}
        </Typography>
      )}
      <TextField
        label="Or type your own PM2.5 number"
        size="small"
        fullWidth
        value={text}
        inputProps={{ inputMode: "decimal", "aria-label": "Custom PM2.5 number" }}
        onChange={(event) => setText(event.target.value.replace(/[^\d.]/g, ""))}
        onBlur={() => commit(text)}
        onKeyDown={(event) => {
          if (event.key === "Enter") commit(text);
        }}
        helperText="Clear the box and type a number such as 60. Press Enter or leave the box to apply it. Official bands: 0–30 Good, 31–60 Satisfactory, 61–90 Moderate, 91–120 Poor, 121–250 Very Poor."
      />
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
}) {
  return (
    <Stack spacing={1.5}>
      <Typography variant="subtitle2">Places in Delhi NCR</Typography>
      <Typography variant="caption" color="text.secondary">
        Choose up to three real places. The map jumps to the latest place you add.
      </Typography>
      <Stack direction="row" flexWrap="wrap" gap={1}>
        {[...grounds, ...presets].map((item) => (
          <Chip
            key={item.id}
            label={item.name}
            onClick={() =>
              onAdd({ id: item.id, name: item.name, latitude: item.latitude, longitude: item.longitude })
            }
            color={selected.some((row) => row.id === item.id) ? "primary" : "default"}
            variant={selected.some((row) => row.id === item.id) ? "filled" : "outlined"}
          />
        ))}
      </Stack>
      <Stack direction={{ xs: "column", sm: "row" }} spacing={1}>
        <TextField size="small" label="Latitude" value={latitude} onChange={(e) => onLat(e.target.value)} />
        <TextField size="small" label="Longitude" value={longitude} onChange={(e) => onLon(e.target.value)} />
        <Button
          variant="outlined"
          onClick={() => {
            const lat = Number(latitude);
            const lon = Number(longitude);
            if (Number.isFinite(lat) && Number.isFinite(lon)) {
              onAdd({
                id: `custom-${lat.toFixed(4)}-${lon.toFixed(4)}`,
                name: `Custom ${lat.toFixed(3)}, ${lon.toFixed(3)}`,
                latitude: lat,
                longitude: lon,
              });
            }
          }}
        >
          Add coordinates
        </Button>
        <Button
          variant="text"
          onClick={() => {
            if (!navigator.geolocation) return;
            navigator.geolocation.getCurrentPosition((pos) => {
              onAdd({
                id: "browser-location",
                name: "My current location",
                latitude: pos.coords.latitude,
                longitude: pos.coords.longitude,
              });
            });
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
