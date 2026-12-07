# Architecture – ZeroTrust AI Security Broker

## System Flow

```mermaid
flowchart LR
    A["Simulated AI Agent (Acme Global)"] -->|"ToolRequest / MCP tools/call"| B["Inline Security Broker"]
    B --> C["Identity Registry (Simulated Tokens)"]
    B --> D["YAML Policy Engine (Runtime Reload)"]
    B --> E["Real-Time Threat Detector + Optional Ollama"]
    B --> F["Adaptive Trust (Bounded Risk Delta)"]
    C & D & E & F --> G["Zero Trust Decision Engine"]
    G -->|"ALLOW / MONITOR"| H["Mock Enterprise Tools (26 Tools)"]
    G -->|"STEP-UP VALIDATION"| I["SOC Reviewer Queue"]
    I -->|"Approve + Revalidate"| H
    G -->|"BLOCK"| J["Blocked + Remediation"]
    G --> K["SQLite Event Store + Checkpoint"]
    G --> L["Hash-Chained JSONL Audit Log + HMAC Head"]
    L --> M["Independent Audit Verifier CLI"]
```

## Core Components
- **Backend (`backend/app/`)**: FastAPI REST API + MCP JSON-RPC endpoint (`/api/mcp/rpc`).
- **Security Broker (`backend/broker/security_broker.py`)**: Single enforcement point; no tool executes without broker authorization.
- **Identity System (`backend/identity/agent_registry.py`)**: 5 Acme Global agents with `zt_sim_` simulated tokens and least-privilege tool allowlists.
- **Policy Engine (`backend/policy_engine/engine.py`)**: Runtime-reloadable YAML policies (`policies/default_policies.yaml`, `policies/data_classification.yaml`) structured for future OPA/Rego compilation.
- **Threat Detection (`backend/threat_detection/detector.py`)**: Deterministic rule-based + context-aware + multi-tool workflow detection, with optional non-blocking Ollama integration.
- **Mock Enterprise Tools (`backend/mock_tools/`)**: 26 simulated tools across 8 categories operating strictly on in-memory mock data.
- **Tamper-Evident Audit (`backend/audit/logger.py`, `cli/verify_audit.py`)**: Append-only JSONL with SHA-256 chaining, SQLite checkpoint, HMAC-protected head checkpoint, and process-safe append locking. The official Sentinel bridge uses a separate keyed audit chain and HMAC checkpoint.

The app HMAC head uses a dedicated `ZT_AUDIT_CHECKPOINT_SECRET`, separate from the dashboard token secret and audit files. Keep the secret and audit storage under separate access controls. Preserve the key to verify old logs after rotation. The local file checkpoint does not protect against an attacker who can read process secrets or replace the whole host.
- **Frontend (`frontend/`)**: React + Tailwind CSS + Recharts dark-navy SOC Dashboard.
