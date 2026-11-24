export type Project = {
  id: string;
  name: string;
  slug: string;
  description: string;
  framework: string;
  repo_url: string;
  settings?: Record<string, any>;
  release_count?: number;
  route_count?: number;
  findings_count?: number;
  created_at: string;
  updated_at: string;
};

export type ReleaseRole = "vulnerable" | "fixed" | "later" | "intermediate";

export type Release = {
  id: string;
  project_id: string;
  version: string;
  tag: string;
  commit_hash?: string;
  role: ReleaseRole;
  status: string;
  config?: Record<string, any>;
  route_count?: number;
  created_at: string;
};

export type RouteItem = {
  id: string;
  release_id: string;
  method: string;
  path_template: string;
  handler?: string;
  param_roles?: Record<string, string>;
  source: string;
  confidence: number;
  raw?: Record<string, any>;
  release_version?: string;
  release_role?: ReleaseRole;
  project_name?: string;
  framework?: string;
  created_at: string;
};

export type Finding = {
  id: string;
  analysis_id: string;
  project_id: string;
  release_id?: string;
  finding_uid: string;
  title: string;
  severity: "CRITICAL" | "HIGH" | "MEDIUM" | "LOW";
  category: string;
  original_route: string;
  regressed_route?: string;
  effect_category: string;
  triage_outcome: "REGRESSION" | "INTENDED" | "UNCERTAIN" | "NO_RELAXATION";
  workflow_status?: "OPEN" | "TRIAGED" | "IN_PROGRESS" | "RESOLVED" | "FALSE_POSITIVE";
  priority_score?: number;
  priority_breakdown?: {
    severity_weight: number;
    triage_outcome_weight: number;
    effect_impact_weight: number;
    witness_confidence_weight: number;
    total_score: number;
    tier: string;
  };
  notes?: string;
  comments?: Array<{ id: string; finding_id: string; author: string; comment_text: string; created_at: string }>;
  audit_trail?: Array<{ id: string; finding_id: string; actor: string; action: string; previous_state?: string; new_state?: string; created_at: string }>;
  evidence: Record<string, any>;
  witness: Record<string, any>;
  sre: Record<string, any>;
  reproduction_steps?: string;
  remediation?: string;
  created_at: string;
};

export type Job = {
  id: string;
  workspace_id: string;
  job_type: string;
  status: "QUEUED" | "RUNNING" | "SUCCEEDED" | "FAILED" | "CANCELLED";
  progress: number;
  message: string;
  payload: Record<string, any>;
  result?: Record<string, any>;
  error_message?: string;
  created_at: string;
  updated_at: string;
  completed_at?: string;
};

export type NotificationItem = {
  id: string;
  workspace_id: string;
  title: string;
  message: string;
  level: "info" | "warning" | "critical" | "success";
  link?: string;
  is_read: boolean;
  created_at: string;
};

export type Analysis = {
  id: string;
  project_id: string;
  name: string;
  status: string;
  config: Record<string, any>;
  witness: Record<string, any>;
  results: Record<string, any>;
  summary: Record<string, any>;
  findings_count?: number;
  findings?: Finding[];
  created_at: string;
  completed_at?: string;
};

export type DashboardSummary = {
  metrics: {
    total_projects: number;
    total_releases: number;
    total_routes: number;
    total_analyses: number;
    confirmed_regressions: number;
    intended_changes: number;
    uncertain_findings: number;
    no_relaxations: number;
    total_findings: number;
  };
  recent_findings: Finding[];
  recent_analyses: Analysis[];
};

export type BenchmarkRun = {
  id: string;
  run_uid: string;
  config: Record<string, any>;
  status: string;
  n_instances: number;
  n_cases: number;
  seed: number;
  summary: Record<string, any>;
  created_at: string;
  completed_at?: string;
};

export type AuditLog = {
  id: number;
  timestamp: string;
  operator: string;
  action: string;
  resource_type: string;
  resource_id?: string;
  details: Record<string, any>;
};

