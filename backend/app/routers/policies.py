from fastapi import APIRouter, Depends, HTTPException
import yaml

from backend.app.auth import DashboardRole, require_roles
from backend.app.models import PolicyUpdateRequest
from backend.policy_engine.engine import policy_engine
from backend.audit.logger import audit_logger

router = APIRouter(prefix="/api/policies", tags=["Policies"])


@router.get("")
def get_policies(_user: dict = Depends(require_roles(DashboardRole.ADMIN, DashboardRole.SOC_ANALYST, DashboardRole.VIEWER))):
    return {
        "files": policy_engine.get_policy_files(),
        "parsed": policy_engine.policies,
        "classification": policy_engine.classification_config,
    }


@router.put("")
def update_policy(body: PolicyUpdateRequest, user: dict = Depends(require_roles(DashboardRole.ADMIN))):
    try:
        policy_engine.update_policy_file(body.filename, body.content)
        audit_logger.log_admin_event(event_id=f"admin-policy-{body.filename}", actor=user["sub"], tool="policy_engine", action="UPDATE_POLICY", resource=body.filename, decision="ALLOW", explanation="Authorized policy update validated and reloaded.", execution_status="EXECUTED")
        return {
            "status": "updated",
            "filename": body.filename,
            "message": "Policy validated and reloaded at runtime.",
        }
    except (ValueError, yaml.YAMLError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/reload")
def reload_policies(user: dict = Depends(require_roles(DashboardRole.ADMIN))):
    policy_engine.reload()
    audit_logger.log_admin_event(event_id="admin-policy-reload", actor=user["sub"], tool="policy_engine", action="RELOAD_POLICY", resource="policies", decision="ALLOW", explanation="Authorized runtime policy reload completed.", execution_status="EXECUTED")
    return {"status": "reloaded", "message": "Policies reloaded from disk."}
