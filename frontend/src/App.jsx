import { useCallback, useEffect, useState } from "react";
import { apiRequest } from "./api/client";
import { Layout } from "./components/Layout";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { ToastProvider, useToast } from "./context/ToastContext";
import { AgentsPage } from "./pages/AgentsPage";
import { AllocationsPage } from "./pages/AllocationsPage";
import { AnalyticsPage } from "./pages/AnalyticsPage";
import { DashboardPage } from "./pages/DashboardPage";
import { EmergenciesPage } from "./pages/EmergenciesPage";
import { LoginPage } from "./pages/LoginPage";
import { MapPage } from "./pages/MapPage";
import { NotificationsPage } from "./pages/NotificationsPage";
import { RegisterPage } from "./pages/RegisterPage";
import { SuppliesPage } from "./pages/SuppliesPage";
import { VehiclesPage } from "./pages/VehiclesPage";
import { WeatherPage } from "./pages/WeatherPage";

function AppShell() {
  const { user, loading } = useAuth();
  const { addToast } = useToast();
  const [authMode, setAuthMode] = useState("login");
  const [activeTab, setActiveTab] = useState("dashboard");

  const [summary, setSummary] = useState(null);
  const [mapData, setMapData] = useState(null);
  const [weather, setWeather] = useState(null);
  const [agentsData, setAgentsData] = useState(null);
  const [suppliesData, setSuppliesData] = useState(null);
  const [suppliers, setSuppliers] = useState([]);
  const [vehiclesData, setVehiclesData] = useState(null);
  const [emergencies, setEmergencies] = useState([]);
  const [allocations, setAllocations] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const [notificationsData, setNotificationsData] = useState(null);

  const [runningAgents, setRunningAgents] = useState(false);
  const [simLoading, setSimLoading] = useState(false);
  const [weatherLoading, setWeatherLoading] = useState(false);

  const loadAll = useCallback(async () => {
    if (!user) return;
    try {
      const [
        sumRes,
        mapRes,
        wxRes,
        agRes,
        supRes,
        depsRes,
        vehRes,
        emRes,
        alRes,
        anRes,
        notRes,
      ] = await Promise.all([
        apiRequest("/api/dashboard/summary"),
        apiRequest("/api/map/data"),
        apiRequest("/api/weather"),
        apiRequest("/api/agents"),
        apiRequest("/api/supplies"),
        apiRequest("/api/suppliers"),
        apiRequest("/api/vehicles"),
        apiRequest("/api/emergencies"),
        apiRequest("/api/allocations"),
        apiRequest("/api/analytics"),
        apiRequest("/api/notifications"),
      ]);
      setSummary(sumRes);
      setMapData(mapRes);
      setWeather(wxRes);
      setAgentsData(agRes);
      setSuppliesData(supRes);
      setSuppliers(depsRes.suppliers || []);
      setVehiclesData(vehRes);
      setEmergencies(emRes.emergencies || []);
      setAllocations(alRes.allocations || []);
      setAnalytics(anRes);
      setNotificationsData(notRes);
    } catch (err) {
      addToast(err.message, "error");
    }
  }, [user, addToast]);

  useEffect(() => {
    if (user) {
      setActiveTab("dashboard");
      loadAll();
    } else {
      setSummary(null);
      setMapData(null);
      setWeather(null);
      setAgentsData(null);
      setSuppliesData(null);
      setSuppliers([]);
      setVehiclesData(null);
      setEmergencies([]);
      setAllocations([]);
      setAnalytics(null);
      setNotificationsData(null);
    }
  }, [user, loadAll]);

  const handleRunAgents = async () => {
    setRunningAgents(true);
    try {
      const res = await apiRequest("/api/agents/run", {
        method: "POST",
        body: JSON.stringify({}),
      });
      const count = res.outcome?.created_proposals?.length || 0;
      addToast(
        count > 0
          ? `Coordinator Agent generated ${count} new dispatch proposal(s) for Admin approval!`
          : "Multi-agent coordination cycle completed. All active requests checked.",
        "info"
      );
      await loadAll();
    } catch (err) {
      addToast(err.message, "error");
    } finally {
      setRunningAgents(false);
    }
  };

  const handleProposeForEmergency = async (emergencyId) => {
    setRunningAgents(true);
    try {
      const res = await apiRequest(`/api/allocations/propose/${emergencyId}`, {
        method: "POST",
      });
      const count = res.result?.created_proposals?.length || 0;
      if (count > 0) {
        addToast("AI Coordinator generated a safe allocation proposal for Admin approval!");
        setActiveTab("allocations");
      } else {
        const reason = res.result?.skipped?.[0]?.reason || "No proposal generated.";
        addToast(reason, "info");
      }
      await loadAll();
    } catch (err) {
      addToast(err.message, "error");
    } finally {
      setRunningAgents(false);
    }
  };

  const handleStepSimulation = async () => {
    setSimLoading(true);
    try {
      const res = await apiRequest("/api/vehicles/simulate/step", {
        method: "POST",
      });
      const moved = res.advanced?.length || 0;
      const done = res.completed?.length || 0;
      addToast(
        done > 0
          ? `Simulated GPS: ${done} delivery completed, ${moved} vehicle(s) advanced.`
          : moved > 0
          ? `Simulated GPS: ${moved} active vehicle(s) moved to next waypoint.`
          : "No In Transit vehicles to advance right now.",
        "info"
      );
      await loadAll();
    } catch (err) {
      addToast(err.message, "error");
    } finally {
      setSimLoading(false);
    }
  };

  const handleRefreshWeather = async (force = true) => {
    setWeatherLoading(true);
    try {
      const res = await apiRequest(`/api/weather?refresh=${force}`);
      setWeather(res);
      addToast(`Weather updated (${res.source_summary})`, "info");
    } catch (err) {
      addToast(err.message, "error");
    } finally {
      setWeatherLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-navy-950 flex items-center justify-center text-white text-sm font-semibold">
        Initializing RescueNet AI Command Center...
      </div>
    );
  }

  if (!user) {
    return authMode === "login" ? (
      <LoginPage onSwitchToRegister={() => setAuthMode("register")} />
    ) : (
      <RegisterPage onSwitchToLogin={() => setAuthMode("login")} />
    );
  }

  return (
    <Layout
      activeTab={activeTab}
      onSelectTab={setActiveTab}
      unreadCount={notificationsData?.unread_count ?? summary?.kpis?.unread_notifications ?? 0}
      pendingApprovals={summary?.kpis?.pending_approvals ?? 0}
      onRunSimulationStep={handleStepSimulation}
      simLoading={simLoading}
    >
      {activeTab === "dashboard" && (
        <DashboardPage
          summary={summary}
          mapData={mapData}
          onNavigate={setActiveTab}
          onRunAgents={handleRunAgents}
          runningAgents={runningAgents}
          userRole={user.role}
        />
      )}
      {activeTab === "map" && (
        <MapPage mapData={mapData} onRefresh={loadAll} userRole={user.role} />
      )}
      {activeTab === "agents" && (
        <AgentsPage
          agentsData={agentsData}
          onRunAgents={handleRunAgents}
          runningAgents={runningAgents}
          onRefresh={loadAll}
          userRole={user.role}
        />
      )}
      {activeTab === "weather" && (
        <WeatherPage
          weather={weather}
          onRefresh={handleRefreshWeather}
          loading={weatherLoading}
        />
      )}
      {activeTab === "emergencies" && (
        <EmergenciesPage
          emergencies={emergencies}
          onRefresh={loadAll}
          onRunForEmergency={handleProposeForEmergency}
          userRole={user.role}
        />
      )}
      {activeTab === "allocations" && (
        <AllocationsPage
          allocations={allocations}
          onRefresh={loadAll}
          onRunAgents={handleRunAgents}
          runningAgents={runningAgents}
          userRole={user.role}
        />
      )}
      {activeTab === "supplies" && (
        <SuppliesPage
          suppliesData={suppliesData}
          suppliers={suppliers}
          onRefresh={loadAll}
          user={user}
        />
      )}
      {activeTab === "vehicles" && (
        <VehiclesPage
          vehiclesData={vehiclesData}
          mapData={mapData}
          onRefresh={loadAll}
          onStepSimulation={handleStepSimulation}
          simLoading={simLoading}
          userRole={user.role}
        />
      )}
      {activeTab === "analytics" && <AnalyticsPage analytics={analytics} />}
      {activeTab === "notifications" && (
        <NotificationsPage notificationsData={notificationsData} onRefresh={loadAll} />
      )}
    </Layout>
  );
}

export default function App() {
  return (
    <ToastProvider>
      <AuthProvider>
        <AppShell />
      </AuthProvider>
    </ToastProvider>
  );
}
