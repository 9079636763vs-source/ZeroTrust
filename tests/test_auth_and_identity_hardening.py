from fastapi.testclient import TestClient
from fastapi import HTTPException
import pytest

from backend.app.auth import DashboardRole, create_token, decode_token, validate_auth_configuration
from backend.app.config import settings
from backend.app.main import app
import backend.app.auth as auth_module

client = TestClient(app)


def login(username="admin", password="admin-change-me"):
    return client.post("/api/auth/login", json={"username": username, "password": password})


def bearer(username="admin", password="admin-change-me"):
    response = login(username, password)
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_login_and_role_enforcement():
    assert login("unknown", "bad").status_code == 401
    assert client.get("/api/policies").status_code == 401

    viewer = bearer("viewer", "viewer-change-me")
    assert client.get("/api/policies", headers=viewer).status_code == 200
    assert client.put("/api/policies", headers=viewer, json={"filename": "default_policies.yaml", "content": "{}"}).status_code == 403

    analyst = bearer("analyst", "analyst-change-me")
    assert client.get("/api/audit/logs", headers=analyst).status_code == 200
    assert client.patch("/api/agents/agent-support-05/status", headers=analyst, json={"status": "SUSPENDED"}).status_code == 403


def test_agent_responses_never_return_tokens():
    response = client.get("/api/agents", headers=bearer())
    assert response.status_code == 200
    text = response.text.lower()
    assert "zt_sim" not in text
    assert "token" not in text

    validation = client.post(
        "/api/agents/validate",
        headers=bearer("analyst", "analyst-change-me"),
        json={"agent_id": "agent-support-05", "token": "zt_sim_sup_5a6b7c8d9e0f"},
    )
    assert validation.status_code == 200
    assert set(validation.json()) == {"valid", "message"}


def test_logout_revokes_session():
    response = login()
    token = response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    assert client.post("/api/auth/logout", headers=headers).status_code == 200
    assert client.get("/api/policies", headers=headers).status_code == 401


def test_startup_rejects_missing_or_placeholder_secrets(monkeypatch):
    monkeypatch.setattr(settings, "auth_signing_secret", "REPLACE_WITH_RANDOM_SECRET")
    with pytest.raises(RuntimeError, match="ZT_AUTH_SIGNING_SECRET"):
        validate_auth_configuration()
    monkeypatch.setattr(settings, "auth_signing_secret", "test-only-signing-secret-" + ("x" * 40))
    monkeypatch.setattr(settings, "audit_checkpoint_secret", "REPLACE_WITH_RANDOM_AUDIT_KEY")
    with pytest.raises(RuntimeError, match="ZT_AUDIT_CHECKPOINT_SECRET"):
        validate_auth_configuration()


def test_dashboard_token_expiry_is_enforced(monkeypatch):
    token = create_token("admin", DashboardRole.ADMIN)["access_token"]
    real_time = auth_module.time.time
    monkeypatch.setattr(auth_module.time, "time", lambda: real_time() + 3601)
    with pytest.raises(HTTPException) as exc:
        decode_token(token)
    assert exc.value.status_code == 401
    assert exc.value.detail == "Session has expired"


def test_login_rate_limit_is_applied_per_client():
    for _ in range(settings.auth_failed_login_threshold):
        assert login("no-such-user", "wrong-password").status_code == 401
    assert login("another-unknown-user", "wrong-password").status_code == 429
