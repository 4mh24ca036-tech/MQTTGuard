import { useCallback, useEffect, useState } from "react";
import { fetchHealth, loadEvaluation } from "./api.ts";
import type { ApiSample, Evaluation, Health } from "./api.ts";
import { navigation } from "./navigation.ts";
import type { NavigationId } from "./navigation.ts";
import type { AnalysisRun } from "./records.ts";
import { AboutPage, CategoriesPage, OverviewPage } from "./pages/overview.tsx";
import { AdvancedToolsPage, StartAnalysisPage } from "./pages/analyse.tsx";
import { HistoryPage, PerformancePage } from "./pages/results.tsx";

function App() {
  const [activeSection, setActiveSection] = useState<NavigationId>("overview");
  const [health, setHealth] = useState<Health>({
    connected: false,
    modelLoaded: false,
    checkedAt: null,
  });
  const [baseline, setBaseline] = useState<Evaluation | null>(null);
  const [apiSample, setApiSample] = useState<ApiSample | null>(null);
  const [dataError, setDataError] = useState("");
  const [runs, setRuns] = useState<AnalysisRun[]>([]);

  useEffect(() => {
    let active = true;
    const check = async () => {
      const next = await fetchHealth();
      if (active) setHealth(next);
    };
    void check();
    const intervalId = window.setInterval(check, 15000);
    return () => {
      active = false;
      window.clearInterval(intervalId);
    };
  }, []);

  useEffect(() => {
    let active = true;
    loadEvaluation()
      .then(({ baseline: baselineData, apiSample: sampleData }) => {
        if (!active) return;
        setBaseline(baselineData);
        setApiSample(sampleData);
        setDataError("");
      })
      .catch((error: unknown) => {
        if (active) {
          setDataError(error instanceof Error ? error.message : "Could not load evaluation data.");
        }
      });
    return () => {
      active = false;
    };
  }, []);

  const addRun = useCallback((run: AnalysisRun) => {
    setRuns((current) => [run, ...current].slice(0, 20));
  }, []);

  const activeTitle = navigation.find((item) => item.id === activeSection)?.label ?? "Overview";

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <a
          className="brand"
          href="#overview"
          onClick={(event) => {
            event.preventDefault();
            setActiveSection("overview");
          }}
        >
          <span className="brand-mark" aria-hidden="true">
            <svg viewBox="0 0 36 36" role="img">
              <path d="M18 3.5 29.5 10v16L18 32.5 6.5 26V10L18 3.5Z" />
              <path d="M12 18h4l2.2-5 3.8 10 2-5H27" />
            </svg>
          </span>
          <span className="brand-copy">
            <strong>MQTTGuard</strong>
            <small>NETWORK TRAFFIC ANALYSIS</small>
          </span>
        </a>

        <div className="workspace-label">WORKSPACE</div>
        <div className="workspace-chip">
          <span className="workspace-dot" /> MQTT anomaly lab
        </div>

        <nav className="side-nav" aria-label="Dashboard sections">
          <div className="nav-caption">DASHBOARD</div>
          {navigation.map((item) => (
            <button
              className={`nav-item ${activeSection === item.id ? "active" : ""}`}
              key={item.id}
              onClick={() => setActiveSection(item.id)}
              type="button"
            >
              <span className="nav-icon" aria-hidden="true">
                {item.icon}
              </span>
              <span>{item.label}</span>
              {item.id === "analyse" && <span className="nav-live-dot" />}
            </button>
          ))}
        </nav>

        <div className="sidebar-spacer" />
        <div className="sidebar-health">
          <div className={`status-indicator ${health.connected && health.modelLoaded ? "online" : ""}`} />
          <div>
            <strong>
              {health.connected
                ? health.modelLoaded
                  ? "API operational"
                  : "Model unavailable"
                : "API disconnected"}
            </strong>
            <span>{health.connected ? "Local inference endpoint" : "Waiting for backend"}</span>
          </div>
          <span className="status-pulse" />
        </div>
        <div className="sidebar-version">
          RESEARCH BUILD <span>v1.1</span>
        </div>
      </aside>

      <main className="main-content" id={activeSection}>
        <header className="topbar">
          <div className="breadcrumbs">
            <span>MQTTGuard</span>
            <i>/</i>
            <strong>{activeTitle}</strong>
          </div>
          <div className="topbar-right">
            <span className="environment-tag">
              <span /> LOCAL ENVIRONMENT
            </span>
            <div className={`connection-pill ${health.connected ? "connected" : "disconnected"}`}>
              <span className="pill-dot" />
              {health.connected ? "Backend connected" : "Backend offline"}
            </div>
            <button className="avatar" aria-label="MQTTGuard research workspace">
              MG
            </button>
          </div>
        </header>

        <nav className="mobile-nav" aria-label="Dashboard sections">
          {navigation.map((item) => (
            <button
              className={activeSection === item.id ? "active" : ""}
              key={item.id}
              onClick={() => setActiveSection(item.id)}
              type="button"
            >
              {item.label}
            </button>
          ))}
        </nav>

        {dataError && (
          <div className="data-error" role="alert">
            {dataError}
          </div>
        )}
        {activeSection === "overview" && (
          <OverviewPage
            health={health}
            baseline={baseline}
            apiSample={apiSample}
            runCount={runs.length}
            onNavigate={setActiveSection}
          />
        )}
        {activeSection === "analyse" && <StartAnalysisPage onRun={addRun} />}
        {activeSection === "history" && <HistoryPage runs={runs} onNavigate={setActiveSection} />}
        {activeSection === "performance" && (
          <PerformancePage baseline={baseline} apiSample={apiSample} />
        )}
        {activeSection === "categories" && <CategoriesPage />}
        {activeSection === "advanced" && <AdvancedToolsPage onRun={addRun} />}
        {activeSection === "about" && <AboutPage onNavigate={setActiveSection} />}

        <footer className="page-footer">
          <span>
            MQTTGuard <span className="footer-separator">·</span> Research prototype
          </span>
          <span>Predictions are exploratory and should not be used as the sole security control.</span>
        </footer>
      </main>
    </div>
  );
}

export default App;
