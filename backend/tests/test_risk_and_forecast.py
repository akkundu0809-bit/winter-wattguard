from datetime import datetime, timezone
from app.forecasting.load_forecaster import forecast_circuit_load
from app.models.schemas import Circuit, PhaseType, RiskLevel, TelemetryFrame
from app.risk_engine.detector import evaluate_circuit_risk


def _make_circuit() -> Circuit:
    return Circuit(
        circuit_id="H1-C1",
        building_id="H1",
        name="Rooms 101-105",
        phase_type=PhaseType.SINGLE_PHASE,
        rated_voltage_v=230.0,
        rated_current_a=16.0,
        connected_rooms=["101", "102"],
    )


def _make_frame(util_pct: float, power_w: float, voltage_v: float = 228.0, pf: float = 0.98) -> TelemetryFrame:
    return TelemetryFrame(
        timestamp=datetime(2026, 12, 19, 19, 0, tzinfo=timezone.utc),
        circuit_id="H1-C1",
        voltage_v=voltage_v,
        current_a=round((util_pct / 100.0) * 16.0, 2),
        active_power_w=power_w,
        reactive_power_var=100.0,
        apparent_power_va=power_w / pf if power_w else 0.0,
        power_factor=pf,
        utilization_pct=util_pct,
        voltage_drop_v=230.0 - voltage_v,
        thermal_index=0.5,
        risk_level=RiskLevel.NORMAL,
        active_appliances=["Room Heater (1500W)"],
    )


def test_all_four_risk_levels():
    c = _make_circuit()
    risk_n, alerts_n = evaluate_circuit_risk(c, _make_frame(40.0, 1400.0), [])
    assert risk_n == RiskLevel.NORMAL and len(alerts_n) == 0

    risk_e, alerts_e = evaluate_circuit_risk(c, _make_frame(75.0, 2700.0), [])
    assert risk_e == RiskLevel.ELEVATED and len(alerts_e) >= 1

    risk_h, alerts_h = evaluate_circuit_risk(c, _make_frame(90.0, 3250.0), [])
    assert risk_h == RiskLevel.HIGH and any(a.triggering_rule == "HIGH_CIRCUIT_UTILIZATION" for a in alerts_h)

    risk_c, alerts_c = evaluate_circuit_risk(c, _make_frame(115.0, 4200.0), [])
    assert risk_c == RiskLevel.CRITICAL and any(a.triggering_rule == "CONFIGURED_OVERLOAD_EXCEEDED" for a in alerts_c)


def test_sustained_loading_and_rapid_ramp():
    c = _make_circuit()
    history = [_make_frame(82.0, 2950.0), _make_frame(83.0, 2980.0)]
    risk, alerts = evaluate_circuit_risk(c, _make_frame(84.0, 3020.0), history)
    assert risk == RiskLevel.HIGH
    assert any(a.triggering_rule == "SUSTAINED_HIGH_LOADING" for a in alerts)


def test_load_forecaster_chronological_metrics():
    series = [1200, 1300, 1450, 1500, 1800, 2100, 2200, 2500, 2700, 2900, 3100, 3200, 3350, 3400, 3500]
    res = forecast_circuit_load(series, rated_capacity_w=3680.0, step_minutes=5)
    assert len(res["forecasts"]) == 3
    assert [f["horizon_min"] for f in res["forecasts"]] == [15, 30, 60]
    assert res["validation"]["mae_w"] >= 0.0
    assert res["validation"]["rmse_w"] >= res["validation"]["mae_w"]
    for f in res["forecasts"]:
        assert f["lower_w"] <= f["predicted_w"] <= f["upper_w"]
