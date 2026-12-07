import React, { useEffect, useState } from "react";
import { Save, Users, FileCode, RotateCcw, Wrench, Search } from "lucide-react";
import { api } from "../api/client";
import { ClassificationBadge } from "./Badges";

export default function AgentsPoliciesTab({ agents, tools, policies, onUpdated, onNotify }) {
  const [selectedFile, setSelectedFile] = useState("default_policies.yaml");
  const [yamlContent, setYamlContent] = useState("");
  const [statusMsg, setStatusMsg] = useState("");
  const [errorMsg, setErrorMsg] = useState("");
  const [toolSearch, setToolSearch] = useState("");
  const [toolCategory, setToolCategory] = useState("ALL");

  useEffect(() => {
    if (policies?.files?.[selectedFile]) {
      setYamlContent(policies.files[selectedFile]);
    }
  }, [policies, selectedFile]);

  const handleToggleAgent = async (agent) => {
    const next = agent.status === "ACTIVE" ? "SUSPENDED" : "ACTIVE";
    await api.setAgentStatus(agent.agent_id, next);
    onNotify?.(`${agent.role} status set to ${next}.`);
    onUpdated();
  };

  const handleResetYaml = () => {
    if (policies?.files?.[selectedFile]) {
      setYamlContent(policies.files[selectedFile]);
      setStatusMsg("Reverted editor to active runtime policy.");
      setErrorMsg("");
    }
  };

  const handleSavePolicy = async () => {
    setStatusMsg("");
    setErrorMsg("");
    try {
      const res = await api.updatePolicy(selectedFile, yamlContent);
      setStatusMsg(res.message);
      onNotify?.(res.message);
      onUpdated();
    } catch (err) {
      setErrorMsg(err.message);
    }
  };

  const categories = ["ALL", ...Array.from(new Set((tools || []).map((t) => t.category)))];
  const filteredTools = (tools || []).filter((t) => {
    if (toolCategory !== "ALL" && t.category !== toolCategory) return false;
    if (!toolSearch.trim()) return true;
    const q = toolSearch.toLowerCase();
    return t.name.toLowerCase().includes(q) || t.description.toLowerCase().includes(q);
  });

  const dirty = policies?.files?.[selectedFile] !== yamlContent;

  return (
    <div className="space-y-6">
      {/* Agents */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-sm font-semibold text-white flex items-center gap-2">
            <Users className="w-4 h-4 text-blue-600" /> Acme Global Simulated Agent Identities
          </h3>
          <span className="text-xs text-slate-400">Click status badge to suspend or reactivate an agent</span>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {agents.map((a) => (
            <div
              key={a.agent_id}
              className="bg-slate-950 border border-slate-800 rounded-lg p-4 space-y-3 text-xs"
            >
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="font-semibold text-white text-sm">{a.role}</div>
                  <div className="font-mono text-[11px] text-slate-400">{a.agent_id}</div>
                </div>
                <button
                  type="button"
                  onClick={() => handleToggleAgent(a)}
                  title="Toggle agent active/suspended status"
                  className={`px-2.5 py-0.5 rounded font-semibold text-[11px] border transition ${
                    a.status === "ACTIVE"
                      ? "bg-green-600/15 text-green-600 border-green-600/30 hover:bg-green-600/25"
                      : "bg-red-600/15 text-red-400 border-red-600/30 hover:bg-red-600/25"
                  }`}
                >
                  {a.status}
                </button>
              </div>
              <p className="text-slate-400 leading-relaxed">{a.description}</p>
              <div className="flex items-center justify-between text-slate-300 tabular-nums bg-slate-900 px-2.5 py-1.5 rounded border border-slate-800/80">
                <span>
                  Adaptive Trust: <strong className="text-blue-500">{a.trust_score}/100</strong>
                </span>
                <span>
                  Risk Delta: <strong>+{a.risk_adjustment}</strong>
                </span>
              </div>
              <div className="flex flex-wrap gap-1.5">
                {a.allowed_classifications.map((c) => (
                  <ClassificationBadge key={c} level={c} />
                ))}
              </div>
              <div>
                <div className="text-slate-500 mb-1">
                  Permitted Tools ({a.allowed_tools.length}):
                </div>
                <div className="flex flex-wrap gap-1 max-h-20 overflow-y-auto">
                  {a.allowed_tools.map((t) => (
                    <span
                      key={t}
                      className="px-1.5 py-0.5 rounded bg-slate-900 border border-slate-800 font-mono text-[10px] text-slate-300"
                    >
                      {t}
                    </span>
                  ))}
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Runtime YAML Policy Editor */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-3">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <h3 className="text-sm font-semibold text-white flex items-center gap-2">
              <FileCode className="w-4 h-4 text-blue-600" /> Runtime Policy Engine (YAML)
            </h3>
            {dirty && (
              <span className="px-2 py-0.5 rounded text-[11px] bg-amber-600/15 text-amber-600 border border-amber-600/30">
                Unsaved edits
              </span>
            )}
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <select
              value={selectedFile}
              onChange={(e) => setSelectedFile(e.target.value)}
              className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-slate-200"
            >
              <option value="default_policies.yaml">default_policies.yaml</option>
              <option value="data_classification.yaml">data_classification.yaml</option>
            </select>
            <button
              type="button"
              onClick={handleResetYaml}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-medium text-slate-200"
            >
              <RotateCcw className="w-3.5 h-3.5" /> Reset
            </button>
            <button
              type="button"
              onClick={handleSavePolicy}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-accent-600 hover:bg-accent-500 text-xs font-semibold text-white"
            >
              <Save className="w-3.5 h-3.5" /> Apply at Runtime
            </button>
          </div>
        </div>

        {statusMsg && (
          <div className="p-2.5 rounded bg-green-600/15 border border-green-600/30 text-xs text-green-600">
            {statusMsg}
          </div>
        )}
        {errorMsg && (
          <div className="p-2.5 rounded bg-red-600/15 border border-red-600/30 text-xs text-red-400">
            {errorMsg}
          </div>
        )}

        <textarea
          rows={15}
          value={yamlContent}
          onChange={(e) => setYamlContent(e.target.value)}
          spellCheck={false}
          className="w-full bg-slate-950 border border-slate-700 rounded-lg p-3.5 text-xs font-mono text-slate-200 leading-relaxed focus:outline-none focus:border-blue-600"
        />
      </div>

      {/* 26 Mock Enterprise Tools Registry Browser */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <h3 className="text-sm font-semibold text-white flex items-center gap-2">
            <Wrench className="w-4 h-4 text-blue-600" /> Mock Enterprise Tool Registry ({filteredTools.length} / {tools?.length || 0})
          </h3>
          <div className="flex flex-wrap items-center gap-2">
            <div className="relative">
              <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-2" />
              <input
                type="text"
                value={toolSearch}
                onChange={(e) => setToolSearch(e.target.value)}
                placeholder="Search tools..."
                className="bg-slate-950 border border-slate-700 rounded-lg pl-8 pr-3 py-1.5 text-xs text-slate-200"
              />
            </div>
            <select
              value={toolCategory}
              onChange={(e) => setToolCategory(e.target.value)}
              className="bg-slate-950 border border-slate-700 rounded-lg px-2.5 py-1.5 text-xs text-slate-200"
            >
              {categories.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </div>
        </div>
        <div className="overflow-x-auto max-h-72 overflow-y-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-950 text-slate-400 border-b border-slate-800 sticky top-0">
              <tr>
                <th className="px-3 py-2">Tool Name</th>
                <th className="px-3 py-2">Category</th>
                <th className="px-3 py-2">Classification</th>
                <th className="px-3 py-2">Risk</th>
                <th className="px-3 py-2">Description</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {filteredTools.map((t) => (
                <tr key={t.name} className="hover:bg-slate-800/40">
                  <td className="px-3 py-2 font-mono text-blue-500">{t.name}</td>
                  <td className="px-3 py-2 text-slate-400">{t.category}</td>
                  <td className="px-3 py-2">
                    <ClassificationBadge level={t.default_classification} />
                  </td>
                  <td className="px-3 py-2 font-mono uppercase text-[11px] text-slate-300">
                    {t.risk_category}
                  </td>
                  <td className="px-3 py-2 text-slate-300">{t.description}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
