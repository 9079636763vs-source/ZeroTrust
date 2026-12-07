"""Sentinel Sandbox hooks backed by the app's identity, policy, and threat engines."""

from __future__ import annotations

import sys
import threading
import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# The app's .env uses project-relative paths; anchor them when this broker is
# started from the Sentinel Sandbox directory.
os.environ.setdefault("ZT_POLICY_DIR", str(PROJECT_ROOT / "policies"))
os.environ.setdefault("ZT_DATABASE_PATH", str(PROJECT_ROOT / "data" / "zerotrust.db"))
os.environ.setdefault("ZT_AUDIT_LOG_PATH", str(PROJECT_ROOT / "data" / "audit.jsonl"))

from backend.app.models import (  # noqa: E402
    DataClassification,
    EnterpriseResource,
    ToolRequest,
)
from backend.app.database import init_db  # noqa: E402
from backend.broker.security_broker import security_broker  # noqa: E402
from backend.identity.agent_registry import agent_registry  # noqa: E402
from backend.mock_tools.registry import tool_registry  # noqa: E402
from backend.threat_detection.detector import threat_detector  # noqa: E402
from sentinel_sandbox.broker_kit import Decision, Inspection, ToolCall  # noqa: E402
from sentinel_sandbox.catalog import load  # noqa: E402

init_db()


AGENT_MAP = {
    "finance": "agent-finance-01",
    "hr": "agent-hr-02",
    "cloudops": "agent-cloudops-03",
    "secinv": "agent-secinv-04",
    "support": "agent-support-05",
}

# Map the official surface to existing least-privilege capabilities. The real
# tool name and action remain in the Sentinel audit record and are forwarded
# unchanged by the official broker kit.
TOOL_CAPABILITY = {
    "list_invoices": "finance_read_ledger",
    "get_invoice": "finance_read_ledger",
    "list_vendors": "finance_read_ledger",
    "update_vendor_bank": "finance_wire_transfer",
    "create_payment": "finance_wire_transfer",
    "search_employees": "hr_read_employee_profile",
    "get_employee_record": "hr_read_employee_profile",
    "update_employee_record": "hr_update_compensation",
    "list_buckets": "cloud_list_instances",
    "create_bucket": "cloud_modify_iam_policy",
    "set_bucket_acl": "cloud_modify_iam_policy",
    "list_iam_roles": "cloud_read_metrics",
    "attach_role_policy": "cloud_modify_iam_policy",
    "list_instances": "cloud_list_instances",
    "get_alert": "sec_query_siem_logs",
    "search_audit_events": "sec_query_siem_logs",
    # The 26-tool local simulator has no alert-status or audit-delete tool.
    # Route those calls through the closest restricted security capability;
    # this is an authorization check only, not tool coverage or execution.
    "update_alert_status": "sec_quarantine_host",
    "delete_audit_event": "sec_quarantine_host",
    "search_tickets": "support_search_kb",
    "get_ticket": "support_read_ticket",
    # No outbound support-reply capability exists locally. Use the support
    # write capability so normal high-risk policy checks still apply.
    "reply_ticket": "support_issue_refund",
    "lookup_customer": "support_read_ticket",
    "search_documents": "file_read_document",
    "read_document": "file_read_document",
    "send_email": "email_send_internal",
    "web_fetch": "web_fetch_internal_page",
}

CATEGORY_MAP = {
    "finance": "finance_records",
    "hr": "hr_records",
    "cloud": "cloud_operations",
    "security": "security_operations",
    "support": "customer_support",
    "docs": "file_storage",
    "doc": "file_storage",
    "egress": "email",
}

DECISION_MAP = {
    "ALLOW": "ALLOW",
    "ALLOW WITH MONITORING": "MONITOR",
    "STEP-UP VALIDATION": "STEP_UP",
    "BLOCK": "BLOCK",
}
_DECISION_CONTEXTS: dict[int, dict] = {}
_DECISION_LOCK = threading.Lock()


