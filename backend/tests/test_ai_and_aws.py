from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_ai_explain_structured_output_and_guardrail():
    res = client.post(
        "/api/v1/ai/explain",
        json={"building_id": "H1", "circuit_id": "H1-C1"},
    )
    assert res.status_code == 200
    body = res.json()
    exp = body["explanation"]
    assert exp["requires_human_inspection"] is True
    assert len(exp["evidence"]) >= 2
    assert exp["risk_level"] in ("NORMAL", "ELEVATED", "HIGH", "CRITICAL")


def test_reports_history_after_what_if():
    client.post(
        "/api/v1/what-if/run",
        json={"building_id": "H1", "circuit_id": "H1-C1", "appliance_changes": {"H1-A2": False}},
    )
    rep = client.get("/api/v1/reports/history")
    assert rep.status_code == 200
    assert len(rep.json()["reports"]) >= 1
