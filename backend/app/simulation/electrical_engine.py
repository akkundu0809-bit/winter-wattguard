import math
from typing import List, Tuple
from app.models.schemas import Appliance, Circuit, PhaseType, RiskLevel

SQRT_3 = math.sqrt(3.0)


def aggregate_appliance_loads(appliances: List[Appliance]) -> Tuple[float, float, float, float]:
    active = [a for a in appliances if a.is_on]
    if not active:
        return 0.0, 0.0, 0.0, 1.0

    total_p = 0.0
    total_q = 0.0
    for app in active:
        p = app.rated_power_w
        pf = max(0.1, min(1.0, app.power_factor))
        q = p * math.tan(math.acos(pf))
        total_p += p
        total_q += q

    total_s = math.hypot(total_p, total_q)
    composite_pf = (total_p / total_s) if total_s > 0 else 1.0
    return total_p, total_q, total_s, composite_pf


def calculate_circuit_state(
    circuit: Circuit,
    appliances: List[Appliance],
    supply_voltage_v: float,
    ambient_temp_c: float = 10.0,
    prev_thermal_index: float = 0.0,
) -> dict:
    p_w, q_var, s_va, pf = aggregate_appliance_loads(appliances)
    voltage_v = max(100.0, supply_voltage_v)

    if circuit.phase_type == PhaseType.THREE_PHASE:
        current_a = s_va / (SQRT_3 * voltage_v) if s_va > 0 else 0.0
        sin_phi = math.sqrt(max(0.0, 1.0 - pf * pf))
        v_drop = SQRT_3 * current_a * circuit.feeder_length_km * (
            circuit.resistance_ohm_per_km * pf + circuit.reactance_ohm_per_km * sin_phi
        )
    else:
        current_a = s_va / voltage_v if s_va > 0 else 0.0
        sin_phi = math.sqrt(max(0.0, 1.0 - pf * pf))
        v_drop = 2.0 * current_a * circuit.feeder_length_km * (
            circuit.resistance_ohm_per_km * pf + circuit.reactance_ohm_per_km * sin_phi
        )

    load_voltage_v = max(0.0, voltage_v - v_drop)
    utilization_pct = (current_a / circuit.rated_current_a) * 100.0

    current_ratio_sq = (current_a / circuit.rated_current_a) ** 2
    temp_factor = 1.0 + max(0.0, (ambient_temp_c - 20.0) * 0.01)
    thermal_index = 0.7 * prev_thermal_index + 0.3 * (current_ratio_sq * temp_factor)

    limits = circuit.limits
    if utilization_pct >= limits.critical_util_pct or load_voltage_v < limits.min_voltage_v * 0.95:
        risk = RiskLevel.CRITICAL
    elif utilization_pct >= limits.high_util_pct or load_voltage_v < limits.min_voltage_v:
        risk = RiskLevel.HIGH
    elif utilization_pct >= limits.elevated_util_pct or pf < limits.min_power_factor:
        risk = RiskLevel.ELEVATED
    else:
        risk = RiskLevel.NORMAL

    return {
        "voltage_v": round(load_voltage_v, 2),
        "current_a": round(current_a, 2),
        "active_power_w": round(p_w, 1),
        "reactive_power_var": round(q_var, 1),
        "apparent_power_va": round(s_va, 1),
        "power_factor": round(pf, 3),
        "utilization_pct": round(utilization_pct, 1),
        "voltage_drop_v": round(v_drop, 2),
        "thermal_index": round(thermal_index, 3),
        "risk_level": risk,
        "active_appliances": [a.name for a in appliances if a.is_on],
    }
