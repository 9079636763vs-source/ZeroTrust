from fastapi import APIRouter, Depends

from backend.app.auth import DashboardRole, require_roles
from backend.app.config import settings
from backend.audit.logger import audit_logger, verify_audit_log

router = APIRouter(prefix="/api/audit", tags=["Audit Logs"])


@router.get("/logs")
def get_audit_logs(
    limit: int = 200,
    _user: dict = Depends(require_roles(DashboardRole.ADMIN, DashboardRole.SOC_ANALYST)),
):
    entries = audit_logger.read_logs(limit=limit)
    return {"count": len(entries), "entries": entries}


@router.get("/verify")
def verify_audit_integrity(
    _user: dict = Depends(require_roles(DashboardRole.ADMIN, DashboardRole.SOC_ANALYST)),
):
    return verify_audit_log(settings.audit_log_path, check_db_checkpoint=True)
