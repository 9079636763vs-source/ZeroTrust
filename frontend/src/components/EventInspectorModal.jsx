import React, { useState } from "react";
import { X, ShieldAlert, CheckCircle2, Info, FileText, Copy, RotateCcw, Check } from "lucide-react";
import { ClassificationBadge, DecisionBadge, RiskBar } from "./Badges";

export default function EventInspectorModal({ event, onClose, onReplay }) {
  const [tab, setTab] = useState("analysis");
  const [copied, setCopied] = useState(false);

  if (!event) return null;
  const exp = event.explanation || {};

  const handleCopyJson = () => {
    navigator.clipboard?.writeText(JSON.stringify(event, null, 2));
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  return (
    <div
      className="fixed inset-0 z-50 bg-black/75 backdrop-blur-xs flex items-center justify-center p-4"
      onClick={onClose}
    >
      <div
        className="bg-slate-900 border border-slate-700/80 rounded-xl max-w-3xl w-full max-h-[90vh] overflow-hidden flex flex-col shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-800 bg-slate-900">
          <div>
            <div className="flex items-center gap-2">
              <span className="text-xs font-mono text-blue-600">{event.event_id}</span>
              <span className="text-xs text-slate-500">·</span>
              <span className="text-xs font-mono tabular-nums text-slate-400">
                {new Date(event.timestamp).toLocaleString()}
              </span>
            </div>
            <h3 className="text-base font-semibold text-white mt-0.5">Security Event Inspector</h3>
          </div>
          <div className="flex items-center gap-2">
            {onReplay && (
              <button
                onClick={() => {
                  onReplay(event);
                  onClose();
                }}
                className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-medium text-blue-500 transition"
              >
                <RotateCcw className="w-3.5 h-3.5" /> Replay in Simulator
              </button>
            )}
            <button
              onClick={handleCopyJson}
              className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-medium text-slate-200 transition"
            >
              {copied ? <Check className="w-3.5 h-3.5 text-green-600" /> : <Copy className="w-3.5 h-3.5" />}
              {copied ? "Copied" : "Copy JSON"}
            </button>
            <button
              onClick={onClose}
              className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* Sub-tabs */}
        <div className="px-6 pt-3 border-b border-slate-800 flex gap-4 text-xs font-medium bg-slate-950/40">
          {[
            ["analysis", "Plain-English Analysis"],
            ["signals", `Signals & Policies (${event.triggered_signals?.length || 0})`],
            ["raw", "Raw Event Payload"],
          ].map(([id, label]) => (
            <button
              key={id}
              onClick={() => setTab(id)}
              className={`pb-2.5 border-b-2 transition ${
                tab === id
                  ? "border-accent-400 text-blue-500"
                  : "border-transparent text-slate-400 hover:text-slate-200"
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        <div className="p-6 space-y-5 text-[13px] overflow-y-auto">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 bg-slate-950 p-4 rounded-lg border border-slate-800">
            <div>
              <p className="text-[11px] uppercase tracking-wider text-slate-400 mb-1">Decision</p>
              <DecisionBadge decision={event.decision} />
            </div>
            <div>
              <p className="text-[11px] uppercase tracking-wider text-slate-400 mb-1">Classification</p>
              <ClassificationBadge level={event.resource_classification} />
            </div>
            <div>
              <p className="text-[11px] uppercase tracking-wider text-slate-400 mb-1">Risk Score</p>
              <RiskBar score={event.risk_score} />
            </div>
            <div>
              <p className="text-[11px] uppercase tracking-wider text-slate-400 mb-1">Execution / Latency</p>
              <span className="text-xs font-mono tabular-nums text-slate-200">
                {event.execution_status} · {event.latency_ms} ms
              </span>
            </div>
          </div>

          {tab === "analysis" && (
            <>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="bg-slate-950 p-4 rounded-lg border border-slate-800">
                  <h4 className="text-[11px] uppercase tracking-wider text-slate-400 mb-2 flex items-center gap-1.5 font-semibold">
                    <Info className="w-3.5 h-3.5 text-blue-600" /> What Happened
                  </h4>
                  <p className="text-slate-200 leading-relaxed mb-2">{exp.what_agent_tried || event.reason}</p>
                  <p className="text-slate-400 text-xs">{exp.target_resource_info}</p>
                </div>
                <div className="bg-slate-950 p-4 rounded-lg border border-slate-800">
                  <h4 className="text-[11px] uppercase tracking-wider text-slate-400 mb-2 flex items-center gap-1.5 font-semibold">
                    <FileText className="w-3.5 h-3.5 text-blue-600" /> Why This Decision
                  </h4>
                  <p className="text-slate-200 leading-relaxed mb-2">{exp.decision_reasoning || event.reason}</p>
                  <p className="text-xs text-blue-500">Next: {exp.next_steps || event.suggested_remediation}</p>
                </div>
              </div>

              {event.execution_result && (
                <div className="bg-slate-950 p-4 rounded-lg border border-slate-800">
                  <h4 className="text-[11px] uppercase tracking-wider text-slate-400 mb-2 font-semibold">
                    Simulated Tool Output
                  </h4>
                  <pre className="text-xs font-mono text-green-600 overflow-x-auto leading-relaxed">
                    {JSON.stringify(event.execution_result, null, 2)}
                  </pre>
                </div>
              )}
            </>
          )}

          {tab === "signals" && (
            <>
              <div className="bg-slate-950 p-4 rounded-lg border border-slate-800">
                <h4 className="text-[11px] uppercase tracking-wider text-slate-400 mb-2.5 flex items-center gap-1.5 font-semibold">
                  <ShieldAlert className="w-3.5 h-3.5 text-amber-500" /> Triggered Threat Signals
                </h4>
                {event.triggered_signals && event.triggered_signals.length > 0 ? (
                  <ul className="space-y-2">
                    {event.triggered_signals.map((sig, i) => (
                      <li key={i} className="p-3 rounded bg-slate-900 border border-slate-800">
                        <div className="flex items-center justify-between">
                          <span className="font-semibold text-amber-600 text-xs">
                            [{sig.severity}] {sig.category}
                          </span>
                          <span className="text-xs font-mono tabular-nums text-slate-400">
                            +{sig.score_impact} risk
                          </span>
                        </div>
                        <p className="text-slate-300 text-xs mt-1">{sig.description}</p>
                        <p className="text-slate-500 text-xs font-mono mt-1">{sig.evidence}</p>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-slate-400 text-xs flex items-center gap-1.5">
                    <CheckCircle2 className="w-4 h-4 text-green-600" /> No threat signals triggered.
                  </p>
                )}
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="bg-slate-950 p-4 rounded-lg border border-slate-800">
                  <h4 className="text-[11px] uppercase tracking-wider text-slate-400 mb-2 font-semibold">
                    Checks Performed
                  </h4>
                  <ul className="list-disc list-inside text-xs text-slate-300 space-y-1.5">
                    {(exp.checks_performed || []).map((c, idx) => (
                      <li key={idx}>{c}</li>
                    ))}
                  </ul>
                </div>
                <div className="bg-slate-950 p-4 rounded-lg border border-slate-800">
                  <h4 className="text-[11px] uppercase tracking-wider text-slate-400 mb-2 font-semibold">
                    Applied Policies
                  </h4>
                  <ul className="list-disc list-inside text-xs text-slate-300 space-y-1.5">
                    {(exp.applied_policies_plain || []).map((p, idx) => (
                      <li key={idx}>{p}</li>
                    ))}
                  </ul>
                </div>
              </div>
            </>
          )}

          {tab === "raw" && (
            <div className="bg-slate-950 p-4 rounded-lg border border-slate-800">
              <pre className="text-xs font-mono text-slate-300 overflow-x-auto leading-relaxed">
                {JSON.stringify(event, null, 2)}
              </pre>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
