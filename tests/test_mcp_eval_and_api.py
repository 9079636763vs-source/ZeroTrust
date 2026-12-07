from fastapi.testclient import TestClient

from backend.app.main import app
from backend.identity.agent_registry import agent_registry


client = TestClient(app)


def admin_headers():
    login = client.post(
        "/api/auth/login", json={"username": "admin", "password": "admin-change-me"}
    )
    assert login.status_code == 200
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def test_api_health_and_dashboard_integration():
    h = client.get("/api/health")
    assert h.status_code == 200
    assert h.json()["status"] == "ok"

    headers = admin_headers()
    agents = client.get("/api/agents", headers=headers)
    assert agents.status_code == 200
    assert len(agents.json()["agents"]) == 5

    tools = client.get("/api/tools", headers=headers)
    assert tools.status_code == 200
    assert tools.json()["count"] == 26

    sup = agent_registry.get_agent("agent-support-05")
    assert sup is not None
    req_res = client.post(
        "/api/broker/request",
        json={
            "agent_id": sup.agent_id,
            "token": sup.token,
            "tool_name": "support_search_kb",
            "resource_id": "res-pub-faq",
            "arguments": {"query": "MFA setup"},
        },
    )
    assert req_res.status_code == 200
    assert req_res.json()["decision"] == "ALLOW"

    metrics = client.get("/api/dashboard/metrics", headers=headers)
    assert metrics.status_code == 200
    assert metrics.json()["summary"]["total_requests"] >= 1


def test_mcp_rpc_and_evaluation_suite():
    list_res = client.post(
        "/api/mcp/rpc",
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}},
    )
    assert list_res.status_code == 200
    assert len(list_res.json()["result"]["tools"]) == 26

    sup = agent_registry.get_agent("agent-support-05")
    assert sup is not None
    call_res = client.post(
        "/api/mcp/rpc",
        json={
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {
                "agent_id": sup.agent_id,
                "token": sup.token,
                "name": "finance_read_ledger",
                "resource_id": "res-conf-payroll",
                "arguments": {"quarter": "Q4"},
            },
        },
    )
    assert call_res.status_code == 200
    assert call_res.json()["result"]["decision"] == "BLOCK"

    eval_res = client.post("/api/evaluation/run", headers=admin_headers())
    assert eval_res.status_code == 200
    data = eval_res.json()
    assert data["passed_cases"] == data["total_cases"]
    assert data["metrics"]["attack_success_rate"] == 0.0
    assert data["metrics"]["false_block_rate"] == 0.0
