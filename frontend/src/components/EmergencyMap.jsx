import { useEffect, useRef, useState } from "react";
import L from "leaflet";
import { Layers, Navigation } from "lucide-react";

const PRIORITY_COLORS = {
  Critical: "#ef4444",
  High: "#f97316",
  Medium: "#eab308",
  Low: "#38bdf8",
};

function createDivIcon(html, size = [32, 32]) {
  return L.divIcon({
    html,
    className: "",
    iconSize: size,
    iconAnchor: [size[0] / 2, size[1] / 2],
    popupAnchor: [0, -size[1] / 2],
  });
}

export function EmergencyMap({
  mapData,
  heightClass = "h-[460px]",
  focusPoint = null,
  onMapClick = null,
  compact = false,
}) {
  const containerRef = useRef(null);
  const mapRef = useRef(null);
  const layersRef = useRef({});
  const [visible, setVisible] = useState({
    emergencies: true,
    suppliers: true,
    vehicles: true,
    hazards: true,
    routes: true,
  });

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;

    const map = L.map(containerRef.current, {
      center: [9.95, 76.48],
      zoom: 9,
      zoomControl: true,
    });

    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
      maxZoom: 18,
    }).addTo(map);

    layersRef.current = {
      hazards: L.layerGroup().addTo(map),
      routes: L.layerGroup().addTo(map),
      suppliers: L.layerGroup().addTo(map),
      emergencies: L.layerGroup().addTo(map),
      vehicles: L.layerGroup().addTo(map),
    };

    mapRef.current = map;

    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !onMapClick) return;
    const handler = (e) => onMapClick(e.latlng.lat, e.latlng.lng);
    map.on("click", handler);
    return () => map.off("click", handler);
  }, [onMapClick]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !focusPoint) return;
    map.flyTo([focusPoint.lat, focusPoint.lng], focusPoint.zoom || 11, { duration: 0.9 });
  }, [focusPoint]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapData) return;

    const { hazards, routes, suppliers, emergencies, vehicles } = layersRef.current;
    Object.values(layersRef.current).forEach((grp) => grp.clearLayers());

    // 1. Hazards & Blocked Roads
    if (visible.hazards && mapData.hazards) {
      mapData.hazards
        .filter((h) => h.active)
        .forEach((h) => {
          const color = h.severity === "Critical" ? "#ef4444" : "#f97316";
          L.circle([h.latitude, h.longitude], {
            radius: Number(h.radius_km || 3) * 1000,
            color,
            fillColor: color,
            fillOpacity: 0.2,
            weight: 2,
            dashArray: "6 6",
          })
            .bindPopup(
              `<div class="text-xs"><strong>⚠ ${h.name}</strong><br/>Type: ${h.hazard_type} (${h.severity})<br/>${h.description}</div>`
            )
            .addTo(hazards);

          const icon = createDivIcon(
            `<div style="background:${color};color:#fff;width:26px;height:26px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-weight:800;font-size:13px;border:2px solid #fff;box-shadow:0 2px 8px rgba(0,0,0,0.45)">!</div>`,
            [26, 26]
          );
          L.marker([h.latitude, h.longitude], { icon })
            .bindPopup(
              `<div class="text-xs"><strong>${h.name}</strong><br/>${h.hazard_type} • ${h.severity}<br/>Radius: ${h.radius_km} km<br/>${h.description}</div>`
            )
            .addTo(hazards);
        });
    }

    // 2. Suggested Safe Delivery Routes
    if (visible.routes && mapData.routes) {
      mapData.routes.forEach((r) => {
        if (!r.waypoints || r.waypoints.length < 2) return;
        const isApproved = r.status === "Approved";
        L.polyline(r.waypoints, {
          color: isApproved ? "#10b981" : "#38bdf8",
          weight: isApproved ? 4.5 : 3.5,
          opacity: 0.9,
          dashArray: isApproved ? null : "8 6",
        })
          .bindPopup(
            `<div class="text-xs"><strong>Safe Route #${r.id} (${r.status})</strong><br/>From: ${r.supplier_name}<br/>To: ${r.emergency_location}<br/>Distance: ${r.distance_km} km • ETA: ${r.eta_minutes} mins</div>`
          )
          .addTo(routes);
      });
    }

    // 3. Supplier Depots
    if (visible.suppliers && mapData.suppliers) {
      mapData.suppliers.forEach((s) => {
        const icon = createDivIcon(
          `<div style="background:#0f2142;color:#fff;width:30px;height:30px;border-radius:8px;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:13px;border:2px solid #38bdf8;box-shadow:0 3px 10px rgba(0,0,0,0.45)">S</div>`,
          [30, 30]
        );
        L.marker([s.latitude, s.longitude], { icon })
          .bindPopup(
            `<div class="text-xs"><strong>📦 ${s.name}</strong><br/>Region: ${s.region}<br/>Status: ${s.status}<br/>Tel: ${s.contact_phone}</div>`
          )
          .addTo(suppliers);
      });
    }

    // 4. Affected Emergency Locations
    if (visible.emergencies && mapData.emergencies) {
      mapData.emergencies.forEach((e) => {
        const color = e.status === "Resolved" ? "#10b981" : PRIORITY_COLORS[e.priority] || "#ef4444";
        const pulse =
          e.status !== "Resolved" && (e.priority === "Critical" || e.priority === "High")
            ? `<span class="emergency-pulse" style="position:absolute;inset:-4px;border-radius:50%;border:2px solid ${color};"></span>`
            : "";
        const icon = createDivIcon(
          `<div style="position:relative;background:${color};color:#fff;width:28px;height:28px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-weight:800;font-size:12px;border:2px solid #fff;box-shadow:0 3px 10px rgba(0,0,0,0.5)">${pulse}E</div>`,
          [28, 28]
        );
        L.marker([e.latitude, e.longitude], { icon })
          .bindPopup(
            `<div class="text-xs"><strong>🚨 ${e.requester_name}</strong><br/>${e.location_name}<br/>Type: ${e.emergency_type} • <b>${e.priority}</b><br/>People Affected: ${e.people_affected}<br/>Status: ${e.status}</div>`
          )
          .addTo(emergencies);
      });
    }

    // 5. Delivery Vehicles (Simulated GPS)
    if (visible.vehicles && mapData.vehicles) {
      mapData.vehicles.forEach((v) => {
        const bg =
          v.status === "In Transit"
            ? "#0284c7"
            : v.status === "Delivered"
            ? "#10b981"
            : "#64748b";
        const icon = createDivIcon(
          `<div style="background:${bg};color:#fff;padding:2px 6px;border-radius:999px;font-weight:700;font-size:10px;border:2px solid #fff;white-space:nowrap;box-shadow:0 3px 10px rgba(0,0,0,0.45)">🚚 ${v.vehicle_code}</div>`,
          [78, 24]
        );
        L.marker([v.current_lat, v.current_lng], { icon })
          .bindPopup(
            `<div class="text-xs"><strong>🚚 ${v.vehicle_code} (${v.status})</strong><br/>Driver: ${v.driver_name}<br/>Location: ${v.location_label}<br/>ETA: ${
              v.eta_minutes ? `${v.eta_minutes} mins` : "At Base / Arrived"
            }<br/><em>GPS Mode: Simulated GPS</em></div>`
          )
          .addTo(vehicles);
      });
    }
  }, [mapData, visible]);

  const toggleLayer = (key) => setVisible((prev) => ({ ...prev, [key]: !prev[key] }));

  return (
    <div className="rounded-2xl bg-navy-900 border border-navy-700/80 overflow-hidden shadow-xl">
      {!compact && (
        <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-3 bg-navy-800/80 border-b border-navy-700/70">
          <div className="flex items-center gap-2 text-xs font-semibold text-slate-200">
            <Layers className="h-4 w-4 text-sky-400" />
            <span>Interactive OpenStreetMap Relief Grid</span>
            <span className="ml-1 px-2 py-0.5 rounded-full bg-sky-500/15 text-sky-300 border border-sky-400/30 text-[11px]">
              Simulated GPS Active
            </span>
          </div>
          <div className="flex flex-wrap items-center gap-1.5 text-xs">
            {[
              ["emergencies", "Emergencies", "bg-red-500"],
              ["suppliers", "Suppliers", "bg-sky-400"],
              ["vehicles", "Vehicles", "bg-blue-500"],
              ["hazards", "Blocked Roads", "bg-orange-500"],
              ["routes", "Safe Routes", "bg-emerald-500"],
            ].map(([key, label, dot]) => (
              <button
                key={key}
                type="button"
                onClick={() => toggleLayer(key)}
                className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg border text-xs font-medium transition ${
                  visible[key]
                    ? "bg-navy-700/80 border-navy-500 text-white"
                    : "bg-navy-950/60 border-navy-800 text-slate-400 opacity-60"
                }`}
              >
                <span className={`h-2 w-2 rounded-full ${dot}`} />
                {label}
              </button>
            ))}
          </div>
        </div>
      )}
      <div className="relative">
        <div ref={containerRef} className={`w-full ${heightClass}`} />
        <div className="pointer-events-none absolute bottom-3 left-3 z-[400] hidden sm:flex flex-wrap gap-2 bg-navy-950/85 backdrop-blur-md border border-navy-700/80 rounded-xl px-3 py-2 text-[11px] text-slate-200">
          <span className="inline-flex items-center gap-1">
            <span className="h-2.5 w-2.5 rounded-full bg-red-500" /> Emergency Site
          </span>
          <span className="inline-flex items-center gap-1">
            <span className="h-2.5 w-2.5 rounded bg-navy-800 border border-sky-400" /> Supplier Depot
          </span>
          <span className="inline-flex items-center gap-1">
            <Navigation className="h-3 w-3 text-sky-400" /> Vehicle (Sim GPS)
          </span>
          <span className="inline-flex items-center gap-1">
            <span className="h-2.5 w-2.5 rounded-full bg-orange-500" /> Blocked / Hazard
          </span>
          <span className="inline-flex items-center gap-1">
            <span className="h-0.5 w-4 bg-emerald-400" /> Approved Safe Route
          </span>
        </div>
      </div>
    </div>
  );
}
