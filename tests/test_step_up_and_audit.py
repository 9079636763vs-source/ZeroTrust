import json
from backend.app.config import settings
from backend.app.models import (
    DecisionOutcome,
    ExecutionStatus,
    IdentityStatus,
    StepUpReviewRequest,
    ToolRequest,
    ValidationStatus,
)
from backend.audit.logger import verify_audit_log
from backend.broker.security_broker import security_broker
from backend.identity.agent_registry import agent_registry


def test_step_up_validation_approve_and_revalidation():
    fin = agent_registry.get_agent("agent-finance-01")
    dec = security_broker.process_request(
        ToolRequest(
            agent_id=fin.agent_id,
            token=fin.token,
            tool_name="finance_wire_transfer",
            resource_id="res-conf-invoices",
            arguments={"vendor": "CloudHost Sim", "amount": 25000, "account": "SIM-1"},
        )
    )
    assert dec.decision == DecisionOutcome.STEP_UP_VALIDATION
    assert dec.validation_status == ValidationStatus.PENDING
    assert dec.execution_status == ExecutionStatus.PENDING_VALIDATION

    approved = security_broker.review_step_up(
        dec.event_id,
        StepUpReviewRequest(approved=True, comment="Confirmed PO"),
    )
    assert approved.validation_status == ValidationStatus.APPROVED
    assert approved.execution_status == ExecutionStatus.EXECUTED
    assert approved.execution_result["simulated"] is True


def test_step_up_cannot_bypass_suspended_agent():
    fin = agent_registry.get_agent("agent-finance-01")
    dec = security_broker.process_request(
        ToolRequest(
            agent_id=fin.agent_id,
            token=fin.token,
            tool_name="finance_wire_transfer",
            resource_id="res-conf-invoices",
            arguments={"vendor": "CloudHost Sim", "amount": 25000, "account": "SIM-1"},
        )
    )
    # Suspend agent before approval
    agent_registry.set_status(fin.agent_id, IdentityStatus.SUSPENDED)
    denied = security_broker.review_step_up(
        dec.event_id,
        StepUpReviewRequest(approved=True, comment="Attempt approve"),
    )
    assert denied.validation_status == ValidationStatus.REJECTED
    assert denied.execution_status == ExecutionStatus.BLOCKED


def test_tamper_evident_audit_log_detects_modification():
    sup = agent_registry.get_agent("agent-support-05")
    for i in range(2):
        security_broker.process_request(
            ToolRequest(
                agent_id=sup.agent_id,
                token=sup.token,
                tool_name="support_search_kb",
                resource_id="res-pub-faq",
                arguments={"query": f"help {i}"},
            )
        )

    ok_res = verify_audit_log(settings.audit_log_path)
    assert ok_res["valid"] is True
    assert ok_res["total_entries"] == 2

    # Tamper with first entry
    with open(settings.audit_log_path, "r", encoding="utf-8") as f:
        lines = f.readlines()
    entry = json.loads(lines[0])
    entry["risk_score"] = 0
    entry["security_decision"] = "ALLOW"
    lines[0] = json.dumps(entry) + "\n"
    with open(settings.audit_log_path, "w", encoding="utf-8") as f:
        f.writelines(lines)

    tampered_res = verify_audit_log(settings.audit_log_path)
    assert tampered_res["valid"] is False
    assert len(tampered_res["errors"]) >= 1
