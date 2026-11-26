import {
  Analysis,
  BenchmarkRun,
  DashboardSummary,
  Finding,
  Project,
  Release,
  RouteItem,
} from "../types";

const BASE_URL = (import.meta as any).env?.VITE_API_URL || "/api";

async function request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const url = `${BASE_URL}${endpoint}`;
  const token = localStorage.getItem("authlineage_token") || sessionStorage.getItem("authlineage_token");
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(options.headers as Record<string, string> || {}),
  };

  const response = await fetch(url, {
    credentials: "include",
    ...options,
    headers,
  });
  if (!response.ok) {
    let errorMsg = `HTTP Error ${response.status}: ${response.statusText}`;
    try {
      const errJson = await response.json();
      if (errJson.error) errorMsg = errJson.error;
    } catch (_) { }
    throw new Error(errorMsg);
  }

  // Return text if csv or markdown, or blob if pdf
  const contentType = response.headers.get("content-type");
  if (contentType && (contentType.includes("text/csv") || contentType.includes("text/markdown"))) {
    return (await response.text()) as unknown as T;
  }
  if (contentType && contentType.includes("application/pdf")) {
    return (await response.blob()) as unknown as T;
  }

  return response.json();
}

export const api = {
  getHealth: () => request<any>("/health"),
  getDashboardSummary: () => request<DashboardSummary>("/dashboard/summary"),

  // Projects
  getProjects: () => request<Project[]>("/projects"),
  getProject: (id: string) => request<Project>(`/projects/${id}`),
  createProject: (data: Partial<Project>) =>
    request<Project>("/projects", { method: "POST", body: JSON.stringify(data) }),
  updateProject: (id: string, data: Partial<Project>) =>
    request<Project>(`/projects/${id}`, { method: "PUT", body: JSON.stringify(data) }),
  deleteProject: (id: string) =>
    request<{ status: string; id: string }>(`/projects/${id}`, { method: "DELETE" }),

  // Releases
  getReleases: (projectId: string) =>
    request<Release[]>(`/projects/${projectId}/releases`),
  createRelease: (projectId: string, data: Partial<Release>) =>
    request<Release>(`/projects/${projectId}/releases`, { method: "POST", body: JSON.stringify(data) }),

  // Routes
  getRoutes: (params: { projectId?: string; releaseId?: string; method?: string; search?: string; limit?: number }) => {
    const q = new URLSearchParams();
    if (params.projectId) q.append("project_id", params.projectId);
    if (params.releaseId) q.append("release_id", params.releaseId);
    if (params.method) q.append("method", params.method);
    if (params.search) q.append("search", params.search);
    if (params.limit) q.append("limit", params.limit.toString());
    const path = params.projectId ? `/projects/${params.projectId}/routes?${q}` : `/projects/proj-doc-bench/routes?${q}`;
    return request<RouteItem[]>(path);
  },

  // Analyses
  getAnalyses: (projectId?: string) =>
    request<Analysis[]>(`/analyses${projectId ? `?project_id=${projectId}` : ""}`),
  getAnalysis: (id: string) => request<Analysis>(`/analyses/${id}`),
  runAnalysis: (data: {
    project_id: string;
    vuln_rel_id: string;
    fixed_rel_id: string;
    later_rel_id: string;
    name?: string;
    seed?: number;
    triage_mode?: string;
  }) => request<Analysis>("/analyses", { method: "POST", body: JSON.stringify(data) }),

  // Findings
  getFindings: (params?: { projectId?: string; analysisId?: string }) => {
    const q = new URLSearchParams();
    if (params?.projectId) q.append("project_id", params.projectId);
    if (params?.analysisId) q.append("analysis_id", params.analysisId);
    return request<Finding[]>(`/findings?${q}`);
  },
  getFinding: (id: string) => request<Finding>(`/findings/${id}`),

  // Benchmarks & Experiments
  getBenchmarks: () => request<BenchmarkRun[]>("/benchmarks"),
  getBenchmark: (id: string) => request<BenchmarkRun>(`/benchmarks/${id}`),
  runBenchmark: (data: { n_instances: number; seed: number }) =>
    request<BenchmarkRun>("/benchmarks/run", { method: "POST", body: JSON.stringify(data) }),
  getExperimentsResults: () => request<any>("/experiments/results"),

  // Evidence
  getEvidence: (id: string) => request<any>(`/evidence/${id}`),

  // Policy Evolution Triage (Phase 6)
  evaluateTriage: (data: any) =>
    request<any>("/v1/triage/evaluate", { method: "POST", body: JSON.stringify(data) }),
  getTriageRun: (id: string) => request<any>(`/v1/triage/${id}`),
  getTriageEvidence: (id: string) => request<any>(`/v1/triage/${id}/evidence`),
  getTriageExplanation: (id: string) => request<any>(`/v1/triage/${id}/explanation`),
  reEvaluateTriage: (id: string, data: { mode?: string; evidence_items?: any[] }) =>
    request<any>(`/v1/triage/${id}/re-evaluate`, { method: "POST", body: JSON.stringify(data) }),
  getTriageRuns: (params?: { projectId?: string; releaseId?: string; outcome?: string; limit?: number }) => {
    const q = new URLSearchParams();
    if (params?.projectId) q.append("project_id", params.projectId);
    if (params?.releaseId) q.append("release_id", params.releaseId);
    if (params?.outcome) q.append("outcome", params.outcome);
    if (params?.limit) q.append("limit", params.limit.toString());
    return request<any>(`/v1/triage/runs?${q}`);
  },
  getTriageFindings: (params?: { projectId?: string; releaseId?: string; outcome?: string; severity?: string }) => {
    const q = new URLSearchParams();
    if (params?.projectId) q.append("project_id", params.projectId);
    if (params?.releaseId) q.append("release_id", params.releaseId);
    if (params?.outcome) q.append("outcome", params.outcome);
    if (params?.severity) q.append("severity", params.severity);
    return request<Finding[]>(`/v1/triage/findings?${q}`);
  },

  // Reports
  generateReport: (data: { type: string; format: string; project_id?: string; benchmark_id?: string }) =>
    request<any>("/reports/generate", { method: "POST", body: JSON.stringify(data) }),

  // Settings
  getSettings: () => request<any>("/settings"),

  // Phase 7: Regression Localization
  evaluateLocalization: (data: any) =>
    request<any>("/v1/localization/evaluate", { method: "POST", body: JSON.stringify(data) }),
  getLocalizationRuns: (projectId?: string) =>
    request<any>(`/v1/localization/runs${projectId ? `?project_id=${projectId}` : ""}`),
  getLocalizationDetail: (id: string) =>
    request<any>(`/v1/localization/${id}`),

  // Phase 7: Benchmark Framework
  createBenchmarkDataset: (data: { master_seed: number; n_instances: number }) =>
    request<any>("/v1/benchmark/datasets", { method: "POST", body: JSON.stringify(data) }),
  getBenchmarkDatasets: () => request<any>("/v1/benchmark/datasets"),
  getBenchmarkCases: (datasetId?: string, category?: string) => {
    const q = new URLSearchParams();
    if (datasetId) q.append("dataset_id", datasetId);
    if (category) q.append("category", category);
    return request<any>(`/v1/benchmark/cases?${q}`);
  },
  getBenchmarkManifest: () => request<any>("/v1/benchmark/manifest"),
  runBenchmarkMethod: (data: { method_id: string; dataset_id?: string; n_instances?: number }) =>
    request<any>("/v1/benchmark/run-method", { method: "POST", body: JSON.stringify(data) }),
  getBenchmarkMethodRuns: (datasetId?: string) =>
    request<any>(`/v1/benchmark/runs${datasetId ? `?dataset_id=${datasetId}` : ""}`),

  // Phase 7: Content-Addressed Storage
  verifyStorageRecord: (hash: string) => request<any>(`/v1/storage/verify/${hash}`),
  getStorageRecord: (hash: string) => request<any>(`/v1/storage/record/${hash}`),
  exportStorageBundle: (hashes: string[]) =>
    request<any>("/v1/storage/export-bundle", { method: "POST", body: JSON.stringify({ hashes }) }),

  // Phase 8: Comprehensive Experiments & Research Results
  getExperiments: () => request<any>("/v1/experiments"),
  getLatestExperiment: () => request<any>("/v1/experiments/latest"),
  getExperimentSummary: (id: string) => request<any>(`/v1/experiments/${id}`),
  getExperimentMetrics: (id: string) => request<any>(`/v1/experiments/${id}/metrics`),
  getExperimentMethods: (id: string) => request<any>(`/v1/experiments/${id}/methods`),
  getExperimentStatistics: (id: string) => request<any>(`/v1/experiments/${id}/statistics`),
  getExperimentCases: (id: string, params?: { category?: string; is_regression?: boolean; limit?: number; offset?: number }) => {
    const q = new URLSearchParams();
    if (params?.category) q.append("category", params.category);
    if (params?.is_regression !== undefined) q.append("is_regression", String(params.is_regression));
    if (params?.limit) q.append("limit", String(params.limit));
    if (params?.offset) q.append("offset", String(params.offset));
    return request<any>(`/v1/experiments/${id}/cases?${q}`);
  },
  // Phase 9: Real-World Application Integrations
  getIntegrations: () => request<any>("/v1/integrations"),
  getIntegrationsMatrix: () => request<any>("/v1/integrations/matrix"),
  getIntegrationDetail: (id: string) => request<any>(`/v1/integrations/${id}`),
  getIntegrationEnvironments: (id: string) => request<any>(`/v1/integrations/${id}/environments`),
  getIntegrationObservations: (id: string) => request<any>(`/v1/integrations/${id}/observations`),
  getIntegrationEvidence: (id: string) => request<any>(`/v1/integrations/${id}/evidence`),
  getIntegrationReport: (id: string) => request<any>(`/v1/integrations/${id}/report`),

  // Phase 12: Production Readiness & Enterprise Features
  // Onboarding
  probeOnboardingTarget: (target_url: string) =>
    request<any>("/onboarding/probe", { method: "POST", body: JSON.stringify({ target_url }) }),
  introspectOnboardingRoutes: (target_url: string, openapi_path?: string) =>
    request<any>("/onboarding/introspect", { method: "POST", body: JSON.stringify({ target_url, openapi_path }) }),
  verifyOnboardingPrincipal: (data: any) =>
    request<any>("/onboarding/principals/verify", { method: "POST", body: JSON.stringify(data) }),
  completeOnboarding: (data: any) =>
    request<any>("/onboarding/complete", { method: "POST", body: JSON.stringify(data) }),

  // Background Jobs
  getJobs: (status?: string) =>
    request<any[]>(`/jobs${status ? `?status=${status}` : ""}`),
  getJob: (id: string) => request<any>(`/jobs/${id}`),
  submitJob: (data: { job_type: string; payload: any }) =>
    request<any>("/jobs", { method: "POST", body: JSON.stringify(data) }),
  cancelJob: (id: string) =>
    request<any>(`/jobs/${id}/cancel`, { method: "POST" }),

  // Finding Workflow, Comments & Prioritization
  updateFinding: (id: string, data: { workflow_status?: string; notes?: string; priority_override?: number }) =>
    request<Finding>(`/findings/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  addFindingComment: (id: string, comment_text: string, author?: string) =>
    request<any>(`/findings/${id}/comments`, { method: "POST", body: JSON.stringify({ comment_text, author }) }),
  getFindingComments: (id: string) =>
    request<any[]>(`/findings/${id}/comments`),
  getFindingAudit: (id: string) =>
    request<any[]>(`/findings/${id}/audit`),

  // Notifications
  getNotifications: (unreadOnly?: boolean) =>
    request<{ notifications: any[]; unread_count: number }>(`/notifications${unreadOnly ? "?unread_only=true" : ""}`),
  markNotificationRead: (id: string) =>
    request<any>(`/notifications/${id}/read`, { method: "POST" }),
  markAllNotificationsRead: () =>
    request<any>("/notifications/read-all", { method: "POST" }),

  // Workspaces & Auth Keys
  getWorkspaces: () => request<any[]>("/workspaces"),
  createWorkspace: (data: { name: string; slug?: string }) =>
    request<any>("/workspaces", { method: "POST", body: JSON.stringify(data) }),
  getApiKeys: () => request<any[]>("/auth/keys"),
  createApiKey: (data: { name: string; role?: string; expires_in_days?: number }) =>
    request<any>("/auth/keys", { method: "POST", body: JSON.stringify(data) }),

  // Hot Backup
  createBackup: () => request<any>("/admin/backup", { method: "POST" }),

  // Phase 13: Real-World Workflows
  // Release Comparison
  compareReleases: (baseReleaseId: string, targetReleaseId: string) =>
    request<any>("/releases/compare", { method: "POST", body: JSON.stringify({ base_release_id: baseReleaseId, target_release_id: targetReleaseId }) }),

  // Principals
  getPrincipals: (projectId: string) =>
    request<any[]>(`/projects/${projectId}/principals`),
  createPrincipal: (projectId: string, data: any) =>
    request<any>(`/projects/${projectId}/principals`, { method: "POST", body: JSON.stringify(data) }),
  getPrincipal: (id: string) =>
    request<any>(`/principals/${id}`),
  updatePrincipal: (id: string, data: any) =>
    request<any>(`/principals/${id}`, { method: "PUT", body: JSON.stringify(data) }),
  deletePrincipal: (id: string) =>
    request<{ status: string }>(`/principals/${id}`, { method: "DELETE" }),
  validatePrincipal: (id: string) =>
    request<any>(`/principals/${id}/validate`, { method: "POST" }),

  // Scenarios
  getScenarios: (projectId: string) =>
    request<any[]>(`/projects/${projectId}/scenarios`),
  createScenario: (projectId: string, data: any) =>
    request<any>(`/projects/${projectId}/scenarios`, { method: "POST", body: JSON.stringify(data) }),
  getScenario: (id: string) =>
    request<any>(`/scenarios/${id}`),
  updateScenario: (id: string, data: any) =>
    request<any>(`/scenarios/${id}`, { method: "PUT", body: JSON.stringify(data) }),
  deleteScenario: (id: string) =>
    request<{ status: string }>(`/scenarios/${id}`, { method: "DELETE" }),
  runScenario: (id: string) =>
    request<any>(`/scenarios/${id}/run`, { method: "POST" }),
  runAllScenarios: (projectId: string) =>
    request<any>(`/projects/${projectId}/scenarios/run-all`, { method: "POST" }),

  // Continuous Monitors
  getMonitors: (projectId?: string) =>
    request<any[]>(projectId ? `/projects/${projectId}/monitors` : "/monitors"),
  createMonitor: (projectId: string, data: any) =>
    request<any>(`/projects/${projectId}/monitors`, { method: "POST", body: JSON.stringify(data) }),
  getMonitor: (id: string) =>
    request<any>(`/monitors/${id}`),
  updateMonitor: (id: string, data: any) =>
    request<any>(`/monitors/${id}`, { method: "PUT", body: JSON.stringify(data) }),
  deleteMonitor: (id: string) =>
    request<{ status: string }>(`/monitors/${id}`, { method: "DELETE" }),
  triggerMonitor: (id: string, data?: any) =>
    request<any>(`/monitors/${id}/trigger`, { method: "POST", body: JSON.stringify(data || {}) }),

  // Timeline
  getTimelineEvents: (params?: { projectId?: string; releaseId?: string; eventType?: string; severity?: string; limit?: number; offset?: number }) => {
    const q = new URLSearchParams();
    if (params?.projectId) q.append("project_id", params.projectId);
    if (params?.releaseId) q.append("release_id", params.releaseId);
    if (params?.eventType) q.append("event_type", params.eventType);
    if (params?.severity) q.append("severity", params.severity);
    if (params?.limit) q.append("limit", params.limit.toString());
    if (params?.offset) q.append("offset", params.offset.toString());
    return request<any[]>(`/timeline?${q}`);
  },
  getTimelineSummary: (projectId?: string) =>
    request<any>(`/timeline/summary${projectId ? `?project_id=${projectId}` : ""}`),

  // Phase 15: Advanced Security Intelligence & AI-Assisted Investigation
  getIntelligenceCrossRelease: (projectId?: string) =>
    request<any>(`/intelligence/cross-release${projectId ? `?project_id=${projectId}` : ""}`),
  getIntelligenceGraph: (projectId?: string, releaseIds?: string[], maxDepth?: number, nodeTypes?: string[]) => {
    const q = new URLSearchParams();
    if (projectId) q.append("project_id", projectId);
    if (releaseIds && releaseIds.length) q.append("release_ids", releaseIds.join(","));
    if (maxDepth) q.append("max_depth", maxDepth.toString());
    if (nodeTypes && nodeTypes.length) q.append("node_types", nodeTypes.join(","));
    return request<any>(`/intelligence/graph?${q}`);
  },
  getIntelligenceSubgraph: (projectId: string, centerNodeId: string, maxDepth?: number, nodeTypes?: string[]) => {
    const q = new URLSearchParams({ project_id: projectId, center_node_id: centerNodeId });
    if (maxDepth) q.append("max_depth", maxDepth.toString());
    if (nodeTypes && nodeTypes.length) q.append("node_types", nodeTypes.join(","));
    return request<any>(`/intelligence/subgraph?${q}`);
  },
  getFindingRisk: (findingId: string) =>
    request<any>(`/intelligence/risk/${findingId}`),
  batchScoreFindings: (findingIds: string[]) =>
    request<{ results: any[] }>("/intelligence/risk/batch", { method: "POST", body: JSON.stringify({ finding_ids: findingIds }) }),
  getEvidenceQuality: (findingId: string) =>
    request<any>(`/intelligence/evidence-quality/${findingId}`),
  getFindingContext: (findingId: string, projectId?: string) =>
    request<any>(`/intelligence/context/${findingId}${projectId ? `?project_id=${projectId}` : ""}`),
  queryAssistant: (findingId: string, query: string, projectId?: string) =>
    request<any>("/intelligence/assistant/query", { method: "POST", body: JSON.stringify({ finding_id: findingId, query, project_id: projectId }) }),
  getRecommendations: (findingId: string) =>
    request<{ recommendations: any[] }>(`/intelligence/recommendations/${findingId}`),
  searchSecurity: (projectId: string, query: string, limit?: number) =>
    request<any>("/intelligence/search", { method: "POST", body: JSON.stringify({ project_id: projectId, query, limit: limit || 50 }) }),
  getInvestigationNotes: (findingId: string) =>
    request<{ notes: any[] }>(`/intelligence/notes?finding_id=${findingId}`),
  addInvestigationNote: (findingId: string, authorEmail: string, noteText: string) =>
    request<any>("/intelligence/notes", { method: "POST", body: JSON.stringify({ finding_id: findingId, author_email: authorEmail, note_text: noteText }) }),
  submitEvidenceReview: (evidenceId: string, findingId: string, reviewerEmail: string, status: string, notes?: string) =>
    request<any>("/intelligence/evidence-reviews", { method: "POST", body: JSON.stringify({ evidence_id: evidenceId, finding_id: findingId, reviewer_email: reviewerEmail, status, notes: notes || "" }) }),
  getFindingLinks: (findingId: string) =>
    request<{ links: any[] }>(`/intelligence/links?finding_id=${findingId}`),
  linkFindings: (projectId: string, sourceFindingId: string, targetFindingId: string, linkType: string, notes?: string, verified?: boolean) =>
    request<any>("/intelligence/links", { method: "POST", body: JSON.stringify({ project_id: projectId, source_finding_id: sourceFindingId, target_finding_id: targetFindingId, link_type: linkType, notes: notes || "", verified: verified ?? true }) }),

  // Phase 16: Enterprise Production, Workspaces, RBAC, Observability & DR
  getDemoConfig: () =>
    request<{
      demo_mode: boolean;
      accounts: Array<{
        email: string;
        role: string;
        role_label: string;
        description: string;
        password_hint: string;
      }>;
    }>("/v1/auth/demo-config"),
  getAuthMe: () =>
    request<{ user: any; permissions: string[] }>("/v1/auth/me"),
  registerUser: (data: { email: string; password: string; full_name: string; workspace_id?: string; role?: string }) =>
    request<any>("/v1/auth/register", { method: "POST", body: JSON.stringify(data) }),
  loginUser: (data: { email: string; password: string }) =>
    request<any>("/v1/auth/login", { method: "POST", body: JSON.stringify(data) }),
  logoutUser: () =>
    request<any>("/v1/auth/logout", { method: "POST" }),
  switchWorkspace: (workspaceId: string) =>
    request<any>("/v1/auth/switch-workspace", { method: "POST", body: JSON.stringify({ workspace_id: workspaceId }) }),
  getWorkspaceMembers: (workspaceId: string) =>
    request<{ workspace_id: string; members: any[] }>(`/v1/workspaces/${workspaceId}/members`),
  addWorkspaceMember: (workspaceId: string, data: { email: string; role: string }) =>
    request<any>(`/v1/workspaces/${workspaceId}/members`, { method: "POST", body: JSON.stringify(data) }),
  updateWorkspaceMember: (workspaceId: string, memberId: string, role: string) =>
    request<any>(`/v1/workspaces/${workspaceId}/members/${memberId}`, { method: "PATCH", body: JSON.stringify({ role }) }),
  removeWorkspaceMember: (workspaceId: string, memberId: string) =>
    request<any>(`/v1/workspaces/${workspaceId}/members/${memberId}`, { method: "DELETE" }),
  getSystemMetrics: () =>
    request<any>("/v1/system/metrics"),
  getHealthReady: () =>
    request<any>("/health/ready"),
  getJobsHealth: () =>
    request<any>("/v1/jobs/health"),
  retryJob: (jobId: string) =>
    request<any>(`/v1/jobs/${jobId}/retry`, { method: "POST" }),
  reapJobs: () =>
    request<any>("/v1/jobs/reap", { method: "POST" }),
  getAuditLogs: (params?: { workspace_id?: string; action?: string; operator?: string; limit?: number; offset?: number }) => {
    const q = new URLSearchParams();
    if (params?.workspace_id) q.append("workspace_id", params.workspace_id);
    if (params?.action) q.append("action", params.action);
    if (params?.operator) q.append("operator", params.operator);
    if (params?.limit) q.append("limit", params.limit.toString());
    if (params?.offset) q.append("offset", params.offset.toString());
    return request<{ total: number; limit: number; offset: number; audit_logs: any[] }>(`/v1/audit-logs?${q}`);
  },
  getBackups: () =>
    request<{ backups: any[] }>("/v1/system/backups"),
  verifyBackup: (path: string) =>
    request<any>("/v1/system/backups/verify", { method: "POST", body: JSON.stringify({ path }) }),
  runDrTest: () =>
    request<any>("/v1/system/backups/dr-test", { method: "POST" }),
  getReleaseReadiness: () =>
    request<ReleaseReadinessResponse>("/v1/release-readiness"),
};

export interface ReleaseReadinessCriterion {
  id: string;
  name: string;
  status: "PASS" | "PARTIAL" | "FAIL" | "NOT_RUN" | "PENDING";
  report: string;
  details: string;
}

export interface ReleaseReadinessResponse {
  release_version: string;
  phase: string;
  overall_status: string;
  independent_review_status: string;
  summary: {
    total_criteria: number;
    passed: number;
    pending: number;
    failed: number;
  };
  criteria: ReleaseReadinessCriterion[];
}


