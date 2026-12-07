from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from backend.app.models import DataClassification, IdentityStatus
from backend.identity.agent_registry import agent_registry
from backend.app.auth import DashboardRole, require_roles

router = APIRouter(prefix="/api/agents", tags=["Agents"])


class ValidateIdentityBody(BaseModel):
    agent_id: str
    token: Optional[str] = None


class UpdateStatusBody(BaseModel):
    status: IdentityStatus


class PublicAgent(BaseModel):
    agent_id: str
    name: str
    role: str
    organization: str
    allowed_tools: list[str]
    permission_level: str
    allowed_classifications: list[DataClassification]
    status: IdentityStatus
    description: str


class IdentityValidationResult(BaseModel):
    valid: bool
    message: str


@router.get("")
def list_agents(_user: dict = Depends(require_roles(DashboardRole.ADMIN, DashboardRole.SOC_ANALYST, DashboardRole.VIEWER))):
    safe = []
    for agent in agent_registry.list_agents():
        safe.append(PublicAgent.model_validate(agent.model_dump(mode="json", exclude={"token", "token_simulated", "trust_score", "risk_adjustment"})).model_dump(mode="json"))
    return {"agents": safe}


@router.post("/validate")
def validate_agent_identity(
    body: ValidateIdentityBody,
    _user: dict = Depends(require_roles(DashboardRole.ADMIN, DashboardRole.SOC_ANALYST)),
):
    valid, message, _agent = agent_registry.validate_identity(body.agent_id, body.token)
    return IdentityValidationResult(valid=valid, message=message).model_dump(mode="json")


@router.patch("/{agent_id}/status")
def update_agent_status(agent_id: str, body: UpdateStatusBody, _user: dict = Depends(require_roles(DashboardRole.ADMIN))):
    updated = agent_registry.set_status(agent_id, body.status)
    if not updated:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_id}' not found.")
    return {"agent": PublicAgent.model_validate(updated.model_dump(mode="json", exclude={"token", "token_simulated", "trust_score", "risk_adjustment"})).model_dump(mode="json")}
