from app.models.schemas import Appliance, Circuit, PhaseType, RiskLevel
from app.simulation.electrical_engine import calculate_circuit_state
from app.simulation.seed_data import build_sample_hostels
from app.simulation.telemetry_simulator import HostelTelemetrySimulator


def test_single_phase_overload_calculation():
    circuit = Circuit(
        circuit_id="T-C1",
        building_id="T",
        name="Test 16A Circuit",
        phase_type=PhaseType.SINGLE_PHASE,
        rated_voltage_v=230.0,
        rated_current_a=16.0,
        connected_rooms=["101", "102"],
    )
    appliances = [
        Appliance(appliance_id="A1", name="Heater", rated_power_w=1500, power_factor=1.0, room_id="101", circuit_id="T-C1", is_on=True),
        Appliance(appliance_id="A2", name="Immersion Rod", rated_power_w=2000, power_factor=1.0, room_id="102", circuit_id="T-C1", is_on=True),
        Appliance(appliance_id="A3", name="Kettle", rated_power_w=1500, power_factor=1.0, room_id="102", circuit_id="T-C1", is_on=True),
    ]
    res = calculate_circuit_state(circuit, appliances, supply_voltage_v=230.0)
    assert res["active_power_w"] == 5000.0
    assert abs(res["current_a"] - 21.74) < 0.05
    assert res["utilization_pct"] > 135.0
    assert res["voltage_drop_v"] > 0.0
    assert res["risk_level"] == RiskLevel.CRITICAL


def test_three_phase_current_and_zero_load():
    circuit = Circuit(
        circuit_id="T-C4",
        building_id="T",
        name="Lab 3-Phase",
        phase_type=PhaseType.THREE_PHASE,
        rated_voltage_v=400.0,
        rated_current_a=32.0,
        connected_rooms=["Lab"],
    )
    empty = calculate_circuit_state(circuit, [], supply_voltage_v=400.0)
    assert empty["current_a"] == 0.0
    assert empty["risk_level"] == RiskLevel.NORMAL

    lab_load = [Appliance(appliance_id="L1", name="Lab", rated_power_w=6000, power_factor=0.86, room_id="Lab", circuit_id="T-C4", is_on=True)]
    res = calculate_circuit_state(circuit, lab_load, supply_voltage_v=400.0)
    assert abs(res["current_a"] - 10.07) < 0.1
    assert res["reactive_power_var"] > 0.0


def test_simulator_seed_reproducibility():
    sim1 = HostelTelemetrySimulator(build_sample_hostels(), seed=99)
    sim2 = HostelTelemetrySimulator(build_sample_hostels(), seed=99)
    tick1 = sim1.step("H1")
    tick2 = sim2.step("H1")
    assert [f.voltage_v for f in tick1] == [f.voltage_v for f in tick2]
    assert [f.current_a for f in tick1] == [f.current_a for f in tick2]
