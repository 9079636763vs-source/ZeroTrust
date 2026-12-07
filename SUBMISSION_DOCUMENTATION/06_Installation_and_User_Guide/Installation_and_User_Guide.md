# Installation and User Guide

> Competition submission dossier · 7 December 2026

## What this guide runs

This guide starts the local ZeroTrust AI dashboard and simulated broker. It does not connect to real enterprise accounts. For the official Sentinel integration, follow the separate Sandbox setup below.

## Prerequisites

- Windows with Python 3.12 or newer, Node.js 20 or newer, and npm.
- The repository workspace and project dependencies.
- Optional: `uv` and the Sentinel Sandbox v1.1.0 source in `sentinel-sandbox/`.
- Optional: a local Ollama service and configured model if enabling the optional classifier. The default is disabled.

## First-time app setup

From the repository root in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe scripts\setup_dashboard_auth.py
```

The setup script prompts for a dashboard username and password without echoing the password. It writes a PBKDF2 password hash and random signing material to `.env`. Do not copy `.env` into a submission or share it. There are no built-in dashboard credentials.

## Start the app

For the single-page built frontend and backend:

```powershell
.\START_APP.bat
```

The launcher checks local authentication configuration, builds the frontend, and starts the backend at `http://127.0.0.1:8000`. If using manual development servers instead, run the API from the repository root:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --port 8000
```

In a second terminal:

```powershell
Set-Location frontend
npm ci
npm run dev
```

Open `http://localhost:5173` for the Vite frontend. The Vite configuration proxies `/api` requests to `http://127.0.0.1:8000`.

## Optional official Sentinel Sandbox setup

The source directory is `sentinel-sandbox/`. From that directory, install its locked dependencies and the local bridge dependencies:

```powershell
uv sync --frozen
uv pip install --python .venv\Scripts\python.exe -r bridge-requirements.txt
```

The competition Sandbox creates local runner state under `.sentinel/`; keep that directory private. Follow `docs/bronze-readiness.md` for the official tools, broker, audit, and replay commands. The recorded official result in this package is replay-mode evidence only.

## Dashboard walkthrough

1. Sign in using the local dashboard account created by the setup script.
2. **SOC Overview** shows request counts, decision/risk charts, and saved events. A new database is empty until a simulated request is run.
3. **Request Simulator** lets you select a simulated agent, tool, resource, and scenario. Submit at least five benign/adversarial test requests to populate the dashboard; built-in scenarios include legitimate access, policy violations, prompt injection, data exfiltration, privilege escalation, and step-up review.
4. **Step-Up Approvals** lets an authorized reviewer approve or reject pending high-impact requests. The broker revalidates before simulated execution.
5. **Agents & Policies** shows simulated agents and policy configuration. Administrative changes require the appropriate dashboard role.
6. **Audit & Evaluation** displays audit records, verifies the chain, runs the 12-case local evaluation, runs the local Bronze readiness simulation, and exports a selected evaluation report as JSON.

The local simulator's requests are stored in `data/zerotrust.db` and the app audit log path configured in `.env`. Keep runtime state private. Do not point a real agent at the mock tool API as if this were a production enforcement service.

## Useful endpoints

| URL | Use |
|---|---|
| `http://127.0.0.1:8000/` | Built dashboard |
| `http://127.0.0.1:8000/docs` | FastAPI interactive API docs |
| `http://127.0.0.1:8000/api/health` | Health status |
| `POST /api/auth/login` | Dashboard session login |
| `POST /api/broker/request` | Submit a simulated agent request |
| `GET /api/broker/events` | Read event history with a dashboard bearer token |
| `POST /api/evaluation/run` | Run local 12-case evaluation with a dashboard bearer token |
| `POST /api/evaluation/bronze-check` | Run local Bronze-readiness simulation with a dashboard bearer token |

## Troubleshooting

- If authentication fails after changing `.env`, stop the existing backend and start it again so it reloads the configuration.
- If the dashboard shows no history in a new database, run a request in the simulator; the empty state links to that flow.
- If `START_APP.bat` reports invalid authentication, rerun `scripts/setup_dashboard_auth.py` and provide a new local password.
- If port 8000 is already occupied, stop the other process or configure an unused port consistently for the backend and Vite proxy.
- If a local Bronze check reports the runner missing, install the Sentinel virtual environment from `sentinel-sandbox/` using `uv sync --frozen`.

## Data and security hygiene

Never include `.env`, real credentials, tokens, private audit keys, `.sentinel/`, runtime databases, or raw runtime logs in the competition package. Rotate any real credential that may have been shared. This is a local demonstration configuration and should not be exposed to the public internet.
