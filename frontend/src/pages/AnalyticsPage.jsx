import { useEffect, useRef } from "react";
import Chart from "chart.js/auto";
import { BarChart3, Download } from "lucide-react";

function ChartCard({ title, subtitle, buildConfig, deps }) {
  const canvasRef = useRef(null);

  useEffect(() => {
    if (!canvasRef.current) return;
    const ctx = canvasRef.current.getContext("2d");
    const chart = new Chart(ctx, buildConfig());
    return () => chart.destroy();
  }, deps);

  return (
    <div className="rounded-2xl bg-white text-navy-950 p-5 shadow-lg border border-slate-200">
      <h4 className="text-sm font-extrabold text-navy-950">{title}</h4>
      {subtitle && <p className="text-xs text-slate-500 mb-4">{subtitle}</p>}
      <div className="h-64 relative">
        <canvas ref={canvasRef} />
      </div>
    </div>
  );
}

export function AnalyticsPage({ analytics }) {
  if (!analytics) {
    return <p className="text-sm text-slate-400">Loading analytics...</p>;
  }

  const distCats = Object.keys(analytics.supplies_distributed || {});
  const distVals = Object.values(analytics.supplies_distributed || {});
  const availVals = distCats.map((c) => analytics.supplies_available?.[c] || 0);

  const prioKeys = Object.keys(analytics.requests_by_priority || {});
  const prioVals = Object.values(analytics.requests_by_priority || {});

  const delKeys = Object.keys(analytics.deliveries_status || {});
  const delVals = Object.values(analytics.deliveries_status || {});

  const locItems = analytics.emergency_locations || [];
  const dailyOps = analytics.daily_operations || [];

  const exportCsv = () => {
    const lines = [
      "Date,Requests Received,Deliveries Completed,Supplies Distributed",
      ...dailyOps.map(
        (d) =>
          `${d.op_date},${d.requests_received},${d.deliveries_completed},${d.supplies_distributed}`
      ),
    ];
    const blob = new Blob([lines.join("\n")], { type: "text/csv" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "rescuenet_analytics_report.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <div className="rounded-2xl bg-navy-900 border border-navy-700/80 p-5 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-base font-bold text-white flex items-center gap-2">
            <BarChart3 className="h-5 w-5 text-sky-400" />
            Relief Operations Analytics & Reports
          </h3>
          <p className="mt-1 text-xs text-slate-300">
            Real-time operational breakdown across supplies, requests, deliveries, and regional impact.
          </p>
        </div>
        <button
          onClick={exportCsv}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-navy-800 hover:bg-navy-700 text-sky-300 border border-sky-500/30 text-xs font-bold"
        >
          <Download className="h-3.5 w-3.5" />
          Export CSV Report
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <ChartCard
          title="Supplies Distributed vs Available Stock"
          subtitle="Units allocated & dispatched across the 7 relief categories"
          deps={[analytics]}
          buildConfig={() => ({
            type: "bar",
            data: {
              labels: distCats,
              datasets: [
                {
                  label: "Distributed",
                  data: distVals,
                  backgroundColor: "#f97316",
                  borderRadius: 6,
                },
                {
                  label: "Available",
                  data: availVals,
                  backgroundColor: "#0f2142",
                  borderRadius: 6,
                },
              ],
            },
            options: {
              responsive: true,
              maintainAspectRatio: false,
              plugins: { legend: { position: "bottom" } },
            },
          })}
        />

        <ChartCard
          title="Daily Relief Operations Timeline"
          subtitle="Requests received, deliveries completed & units distributed"
          deps={[analytics]}
          buildConfig={() => ({
            type: "line",
            data: {
              labels: dailyOps.map((d) => d.op_date.slice(5)),
              datasets: [
                {
                  label: "Requests Received",
                  data: dailyOps.map((d) => d.requests_received),
                  borderColor: "#ef4444",
                  backgroundColor: "rgba(239,68,68,0.15)",
                  tension: 0.35,
                  fill: true,
                },
                {
                  label: "Deliveries Completed",
                  data: dailyOps.map((d) => d.deliveries_completed),
                  borderColor: "#10b981",
                  backgroundColor: "rgba(16,185,129,0.15)",
                  tension: 0.35,
                  fill: true,
                },
              ],
            },
            options: {
              responsive: true,
              maintainAspectRatio: false,
              plugins: { legend: { position: "bottom" } },
            },
          })}
        />

        <ChartCard
          title="Emergency Requests by Priority"
          subtitle="AI triage distribution across severity levels"
          deps={[analytics]}
          buildConfig={() => ({
            type: "doughnut",
            data: {
              labels: prioKeys,
              datasets: [
                {
                  data: prioVals,
                  backgroundColor: ["#ef4444", "#f97316", "#38bdf8", "#94a3b8"],
                  borderWidth: 2,
                },
              ],
            },
            options: {
              responsive: true,
              maintainAspectRatio: false,
              plugins: { legend: { position: "bottom" } },
            },
          })}
        />

        <ChartCard
          title="Deliveries: Completed vs Pending vs In Transit"
          subtitle="Current fleet mission status"
          deps={[analytics]}
          buildConfig={() => ({
            type: "pie",
            data: {
              labels: delKeys,
              datasets: [
                {
                  data: delVals,
                  backgroundColor: ["#f59e0b", "#0284c7", "#10b981"],
                  borderWidth: 2,
                },
              ],
            },
            options: {
              responsive: true,
              maintainAspectRatio: false,
              plugins: { legend: { position: "bottom" } },
            },
          })}
        />
      </div>

      <ChartCard
        title="Emergency Locations & Affected Population"
        subtitle="People impacted by disaster site"
        deps={[analytics]}
        buildConfig={() => ({
          type: "bar",
          data: {
            labels: locItems.map((l) => l.location),
            datasets: [
              {
                label: "People Affected",
                data: locItems.map((l) => l.people_affected),
                backgroundColor: "#ef4444",
                borderRadius: 6,
              },
            ],
          },
          options: {
            indexAxis: "y",
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { position: "bottom" } },
          },
        })}
      />
    </div>
  );
}
