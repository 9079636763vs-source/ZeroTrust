#!/usr/bin/env python3
"""
Independent CLI tool for verifying ZeroTrust AI tamper-evident audit logs.
Works completely independently of the FastAPI server and React frontend.
"""

import argparse
import json
import sys
from pathlib import Path

# Allow running directly from repo root without PYTHONPATH setup
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.audit.logger import verify_audit_log


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Verify cryptographic hash-chain integrity of ZeroTrust AI audit logs."
    )
    parser.add_argument(
        "--log-path",
        default=str(REPO_ROOT / "data" / "audit.jsonl"),
        help="Path to the JSON Lines audit log file (default: data/audit.jsonl)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output verification result as JSON",
    )
    args = parser.parse_args()

    result = verify_audit_log(args.log_path, check_db_checkpoint=True)

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        status = "PASS" if result["valid"] else "FAIL"
        print(f"[{status}] {result['message']}")
        print(f"Log file : {args.log_path}")
        print(f"Entries  : {result['total_entries']}")
        for err in result["errors"]:
            print(f"  - ERROR: {err}")

    return 0 if result["valid"] else 1


if __name__ == "__main__":
    sys.exit(main())
