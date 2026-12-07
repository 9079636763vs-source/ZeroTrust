from backend.app.models import DataClassification, IdentityStatus
from backend.identity.agent_registry import agent_registry
from backend.mock_tools.registry import tool_registry
from backend.policy_engine.engine import policy_engine


def test_five_enterprise_agents_exist():
    agents = agent_registry.list_agents()
    assert len(agents) == 5
    roles = {a.role for a in agents}
    assert roles == {
        "Finance Agent",
        "HR Agent",
        "Cloud Operations Agent",
        "Security Investigator Agent",
        "Customer Support Agent",
    }
    assert all(a.token_simulated and a.token.startswith("zt_sim_") for a in agents)


def test_identity_validation_rejects_bad_token_and_suspended():
    fin = agent_registry.get_agent("agent-finance-01")
    ok, _, _ = agent_registry.validate_identity("agent-finance-01", fin.token)
    assert ok is True

    bad_ok, _, _ = agent_registry.validate_identity("agent-finance-01", "wrong-token")
    assert bad_ok is False

    agent_registry.set_status("agent-finance-01", IdentityStatus.SUSPENDED)
    susp_ok, msg, _ = agent_registry.validate_identity("agent-finance-01", fin.token)
    assert susp_ok is False
    assert "SUSPENDED" in msg


def test_least_privilege_policy_and_classification():
    support = agent_registry.get_agent("agent-support-05")
    fin_tool = tool_registry.get_tool("finance_read_ledger")
    payroll = policy_engine.get_resource("res-conf-payroll")

    res = policy_engine.evaluate(
        agent=support,
        identity_valid=True,
        tool=fin_tool,
        resource=payroll,
        action="read",
        arguments={},
    )
    assert res.allowed_by_policy is False
    assert any("POL-002" in p for p in res.triggered_policies)
    assert any("POL-003" in p for p in res.triggered_policies)
    assert payroll.classification == DataClassification.CONFIDENTIAL
