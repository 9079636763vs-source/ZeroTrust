import hashlib
import hmac
import json
import os
import re
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
import threading
from threading import Lock
from typing import Any, Optional

from backend.app.config import settings
from backend.app.database import get_connection


GENESIS_HASH = "0" * 64

_SENSITIVE_REDACT_PATTERNS = [
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[REDACTED_SSN]"),
    (re.compile(r"\b(?:4[0-9]{12}(?:[0-9]{3})?|5[1-5][0-9]{14})\b"), "[REDACTED_CARD]"),
    (
        re.compile(
            r"(?i)(api[_-]?key|secret[_-]?key|private[_-]?key|password|token)\s*([:=])\s*['\"]?[A-Za-z0-9_\-!@#$%^&*.]{4,}['\"]?"
        ),
        r"\1\2[REDACTED_SECRET]",
    ),
    (re.compile(r"(?i)\bbearer\s+[a-z0-9\-_.]{8,}\b"), "Bearer [REDACTED_TOKEN]"),
    (re.compile(r"-----BEGIN\s+(?:RSA\s+)?PRIVATE\s+KEY-----.*?-----END\s+(?:RSA\s+)?PRIVATE\s+KEY-----", re.DOTALL), "[REDACTED_PEM_KEY]"),
]


def sanitize_log_text(text: str) -> str:
    """Redact potential PII, secrets, or tokens before writing audit records."""
    sanitized = str(text)
    for pattern, repl in _SENSITIVE_REDACT_PATTERNS:
        sanitized = pattern.sub(repl, sanitized)
    return sanitized


def sanitize_dict(obj: Any) -> Any:
    """Recursively sanitize dictionary values for safe storage/replay."""
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if any(s in str(k).lower() for s in ("password", "secret", "api_key", "token", "private_key")):
                out[k] = "[REDACTED_SECRET]"
            else:
                out[k] = sanitize_dict(v)
        return out
    if isinstance(obj, list):
        return [sanitize_dict(i) for i in obj]
    if isinstance(obj, str):
        return sanitize_log_text(obj)
    return obj


