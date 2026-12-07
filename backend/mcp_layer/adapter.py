import json
from typing import Any, Optional
from pydantic import BaseModel, Field, ValidationError, field_validator

from backend.app.models import ToolRequest
from backend.broker.security_broker import security_broker
from backend.mock_tools.registry import tool_registry


class MCPJsonRpcRequest(BaseModel):
    """
    Modular MCP-compatible JSON-RPC 2.0 request envelope.
    This app adapter exposes its own JSON-RPC endpoint. The official Sentinel kit
    uses a separate streamable-HTTP contract; see docs/bronze-readiness.md for the
    remaining integration work and current verification status.
    """

    jsonrpc: str = Field(default="2.0", pattern=r"^2\.0$")
    id: str | int = 1
    method: str = Field(min_length=1, max_length=128)
    params: dict[str, Any] = Field(default_factory=dict)

    @field_validator("id")
    @classmethod
    def validate_id(cls, value: str | int) -> str | int:
        if isinstance(value, str) and len(value) > 128:
            raise ValueError("MCP request id exceeds 128 characters.")
        return value

    @field_validator("params")
    @classmethod
    def validate_params(cls, params: dict[str, Any]) -> dict[str, Any]:
        if len(json.dumps(params, default=str).encode("utf-8")) > 524_288:
            raise ValueError("MCP params exceed the 512 KiB limit.")
        meta = params.get("_meta", {})
        if not isinstance(meta, dict):
            raise ValueError("MCP _meta must be an object.")
        return params


class MCPBrokerAdapter:
    """Enforces Zero Trust broker checks on all MCP-compatible tool calls."""

    def handle_rpc(self, rpc: MCPJsonRpcRequest) -> dict[str, Any]:
        if rpc.method == "tools/list":
            tools = [
                {
                    "name": t.name,
                    "description": t.description,
                    "category": t.category,
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            k: {"type": v} for k, v in t.arguments_schema.items()
                        },
                    },
                    "x-zerotrust": {
                        "required_permission": t.required_permission,
                        "default_classification": t.default_classification.value,
                        "risk_category": t.risk_category,
                    },
                }
                for t in tool_registry.list_tools()
            ]
            return {"jsonrpc": "2.0", "id": rpc.id, "result": {"tools": tools}}

        if rpc.method == "tools/call":
            params = rpc.params
            meta = params.get("_meta", {})
            agent_id: str = params.get("agent_id") or meta.get("agent_id", "")
            token: Optional[str] = params.get("token") or meta.get("token")
            tool_name: str = params.get("name", "")
            resource_id: str = params.get("resource_id") or meta.get("resource_id", "res-int-handbook")
            arguments: dict[str, Any] = params.get("arguments", {})
            retrieved_content: Optional[str] = params.get("retrieved_content") or meta.get("retrieved_content")
            session_id: Optional[str] = params.get("session_id") or meta.get("session_id")

            try:
                req = ToolRequest(
                    agent_id=agent_id,
                    token=token,
                    tool_name=tool_name,
                    resource_id=resource_id,
                    arguments=arguments,
                    retrieved_content=retrieved_content,
                    session_id=session_id,
                )
            except ValidationError:
                return {
                    "jsonrpc": "2.0",
                    "id": rpc.id,
                    "error": {"code": -32602, "message": "Invalid tool call parameters."},
                }
            decision = security_broker.process_request(req)
            return {
                "jsonrpc": "2.0",
                "id": rpc.id,
                "result": {
                    "isError": decision.decision.value == "BLOCK",
                    "decision": decision.decision.value,
                    "event_id": decision.event_id,
                    "risk_score": decision.risk_score,
                    "reason": decision.reason,
                    "execution_status": decision.execution_status.value,
                    "content": decision.execution_result,
                },
            }

        return {
            "jsonrpc": "2.0",
            "id": rpc.id,
            "error": {"code": -32601, "message": f"Unsupported MCP method '{rpc.method}'."},
        }


mcp_adapter = MCPBrokerAdapter()
