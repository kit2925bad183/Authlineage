import React, { useEffect, useState, useCallback } from "react";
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
import { ToastProvider, useToast } from "./components/ui/Toast";
import { CommandPalette } from "./components/ui/CommandPalette";
import { JobsDrawer } from "./components/jobs/JobsDrawer";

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
import { AdminSettingsPage } from "./pages/AdminSettingsPage";
import { ReleaseComparisonPage } from "./pages/ReleaseComparisonPage";
import { PrincipalManagementPage } from "./pages/PrincipalManagementPage";
import { ScenarioBuilderPage } from "./pages/ScenarioBuilderPage";
import { MonitoringPage } from "./pages/MonitoringPage";
import { InvestigationTimelinePage } from "./pages/InvestigationTimelinePage";
import { SecurityIntelligencePage } from "./pages/SecurityIntelligencePage";
import { AuthorizationGraphPage } from "./pages/AuthorizationGraphPage";
import { InvestigationWorkspacePage } from "./pages/InvestigationWorkspacePage";
import { ReleaseReadinessPage } from "./pages/ReleaseReadinessPage";

export const AppContent: React.FC = () => {
  const [currentTab, setCurrentTab] = useState<NavTab>("dashboard");
  const [investigationFindingId, setInvestigationFindingId] = useState<string>("");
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
  const [apiHealthy, setApiHealthy] = useState<boolean>(true);
  const [isCommandPaletteOpen, setIsCommandPaletteOpen] = useState<boolean>(false);
  const [isJobsDrawerOpen, setIsJobsDrawerOpen] = useState<boolean>(false);

  const { toast } = useToast();

  // Initial load
  const loadInitialData = useCallback(async () => {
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
      setApiHealthy(true);

      if (projList.length > 0 && !selectedProject) {
        setSelectedProject(projList[0]);
      }
    } catch (err: any) {
      console.error("Failed to load initial data:", err);
      setApiHealthy(false);
      toast.error("API Connection Error", "Unable to connect to AuthLineage local engine.");
    } finally {
      setLoading(false);
    }
  }, [selectedProject, toast]);

  useEffect(() => {
    loadInitialData();
  }, [loadInitialData]);

  // When selected project changes, load its releases and routes
  const loadProjectAssets = useCallback(async (projId: string) => {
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
  }, [routeReleaseId, routeMethod, routeSearch]);

  useEffect(() => {
    if (selectedProject) {
      loadProjectAssets(selectedProject.id);
    }
  }, [selectedProject, loadProjectAssets]);

  const handleRefresh = async () => {
    await loadInitialData();
    if (selectedProject) {
      await loadProjectAssets(selectedProject.id);
    }
    toast.success("Data Refreshed", "Latest application models synchronized.");
  };

  // Global Ctrl + K listener
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key === "k") {
        e.preventDefault();
        setIsCommandPaletteOpen((prev) => !prev);
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, []);

  return (
    <div className="flex h-screen bg-brand-bg text-brand-text overflow-hidden font-sans">
      {/* Sidebar Navigation */}
      <Sidebar
        currentTab={currentTab}
        onSelectTab={(tab) => setCurrentTab(tab)}
        findingsCount={findings.length}
        apiHealthy={apiHealthy}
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
          onOpenCommandPalette={() => setIsCommandPaletteOpen(true)}
          onOpenJobsDrawer={() => setIsJobsDrawerOpen(true)}
          onNavigateTab={(tab) => setCurrentTab(tab as NavTab)}
          currentTabName={currentTab}
        />

        <main className="flex-1 overflow-y-auto p-4 sm:p-6 md:p-8">
          <div className="max-w-7xl mx-auto pb-12 animate-fade-in">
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

            {currentTab === "release_compare" && (
              <ReleaseComparisonPage
                selectedProject={selectedProject}
                releases={releases}
              />
            )}

            {currentTab === "principals" && (
              <PrincipalManagementPage
                selectedProject={selectedProject}
              />
            )}

            {currentTab === "scenarios" && (
              <ScenarioBuilderPage
                selectedProject={selectedProject}
              />
            )}

            {currentTab === "monitors" && (
              <MonitoringPage
                selectedProject={selectedProject}
              />
            )}

            {currentTab === "investigation_timeline" && (
              <InvestigationTimelinePage
                selectedProject={selectedProject}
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

            {currentTab === "intelligence" && (
              <SecurityIntelligencePage
                selectedProject={selectedProject}
                onNavigate={(tab, fid) => {
                  if (fid) setInvestigationFindingId(fid);
                  setCurrentTab(tab);
                }}
              />
            )}

            {currentTab === "auth_graph" && (
              <AuthorizationGraphPage
                selectedProject={selectedProject}
                onNavigate={(tab, fid) => {
                  if (fid) setInvestigationFindingId(fid);
                  setCurrentTab(tab);
                }}
              />
            )}

            {currentTab === "investigation_workspace" && (
              <InvestigationWorkspacePage
                selectedProject={selectedProject}
                initialFindingId={investigationFindingId}
                onNavigate={(tab, fid) => {
                  if (fid) setInvestigationFindingId(fid);
                  setCurrentTab(tab);
                }}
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
            {currentTab === "admin_settings" && <AdminSettingsPage />}
            {currentTab === "release_readiness" && <ReleaseReadinessPage />}
          </div>
        </main>
      </div>

      {/* Global Command Palette */}
      <CommandPalette
        isOpen={isCommandPaletteOpen}
        onClose={() => setIsCommandPaletteOpen(false)}
        onNavigate={(tab) => setCurrentTab(tab)}
      />

      {/* Background Jobs Drawer */}
      <JobsDrawer
        isOpen={isJobsDrawerOpen}
        onClose={() => setIsJobsDrawerOpen(false)}
      />
    </div>
  );
};

export const App: React.FC = () => {
  return (
    <ToastProvider>
      <AppContent />
    </ToastProvider>
  );
};

export default App;
