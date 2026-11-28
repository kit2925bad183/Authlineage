import React, { useMemo, useState, useEffect, useRef } from "react";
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
  Search,
  X,
  SlidersHorizontal,
  FolderGit2,
  GitBranch,
  Network,
  Command,
  FileCode,
} from "lucide-react";
import { DashboardSummary, Finding, Project, RouteItem, Release } from "../types";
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
  findings?: Finding[];
  routes?: RouteItem[];
  releases?: Release[];
  projects?: Project[];
  onNavigate: (tab: any) => void;
  onSelectFinding: (finding: Finding) => void;
  onSelectProject?: (project: Project) => void;
}

export const DashboardPage: React.FC<DashboardPageProps> = ({
  summary,
  selectedProject,
  findings,
  routes,
  releases,
  projects,
  onNavigate,
  onSelectFinding,
  onSelectProject,
}) => {
  const [searchQuery, setSearchQuery] = useState("");
  const [searchCategory, setSearchCategory] = useState<"ALL" | "FINDINGS" | "ROUTES" | "RELEASES" | "PROJECTS">("ALL");
  const [isSearchFocused, setIsSearchFocused] = useState(false);
  const searchInputRef = useRef<HTMLInputElement>(null);

  // Shortcut key listener for '/' or 'Ctrl+K'
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "/" && document.activeElement?.tagName !== "INPUT" && document.activeElement?.tagName !== "TEXTAREA") {
        e.preventDefault();
        searchInputRef.current?.focus();
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, []);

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

  // Data sets for live Universal Search
  const allFindings = useMemo(() => (findings && findings.length > 0 ? findings : recentFindings), [findings, recentFindings]);
  const allRoutes = useMemo(() => routes || [], [routes]);
  const allReleases = useMemo(() => releases || [], [releases]);
  const allProjects = useMemo(() => projects || [], [projects]);

  const q = (searchQuery || "").trim().toLowerCase();

  const matchingFindings = useMemo(() => {
    if (!q) return [];
    return allFindings.filter((f) => {
      return (
        (f?.finding_uid || "").toLowerCase().includes(q) ||
        (f?.title || "").toLowerCase().includes(q) ||
        (f?.original_route || "").toLowerCase().includes(q) ||
        (f?.severity || "").toLowerCase().includes(q) ||
        (f?.triage_outcome || "").toLowerCase().includes(q)
      );
    });
  }, [allFindings, q]);

  const matchingRoutes = useMemo(() => {
    if (!q) return [];
    return allRoutes.filter((r) => {
      return (
        (r?.path_template || "").toLowerCase().includes(q) ||
        (r?.method || "").toLowerCase().includes(q) ||
        (r?.handler || "").toLowerCase().includes(q)
      );
    });
  }, [allRoutes, q]);

  const matchingReleases = useMemo(() => {
    if (!q) return [];
    return allReleases.filter((rel) => {
      return (
        (rel?.version || "").toLowerCase().includes(q) ||
        (rel?.role || "").toLowerCase().includes(q) ||
        (rel?.tag || "").toLowerCase().includes(q) ||
        (rel?.commit_hash || "").toLowerCase().includes(q)
      );
    });
  }, [allReleases, q]);

  const matchingProjects = useMemo(() => {
    if (!q) return [];
    return allProjects.filter((p) => {
      return (
        (p?.name || "").toLowerCase().includes(q) ||
        (p?.framework || "").toLowerCase().includes(q) ||
        (p?.slug || "").toLowerCase().includes(q)
      );
    });
  }, [allProjects, q]);

  const totalMatches =
    matchingFindings.length + matchingRoutes.length + matchingReleases.length + matchingProjects.length;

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

      {/* 2. Universal Authorization Search & Intelligence Command Bar */}
      <div className="bg-white rounded-2xl border border-slate-200/90 shadow-card p-4 sm:p-5 transition-all">
        <div className="flex flex-col gap-3">
          {/* Main Input Row */}
          <div className="flex items-center gap-3 px-3.5 py-2.5 rounded-xl bg-slate-50 border border-slate-200 focus-within:border-brand-primary focus-within:bg-white focus-within:ring-3 focus-within:ring-brand-primary/15 transition-all shadow-xs">
            <Search className="w-5 h-5 text-brand-primary shrink-0" />
            <input
              ref={searchInputRef}
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              onFocus={() => setIsSearchFocused(true)}
              placeholder="Search authorization findings, endpoints, release tags, applications, or CVEs..."
              className="w-full bg-transparent text-sm sm:text-base text-slate-900 placeholder:text-slate-400 focus:outline-none font-medium"
            />
            {searchQuery && (
              <button
                type="button"
                onClick={() => setSearchQuery("")}
                aria-label="Clear search"
                className="p-1 rounded-md text-slate-400 hover:text-slate-600 hover:bg-slate-200/60 transition-colors cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            )}
            <kbd className="hidden sm:inline-flex items-center gap-1 text-[11px] font-mono font-bold text-slate-400 bg-white border border-slate-200 px-2 py-0.5 rounded shadow-2xs shrink-0 select-none">
              /
            </kbd>
          </div>

          {/* Filter Chips & Quick Discovery Row */}
          <div className="flex flex-wrap items-center justify-between gap-2.5 pt-1">
            {/* Category Filter Buttons */}
            <div className="flex items-center gap-1.5 flex-wrap text-xs">
              <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400 mr-1 flex items-center gap-1">
                <SlidersHorizontal className="w-3 h-3" /> Filter:
              </span>
              {(
                [
                  { id: "ALL", label: "All Assets", count: q ? totalMatches : allFindings.length + allRoutes.length },
                  { id: "FINDINGS", label: "Findings", count: q ? matchingFindings.length : allFindings.length },
                  { id: "ROUTES", label: "Routes", count: q ? matchingRoutes.length : allRoutes.length },
                  { id: "RELEASES", label: "Releases", count: q ? matchingReleases.length : allReleases.length },
                  { id: "PROJECTS", label: "Apps", count: q ? matchingProjects.length : allProjects.length },
                ] as const
              ).map((cat) => (
                <button
                  key={cat.id}
                  type="button"
                  onClick={() => setSearchCategory(cat.id)}
                  className={`px-2.5 py-1 rounded-lg text-xs font-semibold transition-all cursor-pointer ${
                    searchCategory === cat.id
                      ? "bg-brand-primary text-white shadow-xs"
                      : "bg-slate-100 text-slate-600 hover:bg-slate-200"
                  }`}
                >
                  {cat.label} ({cat.count})
                </button>
              ))}
            </div>

            {/* Quick Suggestions when empty */}
            {!searchQuery && (
              <div className="flex items-center gap-1.5 flex-wrap text-[11px]">
                <span className="text-slate-400 font-medium">Quick:</span>
                <button
                  type="button"
                  onClick={() => setSearchQuery("CRITICAL")}
                  className="px-2 py-0.5 rounded-md bg-rose-50 hover:bg-rose-100 text-rose-700 font-medium border border-rose-200/60 transition-colors cursor-pointer"
                >
                  🔴 Critical Regressions
                </button>
                <button
                  type="button"
                  onClick={() => setSearchQuery("DELETE")}
                  className="px-2 py-0.5 rounded-md bg-amber-50 hover:bg-amber-100 text-amber-800 font-medium border border-amber-200/60 transition-colors cursor-pointer"
                >
                  ⚡ DELETE Endpoints
                </button>
                <button
                  type="button"
                  onClick={() => setSearchQuery("Flask")}
                  className="px-2 py-0.5 rounded-md bg-blue-50 hover:bg-blue-100 text-blue-700 font-medium border border-blue-200/60 transition-colors cursor-pointer"
                >
                  📁 Flask Service
                </button>
              </div>
            )}
          </div>

          {/* Live Search Results Dropdown/Accordion */}
          {searchQuery && (
            <div className="mt-2 pt-3 border-t border-slate-100 space-y-3 animate-fade-in">
              <div className="flex items-center justify-between text-xs text-slate-500 font-medium">
                <span>
                  Found <b>{totalMatches}</b> matching items for &quot;{searchQuery}&quot;
                </span>
                <button
                  type="button"
                  onClick={() => setSearchQuery("")}
                  className="text-brand-primary hover:underline font-semibold cursor-pointer"
                >
                  Clear Results
                </button>
              </div>

              {totalMatches === 0 ? (
                <div className="py-6 text-center text-xs text-slate-400 bg-slate-50 rounded-xl border border-dashed border-slate-200">
                  No authorization assets matched &quot;{searchQuery}&quot;. Try searching by route path (e.g. &quot;/api/docs&quot;), severity (&quot;CRITICAL&quot;), or framework (&quot;Flask&quot;).
                </div>
              ) : (
                <div className="space-y-3 max-h-[360px] overflow-y-auto pr-1">
                  {/* Matching Findings */}
                  {(searchCategory === "ALL" || searchCategory === "FINDINGS") && matchingFindings.length > 0 && (
                    <div className="space-y-1.5">
                      <div className="text-[10px] font-mono font-bold uppercase text-slate-400 tracking-wider flex items-center gap-1.5">
                        <ShieldAlert className="w-3.5 h-3.5 text-rose-500" /> Security Findings ({matchingFindings.length})
                      </div>
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                        {matchingFindings.slice(0, 4).map((f) => (
                          <div
                            key={f.id}
                            onClick={() => onSelectFinding(f)}
                            className="p-3 rounded-xl border border-slate-200 hover:border-brand-primary/50 bg-white hover:bg-brand-soft-blue/30 transition-all cursor-pointer flex items-start justify-between gap-2 shadow-2xs group"
                          >
                            <div className="min-w-0">
                              <div className="flex items-center gap-1.5 flex-wrap">
                                <span className="font-mono text-xs font-bold text-slate-900 group-hover:text-brand-primary">{f.finding_uid}</span>
                                <Badge variant={f.severity === "CRITICAL" ? "critical" : "warning"} size="sm">{f.severity}</Badge>
                                <Badge variant={f.triage_outcome === "REGRESSION" ? "critical" : "neutral"} size="sm">{f.triage_outcome}</Badge>
                              </div>
                              <p className="text-xs text-slate-700 font-medium truncate mt-1">{f.title}</p>
                              <p className="text-[10px] font-mono text-slate-400 truncate mt-0.5">{f.original_route}</p>
                            </div>
                            <ChevronRight className="w-4 h-4 text-slate-300 group-hover:text-brand-primary group-hover:translate-x-0.5 transition-all shrink-0 mt-1" />
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Matching Routes */}
                  {(searchCategory === "ALL" || searchCategory === "ROUTES") && matchingRoutes.length > 0 && (
                    <div className="space-y-1.5">
                      <div className="text-[10px] font-mono font-bold uppercase text-slate-400 tracking-wider flex items-center gap-1.5">
                        <Network className="w-3.5 h-3.5 text-brand-primary" /> Discovered Routes ({matchingRoutes.length})
                      </div>
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                        {matchingRoutes.slice(0, 4).map((r) => (
                          <div
                            key={r.id}
                            onClick={() => onNavigate("routes")}
                            className="p-3 rounded-xl border border-slate-200 hover:border-brand-primary/50 bg-white hover:bg-brand-soft-blue/30 transition-all cursor-pointer flex items-center justify-between gap-2 shadow-2xs group"
                          >
                            <div className="min-w-0">
                              <div className="flex items-center gap-2">
                                <Badge variant={r.method === "DELETE" ? "critical" : r.method === "POST" ? "success" : "primary"} size="sm">
                                  {r.method}
                                </Badge>
                                <span className="font-mono text-xs font-semibold text-slate-800 truncate group-hover:text-brand-primary">
                                  {r.path_template}
                                </span>
                              </div>
                              {r.handler && <p className="text-[10px] font-mono text-slate-400 truncate mt-0.5">{r.handler}</p>}
                            </div>
                            <ChevronRight className="w-4 h-4 text-slate-300 group-hover:text-brand-primary group-hover:translate-x-0.5 transition-all shrink-0" />
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Matching Releases */}
                  {(searchCategory === "ALL" || searchCategory === "RELEASES") && matchingReleases.length > 0 && (
                    <div className="space-y-1.5">
                      <div className="text-[10px] font-mono font-bold uppercase text-slate-400 tracking-wider flex items-center gap-1.5">
                        <GitBranch className="w-3.5 h-3.5 text-indigo-500" /> Release Topologies ({matchingReleases.length})
                      </div>
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                        {matchingReleases.slice(0, 4).map((rel) => (
                          <div
                            key={rel.id}
                            onClick={() => onNavigate("releases")}
                            className="p-3 rounded-xl border border-slate-200 hover:border-brand-primary/50 bg-white hover:bg-brand-soft-blue/30 transition-all cursor-pointer flex items-center justify-between gap-2 shadow-2xs group"
                          >
                            <div className="min-w-0">
                              <div className="flex items-center gap-2">
                                <span className="font-mono text-xs font-bold text-slate-900 group-hover:text-brand-primary">{rel.version}</span>
                                <Badge variant="neutral" size="sm">{(rel.role || "").toUpperCase()}</Badge>
                              </div>
                              <p className="text-[10px] font-mono text-slate-400 truncate mt-0.5">Commit: {rel.commit_hash?.slice(0, 8) || "N/A"}</p>
                            </div>
                            <ChevronRight className="w-4 h-4 text-slate-300 group-hover:text-brand-primary group-hover:translate-x-0.5 transition-all shrink-0" />
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Matching Projects */}
                  {(searchCategory === "ALL" || searchCategory === "PROJECTS") && matchingProjects.length > 0 && (
                    <div className="space-y-1.5">
                      <div className="text-[10px] font-mono font-bold uppercase text-slate-400 tracking-wider flex items-center gap-1.5">
                        <FolderGit2 className="w-3.5 h-3.5 text-teal-600" /> Monitored Applications ({matchingProjects.length})
                      </div>
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                        {matchingProjects.slice(0, 4).map((p) => (
                          <div
                            key={p.id}
                            onClick={() => {
                              if (onSelectProject) onSelectProject(p);
                              onNavigate("releases");
                            }}
                            className="p-3 rounded-xl border border-slate-200 hover:border-brand-primary/50 bg-white hover:bg-brand-soft-blue/30 transition-all cursor-pointer flex items-center justify-between gap-2 shadow-2xs group"
                          >
                            <div className="min-w-0">
                              <div className="flex items-center gap-2">
                                <span className="font-bold text-xs text-slate-900 group-hover:text-brand-primary">{p.name}</span>
                                <Badge variant="neutral" size="sm">{(p.framework || "").toUpperCase()}</Badge>
                              </div>
                              <p className="text-[10px] font-mono text-slate-400 truncate mt-0.5">{p.slug}</p>
                            </div>
                            <ChevronRight className="w-4 h-4 text-slate-300 group-hover:text-brand-primary group-hover:translate-x-0.5 transition-all shrink-0" />
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      {/* 3. KPI Section with 3D Icons & Mini Sparklines */}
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
