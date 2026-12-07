from fastapi import APIRouter, Depends
from backend.app.auth import DashboardRole, require_roles
from backend.mock_tools.registry import tool_registry
from backend.policy_engine.engine import policy_engine

router = APIRouter(prefix="/api", tags=["Tools & Resources"])


@router.get("/tools")
def list_tools(_user: dict = Depends(require_roles(DashboardRole.ADMIN, DashboardRole.SOC_ANALYST, DashboardRole.VIEWER))):
    tools = tool_registry.list_tools()
    return {"count": len(tools), "tools": [t.model_dump(mode="json") for t in tools]}


@router.get("/resources")
def list_resources(_user: dict = Depends(require_roles(DashboardRole.ADMIN, DashboardRole.SOC_ANALYST, DashboardRole.VIEWER))):
    resources = policy_engine.list_resources()
    return {"count": len(resources), "resources": [r.model_dump(mode="json") for r in resources]}
