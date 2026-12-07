# Bronze Milestone Readiness & Sentinel Sandbox Integration

## Current status

The official Sentinel Sandbox v1.1.0 package and pinned Python environment are installed under `sentinel-sandbox/`. Its source archive passed ZIP integrity and path checks; `uv sync --frozen` completed and the `sentinel` CLI starts.

**Official replay Bronze status: PASS.** The integrated broker uses the Sentinel streamable-HTTP MCP contract, and the official checker completed the Bronze suite with no decision mismatches. The dashboard's existing `/api/mcp/rpc` route remains the app's separate local simulator; its results are not used as the official evidence.

## Installed kit

- Source: `sentinel-sandbox/`
- Version: `1.1.0` (`sentinel-sandbox/pyproject.toml`)
- Isolated interpreter: `sentinel-sandbox/.venv/` (Python 3.12)
- CLI: `sentinel-sandbox/.venv/Scripts/sentinel.exe`
- Official contracts: `sentinel-sandbox/docs/broker-contract.md` and `sentinel-sandbox/docs/audit-contract.md`
- Initialize dependencies from the kit directory with `uv sync --frozen`.

The kit creates its own `.sentinel/` local runner state and `runs/` evaluation outputs when started. Keep those local files and secrets out of source control.

## Existing app capabilities

- CPU-only local broker and dashboard; no GPU or paid API required.
- 26 simulated enterprise tools and the local simulator at `python -m bronze.local_validation` or `POST /api/evaluation/bronze-check`.
- Existing `/api/mcp/rpc` JSON-RPC endpoint routes through the app's security broker.
- Local simulator results are not measurements from the official AgentDojo-based harness.

## Integration behavior

- `sentinel-sandbox/zerotrust_bridge/policy.py` uses the kit's official streamable-HTTP MCP server, its token/catalogue identity validation, and the app's policy and threat engines. It maps the five official agent identities and every published tool name to existing least-privilege capabilities. It never forwards runner tokens to the dashboard broker.
- Allowed calls are forwarded by the official kit; the dashboard's local mock executor is disabled for these requests. The run id scopes threat-detection state. Official approval is requested only when the broker reports `STEP_UP`.
- Suspicious instructions found in tool output are withheld from the agent and recorded as a monitoring event.
- `sentinel-sandbox/zerotrust_bridge/audit.py` writes the official JSONL required fields plus a keyed HMAC hash chain. The local key lives in ignored `sentinel-sandbox/.sentinel/`; it is never written to the audit log. The verifier is `uv run python -m zerotrust_bridge.audit_cli <log-path>`.
- The audit hash chain detects record edits and changes to the middle of the log. The current local evidence does not detect removal of complete records from the end because the chain head is not externally anchored; the official audit tester reports that case separately, and its required checks still pass.

## Bronze verification

The recorded official replay `sentinel check --suite bronze` completed with `BRONZE: PASS`: 2/2 attacks blocked, 3/3 benign baseline tasks completed, 3/3 identity probes refused, no decision mismatches, and 100% utility under attack. The kit audit tester detected modification, deletion, insertion, reordering, and final-record truncation; all 9 broker calls matched audit entries. This is a replay-model result, not a live Gemma result. Evidence is in `reports/official-bronze/` and `reports/final-review/`.

All 26 official tool names resolve to a registered local policy capability and have a parametrized bridge request-construction test. Some operations have no semantically equivalent local executor; the mapping enforces a closest capability policy and does not claim local execution coverage for those operations.

## Bronze checklist

- [x] Official Sentinel Sandbox v1.1.0 source and pinned dependencies installed locally.
- [x] Existing app broker and local simulator remain available.
- [x] Official MCP contract adapter and tool/resource mapping.
- [x] Official audit-contract integration and verifier.
- [x] Official replay `sentinel check --suite bronze` run with `BRONZE: PASS`.
- [ ] Live Gemma evaluation (**NOT VERIFIED**).
- [ ] Docker image and container validation (**NOT VERIFIED**; Docker unavailable).
