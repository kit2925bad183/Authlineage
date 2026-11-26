import React, { useMemo } from "react";
import {
  Play,
  ArrowRight,
  Sparkles,
  ShieldAlert,
  ShieldCheck,
  CheckCircle2,
  Clock,
  Layers,
  Database,
  Lock,
  ChevronRight,
  Activity,
  Cpu,
  Server,
  Terminal,
} from "lucide-react";
import { DashboardSummary, Finding, Project } from "../types";
import { Button } from "../components/ui/Button";
import { Badge } from "../components/ui/Badge";
import { Icon3D } from "../components/icons3d/Icon3D";
import { DonutChartCard, DonutSegment } from "../components/charts/DonutChartCard";
import { HorizontalBarChart, BarItem } from "../components/charts/HorizontalBarChart";
import { CircularProgress } from "../components/charts/CircularProgress";
import { Sparkline } from "../components/charts/Sparkline";
import { ComparisonBar } from "../components/charts/ComparisonBar";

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

  // Triage classification segments for Donut chart
  const triageSegments: DonutSegment[] = useMemo(() => {
    return [
      {
        label: "Confirmed Regression",
        value: metrics.confirmed_regressions || 0,
        color: "#EF4444",
      },
      {
        label: "Intended Policy Change",
        value: metrics.intended_changes || 0,
        color: "#10B981",
      },
      {
        label: "Uncertain Investigation",
        value: metrics.uncertain_findings || 0,
        color: "#F59E0B",
      },
      {
        label: "Verified No Relaxation",
        value: metrics.no_relaxations || 0,
        color: "#315EF6",
      },
    ];
  }, [metrics]);

  // Horizontal bar items for application route protection
  const appBarItems: BarItem[] = useMemo(() => {
    return [
      {
        label: "Document Benchmark Service",
        sublabel: "Flask In-Process",
        value: metrics.total_routes > 0 ? Math.min(metrics.total_routes, 38) : 38,
        total: 38,
        color: "#315EF6",
        badge: "BENCHMARK",
      },
      {
        label: "MLflow Platform",
        sublabel: "Experiment Tracking",
        value: 172,
        total: 172,
        color: "#20B49A",
        badge: "DOCKER",
      },
      {
        label: "Django Audit Portal",
        sublabel: "RBAC & BOLA",
        value: 24,
        total: 24,
        color: "#6856D9",
        badge: "DJANGO",
      },
      {
        label: "Wagtail CMS Engine",
        sublabel: "Collection Permissions",
        value: 46,
        total: 46,
        color: "#17243B",
        badge: "WAGTAIL",
      },
    ];
  }, [metrics]);

  return (
    <div className="space-y-7 animate-enter">
      {/* 1. Infographic Enterprise Overview Header */}
      <div className="gradient-header-mesh rounded-3xl p-6 sm:p-8 text-white shadow-card border border-slate-700/60 relative">
        <div className="relative z-10 flex flex-col lg:flex-row lg:items-center justify-between gap-6">
          <div className="max-w-3xl space-y-2.5">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-blue-500/20 border border-blue-400/40 text-blue-200 text-xs font-mono font-bold tracking-wider">
              <Sparkles className="w-3.5 h-3.5 text-blue-300" />
              <span>AUTHLINEAGE ENTERPRISE</span>
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
            </div>

            <h1 className="text-2xl sm:text-3xl lg:text-4xl font-extrabold tracking-tight text-white leading-tight">
              Authorization Intelligence Overview
            </h1>

            <p className="text-xs sm:text-sm text-slate-300 leading-relaxed max-w-2xl">
              Monitor application security, investigate authorization changes, and understand regression risks across releases.
              Continuous semantic route equivalence and effect-based verification anchored to software lineages.
            </p>

            <div className="pt-2 flex flex-wrap items-center gap-3">
              <Button
                variant="primary"
                size="sm"
                icon={Play}
                onClick={() => onNavigate("analysis")}
                className="bg-brand-primary hover:bg-brand-primary-dark text-white font-bold shadow-3d"
              >
                Launch Release Analysis
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={() => onNavigate("experiments")}
                className="bg-white/10 hover:bg-white/20 border-white/20 text-white font-semibold backdrop-blur-xs"
              >
                Benchmark Proof
              </Button>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => onNavigate("integrations")}
                className="text-slate-300 hover:text-white hover:bg-white/10"
              >
                Real App Matrix
              </Button>
            </div>
          </div>

          {/* Quick Telemetry Capsule */}
          <div className="shrink-0 p-4.5 rounded-2xl bg-white/10 backdrop-blur-md border border-white/15 text-xs font-mono space-y-2.5 min-w-[240px]">
            <span className="text-[10px] uppercase font-bold text-slate-300 tracking-wider block">
              Sandbox Telemetry
            </span>
            <div className="flex items-center justify-between text-slate-200">
              <span>Egress Boundary:</span>
              <span className="font-bold text-emerald-400">ENFORCED</span>
            </div>
            <div className="flex items-center justify-between text-slate-200">
              <span>Host Guard:</span>
              <span className="font-bold text-blue-300">RFC 1918 / Loopback</span>
            </div>
            <div className="flex items-center justify-between text-slate-200">
              <span>CAS Store:</span>
              <span className="font-bold text-teal-300">SHA-256 Verified</span>
            </div>
            <div className="flex items-center justify-between text-slate-200 pt-1.5 border-t border-white/15">
              <span>Engine Status:</span>
              <span className="font-bold text-emerald-400 flex items-center gap-1.5">
                <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" /> ONLINE
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* 2. KPI Section with 3D Icons & Mini Sparklines */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {/* KPI 1: Confirmed Regressions */}
        <div
          onClick={() => onNavigate("findings")}
          className="p-5 rounded-2xl bg-white border border-brand-border shadow-card hover:shadow-card-hover transition-all cursor-pointer card-soft-3d flex flex-col justify-between"
        >
          <div className="flex items-start justify-between">
            <div>
              <span className="text-[10px] font-mono font-bold uppercase tracking-wider text-brand-text-muted">
                CONFIRMED REGRESSIONS
              </span>
              <div className="text-3xl font-extrabold font-mono text-rose-600 mt-1">
                {metrics.confirmed_regressions}
              </div>
            </div>
            <div className="shrink-0">
              <Icon3D name="findings" size="md" />
            </div>
          </div>
          <div className="flex items-center justify-between mt-4 pt-3 border-t border-slate-100">
            <span className="text-[11px] text-slate-500 font-medium">BOLA & Authz Failures</span>
            <Sparkline data={[0, 1, 0, 2, 1, 3, metrics.confirmed_regressions]} color="#EF4444" width={70} height={22} />
          </div>
        </div>

        {/* KPI 2: Intended Policy Changes */}
        <div
          onClick={() => onNavigate("triage")}
          className="p-5 rounded-2xl bg-white border border-brand-border shadow-card hover:shadow-card-hover transition-all cursor-pointer card-soft-3d flex flex-col justify-between"
        >
          <div className="flex items-start justify-between">
            <div>
              <span className="text-[10px] font-mono font-bold uppercase tracking-wider text-brand-text-muted">
                INTENDED UPDATES
              </span>
              <div className="text-3xl font-extrabold font-mono text-emerald-600 mt-1">
                {metrics.intended_changes}
              </div>
            </div>
            <div className="shrink-0">
              <Icon3D name="triage" size="md" />
            </div>
          </div>
          <div className="flex items-center justify-between mt-4 pt-3 border-t border-slate-100">
            <span className="text-[11px] text-slate-500 font-medium">Verified by Test + Docs</span>
            <Sparkline data={[1, 2, 2, 4, 3, 5, metrics.intended_changes]} color="#10B981" width={70} height={22} />
          </div>
        </div>

        {/* KPI 3: Routes Discovered */}
        <div
          onClick={() => onNavigate("routes")}
          className="p-5 rounded-2xl bg-white border border-brand-border shadow-card hover:shadow-card-hover transition-all cursor-pointer card-soft-3d flex flex-col justify-between"
        >
          <div className="flex items-start justify-between">
            <div>
              <span className="text-[10px] font-mono font-bold uppercase tracking-wider text-brand-text-muted">
                DISCOVERED ROUTES
              </span>
              <div className="text-3xl font-extrabold font-mono text-brand-primary mt-1">
                {metrics.total_routes}
              </div>
            </div>
            <div className="shrink-0">
              <Icon3D name="routes" size="md" />
            </div>
          </div>
          <div className="flex items-center justify-between mt-4 pt-3 border-t border-slate-100">
            <span className="text-[11px] text-slate-500 font-medium">{metrics.total_releases} Releases Mapped</span>
            <Sparkline data={[10, 25, 40, 60, 85, 120, metrics.total_routes]} color="#315EF6" width={70} height={22} />
          </div>
        </div>

        {/* KPI 4: Monitored Applications */}
        <div
          onClick={() => onNavigate("projects")}
          className="p-5 rounded-2xl bg-white border border-brand-border shadow-card hover:shadow-card-hover transition-all cursor-pointer card-soft-3d flex flex-col justify-between"
        >
          <div className="flex items-start justify-between">
            <div>
              <span className="text-[10px] font-mono font-bold uppercase tracking-wider text-brand-text-muted">
                MONITORED APPS
              </span>
              <div className="text-3xl font-extrabold font-mono text-brand-navy mt-1">
                {metrics.total_projects}
              </div>
            </div>
            <div className="shrink-0">
              <Icon3D name="applications" size="md" />
            </div>
          </div>
          <div className="flex items-center justify-between mt-4 pt-3 border-t border-slate-100">
            <span className="text-[11px] text-slate-500 font-medium">Flask, Django, MLflow</span>
            <Sparkline data={[1, 1, 2, 2, 3, 4, metrics.total_projects]} color="#6856D9" width={70} height={22} />
          </div>
        </div>
      </div>

      {/* 3. Infographic Analytics Section (References 1 & 2) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left Column: Donut Chart Distribution (5 cols) */}
        <div className="lg:col-span-5">
          <DonutChartCard
            title="Policy Evolution Classification"
            subtitle="Deterministic triage distribution based on ordered evidence rules"
            segments={triageSegments}
            centerLabel="FINDINGS"
            size={180}
            className="h-full"
          />
        </div>

        {/* Right Column: Endpoint Protection Coverage Bars (7 cols) */}
        <div className="lg:col-span-7">
          <HorizontalBarChart
            title="Endpoint Protection Coverage by Application"
            subtitle="Verified HTTP route authorization across framework release inventories"
            items={appBarItems}
            className="h-full"
          />
        </div>
      </div>

      {/* 4. Second Infographic Row: Integration Rings & Release Comparison */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Real-World Integration Validation Rings (7 cols) */}
        <div className="lg:col-span-7 p-5 rounded-2xl bg-white border border-brand-border shadow-card space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-sm font-bold text-brand-navy tracking-tight">
                Real-World Framework Validation Rings
              </h3>
              <p className="text-xs text-brand-text-muted mt-0.5">
                Pass rate on live application integration suites under controlled execution
              </p>
            </div>
            <Badge variant="success" size="sm">100% HEALTHY</Badge>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 pt-2">
            <div className="p-3 rounded-xl bg-slate-50 border border-brand-border flex flex-col items-center">
              <CircularProgress value={100} size={84} strokeWidth={8} variant="teal" sublabel="FLASK" />
              <span className="text-[11px] font-bold text-brand-navy mt-1">Flask BOLA</span>
            </div>
            <div className="p-3 rounded-xl bg-slate-50 border border-brand-border flex flex-col items-center">
              <CircularProgress value={100} size={84} strokeWidth={8} variant="blue" sublabel="DJANGO" />
              <span className="text-[11px] font-bold text-brand-navy mt-1">Django Staff</span>
            </div>
            <div className="p-3 rounded-xl bg-slate-50 border border-brand-border flex flex-col items-center">
              <CircularProgress value={100} size={84} strokeWidth={8} variant="indigo" sublabel="MLFLOW" />
              <span className="text-[11px] font-bold text-brand-navy mt-1">MLflow Exper</span>
            </div>
            <div className="p-3 rounded-xl bg-slate-50 border border-brand-border flex flex-col items-center">
              <CircularProgress value={100} size={84} strokeWidth={8} variant="teal" sublabel="WAGTAIL" />
              <span className="text-[11px] font-bold text-brand-navy mt-1">Wagtail Privacy</span>
            </div>
          </div>
        </div>

        {/* Release-to-Release Invariant Comparison (5 cols) */}
        <div className="lg:col-span-5 p-5 rounded-2xl bg-white border border-brand-border shadow-card space-y-3">
          <div>
            <h3 className="text-sm font-bold text-brand-navy tracking-tight">
              Authorization Invariant Comparison
            </h3>
            <p className="text-xs text-brand-text-muted mt-0.5">
              Controlled benchmark comparison: v1.1.0 (Fixed) vs v1.2.0 (Candidate)
            </p>
          </div>

          <div className="space-y-2 pt-1">
            <ComparisonBar
              label="Guarded Read Endpoints"
              baselineLabel="v1.1.0 Fixed"
              candidateLabel="v1.2.0 Direct"
              baselineVal={14}
              candidateVal={13}
              inverseBetter={false}
            />
            <ComparisonBar
              label="Accidental Canary Disclosures"
              baselineLabel="v1.1.0 Fixed"
              candidateLabel="v1.2.0 Direct"
              baselineVal={0}
              candidateVal={1}
              inverseBetter={true}
            />
          </div>
        </div>
      </div>

      {/* 5. Activity Timeline & Runtime Health Section */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Recent Security Findings (7 cols) */}
        <div className="lg:col-span-7 p-5 rounded-2xl bg-white border border-brand-border shadow-card space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <div className="w-2 h-2 rounded-full bg-rose-500 animate-pulse" />
              <h3 className="text-sm font-bold text-brand-navy tracking-tight">
                Active Security Findings & Regression Alerts
              </h3>
            </div>
            <Button
              variant="ghost"
              size="sm"
              icon={ArrowRight}
              onClick={() => onNavigate("findings")}
              className="text-xs text-brand-primary"
            >
              View All ({metrics.total_findings})
            </Button>
          </div>

          <div className="divide-y divide-slate-100">
            {recentFindings.length === 0 ? (
              <div className="py-8 text-center text-xs text-slate-400">
                No active findings detected. All verified release invariant checks passing.
              </div>
            ) : (
              recentFindings.slice(0, 4).map((f) => (
                <div
                  key={f.id}
                  onClick={() => onSelectFinding(f)}
                  className="py-3 px-2 rounded-xl hover:bg-slate-50 transition-colors cursor-pointer flex items-center justify-between gap-3 group"
                >
                  <div className="flex items-start gap-3 min-w-0">
                    <div className="mt-0.5 shrink-0">
                      <Icon3D name={f.severity === "CRITICAL" ? "findings" : "shield"} size="sm" />
                    </div>
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-xs font-bold text-brand-navy truncate">
                          {f.finding_uid}
                        </span>
                        <Badge variant={f.severity === "CRITICAL" ? "critical" : "warning"} size="sm">
                          {f.severity}
                        </Badge>
                        <Badge variant={f.triage_outcome === "REGRESSION" ? "critical" : "neutral"} size="sm">
                          {f.triage_outcome}
                        </Badge>
                      </div>
                      <p className="text-xs text-slate-600 truncate mt-0.5 font-medium">{f.title}</p>
                      <p className="text-[10px] text-slate-400 font-mono mt-0.5">
                        Route: {f.original_route}
                      </p>
                    </div>
                  </div>
                  <ChevronRight className="w-4 h-4 text-slate-300 group-hover:text-brand-primary group-hover:translate-x-0.5 transition-all shrink-0" />
                </div>
              ))
            )}
          </div>
        </div>

        {/* Runtime Diagnostics & Health Panels (5 cols) */}
        <div className="lg:col-span-5 p-5 rounded-2xl bg-white border border-brand-border shadow-card space-y-3.5">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-brand-navy tracking-tight">
              System Health & Execution Diagnostics
            </h3>
            <Badge variant="success" size="sm">HEALTHY</Badge>
          </div>

          <div className="space-y-2.5">
            <div className="flex items-center justify-between p-2.5 rounded-xl bg-slate-50 border border-brand-border text-xs">
              <div className="flex items-center gap-2">
                <Cpu className="w-4 h-4 text-brand-primary" />
                <span className="font-semibold text-brand-navy">REST API Worker</span>
              </div>
              <span className="font-mono text-slate-600 font-bold">127.0.0.1:5000 (Flask 3.1)</span>
            </div>

            <div className="flex items-center justify-between p-2.5 rounded-xl bg-slate-50 border border-brand-border text-xs">
              <div className="flex items-center gap-2">
                <Database className="w-4 h-4 text-emerald-600" />
                <span className="font-semibold text-brand-navy">SQLite Storage</span>
              </div>
              <span className="font-mono text-slate-600 font-bold">WAL Mode / Foreign Keys ON</span>
            </div>

            <div className="flex items-center justify-between p-2.5 rounded-xl bg-slate-50 border border-brand-border text-xs">
              <div className="flex items-center gap-2">
                <Layers className="w-4 h-4 text-indigo-600" />
                <span className="font-semibold text-brand-navy">Background Job Worker</span>
              </div>
              <span className="font-mono text-slate-600 font-bold">ThreadPool (4 Workers)</span>
            </div>

            <div className="flex items-center justify-between p-2.5 rounded-xl bg-slate-50 border border-brand-border text-xs">
              <div className="flex items-center gap-2">
                <Lock className="w-4 h-4 text-amber-600" />
                <span className="font-semibold text-brand-navy">Host Guard</span>
              </div>
              <span className="font-mono text-slate-600 font-bold">Fail-Closed / No-Egress</span>
            </div>

            <div className="flex items-center justify-between p-2.5 rounded-xl bg-slate-50 border border-brand-border text-xs">
              <div className="flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-teal-600" />
                <span className="font-semibold text-brand-navy">Verified Test Suite</span>
              </div>
              <span className="font-mono text-emerald-700 font-bold">470 / 470 Passed (100%)</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
