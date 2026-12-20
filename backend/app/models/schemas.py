from datetime import datetime
from enum import Enum
from typing import List
from pydantic import BaseModel, Field


class PhaseType(str, Enum):
    SINGLE_PHASE = "1-PHASE"
    THREE_PHASE = "3-PHASE"


class RiskLevel(str, Enum):
    NORMAL = "NORMAL"
    ELEVATED = "ELEVATED"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class DataProvenance(str, Enum):
    OBSERVED_SIMULATED = "OBSERVED_SIMULATED"
    CALCULATED_ESTIMATE = "CALCULATED_ESTIMATE"
    AI_INTERPRETATION = "AI_INTERPRETATION"


class Appliance(BaseModel):
    appliance_id: str
    name: str
    rated_power_w: float = Field(..., gt=0, description="Nameplate active power in Watts")
    power_factor: float = Field(..., gt=0.1, le=1.0)
    room_id: str
    circuit_id: str
    is_on: bool = False


class CircuitLimits(BaseModel):
    elevated_util_pct: float = 70.0
    high_util_pct: float = 85.0
    critical_util_pct: float = 100.0
    min_voltage_v: float = 216.0
    max_voltage_v: float = 244.0
    min_power_factor: float = 0.80


class Circuit(BaseModel):
    circuit_id: str
    building_id: str
    name: str
    phase_type: PhaseType = PhaseType.SINGLE_PHASE
    rated_voltage_v: float = 230.0
    rated_current_a: float = Field(..., gt=0, description="MCB rating in Amps")
    feeder_length_km: float = Field(default=0.04, gt=0)
    resistance_ohm_per_km: float = 7.41   # ~2.5 sq.mm copper
    reactance_ohm_per_km: float = 0.08
    connected_rooms: List[str]
    limits: CircuitLimits = Field(default_factory=CircuitLimits)

    @property
    def rated_capacity_va(self) -> float:
        if self.phase_type == PhaseType.THREE_PHASE:
            return 1.73205 * self.rated_voltage_v * self.rated_current_a
        return self.rated_voltage_v * self.rated_current_a


class Building(BaseModel):
    building_id: str
    name: str
    location: str
    circuits: List[Circuit]
    appliances: List[Appliance]


class TelemetryFrame(BaseModel):
    timestamp: datetime
    circuit_id: str
    provenance: DataProvenance = DataProvenance.OBSERVED_SIMULATED
    voltage_v: float
    current_a: float
    active_power_w: float
    reactive_power_var: float
    apparent_power_va: float
    power_factor: float
    frequency_hz: float = 50.0
    ambient_temp_c: float = 10.0
    utilization_pct: float
    voltage_drop_v: float
    thermal_index: float
    risk_level: RiskLevel
    active_appliances: List[str]


class RiskAlert(BaseModel):
    alert_id: str
    circuit_id: str
    timestamp: datetime
    severity: RiskLevel
    triggering_rule: str
    evidence: List[str]
    suggested_action: str
    status: str = "ACTIVE"


class AIExplanation(BaseModel):
    provenance: DataProvenance = DataProvenance.AI_INTERPRETATION
    summary: str
    risk_level: RiskLevel
    evidence: List[str]
    possible_causes: List[str]
    recommended_actions: List[str]
    uncertainties: List[str]
    requires_human_inspection: bool = True
