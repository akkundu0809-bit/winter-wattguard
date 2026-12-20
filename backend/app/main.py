import asyncio
from typing import Dict, Optional
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.ai_agent.bedrock_agent import explain_circuit_state
from app.aws.storage import storage
from app.config import settings
from app.forecasting.load_forecaster import forecast_circuit_load
from app.services.state_manager import state
from app.services.what_if import WHAT_IF_PRESETS, run_what_if_simulation

app = FastAPI(title=settings.app_name, version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class SimControlRequest(BaseModel):
    action: str
    seed: Optional[int] = 42


class EventInjectRequest(BaseModel):
    building_id: str
    event_type: str


class WhatIfRequest(BaseModel):
    building_id: str
    circuit_id: str
    appliance_changes: Dict[str, bool]


class AIExplainRequest(BaseModel):
    building_id: str
    circuit_id: str
    question: str = "Why is this circuit showing its current risk level and what should I inspect?"


@app.get("/api/v1/health")
def health_check():
    return {
        "status": "ok",
        "app": settings.app_name,
        "mode": settings.app_mode,
        "simulator_running": state.simulator.is_running,
        "aws": storage.get_status(),
    }


@app.get("/api/v1/buildings")
def list_buildings():
    results = []
    for b in state.buildings_list:
        latest = state.get_latest_frames(b.building_id)
        total_kw = round(sum(f.active_power_w for f in latest) / 1000.0, 2)
        max_util = max((f.utilization_pct for f in latest), default=0.0)
        results.append(
            {
                "building_id": b.building_id,
                "name": b.name,
                "location": b.location,
                "total_circuits": len(b.circuits),
                "total_load_kw": total_kw,
                "max_utilization_pct": max_util,
            }
        )
    return results


@app.get("/api/v1/buildings/{building_id}/network")
def get_building_network(building_id: str):
    if building_id not in state.simulator.buildings:
        raise HTTPException(status_code=404, detail="Building not found")
    building = state.simulator.buildings[building_id]
    latest_map = {f.circuit_id: f.model_dump(mode="json") for f in state.get_latest_frames(building_id)}
    return {
        "building": building.model_dump(mode="json"),
        "latest_telemetry": latest_map,
    }


@app.get("/api/v1/circuits/{circuit_id}/forecast")
def get_circuit_forecast(circuit_id: str):
    history = list(state.history.get(circuit_id, []))
    if not history:
        raise HTTPException(status_code=404, detail="Circuit not found or no telemetry history")

    rated_va = 3680.0
    for b in state.buildings_list:
        for c in b.circuits:
            if c.circuit_id == circuit_id:
                rated_va = c.rated_capacity_va

    power_series = [f.active_power_w for f in history]
    return {
        "circuit_id": circuit_id,
        "history": [
            {"timestamp": f.timestamp.isoformat(), "active_power_w": f.active_power_w}
            for f in history[-20:]
        ],
        "forecast": forecast_circuit_load(power_series, rated_capacity_w=rated_va, step_minutes=5),
    }


@app.get("/api/v1/alerts")
def get_alerts(building_id: Optional[str] = None, limit: int = 25):
    alerts = list(state.alerts)
    if building_id:
        alerts = [a for a in alerts if a.circuit_id.startswith(f"{building_id}-")]
    return [a.model_dump(mode="json") for a in alerts[:limit]]


@app.post("/api/v1/simulation/control")
def control_simulation(req: SimControlRequest):
    if req.action == "play":
        state.simulator.is_running = True
    elif req.action == "pause":
        state.simulator.is_running = False
    elif req.action == "reset":
        state.simulator.reset(seed=req.seed or 42)
    else:
        raise HTTPException(status_code=400, detail="Invalid action. Use play, pause, or reset.")
    return {"running": state.simulator.is_running, "seed": state.simulator.seed}


@app.post("/api/v1/simulation/events")
def inject_simulation_event(req: EventInjectRequest):
    if req.building_id not in state.simulator.buildings:
        raise HTTPException(status_code=404, detail="Building not found")
    msg = state.simulator.inject_event(req.building_id, req.event_type)
    frames = state.tick_building(req.building_id, advance_minutes=1)
    return {"message": msg, "frames": [f.model_dump(mode="json") for f in frames]}


@app.get("/api/v1/what-if/presets")
def get_what_if_presets():
    return WHAT_IF_PRESETS


@app.post("/api/v1/what-if/run")
def execute_what_if(req: WhatIfRequest):
    if req.building_id not in state.simulator.buildings:
        raise HTTPException(status_code=404, detail="Building not found")
    building = state.simulator.buildings[req.building_id]
    circuit = next((c for c in building.circuits if c.circuit_id == req.circuit_id), None)
    if not circuit:
        raise HTTPException(status_code=404, detail="Circuit not found")

    c_apps = [a for a in building.appliances if a.circuit_id == req.circuit_id]
    result = run_what_if_simulation(circuit, c_apps, req.appliance_changes)
    return storage.save_what_if_report(result)


@app.post("/api/v1/ai/explain")
def ai_explain_circuit(req: AIExplainRequest):
    history = list(state.history.get(req.circuit_id, []))
    if not history:
        raise HTTPException(status_code=404, detail="Circuit not found or no telemetry available")

    latest_frame = history[-1]
    circuit_alerts = [a for a in state.alerts if a.circuit_id == req.circuit_id]
    explanation, engine_used = explain_circuit_state(latest_frame, circuit_alerts, req.question)
    return {
        "circuit_id": req.circuit_id,
        "engine": engine_used,
        "explanation": explanation.model_dump(mode="json"),
    }


@app.get("/api/v1/reports/history")
def get_report_history():
    return {
        "aws_status": storage.get_status(),
        "reports": storage.list_reports(limit=15),
    }


@app.websocket("/ws/telemetry/{building_id}")
async def telemetry_websocket(websocket: WebSocket, building_id: str):
    await websocket.accept()
    if building_id not in state.simulator.buildings:
        await websocket.close(code=1008)
        return
    try:
        while True:
            frames = (
                state.tick_building(building_id, advance_minutes=1)
                if state.simulator.is_running
                else state.get_latest_frames(building_id)
            )
            await websocket.send_json(
                {
                    "building_id": building_id,
                    "running": state.simulator.is_running,
                    "frames": [f.model_dump(mode="json") for f in frames],
                }
            )
            await asyncio.sleep(2.0)
    except WebSocketDisconnect:
        return
