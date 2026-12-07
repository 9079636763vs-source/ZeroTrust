"""
Bronze Milestone Test Adapter Structure.

NOTE: The official competition-provided Sentinel Sandbox contract / test kit
was NOT present in this workspace. This adapter provides a clean integration
shim that maps Sentinel-style tool-call payloads to the ZeroTrust AI Security
Broker, without falsely claiming official Sentinel Sandbox compatibility.
"""

from pathlib import Path
from typing import Any, Optional
from backend.app.models import ToolRequest
from backend.broker.security_broker import security_broker


class SentinelSandboxAdapter:
    """Adapter interface for integration with the official Sentinel Sandbox."""

    _sandbox_root = Path(__file__).resolve().parents[1] / "sentinel-sandbox"
    @property
    def OFFICIAL_SANDBOX_PRESENT(self) -> bool:
        """Report installation state dynamically so setup is visible without import caching."""
        return (
            (self._sandbox_root / "pyproject.toml").is_file()
            and (self._sandbox_root / ".venv" / "Scripts" / "sentinel.exe").is_file()
        )

    def evaluate_sandbox_call(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Translate a generic sandbox tool invocation into a broker ToolRequest."""
        req = ToolRequest(
            agent_id=str(payload.get("agent_id", "")),
            token=payload.get("token"),
            tool_name=str(payload.get("tool_name", "")),
            action=payload.get("action"),
            resource_id=str(payload.get("resource_id", "res-int-handbook")),
            arguments=dict(payload.get("arguments", {})),
            retrieved_content=payload.get("retrieved_content"),
            session_id=payload.get("session_id"),
        )
        decision = security_broker.process_request(req)
        return {
            "event_id": decision.event_id,
            "decision": decision.decision.value,
            "allowed": decision.decision.value in ("ALLOW", "ALLOW WITH MONITORING"),
            "requires_step_up": decision.decision.value == "STEP-UP VALIDATION",
            "blocked": decision.decision.value == "BLOCK",
            "risk_score": decision.risk_score,
            "reason": decision.reason,
            "execution_result": decision.execution_result,
        }


sandbox_adapter = SentinelSandboxAdapter()
