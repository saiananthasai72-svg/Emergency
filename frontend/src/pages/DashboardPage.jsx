import {
  AlertTriangle,
  Bell,
  Bot,
  CheckCircle2,
  ClipboardList,
  CloudRain,
  Package,
  Play,
  Truck,
} from "lucide-react";
import { EmergencyMap } from "../components/EmergencyMap";
import { StatCard } from "../components/StatCard";
import { StatusBadge } from "../components/StatusBadge";

export function DashboardPage({
  summary,
  mapData,
  onNavigate,
  onRunAgents,
  runningAgents,
  userRole,
}) {
  const kpis = summary?.kpis || {};
  const agents = summary?.agents || [];
  const alerts = summary?.recent_alerts || [];
  const weather = summary?.weather_summary || {};

  return (
    <div className="space-y-6">
      {/* Top Action / Weather Banner */}
      <div className="rounded-2xl bg-gradient-to-r from-navy-800 via-navy-900 to-navy-800 border border-navy-700/80 p-4 sm:p-5 flex flex-col md:flex-row md:items-center justify-between gap-4 shadow-xl">
        <div className="flex items-start gap-3.5">
          <div className="h-11 w-11 rounded-xl bg-orange-500/20 border border-orange-500/40 flex items-center justify-center shrink-0">
            <CloudRain className="h-5 w-5 text-orange-400" />
          </div>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h3 className="text-sm sm:text-base font-bold text-white">
                AI Relief Command Overview
              </h3>
              <span
                className={`px-2 py-0.5 rounded-full text-[11px] font-semibold border ${
                  weather.is_simulated
                    ? "bg-amber-500/15 text-amber-300 border-amber-500/40"
                    : "bg-emerald-500/15 text-emerald-300 border-emerald-500/40"
                }`}
              >
                {weather.source_summary || "Weather Monitor"}
              </span>
            </div>
            <p className="mt-1 text-xs text-slate-300">
              {weather.high_risk_count > 0
                ? `${weather.high_risk_count} high-risk weather zones active. ${
                    weather.top_alerts?.[0]?.message || ""
                  }`
                : "Regional weather nominal across relief corridors."}
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          {(userRole === "Admin" || userRole === "Relief Worker") && (
            <button
              onClick={onRunAgents}
              disabled={runningAgents}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-gradient-to-r from-red-600 to-orange-500 hover:from-red-500 hover:to-orange-400 text-white text-xs font-bold shadow-lg shadow-red-500/20 transition disabled:opacity-60"
            >
              <Play className={`h-3.5 w-3.5 ${runningAgents ? "animate-pulse" : ""}`} />
              {runningAgents ? "Coordinating Agents..." : "Run AI Multi-Agent Cycle"}
            </button>
          )}
          {kpis.pending_approvals > 0 && (
            <button
              onClick={() => onNavigate("allocations")}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-amber-500/20 hover:bg-amber-500/30 text-amber-200 border border-amber-400/40 text-xs font-semibold transition"
            >
              {kpis.pending_approvals} Dispatch Awaiting Approval →
            </button>
          )}
        </div>
      </div>

      {/* 5 Required KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-5 gap-4">
        <StatCard
          title="Active Emergencies"
          value={kpis.total_active_emergencies ?? 0}
          subtitle="Unresolved disaster zones"
          icon={AlertTriangle}
          accent="red"
          onClick={() => onNavigate("emergencies")}
        />
        <StatCard
          title="Available Supplies"
          value={(kpis.available_relief_supplies ?? 0).toLocaleString()}
          subtitle={`${kpis.low_stock_count ?? 0} low-stock alerts`}
          icon={Package}
          accent="blue"
          onClick={() => onNavigate("supplies")}
        />
        <StatCard
          title="Active Vehicles"
          value={kpis.active_delivery_vehicles ?? 0}
          subtitle="In Transit (Simulated GPS)"
          icon={Truck}
          accent="orange"
          onClick={() => onNavigate("vehicles")}
        />
        <StatCard
          title="Pending Requests"
          value={kpis.pending_relief_requests ?? 0}
          subtitle="Awaiting triage / dispatch"
          icon={ClipboardList}
          accent="amber"
          onClick={() => onNavigate("allocations")}
        />
        <StatCard
          title="Completed Deliveries"
          value={kpis.completed_deliveries ?? 0}
          subtitle="Confirmed relief drops"
          icon={CheckCircle2}
          accent="emerald"
          onClick={() => onNavigate("analytics")}
        />
      </div>

      {/* Map + Alerts Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2">
          <EmergencyMap mapData={mapData} heightClass="h-[420px]" />
        </div>

        <div className="rounded-2xl bg-navy-900 border border-navy-700/80 p-5 flex flex-col shadow-xl">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-sm font-bold text-white flex items-center gap-2">
              <Bell className="h-4 w-4 text-orange-400" />
              Emergency Alerts & Notifications
            </h3>
            <button
              onClick={() => onNavigate("notifications")}
              className="text-xs font-semibold text-sky-400 hover:underline"
            >
              View all
            </button>
          </div>

          <div className="space-y-3 overflow-y-auto max-h-[360px] pr-1">
            {alerts.length === 0 ? (
              <p className="text-xs text-slate-400">No recent alerts.</p>
            ) : (
              alerts.map((alert) => (
                <div
                  key={alert.id}
                  className={`p-3 rounded-xl border text-xs ${
                    alert.is_read
                      ? "bg-navy-950/50 border-navy-800"
                      : "bg-navy-800/80 border-orange-500/35"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2 mb-1">
                    <span className="font-bold text-white truncate">
                      {alert.title}
                    </span>
                    <StatusBadge value={alert.severity} />
                  </div>
                  <p className="text-slate-300 leading-relaxed">{alert.message}</p>
                  <p className="mt-1.5 text-[10px] text-slate-400">
                    {alert.category} • {new Date(alert.created_at).toLocaleString()}
                  </p>
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      {/* 6 AI Agents Live Strip */}
      <div className="rounded-2xl bg-navy-900 border border-navy-700/80 p-5 shadow-xl">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-sm font-bold text-white flex items-center gap-2">
            <Bot className="h-4 w-4 text-sky-400" />
            AI Multi-Agent System Status
          </h3>
          <button
            onClick={() => onNavigate("agents")}
            className="text-xs font-semibold text-sky-400 hover:underline"
          >
            Inspect Agent Logs →
          </button>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3.5">
          {agents.map((agent) => (
            <div
              key={agent.agent_name}
              className="rounded-xl bg-navy-950/70 border border-navy-700/70 p-4 flex flex-col justify-between gap-2"
            >
              <div className="flex items-center justify-between gap-2">
                <div>
                  <p className="text-sm font-bold text-white">{agent.agent_name}</p>
                  <p className="text-[11px] text-slate-400">{agent.role_title}</p>
                </div>
                <StatusBadge value={agent.status} />
              </div>
              <p className="text-xs text-slate-300 leading-relaxed">
                {agent.current_task}
              </p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
