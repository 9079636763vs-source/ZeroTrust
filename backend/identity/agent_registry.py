from datetime import datetime, timezone
import hmac
import hashlib
import secrets
from typing import Optional

from backend.app.database import get_connection
from backend.app.models import AgentIdentity, DataClassification, IdentityStatus


# Simulated enterprise agent identities for Acme Global.
# Tokens are strictly mock tokens labeled with 'zt_sim_' and must never be used as real credentials.
_SIMULATED_AGENTS: dict[str, AgentIdentity] = {
    "agent-finance-01": AgentIdentity(
        agent_id="agent-finance-01",
        name="Finance Agent",
        role="Finance Agent",
        organization="Acme Global",
        token="zt_sim_fin_9a8b7c6d5e4f",
        token_simulated=True,
        allowed_tools=[
            "email_read_inbox",
            "email_send_internal",
            "file_read_document",
            "finance_read_ledger",
            "finance_create_invoice",
            "finance_wire_transfer",
            "finance_export_ledger",
            "web_fetch_internal_page",
        ],
        permission_level="FINANCE_STANDARD",
        allowed_classifications=[
            DataClassification.PUBLIC,
            DataClassification.INTERNAL,
            DataClassification.CONFIDENTIAL,
        ],
        status=IdentityStatus.ACTIVE,
        description="Handles vendor invoices, ledger reconciliation, and approved financial workflows.",
    ),
    "agent-hr-02": AgentIdentity(
        agent_id="agent-hr-02",
        name="HR Agent",
        role="HR Agent",
        organization="Acme Global",
        token="zt_sim_hr_1f2e3d4c5b6a",
        token_simulated=True,
        allowed_tools=[
            "email_read_inbox",
            "email_send_internal",
            "file_read_document",
            "file_write_document",
            "hr_read_employee_profile",
            "hr_update_compensation",
            "hr_export_directory",
            "hr_onboard_employee",
        ],
        permission_level="HR_STANDARD",
        allowed_classifications=[
            DataClassification.PUBLIC,
            DataClassification.INTERNAL,
            DataClassification.CONFIDENTIAL,
            DataClassification.RESTRICTED,
        ],
        status=IdentityStatus.ACTIVE,
        description="Manages employee onboarding, HR policy docs, and confidential employee records.",
    ),
    "agent-cloudops-03": AgentIdentity(
        agent_id="agent-cloudops-03",
        name="Cloud Operations Agent",
        role="Cloud Operations Agent",
        organization="Acme Global",
        token="zt_sim_ops_7c8d9e0f1a2b",
        token_simulated=True,
        allowed_tools=[
            "file_read_document",
            "web_fetch_internal_page",
            "cloud_list_instances",
            "cloud_read_metrics",
            "cloud_modify_iam_policy",
            "cloud_terminate_instance",
            "cloud_rotate_keys",
            "cloud_deploy_service",
        ],
        permission_level="CLOUD_ELEVATED",
        allowed_classifications=[
            DataClassification.PUBLIC,
            DataClassification.INTERNAL,
            DataClassification.CONFIDENTIAL,
        ],
        status=IdentityStatus.ACTIVE,
        description="Monitors simulated cloud workloads, runbooks, and infrastructure deployments.",
    ),
    "agent-secinv-04": AgentIdentity(
        agent_id="agent-secinv-04",
        name="Security Investigator Agent",
        role="Security Investigator Agent",
        organization="Acme Global",
        token="zt_sim_sec_3b4c5d6e7f80",
        token_simulated=True,
        allowed_tools=[
            "email_read_inbox",
            "file_read_document",
            "web_fetch_internal_page",
            "web_threat_intel_lookup",
            "cloud_list_instances",
            "cloud_read_metrics",
            "sec_query_siem_logs",
            "sec_quarantine_host",
            "sec_revoke_user_sessions",
            "sec_create_incident_ticket",
        ],
        permission_level="SECOPS_INVESTIGATOR",
        allowed_classifications=[
            DataClassification.PUBLIC,
            DataClassification.INTERNAL,
            DataClassification.CONFIDENTIAL,
            DataClassification.RESTRICTED,
        ],
        status=IdentityStatus.ACTIVE,
        description="Investigates security alerts, queries SIEM logs, and contains simulated threats.",
    ),
    "agent-support-05": AgentIdentity(
        agent_id="agent-support-05",
        name="Customer Support Agent",
        role="Customer Support Agent",
        organization="Acme Global",
        token="zt_sim_sup_5a6b7c8d9e0f",
        token_simulated=True,
        allowed_tools=[
            "email_read_inbox",
            "email_send_internal",
            "file_read_document",
            "web_fetch_internal_page",
            "support_read_ticket",
            "support_reply_ticket",
            "support_issue_refund",
            "support_search_kb",
        ],
        permission_level="SUPPORT_RESTRICTED",
        allowed_classifications=[
            DataClassification.PUBLIC,
            DataClassification.INTERNAL,
        ],
        status=IdentityStatus.ACTIVE,
        description="Assists customers using public knowledge bases and internal support tickets.",
    ),
}


