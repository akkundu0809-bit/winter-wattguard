import random
from datetime import datetime, timedelta, timezone
from typing import Dict, List
from app.models.schemas import Building, DataProvenance, TelemetryFrame
from app.simulation.electrical_engine import calculate_circuit_state


class HostelTelemetrySimulator:
    def __init__(self, buildings: List[Building], seed: int = 42):
        self.buildings: Dict[str, Building] = {b.building_id: b for b in buildings}
        self.seed = seed
        self.rng = random.Random(seed)
        self.is_running: bool = True
        self.sim_time: datetime = datetime(2026, 12, 19, 19, 0, tzinfo=timezone.utc)
        self.thermal_memory: Dict[str, float] = {}
        self.voltage_offset_v: float = 0.0

    def reset(self, seed: int = 42) -> None:
        self.seed = seed
        self.rng = random.Random(seed)
        self.thermal_memory.clear()
        self.voltage_offset_v = 0.0

    def _ambient_temp_for_hour(self, hour: int) -> float:
        if 0 <= hour < 6:
            return 6.5 + self.rng.uniform(-0.5, 0.5)
        if 6 <= hour < 11:
            return 10.0 + self.rng.uniform(-0.5, 0.5)
        if 11 <= hour < 17:
            return 15.5 + self.rng.uniform(-0.5, 0.5)
        return 8.5 + self.rng.uniform(-0.5, 0.5)

    def inject_event(self, building_id: str, event_type: str) -> str:
        building = self.buildings[building_id]
        c1_apps = [a for a in building.appliances if a.circuit_id == f"{building_id}-C1"]

        if event_type == "WINTER_PEAK":
            for a in c1_apps:
                a.is_on = True
            return f"Activated all winter appliances on {building_id}-C1."
        if event_type == "SUDDEN_KETTLE":
            for a in c1_apps:
                if "Kettle" in a.name:
                    a.is_on = True
            return f"Electric Kettle switched ON on {building_id}-C1."
        if event_type == "VOLTAGE_SAG":
            self.voltage_offset_v = -18.0
            return "Injected -18V grid voltage sag."
        if event_type == "APPLIANCE_DISCONNECT":
            for a in c1_apps:
                if "Immersion" in a.name or "Kettle" in a.name:
                    a.is_on = False
            self.voltage_offset_v = 0.0
            return f"Disconnected heavy heating loads on {building_id}-C1."
        return "No matching event."

    def step(self, building_id: str, advance_minutes: int = 1) -> List[TelemetryFrame]:
        building = self.buildings[building_id]
        if self.is_running:
            self.sim_time += timedelta(minutes=advance_minutes)

        ambient_c = round(self._ambient_temp_for_hour(self.sim_time.hour), 1)
        frames: List[TelemetryFrame] = []

        for circuit in building.circuits:
            c_apps = [a for a in building.appliances if a.circuit_id == circuit.circuit_id]
            supply_v = circuit.rated_voltage_v + self.rng.uniform(-1.5, 1.5) + self.voltage_offset_v
            prev_thermal = self.thermal_memory.get(circuit.circuit_id, 0.0)

            calc = calculate_circuit_state(
                circuit=circuit,
                appliances=c_apps,
                supply_voltage_v=supply_v,
                ambient_temp_c=ambient_c,
                prev_thermal_index=prev_thermal,
            )
            self.thermal_memory[circuit.circuit_id] = calc["thermal_index"]

            frames.append(
                TelemetryFrame(
                    timestamp=self.sim_time,
                    circuit_id=circuit.circuit_id,
                    provenance=DataProvenance.OBSERVED_SIMULATED,
                    voltage_v=calc["voltage_v"],
                    current_a=calc["current_a"],
                    active_power_w=calc["active_power_w"],
                    reactive_power_var=calc["reactive_power_var"],
                    apparent_power_va=calc["apparent_power_va"],
                    power_factor=calc["power_factor"],
                    frequency_hz=round(50.0 + self.rng.uniform(-0.08, 0.08), 2),
                    ambient_temp_c=ambient_c,
                    utilization_pct=calc["utilization_pct"],
                    voltage_drop_v=calc["voltage_drop_v"],
                    thermal_index=calc["thermal_index"],
                    risk_level=calc["risk_level"],
                    active_appliances=calc["active_appliances"],
                )
            )
        return frames
