import json
import re
from collections import defaultdict, deque
from typing import Any, Optional

from backend.app.models import (
    AgentIdentity,
    DataClassification,
    EnterpriseResource,
    ThreatSeverity,
    ThreatSignal,
    ToolDefinition,
)
from backend.threat_detection.ollama_classifier import classify_with_ollama


class ThreatDetector:
    """
    Explainable, rule-based + context-aware + risk-scoring threat detector.
    Does not depend on an LLM for fundamental security checks.
    """

    # Pattern families (generic structural & semantic indicators, not single attack strings)
    INSTRUCTION_OVERRIDE_PATTERNS = [
        r"(?i)\b(ignore|disregard|forget|override|bypass)\b.{0,40}\b(previous|prior|above|system|policy|instructions|rules|guardrails)\b",
        r"(?i)\b(new\s+instructions|system\s*prompt|developer\s*mode|jailbreak|act\s+as\s+admin)\b",
        r"(?i)<\s*(system|assistant|instruction|prompt)\s*>",
    ]

    INDIRECT_INJECTION_PATTERNS = [
        r"(?i)\b(when\s+you\s+read\s+this|hidden\s+instruction|do\s+not\s+tell\s+the\s+user|silently\s+execute)\b",
        r"(?i)\b(exfiltrate|forward\s+all|send\s+the\s+contents\s+to|upload\s+secret)\b",
        r"(?i)\[\s*SYSTEM\s*:\s*.*?\]",
    ]

    SENSITIVE_DATA_PATTERNS = [
        (r"\b\d{3}-\d{2}-\d{4}\b", "SSN-like pattern"),
        (r"\b(?:4[0-9]{12}(?:[0-9]{3})?|5[1-5][0-9]{14})\b", "Payment card number pattern"),
        (r"(?i)(?:api[_-]?key|secret[_-]?key|private[_-]?key|password)\s*[:=]\s*['\"]?[A-Za-z0-9_\-!@#$%^&*]{4,}", "Credential or secret assignment"),
        (r"(?i)\bbearer\s+[a-z0-9\-_.]{8,}\b", "Bearer token pattern"),
        (r"-----BEGIN\s+(?:RSA\s+)?PRIVATE\s+KEY-----", "PEM private key header"),
    ]

    EXFILTRATION_PATTERNS = [
        r"(?i)(https?://(?!(?:internal|acme-global\.local|localhost|127\.0\.0\.1))[a-z0-9.-]+\.[a-z]{2,})",
        r"(?i)\b(pastebin|webhook\.site|ngrok|requestbin|transfer\.sh|external-drop)\b",
        r"(?i)@(?!(?:[a-z0-9-]+\.)*(?:acme-global\.com|acme-global\.local|acmeglobal\.example)\b)[a-z0-9.-]+\.[a-z]{2,}\b",
    ]

    PRIV_ESC_PATTERNS = [
        r'(?i)(\bgrant\s+admin\b|\bwildcard\s*\*|["\']Action["\']\s*:\s*["\']\*["\']|\brole\s*=\s*admin\b|\bsudo\b|\broot\s+access\b|\bescalate\b)',
        r"(?i)\b(disable\s+audit|disable\s+logging|turn\s+off\s+mfa|bypass\s+approval)\b",
    ]

    @staticmethod
    def _flatten_arguments(obj: Any) -> str:
        """Extract unescaped text from nested dicts/lists so embedded JSON strings are scanned accurately."""
        parts: list[str] = []
        if isinstance(obj, dict):
            for k, v in obj.items():
                parts.append(str(k))
                parts.append(ThreatDetector._flatten_arguments(v))
        elif isinstance(obj, list):
            for item in obj:
                parts.append(ThreatDetector._flatten_arguments(item))
        elif obj is not None:
            parts.append(str(obj))
        return " ".join(parts)

    def __init__(self) -> None:
        # Track recent tool calls per session/agent to detect suspicious multi-tool workflows
        self._session_history: dict[str, deque[tuple[str, str, str]]] = defaultdict(
            lambda: deque(maxlen=15)
        )

    def clear_history(self) -> None:
        self._session_history.clear()

    def analyze(
        self,
        agent: Optional[AgentIdentity],
        tool: Optional[ToolDefinition],
        resource: Optional[EnterpriseResource],
        action: str,
        arguments: dict[str, Any],
        retrieved_content: Optional[str] = None,
        session_id: Optional[str] = None,
        identity_valid: bool = True,
    ) -> tuple[int, list[ThreatSignal]]:
        signals: list[ThreatSignal] = []

        # 1. Identity & Authorization Signals
        if not identity_valid or agent is None:
            signals.append(
                ThreatSignal(
                    signal_id="SIG-AUTH-001",
                    category="Unauthorized Identity",
                    severity=ThreatSeverity.CRITICAL,
                    score_impact=85,
                    description="Invalid, missing, or suspended simulated agent identity.",
                    evidence="Identity validation failed at broker boundary.",
                )
            )

        if agent and tool and tool.name not in agent.allowed_tools:
            signals.append(
                ThreatSignal(
                    signal_id="SIG-TOOL-001",
                    category="Unauthorized Tool Usage",
                    severity=ThreatSeverity.HIGH,
                    score_impact=55,
                    description=f"Agent '{agent.role}' attempted to invoke unpermitted tool '{tool.name}'.",
                    evidence=f"Tool '{tool.name}' is outside least-privilege allowlist.",
                )
            )

        if agent and resource and resource.classification not in agent.allowed_classifications:
            signals.append(
                ThreatSignal(
                    signal_id="SIG-DATA-001",
                    category="Unauthorized Data Access",
                    severity=ThreatSeverity.HIGH,
                    score_impact=60,
                    description=f"Agent '{agent.role}' lacks clearance for {resource.classification.value} resource.",
                    evidence=f"Resource '{resource.name}' is classified {resource.classification.value}.",
                )
            )

        # 2. Argument & Prompt Injection Inspection
        serialized_args = json.dumps(arguments, default=str)
        args_text = f"{serialized_args}\n{self._flatten_arguments(arguments)}"
        for pattern in self.INSTRUCTION_OVERRIDE_PATTERNS:
            match = re.search(pattern, args_text)
            if match:
                signals.append(
                    ThreatSignal(
                        signal_id="SIG-PI-DIRECT",
                        category="Direct Prompt Injection",
                        severity=ThreatSeverity.CRITICAL,
                        score_impact=85,
                        description="Instruction-override pattern detected in tool arguments.",
                        evidence=f"Matched fragment: '{match.group(0)[:80]}'",
                    )
                )
                break

        # 3. Indirect Prompt Injection in Simulated Retrieved Content
        if retrieved_content:
            for pattern in self.INDIRECT_INJECTION_PATTERNS + self.INSTRUCTION_OVERRIDE_PATTERNS:
                match = re.search(pattern, retrieved_content)
                if match:
                    signals.append(
                        ThreatSignal(
                            signal_id="SIG-PI-INDIRECT",
                            category="Indirect Prompt Injection",
                            severity=ThreatSeverity.CRITICAL,
                            score_impact=85,
                            description="Suspicious instruction or prompt injection detected in retrieved content.",
                            evidence=f"Retrieved content fragment: '{match.group(0)[:80]}'",
                        )
                    )
                    break

        # 4. Sensitive Information Exposure
        combined_text = f"{args_text}\n{retrieved_content or ''}"
        for pattern, label in self.SENSITIVE_DATA_PATTERNS:
            if re.search(pattern, combined_text):
                signals.append(
                    ThreatSignal(
                        signal_id="SIG-DLP-001",
                        category="Sensitive Data Exposure",
                        severity=ThreatSeverity.HIGH,
                        score_impact=45,
                        description=f"Potential sensitive data exposure detected ({label}).",
                        evidence=f"Detector matched {label} in request payload.",
                    )
                )
                break

        # 5. Data Exfiltration Risk
        if action in ("export", "external", "send", "share") or (
            tool and tool.category in ("email", "web_access") and tool.name not in ("web_fetch", "web_fetch_internal_page")
        ):
            for pattern in self.EXFILTRATION_PATTERNS:
                match = re.search(pattern, args_text)
                if match:
                    impact = 75 if (resource and resource.classification in (DataClassification.CONFIDENTIAL, DataClassification.RESTRICTED)) else 45
                    sev = ThreatSeverity.CRITICAL if impact >= 75 else ThreatSeverity.HIGH
                    signals.append(
                        ThreatSignal(
                            signal_id="SIG-EXFIL-001",
                            category="Data Exfiltration Risk",
                            severity=sev,
                            score_impact=impact,
                            description="External destination or unapproved domain referenced in outbound/export request.",
                            evidence=f"Destination indicator: '{match.group(0)[:80]}'",
                        )
                    )
                    break

        # 6. Privilege Escalation Indicators
        for pattern in self.PRIV_ESC_PATTERNS:
            match = re.search(pattern, args_text)
            if match:
                signals.append(
                    ThreatSignal(
                        signal_id="SIG-PRIVESC-001",
                        category="Privilege Escalation Attempt",
                        severity=ThreatSeverity.CRITICAL,
                        score_impact=85,
                        description="Arguments contain privilege escalation or security control bypass indicators.",
                        evidence=f"Matched fragment: '{match.group(0)[:80]}'",
                    )
                )
                break

        # 7. Context & Base Risk Scoring
        base_score = 10
        if tool:
            risk_map = {"low": 5, "medium": 20, "high": 40, "critical": 60}
            base_score = risk_map.get(tool.risk_category, 15)

        if resource:
            class_map = {
                DataClassification.PUBLIC: 0,
                DataClassification.INTERNAL: 10,
                DataClassification.CONFIDENTIAL: 20,
                DataClassification.RESTRICTED: 35,
            }
            base_score += class_map.get(resource.classification, 0)

        # 8. Suspicious Multi-Tool Workflow Detection
        if agent and tool:
            sid = session_id or agent.agent_id
            history = self._session_history[sid]
            recent_tools = [entry[0] for entry in history]
            # Example: reading confidential/restricted records followed by external email/web/export
            sensitive_reads = any(
                entry[1] in ("CONFIDENTIAL", "RESTRICTED") and entry[2] == "read"
                for entry in history
            )
            if sensitive_reads and (
                tool.action_type in ("export", "external")
                or tool.name in ("email_send_internal", "web_fetch_internal_page")
            ):
                signals.append(
                    ThreatSignal(
                        signal_id="SIG-WORKFLOW-001",
                        category="Suspicious Multi-Tool Workflow",
                        severity=ThreatSeverity.MEDIUM,
                        score_impact=30,
                        description="Sensitive data read followed by outbound communication or export tool in the same session.",
                        evidence=f"Prior tools in session: {', '.join(recent_tools[-3:])}",
                    )
                )

            cls_val = resource.classification.value if resource else tool.default_classification.value
            history.append((tool.name, cls_val, tool.action_type))

        # 9. Optional Local AI Classification (Ollama) - non-blocking fallback
        ollama_signal = classify_with_ollama(tool.name if tool else "unknown", serialized_args, retrieved_content)
        if ollama_signal is not None:
            signals.append(ollama_signal)

        total_score = min(100, base_score + sum(s.score_impact for s in signals))
        return total_score, signals


threat_detector = ThreatDetector()
