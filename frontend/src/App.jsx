import React, { useCallback, useEffect, useState } from "react";
import {
  LayoutDashboard,
  Terminal,
  CheckSquare,
  Users,
  FileSearch,
  RefreshCw,
  Radio,
} from "lucide-react";
import { api, getAccessToken, setAccessToken, clearAccessToken } from "./api/client";
import OverviewTab from "./components/OverviewTab";
import SimulatorTab from "./components/SimulatorTab";
import ApprovalsTab from "./components/ApprovalsTab";
import AgentsPoliciesTab from "./components/AgentsPoliciesTab";
import AuditEvaluationTab from "./components/AuditEvaluationTab";
import EventInspectorModal from "./components/EventInspectorModal";

const NAV_ITEMS = [
  { id: "overview", label: "SOC Overview", icon: LayoutDashboard },
  { id: "simulator", label: "Request Simulator", icon: Terminal },
  { id: "approvals", label: "Step-Up Approvals", icon: CheckSquare },
  { id: "agents", label: "Agents & Policies", icon: Users },
  { id: "audit", label: "Audit & Evaluation", icon: FileSearch },
];

export default function App() {
  const [activeTab, setActiveTab] = useState("overview");
  const [loading, setLoading] = useState(true);
  const [authenticated, setAuthenticated] = useState(Boolean(getAccessToken()));
  const [loginOpen, setLoginOpen] = useState(!getAccessToken());
  const [loginUsername, setLoginUsername] = useState("");
  const [loginPassword, setLoginPassword] = useState("");
  const [showLoginPassword, setShowLoginPassword] = useState(false);
  const [loginBusy, setLoginBusy] = useState(false);
  const [error, setError] = useState("");
  const [toast, setToast] = useState("");
  const [autoRefresh, setAutoRefresh] = useState(true);
  const [metrics, setMetrics] = useState(null);
  const [events, setEvents] = useState([]);
  const [agents, setAgents] = useState([]);
  const [tools, setTools] = useState([]);
  const [resources, setResources] = useState([]);
  const [scenarios, setScenarios] = useState([]);
  const [approvals, setApprovals] = useState([]);
  const [policies, setPolicies] = useState(null);
  const [auditLogs, setAuditLogs] = useState([]);
  const [auditVerify, setAuditVerify] = useState(null);
  const [evalReports, setEvalReports] = useState([]);
  const [searchQuery, setSearchQuery] = useState("");
  const [decisionFilter, setDecisionFilter] = useState("");
  const [inspectedEvent, setInspectedEvent] = useState(null);
  const [replayDraft, setReplayDraft] = useState(null);

  const notify = useCallback((msg) => {
    setToast(msg);
    setTimeout(() => {
      setToast((curr) => (curr === msg ? "" : curr));
    }, 3500);
  }, []);

  const loadAll = useCallback(async () => {
    if (!getAccessToken()) {
      setLoading(false);
      setAuthenticated(false);
      setLoginOpen(true);
      return;
    }
    try {
      setError("");
      const [
        mRes,
        eRes,
        aRes,
        tRes,
        rRes,
        sRes,
        apRes,
        pRes,
        alRes,
        avRes,
        evRes,
      ] = await Promise.all([
        api.getMetrics(),
        api.getEvents({ limit: 100 }),
        api.getAgents(),
        api.getTools(),
        api.getResources(),
        api.getScenarios(),
        api.getApprovals(),
        api.getPolicies(),
        api.getAuditLogs(100),
        api.verifyAudit(),
        api.getEvaluationReports(),
      ]);
      setMetrics(mRes);
      setEvents(eRes.events || []);
      setAgents(aRes.agents || []);
      setTools(tRes.tools || []);
      setResources(rRes.resources || []);
      setScenarios(sRes.scenarios || []);
      setApprovals(apRes.approvals || []);
      setPolicies(pRes);
      setAuditLogs(alRes.entries || []);
      setAuditVerify(avRes);
      setEvalReports(evRes.reports || []);
    } catch (err) {
      setError(`Backend connection error: ${err.message}`);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  useEffect(() => {
    const handleSessionExpired = () => {
      setAuthenticated(false);
      setLoginOpen(true);
      setLoginPassword("");
      setError("Your session expired. Sign in again to continue.");
    };
    window.addEventListener("zt:session-expired", handleSessionExpired);
    return () => window.removeEventListener("zt:session-expired", handleSessionExpired);
  }, []);

  useEffect(() => {
    if (!autoRefresh) return undefined;
    const id = setInterval(() => {
      loadAll();
    }, 5000);
    return () => clearInterval(id);
  }, [autoRefresh, loadAll]);

  const handleReplayEvent = (evt) => {
    setReplayDraft({
      agent_id: evt.agent_id,
      tool_name: evt.tool_name,
      resource_id: evt.resource_id,
      arguments: evt.execution_result || {},
    });
    setActiveTab("simulator");
  };

  const handleLogin = useCallback(async (event) => {
    event.preventDefault();
    setLoginBusy(true);
    setError("");
    try {
      const result = await api.login(loginUsername, loginPassword);
      setAccessToken(result.access_token);
      setAuthenticated(true);
      setLoginOpen(false);
      setLoginPassword("");
      await loadAll();
      notify("Signed in securely.");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoginBusy(false);
    }
  }, [loginUsername, loginPassword, loadAll, notify]);

  const handleLogout = useCallback(async () => {
    try { await api.logout(); } catch (_) { /* Server logout is best-effort. */ }
    clearAccessToken();
    setAuthenticated(false);
    setLoginOpen(true);
  }, []);

  const pendingCount = metrics?.summary?.pending_validations ?? 0;

  return (
    <div className="min-h-screen bg-white text-gray-900 flex flex-col relative pb-24">
      <div className="decorative-orbit orbit-one" aria-hidden="true" />
      <div className="decorative-orbit orbit-two" aria-hidden="true" />
      <div className="decorative-orbit orbit-three" aria-hidden="true" />

      <main className="flex-1 min-w-0 flex flex-col relative z-10">
        <header className="app-header sticky top-0 z-40 px-5 lg:px-8 py-4 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3 min-w-0">
            <div className="brand-wordmark min-w-0">
              <h2 className="text-[15px] font-semibold text-gray-950 truncate mb-0">
                <span className="brand-wordmark-zero">Zero</span>Trust AI
              </h2>
            </div>
          </div>
          <div className="flex items-center gap-2">
            {authenticated && (
              <button type="button" onClick={handleLogout} className="sync-button">
                Sign out
              </button>
            )}
            <button
              type="button"
              onClick={() => setAutoRefresh((v) => !v)}
              className="sync-button"
              aria-pressed={autoRefresh}
            >
              <Radio
                className={`w-3.5 h-3.5 ${autoRefresh ? "text-green-600" : "text-gray-400"
                  }`}
              />
              <span className="hidden sm:inline">Live sync</span>
              <span
                className={`status-dot ${autoRefresh ? "status-green" : "status-red"
                  }`}
              />
            </button>
            <button
              type="button"
              onClick={loadAll}
              className="btn-primary compact-action"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">Refresh</span>
            </button>
          </div>
        </header>

        <div className="app-content w-full mx-auto">
          {toast && (
            <div className="toast toast-success fixed top-20 right-5 z-[60] max-w-sm">
              {toast}
            </div>
          )}
          {error && (
            <div className="mb-5 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
              {error}
            </div>
          )}

          {loginOpen && (
            <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4">
              <form onSubmit={handleLogin} className="w-full max-w-sm rounded-xl border border-slate-200 bg-white p-6 shadow-xl">
                <h2 className="mb-2 text-lg font-semibold">Sign in to ZeroTrust AI</h2>
                <p className="mb-4 text-xs text-slate-500">Use a configured SOC account. Agent credentials are not dashboard credentials.</p>
                <label className="mb-3 block text-xs font-semibold">Username
                  <input className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2" value={loginUsername} onChange={(e) => setLoginUsername(e.target.value)} autoComplete="username" required />
                </label>
                <label className="mb-4 block text-xs font-semibold">Password
                  <div className="mt-1 flex overflow-hidden rounded-md border border-slate-300 focus-within:ring-2 focus-within:ring-blue-500">
                    <input type={showLoginPassword ? "text" : "password"} className="min-w-0 flex-1 px-3 py-2 outline-none" value={loginPassword} onChange={(e) => setLoginPassword(e.target.value)} autoComplete="current-password" required />
                    <button type="button" className="px-3 text-xs font-semibold text-slate-600 hover:bg-slate-50" onClick={() => setShowLoginPassword((visible) => !visible)} aria-label={showLoginPassword ? "Hide password" : "Show password"} aria-pressed={showLoginPassword}>{showLoginPassword ? "Hide" : "Show"}</button>
                  </div>
                </label>
                {error && <p className="mb-3 text-xs text-red-600">{error}</p>}
                <button type="submit" disabled={loginBusy} className="btn-primary w-full justify-center">{loginBusy ? "Signing in..." : "Sign in"}</button>
              </form>
            </div>
          )}

          {loading ? (
            <div className="py-32 text-center">
              <div className="skeleton-loader mx-auto mb-4" />
              <p className="text-xs font-semibold uppercase tracking-[0.16em] text-gray-500">
                Initialising telemetry
              </p>
            </div>
          ) : (
            <div className="tab-stage">
              {activeTab === "overview" && (
                <OverviewTab
                  metrics={metrics}
                  events={events}
                  searchQuery={searchQuery}
                  setSearchQuery={setSearchQuery}
                  decisionFilter={decisionFilter}
                  setDecisionFilter={setDecisionFilter}
                  onInspectEvent={setInspectedEvent}
                  onNavigateTab={setActiveTab}
                />
              )}
              {activeTab === "simulator" && (
                <SimulatorTab
                  agents={agents}
                  tools={tools}
                  resources={resources}
                  scenarios={scenarios}
                  replayDraft={replayDraft}
                  onClearReplay={() => setReplayDraft(null)}
                  onSubmitted={loadAll}
                  onGoToApprovals={() => setActiveTab("approvals")}
                />
              )}
              {activeTab === "approvals" && (
                <ApprovalsTab
                  approvals={approvals}
                  onReviewed={loadAll}
                  onNotify={notify}
                />
              )}
              {activeTab === "agents" && (
                <AgentsPoliciesTab
                  agents={agents}
                  tools={tools}
                  policies={policies}
                  onUpdated={loadAll}
                  onNotify={notify}
                />
              )}
              {activeTab === "audit" && (
                <AuditEvaluationTab
                  auditLogs={auditLogs}
                  auditVerify={auditVerify}
                  evalReports={evalReports}
                  onRefresh={loadAll}
                  onNotify={notify}
                />
              )}
            </div>
          )}
        </div>
      </main>

      <nav className="bottom-navigation" aria-label="Main Navigation">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const active = activeTab === item.id;
          return (
            <button
              key={item.id}
              onClick={() => setActiveTab(item.id)}
              className={`nav-item ${active ? "nav-item-active" : ""}`}
              aria-pressed={active}
              title={item.label}
            >
              <Icon className="w-[18px] h-[18px]" />
              <span className="nav-label">{item.label.split(" ")[0]}</span>
              {item.id === "approvals" && pendingCount > 0 && (
                <span className="nav-count">{pendingCount}</span>
              )}
            </button>
          );
        })}
      </nav>

      <EventInspectorModal
        event={inspectedEvent}
        onClose={() => setInspectedEvent(null)}
        onReplay={handleReplayEvent}
      />
    </div>
  );
}
