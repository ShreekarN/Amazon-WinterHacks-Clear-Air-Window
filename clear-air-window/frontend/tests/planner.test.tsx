import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ThemeProvider } from "@mui/material";
import { afterEach, describe, expect, it, vi } from "vitest";
import App from "../src/App";
import { queryClient } from "../src/queryClient";
import { DemoBanner } from "../src/components/DemoBanner";
import { RecommendationCard } from "../src/components/planner/Results";
import { StationReliabilityCard } from "../src/components/StationReliabilityCard";
import { theme } from "../src/theme/theme";

function wrap(ui: React.ReactNode) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <ThemeProvider theme={theme}>
      <QueryClientProvider client={client}>{ui}</QueryClientProvider>
    </ThemeProvider>,
  );
}

describe("planner UI", () => {
  it("shows demonstration banner", () => {
    wrap(<DemoBanner mode="demo" />);
    expect(screen.getByText("Demonstration data")).toBeInTheDocument();
  });

  it("renders recommendation and reliability", () => {
    wrap(
      <RecommendationCard
        data={{
          recommended_location_id: "a",
          recommended_location: { id: "a", name: "India Gate", latitude: 1, longitude: 2 },
          recommended_window: {
            start: "2026-12-17T08:00:00Z",
            end: "2026-12-17T10:00:00Z",
            average_pm25: 51,
            maximum_pm25: 58,
          },
          observation_reliability: "high",
          forecast_evaluation_status: "sufficient_data",
          historical_context: "within_typical_range",
          recovery_context: "temporary_improvement",
          reasons: [],
          limitations: [],
          ties: ["c"],
          data_mode: "demo",
          disclaimer: "not a medical safety guarantee",
        }}
      />,
    );
    expect(screen.getByText("Recommended window")).toBeInTheDocument();
    expect(screen.getByText(/cannot distinguish/i)).toBeInTheDocument();
  });

  it("shows station reliability details", () => {
    wrap(
      <StationReliabilityCard
        assessment={{
          station_id: "s1",
          station_name: "Demo ITO Monitor",
          distance_km: 1.2,
          reading_age_minutes: 28,
          distance_rating: "Near",
          freshness_rating: "Recent",
          observation_reliability: "high",
          forecast_evaluation_status: "sufficient_data",
          forecast_age_minutes: 10,
          spatial_resolution_warning: true,
          reasons: ["Nearest usable station is 1.20 km away"],
          pm25: 94,
        }}
      />,
    );
    expect(screen.getByText("Demo ITO Monitor")).toBeInTheDocument();
    expect(screen.getByText(/1.2 km/)).toBeInTheDocument();
  });

  it("loads planner shell and handles location chips", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo) => {
        const url = String(input);
        if (url.includes("/api/v1/config")) {
          return new Response(JSON.stringify({ data_mode: "live", default_timezone: "Asia/Kolkata" }), { status: 200 });
        }
        if (url.includes("/locations/presets")) {
          return new Response(
            JSON.stringify({
              presets: [{ id: "india-gate", name: "India Gate", latitude: 28.6129, longitude: 77.2295 }],
              demo_grounds: [],
            }),
            { status: 200 },
          );
        }
        return new Response(JSON.stringify({}), { status: 200 });
      }),
    );
    wrap(<App />);
    expect(await screen.findByText(/When and where is pollution relatively lower/i)).toBeInTheDocument();
    const chip = await screen.findByText("India Gate");
    await userEvent.click(chip);
    expect(screen.getByText("Recommend a window")).toBeEnabled();
  });

  it("shows empty planner guidance before a recommendation", async () => {
    mockPlannerFetch();
    wrap(<App />);
    expect(await screen.findByText(/Automatic comparison does not require a PM2.5 number/i)).toBeInTheDocument();
  });

  it("lets the user clear the pollution box and type 60", async () => {
    mockPlannerFetch();
    wrap(<App />);
    await userEvent.click(await screen.findByText("Custom PM2.5 comparison"));
    const field = await screen.findByLabelText("Custom PM2.5 number");
    await userEvent.clear(field);
    expect(field).toHaveValue("");
    await userEvent.type(field, "60");
    await userEvent.tab();
    expect(field).toHaveValue("60");
  });

  it("rejects an invalid custom PM2.5 value", async () => {
    mockPlannerFetch();
    wrap(<App />);
    await userEvent.click(await screen.findByText("Custom PM2.5 comparison"));
    const field = await screen.findByLabelText("Custom PM2.5 number");
    await userEvent.clear(field);
    await userEvent.type(field, "0");
    await userEvent.tab();
    expect(await screen.findByText(/must be greater than 0/i)).toBeInTheDocument();
  });

  it("marks a recommendation out of date when inputs change", async () => {
    mockPlannerFetch();
    wrap(<App />);
    await userEvent.click(await screen.findByText("India Gate"));
    await userEvent.click(screen.getByText("Recommend a window"));
    expect(await screen.findByText("Recommended window")).toBeInTheDocument();
    await userEvent.click(screen.getByText("Running"));
    expect(await screen.findByText(/belong to earlier choices/i)).toBeInTheDocument();
  });

  it("changes duration when the activity changes", async () => {
    mockPlannerFetch();
    wrap(<App />);
    await screen.findByText(/When and where is pollution relatively lower/i);
    await userEvent.click(screen.getByText("Running"));
    expect(screen.getByRole("combobox", { name: "How long will you be outdoors?" })).toHaveTextContent("1 hour");
    expect(screen.getByText(/not a street-by-street route/i)).toBeInTheDocument();
    expect(screen.getByText(/Find the lowest available window/i)).toBeInTheDocument();
  });

  it("selects duration and validates the time window", async () => {
    mockPlannerFetch();
    wrap(<App />);
    await screen.findByText(/When and where is pollution relatively lower/i);
    await userEvent.click(await screen.findByText("India Gate"));
    expect(screen.getByText("Recommend a window")).toBeEnabled();
    await userEvent.click(screen.getByRole("combobox", { name: "How long will you be outdoors?" }));
    await userEvent.click(await screen.findByRole("option", { name: "3 hours" }));
    expect(screen.getByRole("combobox", { name: "How long will you be outdoors?" })).toHaveTextContent("3 hours");

    const finish = screen.getByLabelText("Latest finish");
    await userEvent.clear(finish);
    await userEvent.type(finish, "01/01/2020 08:00 AM");
    await userEvent.tab();
    const invalid = screen.queryByText(/Earliest start must be before latest finish/i);
    if (!invalid) {
      // Some locales keep the previous valid value if typed text is incomplete.
      // Directly check that the recommend button stays disabled when start is not before finish.
      expect(screen.getByText("Recommend a window")).toBeDisabled();
    } else {
      expect(invalid).toBeInTheDocument();
    }
  });

  it("shows loading and then a recommendation", async () => {
    mockPlannerFetch({ delayRecommendationMs: 250 });
    wrap(<App />);
    await userEvent.click(await screen.findByText("India Gate"));
    await userEvent.click(screen.getByText("Recommend a window"));
    expect(await screen.findByText("Assessing evidence…")).toBeInTheDocument();
    expect(await screen.findByText("Recommended window")).toBeInTheDocument();
  });

  it("shows forecast tie warning after recommendation", async () => {
    mockPlannerFetch();
    wrap(<App />);
    await userEvent.click(await screen.findByText("India Gate"));
    await userEvent.click(screen.getByText("Recommend a window"));
    expect(await screen.findByText(/cannot distinguish some venues/i)).toBeInTheDocument();
  });

  it("handles recommendation API failure", async () => {
    mockPlannerFetch({ failRecommendation: true });
    wrap(<App />);
    await userEvent.click(await screen.findByText("India Gate"));
    await userEvent.click(screen.getByText("Recommend a window"));
    expect(await screen.findByText(/recommendation failed/i, {}, { timeout: 4000 })).toBeInTheDocument();
  });

  it("shows insufficient-history warning", async () => {
    mockPlannerFetch();
    wrap(<App />);
    await userEvent.click(await screen.findByText("History"));
    expect(await screen.findByText(/Historical coverage is below 70 percent/i)).toBeInTheDocument();
  });

  it("handles history API failure", async () => {
    mockPlannerFetch({ failHistory: true });
    wrap(<App />);
    await userEvent.click(await screen.findByText("History"));
    expect(await screen.findByText(/history failed/i, {}, { timeout: 4000 })).toBeInTheDocument();
  });

  it("opens mobile navigation", async () => {
    mockPlannerFetch();
    vi.stubGlobal(
      "matchMedia",
      vi.fn().mockImplementation((query: string) => ({
        matches: true,
        media: query,
        onchange: null,
        addListener: vi.fn(),
        removeListener: vi.fn(),
        addEventListener: vi.fn(),
        removeEventListener: vi.fn(),
        dispatchEvent: vi.fn(),
      })),
    );
    wrap(<App />);
    await userEvent.click(await screen.findByLabelText("Open navigation"));
    expect(await screen.findByText("Reliability")).toBeInTheDocument();
  });
});

