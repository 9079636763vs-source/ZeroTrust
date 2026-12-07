import React, { useState } from "react";
import { Check, X, ShieldCheck, ChevronDown, ChevronRight } from "lucide-react";
import { api } from "../api/client";

export default function ApprovalsTab({ approvals, onReviewed, onNotify }) {
  const [comment, setComment] = useState("");
  const [busyId, setBusyId] = useState(null);
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [expandedId, setExpandedId] = useState(null);
  const [error, setError] = useState("");

  const handleReview = async (eventId, approved) => {
    setBusyId(eventId);
    setError("");
    try {
      const res = await api.reviewApproval(eventId, {
        reviewer_id: "soc-analyst-01",
        reviewer_role: "SOC Lead",
        approved,
        comment: comment || (approved ? "Verified and approved in SOC" : "Rejected by SOC reviewer"),
      });
      setComment("");
      onNotify?.(
        approved
          ? `Step-up ${eventId} approved (${res.execution_status}).`
          : `Step-up ${eventId} rejected.`
      );
      onReviewed();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyId(null);
    }
  };

  const filtered = approvals.filter((a) =>
    statusFilter === "ALL" ? true : a.status === statusFilter
  );

  return (
    <div className="space-y-4">
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3 mb-4">
          <div>
            <h3 className="text-sm font-semibold text-white flex items-center gap-2">
              <ShieldCheck className="w-4 h-4 text-amber-500" /> Step-Up Validation Queue
            </h3>
            <p className="text-xs text-slate-400 mt-0.5">
              Approvals trigger full identity &amp; policy revalidation before mock tool execution.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <div className="flex rounded-lg bg-slate-950 border border-slate-800 p-0.5 text-xs">
              {["ALL", "PENDING", "APPROVED", "REJECTED"].map((st) => (
                <button
                  key={st}
                  type="button"
                  onClick={() => setStatusFilter(st)}
                  className={`px-2.5 py-1 rounded-md font-medium transition ${
                    statusFilter === st
                      ? "bg-accent-500/20 text-blue-500"
                      : "text-slate-400 hover:text-slate-200"
                  }`}
                >
                  {st}
                </button>
              ))}
            </div>
            <input
              type="text"
              value={comment}
              onChange={(e) => setComment(e.target.value)}
              placeholder="Reviewer comment..."
              className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-slate-200 w-full sm:w-64"
            />
          </div>
        </div>

        {error && (
          <div className="mb-3 p-3 rounded bg-red-600/15 border border-red-600/30 text-xs text-red-400">
            {error}
          </div>
        )}

        {filtered.length === 0 ? (
          <div className="text-xs text-slate-500 py-12 text-center">
            No {statusFilter === "ALL" ? "" : statusFilter.toLowerCase()} step-up validation requests found.
          </div>
        ) : (
          <div className="space-y-3">
            {filtered.map((item) => {
              const isExpanded = expandedId === item.event_id;
              let parsedReq = null;
              try {
                parsedReq = JSON.parse(item.request_json);
              } catch {
                // ignore
              }
              return (
                <div
                  key={item.event_id}
                  className="bg-slate-950 border border-slate-800 rounded-lg p-4 space-y-3"
                >
                  <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
                    <div className="space-y-1 text-xs">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-mono text-slate-400">{item.event_id}</span>
                        <span
                          className={`px-2 py-0.5 rounded font-semibold text-[11px] ${
                            item.status === "PENDING"
                              ? "bg-amber-600/15 text-amber-600 border border-amber-600/30"
                              : item.status === "APPROVED"
                              ? "bg-green-600/15 text-green-600 border border-green-600/30"
                              : "bg-red-600/15 text-red-400 border border-red-600/30"
                          }`}
                        >
                          {item.status}
                        </span>
                        <span className="font-mono tabular-nums text-slate-400">
                          Risk: {item.risk_score}/100
                        </span>
                        <button
                          type="button"
                          onClick={() => setExpandedId(isExpanded ? null : item.event_id)}
                          className="inline-flex items-center gap-1 text-blue-600 hover:text-blue-500"
                        >
                          {isExpanded ? (
                            <ChevronDown className="w-3.5 h-3.5" />
                          ) : (
                            <ChevronRight className="w-3.5 h-3.5" />
                          )}
                          Payload
                        </button>
                      </div>
                      <div className="text-slate-200 font-medium text-[13px]">
                        {item.agent_id} → <span className="font-mono text-blue-500">{item.tool_name}</span> on{" "}
                        <span className="font-mono">{item.resource_id}</span>
                      </div>
                      <div className="text-slate-400">{item.reason}</div>
                      {item.reviewed_at && (
                        <div className="text-slate-500">
                          Reviewed by {item.reviewer_id} ({new Date(item.reviewed_at).toLocaleString()}):{" "}
                          {item.review_comment}
                        </div>
                      )}
                    </div>

                    {item.status === "PENDING" && (
                      <div className="flex items-center gap-2 shrink-0">
                        <button
                          disabled={busyId === item.event_id}
                          onClick={() => handleReview(item.event_id, true)}
                          className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-green-600 hover:bg-green-600 disabled:opacity-50 text-xs font-semibold text-white transition"
                        >
                          <Check className="w-3.5 h-3.5" /> Approve &amp; Revalidate
                        </button>
                        <button
                          disabled={busyId === item.event_id}
                          onClick={() => handleReview(item.event_id, false)}
                          className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-rose-600 hover:bg-red-600 disabled:opacity-50 text-xs font-semibold text-white transition"
                        >
                          <X className="w-3.5 h-3.5" /> Reject
                        </button>
                      </div>
                    )}
                  </div>

                  {isExpanded && parsedReq && (
                    <pre className="p-3 rounded bg-slate-900 border border-slate-800 text-[11px] font-mono text-slate-300 overflow-x-auto">
                      {JSON.stringify(parsedReq, null, 2)}
                    </pre>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
