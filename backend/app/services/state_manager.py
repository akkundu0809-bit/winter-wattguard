from collections import defaultdict, deque
from typing import Deque, Dict, List
from app.models.schemas import Building, RiskAlert, TelemetryFrame
from app.risk_engine.detector import evaluate_circuit_risk
from app.simulation.seed_data import build_sample_hostels
from app.simulation.telemetry_simulator import HostelTelemetrySimulator


class AppStateManager:
    def __init__(self, seed: int = 42):
        self.buildings_list: List[Building] = build_sample_hostels()
        self.simulator = HostelTelemetrySimulator(self.buildings_list, seed=seed)
        self.history: Dict[str, Deque[TelemetryFrame]] = defaultdict(lambda: deque(maxlen=60))
        self.alerts: Deque[RiskAlert] = deque(maxlen=100)
        self.scenario_logs: List[Dict] = []
        self._warm_up()

    def _warm_up(self) -> None:
        for b in self.buildings_list:
            for _ in range(15):
                self.tick_building(b.building_id, advance_minutes=5)

    def tick_building(self, building_id: str, advance_minutes: int = 1) -> List[TelemetryFrame]:
        building = self.simulator.buildings[building_id]
        circuit_map = {c.circuit_id: c for c in building.circuits}
        frames = self.simulator.step(building_id, advance_minutes=advance_minutes)

        for frame in frames:
            circuit = circuit_map[frame.circuit_id]
            prev_frames = list(self.history[frame.circuit_id])
            risk_level, new_alerts = evaluate_circuit_risk(circuit, frame, prev_frames)
            frame.risk_level = risk_level
            self.history[frame.circuit_id].append(frame)
            for alert in new_alerts:
                self.alerts.appendleft(alert)

        return frames

    def get_latest_frames(self, building_id: str) -> List[TelemetryFrame]:
        building = self.simulator.buildings[building_id]
        latest = []
        for c in building.circuits:
            if self.history[c.circuit_id]:
                latest.append(self.history[c.circuit_id][-1])
        return latest


state = AppStateManager(seed=42)
