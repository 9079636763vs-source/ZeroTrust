const API_BASE = import.meta.env.VITE_API_BASE || "/api";
const TOKEN_KEY = "zt_dashboard_access_token";

export function getAccessToken() { return sessionStorage.getItem(TOKEN_KEY); }
export function setAccessToken(token) { if (token) sessionStorage.setItem(TOKEN_KEY, token); }
export function clearAccessToken() { sessionStorage.removeItem(TOKEN_KEY); }

async function request(path, options = {}) {
  const token = getAccessToken();
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const data = await res.json();
      detail = data.detail || JSON.stringify(data);
    } catch {
      // ignore
    }
    if (res.status === 401 && token && path !== "/auth/login") {
      clearAccessToken();
      window.dispatchEvent(new Event("zt:session-expired"));
    }
    throw new Error(detail);
  }
  return res.json();
}

export const api = {
  login: (username, password) => request("/auth/login", { method: "POST", body: JSON.stringify({ username, password }) }),
  logout: () => request("/auth/logout", { method: "POST", body: "{}" }),
  getHealth: () => request("/health"),
  getMetrics: () => request("/dashboard/metrics"),
  getEvents: (params = {}) => {
    const qs = new URLSearchParams();
    if (params.limit) qs.set("limit", params.limit);
    if (params.decision) qs.set("decision", params.decision);
    if (params.agent_id) qs.set("agent_id", params.agent_id);
    const s = qs.toString();
    return request(`/broker/events${s ? `?${s}` : ""}`);
  },
  getThreats: () => request("/threats"),
  getAgents: () => request("/agents"),
  setAgentStatus: (agentId, status) =>
    request(`/agents/${agentId}/status`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    }),
  getTools: () => request("/tools"),
  getResources: () => request("/resources"),
  getScenarios: () => request("/broker/scenarios"),
  submitRequest: (payload) =>
    request("/broker/request", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getApprovals: (status) =>
    request(`/approvals${status ? `?status=${encodeURIComponent(status)}` : ""}`),
  reviewApproval: (eventId, payload) =>
    request(`/approvals/${eventId}/review`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getPolicies: () => request("/policies"),
  updatePolicy: (filename, content) =>
    request("/policies", {
      method: "PUT",
      body: JSON.stringify({ filename, content }),
    }),
  getAuditLogs: (limit = 200) => request(`/audit/logs?limit=${limit}`),
  verifyAudit: () => request("/audit/verify"),
  runEvaluation: () => request("/evaluation/run", { method: "POST" }),
  getEvaluationReports: () => request("/evaluation/reports"),
  runBronzeCheck: () => request("/evaluation/bronze-check", { method: "POST" }),
};
