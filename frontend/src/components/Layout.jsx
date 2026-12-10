import { useState } from "react";
import {
  Activity,
  AlertTriangle,
  BarChart3,
  Bell,
  Bot,
  CloudRain,
  GitPullRequest,
  LayoutDashboard,
  LogOut,
  Map as MapIcon,
  Menu,
  Package,
  ShieldAlert,
  Truck,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

const NAV_ITEMS = [
  { id: "dashboard", label: "Command Dashboard", icon: LayoutDashboard, roles: ["Admin", "Supplier", "Relief Worker"] },
  { id: "map", label: "Emergency Map", icon: MapIcon, roles: ["Admin", "Supplier", "Relief Worker"] },
  { id: "agents", label: "AI Multi-Agent Hub", icon: Bot, roles: ["Admin", "Supplier", "Relief Worker"] },
  { id: "weather", label: "Live Weather", icon: CloudRain, roles: ["Admin", "Supplier", "Relief Worker"] },
  { id: "emergencies", label: "Emergency Requests", icon: AlertTriangle, roles: ["Admin", "Supplier", "Relief Worker"] },
  { id: "allocations", label: "Smart AI Allocation", icon: GitPullRequest, roles: ["Admin", "Supplier", "Relief Worker"] },
  { id: "supplies", label: "Supply Inventory", icon: Package, roles: ["Admin", "Supplier", "Relief Worker"] },
  { id: "vehicles", label: "Vehicle Tracking", icon: Truck, roles: ["Admin", "Supplier", "Relief Worker"] },
  { id: "analytics", label: "Analytics & Reports", icon: BarChart3, roles: ["Admin", "Supplier", "Relief Worker"] },
  { id: "notifications", label: "Notifications", icon: Bell, roles: ["Admin", "Supplier", "Relief Worker"] },
];

export function Layout({
  activeTab,
  onSelectTab,
  unreadCount = 0,
  pendingApprovals = 0,
  onRunSimulationStep,
  simLoading = false,
  children,
}) {
  const { user, logout } = useAuth();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const visibleNav = NAV_ITEMS.filter((item) => item.roles.includes(user?.role));

  const handleNav = (id) => {
    onSelectTab(id);
    setSidebarOpen(false);
  };

  return (
    <div className="min-h-screen bg-navy-950 text-slate-100 flex">
      {/* Mobile backdrop */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/60 backdrop-blur-sm lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-50 w-72 bg-navy-900 border-r border-navy-700/70 flex flex-col transition-transform duration-200 lg:static lg:translate-x-0 ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex items-center justify-between px-5 py-5 border-b border-navy-700/70">
          <div className="flex items-center gap-3">
            <div className="h-10 w-10 rounded-xl bg-gradient-to-br from-red-500 to-orange-500 flex items-center justify-center shadow-lg shadow-red-500/30">
              <ShieldAlert className="h-6 w-6 text-white" />
            </div>
            <div>
              <h1 className="text-lg font-extrabold tracking-tight text-white">
                RescueNet <span className="text-orange-400">AI</span>
              </h1>
              <p className="text-[11px] font-medium text-slate-400">
                Disaster & Supply Command
              </p>
            </div>
          </div>
          <button
            className="lg:hidden text-slate-400 hover:text-white"
            onClick={() => setSidebarOpen(false)}
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
          {visibleNav.map((item) => {
            const Icon = item.icon;
            const active = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => handleNav(item.id)}
                className={`w-full flex items-center justify-between px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all ${
                  active
                    ? "bg-gradient-to-r from-red-500/20 to-orange-500/15 text-white border border-orange-500/40 shadow-sm"
                    : "text-slate-300 hover:bg-navy-800 hover:text-white border border-transparent"
                }`}
              >
                <span className="flex items-center gap-3">
                  <Icon
                    className={`h-4 w-4 ${
                      active ? "text-orange-400" : "text-slate-400"
                    }`}
                  />
                  {item.label}
                </span>
                {item.id === "notifications" && unreadCount > 0 && (
                  <span className="px-2 py-0.5 text-[11px] font-bold rounded-full bg-red-500 text-white">
                    {unreadCount}
                  </span>
                )}
                {item.id === "allocations" && pendingApprovals > 0 && (
                  <span className="px-2 py-0.5 text-[11px] font-bold rounded-full bg-orange-500 text-white">
                    {pendingApprovals}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        <div className="p-4 border-t border-navy-700/70 bg-navy-950/40">
          <div className="flex items-center justify-between gap-2 mb-3">
            <div className="min-w-0">
              <p className="text-sm font-semibold text-white truncate">
                {user?.name}
              </p>
              <p className="text-xs text-sky-300 font-medium">{user?.role}</p>
            </div>
            <button
              onClick={logout}
              title="Sign out"
              className="p-2 rounded-lg bg-navy-800 hover:bg-red-500/20 text-slate-300 hover:text-red-300 border border-navy-700 transition"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
          <p className="text-[11px] text-slate-400">
            Role access enforced • SQLite backed
          </p>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-30 bg-navy-900/90 backdrop-blur-md border-b border-navy-700/70 px-4 sm:px-6 py-3.5 flex items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden p-2 rounded-lg bg-navy-800 text-slate-200 border border-navy-700"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div>
              <h2 className="text-base sm:text-lg font-bold text-white">
                {NAV_ITEMS.find((n) => n.id === activeTab)?.label || "RescueNet AI"}
              </h2>
              <p className="text-xs text-slate-400 hidden sm:block">
                AI Multi-Agent Emergency Coordination • Central Kerala Relief Corridor (Demo)
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            <button
              onClick={onRunSimulationStep}
              disabled={simLoading}
              title="Advance simulated GPS vehicles along safe routes"
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-navy-800 hover:bg-navy-700 text-sky-300 border border-sky-500/30 text-xs font-semibold transition disabled:opacity-50"
            >
              <Activity className={`h-3.5 w-3.5 ${simLoading ? "animate-spin" : ""}`} />
              <span className="hidden sm:inline">Step Sim GPS</span>
            </button>

            <button
              onClick={() => onSelectTab("notifications")}
              className="relative p-2 rounded-xl bg-navy-800 hover:bg-navy-700 border border-navy-700 text-slate-200 transition"
            >
              <Bell className="h-4 w-4" />
              {unreadCount > 0 && (
                <span className="absolute -top-1 -right-1 h-4 min-w-[16px] px-1 rounded-full bg-red-500 text-[10px] font-bold text-white flex items-center justify-center">
                  {unreadCount}
                </span>
              )}
            </button>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 max-w-[1600px] w-full mx-auto">
          {children}
        </main>
      </div>
    </div>
  );
}
