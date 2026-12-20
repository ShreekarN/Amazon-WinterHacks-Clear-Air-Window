export type DataMode = "demo" | "live";

export interface AppConfig {
  app_name: string;
  data_mode: DataMode;
  default_timezone: string;
  default_forecast_days: number;
  default_history_days: number;
  default_threshold_pm25: number;
  default_recovery_hours: number;
  max_candidate_locations: number;
  spatial_resolution_km: number;
  disclaimer: string;
  pollutant: string;
  units: string;
}

export interface LocationPreset {
  id: string;
  name: string;
  latitude: number;
  longitude: number;
  note?: string;
}

export interface CandidateLocation {
  id: string;
  name: string;
  latitude: number;
  longitude: number;
}

export interface Station {
  station_id: string;
  name: string;
  latitude: number;
  longitude: number;
  distance_km?: number;
  latest_pm25?: number | null;
  measurement_timestamp?: string | null;
  source?: string;
  provider?: string | null;
}

export interface HourlyPoint {
  valid_time: string;
  value_ug_m3?: number;
  pm25?: number;
}

export interface ActivityWindow {
  location_id?: string;
  start: string;
  end: string;
  average_pm25: number;
  maximum_pm25: number;
  exposure_proxy?: number;
  hours_above_threshold?: number;
  hourly_values?: { valid_time: string; pm25: number }[];
  meets_threshold?: boolean;
  rank?: number;
}

export interface ReliabilityAssessment {
  station_id: string | null;
  station_name?: string | null;
  distance_km: number | null;
  reading_age_minutes: number | null;
  distance_rating: string;
  freshness_rating: string;
  observation_reliability: "high" | "medium" | "low" | "unavailable";
  forecast_evaluation_status: string;
  forecast_age_minutes: number | null;
  spatial_resolution_warning: boolean;
  reasons: string[];
  pm25?: number | null;
  pm10?: number | null;
  measurement_timestamp?: string | null;
  disagreement_warning?: boolean;
  neighbouring_stations?: Station[];
}

export interface RecommendationResponse {
  recommended_location_id: string | null;
  recommended_location?: CandidateLocation;
  recommended_window: ActivityWindow | null;
  alternatives?: ActivityWindow[];
  observation_reliability: string;
  forecast_evaluation_status: string;
  historical_context: string;
  recovery_context: string;
  reasons: string[];
  limitations: string[];
  ties: string[];
  data_mode: DataMode;
  threshold_notice?: string | null;
  postponement?: {
    suggested: boolean;
    reason: string;
    outside_selected_range?: boolean;
    period: Record<string, unknown>;
  } | null;
  recommendation_status?: string;
  comparison_mode?: string;
  threshold_applied?: boolean;
  tied_locations?: { id: string; name: string }[];
  activity_plan?: {
    notes?: string[];
    suggested_venues?: CandidateLocation[];
    shorter_duration_alternative?: ActivityWindow & { location_name?: string; duration_hours?: number };
    alternative_start_times?: Array<ActivityWindow & { location_name?: string }>;
    exposure_proxy_note?: string;
  };
  generated_at?: string;
  station_reliability?: ReliabilityAssessment;
  comparison?: Record<string, unknown>[];
  locations?: LocationAnalysis[];
  disclaimer?: string;
  activity_type?: string;
  duration_hours?: number;
}

export interface LocationAnalysis {
  location: CandidateLocation;
  forecast: {
    retrieved_at: string;
    model_latitude: number;
    model_longitude: number;
    hourly: HourlyPoint[];
    source?: string;
  };
  best_window: ActivityWindow | null;
  alternatives: ActivityWindow[];
  reliability: ReliabilityAssessment;
  history: HistorySummary;
  recovery: RecoveryResult;
  evaluation: EvaluationResult;
  stations: Station[];
  identical_forecast_with?: string[];
}

export interface HistorySummary {
  coverage_percentage: number;
  observation_count: number;
  hourly: HourStat[];
  weekly: { day_of_week: number; median: number | null; mean: number | null; sample_count: number }[];
  heatmap: HeatCell[];
  lowest_typical_hour: HourStat | null;
  highest_typical_hour: HourStat | null;
  warning?: string | null;
  anomaly?: string;
  station?: Station;
  data_mode?: DataMode;
  heatmap_scale?: { min: number; max: number; units: string; note?: string };
  period_start?: string;
  period_end?: string;
  coverage_status?: string;
  pm25_24h_average?: number | null;
  pm25_24h_category?: { label: string; average_24h_pm25: number; note?: string } | null;
  history_station_differs_from_nearest?: boolean;
  nearest_current_station_name?: string | null;
}

export interface HourStat {
  hour_of_day: number;
  median: number | null;
  mean: number | null;
  p25: number | null;
  p75: number | null;
  sample_count: number;
  distinct_days?: number;
  sufficient: boolean;
}

export interface HeatCell {
  day_of_week: number;
  hour_of_day: number;
  median: number | null;
  display_median?: number | null;
  mean?: number | null;
  sample_count: number;
  sufficient: boolean;
  limited?: boolean;
  distinct_days?: number;
}

export interface RecoveryPeriod {
  start: string;
  end: string | null;
  duration_hours: number;
  average_pm25: number;
  maximum_pm25: number;
  kind: string;
  end_unknown?: boolean;
  followed_by_spike?: boolean;
}

export interface RecoveryResult {
  current_pm25: number | null;
  currently_above_threshold: boolean | null;
  temporary_windows: RecoveryPeriod[];
  sustained_windows: RecoveryPeriod[];
  upcoming_spikes: RecoveryPeriod[];
  unknown_periods?: RecoveryPeriod[];
  first_sustained: RecoveryPeriod | null;
  hourly: { valid_time: string; pm25: number }[];
  summary?: string;
  limitations?: string[];
  threshold_pm25?: number;
  data_mode?: DataMode;
}

export interface EvaluationPair {
  valid_time: string;
  retrieved_at: string;
  forecast: number;
  observation: number;
  error: number;
  lead_hours: number;
  lead_time_bucket: string;
}

export interface EvaluationResult {
  status: string;
  sample_count: number;
  matched_pair_count?: number;
  unique_observation_hours?: number;
  distinct_dates?: number;
  evaluation_period_start?: string | null;
  evaluation_period_end?: string | null;
  chart_series?: EvaluationPair[];
  chart_method?: string;
  calibration?: {
    enabled: boolean;
    status: string;
    reason?: string;
    residual_ug_m3?: number | null;
    uncorrected?: { mae: number | null; rmse: number | null; mean_bias: number | null };
    calibrated?: { mae: number | null; rmse: number | null; mean_bias: number | null };
  };
  mae: number | null;
  rmse: number | null;
  mean_bias: number | null;
  underestimation_percentage: number | null;
  message?: string | null;
  buckets?: {
    lead_time_bucket: string;
    sample_count: number;
    mae: number | null;
    rmse: number | null;
    mean_bias: number | null;
    underestimation_percentage: number | null;
    status: string;
    evaluation_period_start?: string;
    evaluation_period_end?: string;
    matched_pairs?: EvaluationPair[];
  }[];
  matched_pairs?: EvaluationPair[];
  labelled_demonstration?: boolean;
  limitations?: string[];
  history_station_note?: string;
}

export interface ApiErrorBody {
  error: { code: string; message: string; details?: Record<string, unknown> };
}
