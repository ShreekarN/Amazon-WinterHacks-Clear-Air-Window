import { useQuery } from "@tanstack/react-query";
import { apiGet } from "../api/client";
import type { AppConfig, LocationPreset } from "../types";

export function useAppConfig() {
  return useQuery({
    queryKey: ["config"],
    queryFn: () => apiGet<AppConfig>("/api/v1/config"),
  });
}

export function usePresets() {
  return useQuery({
    queryKey: ["presets"],
    queryFn: () =>
      apiGet<{ presets: LocationPreset[]; demo_grounds: LocationPreset[] }>("/api/v1/locations/presets"),
  });
}
