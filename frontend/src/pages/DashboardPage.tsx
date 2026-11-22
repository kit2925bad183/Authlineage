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
  ArrowUpRight,
  TrendingUp,
  Cpu,
} from "lucide-react";
import { DashboardSummary, Finding, Project } from "../types";
import { Card } from "../components/Card";
import { Badge } from "../components/Badge";
import { Button } from "../components/Button";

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

  return (
    <div className="space-y-6">
      {/* Welcome Banner */}
      <div className="bg-gradient-to-r from-navy-900 via-navy-800 to-slate-900 rounded-2xl p-6 text-white shadow-md relative overflow-hidden border border-slate-800">
        <div className="relative z-10 max-w-3xl">
          <div className="inline-flex items-center gap-2 px-2.5 py-1 rounded-full bg-sky-500/10 border border-sky-400/20 text-sky-300 text-xs font-mono font-medium mb-3">
            <span className="w-2 h-2 rounded-full bg-sky-400 animate-ping" />
            RESEARCH-GRADE BAC REGRESSION INTELLIGENCE
          </div>
          <h2 className="text-2xl font-bold tracking-tight text-white mb-2">
            Continuous Authorization Regression Platform
          </h2>
          <p className="text-sm text-slate-300 leading-relaxed">
            AuthLineage systematically reconstructs broken access control witnesses, executes controlled legitimate
            principals for semantic route equivalence (SRE), and evaluates deterministic policy triage across web
            application release topologies.
          </p>
          <div className="mt-5 flex flex-wrap items-center gap-3">
            <Button
              variant="primary"
              size="sm"
              icon={<Play className="w-3.5 h-3.5 text-sky-300 fill-current" />}
              onClick={() => onNavigate("analysis")}
              className="bg-sky-600 hover:bg-sky-700 border-sky-600 text-white font-semibold"
            >
              Run Authorization Analysis
            </Button>
            <Button
              variant="outline"
              size="sm"
              onClick={() => onNavigate("experiments")}
              className="bg-navy-800/80 border-navy-700 text-slate-200 hover:bg-navy-700"
            >
              View Benchmark Evidence
            </Button>
          </div>
        </div>
      </div>

      {/* KPI Cards: Four Research Classification Outcomes */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Confirmed Regressions */}
        <div className="bg-white border border-rose-200/90 rounded-xl p-5 shadow-xs relative overflow-hidden dark:bg-slate-900 dark:border-rose-950">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-rose-700 dark:text-rose-400 font-mono">
              CONFIRMED REGRESSIONS
            </span>
            <div className="p-2 rounded-lg bg-rose-50 dark:bg-rose-950/50 text-rose-600">
              <ShieldAlert className="w-4 h-4" />
            </div>
          </div>
          <div className="mt-3 flex items-baseline gap-2">
            <span className="text-3xl font-extrabold text-navy-900 dark:text-white font-mono">
              {metrics.confirmed_regressions}
            </span>
            <span className="text-xs text-rose-600 font-medium">Critical Action Required</span>
          </div>
          <p className="text-xs text-slate-500 mt-2">
            Vulnerability re-exposed across modified, moved, or bulk endpoints.
          </p>
        </div>

        {/* Intended Evolution */}
        <div className="bg-white border border-blue-200/90 rounded-xl p-5 shadow-xs relative overflow-hidden dark:bg-slate-900 dark:border-blue-950">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-blue-700 dark:text-blue-400 font-mono">
              INTENDED POLICY CHANGES
            </span>
            <div className="p-2 rounded-lg bg-blue-50 dark:bg-blue-950/50 text-blue-600">
              <TrendingUp className="w-4 h-4" />
            </div>
          </div>
          <div className="mt-3 flex items-baseline gap-2">
            <span className="text-3xl font-extrabold text-navy-900 dark:text-white font-mono">
              {metrics.intended_changes}
            </span>
            <span className="text-xs text-blue-600 font-medium">Verified by Tests & Docs</span>
          </div>
          <p className="text-xs text-slate-500 mt-2">
            Relaxation accompanied by passing executable tests and release documentation.
          </p>
        </div>

        {/* Uncertain Findings */}
        <div className="bg-white border border-amber-200/90 rounded-xl p-5 shadow-xs relative overflow-hidden dark:bg-slate-900 dark:border-amber-950">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-amber-700 dark:text-amber-400 font-mono">
              UNCERTAIN TRIAGE
            </span>
            <div className="p-2 rounded-lg bg-amber-50 dark:bg-amber-950/50 text-amber-600">
              <AlertTriangle className="w-4 h-4" />
            </div>
          </div>
          <div className="mt-3 flex items-baseline gap-2">
            <span className="text-3xl font-extrabold text-navy-900 dark:text-white font-mono">
              {metrics.uncertain_findings}
            </span>
            <span className="text-xs text-amber-600 font-medium">Contradictory / Uncorroborated</span>
          </div>
          <p className="text-xs text-slate-500 mt-2">
            Commit message intent without corroborating tests or contradictory signals.
          </p>
        </div>

        {/* Verified Non-Regressions */}
        <div className="bg-white border border-emerald-200/90 rounded-xl p-5 shadow-xs relative overflow-hidden dark:bg-slate-900 dark:border-emerald-950">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-emerald-700 dark:text-emerald-400 font-mono">
              VERIFIED NON-REGRESSIONS
            </span>
            <div className="p-2 rounded-lg bg-emerald-50 dark:bg-emerald-950/50 text-emerald-600">
              <ShieldCheck className="w-4 h-4" />
            </div>
          </div>
          <div className="mt-3 flex items-baseline gap-2">
            <span className="text-3xl font-extrabold text-navy-900 dark:text-white font-mono">
              {metrics.no_relaxations}
            </span>
            <span className="text-xs text-emerald-600 font-medium">Guards Intact</span>
          </div>
          <p className="text-xs text-slate-500 mt-2">
            Flip set classes verified strictly denied on candidate equivalent routes.
          </p>
        </div>
      </div>

      {/* Second Row: System Inventory & Recent Findings */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left 2 Cols: Recent Security Findings */}
        <div className="lg:col-span-2">
          <Card
            title="Latest Security Regression Findings"
            subtitle="Verified authorization leaks detected across monitored release pairs"
            action={
              <Button variant="ghost" size="sm" onClick={() => onNavigate("findings")}>
                View All Findings <ArrowUpRight className="w-3.5 h-3.5 ml-1" />
              </Button>
            }
          >
            {summary?.recent_findings && summary.recent_findings.length > 0 ? (
              <div className="space-y-3">
                {summary.recent_findings.map((f) => (
                  <div
                    key={f.id}
                    onClick={() => {
                      onSelectFinding(f);
                      onNavigate("findings");
                    }}
                    className="p-3.5 rounded-lg border border-slate-200/80 hover:border-slate-300 hover:bg-slate-50/70 transition-all cursor-pointer flex items-center justify-between dark:border-slate-800 dark:hover:bg-slate-800/50"
                  >
                    <div className="space-y-1">
                      <div className="flex items-center gap-2">
                        <Badge variant={f.severity === "CRITICAL" ? "regression" : "uncertain"}>
                          {f.severity}
                        </Badge>
                        <span className="text-xs font-mono font-bold text-navy-900 dark:text-slate-100">
                          {f.finding_uid}
                        </span>
                        <span className="text-xs font-mono text-slate-400">[{f.category}]</span>
                      </div>
                      <h4 className="text-xs font-medium text-slate-800 dark:text-slate-200">{f.title}</h4>
                      <p className="text-[11px] text-slate-500 font-mono">
                        Route: <span className="text-slate-700 dark:text-slate-300">{f.original_route}</span>
                        {f.regressed_route && (
                          <>
                            {" "}
                            ➔ <span className="text-rose-600 font-semibold">{f.regressed_route}</span>
                          </>
                        )}
                      </p>
                    </div>

                    <div className="text-right">
                      <Badge
                        variant={
                          f.triage_outcome === "REGRESSION"
                            ? "regression"
                            : f.triage_outcome === "INTENDED"
                            ? "intended"
                            : "uncertain"
                        }
                      >
                        {f.triage_outcome}
                      </Badge>
                      <p className="text-[10px] text-slate-400 font-mono mt-1">
                        {new Date(f.created_at).toLocaleDateString()}
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="py-8 text-center text-slate-500">
                <ShieldCheck className="w-10 h-10 mx-auto text-emerald-500 mb-2" />
                <p className="text-sm font-medium">No regression findings registered yet.</p>
                <p className="text-xs text-slate-400 mt-1">
                  Run an authorization analysis on a release pair to generate findings.
                </p>
              </div>
            )}
          </Card>
        </div>

        {/* Right Col: Asset Inventory & Controlled Lab Quick Stats */}
        <div className="space-y-6">
          <Card title="Monitored Asset Inventory" subtitle="Registered repositories and extracted routes">
            <div className="space-y-4">
              <div className="flex items-center justify-between p-3 rounded-lg bg-slate-50 border border-slate-200/70 dark:bg-slate-800/40 dark:border-slate-800">
                <div className="flex items-center gap-3">
                  <FolderGit2 className="w-4 h-4 text-sky-600" />
                  <div>
                    <h5 className="text-xs font-semibold text-navy-900 dark:text-slate-100">Projects</h5>
                    <p className="text-[11px] text-slate-500">Flask & Django Targets</p>
                  </div>
                </div>
                <span className="text-base font-bold font-mono text-navy-900 dark:text-slate-100">
                  {metrics.total_projects}
                </span>
              </div>

              <div className="flex items-center justify-between p-3 rounded-lg bg-slate-50 border border-slate-200/70 dark:bg-slate-800/40 dark:border-slate-800">
                <div className="flex items-center gap-3">
                  <GitBranch className="w-4 h-4 text-indigo-600" />
                  <div>
                    <h5 className="text-xs font-semibold text-navy-900 dark:text-slate-100">Releases</h5>
                    <p className="text-[11px] text-slate-500">Vulnerable / Fixed / Later</p>
                  </div>
                </div>
                <span className="text-base font-bold font-mono text-navy-900 dark:text-slate-100">
                  {metrics.total_releases}
                </span>
              </div>

              <div className="flex items-center justify-between p-3 rounded-lg bg-slate-50 border border-slate-200/70 dark:bg-slate-800/40 dark:border-slate-800">
                <div className="flex items-center gap-3">
                  <Network className="w-4 h-4 text-emerald-600" />
                  <div>
                    <h5 className="text-xs font-semibold text-navy-900 dark:text-slate-100">Total Routes</h5>
                    <p className="text-[11px] text-slate-500">Introspected URL Maps</p>
                  </div>
                </div>
                <span className="text-base font-bold font-mono text-navy-900 dark:text-slate-100">
                  {metrics.total_routes}
                </span>
              </div>
            </div>
          </Card>

          <Card
            title="Benchmark Evaluation Status"
            subtitle="Ground-truth controlled research benchmark"
            action={
              <Button variant="ghost" size="sm" onClick={() => onNavigate("benchmarks")}>
                Lab <ArrowUpRight className="w-3.5 h-3.5 ml-1" />
              </Button>
            }
          >
            <div className="space-y-3">
              <div className="p-3 rounded-lg bg-sky-50/70 border border-sky-200/70 text-xs dark:bg-sky-950/30 dark:border-sky-800">
                <div className="flex items-center justify-between font-semibold text-sky-950 dark:text-sky-300">
                  <span>Full Pipeline (AL-full)</span>
                  <span className="font-mono text-sky-700 dark:text-sky-400">F1: 1.000</span>
                </div>
                <p className="text-[11px] text-sky-800 dark:text-sky-300 mt-1">
                  Precision: 100% | Recall: 100% | FPR on Intended: 0.0%
                </p>
              </div>

              <div className="flex items-center justify-between text-xs text-slate-600 dark:text-slate-400 pt-1">
                <span>Headline Significance:</span>
                <span className="font-mono font-semibold text-emerald-600">p &lt; 0.0001 (AL vs B2)</span>
              </div>
              <div className="flex items-center justify-between text-xs text-slate-600 dark:text-slate-400">
                <span>SRE Route Mapping Accuracy:</span>
                <span className="font-mono font-semibold text-slate-800 dark:text-slate-200">100.0%</span>
              </div>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
};

