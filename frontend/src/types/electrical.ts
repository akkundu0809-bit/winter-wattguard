export type RiskLevel = 'NORMAL' | 'ELEVATED' | 'HIGH' | 'CRITICAL';

export interface Appliance {
  appliance_id: string;
  name: string;
  rated_power_w: number;
  power_factor: number;
  room_id: string;
  circuit_id: string;
  is_on: boolean;
}

export interface Circuit {
  circuit_id: string;
  building_id: string;
  name: string;
  phase_type: '1-PHASE' | '3-PHASE';
  rated_voltage_v: number;
  rated_current_a: number;
  connected_rooms: string[];
}

export interface Building {
  building_id: string;
  name: string;
  location: string;
  circuits: Circuit[];
  appliances: Appliance[];
}

export interface TelemetryFrame {
  timestamp: string;
  circuit_id: string;
  provenance: string;
  voltage_v: number;
  current_a: number;
  active_power_w: number;
  reactive_power_var: number;
  apparent_power_va: number;
  power_factor: number;
  frequency_hz: number;
  ambient_temp_c: number;
  utilization_pct: number;
  voltage_drop_v: number;
  thermal_index: number;
  risk_level: RiskLevel;
  active_appliances: string[];
}

export interface RiskAlert {
  alert_id: string;
  circuit_id: string;
  timestamp: string;
  severity: RiskLevel;
  triggering_rule: string;
  evidence: string[];
  suggested_action: string;
  status: string;
}

export interface ForecastResponse {
  circuit_id: string;
  history: { timestamp: string; active_power_w: number }[];
  forecast: {
    method: string;
    rated_capacity_w: number;
    validation: { mae_w: number; rmse_w: number; test_samples: number };
    forecasts: { horizon_min: number; predicted_w: number; lower_w: number; upper_w: number }[];
    disclaimer: string;
  };
}

export interface WhatIfResult {
  circuit_id: string;
  circuit_name: string;
  rated_current_a: number;
  baseline: TelemetryFrame;
  alternative: TelemetryFrame;
  delta: {
    active_power_w: number;
    current_a: number;
    utilization_pct: number;
    voltage_drop_v: number;
    thermal_index: number;
  };
  safety_note: string;
}
