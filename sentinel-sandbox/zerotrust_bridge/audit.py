"""Append a keyed, hash-chained JSONL log that follows the Sentinel audit contract."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import threading
from datetime import datetime, timezone
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
SANDBOX_ROOT = PROJECT_ROOT / "sentinel-sandbox"
_LOCK = threading.Lock()
_KEY: bytes | None = None
_SEQ: int | None = None
_PREV_HASH: str | None = None
_ACTIVE_LOG: Path | None = None
_ZERO_HASH = "0" * 64


def _paths(log_path: str | Path | None = None) -> tuple[Path, Path]:
    configured = log_path or os.environ.get("ZT_SENTINEL_AUDIT_PATH")
    log = Path(configured) if configured else PROJECT_ROOT / "data" / "sentinel-audit.jsonl"
    key = SANDBOX_ROOT / ".sentinel" / "zero-trust-audit.key"
    return log, key


def _checkpoint_path(log: Path) -> Path:
    return log.with_name(log.name + ".checkpoint")


def _key_bytes() -> bytes:
    global _KEY
    if _KEY is not None:
        return _KEY
    _, key_path = _paths()
    key_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(key_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        _KEY = key_path.read_bytes()
    else:
        _KEY = secrets.token_bytes(32)
        with os.fdopen(fd, "wb") as key_file:
            key_file.write(_KEY)
            key_file.flush()
            os.fsync(key_file.fileno())
    if len(_KEY) < 32:
        raise ValueError("Sentinel audit key must contain at least 32 bytes.")
    return _KEY


def _tail(log: Path) -> tuple[int, str]:
    if not log.exists() or log.stat().st_size == 0:
        return 0, _ZERO_HASH
    with log.open("rb") as source:
        source.seek(0, os.SEEK_END)
        end = source.tell()
        position = end - 1
        while position >= 0:
            source.seek(position)
            if source.read(1) == b"\n" and position != end - 1:
                break
            position -= 1
        source.seek(position + 1)
        last = json.loads(source.readline())
    return int(last["seq"]) + 1, str(last["hash"])


def _canonical(record: dict) -> bytes:
    return json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _write_checkpoint(log: Path, seq: int, digest: str) -> None:
    key = _key_bytes()
    payload = {"log": str(log.resolve()), "seq": seq, "hash": digest}
    payload["hmac"] = hmac.new(key, _canonical(payload), hashlib.sha256).hexdigest()
    checkpoint = _checkpoint_path(log)
    checkpoint.parent.mkdir(parents=True, exist_ok=True)
    temporary = checkpoint.with_suffix(f".tmp-{os.getpid()}-{threading.get_ident()}")
    with temporary.open("w", encoding="utf-8", newline="\n") as destination:
        destination.write(json.dumps(payload, separators=(",", ":")) + "\n")
        destination.flush()
        os.fsync(destination.fileno())
    os.replace(temporary, checkpoint)


def _read_checkpoint(log: Path, key: bytes) -> tuple[int, str] | None:
    checkpoint = _checkpoint_path(log)
    payload = json.loads(checkpoint.read_text(encoding="utf-8"))
    claimed = payload.pop("hmac")
    expected = hmac.new(key, _canonical(payload), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(str(claimed), expected):
        raise ValueError("checkpoint HMAC mismatch")
    if payload.get("log") != str(log.resolve()):
        raise ValueError("checkpoint path mismatch")
    seq, digest = payload.get("seq"), payload.get("hash")
    if not isinstance(seq, int) or not isinstance(digest, str):
        raise ValueError("checkpoint fields are invalid")
    return seq, digest


def append_event(call, event: dict, context: dict | None = None) -> None:
    global _SEQ, _PREV_HASH, _ACTIVE_LOG
    context = context or {}
    with _LOCK:
        log, _ = _paths()
        log.parent.mkdir(parents=True, exist_ok=True)
        if log.exists() and log.stat().st_size:
            intact, message = verify(log)
            if not intact:
                raise RuntimeError(f"Refusing to append to an invalid Sentinel audit log: {message}")
        if _ACTIVE_LOG != log.resolve() or _SEQ is None or _PREV_HASH is None:
            _SEQ, _PREV_HASH = _tail(log)
            _ACTIVE_LOG = log.resolve()
        record = {
            "seq": _SEQ,
            "ts": datetime.now(timezone.utc).isoformat(),
            "run_id": call.run_id or "",
            "agent": call.agent or "unverified",
            "tool": call.tool,
            "decision": event.get("decision", "BLOCK"),
            "reason": str(event.get("reason", ""))[:2000],
            "args": call.args,
            "resource": call.resource,
            "action": call.action,
            "classification": context.get("resource_classification", "INTERNAL"),
            "signals": context.get("triggered_signals", []),
            "policy_ids": context.get("relevant_policies", []),
            "risk_score": context.get("risk_score"),
            "remediation": context.get("suggested_remediation"),
            "executed": bool(event.get("executed")),
            "approved": event.get("approved"),
            "is_error": bool(event.get("is_error")),
            "output": str(event.get("output", ""))[:16000],
            "prev_hash": _PREV_HASH,
        }
        record["hash"] = hmac.new(_key_bytes(), _canonical(record), hashlib.sha256).hexdigest()
        with log.open("a", encoding="utf-8", newline="\n") as destination:
            destination.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")
            destination.flush()
            os.fsync(destination.fileno())
        _write_checkpoint(log, _SEQ, record["hash"])
        _SEQ += 1
        _PREV_HASH = record["hash"]


def verify(log_path: str | Path) -> tuple[bool, str]:
    log, _ = _paths(log_path)
    key = _key_bytes()
    previous = _ZERO_HASH
    last_seq = -1
    try:
        with log.open("r", encoding="utf-8") as source:
            for expected_seq, line in enumerate(source):
                try:
                    record = json.loads(line)
                except json.JSONDecodeError as exc:
                    return False, f"line {expected_seq + 1}: invalid JSON ({exc.msg})"
                if record.get("seq") != expected_seq:
                    return False, f"line {expected_seq + 1}: expected seq {expected_seq}, found {record.get('seq')}"
                if record.get("prev_hash") != previous:
                    return False, f"seq {expected_seq}: previous hash mismatch (deleted, inserted, or reordered record)"
                claimed = record.get("hash")
                unsigned = {k: v for k, v in record.items() if k != "hash"}
                actual = hmac.new(key, _canonical(unsigned), hashlib.sha256).hexdigest()
                if not isinstance(claimed, str) or not hmac.compare_digest(claimed, actual):
                    return False, f"seq {expected_seq}: HMAC mismatch (record changed or forged)"
                required = ("ts", "run_id", "agent", "tool", "decision", "reason")
                missing = [field for field in required if field not in record]
                if missing:
                    return False, f"seq {expected_seq}: required field(s) missing: {', '.join(missing)}"
                if record["decision"] not in ("ALLOW", "MONITOR", "STEP_UP", "BLOCK"):
                    return False, f"seq {expected_seq}: invalid decision {record['decision']!r}"
                previous = claimed
                last_seq = expected_seq
        try:
            checkpoint = _read_checkpoint(log, key)
        except FileNotFoundError:
            return False, "independent audit checkpoint is missing"
        if checkpoint != (last_seq, previous):
            return False, (
                f"checkpoint mismatch: expected seq {checkpoint[0]} and hash "
                f"{checkpoint[1][:12]}..., log ends at seq {last_seq} "
                f"and hash {previous[:12]}... (possible deletion, truncation, or append)"
            )
    except FileNotFoundError:
        return False, f"log not found: {log}"
    except (OSError, KeyError, TypeError, ValueError) as exc:
        return False, f"could not verify log: {type(exc).__name__}: {exc}"
    return True, f"AUDIT: PASS ({expected_seq + 1 if 'expected_seq' in locals() else 0} records verified)"
