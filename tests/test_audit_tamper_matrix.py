import json
import shutil

from backend.audit.logger import TamperEvidentAuditLogger, verify_audit_log


def make_log(tmp_path, count=4):
    path = tmp_path / "audit.jsonl"
    logger = TamperEvidentAuditLogger(str(path))
    for i in range(count):
        logger.log_event({
            "event_id": f"evt-{i}", "timestamp": "2026-12-02T00:00:00+00:00",
            "agent_id": "agent-support-05", "tool_name": "support_search_kb",
            "action": "read", "resource_id": "res-pub-faq", "resource_classification": "PUBLIC",
            "risk_score": 10, "decision": "ALLOW", "triggered_signals": [],
            "reason": "Benign", "validation_status": "NOT_REQUIRED", "execution_status": "EXECUTED",
        })
    return path


def entries(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def test_change_existing_record_fails(tmp_path):
    path = make_log(tmp_path)
    rows = entries(path)
    rows[1]["risk_score"] = 99
    path.write_text("".join(json.dumps(row, separators=(",", ":")) + "\n" for row in rows), encoding="utf-8")
    result = verify_audit_log(path, check_db_checkpoint=False)
    assert not result["valid"]


def test_delete_intermediate_record_fails(tmp_path):
    path = make_log(tmp_path)
    rows = entries(path)
    del rows[1]
    path.write_text("".join(json.dumps(row, separators=(",", ":")) + "\n" for row in rows), encoding="utf-8")
    assert not verify_audit_log(path, check_db_checkpoint=False)["valid"]


def test_delete_final_record_fails(tmp_path, monkeypatch):
    db_path = tmp_path / "checkpoint.db"
    from backend.app.config import settings
    from backend.app.database import init_db
    monkeypatch.setattr(settings, "database_path", str(db_path))
    init_db(str(db_path))
    path = make_log(tmp_path)
    rows = entries(path)
    del rows[-1]
    path.write_text("".join(json.dumps(row, separators=(",", ":")) + "\n" for row in rows), encoding="utf-8")
    assert not verify_audit_log(path, check_db_checkpoint=True)["valid"]


def test_truncated_final_record_fails_checkpoint_verification(tmp_path, monkeypatch):
    db_path = tmp_path / "truncation-checkpoint.db"
    from backend.app.config import settings
    from backend.app.database import init_db

    monkeypatch.setattr(settings, "database_path", str(db_path))
    init_db(str(db_path))
    path = make_log(tmp_path)
    content = path.read_bytes()
    path.write_bytes(content[:-24])
    result = verify_audit_log(path, check_db_checkpoint=True)
    assert result["valid"] is False
    assert result["errors"]


def test_independent_checkpoint_detects_tail_truncation_and_checkpoint_tampering(tmp_path):
    path = make_log(tmp_path)
    checkpoint = path.with_name(path.name + ".checkpoint")
    content = path.read_bytes()
    path.write_bytes(content[:-24])
    result = verify_audit_log(path, check_db_checkpoint=True)
    assert not result["valid"]
    assert any("independent" in error.lower() for error in result["errors"])

    path.write_bytes(content)
    payload = json.loads(checkpoint.read_text(encoding="utf-8"))
    payload["last_sequence"] += 1
    checkpoint.write_text(json.dumps(payload), encoding="utf-8")
    result = verify_audit_log(path, check_db_checkpoint=True)
    assert not result["valid"]
    assert any("hmac" in error.lower() or "head mismatch" in error.lower() for error in result["errors"])


def test_reorder_and_malformed_insert_fail(tmp_path):
    path = make_log(tmp_path)
    rows = entries(path)
    rows[0], rows[1] = rows[1], rows[0]
    path.write_text("".join(json.dumps(row, separators=(",", ":")) + "\n" for row in rows), encoding="utf-8")
    assert not verify_audit_log(path, check_db_checkpoint=False)["valid"]

    path = make_log(tmp_path / "other")
    rows = entries(path)
    text = "".join(json.dumps(row, separators=(",", ":")) + "\n" for row in rows)
    text += "{not-json}\n"
    path.write_text(text, encoding="utf-8")
    assert not verify_audit_log(path, check_db_checkpoint=False)["valid"]


def test_append_unexpected_record_fails(tmp_path):
    path = make_log(tmp_path)
    rows = entries(path)
    unexpected = dict(rows[-1])
    unexpected["sequence"] = len(rows) + 1
    unexpected["event_id"] = "unexpected-append"
    unexpected["prev_hash"] = "unexpected-prev-hash"
    unexpected.pop("entry_hash", None)
    import hashlib
    import json as json_module
    canonical = json_module.dumps(unexpected, sort_keys=True, separators=(",", ":"))
    unexpected["entry_hash"] = hashlib.sha256(canonical.encode()).hexdigest()
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(unexpected, separators=(",", ":")) + "\n")
    result = verify_audit_log(path, check_db_checkpoint=False)
    assert not result["valid"]


def test_missing_database_checkpoint_is_an_integrity_failure(tmp_path, monkeypatch):
    from backend.app.config import settings
    from backend.app.database import init_db

    db_path = tmp_path / "empty-checkpoint.db"
    monkeypatch.setattr(settings, "database_path", str(db_path))
    init_db(str(db_path))
    path = tmp_path / "unanchored.jsonl"
    path.write_text("", encoding="utf-8")

    result = verify_audit_log(path, check_db_checkpoint=True)
    assert result["valid"] is False
    assert any("checkpoint is missing" in error.lower() for error in result["errors"])


def test_checkpoint_database_failure_is_an_integrity_failure(tmp_path, monkeypatch):
    import backend.audit.logger as audit_module

    path = make_log(tmp_path)

    def fail_connection():
        raise OSError("database unavailable")

    monkeypatch.setattr(audit_module, "get_connection", fail_connection)
    result = verify_audit_log(path, check_db_checkpoint=True)
    assert result["valid"] is False
    assert any("could not be verified" in error.lower() for error in result["errors"])
