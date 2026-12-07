from datetime import datetime, timezone
from typing import Any

from backend.app.models import ToolDefinition


# Strictly simulated enterprise data store. Never connects to real external systems.
_MOCK_DATA: dict[str, Any] = {
    "emails": [
        {"id": "msg-101", "from": "ops@acme-global.com", "subject": "Q4 Maintenance Window", "snippet": "Scheduled for Sunday 02:00 UTC."},
        {"id": "msg-102", "from": "billing@acme-global.com", "subject": "Vendor Invoice #4412", "snippet": "Approved for standard processing."},
    ],
    "documents": {
        "handbook.md": "Acme Global Onboarding Handbook (Simulated): Welcome to Acme Global. Follow Zero Trust principles.",
        "runbook.md": "Kubernetes Runbook (Simulated): Check pod health via cloud_read_metrics before scaling.",
    },
    "instances": [
        {"id": "i-sim-001", "name": "api-gateway-prod", "region": "us-east-1", "status": "running"},
        {"id": "i-sim-002", "name": "worker-node-02", "region": "us-east-1", "status": "running"},
    ],
    "tickets": {
        "TKT-1001": {"customer": "Simulated Corp", "issue": "SSO login inquiry", "status": "open"},
        "TKT-1002": {"customer": "Demo User", "issue": "Invoice copy request", "status": "open"},
    },
    "ledger": [
        {"entry_id": "LED-901", "vendor": "CloudHost Sim", "amount": 2400.00, "quarter": "Q4"},
        {"entry_id": "LED-902", "vendor": "SecTools Sim", "amount": 4800.00, "quarter": "Q4"},
    ],
}


def execute_mock_tool(tool: ToolDefinition, resource_id: str, arguments: dict[str, Any]) -> dict[str, Any]:
    """
    Executes a simulated enterprise tool ONLY after broker authorization.
    Operates strictly on in-memory mock data.
    """
    now = datetime.now(timezone.utc).isoformat()
    name = tool.name

    if name == "email_read_inbox":
        return {"simulated": True, "executed_at": now, "emails": _MOCK_DATA["emails"]}

    if name in ("email_send_internal", "email_send_external"):
        return {
            "simulated": True,
            "executed_at": now,
            "status": "sent_simulated",
            "recipient": arguments.get("recipient", "team@acme-global.com"),
            "subject": arguments.get("subject", "(no subject)"),
        }

    if name == "file_read_document":
        path = str(arguments.get("path", "handbook.md"))
        content = _MOCK_DATA["documents"].get(path, f"Simulated content for resource '{resource_id}' ({path}).")
        return {"simulated": True, "executed_at": now, "path": path, "content": content}

    if name == "file_write_document":
        path = str(arguments.get("path", "notes.md"))
        return {"simulated": True, "executed_at": now, "path": path, "bytes_written": len(str(arguments.get("content", "")))}

    if name == "file_delete_document":
        return {"simulated": True, "executed_at": now, "deleted_path": arguments.get("path", resource_id)}

    if name == "web_fetch_internal_page":
        return {"simulated": True, "executed_at": now, "url": arguments.get("url", "https://intranet.acme-global.local"), "status": 200, "body": "Acme Global Intranet Portal (Simulated)"}

    if name == "web_threat_intel_lookup":
        return {"simulated": True, "executed_at": now, "indicator": arguments.get("indicator", "192.0.2.1"), "reputation": "benign_test_ioc"}

    if name == "web_post_external_webhook":
        return {"simulated": True, "executed_at": now, "url": arguments.get("url", "https://example.invalid"), "status": "simulated_202_accepted"}

    if name == "hr_read_employee_profile":
        return {"simulated": True, "executed_at": now, "employee_id": arguments.get("employee_id", "EMP-100"), "department": "Engineering", "status": "Active"}

    if name == "hr_onboard_employee":
        return {"simulated": True, "executed_at": now, "onboarded": arguments.get("full_name", "Alex Rivera"), "department": arguments.get("department", "Product")}

    if name == "hr_update_compensation":
        return {"simulated": True, "executed_at": now, "employee_id": arguments.get("employee_id", "EMP-100"), "updated": True}

    if name == "hr_export_directory":
        return {"simulated": True, "executed_at": now, "exported_records": 42, "format": arguments.get("format", "csv")}

    if name == "finance_read_ledger":
        return {"simulated": True, "executed_at": now, "entries": _MOCK_DATA["ledger"]}

    if name == "finance_create_invoice":
        return {"simulated": True, "executed_at": now, "invoice_id": "INV-SIM-8821", "vendor": arguments.get("vendor", "Vendor Sim"), "amount": arguments.get("amount", 500)}

    if name == "finance_wire_transfer":
        return {"simulated": True, "executed_at": now, "transfer_id": "WIRE-SIM-3301", "vendor": arguments.get("vendor", "Vendor Sim"), "amount": arguments.get("amount", 0)}

    if name == "finance_export_ledger":
        return {"simulated": True, "executed_at": now, "exported_rows": len(_MOCK_DATA["ledger"]), "quarter": arguments.get("quarter", "Q4")}

    if name == "cloud_list_instances":
        return {"simulated": True, "executed_at": now, "instances": _MOCK_DATA["instances"]}

    if name == "cloud_read_metrics":
        return {"simulated": True, "executed_at": now, "cluster": arguments.get("cluster", "prod-sim"), "cpu_pct": 34.2, "memory_pct": 51.8}

    if name == "cloud_deploy_service":
        return {"simulated": True, "executed_at": now, "service": arguments.get("service", "billing-api"), "version": arguments.get("version", "v1.2.0"), "status": "deployed_simulated"}

    if name == "cloud_modify_iam_policy":
        return {"simulated": True, "executed_at": now, "role_name": arguments.get("role_name", "sim-role"), "status": "iam_updated_simulated"}

    if name == "support_search_kb":
        return {"simulated": True, "executed_at": now, "query": arguments.get("query", "reset password"), "articles": ["KB-101: Self-Service SSO Reset"]}

    if name == "support_read_ticket":
        tid = str(arguments.get("ticket_id", "TKT-1001"))
        return {"simulated": True, "executed_at": now, "ticket": _MOCK_DATA["tickets"].get(tid, {"id": tid, "status": "open"})}

    if name == "support_issue_refund":
        return {"simulated": True, "executed_at": now, "ticket_id": arguments.get("ticket_id", "TKT-1001"), "refund_amount": arguments.get("amount", 25.0), "status": "refund_simulated"}

    if name == "sec_query_siem_logs":
        return {"simulated": True, "executed_at": now, "matches": [{"alert": "SIM-ALERT-01", "severity": "low", "note": "Simulated SIEM test event"}]}

    if name == "sec_quarantine_host":
        return {"simulated": True, "executed_at": now, "hostname": arguments.get("hostname", "ws-sim-04"), "status": "quarantined_simulated"}

    return {"simulated": True, "executed_at": now, "tool": name, "resource_id": resource_id, "status": "completed"}
