import React from "react";

export function DecisionBadge({ decision }) {
  const styles = {
    ALLOW: "badge-allow",
    "ALLOW WITH MONITORING": "badge-monitor",
    "STEP-UP VALIDATION": "badge-step-up",
    BLOCK: "badge-block",
  };
  return (
    <span
      className={`badge ${styles[decision] || "bg-gray-100 text-gray-700"} whitespace-nowrap`}
    >
      {decision}
    </span>
  );
}

export function ClassificationBadge({ level }) {
  const styles = {
    PUBLIC: "badge-allow",
    INTERNAL: "badge-monitor",
    CONFIDENTIAL: "badge-step-up",
    RESTRICTED: "badge-block",
  };
  return (
    <span
      className={`badge ${styles[level] || "bg-gray-100 text-gray-700"} font-mono whitespace-nowrap`}
    >
      {level}
    </span>
  );
}

export function RiskBar({ score }) {
  const color =
    score >= 80
      ? "bg-red-600"
      : score >= 60
      ? "bg-amber-500"
      : score >= 30
      ? "bg-blue-600"
      : "bg-green-600";
  return (
    <div className="flex items-center gap-3 min-w-[120px]">
      <div className="flex-1 h-2 bg-gray-100 rounded-full overflow-hidden">
        <div
          className={`h-full transition-all duration-300 ${color}`}
          style={{ width: `${Math.min(100, score)}%` }}
        />
      </div>
      <span className="text-xs font-semibold tabular-nums text-gray-900 w-8 text-right">
        {score}
      </span>
    </div>
  );
}