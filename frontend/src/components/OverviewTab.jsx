import React, { useState } from "react";
import {
  Activity,
  CheckCircle,
  Eye,
  Clock,
  ShieldX,
  AlertTriangle,
  Search,
  ArrowUpDown,
  FilterX,
} from "lucide-react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  PieChart,
  Pie,
  Cell,
} from "recharts";
import { ClassificationBadge, DecisionBadge, RiskBar } from "./Badges";

const DECISION_COLORS = {
  ALLOW: "#137333",
  "ALLOW WITH MONITORING": "#1557b0",
  "STEP-UP VALIDATION": "#8a4b00",
  BLOCK: "#b3261e",
};

export default function OverviewTab({
  metrics,
  events,
  searchQuery,
  setSearchQuery,
  decisionFilter,
  setDecisionFilter,
  onInspectEvent,
  onNavigateTab,
}) {
  const [sortBy, setSortBy] = useState("timestamp");
  const [sortAsc, setSortAsc] = useState(false);
  const [threatsOnly, setThreatsOnly] = useState(false);

  const s = metrics?.summary || {};
  const charts = metrics?.charts || {};
  const hasActivity = (s.total_requests ?? 0) > 0;

  const cards = [
    {
      label: "Total Requests",
      value: s.total_requests ?? 0,
      icon: Activity,
      color: "text-blue-600",
      onClick: () => {
        setDecisionFilter("");
        setThreatsOnly(false);
      },
      active: !decisionFilter && !threatsOnly,
    },
    {
      label: "Allowed",
      value: s.allowed_requests ?? 0,
      icon: CheckCircle,
      color: "text-green-600",
      onClick: () => {
        setThreatsOnly(false);
        setDecisionFilter(decisionFilter === "ALLOW" ? "" : "ALLOW");
      },
      active: decisionFilter === "ALLOW",
    },
    {
      label: "Monitored",
      value: s.monitored_requests ?? 0,
      icon: Eye,
      color: "text-blue-600",
      onClick: () => {
        setThreatsOnly(false);
        setDecisionFilter(decisionFilter === "ALLOW WITH MONITORING" ? "" : "ALLOW WITH MONITORING");
      },
      active: decisionFilter === "ALLOW WITH MONITORING",
    },
    {
      label: "Pending Validation",
      value: s.pending_validations ?? 0,
      icon: Clock,
      color: "text-amber-600",
      onClick: () => onNavigateTab?.("approvals"),
      active: false,
      hint: "Open queue →",
    },
    {
      label: "Blocked",
      value: s.blocked_requests ?? 0,
      icon: ShieldX,
      color: "text-red-600",
      onClick: () => {
        setThreatsOnly(false);
        setDecisionFilter(decisionFilter === "BLOCK" ? "" : "BLOCK");
      },
      active: decisionFilter === "BLOCK",
    },
    {
      label: "Threat Alerts",
      value: s.threat_alerts ?? 0,
      icon: AlertTriangle,
      color: "text-orange-600",
      onClick: () => {
        setDecisionFilter("");
        setThreatsOnly((v) => !v);
      },
      active: threatsOnly,
    },
  ];

  const handleSort = (field) => {
    if (sortBy === field) {
      setSortAsc((prev) => !prev);
    } else {
      setSortBy(field);
      setSortAsc(false);
    }
  };

  const filteredEvents = events
    .filter((e) => {
      if (decisionFilter && e.decision !== decisionFilter) return false;
      if (threatsOnly && (!e.triggered_signals || e.triggered_signals.length === 0)) return false;
      if (!searchQuery.trim()) return true;
      const q = searchQuery.toLowerCase();
      return (
        e.event_id.toLowerCase().includes(q) ||
        e.agent_role.toLowerCase().includes(q) ||
        e.tool_name.toLowerCase().includes(q) ||
        e.resource_name.toLowerCase().includes(q)
      );
    })
    .sort((a, b) => {
      let cmp = 0;
      if (sortBy === "risk_score") {
        cmp = a.risk_score - b.risk_score;
      } else {
        cmp = new Date(a.timestamp).getTime() - new Date(b.timestamp).getTime();
      }
      return sortAsc ? cmp : -cmp;
    });

  return (
    <div className="space-y-6">
      {/* Interactive KPI Cards */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
        {cards.map((c) => {
          const Icon = c.icon;
          return (
            <button
              key={c.label}
              type="button"
              onClick={c.onClick}
              className="metric-card"
            >
              <div className="flex items-center justify-between text-slate-400 text-xs font-medium">
                <span>{c.label}</span>
                <Icon className="w-6 h-6 rounded-full" />
              </div>
              <div className="flex items-baseline justify-between mt-2.5">
                <div className="text-2xl font-bold text-white tabular-nums tracking-tight">
                  {c.value}
                </div>
                {c.hint && <span className="text-[11px] text-amber-600/90">{c.hint}</span>}
              </div>
            </button>
          );
        })}
      </div>

      {!hasActivity && (
        <section className="rounded-xl border border-blue-200 bg-blue-50 p-5 text-slate-800">
          <h3 className="text-sm font-semibold">No security activity yet</h3>
          <p className="mt-1 text-sm text-slate-600">
            Run a simulated request to see decisions, risk charts, and events appear here.
          </p>
          <button
            type="button"
            onClick={() => onNavigateTab?.("simulator")}
            className="btn-primary mt-4"
          >
            Open request simulator
          </button>
        </section>
      )}

      {/* Analytics Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="bg-slate-900 border border-gray-800 rounded-xl p-4">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-semibold text-slate-100">Request Decisions</h3>
            <span className="text-[11px] text-slate-500">Click slice or legend to filter</span>
          </div>
          {hasActivity ? <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={charts.decisions || []}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  innerRadius={0}
                  outerRadius={82}
                  paddingAngle={1.5}
                  stroke="#ffffff"
                  strokeWidth={3}
                  isAnimationActive={true}
                  animationDuration={900}
                  animationEasing="ease-out"
                  style={{ cursor: "pointer", transition: "opacity 180ms ease" }}
                >
                  {(charts.decisions || []).map((entry) => (
                    <Cell key={entry.name} fill={DECISION_COLORS[entry.name] || "#64748b"} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#ffffff",
                    borderColor: "#eaeaea",
                    color: "#111111",
                    fontSize: "12px",
                  }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div> : <div className="h-52 flex items-center justify-center text-slate-500">Run a request to see decision data.</div>}

          <div className="flex flex-wrap gap-2 justify-center text-xs text-slate-300 mt-1">
            {(charts.decisions || []).map((d) => (
              <button
                key={d.name}
                type="button"
                onClick={() => {
                  setDecisionFilter(d.name);
                }}
                className={`flex items-center gap-1.5 px-2 py-0.5 rounded border transition ${decisionFilter === d.name ? "border-blue-600 bg-slate-800 text-white" : "border-transparent hover:bg-slate-800/60"}`}
              >
                <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: DECISION_COLORS[d.name] || "#64748b" }} />
                <span className="tabular-nums">{d.name}</span>
              </button>
            ))}
          </div>
        </div>

        <div className="bg-slate-900 border border-gray-800 rounded-xl p-4">
          <h3 className="text-sm font-semibold text-slate-100 mb-3">Risk Score Distribution</h3>
          {hasActivity ? <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={charts.risk_distribution || []}>
                <XAxis dataKey="name" stroke="#94a3b8" fontSize={11} />
                <YAxis stroke="#94a3b8" fontSize={11} allowDecimals={false} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#ffffff",
                    borderColor: "#eaeaea",
                    color: "#111111",
                    fontSize: "12px",
                  }}
                />
                <Bar dataKey="value" fill="#818cf8" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div> : <div className="h-60 flex items-center justify-center text-slate-500">Risk scores will appear after the first request.</div>}
        </div>

        <div className="bg-slate-900 border border-gray-800 rounded-xl p-4">
          <h3 className="text-sm font-semibold text-slate-100 mb-3">Agent Activity</h3>
          {hasActivity ? <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={charts.agent_activity || []} layout="vertical">
                <XAxis type="number" stroke="#94a3b8" fontSize={11} allowDecimals={false} />
                <YAxis type="category" dataKey="name" stroke="#94a3b8" fontSize={11} width={150} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#ffffff",
                    borderColor: "#eaeaea",
                    color: "#111111",
                    fontSize: "12px",
                  }}
                />
                <Bar dataKey="value" fill="#818cf8" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div> : <div className="h-56 flex items-center justify-center text-slate-500">Agent activity will appear after the first request.</div>}
        </div>

        <div className="bg-slate-900 border border-gray-800 rounded-xl p-4">
          <h3 className="text-sm font-semibold text-slate-100 mb-3">Detected Threat Categories</h3>
          {charts.threat_categories && charts.threat_categories.length > 0 ? (
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={charts.threat_categories} layout="vertical">
                  <XAxis type="number" stroke="#94a3b8" fontSize={11} allowDecimals={false} />
                  <YAxis type="category" dataKey="name" stroke="#94a3b8" fontSize={11} width={165} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#ffffff",
                      borderColor: "#eaeaea",
                      color: "#111111",
                      fontSize: "12px",
                    }}
                  />
                  <Bar dataKey="value" fill="#fb7185" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="h-56 flex items-center justify-center text-slate-500">
              No threat signals recorded yet.
            </div>
          )}
        </div>
      </div>

      {/* Live Security Events Table */}
      <div className="bg-slate-900 border border-gray-800 rounded-xl overflow-hidden">
        <div className="p-4 border-b border-gray-800 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <h3 className="text-sm font-semibold text-white">Live Security Events</h3>
            <span className="text-xs font-mono tabular-nums text-slate-400">
              ({filteredEvents.length} shown)
            </span>
            <button
              type="button"
              onClick={() => {
                setDecisionFilter("");
                setThreatsOnly(false);
                setSearchQuery("");
              }}
              className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-gray-100 border border-gray-600 text-xs text-blue-600 hover:bg-gray-200"
            >
              <FilterX className="w-3 h-3 text-gray-500" />
              Clear filters
            </button>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <div className="relative">
              <Search className="w-4 h-4 text-slate-400 absolute left-2.5 top-2" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Filter by agent, tool, resource..."
                className="bg-slate-950 border border-gray-700 rounded-lg pl-8 pr-3 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-blue-600"
              />
            </div>
            <select
              value={decisionFilter}
              onChange={(e) => setDecisionFilter(e.target.value)}
              className="bg-slate-950 border border-gray-700 rounded-lg px-2.5 py-1.5 text-xs text-slate-200"
            >
              <option value="">All Decisions</option>
              <option value="ALLOW">ALLOW</option>
              <option value="ALLOW WITH MONITORING">ALLOW WITH MONITORING</option>
              <option value="STEP-UP VALIDATION">STEP-UP VALIDATION</option>
              <option value="BLOCK">BLOCK</option>
            </select>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-[13px]">
            <thead className="bg-slate-950 text-slate-400 border-b border-gray-800 sticky top-0">
              <tr>
                <th className="px-4 py-3">
                  <button
                    type="button"
                    onClick={() => handleSort("timestamp")}
                    className="inline-flex items-center gap-1 hover:text-slate-200"
                  >
                    Time <ArrowUpDown className="w-3 h-3" />
                  </button>
                </th>
                <th className="px-4 py-3">Agent</th>
                <th className="px-4 py-3">Tool</th>
                <th className="px-4 py-3">Resource</th>
                <th className="px-4 py-3">
                  <button
                    type="button"
                    onClick={() => handleSort("risk_score")}
                    className="inline-flex items-center gap-1 hover:text-slate-200"
                  >
                    Risk <ArrowUpDown className="w-3 h-3" />
                  </button>
                </th>
                <th className="px-4 py-3">Decision</th>
                <th className="px-4 py-3 text-right">Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {filteredEvents.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-4 py-10 text-center text-slate-500">
                    {events.length === 0 ? "No security events yet. Run a request in the simulator to get started." : "No security events match the current filter."}
                  </td>
                </tr>
              ) : (
                filteredEvents.slice(0, 50).map((evt) => (
                  <tr
                    key={evt.event_id}
                    onClick={() => onInspectEvent(evt)}
                    className="hover:bg-slate-850 cursor-pointer transition-colors"
                  >
                    <td className="px-4 py-3 font-mono text-slate-400 tabular-nums">
                      {new Date(evt.timestamp).toLocaleTimeString()}
                    </td>
                    <td className="px-4 py-3 text-slate-200 font-medium text-xs">{evt.agent_role}</td>
                    <td className="px-4 py-3 font-mono text-blue-500">{evt.tool_name}</td>
                    <td className="px-4 py-3 text-slate-300">{evt.resource_name}</td>
                    <td className="px-4 py-3">
                      <ClassificationBadge level={evt.resource_classification} />
                    </td>
                    <td className="px-4 py-3">
                      <RiskBar score={evt.risk_score} />
                    </td>
                    <td className="px-4 py-3">
                      <DecisionBadge decision={evt.decision} />
                    </td>
                    <td className="px-4 py-3 text-right">
                      <span className="text-xs text-blue-600 hover:text-blue-500 font-medium">
                        Inspect →
                      </span>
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
