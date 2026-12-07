from pathlib import Path
from typing import Any, Optional
import os
import threading
import tempfile
import yaml

from backend.app.config import settings
from backend.app.models import (
    AgentIdentity,
    DataClassification,
    EnterpriseResource,
    ToolDefinition,
)


class PolicyEvaluationResult:
    def __init__(self) -> None:
        self.allowed_by_policy: bool = True
        self.requires_step_up: bool = False
        self.requires_monitoring: bool = False
        self.triggered_policies: list[str] = []
        self.reasons: list[str] = []
        self.risk_thresholds: dict[str, int] = {
            "allow_max": 29,
            "monitor_max": 59,
            "step_up_max": 79,
            "block_min": 80,
        }


class PolicyEngine:
    """Loads and evaluates YAML policies at runtime without requiring restarts."""

    def __init__(self, policy_dir: Optional[str] = None) -> None:
        self.policy_dir = Path(policy_dir or settings.policy_dir)
        self.policies: dict[str, Any] = {}
        self.classification_config: dict[str, Any] = {}
        self.resources: dict[str, EnterpriseResource] = {}
        self._lock = threading.RLock()
        self.reload()

    def reload(self) -> None:
        default_path = self.policy_dir / "default_policies.yaml"
        class_path = self.policy_dir / "data_classification.yaml"
        with default_path.open("r", encoding="utf-8") as f:
            default_parsed = yaml.safe_load(f)
        with class_path.open("r", encoding="utf-8") as f:
            class_parsed = yaml.safe_load(f)
        if not isinstance(default_parsed, dict) or not isinstance(class_parsed, dict):
            raise ValueError("Policy files must contain top-level mappings.")
        if not isinstance(default_parsed.get("defaults"), dict) or not isinstance(default_parsed.get("agent_policies"), dict):
            raise ValueError("default_policies.yaml requires 'defaults' and 'agent_policies' mappings.")
        resources = class_parsed.get("resources")
        if not isinstance(resources, list):
            raise ValueError("data_classification.yaml requires a 'resources' list.")
        built_resources: dict[str, EnterpriseResource] = {}
        for res in resources:
            if not isinstance(res, dict):
                raise ValueError("Each policy resource must be a mapping.")
            for key in ("id", "name", "classification", "category", "owner"):
                if key not in res:
                    raise ValueError(f"Classification resource is missing '{key}'.")
            built_resources[res["id"]] = EnterpriseResource(
                id=res["id"], name=res["name"], classification=DataClassification(res["classification"]),
                category=res["category"], owner=res["owner"],
            )
        with self._lock:
            self.policies = default_parsed
            self.classification_config = class_parsed
            self.resources = built_resources

    def list_resources(self) -> list[EnterpriseResource]:
        return list(self.resources.values())

    def get_resource(self, resource_id: str) -> Optional[EnterpriseResource]:
        return self.resources.get(resource_id)

    def get_policy_files(self) -> dict[str, str]:
        files: dict[str, str] = {}
        for name in ("default_policies.yaml", "data_classification.yaml"):
            path = self.policy_dir / name
            if path.exists():
                files[name] = path.read_text(encoding="utf-8")
        return files

    def update_policy_file(self, filename: str, content: str) -> None:
        if filename not in ("default_policies.yaml", "data_classification.yaml"):
            raise ValueError(f"Unsupported policy file: {filename}")
        # Validate YAML syntax before persisting
        parsed = yaml.safe_load(content)
        if not isinstance(parsed, dict):
            raise ValueError("Policy YAML must parse to a top-level mapping.")
        path = self.policy_dir / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        previous = path.read_text(encoding="utf-8") if path.exists() else None
        fd, tmp_name = tempfile.mkstemp(prefix=f".{filename}.", dir=str(path.parent), text=True)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(content)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp_name, path)
            try:
                self.reload()
            except Exception:
                if previous is None:
                    path.unlink(missing_ok=True)
                else:
                    path.write_text(previous, encoding="utf-8")
                self.reload()
                raise
        finally:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)

    def evaluate(
        self,
        agent: Optional[AgentIdentity],
        identity_valid: bool,
        tool: Optional[ToolDefinition],
        resource: Optional[EnterpriseResource],
        action: str,
        arguments: dict[str, Any],
    ) -> PolicyEvaluationResult:
        res = PolicyEvaluationResult()
        defaults = self.policies.get("defaults", {})
        res.risk_thresholds = defaults.get("risk_thresholds", res.risk_thresholds)

        if not identity_valid or agent is None:
            res.allowed_by_policy = False
            res.triggered_policies.append("POL-001: Block Unauthenticated or Suspended Agents")
            res.reasons.append("Agent identity could not be verified or is not ACTIVE.")
            return res

        if tool is None:
            res.allowed_by_policy = False
            res.triggered_policies.append("POL-002: Enforce Least-Privilege Tool Access")
            res.reasons.append("Requested tool does not exist in the enterprise tool registry.")
            return res

        if resource is None:
            res.allowed_by_policy = False
            res.triggered_policies.append("POL-004: Enforce Known Resource Access")
            res.reasons.append("Requested resource does not exist in the enterprise resource registry.")
            return res

        # Tool permission check (least privilege)
        if tool.name not in agent.allowed_tools:
            res.allowed_by_policy = False
            res.triggered_policies.append("POL-002: Enforce Least-Privilege Tool Access")
            res.reasons.append(
                f"Agent '{agent.role}' does not have permission to invoke '{tool.name}'."
            )

        agent_policy = self.policies.get("agent_policies", {}).get(agent.agent_id, {})
        denied_categories = agent_policy.get("denied_categories", [])
        if tool.category in denied_categories:
            res.allowed_by_policy = False
            res.triggered_policies.append("POL-002: Enforce Least-Privilege Tool Access")
            res.reasons.append(
                f"Tool category '{tool.category}' is explicitly denied for '{agent.role}'."
            )

        # Data classification check
        effective_classification = (
            resource.classification if resource else tool.default_classification
        )
        if (
            agent.agent_id == "agent-hr-02"
            and effective_classification == DataClassification.RESTRICTED
            and not (
                resource is not None
                and resource.owner == "hr"
                and resource.category == "hr_records"
                and action in ("read", "write")
            )
        ):
            res.allowed_by_policy = False
            res.triggered_policies.append("POL-003: Enforce Data Classification Clearance")
            res.reasons.append(
                "The HR agent may access Restricted data only within HR-owned employee records."
            )
        if effective_classification not in agent.allowed_classifications:
            res.allowed_by_policy = False
            res.triggered_policies.append("POL-003: Enforce Data Classification Clearance")
            res.reasons.append(
                f"Agent '{agent.role}' lacks clearance for {effective_classification.value} resources."
            )

        # Classification action rules
        class_rules = self.policies.get("classification_rules", {}).get(
            effective_classification.value, {}
        )
        if action in class_rules.get("require_step_up_on_actions", []):
            res.requires_step_up = True
            res.triggered_policies.append("POL-005: Step-Up for High-Impact or Restricted Actions")
            res.reasons.append(
                f"Action '{action}' on {effective_classification.value} data requires step-up validation."
            )

        if effective_classification == DataClassification.RESTRICTED:
            res.requires_step_up = True
            if "POL-005: Step-Up for High-Impact or Restricted Actions" not in res.triggered_policies:
                res.triggered_policies.append("POL-005: Step-Up for High-Impact or Restricted Actions")
                res.reasons.append("Access to RESTRICTED resources requires human-in-the-loop step-up validation.")

        # Tool-specific step-up rules
        if tool.name in agent_policy.get("require_step_up_tools", []):
            res.requires_step_up = True
            if "POL-005: Step-Up for High-Impact or Restricted Actions" not in res.triggered_policies:
                res.triggered_policies.append("POL-005: Step-Up for High-Impact or Restricted Actions")
                res.reasons.append(f"Tool '{tool.name}' is designated as high-impact and requires step-up approval.")

        # Finance transfer threshold check
        max_transfer = agent_policy.get("max_transfer_amount_without_step_up")
        if max_transfer is not None and "amount" in arguments:
            try:
                amount = float(arguments["amount"])
                if amount > float(max_transfer):
                    res.requires_step_up = True
                    res.reasons.append(
                        f"Requested amount (${amount:,.2f}) exceeds step-up threshold (${max_transfer:,.2f})."
                    )
            except (TypeError, ValueError):
                pass

        if action in ("write", "modify", "delete", "export") and class_rules.get(
            "require_monitoring_on_write", False
        ):
            res.requires_monitoring = True
            res.triggered_policies.append("POL-006: Monitor Elevated Risk Requests")

        return res


policy_engine = PolicyEngine()
