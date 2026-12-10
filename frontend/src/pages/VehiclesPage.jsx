import { useState } from "react";
import { Clock, MapPin, Navigation, Plus, Truck } from "lucide-react";
import { apiRequest } from "../api/client";
import { EmergencyMap } from "../components/EmergencyMap";
import { StatusBadge } from "../components/StatusBadge";
import { useToast } from "../context/ToastContext";

export function VehiclesPage({
  vehiclesData,
  mapData,
  onRefresh,
  onStepSimulation,
  simLoading,
  userRole,
}) {
  const { addToast } = useToast();
  const [statusFilter, setStatusFilter] = useState("");
  const [focusPoint, setFocusPoint] = useState(null);
  const [showAdd, setShowAdd] = useState(false);
  const [form, setForm] = useState({
    vehicle_code: "",
    driver_name: "",
    vehicle_type: "4x4 Relief Truck",
    capacity_units: 600,
    current_lat: 9.9674,
    current_lng: 76.2673,
    location_label: "Kochi Port Relief Depot",
  });

  const vehicles = (vehiclesData?.vehicles || []).filter(
    (v) => !statusFilter || v.status === statusFilter
  );

  const handleAddVehicle = async (e) => {
    e.preventDefault();
    try {
      await apiRequest("/api/vehicles", {
        method: "POST",
        body: JSON.stringify({
          ...form,
          capacity_units: Number(form.capacity_units),
          current_lat: Number(form.current_lat),
          current_lng: Number(form.current_lng),
        }),
      });
      addToast("New relief vehicle registered");
      setShowAdd(false);
      setForm({ ...form, vehicle_code: "", driver_name: "" });
      onRefresh();
    } catch (err) {
      addToast(err.message, "error");
    }
  };

  return (
    <div className="space-y-6">
      <div className="rounded-2xl bg-navy-900 border border-navy-700/80 p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <span className="px-3 py-1 rounded-full bg-sky-500/15 border border-sky-400/30 text-sky-300 text-xs font-semibold">
            GPS Mode: Simulated GPS (Live GPS unavailable)
          </span>
          {["", "Pending", "In Transit", "Delivered"].map((st) => (
            <button
              key={st || "ALL"}
              onClick={() => setStatusFilter(st)}
              className={`px-3 py-1.5 rounded-xl text-xs font-semibold border transition ${
                statusFilter === st
                  ? "bg-orange-500 text-white border-orange-400"
                  : "bg-navy-950 text-slate-300 border-navy-700 hover:bg-navy-800"
              }`}
            >
              {st || "All Vehicles"}
            </button>
          ))}
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={onStepSimulation}
            disabled={simLoading}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-sky-600 hover:bg-sky-500 text-white text-xs font-bold transition disabled:opacity-60"
          >
            <Navigation className={`h-3.5 w-3.5 ${simLoading ? "animate-spin" : ""}`} />
            Simulate Next GPS Step
          </button>
          {userRole === "Admin" && (
            <button
              onClick={() => setShowAdd((s) => !s)}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-orange-500 hover:bg-orange-400 text-white text-xs font-bold"
            >
              <Plus className="h-3.5 w-3.5" />
              Add Vehicle
            </button>
          )}
        </div>
      </div>

      {showAdd && (
        <form
          onSubmit={handleAddVehicle}
          className="rounded-2xl bg-white text-navy-950 p-5 shadow-xl grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3 items-end"
        >
          <div>
            <label className="block text-xs font-semibold mb-1">Vehicle ID</label>
            <input
              required
              value={form.vehicle_code}
              onChange={(e) => setForm({ ...form, vehicle_code: e.target.value })}
              placeholder="RN-TRK-505"
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Driver Name</label>
            <input
              required
              value={form.driver_name}
              onChange={(e) => setForm({ ...form, driver_name: e.target.value })}
              placeholder="Ramesh Nair"
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Type</label>
            <input
              required
              value={form.vehicle_type}
              onChange={(e) => setForm({ ...form, vehicle_type: e.target.value })}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Capacity (Units)</label>
            <input
              required
              type="number"
              min={50}
              value={form.capacity_units}
              onChange={(e) => setForm({ ...form, capacity_units: e.target.value })}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs"
            />
          </div>
          <button
            type="submit"
            className="py-2 px-4 rounded-xl bg-navy-900 text-white text-xs font-bold"
          >
            Register Vehicle
          </button>
        </form>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <EmergencyMap mapData={mapData} heightClass="h-[440px]" focusPoint={focusPoint} />

        <div className="space-y-3 max-h-[490px] overflow-y-auto pr-1">
          {vehicles.map((v) => (
            <div
              key={v.id}
              onClick={() =>
                setFocusPoint({ lat: v.current_lat, lng: v.current_lng, zoom: 12 })
              }
              className="cursor-pointer rounded-2xl bg-white text-navy-950 p-4 shadow-lg border border-slate-200 hover:border-sky-500 transition"
            >
              <div className="flex items-start justify-between gap-2">
                <div className="flex items-center gap-3">
                  <div className="h-10 w-10 rounded-xl bg-navy-900 text-white flex items-center justify-center">
                    <Truck className="h-5 w-5" />
                  </div>
                  <div>
                    <p className="text-sm font-extrabold">
                      {v.vehicle_code} • <span className="font-semibold text-slate-600">{v.vehicle_type}</span>
                    </p>
                    <p className="text-xs text-slate-500">Driver: {v.driver_name} • Capacity: {v.capacity_units} units</p>
                  </div>
                </div>
                <StatusBadge value={v.status} />
              </div>

              <div className="mt-3 pt-3 border-t border-slate-200 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-600">
                <span className="inline-flex items-center gap-1">
                  <MapPin className="h-3.5 w-3.5 text-sky-600" />
                  {v.location_label}
                </span>
                <span className="inline-flex items-center gap-1 font-semibold text-navy-900">
                  <Clock className="h-3.5 w-3.5 text-orange-500" />
                  {v.status === "In Transit"
                    ? `ETA: ${v.eta_minutes} mins`
                    : v.status === "Delivered"
                    ? "Arrived"
                    : "Standby"}
                </span>
              </div>
              {v.emergency_location && (
                <p className="mt-1.5 text-[11px] font-semibold text-orange-600">
                  Assigned Mission: {v.emergency_name} ({v.emergency_location})
                </p>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
