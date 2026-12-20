import uuid
from typing import List, Tuple
from app.models.schemas import Circuit, RiskAlert, RiskLevel, TelemetryFrame

SEVERITY_RANK = {
    RiskLevel.NORMAL: 0,
    RiskLevel.ELEVATED: 1,
    RiskLevel.HIGH: 2,
    RiskLevel.CRITICAL: 3,
}


def evaluate_circuit_risk(
    circuit: Circuit,
    frame: TelemetryFrame,
    recent_history: List[TelemetryFrame],
) -> Tuple[RiskLevel, List[RiskAlert]]:
    limits = circuit.limits
    alerts: List[RiskAlert] = []
    highest_risk = RiskLevel.NORMAL

    def add_alert(severity: RiskLevel, rule: str, evidence: List[str], action: str) -> None:
        nonlocal highest_risk
        if SEVERITY_RANK[severity] > SEVERITY_RANK[highest_risk]:
            highest_risk = severity
        alerts.append(
            RiskAlert(
                alert_id=f"ALT-{uuid.uuid4().hex[:8].upper()}",
                circuit_id=circuit.circuit_id,
                timestamp=frame.timestamp,
                severity=severity,
                triggering_rule=rule,
                evidence=evidence,
                suggested_action=action,
            )
        )

    if frame.utilization_pct >= limits.critical_util_pct:
        add_alert(
            RiskLevel.CRITICAL,
            "CONFIGURED_OVERLOAD_EXCEEDED",
            [
                f"Estimated current {frame.current_a}A exceeds {circuit.rated_current_a}A MCB rating ({frame.utilization_pct}%).",
                f"Active appliances: {', '.join(frame.active_appliances) or 'None'}.",
            ],
            "Shed non-essential heating loads (kettle/immersion rod) and schedule physical inspection of circuit breaker and wiring.",
        )
    elif frame.utilization_pct >= limits.high_util_pct:
        add_alert(
            RiskLevel.HIGH,
            "HIGH_CIRCUIT_UTILIZATION",
            [f"Circuit utilization at {frame.utilization_pct}% ({frame.current_a}A / {circuit.rated_current_a}A)."],
            "Stagger high-wattage winter appliances across rooms to prevent MCB tripping.",
        )
    elif frame.utilization_pct >= limits.elevated_util_pct:
        add_alert(
            RiskLevel.ELEVATED,
            "ELEVATED_CIRCUIT_UTILIZATION",
            [f"Circuit utilization reached {frame.utilization_pct}% of rated capacity."],
            "Monitor circuit trend; avoid adding additional heating appliances.",
        )

    if len(recent_history) >= 2:
        last_two = recent_history[-2:]
        if frame.utilization_pct >= 80.0 and all(h.utilization_pct >= 80.0 for h in last_two):
            add_alert(
                RiskLevel.HIGH,
                "SUSTAINED_HIGH_LOADING",
                [f"Circuit remained above 80% utilization for 3+ consecutive intervals (thermal index: {frame.thermal_index})."],
                "Redistribute continuous winter heating loads to reduce conductor heating.",
            )

    if frame.voltage_v < limits.min_voltage_v * 0.95 or frame.voltage_v > limits.max_voltage_v * 1.05:
        add_alert(
            RiskLevel.CRITICAL,
            "SEVERE_VOLTAGE_DEVIATION",
            [f"Estimated load voltage {frame.voltage_v}V is severely outside [{limits.min_voltage_v}V, {limits.max_voltage_v}V]."],
            "Check feeder connections and incoming utility supply with calibrated instruments.",
        )
    elif frame.voltage_v < limits.min_voltage_v or frame.voltage_v > limits.max_voltage_v:
        add_alert(
            RiskLevel.HIGH,
            "ABNORMAL_VOLTAGE",
            [f"Estimated voltage {frame.voltage_v}V outside configured bounds (voltage drop: {frame.voltage_drop_v}V)."],
            "Inspect feeder voltage drop and verify distribution board tap settings.",
        )

    if frame.active_power_w > 100.0 and frame.power_factor < limits.min_power_factor:
        add_alert(
            RiskLevel.ELEVATED,
            "LOW_POWER_FACTOR",
            [f"Power factor dropped to {frame.power_factor} (below {limits.min_power_factor} limit)."],
            "Identify inductive/switched-mode loads on this circuit.",
        )

    if recent_history:
        delta_p = frame.active_power_w - recent_history[-1].active_power_w
        if delta_p > 0.30 * circuit.rated_capacity_va:
            add_alert(
                RiskLevel.ELEVATED,
                "RAPID_DEMAND_INCREASE",
                [f"Active power jumped by +{round(delta_p, 1)}W in a single interval."],
                "Verify simultaneous activation of multiple heating appliances.",
            )

    if frame.thermal_index >= 1.2:
        add_alert(
            RiskLevel.HIGH,
            "ELEVATED_THERMAL_TREND",
            [f"Estimated I2t thermal stress index reached {frame.thermal_index} at {frame.ambient_temp_c}C ambient."],
            "Reduce continuous current draw and inspect junction boxes for overheating.",
        )

    return highest_risk, alerts
