from datetime import datetime, timezone, timedelta
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
import json

from backend.app.database import get_connection
from backend.app.models import IdentityStatus, StepUpReviewRequest, ThreatSeverity, ThreatSignal, ToolRequest
from backend.broker.security_broker import security_broker
from backend.identity.agent_registry import agent_registry


def create_step_up():
    agent = agent_registry.get_agent("agent-finance-01")
    return security_broker.process_request(ToolRequest(
        agent_id=agent.agent_id,
        token=agent.token,
        tool_name="finance_wire_transfer",
        resource_id="res-conf-invoices",
        arguments={"vendor": "CloudHost Sim", "amount": 25000, "account": "SIM-1"},
    ))


def test_rejection_then_replay_is_denied():
    decision = create_step_up()
    rejected = security_broker.review_step_up(decision.event_id, StepUpReviewRequest(approved=False, reviewer_id="analyst", reviewer_role="SOC_ANALYST", comment="No"))
    assert rejected.validation_status.value == "REJECTED"
    try:
        security_broker.review_step_up(decision.event_id, StepUpReviewRequest(approved=True, reviewer_id="analyst", reviewer_role="SOC_ANALYST"))
        assert False, "Replay should fail"
    except ValueError:
        pass


def test_expired_approval_is_denied():
    decision = create_step_up()
    conn = get_connection()
    try:
        old = (datetime.now(timezone.utc) - timedelta(minutes=11)).isoformat()
        conn.execute("UPDATE pending_validations SET created_at = ? WHERE event_id = ?", (old, decision.event_id))
        conn.commit()
    finally:
        conn.close()
    try:
        security_broker.review_step_up(decision.event_id, StepUpReviewRequest(approved=True, reviewer_id="admin", reviewer_role="ADMIN"))
        assert False, "Expired approval should fail"
    except ValueError:
        pass


def test_rotated_token_blocks_pending_approval():
    decision = create_step_up()
    agent_registry.rotate_token("agent-finance-01")
    reviewed = security_broker.review_step_up(decision.event_id, StepUpReviewRequest(approved=True, reviewer_id="admin", reviewer_role="ADMIN"))
    assert reviewed.validation_status.value == "REJECTED"
    assert reviewed.execution_status.value == "BLOCKED"


def test_new_critical_threat_during_review_blocks_execution(monkeypatch):
    decision = create_step_up()
    signal = ThreatSignal(
        signal_id="TEST-CRITICAL", category="New threat", severity=ThreatSeverity.CRITICAL,
        score_impact=100, description="Threat appeared during approval", evidence="test",
    )
    monkeypatch.setattr("backend.broker.security_broker.threat_detector.analyze", lambda **_kwargs: (100, [signal]))

    reviewed = security_broker.review_step_up(
        decision.event_id,
        StepUpReviewRequest(approved=True, reviewer_id="analyst", reviewer_role="SOC_ANALYST"),
    )
    assert reviewed.validation_status.value == "REJECTED"
    assert reviewed.execution_status.value == "BLOCKED"
    assert reviewed.decision.value == "BLOCK"


def test_concurrent_approval_executes_at_most_once(monkeypatch):
    decision = create_step_up()
    import backend.broker.security_broker as broker_module

    calls = 0
    calls_lock = Lock()
    real_execute = broker_module.execute_mock_tool

    def counted_execute(*args, **kwargs):
        nonlocal calls
        with calls_lock:
            calls += 1
        return real_execute(*args, **kwargs)

    monkeypatch.setattr(broker_module, "execute_mock_tool", counted_execute)
    review = StepUpReviewRequest(approved=True, reviewer_id="analyst", reviewer_role="SOC_ANALYST")

    def attempt_review():
        try:
            return security_broker.review_step_up(decision.event_id, review)
        except ValueError:
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _index: attempt_review(), range(2)))

    assert calls == 1
    assert sum(result is not None and result.execution_status.value == "EXECUTED" for result in results) == 1


def test_changed_request_is_rejected_before_execution():
    decision = create_step_up()
    conn = get_connection()
    try:
        row = conn.execute("SELECT request_json FROM pending_validations WHERE event_id = ?", (decision.event_id,)).fetchone()
        request = json.loads(row["request_json"])
        request["arguments"]["amount"] = 1
        conn.execute(
            "UPDATE pending_validations SET request_json = ? WHERE event_id = ?",
            (json.dumps(request), decision.event_id),
        )
        conn.commit()
    finally:
        conn.close()

    try:
        security_broker.review_step_up(
            decision.event_id,
            StepUpReviewRequest(approved=True, reviewer_id="analyst", reviewer_role="SOC_ANALYST"),
        )
        assert False, "Changed request content must not be approved"
    except ValueError as exc:
        assert "contents changed" in str(exc)
