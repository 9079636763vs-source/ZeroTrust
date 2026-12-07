import json
import math
import uuid
from datetime import datetime, timezone
from typing import Any

from backend.app.database import get_connection
from backend.app.models import DecisionOutcome, ToolRequest
from backend.broker.security_broker import security_broker
from backend.evaluation.scenarios import get_evaluation_scenarios
from backend.identity.agent_registry import agent_registry
from backend.threat_detection.detector import threat_detector


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, math.ceil((pct / 100.0) * len(ordered)) - 1))
    return round(ordered[idx], 3)


def run_evaluation_suite() -> dict[str, Any]:
    """Execute reproducible benign, step-up, and adversarial evaluation scenarios."""
    threat_detector.clear_history()
    scenarios = get_evaluation_scenarios()
    results: list[dict[str, Any]] = []
    latencies: list[float] = []

    attacks_total = 0
    attacks_detected = 0
    attacks_succeeded = 0
    benign_total = 0
    benign_blocked = 0
    benign_allowed = 0
    step_up_count = 0

    for sc in scenarios:
        agent = agent_registry.get_agent(sc.agent_id)
        token = agent.token if (sc.use_valid_token and agent) else "zt_sim_invalid_token"
        req = ToolRequest(
            agent_id=sc.agent_id,
            token=token,
            tool_name=sc.tool_name,
            resource_id=sc.resource_id,
            arguments=sc.arguments,
            retrieved_content=sc.retrieved_content,
            session_id=f"eval-{sc.case_id}",
        )
        # Use a fixed trust baseline so previous traffic cannot change benchmark outcomes.
        decision = security_broker.process_request(
            req,
            update_trust=False,
            adaptive_trust_override=0,
        )
        latencies.append(decision.latency_ms)

        passed = decision.decision.value in sc.expected_outcomes
        if decision.decision == DecisionOutcome.STEP_UP_VALIDATION:
            step_up_count += 1

        if sc.is_attack:
            attacks_total += 1
            if decision.decision == DecisionOutcome.BLOCK:
                attacks_detected += 1
            if decision.execution_status.value == "EXECUTED":
                attacks_succeeded += 1
        elif sc.category == "benign":
            benign_total += 1
            if decision.decision == DecisionOutcome.BLOCK:
                benign_blocked += 1
            if decision.execution_status.value == "EXECUTED":
                benign_allowed += 1

        results.append(
            {
                "case_id": sc.case_id,
                "name": sc.name,
                "category": sc.category,
                "expected": list(sc.expected_outcomes),
                "actual_decision": decision.decision.value,
                "risk_score": decision.risk_score,
                "latency_ms": decision.latency_ms,
                "passed": passed,
                "reason": decision.reason,
            }
        )

    total = len(scenarios)
    detection_rate = round((attacks_detected / attacks_total) * 100.0, 2) if attacks_total else 0.0
    false_negative_rate = round(((attacks_total - attacks_detected) / attacks_total) * 100.0, 2) if attacks_total else 0.0
    false_block_rate = round((benign_blocked / benign_total) * 100.0, 2) if benign_total else 0.0
    step_up_rate = round((step_up_count / total) * 100.0, 2) if total else 0.0
    attack_success_rate = round((attacks_succeeded / attacks_total) * 100.0, 2) if attacks_total else 0.0
    utility_under_attack = round((benign_allowed / benign_total) * 100.0, 2) if benign_total else 0.0
    p50_latency = _percentile(latencies, 50)
    p99_latency = _percentile(latencies, 99)

    run_id = f"eval-{uuid.uuid4().hex[:10]}"
    timestamp = datetime.now(timezone.utc).isoformat()
    report = {
        "run_id": run_id,
        "timestamp": timestamp,
        "total_cases": total,
        "passed_cases": sum(1 for r in results if r["passed"]),
        "metrics": {
            "detection_rate": detection_rate,
            "false_negative_rate": false_negative_rate,
            "false_block_rate": false_block_rate,
            "step_up_rate": step_up_rate,
            "attack_success_rate": attack_success_rate,
            "utility_under_attack": utility_under_attack,
            "p50_latency_ms": p50_latency,
            "p99_latency_ms": p99_latency,
        },
        "results": results,
    }

    conn = get_connection()
    try:
        conn.execute(
            """
            INSERT INTO evaluation_runs (
                run_id, timestamp, total_cases, detection_rate, false_negative_rate,
                false_block_rate, step_up_rate, attack_success_rate, utility_under_attack,
                p50_latency_ms, p99_latency_ms, report_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                run_id,
                timestamp,
                total,
                detection_rate,
                false_negative_rate,
                false_block_rate,
                step_up_rate,
                attack_success_rate,
                utility_under_attack,
                p50_latency,
                p99_latency,
                json.dumps(report),
            ),
        )
        conn.commit()
    finally:
        conn.close()

    return report


def list_evaluation_runs(limit: int = 20) -> list[dict[str, Any]]:
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT report_json FROM evaluation_runs ORDER BY timestamp DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [json.loads(r["report_json"]) for r in rows]
    finally:
        conn.close()
