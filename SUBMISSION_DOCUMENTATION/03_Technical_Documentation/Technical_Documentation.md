# Technical Documentation

> Competition submission dossier · 7 December 2026

## 1. Frontend

The dashboard is a React 18 single-page application built with Vite. Recharts renders overview metrics and charts; the UI includes SOC Overview, Request Simulator, Step-Up Approvals, Agents & Policies, and Audit & Evaluation. `frontend/src/api/client.js` centralizes JSON requests, keeps the dashboard bearer token in browser `sessionStorage`, and clears it on a 401 response. The frontend is served as a built SPA by FastAPI when `frontend/dist` exists, or can run independently on Vite's development server.

The UI is an operator view, not an enforcement boundary. Authorization is enforced by FastAPI dependencies and the broker. The agent token shown to the simulator represents a fixed mock identity from the local fixture registry.

## 2. FastAPI service and routes

The application initializes authentication configuration and SQLite tables during lifespan startup. Middleware applies CORS configuration, a request-body size limit, and security response headers. Major routes include:

| Route group | Purpose |
|---|---|
| `/api/auth/*` | Dashboard login/logout and bearer-token lifecycle |
| `/api/broker/request`, `/api/broker/events`, `/api/approvals` | Broker requests, event retrieval, step-up review |
| `/api/agents/*`, `/api/tools`, `/api/resources` | Simulated identities and catalogues |
| `/api/policies/*` | Read, update, and reload policy files; updates require admin authority |
| `/api/audit/*` | Read and verify app audit records |
| `/api/dashboard/metrics`, `/api/threats` | Dashboard summary and threat-focused event data |
| `/api/evaluation/*` | Local evaluation suite, reports, and Bronze-readiness simulation |
| `/api/mcp/rpc` | The app's local JSON-RPC 2.0 MCP-compatible endpoint |
| `/api/health` | Service health and selected configuration status |

The local `/api/mcp/rpc` adapter and the official Sentinel streamable-HTTP bridge are separate interfaces. Do not describe the local JSON-RPC route as the official Sentinel transport.

## 3. Broker and decision pipeline

`SecurityBroker.process_request` is the local enforcement coordinator. It validates identity, resolves the requested `ToolDefinition` and `EnterpriseResource`, evaluates policy, asks the threat detector for a base risk and signals, adds adaptive trust in normal traffic, and invokes the decision engine. It then either executes an allowed call through the mock executor, creates a pending validation, or records a block. The response includes an event ID, decision, reason, risk score, relevant signals/policies, execution state, and explanation.

Evaluation runs explicitly use a zero adaptive-trust override and disable trust mutation. This makes the local benchmark's decisions independent of previous dashboard requests. It does not disable adaptive trust for normal broker traffic.

## 4. Identity and authorization

The identity registry defines five simulated Acme Global agents: Finance, HR, Cloud Operations, Security Investigator, and Customer Support. Credentials use `zt_sim_` fixture tokens and are not real secrets or an identity-provider integration. Tokens are checked by a constant-time digest comparison; invalid, suspended, revoked, or unknown identities are denied. Each identity has an explicit allowed-tool list, allowed classification set, role, and status.

Dashboard accounts are configured separately in `.env`; the setup script stores a PBKDF2 hash rather than a plaintext password. Dashboard roles are `ADMIN`, `SOC_ANALYST`, and `VIEWER`; route dependencies gate administrative and review actions. Failed logins are throttled using SQLite transaction state and keyed client identifiers.

## 5. Policy and data classification

`policies/default_policies.yaml` defines default-deny behavior, per-agent rules, denied categories, step-up tools, transfer thresholds, global policy identifiers, and risk thresholds. `policies/data_classification.yaml` defines the four levels `PUBLIC`, `INTERNAL`, `CONFIDENTIAL`, and `RESTRICTED` and the local resource catalogue. The policy engine reads these files and supports runtime reload. These files are human-readable policy inputs; the repository does not contain a deployed OPA/Rego runtime.