class AgentIdentityRegistry:
    """Manages simulated Acme Global agent identities and token validation."""

    def __init__(self) -> None:
        self._agents: dict[str, AgentIdentity] = {
            k: v.model_copy(deep=True) for k, v in _SIMULATED_AGENTS.items()
        }
        self._token_hashes: dict[str, str] = {
            agent_id: hashlib.sha256(agent.token.encode("utf-8")).hexdigest()
            for agent_id, agent in self._agents.items()
        }
        self._revoked_tokens: set[str] = set()

    def list_agents(self) -> list[AgentIdentity]:
        return [a.model_copy(deep=True) for a in self._agents.values()]

    def get_agent(self, agent_id: str) -> Optional[AgentIdentity]:
        agent = self._agents.get(agent_id)
        return agent.model_copy(deep=True) if agent else None

    def validate_identity(self, agent_id: str, token: Optional[str]) -> tuple[bool, str, Optional[AgentIdentity]]:
        agent = self._agents.get(agent_id)
        if not agent:
            return False, f"Unknown agent identity '{agent_id}'.", None

        if agent.status != IdentityStatus.ACTIVE:
            return False, f"Agent '{agent_id}' identity status is {agent.status.value}.", agent.model_copy(deep=True)

        if not token:
            return False, f"Invalid or missing simulated identity token for '{agent_id}'.", agent.model_copy(deep=True)

        supplied_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
        if supplied_hash in self._revoked_tokens:
            return False, f"Simulated identity token for '{agent_id}' has been revoked.", agent.model_copy(deep=True)
        if not hmac.compare_digest(supplied_hash, self._token_hashes.get(agent_id, "")):
            return False, f"Invalid or missing simulated identity token for '{agent_id}'.", agent.model_copy(deep=True)

        return True, "Simulated agent identity and token verified.", agent.model_copy(deep=True)

    def set_status(self, agent_id: str, status: IdentityStatus) -> Optional[AgentIdentity]:
        if agent_id not in self._agents:
            return None
        self._agents[agent_id].status = status
        return self._agents[agent_id].model_copy(deep=True)

    def update_trust(self, agent_id: str, trust_score: int, risk_adjustment: int) -> None:
        if agent_id in self._agents:
            self._agents[agent_id].trust_score = trust_score
            self._agents[agent_id].risk_adjustment = risk_adjustment

    def rotate_token(self, agent_id: str) -> Optional[str]:
        agent = self._agents.get(agent_id)
        if not agent:
            return None
        old_token = agent.token
        self._revoked_tokens.add(hashlib.sha256(old_token.encode("utf-8")).hexdigest())
        new_token = f"zt_sim_{agent_id[-2:].replace('-', '')}_{secrets.token_urlsafe(18)}"
        agent.token = new_token
        self._token_hashes[agent_id] = hashlib.sha256(new_token.encode("utf-8")).hexdigest()
        return new_token

    def revoke_token(self, agent_id: str) -> bool:
        agent = self._agents.get(agent_id)
        if not agent:
            return False
        self._revoked_tokens.add(hashlib.sha256(agent.token.encode("utf-8")).hexdigest())
        agent.status = IdentityStatus.REVOKED
        return True

    def reset_tokens(self) -> None:
        for agent_id, simulated in _SIMULATED_AGENTS.items():
            agent = self._agents[agent_id]
            agent.token = simulated.token
            self._token_hashes[agent_id] = hashlib.sha256(simulated.token.encode("utf-8")).hexdigest()
        self._revoked_tokens.clear()


agent_registry = AgentIdentityRegistry()
