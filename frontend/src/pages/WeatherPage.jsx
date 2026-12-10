import { AlertTriangle, CloudRain, Droplets, RefreshCw, Thermometer, Wind } from "lucide-react";
import { StatusBadge } from "../components/StatusBadge";

export function WeatherPage({ weather, onRefresh, loading }) {
  const zones = weather?.zones || [];
  const alerts = weather?.alerts || [];

  return (
    <div className="space-y-6">
      <div className="rounded-2xl bg-navy-900 border border-navy-700/80 p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4 shadow-xl">
        <div>
          <div className="flex flex-wrap items-center gap-2.5">
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              <CloudRain className="h-5 w-5 text-sky-400" />
              Weather & Flood Risk Monitoring
            </h3>
            <span
              className={`px-2.5 py-0.5 rounded-full text-xs font-semibold border ${
                weather?.is_simulated
                  ? "bg-amber-500/20 text-amber-300 border-amber-500/40"
                  : "bg-emerald-500/20 text-emerald-300 border-emerald-500/40"
              }`}
            >
              {weather?.source_summary || "Loading..."}
            </span>
          </div>
          <p className="mt-1 text-xs text-slate-300">
            Weather Agent pulls live meteorological data from Open-Meteo when online and automatically
            switches to clearly labeled simulated fallback data when offline.
          </p>
        </div>

        <button
          onClick={() => onRefresh(true)}
          disabled={loading}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-navy-800 hover:bg-navy-700 text-sky-300 border border-sky-500/30 text-xs font-bold transition disabled:opacity-60"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
          Refresh Weather
        </button>
      </div>

      {/* Active Flood / Storm Warnings */}
      {alerts.length > 0 && (
        <div className="rounded-2xl bg-red-950/40 border border-red-500/40 p-5 space-y-2.5">
          <h4 className="text-sm font-bold text-red-200 flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 text-red-400" />
            Active Flood & Storm Warnings ({alerts.length})
          </h4>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
            {alerts.map((al, idx) => (
              <div
                key={idx}
                className="p-3 rounded-xl bg-navy-950/70 border border-red-500/30 text-xs flex items-start justify-between gap-2"
              >
                <div>
                  <p className="font-bold text-white">{al.zone}</p>
                  <p className="text-slate-300 mt-0.5">{al.message}</p>
                </div>
                <StatusBadge value={al.risk_level} />
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Regional Weather Zone Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
        {zones.map((z) => (
          <div
            key={z.id}
            className="rounded-2xl bg-white text-navy-950 p-5 shadow-lg border border-slate-200"
          >
            <div className="flex items-start justify-between gap-2">
              <div>
                <h4 className="text-base font-extrabold text-navy-950">{z.name}</h4>
                <p className="text-xs font-medium text-slate-500">{z.condition}</p>
              </div>
              <StatusBadge value={z.risk_level} />
            </div>

            <div className="mt-4 grid grid-cols-2 gap-3 text-xs">
              <div className="p-3 rounded-xl bg-slate-100 flex items-center gap-2.5">
                <Thermometer className="h-4 w-4 text-orange-500" />
                <div>
                  <p className="text-slate-500 text-[11px]">Temperature</p>
                  <p className="font-bold text-sm">{z.temperature_c} °C</p>
                </div>
              </div>
              <div className="p-3 rounded-xl bg-slate-100 flex items-center gap-2.5">
                <CloudRain className="h-4 w-4 text-sky-600" />
                <div>
                  <p className="text-slate-500 text-[11px]">Rainfall</p>
                  <p className="font-bold text-sm">{z.rainfall_mm} mm</p>
                </div>
              </div>
              <div className="p-3 rounded-xl bg-slate-100 flex items-center gap-2.5">
                <Wind className="h-4 w-4 text-indigo-600" />
                <div>
                  <p className="text-slate-500 text-[11px]">Wind Speed</p>
                  <p className="font-bold text-sm">{z.wind_kmh} km/h</p>
                </div>
              </div>
              <div className="p-3 rounded-xl bg-slate-100 flex items-center gap-2.5">
                <Droplets className="h-4 w-4 text-cyan-600" />
                <div>
                  <p className="text-slate-500 text-[11px]">Humidity</p>
                  <p className="font-bold text-sm">{z.humidity}%</p>
                </div>
              </div>
            </div>

            <div className="mt-3 pt-3 border-t border-slate-200 flex items-center justify-between text-[11px] text-slate-500">
              <span>Source: {z.data_source}</span>
              <span>
                {z.latitude}, {z.longitude}
              </span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
