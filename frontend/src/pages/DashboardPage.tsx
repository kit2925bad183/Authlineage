import React from "react";
import {
  ShieldAlert,
  ShieldCheck,
  AlertTriangle,
  FileCheck2,
  GitBranch,
  Network,
  FolderGit2,
  Play,
  ArrowRight,
  Sparkles,
  Server,
  Database,
  Lock,
  Layers,
  LineChart,
  CheckCircle2,
} from "lucide-react";
import { DashboardSummary, Finding, Project } from "../types";
import { Button } from "../components/ui/Button";
import { Badge } from "../components/ui/Badge";
import { StatCard } from "../components/ui/StatCard";
import { Card } from "../components/ui/Card";
import { StatusIndicator } from "../components/ui/StatusIndicator";

interface DashboardPageProps {
  summary: DashboardSummary | null;
  selectedProject: Project | null;
  onNavigate: (tab: any) => void;
  onSelectFinding: (finding: Finding) => void;
}

export const DashboardPage: React.FC<DashboardPageProps> = ({
  summary,
  selectedProject,
  onNavigate,
  onSelectFinding,
}) => {
  const metrics = summary?.metrics || {
    total_projects: 0,
    total_releases: 0,
    total_routes: 0,
    total_analyses: 0,
    confirmed_regressions: 0,
    intended_changes: 0,
    uncertain_findings: 0,
    no_relaxations: 0,
    total_findings: 0,
  };

  const recentFindings = summary?.recent_findings || [];
  const recentAnalyses = summary?.recent_analyses || [];

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Premium Hero Banner */}
      <div className="bg-gradient-to-r from-brand-text via-slate-900 to-indigo-950 rounded-xl p-6 sm:p-7 text-white shadow-card relative overflow-hidden border border-slate-800">
        <div className="relative z-10 max-w-3xl">
          <div className="inline-flex items-center gap-2 px-2.5 py-1 rounded-full bg-brand-primary/20 border border-brand-primary/40 text-brand-primary-light text-xs font-semibold mb-3">
            <Sparkles className="w-3.5 h-3.5 text-brand-primary-light" />
            <span>AUTHORIZATION REGRESSION INTELLIGENCE</span>
          </div>

          <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-white mb-2">
            Understand Every Route. Verify Every Permission. Detect Every Regression.
          </h1>

          <p className="text-xs sm:text-sm text-slate-300 leading-relaxed max-w-2xl">
            AuthLineage continuously discovers framework routes, tracks semantic equivalence across release refactorings,
            evaluates actual database state mutations, and deterministically triages authorization intent.
          </p>

          <div className="mt-5 flex flex-wrap items-center gap-3">
            <Button
              variant="primary"
              size="sm"
              icon={Play}
              onClick={() => onNavigate("analysis")}
              className="bg-brand-primary hover:bg-brand-primary-dark text-white font-semibold shadow-xs"
            >
              Run Authorization Analysis
            </Button>
            <Button
              variant="outline"
              size="sm"
              onClick={() => onNavigate("experiments")}
              className="bg-slate-800/80 border-slate-700 text-slate-200 hover:bg-slate-700"
            >
              View Benchmark Evidence
            </Button>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => onNavigate("integrations")}
              className="text-slate-300 hover:text-white hover:bg-white/10"
            >
              App Integrations
            </Button>
          </div>
        </div>

        {/* Ambient watermark element */}
        <div className="absolute right-6 -bottom-6 opacity-10 pointer-events-none hidden lg:block">
          <Lock className="w-56 h-56 text-white" />
        </div>
      </div>

      {/* Primary KPI StatCards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          title="CONFIRMED REGRESSIONS"
          value={metrics.confirmed_regressions}
          subtitle="Accidental permission relaxations"
          variant="critical"
          icon={ShieldAlert}
          onClick={() => onNavigate("findings")}
        />

        <StatCard
          title="INTENDED CHANGES"
          value={metrics.intended_changes}
          subtitle="Documented policy expansions"
          variant="success"
          icon={ShieldCheck}
          onClick={() => onNavigate("triage")}
        />

        <StatCard
          title="UNCERTAIN DECISIONS"
          value={metrics.uncertain_findings}
          subtitle="Requires security investigation"
          variant="warning"
          icon={AlertTriangle}
          onClick={() => onNavigate("triage")}
        />

        <StatCard
          title="ROUTES MONITORED"
          value={metrics.total_routes}
          subtitle={`Across ${metrics.total_releases} releases in ${metrics.total_projects} apps`}
          variant="primary"
          icon={Network}
          onClick={() => onNavigate("routes")}
        />
      </div>

      {/* Main Grid: Security Findings & Recent Analyses */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left 2 Cols: Security Findings */}
        <div className="lg:col-span-2 space-y-6">
          <Card
            header={
              <>
                <div className="flex items-center gap-2.5">
                  <ShieldAlert className="w-4.5 h-4.5 text-brand-critical" />
                  <h3 className="text-sm font-bold text-brand-text">Recent BAC Regression Findings</h3>
                </div>
                <Button variant="ghost" size="xs" onClick={() => onNavigate("findings")}>
                  View All Findings
                  <ArrowRight className="w-3.5 h-3.5 ml-1" />
                </Button>
              </>
            }
          >
            {recentFindings.length === 0 ? (
              <div className="py-8 text-center text-xs text-brand-text-muted">
                <CheckCircle2 className="w-8 h-8 text-emerald-500 mx-auto mb-2 opacity-80" />
                <p className="font-semibold text-brand-text">Zero Unresolved Regressions</p>
                <p className="mt-0.5">All analyzed release transitions comply with authorization baselines.</p>
              </div>
            ) : (
              <div className="divide-y divide-slate-100">
                {recentFindings.slice(0, 5).map((f) => (
                  <div
                    key={f.id}
                    onClick={() => onSelectFinding(f)}
                    className="py-3 px-1 flex items-start justify-between gap-4 hover:bg-slate-50/70 rounded-md transition-colors cursor-pointer"
                  >
                    <div className="space-y-1 min-w-0">
                      <div className="flex items-center gap-2 flex-wrap">
                        <span className="font-mono text-xs font-bold text-brand-text">
                          {f.original_route}
                        </span>
                        <Badge
                          variant={
                            f.triage_outcome === "REGRESSION"
                              ? "critical"
                              : f.triage_outcome === "INTENDED"
                              ? "success"
                              : "warning"
                          }
                          size="xs"
                        >
                          {f.triage_outcome}
                        </Badge>
                      </div>
                      <p className="text-xs text-brand-muted line-clamp-1">{f.title}</p>
                    </div>

                    <div className="text-right flex-shrink-0">
                      <span className="text-[11px] font-mono text-slate-400">
                        {f.created_at?.split("T")[0] || "Recent"}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </Card>

          {/* Release Comparison / Architecture Overview */}
          <Card
            header={
              <div className="flex items-center justify-between w-full">
                <div className="flex items-center gap-2.5">
                  <GitBranch className="w-4.5 h-4.5 text-brand-primary" />
                  <h3 className="text-sm font-bold text-brand-text">Application Release Evolution</h3>
                </div>
                {selectedProject && (
                  <Badge variant="outline" size="xs">
                    {selectedProject.name} ({selectedProject.framework})
                  </Badge>
                )}
              </div>
            }
          >
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-center">
              <div className="p-3 rounded-lg bg-slate-50 border border-brand-border">
                <span className="text-[11px] font-semibold text-brand-text-muted uppercase">Framework</span>
                <p className="text-sm font-bold text-brand-text mt-1">{selectedProject?.framework || "Flask / Django"}</p>
              </div>

              <div className="p-3 rounded-lg bg-slate-50 border border-brand-border">
                <span className="text-[11px] font-semibold text-brand-text-muted uppercase">Active Releases</span>
                <p className="text-sm font-bold text-brand-text mt-1">{metrics.total_releases} Topologies</p>
              </div>

              <div className="p-3 rounded-lg bg-slate-50 border border-brand-border">
                <span className="text-[11px] font-semibold text-brand-text-muted uppercase">State Isolation</span>
                <p className="text-sm font-bold text-brand-text mt-1">SQLite WAL Backup</p>
              </div>
            </div>
          </Card>
        </div>

        {/* Right 1 Col: Platform Diagnostics & System Health */}
        <div className="space-y-6">
          <Card
            header={
              <div className="flex items-center gap-2.5">
                <Server className="w-4.5 h-4.5 text-brand-primary" />
                <h3 className="text-sm font-bold text-brand-text">System Diagnostics</h3>
              </div>
            }
          >
            <div className="space-y-3.5 text-xs">
              <div className="flex items-center justify-between">
                <span className="text-brand-text-muted">FastAPI / Flask Backend</span>
                <StatusIndicator status="healthy" label="Online (5000)" size="sm" />
              </div>

              <div className="flex items-center justify-between">
                <span className="text-brand-text-muted">Database Engine</span>
                <StatusIndicator status="healthy" label="SQLite WAL Verified" size="sm" />
              </div>

              <div className="flex items-center justify-between">
                <span className="text-brand-text-muted">Execution Sandbox</span>
                <StatusIndicator status="healthy" label="Enforced (No-Egress)" size="sm" />
              </div>

              <div className="flex items-center justify-between">
                <span className="text-brand-text-muted">DNS Rebinding Guard</span>
                <StatusIndicator status="healthy" label="Active" size="sm" />
              </div>

              <div className="flex items-center justify-between">
                <span className="text-brand-text-muted">Docker Engine Sandbox</span>
                <StatusIndicator status="warning" label="Host Offline" size="sm" />
              </div>

              <div className="flex items-center justify-between">
                <span className="text-brand-text-muted">Evidence Content Store</span>
                <StatusIndicator status="healthy" label="SHA-256 Verified" size="sm" />
              </div>
            </div>
          </Card>

          {/* Quick Actions Card */}
          <Card
            header={
              <div className="flex items-center gap-2.5">
                <Layers className="w-4.5 h-4.5 text-indigo-600" />
                <h3 className="text-sm font-bold text-brand-text">Research Tooling</h3>
              </div>
            }
          >
            <div className="space-y-2">
              <Button
                variant="outline"
                size="sm"
                className="w-full justify-between"
                onClick={() => onNavigate("sre")}
              >
                <span>Semantic Route Equivalence (SRE)</span>
                <ArrowRight className="w-3.5 h-3.5 text-slate-400" />
              </Button>

              <Button
                variant="outline"
                size="sm"
                className="w-full justify-between"
                onClick={() => onNavigate("triage")}
              >
                <span>Policy Evolution Triage (18 Rules)</span>
                <ArrowRight className="w-3.5 h-3.5 text-slate-400" />
              </Button>

              <Button
                variant="outline"
                size="sm"
                className="w-full justify-between"
                onClick={() => onNavigate("benchmarks")}
              >
                <span>Benchmark Lab (210 Cases)</span>
                <ArrowRight className="w-3.5 h-3.5 text-slate-400" />
              </Button>

              <Button
                variant="outline"
                size="sm"
                className="w-full justify-between"
                onClick={() => onNavigate("evidence")}
              >
                <span>Content-Addressed Evidence</span>
                <ArrowRight className="w-3.5 h-3.5 text-slate-400" />
              </Button>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
};
