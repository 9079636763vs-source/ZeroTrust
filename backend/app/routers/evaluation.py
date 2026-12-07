from fastapi import APIRouter, Depends

from backend.app.auth import DashboardRole, require_roles
from backend.evaluation.runner import list_evaluation_runs, run_evaluation_suite
from bronze.local_validation import run_local_bronze_validation

router = APIRouter(prefix="/api/evaluation", tags=["Evaluation & Bronze"])


@router.post("/run")
def trigger_evaluation(_user: dict = Depends(require_roles(DashboardRole.ADMIN, DashboardRole.SOC_ANALYST))):
    return run_evaluation_suite()


@router.get("/reports")
def get_evaluation_reports(limit: int = 20, _user: dict = Depends(require_roles(DashboardRole.ADMIN, DashboardRole.SOC_ANALYST))):
    runs = list_evaluation_runs(limit=limit)
    return {"count": len(runs), "reports": runs}


@router.post("/bronze-check")
def trigger_bronze_local_check(_user: dict = Depends(require_roles(DashboardRole.ADMIN, DashboardRole.SOC_ANALYST))):
    return run_local_bronze_validation()
