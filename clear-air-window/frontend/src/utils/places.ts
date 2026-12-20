import type { LocationPreset } from "../types";

export function allPlaces(data?: { presets?: LocationPreset[]; demo_grounds?: LocationPreset[] }) {
  return [...(data?.presets || []), ...(data?.demo_grounds || [])];
}

export const DEFAULT_PLACE_ID = "india-gate";

export const DEFAULT_PLACE: LocationPreset = {
  id: "india-gate",
  name: "India Gate",
  latitude: 28.6129,
  longitude: 77.2295,
};

export function resolvePlace(places: LocationPreset[], locationId: string) {
  return places.find((row) => row.id === locationId) || places[0] || DEFAULT_PLACE;
}
