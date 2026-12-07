"""Interactively configure a local dashboard account without displaying secrets."""

import getpass
import argparse
import json
import re
import secrets
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.app.auth import hash_password


ENV_FILE = ROOT / ".env"
USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")


def configure(generate_password: bool = False) -> str | None:
    username = "admin" if generate_password else input("Dashboard admin username: ").strip()
    if not USERNAME_RE.fullmatch(username):
        raise ValueError("Use 1–64 letters, numbers, dots, underscores, or hyphens for the username.")

    password = secrets.token_urlsafe(24) if generate_password else getpass.getpass("Choose a dashboard password (at least 14 characters): ")
    confirmation = password if generate_password else getpass.getpass("Confirm password: ")
    if len(password) < 14:
        raise ValueError("The dashboard password must contain at least 14 characters.")
    if password != confirmation:
        raise ValueError("The passwords do not match.")

    existing = ENV_FILE.read_text(encoding="utf-8") if ENV_FILE.exists() else ""
    existing_audit_secret = next(
        (
            line.split("=", 1)[1].strip().strip('"')
            for line in existing.splitlines()
            if line.lstrip().startswith("ZT_AUDIT_CHECKPOINT_SECRET=")
        ),
        "",
    )
    if len(existing_audit_secret) < 32 or "replace" in existing_audit_secret.lower():
        existing_audit_secret = secrets.token_urlsafe(48)
    lines = [
        line
        for line in existing.splitlines()
        if not line.lstrip().startswith(("ZT_AUTH_SIGNING_SECRET=", "ZT_AUDIT_CHECKPOINT_SECRET=", "ZT_DASHBOARD_USERS_JSON="))
    ]
    users = {
        username: {
            "role": "ADMIN",
            "password_hash": hash_password(password),
        }
    }
    lines.extend(
        [
            f'ZT_AUTH_SIGNING_SECRET="{secrets.token_urlsafe(48)}"',
            f'ZT_AUDIT_CHECKPOINT_SECRET="{existing_audit_secret}"',
            "ZT_DASHBOARD_USERS_JSON='" + json.dumps(users, separators=(",", ":")) + "'",
        ]
    )
    contents = "\n".join(lines).rstrip() + "\n"

    ENV_FILE.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", newline="\n", dir=ENV_FILE.parent, delete=False
    ) as temporary:
        temporary.write(contents)
        temporary_path = Path(temporary.name)
    temporary_path.replace(ENV_FILE)
    if generate_password:
        print(f"Dashboard account configured for '{username}'. One-time password: {password}")
        return password
    print(f"Dashboard account configured for '{username}'. Password and signing secret were not displayed.")
    return None


if __name__ == "__main__":
    try:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument(
            "--generate-password",
            action="store_true",
            help="create the admin account with a random one-time password",
        )
        args = parser.parse_args()
        configure(generate_password=args.generate_password)
    except (EOFError, KeyboardInterrupt):
        print("Dashboard setup cancelled.", file=sys.stderr)
        raise SystemExit(1)
    except (OSError, ValueError) as exc:
        print(f"Dashboard setup failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
