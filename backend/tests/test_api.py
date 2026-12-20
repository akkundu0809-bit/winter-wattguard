from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_and_buildings():
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"

    b_res = client.get("/api/v1/buildings")
    assert b_res.status_code == 200
    assert len(b_res.json()) == 3


def test_event_injection_and_what_if_reduction():
    ev = client.post("/api/v1/simulation/events", json={"building_id": "H1", "event_type": "WINTER_PEAK"})
    assert ev.status_code == 200

    wi = client.post(
        "/api/v1/what-if/run",
        json={
            "building_id": "H1",
            "circuit_id": "H1-C1",
            "appliance_changes": {"H1-A2": False, "H1-A3": False},
        },
    )
    assert wi.status_code == 200
    data = wi.json()
    assert data["baseline"]["utilization_pct"] > 100.0
    assert data["alternative"]["utilization_pct"] < 70.0
    assert data["delta"]["active_power_w"] == -3500.0


def test_forecast_and_websocket():
    f_res = client.get("/api/v1/circuits/H1-C1/forecast")
    assert f_res.status_code == 200
    assert len(f_res.json()["forecast"]["forecasts"]) == 3

    with client.websocket_connect("/ws/telemetry/H1") as ws:
        payload = ws.receive_json()
        assert payload["building_id"] == "H1"
        assert len(payload["frames"]) == 4