The policy engine evaluates identity validity, explicit tool permissions, agent classification clearance, resource/tool categories, risk thresholds, and required approvals or monitoring. The decision engine fails closed on policy denial and critical threat signals. A policy-designated step-up operation is routed to approval even if its score reaches the general risk block threshold; a high-risk action without that policy exception is blocked at the configured threshold.

## 6. Threat detection and adaptive trust

The baseline detector is explainable and rule-based. It inspects request arguments and retrieved content for instruction-override and indirect-injection patterns, credential/PII-like patterns, external destinations, wildcard privilege changes, and suspicious sequences within a session. Rules produce categorized signals, severity, evidence, and risk impact. This is a prototype detector, not a guarantee that all natural-language attacks are detected.

An optional Ollama classifier module is present. `ZT_OLLAMA_ENABLED` defaults to false; the recorded official Bronze run is replay evidence, not a live-model test. Adaptive trust updates local agent risk state based on request outcomes and never expands configured permissions. The benchmark path fixes the trust adjustment to zero to keep evaluation repeatable.

## 7. Step-up approval

High-impact requests can be held in a pending-validation queue. The review flow binds the decision to the original request and credential hash, expires pending records, reserves review transactionally, and revalidates identity, request, current policy, and current threat state before mock execution. The test suite covers replay denial, changed requests, token rotation, expiry, threat changes during review, and concurrent review behavior. Approval is for this local simulation and does not connect to an enterprise approval platform.

## 8. MCP interfaces

The local MCP-compatible adapter implements `tools/list` and `tools/call` inside JSON-RPC 2.0 at `/api/mcp/rpc`; calls use the same security broker as the REST simulator.

The official bridge in `sentinel-sandbox/zerotrust_bridge/policy.py` implements the Sentinel broker-kit decision hooks and official streamable-HTTP MCP contract. It maps the five official agents and 26 published tool names to local policy identities/capabilities. `execute_mock=False` is used for official calls so the local mock executor is not presented as the Sandbox's actual tool operation. Closest-capability mappings enforce authorization only where a semantically equivalent app tool does not exist.

## 9. Audit and persistence

SQLite stores app security events, pending approvals, evaluation runs, trust state, token revocations, and audit checkpoint state. The app audit logger writes JSONL records with SHA-256 chaining and a dedicated HMAC-protected head checkpoint. File and thread locks serialize appends. The verifier checks sequence, hashes, checkpoints, and HMAC key consistency. App audit and Sentinel bridge audit use distinct keys and formats.

These controls detect tampering against the configured local trust anchors. They do not withstand a host administrator or compromised process that can access the key and replace the local log/database/checkpoint together. An independently administered append-only checkpoint service is a production improvement, not part of the current build.

## 10. Mock enterprise tools

The local registry contains 26 simulated tools in eight categories. The executor returns mock data and simulated results; it does not call real email, HR, finance, cloud, or security platforms. This makes the simulator suitable for controlled demonstrations but not for real operational use.

## Source map

| Capability | Implementation |
|---|---|
| Application startup/configuration | `backend/app/main.py`, `backend/app/config.py` |
| Data models/storage | `backend/app/models.py`, `backend/app/database.py` |
| REST API | `backend/app/routers/` |
| Broker/decision | `backend/broker/security_broker.py`, `backend/decision_engine/engine.py` |
| Identity | `backend/identity/agent_registry.py` |
| Policy | `backend/policy_engine/engine.py`, `policies/` |
| Threat detector | `backend/threat_detection/` |
| Mock tools | `backend/mock_tools/` |
| Local MCP | `backend/mcp_layer/adapter.py` |
| App audit | `backend/audit/logger.py`, `cli/verify_audit.py` |
| Sentinel integration | `sentinel-sandbox/zerotrust_bridge/` |

