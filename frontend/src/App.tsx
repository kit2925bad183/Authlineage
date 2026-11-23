import React, { useEffect, useState } from "react";
import {
  Analysis,
  BenchmarkRun,
  DashboardSummary,
  Finding,
  Project,
  Release,
  RouteItem,
} from "./types";
import { api } from "./services/api";
import { Sidebar, NavTab } from "./components/Sidebar";
import { Navbar } from "./components/Navbar";

// Pages
import { DashboardPage } from "./pages/DashboardPage";
import { ProjectsPage } from "./pages/ProjectsPage";
import { ReleasesPage } from "./pages/ReleasesPage";
import { RoutesPage } from "./pages/RoutesPage";
import { AnalysisRunnerPage } from "./pages/AnalysisRunnerPage";
import { SreInspectorPage } from "./pages/SreInspectorPage";
import { TriageInspectorPage } from "./pages/TriageInspectorPage";
import { TimelinePage } from "./pages/TimelinePage";
import { FindingsPage } from "./pages/FindingsPage";
import { BenchmarkLabPage } from "./pages/BenchmarkLabPage";
import { ExperimentsPage } from "./pages/ExperimentsPage";
import { IntegrationsPage } from "./pages/IntegrationsPage";
import { EvidenceExplorerPage } from "./pages/EvidenceExplorerPage";
import { ReportsPage } from "./pages/ReportsPage";
import { SettingsPage } from "./pages/SettingsPage";

export const App: React.FC = () => {
  const [currentTab, setCurrentTab] = useState<NavTab>("dashboard");
  const [projects, setProjects] = useState<Project[]>([]);
  const [selectedProject, setSelectedProject] = useState<Project | null>(null);

  const [releases, setReleases] = useState<Release[]>([]);
  const [routes, setRoutes] = useState<RouteItem[]>([]);
  const [findings, setFindings] = useState<Finding[]>([]);
  const [analyses, setAnalyses] = useState<Analysis[]>([]);
  const [benchmarks, setBenchmarks] = useState<BenchmarkRun[]>([]);
  const [summary, setSummary] = useState<DashboardSummary | null>(null);

  const [selectedFinding, setSelectedFinding] = useState<Finding | null>(null);

  // Route page search and filtering state
  const [routeSearch, setRouteSearch] = useState<string>("");
  const [routeMethod, setRouteMethod] = useState<string>("");
  const [routeReleaseId, setRouteReleaseId] = useState<string>("");

  const [loading, setLoading] = useState<boolean>(true);

  // Initial load
  const loadInitialData = async () => {
    try {
      const [projList, dashSummary, findingsList, analysesList, benchList] = await Promise.all([
        api.getProjects(),
        api.getDashboardSummary(),
        api.getFindings(),
        api.getAnalyses(),
        api.getBenchmarks(),
      ]);

      setProjects(projList);
      setSummary(dashSummary);
      setFindings(findingsList);
      setAnalyses(analysesList);
      setBenchmarks(benchList);

      if (projList.length > 0 && !selectedProject) {
        setSelectedProject(projList[0]);
      }
    } catch (err) {
      console.error("Failed to load initial data:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadInitialData();
  }, []);

  // When selected project changes, load its releases and routes
  const loadProjectAssets = async (projId: string) => {
    try {
      const [relList, routeList] = await Promise.all([
        api.getReleases(projId),
        api.getRoutes({
          projectId: projId,
          releaseId: routeReleaseId || undefined,
          method: routeMethod || undefined,
          search: routeSearch || undefined,
        }),
      ]);
      setReleases(relList);
      setRoutes(routeList);
    } catch (err) {
      console.error("Failed to load project assets:", err);
    }
  };

  useEffect(() => {
    if (selectedProject) {
      loadProjectAssets(selectedProject.id);
    }
  }, [selectedProject, routeSearch, routeMethod, routeReleaseId]);

  const handleRefresh = async () => {
    await loadInitialData();
    if (selectedProject) {
      await loadProjectAssets(selectedProject.id);
    }
  };

  return (
    <div className="flex h-screen bg-slate-50 dark:bg-slate-950 overflow-hidden font-sans">
      {/* Sidebar Navigation */}
      <Sidebar
        currentTab={currentTab}
        onSelectTab={(tab) => setCurrentTab(tab)}
        findingsCount={findings.length}
      />

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        <Navbar
          projects={projects}
          selectedProject={selectedProject}
          onSelectProject={(p) => {
            setSelectedProject(p);
            setRouteReleaseId("");
          }}
          onRunAnalysisClick={() => setCurrentTab("analysis")}
          currentTabName={currentTab}
        />

        <main className="flex-1 overflow-y-auto p-6 md:p-8">
          <div className="max-w-7xl mx-auto pb-12">
            {currentTab === "dashboard" && (
              <DashboardPage
                summary={summary}
                selectedProject={selectedProject}
                onNavigate={(tab) => setCurrentTab(tab)}
                onSelectFinding={(f) => {
                  setSelectedFinding(f);
                  setCurrentTab("findings");
                }}
              />
            )}

            {currentTab === "projects" && (
              <ProjectsPage
                projects={projects}
                onRefresh={handleRefresh}
                onSelectProject={(p) => {
                  setSelectedProject(p);
                  setCurrentTab("releases");
                }}
              />
            )}

            {currentTab === "releases" && (
              <ReleasesPage
                selectedProject={selectedProject}
                releases={releases}
                onRefresh={handleRefresh}
              />
            )}

            {currentTab === "routes" && (
              <RoutesPage
                selectedProject={selectedProject}
                releases={releases}
                routes={routes}
                searchTerm={routeSearch}
                onSearchChange={setRouteSearch}
                selectedMethod={routeMethod}
                onMethodChange={setRouteMethod}
                selectedReleaseId={routeReleaseId}
                onReleaseChange={setRouteReleaseId}
              />
            )}

            {currentTab === "analysis" && (
              <AnalysisRunnerPage
                selectedProject={selectedProject}
                releases={releases}
                onAnalysisCompleted={handleRefresh}
                onNavigate={(tab) => setCurrentTab(tab)}
              />
            )}

            {currentTab === "sre" && <SreInspectorPage analyses={analyses} />}

            {currentTab === "triage" && <TriageInspectorPage analyses={analyses} />}

            {currentTab === "timeline" && (
              <TimelinePage selectedProject={selectedProject} releases={releases} />
            )}

            {currentTab === "findings" && (
              <FindingsPage
                findings={findings}
                selectedFinding={selectedFinding}
                onSelectFinding={setSelectedFinding}
              />
            )}

            {currentTab === "benchmarks" && (
              <BenchmarkLabPage
                benchmarks={benchmarks}
                onRefresh={handleRefresh}
                onNavigate={(tab) => setCurrentTab(tab)}
              />
            )}

            {currentTab === "experiments" && <ExperimentsPage />}
            {currentTab === "integrations" && <IntegrationsPage />}
            {currentTab === "evidence" && <EvidenceExplorerPage findings={findings} />}

            {currentTab === "reports" && <ReportsPage selectedProject={selectedProject} />}

            {currentTab === "settings" && <SettingsPage />}
          </div>
        </main>
      </div>
    </div>
  );
};
export default App;

