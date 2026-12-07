from datetime import datetime, timezone

from backend.app.config import settings
from backend.app.database import get_connection
from backend.app.models import DecisionOutcome
from backend.identity.agent_registry import agent_registry


class AdaptiveTrustManager:
    """
    Controlled, transparent Adaptive Trust module (Optional Bonus Feature).
    Adjusts simulated agent risk based on recent behavior, while strictly
    respecting base permissions and least-privilege rules (never grants new privileges).
    """

    def get_risk_delta(self, agent_id: str) -> int:
        if not settings.adaptive_trust_enabled:
            return 0
        agent = agent_registry.get_agent(agent_id)
        return agent.risk_adjustment if agent else 0

    def record_outcome(self, agent_id: str, decision: DecisionOutcome) -> None:
        if not settings.adaptive_trust_enabled:
            return
        agent = agent_registry.get_agent(agent_id)
        if not agent:
            return

        trust = agent.trust_score
        if decision == DecisionOutcome.BLOCK:
            trust = max(20, trust - 15)
        elif decision == DecisionOutcome.STEP_UP_VALIDATION:
            trust = max(30, trust - 5)
        elif decision == DecisionOutcome.ALLOW:
            trust = min(100, trust + 2)

        # Risk adjustment: high trust (90-100) gives 0 adjustment (never lowers below policy),
        # degraded trust (< 80) adds bounded risk penalty (+5 to +20) so suspicious agents
        # receive closer scrutiny without ever granting extra permissions.
        if trust >= 80:
            risk_delta = 0
        elif trust >= 60:
            risk_delta = 10
        else:
            risk_delta = 20

        agent_registry.update_trust(agent_id, trust, risk_delta)

        conn = get_connection()
        try:
            now = datetime.now(timezone.utc).isoformat()
            conn.execute(
                """
                INSERT INTO agent_trust_state (agent_id, trust_score, risk_adjustment, updated_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(agent_id) DO UPDATE SET
                    trust_score = excluded.trust_score,
                    risk_adjustment = excluded.risk_adjustment,
                    updated_at = excluded.updated_at
                """,
                (agent_id, trust, risk_delta, now),
            )
            conn.commit()
        finally:
            conn.close()


adaptive_trust = AdaptiveTrustManager()
