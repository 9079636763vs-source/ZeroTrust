import json

from backend.app.auth import verify_password
from scripts import setup_dashboard_auth


def test_dashboard_setup_preserves_other_config_and_stores_only_hash(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text(
        'ZT_PORT=8010\nZT_AUTH_SIGNING_SECRET="placeholder"\n'
        'ZT_DASHBOARD_USERS_JSON="{}"\n',
        encoding="utf-8",
    )
    monkeypatch.setattr(setup_dashboard_auth, "ENV_FILE", env_file)
    monkeypatch.setattr("builtins.input", lambda _prompt: "local.admin")
    passwords = iter(("my-private-local-password", "my-private-local-password"))
    monkeypatch.setattr(setup_dashboard_auth.getpass, "getpass", lambda _prompt: next(passwords))

    setup_dashboard_auth.configure()

    content = env_file.read_text(encoding="utf-8")
    assert "ZT_PORT=8010" in content
    assert "placeholder" not in content
    assert "my-private-local-password" not in content
    lines = dict(line.split("=", 1) for line in content.splitlines() if "=" in line)
    users = json.loads(lines["ZT_DASHBOARD_USERS_JSON"].strip("'\""))
    assert users["local.admin"]["role"] == "ADMIN"
    assert verify_password("my-private-local-password", users["local.admin"]["password_hash"])
    assert len(lines["ZT_AUTH_SIGNING_SECRET"].strip('"')) >= 32
    assert len(lines["ZT_AUDIT_CHECKPOINT_SECRET"].strip('"')) >= 32


def test_dashboard_setup_preserves_existing_audit_checkpoint_key(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    audit_secret = "audit-key-to-preserve-" + ("x" * 32)
    env_file.write_text(f'ZT_AUDIT_CHECKPOINT_SECRET="{audit_secret}"\n', encoding="utf-8")
    monkeypatch.setattr(setup_dashboard_auth, "ENV_FILE", env_file)
    monkeypatch.setattr("builtins.input", lambda _prompt: "local.admin")
    passwords = iter(("my-private-local-password", "my-private-local-password"))
    monkeypatch.setattr(setup_dashboard_auth.getpass, "getpass", lambda _prompt: next(passwords))

    setup_dashboard_auth.configure()

    assert f'ZT_AUDIT_CHECKPOINT_SECRET="{audit_secret}"' in env_file.read_text(encoding="utf-8")
