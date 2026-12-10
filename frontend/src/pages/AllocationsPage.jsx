import { useState } from "react";
import { Check, GitPullRequest, Play, Route, ShieldCheck, Truck, X } from "lucide-react";
import { apiRequest } from "../api/client";
import { StatusBadge } from "../components/StatusBadge";
import { useToast } from "../context/ToastContext";

export function AllocationsPage({ allocations, onRefresh, onRunAgents, runningAgents, userRole }) {
  const { addToast } = useToast();
  const [statusFilter, setStatusFilter] = useState("");
  const [busyId, setBusyId] = useState(null);

  const items = (allocations || []).filter(
    (a) => !statusFilter || a.status === statusFilter
  );

  const handleDecision = async (id, action) => {
    setBusyId(id);
    try {
      await apiRequest(`/api/allocations/${id}/${action}`, {
        method: "POST",
        body: JSON.stringify({
          notes:
            action === "approve"
              ? "Approved by Administrator for safe dispatch."
              : "Rejected by Administrator during operational review.",
        }),
      });
      addToast(
        action === "approve"
          ? `Allocation #${id} approved! Supplies deducted and vehicle dispatched.`
          : `Allocation #${id} rejected.`,
        action === "approve" ? "success" : "info"
      );
      onRefresh();
    } catch (err) {
      addToast(err.message, "error");
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div className="rounded-2xl bg-navy-900 border border-navy-700/80 p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h3 className="text-base font-bold text-white flex items-center gap-2">
            <GitPullRequest className="h-5 w-5 text-orange-400" />
            Smart AI Relief Allocation & Admin Approval Queue
          </h3>
          <p className="mt-1 text-xs text-slate-300">
            Coordinator Agent matches nearby suppliers, prevents duplicate allocations or shortages,
            plans hazard-free routes, and awaits Administrator approval before dispatching convoys.
          </p>
        </div>

        {(userRole === "Admin" || userRole === "Relief Worker") && (
          <button
            onClick={onRunAgents}
            disabled={runningAgents}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-gradient-to-r from-red-600 to-orange-500 text-white text-xs font-bold shadow-lg shrink-0"
          >
            <Play className={`h-3.5 w-3.5 ${runningAgents ? "animate-pulse" : ""}`} />
            {runningAgents ? "Generating..." : "Run Smart AI Allocation"}
          </button>
        )}
      </div>

      <div className="flex flex-wrap gap-2">
        {["", "Pending Approval", "Approved", "Completed", "Rejected"].map((st) => (
          <button
            key={st || "ALL"}
            onClick={() => setStatusFilter(st)}
            className={`px-3 py-1.5 rounded-xl text-xs font-semibold border transition ${
              statusFilter === st
                ? "bg-orange-500 text-white border-orange-400"
                : "bg-navy-900 text-slate-300 border-navy-700 hover:bg-navy-800"
            }`}
          >
            {st || "All Allocations"}
          </button>
        ))}
      </div>

      <div className="space-y-4">
        {items.map((a) => (
          <div
            key={a.id}
            className="rounded-2xl bg-white text-navy-950 p-5 shadow-lg border border-slate-200 space-y-4"
          >
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-xs font-bold text-slate-500">
                    PROPOSAL #{a.id}
                  </span>
                  <StatusBadge value={a.priority} />
                  <StatusBadge value={a.status} />
                </div>
                <h4 className="mt-1 text-base font-extrabold text-navy-950">
                  {a.requester_name} — {a.location_name}
                </h4>
                <p className="text-xs text-slate-500">
                  {a.emergency_type} • {a.people_affected} people affected • Matched Depot:{" "}
                  <strong className="text-navy-900">{a.supplier_name}</strong>
                </p>
              </div>

              <div className="flex flex-wrap items-center gap-3 text-xs">
                <div className="px-3 py-2 rounded-xl bg-slate-100 border border-slate-200 flex items-center gap-2">
                  <Truck className="h-4 w-4 text-navy-800" />
                  <span>
                    <strong>{a.vehicle_code || "Unassigned"}</strong> ({a.driver_name || "TBD"})
                  </span>
                </div>
                <div className="px-3 py-2 rounded-xl bg-slate-100 border border-slate-200 flex items-center gap-2">
                  <Route className="h-4 w-4 text-emerald-600" />
                  <span>
                    <strong>{a.distance_km} km</strong> • ETA {a.eta_minutes}m
                  </span>
                </div>
              </div>
            </div>

            <div className="p-3.5 rounded-xl bg-navy-950/5 border border-slate-200 text-xs text-navy-900">
              <strong className="text-navy-950">AI Coordinator Reasoning: </strong>
              {a.ai_reasoning}
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-slate-200">
              <div className="flex flex-wrap gap-1.5">
                {Object.entries(a.allocated_items || {}).map(([cat, qty]) => (
                  <span
                    key={cat}
                    className="px-2.5 py-1 rounded-lg bg-navy-900 text-white text-[11px] font-semibold"
                  >
                    {cat}: {qty}
                  </span>
                ))}
              </div>

              {a.status === "Pending Approval" && (
                <div>
                  {userRole === "Admin" ? (
                    <div className="flex items-center gap-2">
                      <button
                        disabled={busyId === a.id}
                        onClick={() => handleDecision(a.id, "reject")}
                        className="inline-flex items-center gap-1 px-3.5 py-2 rounded-xl bg-red-50 hover:bg-red-100 text-red-700 border border-red-200 text-xs font-bold"
                      >
                        <X className="h-3.5 w-3.5" /> Reject
                      </button>
                      <button
                        disabled={busyId === a.id}
                        onClick={() => handleDecision(a.id, "approve")}
                        className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold shadow"
                      >
                        <Check className="h-3.5 w-3.5" /> Approve & Dispatch
                      </button>
                    </div>
                  ) : (
                    <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-amber-700">
                      <ShieldCheck className="h-4 w-4" />
                      Requires Administrator Approval
                    </span>
                  )}
                </div>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
