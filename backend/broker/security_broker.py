import json
import time
import uuid
import hashlib
import hmac
from datetime import datetime, timezone, timedelta
from typing import Optional

from backend.app.database import get_connection, save_event
from backend.app.models import (
    DataClassification,
    DecisionOutcome,
    ExecutionStatus,
    SecurityDecision,
    StepUpReviewRequest,
    ToolRequest,
    ValidationStatus,
)
from backend.audit.logger import audit_logger
from backend.broker.adaptive_trust import adaptive_trust
from backend.decision_engine.engine import decision_engine
from backend.identity.agent_registry import agent_registry
from backend.mock_tools.executor import execute_mock_tool
from backend.mock_tools.registry import tool_registry
from backend.policy_engine.engine import policy_engine
from backend.threat_detection.detector import threat_detector


class SecurityBroker:
    """
    Inline Zero Trust enforcement point between AI agents and mock enterprise tools.
    All tool executions MUST pass through this broker.
    """

    def process_request(
        self,
        req: ToolRequest,
        *,
        execute_mock: bool = True,
        create_pending_validation: bool = True,
        update_trust: bool = True,
        adaptive_trust_override: Optional[int] = None,
        verified_agent=None,
        tool_override=None,
        resource_override=None,
    ) -> SecurityDecision:
        start = time.perf_counter()
        event_id = f"evt-{uuid.uuid4().hex[:12]}"

        # 1. Identity Validation
        if verified_agent is not None:
            # External adapters may pass an identity verified by their protocol boundary.
            # Recheck that it maps to an active local policy identity before use.
            identity_valid, _, agent = agent_registry.validate_identity(verified_agent.agent_id, req.token)
            identity_valid = identity_valid and req.agent_id == verified_agent.agent_id
        else:
            identity_valid, _, agent = agent_registry.validate_identity(req.agent_id, req.token)

        # 2. Tool & Resource Lookup
        tool = tool_override or tool_registry.get_tool(req.tool_name)
        resource = resource_override or policy_engine.get_resource(req.resource_id)
        action = req.action or (tool.action_type if tool else "unknown")

        # 3. Policy Evaluation
        policy_result = policy_engine.evaluate(
            agent=agent,
            identity_valid=identity_valid,
            tool=tool,
            resource=resource,
            action=action,
            arguments=req.arguments,
        )

        # 4. Real-Time Threat Detection
        base_risk_score, signals = threat_detector.analyze(
            agent=agent,
            tool=tool,
            resource=resource,
            action=action,
            arguments=req.arguments,
            retrieved_content=req.retrieved_content,
            session_id=req.session_id,
            identity_valid=identity_valid,
        )

        # 5. Adaptive Trust Adjustment (bounded, never grants privileges)
        trust_delta = (
            adaptive_trust_override
            if adaptive_trust_override is not None
            else (adaptive_trust.get_risk_delta(req.agent_id) if identity_valid else 0)
        )
        final_risk_score = min(100, base_risk_score + trust_delta)

        # 6. Zero Trust Decision Engine
        decision, reason, remediation, explanation = decision_engine.decide(
            agent=agent,
            tool=tool,
            resource=resource,
            action=action,
            policy_result=policy_result,
            risk_score=final_risk_score,
            signals=signals,
        )

        # 7. Enforcement & Execution Routing
        validation_status = ValidationStatus.NOT_REQUIRED
        execution_status = ExecutionStatus.BLOCKED
        execution_result = None

        if decision in (DecisionOutcome.ALLOW, DecisionOutcome.ALLOW_WITH_MONITORING):
            if tool is not None:
                if execute_mock:
                    execution_result = execute_mock_tool(tool, req.resource_id, req.arguments)
                    execution_status = ExecutionStatus.EXECUTED
                else:
                    execution_status = ExecutionStatus.AUTHORIZED
            else:
                execution_status = ExecutionStatus.FAILED
        elif decision == DecisionOutcome.STEP_UP_VALIDATION:
            validation_status = ValidationStatus.PENDING
            execution_status = ExecutionStatus.PENDING_VALIDATION
        else:
            execution_status = ExecutionStatus.BLOCKED

        latency_ms = round((time.perf_counter() - start) * 1000.0, 3)

        sec_decision = SecurityDecision(
            event_id=event_id,
            agent_id=req.agent_id,
            agent_role=agent.role if agent else "Unknown Agent",
            tool_name=req.tool_name,
            action=action,
            resource_id=req.resource_id,
            resource_name=resource.name if resource else req.resource_id,
            resource_classification=(
                resource.classification
                if resource
                else (tool.default_classification if tool else DataClassification.INTERNAL)
            ),
            decision=decision,
            risk_score=final_risk_score,
            base_risk_score=base_risk_score,
            adaptive_trust_delta=trust_delta,
            triggered_signals=signals,
            relevant_policies=policy_result.triggered_policies,
            reason=reason,
            suggested_remediation=remediation,
            validation_status=validation_status,
            execution_status=execution_status,
            execution_result=execution_result,
            explanation=explanation,
            latency_ms=latency_ms,
        )

        # 8. Persist event, pending validation (if needed), adaptive trust, and tamper-evident audit log
        decision_dict = sec_decision.model_dump(mode="json")
        save_event(decision_dict)

        if decision == DecisionOutcome.STEP_UP_VALIDATION and create_pending_validation:
            self._create_pending_validation(sec_decision, req)

        if update_trust:
            adaptive_trust.record_outcome(req.agent_id, decision)
        audit_logger.log_event(decision_dict)

        return sec_decision

    def _create_pending_validation(self, decision: SecurityDecision, req: ToolRequest) -> None:
        conn = get_connection()
        try:
            # Redact simulated token before storing request payload
            safe_req = req.model_dump(mode="json")
            safe_req["token"] = "***REDACTED_SIM_TOKEN***"
            canonical_request = json.dumps(req.model_dump(mode="json", exclude={"token"}), sort_keys=True, separators=(",", ":"))
            request_hash = hashlib.sha256(canonical_request.encode("utf-8")).hexdigest()
            credential_hash = hashlib.sha256((req.token or "").encode("utf-8")).hexdigest()
            conn.execute(
                """
                INSERT OR REPLACE INTO pending_validations (
                    event_id, created_at, agent_id, tool_name, resource_id,
                    risk_score, reason, status, request_json, request_hash, credential_hash
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    decision.event_id,
                    decision.timestamp,
                    decision.agent_id,
                    decision.tool_name,
                    decision.resource_id,
                    decision.risk_score,
                    decision.reason,
                    ValidationStatus.PENDING.value,
                    json.dumps(safe_req),
                    request_hash,
                    credential_hash,
                ),
            )
            conn.commit()
        finally:
            conn.close()

    def list_pending_validations(self, status_filter: Optional[str] = None) -> list[dict]:
        conn = get_connection()
        try:
            query = "SELECT * FROM pending_validations"
            params: list = []
            if status_filter:
                query += " WHERE status = ?"
                params.append(status_filter)
            query += " ORDER BY created_at DESC"
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def review_step_up(self, event_id: str, review: StepUpReviewRequest) -> SecurityDecision:
        conn = get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute(
                "SELECT * FROM pending_validations WHERE event_id = ?", (event_id,)
            ).fetchone()
            if not row:
                raise KeyError(f"Pending validation '{event_id}' not found.")
            if row["status"] != ValidationStatus.PENDING.value:
                raise ValueError(f"Validation '{event_id}' is already {row['status']}.")

            created = datetime.fromisoformat(str(row["created_at"]).replace("Z", "+00:00"))
            if datetime.now(timezone.utc) - created > timedelta(minutes=10):
                now_expired = datetime.now(timezone.utc).isoformat()
                conn.execute("UPDATE pending_validations SET status = ?, reviewed_at = ?, review_comment = ? WHERE event_id = ?", (ValidationStatus.REJECTED.value, now_expired, "Expired before review", event_id))
                conn.commit()
                raise ValueError(f"Validation '{event_id}' has expired.")

            event_row = conn.execute(
                "SELECT payload_json FROM security_events WHERE event_id = ?", (event_id,)
            ).fetchone()
            if not event_row:
                raise KeyError(f"Security event '{event_id}' not found.")

            stored_event = json.loads(event_row["payload_json"])
            req_data = json.loads(row["request_json"])
            if row["request_hash"]:
                canonical_request = json.dumps({
                    "agent_id": req_data.get("agent_id"),
                    "tool_name": req_data.get("tool_name"),
                    "action": req_data.get("action"),
                    "resource_id": req_data.get("resource_id"),
                    "arguments": req_data.get("arguments", {}),
                    "retrieved_content": req_data.get("retrieved_content"),
                    "session_id": req_data.get("session_id"),
                }, sort_keys=True, separators=(",", ":"))
                actual_hash = hashlib.sha256(canonical_request.encode("utf-8")).hexdigest()
                if not hmac.compare_digest(str(row["request_hash"]), actual_hash):
                    raise ValueError(f"Validation '{event_id}' request contents changed after step-up was requested.")

            # Reserve this one-time approval before any execution work. BEGIN
            # IMMEDIATE serializes reviewers so a duplicate request cannot run
            # the tool twice.
            reserved = conn.execute(
                "UPDATE pending_validations SET status = 'REVIEWING' WHERE event_id = ? AND status = ?",
                (event_id, ValidationStatus.PENDING.value),
            )
            if reserved.rowcount != 1:
                raise ValueError(f"Validation '{event_id}' is already being reviewed.")
            conn.commit()

            now = datetime.now(timezone.utc).isoformat()

            if not review.approved:
                stored_event["validation_status"] = ValidationStatus.REJECTED.value
                stored_event["execution_status"] = ExecutionStatus.REJECTED.value
                stored_event["reason"] += f" Rejected by {review.reviewer_id} ({review.reviewer_role}): {review.comment}"
                conn.execute(
                    """
                    UPDATE pending_validations
                    SET status = ?, reviewer_id = ?, reviewed_at = ?, review_comment = ?
                    WHERE event_id = ?
                    """,
                    (ValidationStatus.REJECTED.value, review.reviewer_id, now, review.comment, event_id),
                )
                conn.commit()
                save_event(stored_event)
                audit_logger.log_event(stored_event)
                return SecurityDecision(**stored_event)

            # Revalidate identity, permissions, policies, and the full threat
            # detector before execution. Approval never bypasses broker checks.
            agent = agent_registry.get_agent(stored_event["agent_id"])
            credential_valid = agent is not None and bool(row["credential_hash"])
            if credential_valid:
                current_hash = hashlib.sha256((agent.token or "").encode("utf-8")).hexdigest()
                credential_valid = hmac.compare_digest(str(row["credential_hash"]), current_hash)
            identity_valid = agent is not None and agent.status.value == "ACTIVE" and credential_valid
            tool = tool_registry.get_tool(stored_event["tool_name"])
            resource = policy_engine.get_resource(stored_event["resource_id"])
            policy_result = policy_engine.evaluate(
                agent=agent,
                identity_valid=identity_valid,
                tool=tool,
                resource=resource,
                action=stored_event["action"],
                arguments=req_data.get("arguments", {}),
            )

            resource = policy_engine.get_resource(stored_event["resource_id"])
            base_risk_score, signals = threat_detector.analyze(
                agent=agent,
                tool=tool,
                resource=resource,
                action=stored_event["action"],
                arguments=req_data.get("arguments", {}),
                retrieved_content=req_data.get("retrieved_content"),
                session_id=req_data.get("session_id"),
                identity_valid=identity_valid,
            )
            trust_delta = adaptive_trust.get_risk_delta(stored_event["agent_id"]) if identity_valid else 0
            final_risk_score = min(100, base_risk_score + trust_delta)
            rechecked_decision, _, _, rechecked_explanation = decision_engine.decide(
                agent=agent,
                tool=tool,
                resource=resource,
                action=stored_event["action"],
                policy_result=policy_result,
                risk_score=final_risk_score,
                signals=signals,
            )
            stored_event["base_risk_score"] = base_risk_score
            stored_event["adaptive_trust_delta"] = trust_delta
            stored_event["risk_score"] = final_risk_score
            stored_event["triggered_signals"] = [signal.model_dump(mode="json") for signal in signals]
            stored_event["explanation"] = rechecked_explanation.model_dump(mode="json")

            if (
                not identity_valid
                or not policy_result.allowed_by_policy
                or tool is None
                or rechecked_decision == DecisionOutcome.BLOCK
            ):
                stored_event["validation_status"] = ValidationStatus.REJECTED.value
                stored_event["execution_status"] = ExecutionStatus.BLOCKED.value
                stored_event["decision"] = DecisionOutcome.BLOCK.value
                stored_event["reason"] = (
                    "Step-up approval denied during security revalidation: "
                    + (" ".join(policy_result.reasons) or "Current identity, policy, or threat checks block execution.")
                )
                new_status = ValidationStatus.REJECTED.value
            else:
                exec_res = execute_mock_tool(tool, stored_event["resource_id"], req_data.get("arguments", {}))
                stored_event["decision"] = rechecked_decision.value
                stored_event["validation_status"] = ValidationStatus.APPROVED.value
                stored_event["execution_status"] = ExecutionStatus.EXECUTED.value
                stored_event["execution_result"] = exec_res
                stored_event["reason"] += f" Approved by {review.reviewer_id} ({review.reviewer_role}) and revalidated."
                new_status = ValidationStatus.APPROVED.value

            updated = conn.execute(
                """
                UPDATE pending_validations
                SET status = ?, reviewer_id = ?, reviewed_at = ?, review_comment = ?
                WHERE event_id = ? AND status = 'REVIEWING'
                """,
                (new_status, review.reviewer_id, now, review.comment, event_id),
            )
            if updated.rowcount != 1:
                raise ValueError(f"Validation '{event_id}' review reservation was lost.")
            conn.commit()
            save_event(stored_event)
            audit_logger.log_event(stored_event)
            return SecurityDecision(**stored_event)
        finally:
            conn.close()


security_broker = SecurityBroker()