def compute_entry_hash(entry_without_hash: dict[str, Any]) -> str:
    """Deterministically hash an audit entry dictionary using SHA-256."""
    canonical = json.dumps(entry_without_hash, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _checkpoint_path(log_path: Path) -> Path:
    return log_path.with_name(log_path.name + ".checkpoint")


@contextmanager
def _interprocess_audit_lock(log_path: Path):
    """Serialize appends across threads and separate server worker processes."""
    lock_path = log_path.with_name(log_path.name + ".lock")
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open("a+b") as handle:
        handle.seek(0, os.SEEK_END)
        if handle.tell() == 0:
            handle.write(b"\0")
            handle.flush()
        handle.seek(0)
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
            try:
                yield
            finally:
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def _checkpoint_key() -> bytes:
    # The signing secret is supplied separately from the audit and checkpoint
    # files. A host-level attacker who can replace those files but cannot read
    # process secrets cannot forge a new trusted head.
    secret = settings.audit_checkpoint_secret.encode("utf-8")
    if len(secret) < 32:
        raise RuntimeError("ZT_AUDIT_CHECKPOINT_SECRET must contain at least 32 random characters.")
    return hmac.new(secret, b"zerotrust-audit-checkpoint-v1", hashlib.sha256).digest()


def _write_independent_checkpoint(log_path: Path, seq: int, entry_hash: str) -> None:
    body = {"log": str(log_path.resolve()), "last_sequence": seq, "last_hash": entry_hash}
    canonical = json.dumps(body, sort_keys=True, separators=(",", ":"))
    body["hmac"] = hmac.new(_checkpoint_key(), canonical.encode("utf-8"), hashlib.sha256).hexdigest()
    checkpoint = _checkpoint_path(log_path)
    temporary = checkpoint.with_name(f"{checkpoint.name}.tmp-{os.getpid()}-{threading.get_ident()}")
    with temporary.open("w", encoding="utf-8", newline="\n") as destination:
        destination.write(json.dumps(body, separators=(",", ":")) + "\n")
        destination.flush()
        os.fsync(destination.fileno())
    try:
        os.replace(temporary, checkpoint)
    except PermissionError:
        # Some Windows security scanners briefly hold the destination open.
        # Fall back to a locked in-place replacement. If interrupted, the HMAC
        # verifier fails closed and requires checkpoint recovery.
        with checkpoint.open("wb") as destination:
            destination.write(temporary.read_bytes())
            destination.flush()
            os.fsync(destination.fileno())
        temporary.unlink(missing_ok=True)


def _verify_independent_checkpoint(log_path: Path, seq: int, entry_hash: str) -> None:
    payload = json.loads(_checkpoint_path(log_path).read_text(encoding="utf-8"))
    claimed = payload.pop("hmac")
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    expected = hmac.new(_checkpoint_key(), canonical.encode("utf-8"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(str(claimed), expected):
        raise ValueError("independent checkpoint HMAC mismatch")
    if payload != {"log": str(log_path.resolve()), "last_sequence": seq, "last_hash": entry_hash}:
        raise ValueError("independent checkpoint head mismatch (tail may have been changed or removed)")


class TamperEvidentAuditLogger:
    """Append-only JSON Lines logger with cryptographic SHA-256 hash chaining."""

    def __init__(self, log_path: Optional[str] = None) -> None:
        self.log_path = Path(log_path or settings.audit_log_path)
        self._lock = Lock()

    def _get_last_state(self) -> tuple[int, str]:
        if not self.log_path.exists():
            return 0, GENESIS_HASH
        # Audit records are short. Read a bounded tail so appending remains O(1)
        # as the append-only log grows instead of rescanning the complete history.
        with self.log_path.open("rb") as log_file:
            log_file.seek(0, 2)
            size = log_file.tell()
            if size == 0:
                return 0, GENESIS_HASH
            tail_size = min(size, 16 * 1024)
            log_file.seek(size - tail_size)
            tail = log_file.read(tail_size)
            if size > tail_size:
                boundary = tail.find(b"\n")
                if boundary < 0:
                    # Defensive fallback for an unexpectedly large single line.
                    log_file.seek(0)
                    tail = log_file.read()
                else:
                    tail = tail[boundary + 1:]
        lines = [line.strip() for line in tail.decode("utf-8").splitlines() if line.strip()]
        if not lines:
            return 0, GENESIS_HASH
        last_entry = json.loads(lines[-1])
        return int(last_entry["sequence"]), str(last_entry["entry_hash"])

    def _record_checkpoint(self, seq: int, entry_hash: str) -> None:
        try:
            conn = get_connection()
            try:
                conn.execute(
                    """
                    INSERT INTO audit_checkpoints (log_path, last_sequence, last_hash, updated_at)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(log_path) DO UPDATE SET
                        last_sequence = excluded.last_sequence,
                        last_hash = excluded.last_hash,
                        updated_at = excluded.updated_at
                    """,
                    (str(self.log_path.resolve()), seq, entry_hash, datetime.now(timezone.utc).isoformat()),
                )
                conn.commit()
            finally:
                conn.close()
        except Exception as exc:
            # A log without its durable database anchor must not be reported as intact.
            raise RuntimeError("Could not persist audit integrity checkpoint.") from exc

    def log_event(self, decision_dict: dict[str, Any]) -> dict[str, Any]:
        """Append a sanitized security decision record to the hash-chained JSONL log."""
        with self._lock, _interprocess_audit_lock(self.log_path):
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            if self.log_path.exists() and self.log_path.stat().st_size and not _checkpoint_path(self.log_path).exists():
                legacy = verify_audit_log(
                    self.log_path,
                    check_db_checkpoint=True,
                    check_independent_checkpoint=False,
                )
                if not legacy["valid"]:
                    raise RuntimeError("Refusing to append: legacy audit log does not match its stored checkpoint.")
                legacy_seq, legacy_hash = self._get_last_state()
                _write_independent_checkpoint(self.log_path, legacy_seq, legacy_hash)
            last_seq, prev_hash = self._get_last_state()
            seq = last_seq + 1

            record = {
                "sequence": seq,
                "event_id": decision_dict["event_id"],
                "timestamp": decision_dict["timestamp"],
                "agent_id": decision_dict["agent_id"],
                "tool": decision_dict["tool_name"],
                "action": decision_dict["action"],
                "resource": decision_dict["resource_id"],
                "resource_classification": decision_dict["resource_classification"],
                "risk_score": decision_dict["risk_score"],
                "security_decision": decision_dict["decision"],
                "triggered_signals": [
                    s["signal_id"] if isinstance(s, dict) else str(s)
                    for s in decision_dict.get("triggered_signals", [])
                ],
                "policy_explanation": sanitize_log_text(decision_dict["reason"]),
                "validation_status": decision_dict["validation_status"],
                "execution_status": decision_dict["execution_status"],
                "prev_hash": prev_hash,
            }
            record["entry_hash"] = compute_entry_hash(record)

            with open(self.log_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(record, separators=(",", ":")) + "\n")

            self._record_checkpoint(seq, record["entry_hash"])
            _write_independent_checkpoint(self.log_path, seq, record["entry_hash"])
            return record

    def log_admin_event(
        self,
        event_id: str,
        actor: str,
        tool: str,
        action: str,
        resource: str,
        decision: str,
        explanation: str,
        execution_status: str,
    ) -> dict[str, Any]:
        """Record administrative events (policy updates, agent status changes, failed reviews)."""
        return self.log_event(
            {
                "event_id": event_id,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "agent_id": actor,
                "tool_name": tool,
                "action": action,
                "resource_id": resource,
                "resource_classification": "RESTRICTED",
                "risk_score": 50 if decision == "BLOCK" else 20,
                "decision": decision,
                "triggered_signals": [],
                "reason": explanation,
                "validation_status": "NOT_REQUIRED",
                "execution_status": execution_status,
            }
        )

    def read_logs(self, limit: int = 200) -> list[dict[str, Any]]:
        if not self.log_path.exists():
            return []
        lines = [ln.strip() for ln in self.log_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        entries = [json.loads(ln) for ln in lines]
        return list(reversed(entries[-limit:]))


def verify_audit_log(
    log_path: str | Path,
    check_db_checkpoint: bool = True,
    check_independent_checkpoint: Optional[bool] = None,
) -> dict[str, Any]:
    """
    Verify integrity of an append-only hash-chained JSONL audit log.
    Detects modified entries, missing entries (sequence gaps), reordering,
    invalid hash chains, malformed JSON, and (when check_db_checkpoint=True)
    out-of-band file appends or tail truncation against SQLite checkpoints.
    """
    path = Path(log_path)
    if check_independent_checkpoint is None:
        check_independent_checkpoint = check_db_checkpoint
    errors: list[str] = []
    if path.exists():
        try:
            lines = [ln.strip() for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        except OSError as exc:
            lines = []
            errors.append(f"Audit log could not be read: {type(exc).__name__}.")
    else:
        lines = []
    expected_seq = 1
    expected_prev_hash = GENESIS_HASH
    last_seq = 0
    last_hash = GENESIS_HASH

    for idx, line in enumerate(lines, start=1):
        try:
            entry = json.loads(line)
        except json.JSONDecodeError as exc:
            errors.append(f"Line {idx}: Invalid JSON ({exc}).")
            continue

        if not isinstance(entry, dict):
            errors.append(f"Line {idx}: Entry must be a JSON object.")
            continue

        seq = entry.get("sequence")
        if seq != expected_seq:
            errors.append(
                f"Line {idx}: Sequence mismatch (expected {expected_seq}, got {seq}) — possible missing, inserted, or reordered entry."
            )

        prev_hash = entry.get("prev_hash")
        if prev_hash != expected_prev_hash:
            errors.append(
                f"Line {idx} (seq {seq}): prev_hash mismatch — chain broken or entries reordered."
            )

        stored_hash = entry.get("entry_hash")
        entry_copy = {k: v for k, v in entry.items() if k != "entry_hash"}
        recomputed = compute_entry_hash(entry_copy)
        if stored_hash != recomputed:
            errors.append(
                f"Line {idx} (seq {seq}): entry_hash mismatch — entry content was modified."
            )

        last_seq = seq if isinstance(seq, int) else expected_seq
        last_hash = stored_hash or expected_prev_hash
        expected_seq = last_seq + 1
        expected_prev_hash = last_hash

    if check_db_checkpoint:
        if check_independent_checkpoint:
            try:
                _verify_independent_checkpoint(path, last_seq, last_hash)
            except FileNotFoundError:
                errors.append("Required independent HMAC audit checkpoint is missing.")
            except Exception as exc:
                errors.append(f"Independent audit checkpoint verification failed: {type(exc).__name__}: {exc}.")
        try:
            conn = get_connection()
            try:
                row = conn.execute(
                    "SELECT last_sequence, last_hash FROM audit_checkpoints WHERE log_path = ?",
                    (str(path.resolve()),),
                ).fetchone()
                if row is None:
                    errors.append("Required audit database checkpoint is missing.")
                elif row["last_sequence"] != last_seq or row["last_hash"] != last_hash:
                        errors.append(
                            f"Checkpoint mismatch: DB anchor expects seq {row['last_sequence']} "
                            f"({row['last_hash'][:12]}...), log ends at seq {last_seq} ({last_hash[:12]}...) "
                            "— possible unauthorized append or tail truncation."
                        )
            finally:
                conn.close()
        except Exception as exc:
            errors.append(f"Audit database checkpoint could not be verified: {type(exc).__name__}.")

    return {
        "valid": len(errors) == 0,
        "total_entries": len(lines),
        "errors": errors,
        "message": (
            f"Audit log verified: {len(lines)} entries intact."
            if not errors
            else f"Integrity verification FAILED with {len(errors)} issue(s)."
        ),
    }


audit_logger = TamperEvidentAuditLogger()
