from typing import List
from app.models.schemas import Appliance, Building, Circuit, PhaseType


def build_sample_hostels() -> List[Building]:
    """Creates 3 synthetic hostel buildings with realistic Indian winter loads."""
    hostels_meta = [
        ("H1", "Himalaya Boys Hostel", "North Campus"),
        ("H2", "Nilgiri Girls Hostel", "East Campus"),
        ("H3", "Vindhya PG Block", "West Campus"),
    ]

    buildings: List[Building] = []

    for b_id, b_name, loc in hostels_meta:
        circuits = [
            Circuit(
                circuit_id=f"{b_id}-C1",
                building_id=b_id,
                name="Circuit A: Rooms 101-105",
                phase_type=PhaseType.SINGLE_PHASE,
                rated_voltage_v=230.0,
                rated_current_a=16.0,
                connected_rooms=["101", "102", "103", "104", "105"],
            ),
            Circuit(
                circuit_id=f"{b_id}-C2",
                building_id=b_id,
                name="Circuit B: Rooms 106-110",
                phase_type=PhaseType.SINGLE_PHASE,
                rated_voltage_v=230.0,
                rated_current_a=16.0,
                connected_rooms=["106", "107", "108", "109", "110"],
            ),
            Circuit(
                circuit_id=f"{b_id}-C3",
                building_id=b_id,
                name="Circuit C: Common Area & Pantry",
                phase_type=PhaseType.SINGLE_PHASE,
                rated_voltage_v=230.0,
                rated_current_a=20.0,
                connected_rooms=["Common-Hall", "Pantry"],
            ),
            Circuit(
                circuit_id=f"{b_id}-C4",
                building_id=b_id,
                name="Circuit D: Computer Lab (3-Phase)",
                phase_type=PhaseType.THREE_PHASE,
                rated_voltage_v=400.0,
                rated_current_a=32.0,
                connected_rooms=["Lab-1"],
            ),
        ]

        peak_on = b_id == "H1"
        elevated_on = b_id == "H2"

        appliances = [
            Appliance(appliance_id=f"{b_id}-A1", name="Room Heater (1500W)", rated_power_w=1500, power_factor=0.99, room_id="101", circuit_id=f"{b_id}-C1", is_on=True),
            Appliance(appliance_id=f"{b_id}-A2", name="Immersion Rod (2000W)", rated_power_w=2000, power_factor=1.00, room_id="102", circuit_id=f"{b_id}-C1", is_on=peak_on),
            Appliance(appliance_id=f"{b_id}-A3", name="Electric Kettle (1500W)", rated_power_w=1500, power_factor=0.99, room_id="103", circuit_id=f"{b_id}-C1", is_on=peak_on or elevated_on),
            Appliance(appliance_id=f"{b_id}-A4", name="Electric Blanket (120W)", rated_power_w=120, power_factor=0.98, room_id="104", circuit_id=f"{b_id}-C1", is_on=True),
            Appliance(appliance_id=f"{b_id}-A5", name="Hair Dryer (1200W)", rated_power_w=1200, power_factor=0.92, room_id="106", circuit_id=f"{b_id}-C2", is_on=elevated_on),
            Appliance(appliance_id=f"{b_id}-A6", name="Room Heater (1500W)", rated_power_w=1500, power_factor=0.99, room_id="107", circuit_id=f"{b_id}-C2", is_on=True),
            Appliance(appliance_id=f"{b_id}-A7", name="Induction Cooktop (1800W)", rated_power_w=1800, power_factor=0.88, room_id="Pantry", circuit_id=f"{b_id}-C3", is_on=True),
            Appliance(appliance_id=f"{b_id}-A8", name="Lab Workstations + UPS (6000W)", rated_power_w=6000, power_factor=0.86, room_id="Lab-1", circuit_id=f"{b_id}-C4", is_on=True),
        ]

        buildings.append(Building(building_id=b_id, name=b_name, location=loc, circuits=circuits, appliances=appliances))

    return buildings
