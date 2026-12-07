# Deployment Guide

## Windows local setup

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
copy .env.example .env
# First launch can create your local dashboard account interactively:
.\.venv\Scripts\python.exe scripts\setup_dashboard_auth.py
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --port 8000
```

In another terminal:

```powershell
cd frontend
npm ci
npm run dev
```

The backend refuses to start until `ZT_AUTH_SIGNING_SECRET`,
`ZT_AUDIT_CHECKPOINT_SECRET`, and `ZT_DASHBOARD_USERS_JSON` are configured. There are no built-in dashboard
accounts. The setup script asks you to choose a username and password without
echoing the password, generates separate random dashboard and audit-checkpoint
secrets, and writes only the PBKDF2 password hash into `.env`. It preserves an
existing audit-checkpoint secret so old logs remain verifiable. `START_APP.bat` runs this setup automatically
when the local authentication configuration is missing or invalid. To configure
these values manually instead, generate them in PowerShell:

```powershell
$secret = .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
$auditSecret = .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
$passwordHash = .\.venv\Scripts\python.exe -c "import getpass; from backend.app.auth import hash_password; print(hash_password(getpass.getpass('New dashboard password: ')))"
```

Copy the generated values into `.env`. Set the dashboard signing secret to `$secret` and the separate audit checkpoint secret to `$auditSecret`. Set
`ZT_DASHBOARD_USERS_JSON` to a JSON object such as
`{"admin":{"role":"ADMIN","password_hash":"<generated hash>"}}`; add
`SOC_ANALYST` and `VIEWER` users with separate hashes if needed. Keep `.env`
private and never commit it. Tokens are short-lived and logout revocations are
stored in SQLite until token expiry.

## Docker

Docker verification could not be run because Docker was unavailable in this environment:

```powershell
docker compose up --build
```

The compose setup uses a restricted backend network. Basic demonstration requires no GPU or paid API.
