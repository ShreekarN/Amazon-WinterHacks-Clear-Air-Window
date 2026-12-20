import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ThemeProvider } from "@mui/material";
import { afterEach, describe, expect, it, vi } from "vitest";
import App from "../src/App";
import { queryClient } from "../src/queryClient";
import { DemoBanner } from "../src/components/DemoBanner";
import { RecommendationCard } from "../src/components/planner/Results";
import { formatHour12, formatLocal } from "../src/utils/format";
import { defaultPlannerWindow } from "../src/utils/plannerWindow";
import dayjs from "dayjs";
import { ActivityWorkflow } from "../src/components/planner/ActivityWorkflow";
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
    expect(screen.getByText("India Gate")).toBeInTheDocument();
    expect(screen.getByText("Forecast average")).toBeInTheDocument();
    expect(screen.getByText("Forecast peak")).toBeInTheDocument();
    expect(screen.getByText(/17 Dec, 1:30 PM/)).toBeInTheDocument();
    expect(screen.getByText(/17 Dec, 3:30 PM/)).toBeInTheDocument();
  });

  it("formats displayed times in 12-hour clock", () => {
    expect(formatLocal("2026-12-20T11:00:00Z")).toBe("20 Dec, 4:30 PM");
    expect(formatLocal("2026-12-20T18:30:00Z")).toBe("21 Dec, 12:00 AM");
    expect(formatHour12(0)).toBe("12:00 AM");
    expect(formatHour12(15)).toBe("3:00 PM");
    expect(formatHour12(16, true)).toBe("4PM");
  });

  it("shows a prominent tie heading when locations cannot be distinguished", () => {
    wrap(
      <RecommendationCard
        data={{
          recommended_location_id: null,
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
          ties: ["a", "b"],
          tied_locations: [
            { id: "a", name: "India Gate" },
            { id: "b", name: "Connaught Place" },
          ],
          recommendation_status: "tied",
          data_mode: "demo",
          disclaimer: "not a medical safety guarantee",
        }}
      />,
    );
    expect(screen.getByText("No single location could be reliably distinguished")).toBeInTheDocument();
  });

  it("shows station disagreement evidence from returned measurements", () => {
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
          reasons: ["The station used is 1.20 km away; reading age is 28 minutes."],
          pm25: 190,
          disagreement_warning: true,
          disagreement_evidence: {
            triggered: true,
            selection_reason: "Demo ITO Monitor was selected as the primary observation.",
            comparable_note: "Only stations within 5 km and comparable timestamps are compared.",
            comparable_stations: [
              {
                station_id: "s1",
                station_name: "Demo ITO Monitor",
                pm25: 190,
                distance_km: 1.2,
                measurement_timestamp: "2026-12-17T07:32:00Z",
                reading_age_minutes: 28,
                freshness_rating: "Recent",
                primary: true,
              },
              {
                station_id: "s2",
                station_name: "Neighbour Monitor",
                pm25: 90,
                distance_km: 2.4,
                measurement_timestamp: "2026-12-17T07:20:00Z",
                reading_age_minutes: 40,
                freshness_rating: "Recent",
                primary: false,
              },
            ],
            pairs: [
              {
                left_station_name: "Demo ITO Monitor",
                right_station_name: "Neighbour Monitor",
                left_pm25: 190,
                right_pm25: 90,
                absolute_difference_ug_m3: 100,
                relative_difference: 0.526,
                timestamp_gap_minutes: 12,
                temporally_comparable: true,
              },
            ],
          },
        }}
      />,
    );
    expect(screen.getByText(/exact local pollution condition remains uncertain/i)).toBeInTheDocument();
    expect(screen.getByText("Neighbour Monitor")).toBeInTheDocument();
    expect(screen.getByText(/Primary observation source/)).toBeInTheDocument();
    expect(screen.getByText(/difference 100 µg\/m³/i)).toBeInTheDocument();
    expect(screen.getByText(/age 40 min/i)).toBeInTheDocument();
    expect(screen.getAllByText(/freshness Recent/i).length).toBeGreaterThan(0);
  });

  it("renders distinct activity workflows from returned plan data", () => {
    const base = {
      recommended_location_id: "a",
      recommended_location: { id: "a", name: "Lodhi Garden", latitude: 28.59, longitude: 77.22 },
      recommended_window: {
        start: "2026-12-20T04:00:00Z",
        end: "2026-12-20T05:00:00Z",
        average_pm25: 70,
        maximum_pm25: 74,
      },
      observation_reliability: "medium",
      forecast_evaluation_status: "insufficient_data",
      historical_context: "within_typical_range",
      recovery_context: "unknown",
      reasons: [],
      limitations: [],
      ties: [],
      data_mode: "live" as const,
      disclaimer: "not a medical safety guarantee",
      duration_hours: 1,
      comparison: [
        { location_id: "a", name: "Lodhi Garden", best_average_pm25: 70 },
        { location_id: "b", name: "India Gate", best_average_pm25: 71 },
      ],
    };
    wrap(
      <ActivityWorkflow
        data={{
          ...base,
          activity_type: "running",
          activity_plan: {
            notes: ["Running compares venues and real pedestrian route distance."],
            routes: [
              {
                origin_name: "Lodhi Garden",
                destination_name: "India Gate",
                status: "ok",
                distance_m: 6200,
                duration_s: 4500,
                distance_gap_km: 1.2,
                label: "Running uses the pedestrian network for distance and duration.",
              },
            ],
            venue_routes: [{ destination_name: "India Gate", distance_km: 6.2 }],
            session_peaks: [{ location_name: "Lodhi Garden", peak_pm25: 74, peak_time: "2026-12-20T04:00:00Z" }],
          },
        }}
      />,
    );
    expect(screen.getByText("Running route and venue comparison")).toBeInTheDocument();
    expect(screen.getByText(/1.2 km from the preferred running distance/i)).toBeInTheDocument();
    expect(screen.getByText("Pedestrian route")).toBeInTheDocument();
  });

  it("shows walking flexible starts and event forecast increases", () => {
    const base = {
      recommended_location_id: "a",
      recommended_location: { id: "a", name: "Lodhi Garden", latitude: 28.59, longitude: 77.22 },
      recommended_window: {
        start: "2026-12-20T04:00:00Z",
        end: "2026-12-20T07:00:00Z",
        average_pm25: 70,
        maximum_pm25: 90,
      },
      observation_reliability: "medium",
      forecast_evaluation_status: "insufficient_data",
      historical_context: "within_typical_range",
      recovery_context: "unknown",
      reasons: [],
      limitations: [],
      ties: [],
      data_mode: "live" as const,
      disclaimer: "not a medical safety guarantee",
      duration_hours: 3,
    };
    wrap(
      <ActivityWorkflow
        data={{
          ...base,
          activity_type: "walking",
          activity_plan: {
            notes: ["Walking keeps flexible start times."],
            alternative_start_times: [
              {
                location_name: "Lodhi Garden",
                start: "2026-12-20T05:00:00Z",
                end: "2026-12-20T06:00:00Z",
                average_pm25: 68,
                maximum_pm25: 72,
              },
            ],
            routes: [
              {
                origin_name: "Lodhi Garden",
                destination_name: "India Gate",
                status: "ok",
                distance_m: 4100,
                duration_s: 3000,
                label: "Walking route distance and duration come from pedestrian routing.",
              },
            ],
            venue_routes: [{ destination_name: "India Gate", distance_km: 4.1 }],
            session_peaks: [{ location_name: "Lodhi Garden", peak_pm25: 74, peak_time: "2026-12-20T04:00:00Z" }],
          },
          comparison: [{ location_id: "a", name: "Lodhi Garden", best_average_pm25: 70 }],
        }}
      />,
    );
    expect(screen.getByText("Walking route and flexible starts")).toBeInTheDocument();
    expect(screen.getByText("Flexible walking starts")).toBeInTheDocument();
    expect(screen.getByText("Walking place")).toBeInTheDocument();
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

  it("defaults the planner window to the showcase range", async () => {
    mockPlannerFetch();
    wrap(<App />);
    await screen.findByText(/When and where is pollution relatively lower/i);
    const window = defaultPlannerWindow(dayjs("2026-12-20T16:45:00+05:30"));
    expect(window.start.toISOString()).toBe("2026-12-20T09:30:00.000Z");
    expect(window.end.toISOString()).toBe("2026-12-20T19:30:00.000Z");
    expect(screen.getByLabelText("Earliest start")).toHaveValue(window.start.format("MM/DD/YYYY hh:mm A"));
    expect(screen.getByLabelText("Latest finish")).toHaveValue(window.end.format("MM/DD/YYYY hh:mm A"));
  });

  it("shows empty planner guidance before a recommendation", async () => {
    mockPlannerFetch();
    wrap(<App />);
    expect(await screen.findByText(/Choose places such as India Gate/i)).toBeInTheDocument();
  });

  it("sends the selected pollution preference to the recommendation API", async () => {
    const fetchMock = mockPlannerFetch();
    wrap(<App />);
    await userEvent.click(await screen.findByText("India Gate"));
    await userEvent.click(screen.getByText("Good reference · up to 30 µg/m³"));
    await userEvent.click(screen.getByText("Recommend a window"));
    expect(await screen.findByRole("heading", { name: "No single location could be reliably distinguished" })).toBeInTheDocument();
    const recommendationCall = fetchMock.mock.calls.find((call) => String(call[0]).includes("/recommendations"));
    expect(recommendationCall).toBeTruthy();
    const body = JSON.parse(String(recommendationCall?.[1]?.body || "{}"));
    expect(body.comparison_mode).toBe("good");
    expect(body.threshold_pm25).toBe(30);
  });

  it("marks a recommendation out of date when inputs change", async () => {
    mockPlannerFetch();
    wrap(<App />);
    await userEvent.click(await screen.findByText("India Gate"));
    await userEvent.click(screen.getByText("Recommend a window"));
    expect(await screen.findByRole("heading", { name: "No single location could be reliably distinguished" })).toBeInTheDocument();
    await userEvent.click(screen.getByText("Running"));
    expect(await screen.findByText(/belong to earlier choices/i)).toBeInTheDocument();
  });

  it("changes duration when the activity changes", async () => {
    mockPlannerFetch();
    wrap(<App />);
    await screen.findByText(/When and where is pollution relatively lower/i);
    await userEvent.click(screen.getByText("Running"));
    expect(screen.getByRole("combobox", { name: "How long will you run?" })).toHaveTextContent("1 hour");
    expect(screen.getByText(/Preferred running distance/i)).toBeInTheDocument();
    expect(screen.getByText(/Choose a pollution comparison target/i)).toBeInTheDocument();
    expect(screen.queryByLabelText(/custom PM2.5/i)).not.toBeInTheDocument();
  });

  it("selects duration and validates the time window", async () => {
    mockPlannerFetch();
    wrap(<App />);
    await screen.findByText(/When and where is pollution relatively lower/i);
    await userEvent.click(await screen.findByText("India Gate"));
    expect(screen.getByText("Recommend a window")).toBeEnabled();
    await userEvent.click(screen.getByRole("combobox", { name: "Practice session length" }));
    await userEvent.click(await screen.findByRole("option", { name: "3 hours" }));
    expect(screen.getByRole("combobox", { name: "Practice session length" })).toHaveTextContent("3 hours");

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
    expect(await screen.findByRole("heading", { name: "No single location could be reliably distinguished" })).toBeInTheDocument();
  });

  it("shows forecast tie warning after recommendation", async () => {
    mockPlannerFetch();
    wrap(<App />);
    await userEvent.click(await screen.findByText("India Gate"));
    await userEvent.click(screen.getByText("Recommend a window"));
    expect(await screen.findByText(/No single location could be reliably distinguished/i)).toBeInTheDocument();
  });

  it("shows distinct walking and event controls", async () => {
    mockPlannerFetch();
    wrap(<App />);
    await screen.findByText(/When and where is pollution relatively lower/i);
    await userEvent.click(screen.getByText("Walking"));
    expect(screen.getByText(/Walking compares flexible start times/i)).toBeInTheDocument();
    await userEvent.click(screen.getByText("Outdoor event"));
    expect(screen.getByText(/Outdoor events use the selected duration/i)).toBeInTheDocument();
    expect(screen.getByRole("combobox", { name: "Event duration" })).toHaveTextContent("3 hours");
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
  const fetchMock = vi.fn(async (input: RequestInfo, init?: RequestInit) => {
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
            recommended_location_id: null,
            recommended_location: null,
            recommendation_status: "tied",
            tied_locations: [
              { id: "india-gate", name: "India Gate" },
              { id: "connaught-place", name: "Connaught Place" },
            ],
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
    });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}
