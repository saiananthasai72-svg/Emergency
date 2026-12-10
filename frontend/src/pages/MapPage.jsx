import { useState } from "react";
import { AlertOctagon, MapPin, Plus, ShieldBan, Trash2 } from "lucide-react";
import { apiRequest } from "../api/client";
import { EmergencyMap } from "../components/EmergencyMap";
import { StatusBadge } from "../components/StatusBadge";
import { useToast } from "../context/ToastContext";

export function MapPage({ mapData, onRefresh, userRole }) {
  const { addToast } = useToast();
  const [focusPoint, setFocusPoint] = useState(null);
  const [pickMode, setPickMode] = useState(false);
  const [hazardForm, setHazardForm] = useState({
    name: "",
    hazard_type: "Blocked Road",
    severity: "High",
    latitude: "9.92",
    longitude: "76.42",
    radius_km: "2.5",
    description: "",
  });
  const [submitting, setSubmitting] = useState(false);

  const handleMapClick = (lat, lng) => {
    if (!pickMode) return;
    setHazardForm((prev) => ({
      ...prev,
      latitude: lat.toFixed(4),
      longitude: lng.toFixed(4),
    }));
    setPickMode(false);
    addToast(`Selected coordinates: ${lat.toFixed(4)}, ${lng.toFixed(4)}`, "info");
  };

  const handleAddHazard = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      await apiRequest("/api/map/hazards", {
        method: "POST",
        body: JSON.stringify({
          ...hazardForm,
          latitude: parseFloat(hazardForm.latitude),
          longitude: parseFloat(hazardForm.longitude),
          radius_km: parseFloat(hazardForm.radius_km),
        }),
      });
      addToast("Road hazard / blocked zone added. Route Agent will detour around it.");
      setHazardForm({ ...hazardForm, name: "", description: "" });
      onRefresh();
    } catch (err) {
      addToast(err.message, "error");
    } finally {
      setSubmitting(false);
    }
  };

  const toggleHazard = async (id) => {
    try {
      await apiRequest(`/api/map/hazards/${id}/toggle`, { method: "PATCH" });
      addToast("Updated hazard status");
      onRefresh();
    } catch (err) {
      addToast(err.message, "error");
    }
  };

  const deleteHazard = async (id) => {
    try {
      await apiRequest(`/api/map/hazards/${id}`, { method: "DELETE" });
      addToast("Hazard removed");
      onRefresh();
    } catch (err) {
      addToast(err.message, "error");
    }
  };

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <div className="xl:col-span-2">
          <EmergencyMap
            mapData={mapData}
            heightClass="h-[560px]"
            focusPoint={focusPoint}
            onMapClick={handleMapClick}
          />
          {pickMode && (
            <p className="mt-2 text-xs font-semibold text-orange-300">
              Click anywhere on the map to populate the hazard coordinates.
            </p>
          )}
        </div>

        {/* Side Controls: Quick Focus + Blocked Road / Hazard Manager */}
        <div className="space-y-5">
          <div className="rounded-2xl bg-navy-900 border border-navy-700/80 p-4 shadow-xl">
            <h3 className="text-sm font-bold text-white mb-3 flex items-center gap-2">
              <MapPin className="h-4 w-4 text-red-400" />
              Jump to Emergency Location
            </h3>
            <div className="space-y-2 max-h-48 overflow-y-auto pr-1">
              {(mapData?.emergencies || []).map((em) => (
                <button
                  key={em.id}
                  onClick={() =>
                    setFocusPoint({ lat: em.latitude, lng: em.longitude, zoom: 12 })
                  }
                  className="w-full text-left p-2.5 rounded-xl bg-navy-950/70 hover:bg-navy-800 border border-navy-800 flex items-center justify-between gap-2 transition"
                >
                  <div className="min-w-0">
                    <p className="text-xs font-bold text-white truncate">
                      {em.requester_name}
                    </p>
                    <p className="text-[11px] text-slate-400 truncate">
                      {em.location_name}
                    </p>
                  </div>
                  <StatusBadge value={em.priority} />
                </button>
              ))}
            </div>
          </div>

          {(userRole === "Admin" || userRole === "Relief Worker") && (
            <div className="rounded-2xl bg-navy-900 border border-navy-700/80 p-4 shadow-xl">
              <div className="flex items-center justify-between mb-3">
                <h3 className="text-sm font-bold text-white flex items-center gap-2">
                  <ShieldBan className="h-4 w-4 text-orange-400" />
                  Mark Blocked Road / Hazard
                </h3>
                <button
                  type="button"
                  onClick={() => setPickMode((p) => !p)}
                  className={`px-2.5 py-1 rounded-lg text-[11px] font-semibold border transition ${
                    pickMode
                      ? "bg-orange-500 text-white border-orange-400"
                      : "bg-navy-800 text-sky-300 border-navy-700"
                  }`}
                >
                  {pickMode ? "Cancel Pick" : "Pick on Map"}
                </button>
              </div>
              <form onSubmit={handleAddHazard} className="space-y-2.5 text-xs">
                <input
                  required
                  value={hazardForm.name}
                  onChange={(e) => setHazardForm({ ...hazardForm, name: e.target.value })}
                  placeholder="Road / Zone Name (e.g. NH-47 Washout)"
                  className="w-full px-3 py-2 rounded-xl bg-navy-950 border border-navy-700 text-white"
                />
                <div className="grid grid-cols-2 gap-2">
                  <select
                    value={hazardForm.hazard_type}
                    onChange={(e) =>
                      setHazardForm({ ...hazardForm, hazard_type: e.target.value })
                    }
                    className="px-2.5 py-2 rounded-xl bg-navy-950 border border-navy-700 text-white"
                  >
                    <option>Blocked Road</option>
                    <option>Flood Zone</option>
                    <option>Landslide</option>
                    <option>Bridge Out</option>
                  </select>
                  <select
                    value={hazardForm.severity}
                    onChange={(e) =>
                      setHazardForm({ ...hazardForm, severity: e.target.value })
                    }
                    className="px-2.5 py-2 rounded-xl bg-navy-950 border border-navy-700 text-white"
                  >
                    <option>Medium</option>
                    <option>High</option>
                    <option>Critical</option>
                  </select>
                </div>
                <div className="grid grid-cols-3 gap-2">
                  <input
                    required
                    type="number"
                    step="0.0001"
                    value={hazardForm.latitude}
                    onChange={(e) =>
                      setHazardForm({ ...hazardForm, latitude: e.target.value })
                    }
                    placeholder="Lat"
                    className="px-2.5 py-2 rounded-xl bg-navy-950 border border-navy-700 text-white"
                  />
                  <input
                    required
                    type="number"
                    step="0.0001"
                    value={hazardForm.longitude}
                    onChange={(e) =>
                      setHazardForm({ ...hazardForm, longitude: e.target.value })
                    }
                    placeholder="Lng"
                    className="px-2.5 py-2 rounded-xl bg-navy-950 border border-navy-700 text-white"
                  />
                  <input
                    required
                    type="number"
                    step="0.5"
                    value={hazardForm.radius_km}
                    onChange={(e) =>
                      setHazardForm({ ...hazardForm, radius_km: e.target.value })
                    }
                    placeholder="Km"
                    className="px-2.5 py-2 rounded-xl bg-navy-950 border border-navy-700 text-white"
                  />
                </div>
                <input
                  value={hazardForm.description}
                  onChange={(e) =>
                    setHazardForm({ ...hazardForm, description: e.target.value })
                  }
                  placeholder="Optional details..."
                  className="w-full px-3 py-2 rounded-xl bg-navy-950 border border-navy-700 text-white"
                />
                <button
                  type="submit"
                  disabled={submitting}
                  className="w-full py-2 rounded-xl bg-orange-500 hover:bg-orange-400 text-white font-bold flex items-center justify-center gap-1.5 transition"
                >
                  <Plus className="h-3.5 w-3.5" />
                  {submitting ? "Adding..." : "Add Road Hazard"}
                </button>
              </form>
            </div>
          )}
        </div>
      </div>

      {/* Active Hazards Table */}
      <div className="rounded-2xl bg-navy-900 border border-navy-700/80 p-5 shadow-xl">
        <h3 className="text-sm font-bold text-white mb-4 flex items-center gap-2">
          <AlertOctagon className="h-4 w-4 text-orange-400" />
          Blocked Roads & Danger Zones ({(mapData?.hazards || []).length})
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
          {(mapData?.hazards || []).map((h) => (
            <div
              key={h.id}
              className={`p-3.5 rounded-xl border text-xs flex flex-col justify-between gap-2 ${
                h.active
                  ? "bg-navy-950/70 border-orange-500/40"
                  : "bg-navy-950/30 border-navy-800 opacity-60"
              }`}
            >
              <div>
                <div className="flex items-center justify-between gap-2">
                  <span className="font-bold text-white">{h.name}</span>
                  <StatusBadge value={h.severity} />
                </div>
                <p className="mt-1 text-slate-300">{h.description || h.hazard_type}</p>
                <p className="mt-1 text-[11px] text-slate-400">
                  {h.hazard_type} • Radius {h.radius_km} km • ({h.latitude}, {h.longitude})
                </p>
              </div>
              <div className="flex items-center justify-between pt-2 border-t border-navy-800">
                <button
                  onClick={() =>
                    setFocusPoint({ lat: h.latitude, lng: h.longitude, zoom: 12 })
                  }
                  className="text-sky-400 font-semibold hover:underline"
                >
                  Center Map
                </button>
                {userRole === "Admin" && (
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => toggleHazard(h.id)}
                      className="px-2 py-1 rounded-lg bg-navy-800 text-slate-200 hover:bg-navy-700"
                    >
                      {h.active ? "Clear" : "Reactivate"}
                    </button>
                    <button
                      onClick={() => deleteHazard(h.id)}
                      className="p-1 text-red-400 hover:text-red-300"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
