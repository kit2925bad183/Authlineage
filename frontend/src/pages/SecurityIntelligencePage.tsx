import React, { useEffect, useState } from "react";
import { api } from "../services/api";
import { Project } from "../types";
import { Card } from "../components/Card";
import { Badge } from "../components/Badge";
import { Button } from "../components/Button";
import { Icon3D } from "../components/icons3d/Icon3D";
import { NavTab } from "../components/Sidebar";

interface SecurityIntelligencePageProps {
  selectedProject?: Project | null;
  onNavigate?: (tab: NavTab, findingId?: string) => void;
}

export const SecurityIntelligencePage: React.FC<SecurityIntelligencePageProps> = ({
  selectedProject,
  onNavigate,
}) => {
  const [projects, setProjects] = useState<Project[]>([]);
  const [selectedProjectId, setSelectedProjectId] = useState<string>(selectedProject?.id || "");
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // Intelligence Data
  const [crossReleaseData, setCrossReleaseData] = useState<any>(null);

  // NL Search
  const [searchQuery, setSearchQuery] = useState<string>("");
  const [searching, setSearching] = useState<boolean>(false);
  const [searchResult, setSearchResult] = useState<any>(null);

  useEffect(() => {
    loadProjects();
  }, []);

  useEffect(() => {
    if (selectedProject?.id) {
      setSelectedProjectId(selectedProject.id);
    }
  }, [selectedProject]);

  useEffect(() => {
    if (selectedProjectId) {
      loadIntelligence(selectedProjectId);
    }
  }, [selectedProjectId]);

  const loadProjects = async () => {
    try {
      setLoading(true);
      const projs = await api.getProjects();
      setProjects(projs);
      if (projs.length > 0 && !selectedProjectId) {
        setSelectedProjectId(projs[0].id);
      }
    } catch (err: any) {
      setError(err.message || "Failed to load projects");
    } finally {
      setLoading(false);
    }
  };

  const loadIntelligence = async (projectId: string) => {
    try {
      setLoading(true);
      setError(null);
      const data = await api.getIntelligenceCrossRelease(projectId);
      setCrossReleaseData(data);
    } catch (err: any) {
      setError(err.message || "Failed to load cross-release intelligence");
    } finally {
      setLoading(false);
    }
  };

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!searchQuery.trim() || !selectedProjectId) return;
    try {
      setSearching(true);
      const res = await api.searchSecurity(selectedProjectId, searchQuery);
      setSearchResult(res);
    } catch (err: any) {
      setError(err.message || "Search failed");
    } finally {
      setSearching(false);
    }
  };

  return (
    <div className="space-y-6 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 animate-fade-in">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-cyber-border pb-6">
        <div>
          <div className="flex items-center gap-3">
            <Icon3D name="shield" size={36} />
            <h1 className="text-3xl font-extrabold tracking-tight text-cyber-text">
              Authorization Risk Intelligence
            </h1>
          </div>
          <p className="mt-1 text-sm text-cyber-muted max-w-2xl">
            Longitudinal cross-release security analysis, authorization guard flip detection, high-churn endpoint monitoring, and explainable investigation assistance.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <select
            value={selectedProjectId}
            onChange={(e) => setSelectedProjectId(e.target.value)}
            className="bg-cyber-surface border border-cyber-border text-cyber-text text-sm rounded-lg px-4 py-2 focus:ring-cyber-primary focus:border-cyber-primary outline-none"
          >
            {projects.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name} ({p.framework})
              </option>
            ))}
          </select>

          <Button
            variant="outline"
            onClick={() => onNavigate && onNavigate("auth_graph")}
            className="flex items-center gap-2"
          >
            <Icon3D name="routes" size={16} />
            Graph View
          </Button>

          <Button
            variant="primary"
            onClick={() => onNavigate && onNavigate("investigation_workspace")}
            className="flex items-center gap-2"
          >
            <Icon3D name="code" size={16} />
            Investigation Workspace
          </Button>
        </div>
      </div>

      {error && (
        <div className="p-4 bg-red-900/20 border border-red-500/50 rounded-lg text-red-300 text-sm flex items-center justify-between">
          <span>{error}</span>
          <button onClick={() => setError(null)} className="text-red-400 hover:text-red-200">
            Dismiss
          </button>
        </div>
      )}

      {/* Natural Language Security Search Bar */}
      <Card className="p-4 bg-gradient-to-r from-cyber-surface/90 to-cyber-surface/60 border border-cyber-border shadow-lg">
        <form onSubmit={handleSearch} className="flex flex-col md:flex-row gap-3">
          <div className="relative flex-1">
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Ask anything or search: e.g., 'critical regressions in billing', 'high risk delete endpoints', 'relaxations in admin routes'..."
              className="w-full bg-cyber-bg/80 border border-cyber-border text-cyber-text placeholder-cyber-muted text-sm rounded-lg pl-4 pr-10 py-3 focus:ring-2 focus:ring-cyber-primary focus:border-transparent outline-none transition-all"
            />
            {searchQuery && (
              <button
                type="button"
                onClick={() => {
                  setSearchQuery("");
                  setSearchResult(null);
                }}
                className="absolute right-3 top-3 text-cyber-muted hover:text-cyber-text text-xs"
              >
                Clear
              </button>
            )}
          </div>
          <Button type="submit" variant="primary" disabled={searching} className="px-6 py-3">
            {searching ? "Searching..." : "Search Security"}
          </Button>
        </form>

        {/* Quick query pills */}
        <div className="flex flex-wrap items-center gap-2 mt-3 pt-3 border-t border-cyber-border/40 text-xs text-cyber-muted">
          <span className="font-semibold text-cyber-text/80">Try queries:</span>
          {[
            "critical regressions in billing",
            "high risk delete routes",
            "relaxations in admin",
            "findings with state mutation",
            "low evidence quality",
          ].map((pill) => (
            <button
              key={pill}
              type="button"
              onClick={() => {
                setSearchQuery(pill);
              }}
              className="px-2.5 py-1 rounded bg-cyber-bg/60 hover:bg-cyber-primary/20 border border-cyber-border/50 text-cyber-muted hover:text-cyber-primary transition-colors cursor-pointer"
            >
              "{pill}"
            </button>
          ))}
        </div>

        {/* Search Results Display */}
        {searchResult && (
          <div className="mt-4 p-4 bg-cyber-bg/90 rounded-lg border border-cyber-border space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-sm font-semibold text-cyber-primary">
                {searchResult.explanation}
              </span>
              <Badge variant="neutral">
                {searchResult.total_matches} match{searchResult.total_matches === 1 ? "" : "es"}
              </Badge>
            </div>

            {searchResult.matches.length > 0 ? (
              <div className="space-y-2 max-h-64 overflow-y-auto pr-1">
                {searchResult.matches.map((m: any) => (
                  <div
                    key={m.id}
                    onClick={() => onNavigate && onNavigate("investigation_workspace", m.id)}
                    className="p-3 rounded bg-cyber-surface/60 hover:bg-cyber-surface border border-cyber-border/60 hover:border-cyber-primary/50 cursor-pointer transition-all flex items-center justify-between"
                  >
                    <div className="space-y-1">
                      <div className="flex items-center gap-2">
                        <Badge
                          variant={
                            m.triage_outcome === "REGRESSION"
                              ? "regression"
                              : m.triage_outcome === "UNCERTAIN"
                              ? "uncertain"
                              : "safe"
                          }
                        >
                          {m.triage_outcome || m.triage_status}
                        </Badge>
                        <span className="font-mono text-sm font-medium text-cyber-text">
                          {m.original_route || `${m.method || "GET"} ${m.path_template || "/"}`}
                        </span>
                      </div>
                      <p className="text-xs text-cyber-muted line-clamp-1">{m.title || m.description}</p>
                    </div>

                    <div className="flex items-center gap-3">
                      <div className="text-right">
                        <div className="text-xs text-cyber-muted">Risk Score</div>
                        <span className="font-mono text-sm font-bold text-amber-400">
                          {m.risk_score ?? "N/A"}/100
                        </span>
                      </div>
                      <Button variant="outline" size="sm">
                        Inspect
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-sm text-cyber-muted italic">No findings matched the search criteria.</p>
            )}
          </div>
        )}
      </Card>

      {/* Longitudinal Metrics Cards */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
        <Card className="p-4 bg-cyber-surface border-cyber-border">
          <div className="text-xs font-medium text-cyber-muted">Releases Analyzed</div>
          <div className="mt-2 text-2xl font-extrabold text-cyber-text">
            {crossReleaseData?.release_count ?? 0}
          </div>
          <div className="mt-1 text-xs text-cyber-muted/80">Chronological history</div>
        </Card>

        <Card className="p-4 bg-cyber-surface border-cyber-border">
          <div className="text-xs font-medium text-cyber-muted">Churn Endpoints</div>
          <div className="mt-2 text-2xl font-extrabold text-cyan-400">
            {crossReleaseData?.churn_routes?.length ?? 0}
          </div>
          <div className="mt-1 text-xs text-cyber-muted/80">High modification rate</div>
        </Card>

        <Card className="p-4 bg-cyber-surface border-cyber-border">
          <div className="text-xs font-medium text-cyber-muted">Guard Flips</div>
          <div className="mt-2 text-2xl font-extrabold text-amber-400">
            {crossReleaseData?.guard_flips?.length ?? 0}
          </div>
          <div className="mt-1 text-xs text-cyber-muted/80">Policy toggles detected</div>
        </Card>

        <Card className="p-4 bg-cyber-surface border-cyber-border">
          <div className="text-xs font-medium text-cyber-muted">Repeated Regressions</div>
          <div className="mt-2 text-2xl font-extrabold text-rose-400">
            {crossReleaseData?.repeated_regressions?.length ?? 0}
          </div>
          <div className="mt-1 text-xs text-cyber-muted/80">Persistent flaws</div>
        </Card>

        <Card className="p-4 bg-cyber-surface border-cyber-border">
          <div className="text-xs font-medium text-cyber-muted">Recurring Uncertain</div>
          <div className="mt-2 text-2xl font-extrabold text-purple-400">
            {crossReleaseData?.recurring_uncertain?.length ?? 0}
          </div>
          <div className="mt-1 text-xs text-cyber-muted/80">Needs evidence probe</div>
        </Card>

        <Card className="p-4 bg-cyber-surface border-cyber-border">
          <div className="text-xs font-medium text-cyber-muted">Reopened Findings</div>
          <div className="mt-2 text-2xl font-extrabold text-orange-400">
            {crossReleaseData?.reopened_findings?.length ?? 0}
          </div>
          <div className="mt-1 text-xs text-cyber-muted/80">Resurfacing regressions</div>
        </Card>
      </div>

      {/* Main Longitudinal Sections: Churn Routes & Guard Flips */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* High Churn Routes */}
        <Card className="p-6 bg-cyber-surface border-cyber-border space-y-4">
          <div className="flex items-center justify-between border-b border-cyber-border pb-3">
            <div>
              <h2 className="text-lg font-bold text-cyber-text flex items-center gap-2">
                <Icon3D name="routes" size={20} />
                High Churn Authorization Routes
              </h2>
              <p className="text-xs text-cyber-muted">
                Routes frequently modified or refactored across releases with heightened regression risk.
              </p>
            </div>
            <Badge variant="info">
              {crossReleaseData?.churn_routes?.length ?? 0} Endpoints
            </Badge>
          </div>

          <div className="space-y-3 max-h-96 overflow-y-auto pr-1">
            {crossReleaseData?.churn_routes?.length > 0 ? (
              crossReleaseData.churn_routes.map((cr: any, idx: number) => (
                <div
                  key={idx}
                  className="p-3 rounded-lg bg-cyber-bg/60 border border-cyber-border/80 hover:border-cyan-500/50 transition-colors"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-xs font-bold text-cyber-primary">
                      {cr.method} {cr.path_template}
                    </span>
                    <Badge variant="neutral">Resource: {cr.resource}</Badge>
                  </div>

                  <div className="mt-2 flex items-center gap-3 text-xs text-cyber-muted">
                    <span>
                      Observed in <strong>{cr.releases_count}</strong> releases
                    </span>
                    <span>•</span>
                    <span>
                      <strong>{cr.distinct_handlers?.length || 1}</strong> distinct handler implementation(s)
                    </span>
                  </div>

                  {cr.occurrences && (
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {cr.occurrences.map((occ: any, oidx: number) => (
                        <span
                          key={oidx}
                          className="px-2 py-0.5 rounded bg-cyber-surface text-[11px] font-mono text-cyber-muted border border-cyber-border/40"
                        >
                          {occ.version || occ.release_id.slice(0, 8)}: {occ.handler || "handler"}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              ))
            ) : (
              <p className="text-sm text-cyber-muted italic py-4 text-center">
                No high-churn routes identified across releases.
              </p>
            )}
          </div>
        </Card>

        {/* Guard Flips */}
        <Card className="p-6 bg-cyber-surface border-cyber-border space-y-4">
          <div className="flex items-center justify-between border-b border-cyber-border pb-3">
            <div>
              <h2 className="text-lg font-bold text-cyber-text flex items-center gap-2">
                <Icon3D name="shield" size={20} />
                Authorization Guard Flips
              </h2>
              <p className="text-xs text-cyber-muted">
                Endpoints where security controls toggled (regression introduced, fixed, or reopened).
              </p>
            </div>
            <Badge variant="uncertain">
              {crossReleaseData?.guard_flips?.length ?? 0} Detected
            </Badge>
          </div>

          <div className="space-y-3 max-h-96 overflow-y-auto pr-1">
            {crossReleaseData?.guard_flips?.length > 0 ? (
              crossReleaseData.guard_flips.map((gf: any, idx: number) => (
                <div
                  key={idx}
                  className="p-3 rounded-lg bg-cyber-bg/60 border border-amber-500/30 hover:border-amber-500/60 transition-colors"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-xs font-bold text-amber-300">
                      {gf.path_template || gf.route}
                    </span>
                    <Badge variant="regression">Flip sequence</Badge>
                  </div>

                  <p className="mt-1 text-xs text-cyber-muted">{gf.observation}</p>

                  <div className="mt-2 flex items-center gap-2">
                    {gf.transition_sequence?.map((seq: string, sidx: number) => (
                      <React.Fragment key={sidx}>
                        <Badge
                          variant={
                            seq === "REGRESSION"
                              ? "regression"
                              : seq.includes("SAFE") || seq === "INTENDED"
                              ? "safe"
                              : "neutral"
                          }
                        >
                          {seq}
                        </Badge>
                        {sidx < gf.transition_sequence.length - 1 && (
                          <span className="text-cyber-muted text-xs">→</span>
                        )}
                      </React.Fragment>
                    ))}
                  </div>
                </div>
              ))
            ) : (
              <p className="text-sm text-cyber-muted italic py-4 text-center">
                No authorization guard flip anomalies detected.
              </p>
            )}
          </div>
        </Card>
      </div>

      {/* Repeated Regressions & Resurfacing Alerts */}
      <Card className="p-6 bg-cyber-surface border-cyber-border space-y-4">
        <div className="flex items-center justify-between border-b border-cyber-border pb-3">
          <div>
            <h2 className="text-lg font-bold text-cyber-text">
              Persistent & Reopened Authorization Regressions
            </h2>
            <p className="text-xs text-cyber-muted">
              Endpoints requiring permanent guard enforcement and automated regression monitoring.
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="space-y-2">
            <h3 className="text-sm font-semibold text-rose-400">Repeated Broken-Access-Control Flaws</h3>
            {crossReleaseData?.repeated_regressions?.length > 0 ? (
              crossReleaseData.repeated_regressions.map((rr: any, idx: number) => (
                <div key={idx} className="p-3 rounded bg-cyber-bg/60 border border-rose-500/30 text-xs">
                  <div className="font-mono font-bold text-cyber-text">{rr.route}</div>
                  <div className="mt-1 text-cyber-muted flex items-center gap-3">
                    <span>Recurrence: <strong>{rr.recurrence_count} times</strong></span>
                    <span>First seen: {rr.first_seen}</span>
                  </div>
                </div>
              ))
            ) : (
              <p className="text-xs text-cyber-muted italic">No repeated regressions found.</p>
            )}
          </div>

          <div className="space-y-2">
            <h3 className="text-sm font-semibold text-orange-400">Reopened / Resurfaced Findings</h3>
            {crossReleaseData?.reopened_findings?.length > 0 ? (
              crossReleaseData.reopened_findings.map((rf: any, idx: number) => (
                <div key={idx} className="p-3 rounded bg-cyber-bg/60 border border-orange-500/30 text-xs">
                  <div className="font-mono font-bold text-cyber-text">{rf.route}</div>
                  <div className="mt-1 text-cyber-muted">
                    Previously resolved findings reappeared in latest candidate analysis.
                  </div>
                </div>
              ))
            ) : (
              <p className="text-xs text-cyber-muted italic">No reopened regressions found.</p>
            )}
          </div>
        </div>
      </Card>
    </div>
  );
};
