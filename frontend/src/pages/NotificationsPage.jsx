import { useState } from "react";
import { Bell, CheckCheck, CheckCircle2 } from "lucide-react";
import { apiRequest } from "../api/client";
import { StatusBadge } from "../components/StatusBadge";
import { useToast } from "../context/ToastContext";

export function NotificationsPage({ notificationsData, onRefresh }) {
  const { addToast } = useToast();
  const [catFilter, setCatFilter] = useState("");
  const notifications = (notificationsData?.notifications || []).filter(
    (n) => !catFilter || n.category === catFilter
  );

  const markRead = async (id) => {
    try {
      await apiRequest(`/api/notifications/${id}/read`, { method: "PATCH" });
      onRefresh();
    } catch (err) {
      addToast(err.message, "error");
    }
  };

  const markAllRead = async () => {
    try {
      await apiRequest("/api/notifications/read-all", { method: "POST" });
      addToast("All notifications marked as read");
      onRefresh();
    } catch (err) {
      addToast(err.message, "error");
    }
  };

  return (
    <div className="space-y-6">
      <div className="rounded-2xl bg-navy-900 border border-navy-700/80 p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          {["", "Emergency Alert", "New Request", "Low Stock", "Approval Required", "Vehicle Update", "Delivery Complete"].map(
            (cat) => (
              <button
                key={cat || "ALL"}
                onClick={() => setCatFilter(cat)}
                className={`px-3 py-1.5 rounded-xl text-xs font-semibold border transition ${
                  catFilter === cat
                    ? "bg-orange-500 text-white border-orange-400"
                    : "bg-navy-950 text-slate-300 border-navy-700"
                }`}
              >
                {cat || "All Alerts"}
              </button>
            )
          )}
        </div>

        <button
          onClick={markAllRead}
          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-navy-800 hover:bg-navy-700 text-sky-300 border border-sky-500/30 text-xs font-bold"
        >
          <CheckCheck className="h-4 w-4" />
          Mark All Read
        </button>
      </div>

      <div className="space-y-3">
        {notifications.length === 0 ? (
          <div className="rounded-2xl bg-navy-900 border border-navy-700/80 p-8 text-center text-sm text-slate-400">
            No notifications match this filter.
          </div>
        ) : (
          notifications.map((n) => (
            <div
              key={n.id}
              className={`rounded-2xl p-4 border transition flex flex-col sm:flex-row sm:items-center justify-between gap-3 ${
                n.is_read
                  ? "bg-navy-900/60 border-navy-800 text-slate-300"
                  : "bg-white text-navy-950 border-orange-400 shadow-lg"
              }`}
            >
              <div className="flex items-start gap-3">
                <div
                  className={`h-9 w-9 rounded-xl flex items-center justify-center shrink-0 ${
                    n.is_read ? "bg-navy-800 text-slate-400" : "bg-orange-500/15 text-orange-600"
                  }`}
                >
                  <Bell className="h-4 w-4" />
                </div>
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h4 className="text-sm font-extrabold">{n.title}</h4>
                    <StatusBadge value={n.severity} />
                    <span className="text-[11px] opacity-70">{n.category}</span>
                  </div>
                  <p className="mt-1 text-xs opacity-90">{n.message}</p>
                  <p className="mt-1 text-[11px] opacity-60">
                    {new Date(n.created_at).toLocaleString()}
                  </p>
                </div>
              </div>

              {!n.is_read ? (
                <button
                  onClick={() => markRead(n.id)}
                  className="inline-flex items-center gap-1 px-3 py-1.5 rounded-xl bg-navy-900 text-white text-xs font-bold shrink-0"
                >
                  <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
                  Mark Read
                </button>
              ) : (
                <span className="text-[11px] font-semibold text-slate-500 shrink-0">
                  Read
                </span>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  );
}
