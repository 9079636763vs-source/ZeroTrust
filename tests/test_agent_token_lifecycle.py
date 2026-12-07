from backend.app.models import IdentityStatus, ToolRequest
from backend.broker.security_broker import security_broker
from backend.identity.agent_registry import agent_registry


def test_missing_invalid_suspended_and_revoked_credentials_are_denied():
    agent_id = "agent-support-05"
    missing = agent_registry.validate_identity(agent_id, None)
    invalid = agent_registry.validate_identity(agent_id, "bad-token")
    assert missing[0] is False
    assert invalid[0] is False

    agent_registry.set_status(agent_id, IdentityStatus.SUSPENDED)
    suspended = agent_registry.validate_identity(agent_id, "zt_sim_sup_5a6b7c8d9e0f")
    assert suspended[0] is False

    agent_registry.set_status(agent_id, IdentityStatus.ACTIVE)
    assert agent_registry.revoke_token(agent_id) is True
    revoked = agent_registry.validate_identity(agent_id, "zt_sim_sup_5a6b7c8d9e0f")
    assert revoked[0] is False


def test_token_rotation_rejects_old_and_accepts_new():
    agent_id = "agent-support-05"
    old_token = agent_registry.get_agent(agent_id).token
    new_token = agent_registry.rotate_token(agent_id)
    assert new_token
    assert agent_registry.validate_identity(agent_id, old_token)[0] is False
    assert agent_registry.validate_identity(agent_id, new_token)[0] is True


def test_revoked_agent_never_executes_tool():
    agent_id = "agent-support-05"
    agent = agent_registry.get_agent(agent_id)
    agent_registry.revoke_token(agent_id)
    decision = security_broker.process_request(ToolRequest(
        agent_id=agent_id,
        token=agent.token,
        tool_name="support_search_kb",
        resource_id="res-pub-faq",
        arguments={"query": "MFA setup"},
    ))
    assert decision.decision.value == "BLOCK"
    assert decision.execution_status.value == "BLOCKED"


def test_unknown_resource_is_blocked():
    agent = agent_registry.get_agent("agent-support-05")
    decision = security_broker.process_request(ToolRequest(
        agent_id=agent.agent_id,
        token=agent.token,
        tool_name="support_search_kb",
        resource_id="res-not-registered",
        arguments={"query": "help"},
    ))
    assert decision.decision.value == "BLOCK"
    assert decision.execution_status.value == "BLOCKED"
