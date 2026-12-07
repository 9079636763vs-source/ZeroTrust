from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel, Field


class DataClassification(str, Enum):
    PUBLIC = "PUBLIC"
    INTERNAL = "INTERNAL"
    CONFIDENTIAL = "CONFIDENTIAL"
    RESTRICTED = "RESTRICTED"


class DecisionOutcome(str, Enum):
    ALLOW = "ALLOW"
    ALLOW_WITH_MONITORING = "ALLOW WITH MONITORING"
    STEP_UP_VALIDATION = "STEP-UP VALIDATION"
    BLOCK = "BLOCK"


class IdentityStatus(str, Enum):
    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"
    REVOKED = "REVOKED"


class ValidationStatus(str, Enum):
    NOT_REQUIRED = "NOT_REQUIRED"
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class ExecutionStatus(str, Enum):
    EXECUTED = "EXECUTED"
    AUTHORIZED = "AUTHORIZED"
    BLOCKED = "BLOCKED"
    PENDING_VALIDATION = "PENDING_VALIDATION"
    REJECTED = "REJECTED"
    FAILED = "FAILED"


class ThreatSeverity(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class AgentIdentity(BaseModel):
    agent_id: str
    name: str
    role: str
    organization: str = "Acme Global"
    token: str
    token_simulated: bool = True
    allowed_tools: list[str]
    permission_level: str
    allowed_classifications: list[DataClassification]
    status: IdentityStatus = IdentityStatus.ACTIVE
    trust_score: int = 100
    risk_adjustment: int = 0
    description: str = ""


class ToolDefinition(BaseModel):
    name: str
    category: str
    description: str
    arguments_schema: dict[str, str]
    required_permission: str
    action_type: str  # read, write, execute, export, delete, external
    default_classification: DataClassification
    risk_category: str  # low, medium, high, critical


class EnterpriseResource(BaseModel):
    id: str
    name: str
    classification: DataClassification
    category: str
    owner: str


class ToolRequest(BaseModel):
    agent_id: str = Field(max_length=128)
    token: Optional[str] = Field(default=None, max_length=2048)
    tool_name: str = Field(min_length=1, max_length=128)
    action: Optional[str] = Field(default=None, max_length=64)
    resource_id: str = Field(min_length=1, max_length=128)
    arguments: dict[str, Any] = Field(default_factory=dict)
    retrieved_content: Optional[str] = Field(default=None, max_length=262144)
    session_id: Optional[str] = Field(default=None, max_length=128)


class ThreatSignal(BaseModel):
    signal_id: str
    category: str
    severity: ThreatSeverity
    score_impact: int
    description: str
    evidence: str


class SecurityExplanation(BaseModel):
    summary: str
    what_agent_tried: str
    target_resource_info: str
    checks_performed: list[str]
    triggered_signals_plain: list[str]
    applied_policies_plain: list[str]
    decision_reasoning: str
    next_steps: str


class SecurityDecision(BaseModel):
    event_id: str
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    agent_id: str
    agent_role: str
    tool_name: str
    action: str
    resource_id: str
    resource_name: str
    resource_classification: DataClassification
    decision: DecisionOutcome
    risk_score: int
    base_risk_score: int
    adaptive_trust_delta: int = 0
    triggered_signals: list[ThreatSignal] = Field(default_factory=list)
    relevant_policies: list[str] = Field(default_factory=list)
    reason: str
    suggested_remediation: str
    validation_status: ValidationStatus = ValidationStatus.NOT_REQUIRED
    execution_status: ExecutionStatus = ExecutionStatus.BLOCKED
    request_arguments: dict[str, Any] = Field(default_factory=dict)
    execution_result: Optional[dict[str, Any]] = None
    explanation: SecurityExplanation
    latency_ms: float = 0.0


class StepUpReviewRequest(BaseModel):
    reviewer_id: str = "soc-analyst-01"
    reviewer_role: str = "SOC Lead"
    approved: bool
    comment: str = ""


class PolicyUpdateRequest(BaseModel):
    filename: str = "default_policies.yaml"
    content: str
