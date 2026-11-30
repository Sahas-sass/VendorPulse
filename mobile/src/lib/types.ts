export type RiskStatus = 'MONITOR' | 'HIGH_RISK' | 'CRITICAL';

export interface RiskDriver {
  id: string;
  factor: 'rain' | 'transit' | 'closures' | 'news' | 'none';
  title: string;
  subtext: string;
  impact_pts: number;
}

export interface Evidence {
  source: string;
  headline: string;
  published_at: string;
  url: string;
  categories: string[];
}

export interface HorizonForecast {
  date: string;
  impact_at: string;
  hours_until: number;
  rain_mm: number;
  condition: string;
  collapse_probability: number;
  p50_drop: number;
  p90_drop: number;
  status: RiskStatus;
}

export interface ZonePrediction {
  zone_id: string;
  block_code: string;
  name: string;
  district: string;
  lat: number;
  lon: number;
  status: RiskStatus;
  collapse_probability: number;
  p50_risk: number;
  p90_risk: number;
  confidence_score: number;
  forecast_window_hours: number;
  time_to_collapse_hours: number;
  collapse_expected_at: string;
  registered_vendors: number;
  bridge_per_vendor_lkr: number;
  capital_required_lkr: number;
  risk_drivers: RiskDriver[];
  evidence: Evidence[];
  horizons: HorizonForecast[];
}

export interface PredictionsResponse {
  mode: 'live' | 'scenario';
  scenario: { id: string; title: string } | null;
  generated_at: string;
  degraded: boolean;
  sources: Record<string, string>;
  weather: {
    source: string;
    daily: { date: string; precipitation_mm: number; rain_probability: number | null; condition: string }[];
  };
  zones: ZonePrediction[];
}

export interface Scenario {
  id: string;
  title: string;
  description: string;
}

export type DispatchStatus = 'AUTHORIZED' | 'DISPATCHED' | 'COMPLETED' | 'CANCELLED';

export interface Dispatch {
  id: string;
  zone_id: string;
  block_code: string | null;
  coordinator_name: string;
  vendors_count: number;
  capital_authorized_lkr: number;
  status: DispatchStatus;
  mode: 'live' | 'scenario';
  action_window_expires_at: string | null;
  created_at: string;
  updated_at: string;
  notes: string | null;
  message?: string | null;
}

export interface Benchmark {
  model_name: string;
  accuracy: number;
  precision: number;
  recall: number;
  f1_score: number;
  false_positive_rate: number;
  p50_quantile_loss: number;
  p90_quantile_loss: number;
}

export interface User {
  id: string;
  email: string;
  name: string;
  organization: string | null;
  created_at: string;
}

export interface AuthResponse {
  token: string;
  user: User;
}
