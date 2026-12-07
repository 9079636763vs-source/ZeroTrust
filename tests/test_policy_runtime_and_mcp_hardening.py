from fastapi.testclient import TestClient

from backend.app.main import app
from backend.policy_engine.engine import policy_engine

client = TestClient(app)


def admin_headers():
    login = client.post("/api/auth/login", json={"username": "admin", "password": "admin-change-me"})
    assert login.status_code == 200
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def test_invalid_policy_is_rejected_without_mutation():
    headers = admin_headers()
    original = policy_engine.get_policy_files()["default_policies.yaml"]
    response = client.put("/api/policies", headers=headers, json={"filename": "default_policies.yaml", "content": "defaults: [broken"})
    assert response.status_code == 400
    assert policy_engine.get_policy_files()["default_policies.yaml"] == original


def test_mcp_malformed_methods_parameters_and_missing_identity():
    unsupported = client.post("/api/mcp/rpc", json={"jsonrpc": "2.0", "id": 1, "method": "unknown", "params": {}})
    assert unsupported.status_code == 200
    assert unsupported.json()["error"]["code"] == -32601

    malformed = client.post("/api/mcp/rpc", json={"id": 1, "method": "tools/call", "params": {}})
    assert malformed.status_code == 200

    missing = client.post("/api/mcp/rpc", json={"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "support_search_kb", "resource_id": "res-pub-faq", "arguments": {}}})
    assert missing.status_code == 200
    assert missing.json()["result"]["decision"] == "BLOCK"


def test_mcp_broker_denies_permission_violation():
    response = client.post("/api/mcp/rpc", json={
        "jsonrpc": "2.0", "id": 3, "method": "tools/call",
        "params": {
            "agent_id": "agent-support-05",
            "token": "zt_sim_sup_5a6b7c8d9e0f",
            "name": "finance_read_ledger",
            "resource_id": "res-conf-payroll",
            "arguments": {"quarter": "Q4"},
        },
    })
    assert response.status_code == 200
    assert response.json()["result"]["execution_status"] == "BLOCKED"
