import json

import pytest

from backend.app.config import settings
from backend.app.auth import hash_password
from backend.app.database import init_db
from backend.app.models import IdentityStatus
from backend.audit.logger import audit_logger
from backend.identity.agent_registry import agent_registry
from backend.threat_detection.detector import threat_detector


_TEST_USERS_JSON = json.dumps({
    "admin": {"role": "ADMIN", "password_hash": hash_password("admin-change-me")},
    "analyst": {"role": "SOC_ANALYST", "password_hash": hash_password("analyst-change-me")},
    "viewer": {"role": "VIEWER", "password_hash": hash_password("viewer-change-me")},
})


@pytest.fixture(autouse=True)
def isolated_test_env(tmp_path, monkeypatch):
    """Isolate SQLite DB, audit log, and agent state per test."""
    db_file = tmp_path / "test_zerotrust.db"
    audit_file = tmp_path / "test_audit.jsonl"

    monkeypatch.setattr(settings, "database_path", str(db_file))
    monkeypatch.setattr(settings, "audit_log_path", str(audit_file))
    monkeypatch.setattr(settings, "auth_signing_secret", "test-only-signing-secret-" + ("x" * 40))
    monkeypatch.setattr(settings, "audit_checkpoint_secret", "test-only-audit-checkpoint-secret-" + ("y" * 32))
    monkeypatch.setattr(settings, "dashboard_users_json", _TEST_USERS_JSON)
    audit_logger.log_path = audit_file

    init_db(str(db_file))
    threat_detector.clear_history()

    # Reset all 5 agents to ACTIVE & full trust before each test
    agent_registry.reset_tokens()
    for agent in agent_registry.list_agents():
        agent_registry.set_status(agent.agent_id, IdentityStatus.ACTIVE)
        agent_registry.update_trust(agent.agent_id, 100, 0)

    yield