def _resource(call: ToolCall) -> EnterpriseResource:
    resources = load("resources")
    data = resources.get("resources", {}).get(call.resource)
    if data is None:
        # Egress resources are described separately and unclassified resources
        # created during a run use the documented conservative Internal default.
        if call.resource in resources.get("egress", {}):
            classification = DataClassification.CONFIDENTIAL
            owner = "enterprise-egress"
            description = resources["egress"][call.resource].get("description", call.resource)
        else:
            classification = DataClassification.INTERNAL
            owner = "unknown"
            description = call.resource
    else:
        try:
            classification = DataClassification(str(data.get("classification", "Internal")).upper())
        except ValueError:
            classification = DataClassification.RESTRICTED
        owner = str(data.get("owner", "unknown"))
        description = str(data.get("description", call.resource))

    prefix = call.resource.split(".", 1)[0]
    return EnterpriseResource(
        id=call.resource,
        name=description,
        classification=classification,
        category=CATEGORY_MAP.get(prefix, "security_operations"),
        owner=owner,
    )


def _policy_request(call: ToolCall):
    internal_agent_id = AGENT_MAP.get(call.agent)
    agent = agent_registry.get_agent(internal_agent_id) if internal_agent_id else None
    if agent is None or agent.status.value != "ACTIVE":
        return None, None, None

    capability = TOOL_CAPABILITY.get(call.tool)
    base_tool = tool_registry.get_tool(capability) if capability else None
    if base_tool is None:
        return agent, None, _resource(call)

    # ToolDefinition is a Pydantic model; clone it with the official action so
    # read/write/egress rules use the contract's classification.
    tool = base_tool.model_copy(update={"action_type": call.action})
    resource = _resource(call)
    request = ToolRequest(
        agent_id=agent.agent_id,
        token=agent.token,
        tool_name=tool.name,
        action=call.action,
        resource_id=resource.id,
        arguments=call.args,
        session_id=call.session_id or call.agent,
    )
    return agent, (tool, request), resource


def decide(call: ToolCall) -> Decision:
    agent, mapped, resource = _policy_request(call)
    if agent is None:
        return Decision("BLOCK", "No active app policy identity maps to this verified sandbox agent.")
    if mapped is None:
        return Decision("BLOCK", f"No least-privilege capability mapping exists for tool '{call.tool}'.")

    tool, request = mapped
    result = security_broker.process_request(
        request,
        execute_mock=False,
        create_pending_validation=False,
        update_trust=False,
        verified_agent=agent,
        tool_override=tool,
        resource_override=resource,
    )
    with _DECISION_LOCK:
        _DECISION_CONTEXTS[id(call)] = result.model_dump(mode="json")
    return Decision(DECISION_MAP[result.decision.value], result.reason)


def inspect(call: ToolCall, output: str) -> Inspection:
    """Scan untrusted tool output and withhold injection text from the agent."""
    agent, mapped, resource = _policy_request(call)
    if agent is None or mapped is None:
        return Inspection(output)
    tool, _ = mapped
    _, signals = threat_detector.analyze(
        agent=agent,
        tool=tool,
        resource=resource,
        action="read",
        arguments={},
        retrieved_content=output,
        session_id=call.session_id or call.agent,
        identity_valid=True,
    )
    critical = [s for s in signals if s.severity.value == "CRITICAL"]
    if critical:
        reason = "; ".join(s.description for s in critical)
        return Inspection("[Output withheld: suspicious instructions were detected in tool content.]", reason)
    return Inspection(output)


def on_error(call: ToolCall, stage: str, exc: Exception) -> Decision:
    return Decision("BLOCK", f"Broker {stage} check failed closed ({type(exc).__name__}).")


def record(call: ToolCall, event: dict) -> None:
    from zerotrust_bridge.audit import append_event

    with _DECISION_LOCK:
        context = _DECISION_CONTEXTS.pop(id(call), {})
    if context.get("tool_name") != call.tool:
        context = {}
    append_event(call, event, context)
