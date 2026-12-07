from fastapi import APIRouter
from backend.mcp_layer.adapter import MCPJsonRpcRequest, mcp_adapter

router = APIRouter(prefix="/api/mcp", tags=["MCP Integration"])


@router.post("/rpc")
def mcp_json_rpc(rpc: MCPJsonRpcRequest):
    return mcp_adapter.handle_rpc(rpc)
