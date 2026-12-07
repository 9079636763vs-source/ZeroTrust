from collections import Counter
from fastapi import APIRouter, Depends

from backend.app.auth import DashboardRole, require_roles
from backend.app.config import settings
from backend.app.database import get_connection, list_events
from backend.audit.logger import verify_audit_log
from backend.broker.security_broker import security_broker
from backend.identity.agent_registry import agent_registry

router = APIRouter(prefix="/api", tags=["Dashboard & Threats"])


@router.get("/dashboard/metrics")
def get_dashboard_metrics(
    _user: dict = Depends(require_roles(DashboardRole.ADMIN, DashboardRole.SOC_ANALYST, DashboardRole.VIEWER)),
):
    events = list_events(limit=500)
    pending = security_broker.list_pending_validations(status_filter="PENDING")
    audit_status = verify_audit_log(settings.audit_log_path)

    decision_counts = Counter(e["decision"] for e in events)
    agent_counts = Counter(e["agent_role"] for e in events)
    threat_cat_counts: Counter[str] = Counter()
    risk_buckets = {"0-29 (Low)": 0, "30-59 (Moderate)": 0, "60-79 (Elevated)": 0, "80-100 (Critical)": 0}
    threat_events = []

    for e in events:
        score = e["risk_score"]
        if score <= 29:
            risk_buckets["0-29 (Low)"] += 1
        elif score <= 59:
            risk_buckets["30-59 (Moderate)"] += 1
        elif score <= 79:
            risk_buckets["60-79 (Elevated)"] += 1
        else:
            risk_buckets["80-100 (Critical)"] += 1

        sigs = e.get("triggered_signals", [])
        if sigs:
            threat_events.append(e)
            for s in sigs:
                cat = s.get("category", "Unknown") if isinstance(s, dict) else str(s)
                threat_cat_counts[cat] += 1

    return {
        "summary": {
            "total_requests": len(events),
            "allowed_requests": decision_counts.get("ALLOW", 0),
            "monitored_requests": decision_counts.get("ALLOW WITH MONITORING", 0),
            "pending_validations": len(pending),
            "blocked_requests": decision_counts.get("BLOCK", 0),
            "threat_alerts": len(threat_events),
            "system_status": "HEALTHY" if audit_status["valid"] else "AUDIT_ALERT",
            "audit_integrity_valid": audit_status["valid"],
            "active_agents": sum(1 for a in agent_registry.list_agents() if a.status.value == "ACTIVE"),
        },
        "charts": {
            "decisions": [
                {"name": k, "value": decision_counts.get(k, 0)}
                for k in ("ALLOW", "ALLOW WITH MONITORING", "STEP-UP VALIDATION", "BLOCK")
            ],
            "threat_categories": [
                {"name": k, "value": v} for k, v in threat_cat_counts.most_common(10)
            ],
            "agent_activity": [
                {"name": k, "value": v} for k, v in agent_counts.most_common()
            ],
            "risk_distribution": [
                {"name": k, "value": v} for k, v in risk_buckets.items()
            ],
        },
    }


@router.get("/threats")
def get_threat_events(limit: int = 100, _user: dict = Depends(require_roles(DashboardRole.ADMIN, DashboardRole.SOC_ANALYST, DashboardRole.VIEWER))):
    events = list_events(limit=limit)
    threats = [e for e in events if e.get("triggered_signals")]
    return {"count": len(threats), "threats": threats}
