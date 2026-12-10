import { useState } from "react";
import { Bot, Play, RefreshCw, Terminal } from "lucide-react";
import { StatusBadge } from "../components/StatusBadge";

export function AgentsPage({ agentsData, onRunAgents, runningAgents, onRefresh, userRole }) {
  const [selectedAgent, setSelectedAgent] = useState("ALL");
  const agents = agentsData?.agents || [];
  const logs = agentsData?.logs || [];

  const filteredLogs =
    selectedAgent === "ALL"
      ? logs
      : logs.filter((l) => l.agent_name === selectedAgent);

  return (
    <div className="space-y-6">
      <div className="rounded-2xl bg-navy-900 border border-navy-700/80 p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4 shadow-xl">
        <div>
          <h3 className="text-base font-bold text-white flex items-center gap-2">
            <Bot className="h-5 w-5 text-sky-400" />
            Specialized AI Multi-Agent Architecture
          </h3>
          <p className="mt-1 text-xs text-slate-300">
            6 specialized Python agents collaborate on weather hazards, stock matching, safe detour routing,
            GPS fleet tracking, triage prioritization, and dispatch orchestration (LLM + deterministic fallback).
          </p>
        </div>

        <div className="flex items-center gap-2.5">
          <button
            onClick={onRefresh}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl bg-navy-800 hover:bg-navy-700 text-slate-200 border border-navy-700 text-xs font-semibold"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh
          </button>
          {(userRole === "Admin" || userRole === "Relief Worker") && (
            <button
              onClick={onRunAgents}
              disabled={runningAgents}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-gradient-to-r from-red-600 to-orange-500 hover:from-red-500 hover:to-orange-400 text-white text-xs font-bold shadow-lg transition disabled:opacity-60"
            >
              <Play className={`h-3.5 w-3.5 ${runningAgents ? "animate-pulse" : ""}`} />
              {runningAgents ? "Running Coordinator..." : "Trigger Coordination Cycle"}
            </button>
          )}
        </div>
      </div>

      {/* Agent Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        {agents.map((agent) => (
          <div
            key={agent.agent_name}
            onClick={() =>
              setSelectedAgent(
                selectedAgent === agent.agent_name ? "ALL" : agent.agent_name
              )
            }
            className={`cursor-pointer rounded-2xl bg-white text-navy-950 p-5 shadow-lg border transition-all ${
              selectedAgent === agent.agent_name
                ? "border-orange-500 ring-2 ring-orange-500/30"
                : "border-slate-200 hover:border-sky-400"
            }`}
          >
            <div className="flex items-start justify-between gap-2">
              <div>
                <h4 className="text-base font-extrabold text-navy-950">
                  {agent.agent_name}
                </h4>
                <p className="text-xs font-medium text-slate-500">
                  {agent.role_title}
                </p>
              </div>
              <StatusBadge value={agent.status} />
            </div>

            <div className="mt-4 p-3 rounded-xl bg-slate-100 border border-slate-200">
              <p className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
                Current Task
              </p>
              <p className="mt-1 text-xs font-medium text-navy-900">
                {agent.current_task}
              </p>
            </div>

            <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-500">
              <span>Last active: {new Date(agent.last_run_at).toLocaleTimeString()}</span>
              <span className="font-semibold text-navy-700">
                {Object.entries(agent.metrics || {})
                  .map(([k, v]) => `${k.replace(/_/g, " ")}: ${v}`)
                  .join(" • ")}
              </span>
            </div>
          </div>
        ))}
      </div>

      {/* Live Activity Logs */}
      <div className="rounded-2xl bg-navy-900 border border-navy-700/80 p-5 shadow-xl">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <h3 className="text-sm font-bold text-white flex items-center gap-2">
            <Terminal className="h-4 w-4 text-emerald-400" />
            Multi-Agent Activity Logs
          </h3>
          <div className="flex flex-wrap gap-1.5">
            {["ALL", ...agents.map((a) => a.agent_name)].map((name) => (
              <button
                key={name}
                onClick={() => setSelectedAgent(name)}
                className={`px-2.5 py-1 rounded-lg text-xs font-semibold border transition ${
                  selectedAgent === name
                    ? "bg-orange-500 text-white border-orange-400"
                    : "bg-navy-950 text-slate-300 border-navy-700 hover:bg-navy-800"
                }`}
              >
                {name === "ALL" ? "All Agents" : name.replace(" Agent", "")}
              </button>
            ))}
          </div>
        </div>

        <div className="space-y-2 max-h-[420px] overflow-y-auto pr-1 font-mono text-xs">
          {filteredLogs.map((log) => {
            const levelCls =
              log.level === "ALERT"
                ? "text-red-400"
                : log.level === "WARN"
                ? "text-amber-300"
                : "text-emerald-400";
            return (
              <div
                key={log.id}
                className="p-3 rounded-xl bg-navy-950/90 border border-navy-800 flex flex-col sm:flex-row sm:items-center justify-between gap-2"
              >
                <div className="flex items-start gap-2.5">
                  <span className={`font-bold shrink-0 ${levelCls}`}>[{log.level}]</span>
                  <span className="font-bold text-sky-300 shrink-0">{log.agent_name}:</span>
                  <span className="text-slate-200">{log.message}</span>
                </div>
                <span className="text-[11px] text-slate-500 shrink-0">
                  {new Date(log.created_at).toLocaleTimeString()}
                </span>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
