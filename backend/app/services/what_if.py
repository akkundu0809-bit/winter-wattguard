import copy
from typing import Dict, List
from app.models.schemas import Appliance, Circuit
from app.simulation.electrical_engine import calculate_circuit_state

WHAT_IF_PRESETS = [
    {
        "preset_id": "winter_peak",
        "name": "Winter Peak Demand",
        "description": "All room heaters, immersion rod, and kettle running simultaneously at 7 PM.",
        "appliance_overrides": {"Heater": True, "Immersion": True, "Kettle": True, "Blanket": True},
    },
    {
        "preset_id": "simultaneous_heavy",
        "name": "Simultaneous Appliance Usage",
        "description": "Heater + Kettle ON, Immersion Rod OFF (borderline high loading).",
        "appliance_overrides": {"Heater": True, "Immersion": False, "Kettle": True, "Blanket": True},
    },
    {
        "preset_id": "optimized_schedule",
        "name": "Optimized Appliance Scheduling",
        "description": "Staggered winter policy: Heater + Blanket ON; Kettle & Immersion Rod shifted off-peak.",
        "appliance_overrides": {"Heater": True, "Immersion": False, "Kettle": False, "Blanket": True},
    },
]


def run_what_if_simulation(
    circuit: Circuit,
    current_appliances: List[Appliance],
    appliance_changes: Dict[str, bool],
    ambient_temp_c: float = 8.5,
) -> Dict:
    baseline = calculate_circuit_state(
        circuit=circuit,
        appliances=current_appliances,
        supply_voltage_v=circuit.rated_voltage_v,
        ambient_temp_c=ambient_temp_c,
    )

    alt_appliances = copy.deepcopy(current_appliances)
    for app in alt_appliances:
        if app.appliance_id in appliance_changes:
            app.is_on = appliance_changes[app.appliance_id]

    alternative = calculate_circuit_state(
        circuit=circuit,
        appliances=alt_appliances,
        supply_voltage_v=circuit.rated_voltage_v,
        ambient_temp_c=ambient_temp_c,
    )

    return {
        "circuit_id": circuit.circuit_id,
        "circuit_name": circuit.name,
        "rated_current_a": circuit.rated_current_a,
        "baseline": baseline,
        "alternative": alternative,
        "delta": {
            "active_power_w": round(alternative["active_power_w"] - baseline["active_power_w"], 1),
            "current_a": round(alternative["current_a"] - baseline["current_a"], 2),
            "utilization_pct": round(alternative["utilization_pct"] - baseline["utilization_pct"], 1),
            "voltage_drop_v": round(alternative["voltage_drop_v"] - baseline["voltage_drop_v"], 2),
            "thermal_index": round(alternative["thermal_index"] - baseline["thermal_index"], 3),
        },
        "safety_note": "Planning simulation only - does not replace physical MCB protection or licensed inspection.",
    }
