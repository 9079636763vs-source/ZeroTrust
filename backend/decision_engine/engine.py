from typing import Optional

from backend.app.models import (
    AgentIdentity,
    DataClassification,
    DecisionOutcome,
    EnterpriseResource,
    SecurityExplanation,
    ThreatSeverity,
    ThreatSignal,
    ToolDefinition,
)
from backend.policy_engine.engine import PolicyEvaluationResult


class ZeroTrustDecisionEngine:
    """
    Combines identity validation, policy validation, resource classification,
    threat signals, and risk score into an explainable Zero Trust decision.
    """

    def decide(
        self,
        agent: Optional[AgentIdentity],
        tool: Optional[ToolDefinition],
        resource: Optional[EnterpriseResource],
        action: str,
        policy_result: PolicyEvaluationResult,
        risk_score: int,
        signals: list[ThreatSignal],
    ) -> tuple[DecisionOutcome, str, str, SecurityExplanation]:
        thresholds = policy_result.risk_thresholds
        block_min = thresholds.get("block_min", 80)
        step_up_max = thresholds.get("step_up_max", 79)
        monitor_max = thresholds.get("monitor_max", 59)

        has_critical_signal = any(s.severity == ThreatSeverity.CRITICAL for s in signals)

        # 1. BLOCK conditions that cannot be approved: policy denial or critical threat.
        if not policy_result.allowed_by_policy or has_critical_signal:
            decision = DecisionOutcome.BLOCK
            reasons = list(policy_result.reasons)
            if has_critical_signal:
                reasons.append("Critical threat signal detected.")
            reason_text = " ".join(reasons) or "Blocked by Zero Trust policy."
            remediation = (
                "Verify agent permissions, sanitize any untrusted retrieved content, "
                "and ensure the target resource classification matches agent clearance."
            )

        # 2. STEP-UP VALIDATION conditions
        elif policy_result.requires_step_up:
            decision = DecisionOutcome.STEP_UP_VALIDATION
            reasons = list(policy_result.reasons)
            reason_text = " ".join(reasons) or "Step-up validation required."
            remediation = (
                "Route request to an authorized SOC or domain reviewer in the Step-Up Approvals queue."
            )

        # Explicit human approval requirements are routed first, even when the
        # risk score reaches the generic block threshold.
        elif risk_score >= block_min:
            decision = DecisionOutcome.BLOCK
            reasons = list(policy_result.reasons)
            reasons.append(f"Risk score ({risk_score}/100) meets or exceeds block threshold ({block_min}).")
            reason_text = " ".join(reasons)
            remediation = (
                "Verify agent permissions, sanitize any untrusted retrieved content, "
                "and ensure the target resource classification matches agent clearance."
            )

        elif monitor_max < risk_score <= step_up_max:
            decision = DecisionOutcome.STEP_UP_VALIDATION
            reasons = list(policy_result.reasons)
            reasons.append(
                f"Elevated risk score ({risk_score}/100) requires human reviewer approval."
            )
            reason_text = " ".join(reasons)
            remediation = (
                "Route request to an authorized SOC or domain reviewer in the Step-Up Approvals queue."
            )

        # 3. ALLOW WITH MONITORING conditions
        elif policy_result.requires_monitoring or (
            thresholds.get("allow_max", 29) < risk_score <= monitor_max
        ):
            decision = DecisionOutcome.ALLOW_WITH_MONITORING
            reason_text = (
                f"Permitted under least-privilege policy with SOC monitoring "
                f"(risk score {risk_score}/100)."
            )
            remediation = "No immediate action required; event logged for SOC correlation."

        # 4. ALLOW
        else:
            decision = DecisionOutcome.ALLOW
            reason_text = (
                f"Identity, permissions, classification, and risk checks passed "
                f"(risk score {risk_score}/100)."
            )
            remediation = "No remediation required."

        agent_label = agent.role if agent else "Unknown Agent"
        tool_label = tool.name if tool else "Unknown Tool"
        res_label = resource.name if resource else "Unknown Resource"
        res_cls = (
            resource.classification.value
            if resource
            else (tool.default_classification.value if tool else DataClassification.INTERNAL.value)
        )

        checks_performed = [
            "Agent identity & simulated token validation",
            "Least-privilege tool permission check",
            "Data classification clearance check",
            "Prompt injection, DLP, exfiltration & workflow threat scan",
            "YAML policy & risk threshold evaluation",
        ]

        explanation = SecurityExplanation(
            summary=f"{decision.value}: {agent_label} -> {tool_label} on {res_label} ({res_cls})",
            what_agent_tried=f"{agent_label} attempted to perform '{action}' using tool '{tool_label}'.",
            target_resource_info=f"Target resource '{res_label}' has {res_cls} data classification.",
            checks_performed=checks_performed,
            triggered_signals_plain=(
                [f"[{s.severity.value}] {s.category}: {s.description}" for s in signals]
                if signals
                else ["No threat signals were triggered."]
            ),
            applied_policies_plain=(
                policy_result.triggered_policies
                if policy_result.triggered_policies
                else ["Standard Acme Global least-privilege baseline policy."]
            ),
            decision_reasoning=reason_text,
            next_steps=remediation,
        )

        return decision, reason_text, remediation, explanation


decision_engine = ZeroTrustDecisionEngine()
