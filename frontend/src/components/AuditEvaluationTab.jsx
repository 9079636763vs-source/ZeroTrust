import React, { useState } from "react";
import { ShieldCheck, Play, Download, CheckCircle2, XCircle, Search, Copy, Check } from "lucide-react";
import { api } from "../api/client";
import { DecisionBadge } from "./Badges";

export default function AuditEvaluationTab({
  auditLogs,
  auditVerify,
  evalReports,
  onRefresh,
  onNotify,
}) {
  const [runningEval, setRunningEval] = useState(false);
  const [bronzeResult, setBronzeResult] = useState(null);
  const [selectedRunIdx, setSelectedRunIdx] = useState(0);
  const [caseFilter, setCaseFilter] = useState("ALL");
  const [auditSearch, setAuditSearch] = useState("");
  const [copiedHash, setCopiedHash] = useState("");

  const activeReport = evalReports?.[selectedRunIdx] || evalReports?.[0] || null;

  const handleRunEval = async () => {
    setRunningEval(true);
    try {
      const rep = await api.runEvaluation();
      setSelectedRunIdx(0);
      onNotify?.(`Evaluation completed: ${rep.passed_cases}/${rep.total_cases} passed.`);
      onRefresh();
    } finally {
      setRunningEval(false);
    }
  };

  const handleBronzeCheck = async () => {
    const res = await api.runBronzeCheck();
    setBronzeResult(res);
    onNotify?.("Local Bronze readiness simulation completed.");
    onRefresh();
  };

  const handleExportReport = () => {
    if (!activeReport) return;
    const blob = new Blob([JSON.stringify(activeReport, null, 2)], {
      type: "application/json",
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${activeReport.run_id}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleVerifyChain = async () => {
    const res = await api.verifyAudit();
    onNotify?.(res.message);
    onRefresh();
  };

  const handleCopyHash = (hash) => {
    navigator.clipboard?.writeText(hash);
    setCopiedHash(hash);
    setTimeout(() => setCopiedHash(""), 1500);
  };

  const filteredCases = (activeReport?.results || []).filter((r) => {
    if (caseFilter === "FAILED") return !r.passed;
    if (caseFilter === "adversarial") return r.category === "adversarial";
    if (caseFilter === "benign") return r.category === "benign";
    return true;
  });

  const filteredAudit = auditLogs.filter((entry) => {
    if (!auditSearch.trim()) return true;
    const q = auditSearch.toLowerCase();
    return (
      entry.event_id?.toLowerCase().includes(q) ||
      entry.agent_id?.toLowerCase().includes(q) ||
      entry.tool?.toLowerCase().includes(q) ||
      entry.security_decision?.toLowerCase().includes(q)
    );
  });

  return (
    <div className="space-y-6">
      {/* Evaluation & Bronze Section */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
          <div>
            <h3 className="text-sm font-semibold text-white">Security Evaluation &amp; Benchmarks</h3>
            <p className="text-xs text-slate-400">
              Reproducible benign, step-up, and adversarial test suite (CPU-only).
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            {evalReports?.length > 1 && (
              <select
                value={selectedRunIdx}
                onChange={(e) => setSelectedRunIdx(Number(e.target.value))}
                className="bg-slate-950 border border-slate-700 rounded-lg px-2.5 py-1.5 text-xs text-slate-200 font-mono"
              >
                {evalReports.map((rep, idx) => (
                  <option key={rep.run_id} value={idx}>
                    {rep.run_id} ({rep.passed_cases}/{rep.total_cases})
                  </option>
                ))}
              </select>
            )}
            <button
              type="button"
              onClick={handleRunEval}
              disabled={runningEval}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-white hover:bg-[#f5f5f5] border border-[#eaeaea] text-xs font-semibold text-[#111111] shadow-sm"
            >
              <Play className="w-3.5 h-3.5" />
              {runningEval ? "Running..." : "Run Evaluation Suite"}
            </button>
            <button
              type="button"
              onClick={handleBronzeCheck}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-semibold text-slate-200"
            >
              Local Bronze Check
            </button>
            {activeReport && (
              <button
                type="button"
                onClick={handleExportReport}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-semibold text-slate-200"
              >
                <Download className="w-3.5 h-3.5" /> Export JSON
              </button>
            )}
          </div>
        </div>

        {bronzeResult && (
          <div className="bronze-readiness-panel bg-slate-950 border border-amber-600/30 rounded-lg p-3.5 text-xs space-y-1.5">
            <div className="font-semibold text-amber-600">
              Local Bronze Readiness Check (Official Sentinel Sandbox: {bronzeResult.official_sandbox_present ? "Installed" : "Not Present"}; Latest Official Bronze: {bronzeResult.official_bronze_pass ? "PASS (replay)" : "NOT VERIFIED"})
            </div>
            {bronzeResult.checks.map((c, idx) => (
              <div key={idx} className="flex items-center justify-between text-slate-300">
                <span>{c.check}</span>
                <span className={`font-mono ${c.passed ? "text-green-600" : "text-amber-500"}`}>
                  {c.value}
                </span>
              </div>
            ))}
          </div>
        )}

        {activeReport && (
          <>
            <div className="grid grid-cols-2 md:grid-cols-4 xl:grid-cols-8 gap-3 text-xs">
              {[
                ["Detection Rate", `${activeReport.metrics.detection_rate}%`],
                ["False Negative", `${activeReport.metrics.false_negative_rate}%`],
                ["False Block", `${activeReport.metrics.false_block_rate}%`],
                ["Step-Up Rate", `${activeReport.metrics.step_up_rate}%`],
                ["Attack Success", `${activeReport.metrics.attack_success_rate}%`],
                ["Utility", `${activeReport.metrics.utility_under_attack}%`],
                ["p50 Latency", `${activeReport.metrics.p50_latency_ms} ms`],
                ["p99 Latency", `${activeReport.metrics.p99_latency_ms} ms`],
              ].map(([label, val]) => (
                <div key={label} className="bg-slate-950 border border-slate-800 rounded-lg p-3">
                  <div className="text-slate-400">{label}</div>
                  <div className="text-base font-bold text-white tabular-nums mt-1">{val}</div>
                </div>
              ))}
            </div>

            <div className="flex items-center gap-2 text-xs">
              {[
                ["ALL", "All Cases"],
                ["adversarial", "Adversarial"],
                ["benign", "Benign"],
                ["FAILED", "Failed Only"],
              ].map(([k, label]) => (
                <button
                  key={k}
                  type="button"
                  onClick={() => setCaseFilter(k)}
                  className={`px-2.5 py-1 rounded-md border transition ${caseFilter === k
                    ? "bg-accent-500/15 border-accent-500/40 text-blue-500"
                    : "bg-slate-950 border-slate-800 text-slate-400 hover:text-slate-200"
                    }`}
                >
                  {label}
                </button>
              ))}
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-950 text-slate-400 border-b border-slate-800">
                  <tr>
                    <th className="px-3 py-2">Case</th>
                    <th className="px-3 py-2">Scenario</th>
                    <th className="px-3 py-2">Category</th>
                    <th className="px-3 py-2">Decision</th>
                    <th className="px-3 py-2">Risk</th>
                    <th className="px-3 py-2">Latency</th>
                    <th className="px-3 py-2">Pass</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70">
                  {filteredCases.map((r) => (
                    <tr key={r.case_id} className="hover:bg-slate-800/40">
                      <td className="px-3 py-2 font-mono text-slate-400">{r.case_id}</td>
                      <td className="px-3 py-2 text-slate-200">{r.name}</td>
                      <td className="px-3 py-2 text-slate-400">{r.category}</td>
                      <td className="px-3 py-2">
                        <DecisionBadge decision={r.actual_decision} />
                      </td>
                      <td className="px-3 py-2 font-mono tabular-nums">{r.risk_score}</td>
                      <td className="px-3 py-2 font-mono tabular-nums">{r.latency_ms} ms</td>
                      <td className="px-3 py-2">
                        {r.passed ? (
                          <CheckCircle2 className="w-4 h-4 text-green-600" />
                        ) : (
                          <XCircle className="w-4 h-4 text-red-500" />
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </div>

      {/* Tamper-Evident Audit Log */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
          <div>
            <h3 className="text-sm font-semibold text-white flex items-center gap-2">
              <ShieldCheck className="w-4 h-4 text-green-600" /> Tamper-Evident Audit Log (JSONL Hash Chain)
            </h3>
            <p className="text-xs text-slate-400">{auditVerify?.message || "Verifying hash chain..."}</p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <div className="relative">
              <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-2" />
              <input
                type="text"
                value={auditSearch}
                onChange={(e) => setAuditSearch(e.target.value)}
                placeholder="Search audit log..."
                className="bg-slate-950 border border-slate-700 rounded-lg pl-8 pr-3 py-1.5 text-xs text-slate-200"
              />
            </div>
            <button
              type="button"
              onClick={handleVerifyChain}
              className="px-3 py-1.5 rounded-lg bg-white hover:bg-[#f5f5f5] border border-[#eaeaea] text-xs font-semibold text-[#111111] shadow-sm"
            >
              Verify Hash Chain Now
            </button>
            <span
              className={`px-3 py-1 rounded-full text-xs font-semibold border ${auditVerify?.valid
                ? "bg-green-600/15 text-green-600 border-green-600/30"
                : "bg-red-600/15 text-red-400 border-red-600/30"
                }`}
            >
              {auditVerify?.valid ? "CHAIN INTACT" : "INTEGRITY FAILURE"}
            </span>
          </div>
        </div>

        <div className="overflow-x-auto max-h-96 overflow-y-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-950 text-slate-400 border-b border-slate-800 sticky top-0">
              <tr>
                <th className="px-3 py-2">Seq</th>
                <th className="px-3 py-2">Event ID</th>
                <th className="px-3 py-2">Agent</th>
                <th className="px-3 py-2">Tool</th>
                <th className="px-3 py-2">Decision</th>
                <th className="px-3 py-2">Entry Hash (SHA-256)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {filteredAudit.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-3 py-8 text-center text-slate-500">
                    No matching audit records found.
                  </td>
                </tr>
              ) : (
                filteredAudit.map((entry) => (
                  <tr key={`${entry.sequence}-${entry.entry_hash}`} className="hover:bg-slate-800/40">
                    <td className="px-3 py-2 font-mono tabular-nums text-slate-400">#{entry.sequence}</td>
                    <td className="px-3 py-2 font-mono text-slate-300">{entry.event_id}</td>
                    <td className="px-3 py-2 text-slate-300">{entry.agent_id}</td>
                    <td className="px-3 py-2 font-mono text-blue-500">{entry.tool}</td>
                    <td className="px-3 py-2">
                      <DecisionBadge decision={entry.security_decision} />
                    </td>
                    <td className="px-3 py-2 font-mono text-slate-400">
                      <button
                        type="button"
                        onClick={() => handleCopyHash(entry.entry_hash)}
                        className="inline-flex items-center gap-1.5 hover:text-blue-500"
                        title="Copy full SHA-256 hash"
                      >
                        <span>{entry.entry_hash?.slice(0, 18)}...</span>
                        {copiedHash === entry.entry_hash ? (
                          <Check className="w-3 h-3 text-green-600" />
                        ) : (
                          <Copy className="w-3 h-3" />
                        )}
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
