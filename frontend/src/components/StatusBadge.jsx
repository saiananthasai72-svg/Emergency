export function StatusBadge({ value }) {
  const val = String(value || "");
  const map = {
    Critical: "bg-red-500/20 text-red-300 border-red-500/40",
    Severe: "bg-red-500/20 text-red-300 border-red-500/40",
    Alert: "bg-red-500/20 text-red-300 border-red-500/40",
    Rejected: "bg-red-500/20 text-red-300 border-red-500/40",

    High: "bg-orange-500/20 text-orange-300 border-orange-500/40",
    "Pending Approval": "bg-amber-500/20 text-amber-300 border-amber-500/40",
    Pending: "bg-amber-500/20 text-amber-300 border-amber-500/40",
    Warning: "bg-amber-500/20 text-amber-300 border-amber-500/40",
    Moderate: "bg-amber-500/20 text-amber-300 border-amber-500/40",

    Medium: "bg-sky-500/20 text-sky-300 border-sky-500/40",
    "In Transit": "bg-sky-500/20 text-sky-300 border-sky-500/40",
    "In Progress": "bg-sky-500/20 text-sky-300 border-sky-500/40",
    Allocated: "bg-indigo-500/20 text-indigo-300 border-indigo-500/40",
    Coordinating: "bg-indigo-500/20 text-indigo-300 border-indigo-500/40",
    Active: "bg-emerald-500/20 text-emerald-300 border-emerald-500/40",
    Approved: "bg-emerald-500/20 text-emerald-300 border-emerald-500/40",
    Delivered: "bg-emerald-500/20 text-emerald-300 border-emerald-500/40",
    Completed: "bg-emerald-500/20 text-emerald-300 border-emerald-500/40",
    Resolved: "bg-emerald-500/20 text-emerald-300 border-emerald-500/40",
    Low: "bg-slate-500/20 text-slate-300 border-slate-500/40",
    Idle: "bg-slate-500/20 text-slate-300 border-slate-500/40",
  };
  const cls = map[val] || "bg-slate-500/20 text-slate-300 border-slate-500/40";
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border whitespace-nowrap ${cls}`}
    >
      {val}
    </span>
  );
}
