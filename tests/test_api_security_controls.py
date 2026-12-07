from fastapi.testclient import TestClient

from backend.app.main import app


client = TestClient(app)


def test_security_headers_are_present():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "no-referrer"
    assert response.headers["content-security-policy"].startswith("default-src 'self'")


def test_oversized_request_body_is_rejected_before_route_processing():
    response = client.post(
        "/api/mcp/rpc",
        content=b" " * (1_048_577),
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 413
    assert response.json()["detail"] == "Request body exceeds the 1 MiB limit."


def test_direct_admin_routes_require_authentication():
    checks = [
        ("put", "/api/policies", {"filename": "default_policies.yaml", "content": "{}"}),
        ("post", "/api/policies/reload", None),
        ("patch", "/api/agents/agent-support-05/status", {"status": "SUSPENDED"}),
        ("post", "/api/agents/validate", {"agent_id": "agent-support-05", "token": "guess"}),
        ("post", "/api/evaluation/run", None),
        ("post", "/api/evaluation/bronze-check", None),
    ]
    for method, path, body in checks:
        response = getattr(client, method)(path, json=body) if body is not None else getattr(client, method)(path)
        assert response.status_code == 401, f"{method.upper()} {path} returned {response.status_code}"
