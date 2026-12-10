import { useState } from "react";
import { AlertTriangle, Bot, Plus, Search, Users } from "lucide-react";
import { apiRequest } from "../api/client";
import { StatusBadge } from "../components/StatusBadge";
import { useToast } from "../context/ToastContext";

const LOCATION_PRESETS = [
  { label: "Kuttanad Lower Basin, Alappuzha", lat: 9.4244, lng: 76.4388 },
  { label: "Aluva East Camp, Ernakulam", lat: 10.1004, lng: 76.357 },
  { label: "Adimali - Munnar Corridor, Idukki", lat: 10.011, lng: 76.9495 },
  { label: "Cherthala Coast, Alappuzha", lat: 9.6836, lng: 76.3358 },
  { label: "Chalakudy Town, Thrissur", lat: 10.307, lng: 76.334 },
  { label: "Paravur Flood Shelter, Ernakulam", lat: 10.145, lng: 76.228 },
];

const SUPPLY_KEYS = [
  "Food packets",
  "Drinking water",
  "Medicines",
  "First-aid kits",
  "Blankets",
  "Clothes",
  "Emergency equipment",
];

export function EmergenciesPage({ emergencies, onRefresh, onRunForEmergency, userRole }) {
  const { addToast } = useToast();
  const [search, setSearch] = useState("");
  const [priorityFilter, setPriorityFilter] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [form, setForm] = useState({
    requester_name: "",
    location_name: LOCATION_PRESETS[0].label,
    latitude: LOCATION_PRESETS[0].lat,
    longitude: LOCATION_PRESETS[0].lng,
    emergency_type: "Flood",
    people_affected: 120,
    description: "",
    priority_override: "",
    supplies: {
      "Food packets": 120,
      "Drinking water": 120,
      Medicines: 40,
      "First-aid kits": 20,
      Blankets: 60,
      Clothes: 0,
      "Emergency equipment": 10,
    },
  });

  const handlePresetChange = (label) => {
    const preset = LOCATION_PRESETS.find((p) => p.label === label);
    if (preset) {
      setForm((prev) => ({
        ...prev,
        location_name: preset.label,
        latitude: preset.lat,
        longitude: preset.lng,
      }));
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const res = await apiRequest("/api/emergencies", {
        method: "POST",
        body: JSON.stringify({
          requester_name: form.requester_name,
          location_name: form.location_name,
          latitude: Number(form.latitude),
          longitude: Number(form.longitude),
          emergency_type: form.emergency_type,
          people_affected: Number(form.people_affected),
          required_supplies: form.supplies,
          description: form.description,
          priority_override: form.priority_override || null,
        }),
      });
      addToast(
        `Request submitted! AI classified priority as ${res.emergency.priority}.`
      );
      setShowForm(false);
      setForm({ ...form, requester_name: "", description: "" });
      onRefresh();
    } catch (err) {
      addToast(err.message, "error");
    } finally {
      setSubmitting(false);
    }
  };

  const filtered = (emergencies || []).filter((em) => {
    if (priorityFilter && em.priority !== priorityFilter) return false;
    if (search.trim()) {
      const q = search.toLowerCase();
      return (
        em.requester_name.toLowerCase().includes(q) ||
        em.location_name.toLowerCase().includes(q) ||
        em.emergency_type.toLowerCase().includes(q)
      );
    }
    return true;
  });

  return (
    <div className="space-y-6">
      <div className="rounded-2xl bg-navy-900 border border-navy-700/80 p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2.5 flex-1">
          <div className="relative flex-1 min-w-[200px] max-w-sm">
            <Search className="h-4 w-4 text-slate-400 absolute left-3 top-2.5" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search camps, locations, disaster..."
              className="w-full pl-9 pr-3 py-2 rounded-xl bg-navy-950 border border-navy-700 text-xs text-white"
            />
          </div>
          {["", "Critical", "High", "Medium", "Low"].map((p) => (
            <button
              key={p || "ALL"}
              onClick={() => setPriorityFilter(p)}
              className={`px-3 py-1.5 rounded-xl text-xs font-semibold border transition ${
                priorityFilter === p
                  ? "bg-orange-500 text-white border-orange-400"
                  : "bg-navy-950 text-slate-300 border-navy-700"
              }`}
            >
              {p || "All Priorities"}
            </button>
          ))}
        </div>

        {(userRole === "Admin" || userRole === "Relief Worker") && (
          <button
            onClick={() => setShowForm((s) => !s)}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-gradient-to-r from-red-600 to-orange-500 text-white text-xs font-bold shadow-lg"
          >
            <Plus className="h-4 w-4" />
            {showForm ? "Cancel" : "Submit Emergency Request"}
          </button>
        )}
      </div>

      {showForm && (
        <form
          onSubmit={handleSubmit}
          className="rounded-2xl bg-white text-navy-950 p-6 shadow-xl border border-slate-200 space-y-4"
        >
          <div className="flex items-center justify-between">
            <h3 className="text-base font-extrabold flex items-center gap-2">
              <AlertTriangle className="h-5 w-5 text-red-500" />
              New Emergency Relief Request (Auto-Classified by Emergency Agent)
            </h3>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
            <div>
              <label className="block font-semibold mb-1">Requester / Relief Centre Name</label>
              <input
                required
                value={form.requester_name}
                onChange={(e) => setForm({ ...form, requester_name: e.target.value })}
                placeholder="e.g. Paravur School Relief Camp"
                className="w-full px-3 py-2 rounded-xl border border-slate-300"
              />
            </div>
            <div>
              <label className="block font-semibold mb-1">Location Preset</label>
              <select
                value={form.location_name}
                onChange={(e) => handlePresetChange(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-slate-300 bg-white"
              >
                {LOCATION_PRESETS.map((p) => (
                  <option key={p.label} value={p.label}>
                    {p.label}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block font-semibold mb-1">Emergency Type</label>
              <select
                value={form.emergency_type}
                onChange={(e) => setForm({ ...form, emergency_type: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-slate-300 bg-white"
              >
                <option>Flood</option>
                <option>Earthquake</option>
                <option>Landslide</option>
                <option>Cyclone/Storm</option>
                <option>Fire</option>
                <option>Medical Crisis</option>
              </select>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-4 gap-4 text-xs">
            <div>
              <label className="block font-semibold mb-1">People Affected</label>
              <input
                required
                type="number"
                min={1}
                value={form.people_affected}
                onChange={(e) => setForm({ ...form, people_affected: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-slate-300"
              />
            </div>
            <div>
              <label className="block font-semibold mb-1">Latitude</label>
              <input
                required
                type="number"
                step="0.0001"
                value={form.latitude}
                onChange={(e) => setForm({ ...form, latitude: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-slate-300"
              />
            </div>
            <div>
              <label className="block font-semibold mb-1">Longitude</label>
              <input
                required
                type="number"
                step="0.0001"
                value={form.longitude}
                onChange={(e) => setForm({ ...form, longitude: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-slate-300"
              />
            </div>
            <div>
              <label className="block font-semibold mb-1">Priority (AI Auto by default)</label>
              <select
                value={form.priority_override}
                onChange={(e) => setForm({ ...form, priority_override: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-slate-300 bg-white"
              >
                <option value="">Auto-Classify with AI</option>
                <option value="Low">Low</option>
                <option value="Medium">Medium</option>
                <option value="High">High</option>
                <option value="Critical">Critical</option>
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold mb-2">Required Supplies</label>
            <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-2.5 text-xs">
              {SUPPLY_KEYS.map((key) => (
                <div key={key} className="p-2.5 rounded-xl bg-slate-100 border border-slate-200">
                  <label className="block text-[11px] font-semibold text-slate-600 truncate mb-1">
                    {key}
                  </label>
                  <input
                    type="number"
                    min={0}
                    value={form.supplies[key]}
                    onChange={(e) =>
                      setForm({
                        ...form,
                        supplies: { ...form.supplies, [key]: Number(e.target.value) },
                      })
                    }
                    className="w-full px-2 py-1 rounded-lg border border-slate-300 bg-white"
                  />
                </div>
              ))}
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold mb-1">Situation Description</label>
            <textarea
              rows={2}
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
              placeholder="Road access conditions, medical urgency, trapped citizens..."
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs"
            />
          </div>

          <div className="flex justify-end">
            <button
              type="submit"
              disabled={submitting}
              className="px-5 py-2.5 rounded-xl bg-navy-900 hover:bg-navy-800 text-white text-xs font-bold"
            >
              {submitting ? "Analyzing & Submitting..." : "Submit Request"}
            </button>
          </div>
        </form>
      )}

      {/* Emergencies List */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {filtered.map((em) => (
          <div
            key={em.id}
            className="rounded-2xl bg-white text-navy-950 p-5 shadow-lg border border-slate-200 flex flex-col justify-between gap-3"
          >
            <div>
              <div className="flex items-start justify-between gap-2">
                <div>
                  <h4 className="text-base font-extrabold">{em.requester_name}</h4>
                  <p className="text-xs text-slate-500">
                    {em.location_name} • {em.emergency_type}
                  </p>
                </div>
                <div className="flex items-center gap-1.5">
                  <StatusBadge value={em.priority} />
                  <StatusBadge value={em.status} />
                </div>
              </div>

              {em.description && (
                <p className="mt-2.5 text-xs text-slate-700 leading-relaxed">
                  {em.description}
                </p>
              )}

              <div className="mt-3 p-2.5 rounded-xl bg-slate-100 border border-slate-200 text-[11px] text-slate-700">
                <span className="font-bold text-navy-900">AI Triage Note: </span>
                {em.ai_priority_reason}
              </div>

              <div className="mt-3 flex flex-wrap gap-1.5">
                {Object.entries(em.required_supplies || {}).map(([k, v]) => (
                  <span
                    key={k}
                    className="px-2 py-0.5 rounded-lg bg-navy-900/5 border border-slate-200 text-[11px] font-semibold text-navy-900"
                  >
                    {k}: {v}
                  </span>
                ))}
              </div>
            </div>

            <div className="pt-3 border-t border-slate-200 flex items-center justify-between text-xs">
              <span className="inline-flex items-center gap-1 font-semibold text-slate-600">
                <Users className="h-3.5 w-3.5 text-orange-500" />
                {em.people_affected} people affected
              </span>

              {(userRole === "Admin" || userRole === "Relief Worker") &&
                em.status === "Pending" && (
                  <button
                    onClick={() => onRunForEmergency(em.id)}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-navy-900 hover:bg-navy-800 text-white font-semibold"
                  >
                    <Bot className="h-3.5 w-3.5 text-sky-400" />
                    Generate AI Allocation
                  </button>
                )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
