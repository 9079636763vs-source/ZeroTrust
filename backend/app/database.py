import json
import sqlite3
from pathlib import Path
from typing import Any, Optional

from backend.app.config import settings


def get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    path = Path(db_path or settings.database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=30.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Optional[str] = None) -> None:
    conn = get_connection(db_path)
    try:
        cur = conn.cursor()
        # WAL allows concurrent readers while keeping the existing durable
        # per-transaction writes and audit checkpoint semantics.
        cur.execute("PRAGMA journal_mode=WAL")
        cur.execute("PRAGMA busy_timeout=30000")
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS security_events (
                event_id TEXT PRIMARY KEY,
                timestamp TEXT NOT NULL,
                agent_id TEXT NOT NULL,
                agent_role TEXT NOT NULL,
                tool_name TEXT NOT NULL,
                action TEXT NOT NULL,
                resource_id TEXT NOT NULL,
                resource_classification TEXT NOT NULL,
                decision TEXT NOT NULL,
                risk_score INTEGER NOT NULL,
                validation_status TEXT NOT NULL,
                execution_status TEXT NOT NULL,
                latency_ms REAL NOT NULL,
                payload_json TEXT NOT NULL
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS pending_validations (
                event_id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                agent_id TEXT NOT NULL,
                tool_name TEXT NOT NULL,
                resource_id TEXT NOT NULL,
                risk_score INTEGER NOT NULL,
                reason TEXT NOT NULL,
                status TEXT NOT NULL,
                reviewer_id TEXT,
                reviewed_at TEXT,
                review_comment TEXT,
                request_json TEXT NOT NULL
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS evaluation_runs (
                run_id TEXT PRIMARY KEY,
                timestamp TEXT NOT NULL,
                total_cases INTEGER NOT NULL,
                detection_rate REAL NOT NULL,
                false_negative_rate REAL NOT NULL,
                false_block_rate REAL NOT NULL,
                step_up_rate REAL NOT NULL,
                attack_success_rate REAL NOT NULL,
                utility_under_attack REAL NOT NULL,
                p50_latency_ms REAL NOT NULL,
                p99_latency_ms REAL NOT NULL,
                report_json TEXT NOT NULL
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS agent_trust_state (
                agent_id TEXT PRIMARY KEY,
                trust_score INTEGER NOT NULL,
                risk_adjustment INTEGER NOT NULL,
                recent_blocks INTEGER NOT NULL DEFAULT 0,
                recent_allows INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS agent_identity_state (
                agent_id TEXT PRIMARY KEY,
                status TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS audit_checkpoints (
                log_path TEXT PRIMARY KEY,
                last_sequence INTEGER NOT NULL,
                last_hash TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS revoked_dashboard_tokens (
                jti TEXT PRIMARY KEY,
                expires_at INTEGER NOT NULL
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS auth_login_attempts (
                client_key TEXT NOT NULL,
                attempted_at REAL NOT NULL
            )
            """
        )
        cur.execute("CREATE INDEX IF NOT EXISTS idx_auth_login_attempts_key_time ON auth_login_attempts(client_key, attempted_at)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_auth_login_attempts_time ON auth_login_attempts(attempted_at)")
        cur.execute("DELETE FROM revoked_dashboard_tokens WHERE expires_at <= strftime('%s', 'now')")
        cur.execute("PRAGMA table_info(pending_validations)")
        pending_columns = {row[1] for row in cur.fetchall()}
        if "request_hash" not in pending_columns:
            cur.execute("ALTER TABLE pending_validations ADD COLUMN request_hash TEXT")
        if "credential_hash" not in pending_columns:
            cur.execute("ALTER TABLE pending_validations ADD COLUMN credential_hash TEXT")
        conn.commit()
    finally:
        conn.close()


def save_event(decision_dict: dict[str, Any], db_path: Optional[str] = None) -> None:
    conn = get_connection(db_path)
    try:
        conn.execute(
            """
            INSERT OR REPLACE INTO security_events (
                event_id, timestamp, agent_id, agent_role, tool_name, action,
                resource_id, resource_classification, decision, risk_score,
                validation_status, execution_status, latency_ms, payload_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                decision_dict["event_id"],
                decision_dict["timestamp"],
                decision_dict["agent_id"],
                decision_dict["agent_role"],
                decision_dict["tool_name"],
                decision_dict["action"],
                decision_dict["resource_id"],
                decision_dict["resource_classification"],
                decision_dict["decision"],
                decision_dict["risk_score"],
                decision_dict["validation_status"],
                decision_dict["execution_status"],
                decision_dict.get("latency_ms", 0.0),
                json.dumps(decision_dict),
            ),
        )
        conn.commit()
    finally:
        conn.close()


def list_events(limit: int = 100, decision_filter: Optional[str] = None, agent_filter: Optional[str] = None, db_path: Optional[str] = None) -> list[dict[str, Any]]:
    conn = get_connection(db_path)
    try:
        query = "SELECT payload_json FROM security_events WHERE 1=1"
        params: list[Any] = []
        if decision_filter:
            query += " AND decision = ?"
            params.append(decision_filter)
        if agent_filter:
            query += " AND agent_id = ?"
            params.append(agent_filter)
        query += " ORDER BY timestamp DESC LIMIT ?"
        params.append(limit)
        rows = conn.execute(query, params).fetchall()
        return [json.loads(r["payload_json"]) for r in rows]
    finally:
        conn.close()


def get_event(event_id: str, db_path: Optional[str] = None) -> Optional[dict[str, Any]]:
    conn = get_connection(db_path)
    try:
        row = conn.execute("SELECT payload_json FROM security_events WHERE event_id = ?", (event_id,)).fetchone()
        return json.loads(row["payload_json"]) if row else None
    finally:
        conn.close()