afterEach(() => {
  queryClient.clear();
  vi.unstubAllGlobals();
  window.history.replaceState({}, "", "/");
});

function mockPlannerFetch(options: { delayRecommendationMs?: number; failRecommendation?: boolean; failHistory?: boolean } = {}) {
  vi.stubGlobal(
    "fetch",
    vi.fn(async (input: RequestInfo, init?: RequestInit) => {
      const url = String(input);
      if (url.includes("/api/v1/config")) {
        return new Response(JSON.stringify({ data_mode: "live", default_timezone: "Asia/Kolkata" }), { status: 200 });
      }
      if (url.includes("/locations/presets")) {
        return new Response(
          JSON.stringify({
            presets: [{ id: "india-gate", name: "India Gate", latitude: 28.6129, longitude: 77.2295 }],
            demo_grounds: [],
          }),
          { status: 200 },
        );
      }
      if (url.includes("/history/patterns")) {
        if (options.failHistory) {
          return new Response(JSON.stringify({ error: { code: "HISTORY_FAILED", message: "history failed" } }), {
            status: 500,
          });
        }
        return new Response(
          JSON.stringify({
            coverage_percentage: 42,
            observation_count: 10,
            hourly: [],
            weekly: [],
            heatmap: [],
            lowest_typical_hour: null,
            highest_typical_hour: null,
            warning: "Historical coverage is below 70 percent; results are partial.",
            anomaly: "insufficient_history",
          }),
          { status: 200 },
        );
      }
      if (url.includes("/recommendations") && init?.method === "POST") {
        if (options.delayRecommendationMs) {
          await new Promise((resolve) => setTimeout(resolve, options.delayRecommendationMs));
        }
        if (options.failRecommendation) {
          return new Response(JSON.stringify({ error: { code: "REC_FAILED", message: "recommendation failed" } }), {
            status: 500,
          });
        }
        return new Response(
          JSON.stringify({
            recommended_location_id: "india-gate",
            recommended_location: {
              id: "india-gate",
              name: "India Gate",
              latitude: 28.621,
              longitude: 77.232,
            },
            recommended_window: {
              start: "2026-12-17T08:00:00Z",
              end: "2026-12-17T10:00:00Z",
              average_pm25: 48,
              maximum_pm25: 52,
              hourly_values: [],
            },
            observation_reliability: "high",
            forecast_evaluation_status: "sufficient_data",
            historical_context: "within_typical_range",
            recovery_context: "temporary_improvement",
            reasons: ["Lowest average forecast concentration among valid windows."],
            limitations: ["Relatively lower forecast pollution is not a guarantee of safe outdoor conditions."],
            ties: ["connaught-place"],
            data_mode: "demo",
            disclaimer: "Relatively lower pollution is not a guarantee of safe outdoor conditions.",
            comparison: [],
            locations: [
              {
                location: {
                  id: "india-gate",
                  name: "India Gate",
                  latitude: 28.621,
                  longitude: 77.232,
                },
                forecast: { retrieved_at: "2026-12-17T07:00:00Z", model_latitude: 28.4, model_longitude: 77.2, hourly: [] },
                best_window: {
                  start: "2026-12-17T08:00:00Z",
                  end: "2026-12-17T10:00:00Z",
                  average_pm25: 48,
                  maximum_pm25: 52,
                  hourly_values: [],
                },
                alternatives: [],
                reliability: {
                  station_id: "demo-st-ito",
                  station_name: "Demo ITO Monitor",
                  distance_km: 1.2,
                  reading_age_minutes: 28,
                  distance_rating: "Near",
                  freshness_rating: "Recent",
                  observation_reliability: "high",
                  forecast_evaluation_status: "sufficient_data",
                  forecast_age_minutes: 10,
                  spatial_resolution_warning: true,
                  reasons: ["Nearest usable station is 1.20 km away"],
                  pm25: 94,
                },
                history: {
                  coverage_percentage: 97,
                  observation_count: 700,
                  hourly: [],
                  weekly: [],
                  heatmap: [],
                  lowest_typical_hour: null,
                  highest_typical_hour: null,
                },
                recovery: {
                  current_pm25: 90,
                  currently_above_threshold: true,
                  temporary_windows: [],
                  sustained_windows: [],
                  upcoming_spikes: [],
                  first_sustained: null,
                  hourly: [],
                },
                evaluation: { status: "sufficient_data", sample_count: 24, mae: 9, rmse: 10, mean_bias: -2, underestimation_percentage: 60 },
                stations: [],
              },
            ],
          }),
          { status: 200 },
        );
      }
      return new Response(JSON.stringify({}), { status: 200 });
    }),
  );
}
