# Technical Architecture

> Competition submission dossier · 7 December 2026

## System context

ZeroTrust AI has two operating paths. In the local demonstration path, simulated agents send requests to the FastAPI broker and simulated tools. In the competition integration path, the Sentinel Sandbox runner communicates through the official broker kit and the `zerotrust_bridge` policy adapter. Both paths are evaluated by the local policy and threat logic, but their protocols and evidence are distinct.

![ZeroTrust AI component and trust-boundary diagram](zero_trust_architecture.svg)

## Component responsibilities

| Component | Responsibility |
|---|---|
| React SOC dashboard | Sign-in, metrics, request simulation, approval review, policy/agent administration, audit and evaluation display |
| FastAPI application | Authentication and role checks; broker, policy, approval, audit, metrics, evaluation, and local MCP routes |
| Security broker | Coordinates identity validation, resource/tool lookup, policy, threat scoring, decision, optional mock execution, persistence, and audit append |
| Identity registry | Holds five simulated agent identities, token validation, status, allowlists, and in-process trust state |
| Policy engine | Loads resource classification and least-privilege rules from YAML; supports policy reload/update routes |
| Threat detector | Rule-based and session-context indicators for prompt injection, exfiltration, sensitive data, privilege escalation, and suspicious workflows |
| Decision engine | Selects block, step-up, monitor, or allow and creates a human-readable explanation |
| Mock tool registry/executor | Supplies the local simulated enterprise surface and fixture responses; it does not connect to real enterprise systems |
| SQLite and JSONL audit | Stores events, approvals, evaluation records, trust state, and audit checkpoints; JSONL records form a hash chain |
| Sentinel adapter | Maps official Sandbox calls to registered local policy capabilities and writes a separate official-contract audit trail |

## Request flow

1. An agent submits an action, target resource, arguments, and a simulated credential through `/api/broker/request` or an MCP tool call.
2. The broker validates the agent identity and status, resolves the tool and resource, and evaluates the YAML authorization rules.
3. The detector inspects request arguments, retrieved content, and relevant session context. Adaptive trust can add a bounded risk adjustment in normal broker traffic.
4. The decision engine applies the policy result and risk thresholds and returns a decision with reason, risk score, and remediation.
5. An allowed call is sent to a mock tool. A step-up call is held for reviewer action. A blocked call is not executed. Approval flow revalidates before execution.
6. The event is saved and the app audit logger appends its hash-chained record. The dashboard reloads metrics and event lists through authenticated APIs.

## Decision path

```text
Invalid identity / policy denial / critical signal ───────────────► BLOCK
Explicit policy step-up requirement ──────────────────────────────► STEP-UP VALIDATION
Risk ≥ block threshold (without a step-up policy requirement) ───► BLOCK
Elevated risk in the configured step-up band ─────────────────────► STEP-UP VALIDATION
Moderate risk or policy monitoring requirement ───────────────────► ALLOW WITH MONITORING
Otherwise ────────────────────────────────────────────────────────► ALLOW
```

The configured default policy uses risk thresholds `allow_max=29`, `monitor_max=59`, `step_up_max=79`, and `block_min=80`. The decision engine gives an explicit step-up requirement priority over the generic risk block threshold so a policy-authorized high-impact operation is routed to a reviewer. A policy denial or critical signal remains a block.

## Trust boundaries

- Dashboard users authenticate with short-lived bearer tokens and dashboard roles. Agent credentials are separate simulated tokens and do not authenticate dashboard users.
- The local mock tool layer is an in-process simulation boundary; it does not represent live SaaS, finance, HR, cloud, or security services.
- The Sentinel bridge accepts calls from the official runner contract and maps tool names to local capabilities. Some mappings are authorization proxies, not semantic implementations.
- App database, audit file, and HMAC checkpoint are local files. A host administrator or compromised process that can access the key can rewrite those local artifacts. The controls do not provide an independent remote trust anchor.
- The browser and API are configured for local demonstration origins by default. The application should not be exposed publicly without production-grade identity, TLS, secret management, monitoring, and storage controls.

## Architecture diagram source

The editable SVG is `zero_trust_architecture.svg`. The project also contains a Mermaid source diagram in `docs/architecture.md`. The diagram describes the code paths and does not imply external enterprise integrations.

## Evidence sources

`backend/app/main.py`; `backend/app/routers/`; `backend/broker/security_broker.py`; `backend/decision_engine/engine.py`; `backend/identity/agent_registry.py`; `backend/policy_engine/engine.py`; `backend/threat_detection/detector.py`; `backend/audit/logger.py`; `sentinel-sandbox/zerotrust_bridge/policy.py`; `docs/architecture.md`; and `policies/default_policies.yaml`.
