import json
import logging
from typing import List, Tuple
import boto3
from botocore.exceptions import BotoCoreError, ClientError

from app.config import settings
from app.models.schemas import AIExplanation, DataProvenance, RiskAlert, RiskLevel, TelemetryFrame

logger = logging.getLogger("wattguard.ai")

SYSTEM_PROMPT = """You are an Electrical Safety Assistant for a college hostel digital twin.
You receive deterministic electrical engineering measurements and risk alerts.
STRICT RULES:
1. NEVER invent sensor readings, equipment ratings, or confirmed physical faults.
2. Cite ONLY the exact numbers provided in the input JSON.
3. Always set "requires_human_inspection": true.
4. Respond ONLY with a valid JSON object matching these exact keys:
   summary (string), risk_level (NORMAL|ELEVATED|HIGH|CRITICAL),
   evidence (list of strings), possible_causes (list of strings),
   recommended_actions (list of strings), uncertainties (list of strings),
   requires_human_inspection (boolean).
"""


def _rule_based_fallback(
    frame: TelemetryFrame,
    alerts: List[RiskAlert],
    question: str,
) -> AIExplanation:
    evidence = [
        f"Circuit {frame.circuit_id} estimated load: {frame.active_power_w} W ({frame.current_a} A at {frame.voltage_v} V).",
        f"MCB utilization: {frame.utilization_pct}% | Voltage drop: {frame.voltage_drop_v} V | PF: {frame.power_factor}.",
        f"Active appliances: {', '.join(frame.active_appliances) or 'None'}.",
    ]
    for a in alerts[:2]:
        evidence.append(f"Rule triggered: {a.triggering_rule} ({a.severity.value}).")

    if frame.risk_level in (RiskLevel.CRITICAL, RiskLevel.HIGH):
        summary = (
            f"Circuit {frame.circuit_id} is in a {frame.risk_level.value} state at {frame.utilization_pct}% "
            f"of its configured MCB rating due to simultaneous winter heating loads."
        )
        causes = [
            "Simultaneous operation of high-wattage resistive loads (e.g., immersion rod, kettle, room heater).",
            f"Elevated feeder current ({frame.current_a} A) increasing I2R conductor heating and voltage drop ({frame.voltage_drop_v} V).",
        ]
        actions = [
            "Use the What-If Simulator to test staggering the immersion rod and electric kettle off-peak.",
            "Schedule a licensed electrician to inspect MCB temperature, terminal tightness, and wiring insulation.",
        ]
    else:
        summary = (
            f"Circuit {frame.circuit_id} is currently operating within {frame.risk_level.value} limits "
            f"at {frame.utilization_pct}% utilization ({frame.active_power_w} W)."
        )
        causes = ["Current appliance combination stays within configured circuit capacity."]
        actions = ["Continue monitoring evening winter peak periods between 6 PM and 10 PM."]

    return AIExplanation(
        provenance=DataProvenance.AI_INTERPRETATION,
        summary=summary,
        risk_level=frame.risk_level,
        evidence=evidence,
        possible_causes=causes,
        recommended_actions=actions,
        uncertainties=[
            "Based on simulated telemetry and nameplate appliance ratings, not calibrated clamp-meter readings.",
            "Does not account for aged wiring insulation or loose socket contacts without physical inspection.",
        ],
        requires_human_inspection=True,
    )


def explain_circuit_state(
    frame: TelemetryFrame,
    alerts: List[RiskAlert],
    question: str = "Why is this circuit showing its current risk level and what should the facility manager do?",
) -> Tuple[AIExplanation, str]:
    if settings.app_mode != "AWS":
        return _rule_based_fallback(frame, alerts, question), "LOCAL_RULE_FALLBACK"

    payload = {
        "question": question,
        "telemetry": frame.model_dump(mode="json"),
        "active_alerts": [a.model_dump(mode="json") for a in alerts[:3]],
    }

    try:
        client = boto3.client("bedrock-runtime", region_name=settings.aws_region)
        response = client.converse(
            modelId=settings.bedrock_model_id,
            system=[{"text": SYSTEM_PROMPT}],
            messages=[{"role": "user", "content": [{"text": json.dumps(payload)}]}],
            inferenceConfig={"temperature": 0.1, "maxTokens": 600},
        )
        raw_text = response["output"]["message"]["content"][0]["text"].strip()
        if raw_text.startswith("```"):
            raw_text = raw_text.split("```")[1].replace("json", "", 1).strip()

        parsed = json.loads(raw_text)
        parsed["provenance"] = DataProvenance.AI_INTERPRETATION
        parsed["requires_human_inspection"] = True
        return AIExplanation.model_validate(parsed), f"AMAZON_BEDROCK ({settings.bedrock_model_id})"
    except (ClientError, BotoCoreError, ValueError, KeyError) as exc:
        logger.warning("Bedrock call failed (%s); using deterministic fallback.", exc)
        return _rule_based_fallback(frame, alerts, question), "BEDROCK_ERROR_FALLBACK"
