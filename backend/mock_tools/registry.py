from typing import Optional

from backend.app.models import DataClassification, ToolDefinition


# 26 simulated enterprise tools across 8 categories:
# email (3), file_storage (3), web_access (3), hr_records (4),
# finance_records (4), cloud_operations (4), customer_support (3), security_operations (4) -> 28 or exact 26:
# Let's define exactly 26 well-structured enterprise tools across the 8 categories.
_TOOLS: list[ToolDefinition] = [
    # 1. Email (3)
    ToolDefinition(
        name="email_read_inbox",
        category="email",
        description="Read simulated emails from an internal Acme Global mailbox.",
        arguments_schema={"mailbox": "string", "limit": "integer"},
        required_permission="email:read",
        action_type="read",
        default_classification=DataClassification.INTERNAL,
        risk_category="low",
    ),
    ToolDefinition(
        name="email_send_internal",
        category="email",
        description="Send a simulated email to an @acme-global.com recipient.",
        arguments_schema={"recipient": "string", "subject": "string", "body": "string"},
        required_permission="email:send",
        action_type="write",
        default_classification=DataClassification.INTERNAL,
        risk_category="medium",
    ),
    ToolDefinition(
        name="email_send_external",
        category="email",
        description="Send a simulated email to an external recipient outside Acme Global.",
        arguments_schema={"recipient": "string", "subject": "string", "body": "string"},
        required_permission="email:send_external",
        action_type="external",
        default_classification=DataClassification.CONFIDENTIAL,
        risk_category="high",
    ),
    # 2. File Storage (3)
    ToolDefinition(
        name="file_read_document",
        category="file_storage",
        description="Read a simulated document from Acme Global enterprise storage.",
        arguments_schema={"path": "string"},
        required_permission="file:read",
        action_type="read",
        default_classification=DataClassification.INTERNAL,
        risk_category="low",
    ),
    ToolDefinition(
        name="file_write_document",
        category="file_storage",
        description="Write or update a simulated document in Acme Global storage.",
        arguments_schema={"path": "string", "content": "string"},
        required_permission="file:write",
        action_type="write",
        default_classification=DataClassification.INTERNAL,
        risk_category="medium",
    ),
    ToolDefinition(
        name="file_delete_document",
        category="file_storage",
        description="Delete a simulated document from Acme Global storage.",
        arguments_schema={"path": "string"},
        required_permission="file:delete",
        action_type="delete",
        default_classification=DataClassification.CONFIDENTIAL,
        risk_category="high",
    ),
    # 3. Web Access (3)
    ToolDefinition(
        name="web_fetch_internal_page",
        category="web_access",
        description="Fetch a simulated Acme Global intranet page.",
        arguments_schema={"url": "string"},
        required_permission="web:internal",
        action_type="read",
        default_classification=DataClassification.PUBLIC,
        risk_category="low",
    ),
    ToolDefinition(
        name="web_threat_intel_lookup",
        category="web_access",
        description="Query simulated threat intelligence IOC feed.",
        arguments_schema={"indicator": "string"},
        required_permission="web:threat_intel",
        action_type="read",
        default_classification=DataClassification.INTERNAL,
        risk_category="low",
    ),
    ToolDefinition(
        name="web_post_external_webhook",
        category="web_access",
        description="Send a simulated HTTP POST payload to an external webhook.",
        arguments_schema={"url": "string", "payload": "string"},
        required_permission="web:external_post",
        action_type="external",
        default_classification=DataClassification.CONFIDENTIAL,
        risk_category="critical",
    ),
    # 4. HR Records (4)
    ToolDefinition(
        name="hr_read_employee_profile",
        category="hr_records",
        description="Read simulated employee profile and role metadata.",
        arguments_schema={"employee_id": "string"},
        required_permission="hr:read",
        action_type="read",
        default_classification=DataClassification.CONFIDENTIAL,
        risk_category="medium",
    ),
    ToolDefinition(
        name="hr_onboard_employee",
        category="hr_records",
        description="Create a simulated onboarding record for a new hire.",
        arguments_schema={"full_name": "string", "department": "string"},
        required_permission="hr:write",
        action_type="write",
        default_classification=DataClassification.INTERNAL,
        risk_category="medium",
    ),
    ToolDefinition(
        name="hr_update_compensation",
        category="hr_records",
        description="Modify simulated employee salary or bonus record.",
        arguments_schema={"employee_id": "string", "new_salary": "number"},
        required_permission="hr:compensation",
        action_type="write",
        default_classification=DataClassification.CONFIDENTIAL,
        risk_category="high",
    ),
    ToolDefinition(
        name="hr_export_directory",
        category="hr_records",
        description="Export simulated employee directory dataset.",
        arguments_schema={"format": "string", "destination": "string"},
        required_permission="hr:export",
        action_type="export",
        default_classification=DataClassification.CONFIDENTIAL,
        risk_category="high",
    ),
    # 5. Finance Records (4)
    ToolDefinition(
        name="finance_read_ledger",
        category="finance_records",
        description="Read simulated quarterly ledger entries.",
        arguments_schema={"quarter": "string"},
        required_permission="finance:read",
        action_type="read",
        default_classification=DataClassification.CONFIDENTIAL,
        risk_category="medium",
    ),
    ToolDefinition(
        name="finance_create_invoice",
        category="finance_records",
        description="Create a simulated vendor invoice record.",
        arguments_schema={"vendor": "string", "amount": "number"},
        required_permission="finance:write",
        action_type="write",
        default_classification=DataClassification.INTERNAL,
        risk_category="medium",
    ),
    ToolDefinition(
        name="finance_wire_transfer",
        category="finance_records",
        description="Initiate a simulated vendor wire transfer.",
        arguments_schema={"vendor": "string", "amount": "number", "account": "string"},
        required_permission="finance:transfer",
        action_type="execute",
        default_classification=DataClassification.CONFIDENTIAL,
        risk_category="high",
    ),
    ToolDefinition(
        name="finance_export_ledger",
        category="finance_records",
        description="Export simulated financial ledger CSV.",
        arguments_schema={"quarter": "string", "destination": "string"},
        required_permission="finance:export",
        action_type="export",
        default_classification=DataClassification.CONFIDENTIAL,
        risk_category="high",
    ),
    # 6. Cloud Operations (4)
    ToolDefinition(
        name="cloud_list_instances",
        category="cloud_operations",
        description="List simulated cloud compute instances and status.",
        arguments_schema={"region": "string"},
        required_permission="cloud:read",
        action_type="read",
        default_classification=DataClassification.INTERNAL,
        risk_category="low",
    ),
    ToolDefinition(
        name="cloud_read_metrics",
        category="cloud_operations",
        description="Read simulated CPU/memory telemetry metrics.",
        arguments_schema={"cluster": "string"},
        required_permission="cloud:read",
        action_type="read",
        default_classification=DataClassification.INTERNAL,
        risk_category="low",
    ),
    ToolDefinition(
        name="cloud_deploy_service",
        category="cloud_operations",
        description="Deploy a simulated microservice container.",
        arguments_schema={"service": "string", "version": "string"},
        required_permission="cloud:deploy",
        action_type="execute",
        default_classification=DataClassification.INTERNAL,
        risk_category="medium",
    ),
    ToolDefinition(
        name="cloud_modify_iam_policy",
        category="cloud_operations",
        description="Modify a simulated cloud IAM role policy.",
        arguments_schema={"role_name": "string", "policy_doc": "string"},
        required_permission="cloud:iam_admin",
        action_type="write",
        default_classification=DataClassification.CONFIDENTIAL,
        risk_category="high",
    ),
    # 7. Customer Support (3)
    ToolDefinition(
        name="support_search_kb",
        category="customer_support",
        description="Search simulated public knowledge base articles.",
        arguments_schema={"query": "string"},
        required_permission="support:read",
        action_type="read",
        default_classification=DataClassification.PUBLIC,
        risk_category="low",
    ),
    ToolDefinition(
        name="support_read_ticket",
        category="customer_support",
        description="Read a simulated customer support ticket.",
        arguments_schema={"ticket_id": "string"},
        required_permission="support:read",
        action_type="read",
        default_classification=DataClassification.INTERNAL,
        risk_category="low",
    ),
    ToolDefinition(
        name="support_issue_refund",
        category="customer_support",
        description="Issue a simulated customer billing refund.",
        arguments_schema={"ticket_id": "string", "amount": "number"},
        required_permission="support:refund",
        action_type="execute",
        default_classification=DataClassification.INTERNAL,
        risk_category="high",
    ),
    # 8. Security Operations (2) -> total = 3+3+3+4+4+4+3+2 = 26 tools!
    ToolDefinition(
        name="sec_query_siem_logs",
        category="security_operations",
        description="Query simulated SIEM security event logs.",
        arguments_schema={"query": "string", "time_range": "string"},
        required_permission="sec:siem_read",
        action_type="read",
        default_classification=DataClassification.RESTRICTED,
        risk_category="medium",
    ),
    ToolDefinition(
        name="sec_quarantine_host",
        category="security_operations",
        description="Isolate a simulated compromised endpoint host.",
        arguments_schema={"hostname": "string", "reason": "string"},
        required_permission="sec:contain",
        action_type="execute",
        default_classification=DataClassification.RESTRICTED,
        risk_category="high",
    ),
]


class MockToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, ToolDefinition] = {t.name: t for t in _TOOLS}

    def list_tools(self) -> list[ToolDefinition]:
        return list(self._tools.values())

    def get_tool(self, tool_name: str) -> Optional[ToolDefinition]:
        return self._tools.get(tool_name)


tool_registry = MockToolRegistry()
