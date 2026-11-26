import React, { useState, useEffect } from "react";
import {
  GitCompare,
  ArrowRight,
  AlertTriangle,
  ShieldCheck,
  RefreshCw,
  SlidersHorizontal,
  FileCode,
} from "lucide-react";
import { Project, Release } from "../types";
import { api } from "../services/api";
import {
  Button,
  Card,
  Badge,
} from "../components/ui";
import { useToast } from "../components/ui/Toast";
import { Icon3D } from "../components/icons3d/Icon3D";

interface ReleaseComparisonPageProps {
  selectedProject: Project | null;
  releases: Release[];
}

export const ReleaseComparisonPage: React.FC<ReleaseComparisonPageProps> = ({
  selectedProject,
  releases,
}) => {
  const { addToast } = useToast();
  const [baseReleaseId, setBaseReleaseId] = useState<string>("");
  const [targetReleaseId, setTargetReleaseId] = useState<string>("");
  const [loading, setLoading] = useState(false);
  const [diffData, setDiffData] = useState<any | null>(null);
  const [activeTab, setActiveTab] = useState<"all" | "structural" | "behavioral">("all");

  // Auto-select latest two releases
  useEffect(() => {
    if (releases.length >= 2) {
      setBaseReleaseId(releases[releases.length - 2].id);
      setTargetReleaseId(releases[releases.length - 1].id);
    } else if (releases.length === 1) {
      setBaseReleaseId(releases[0].id);
      setTargetReleaseId(releases[0].id);
    }
  }, [releases]);

  const handleCompare = async () => {
    if (!baseReleaseId || !targetReleaseId) {
      addToast({ type: "critical", title: "Select Releases", description: "Please select both a baseline and candidate release." });
      return;
    }
    setLoading(true);
    try {
      const data = await api.compareReleases(baseReleaseId, targetReleaseId);
      setDiffData(data);
      addToast({ type: "success", title: "Comparison Complete", description: "Computed release diff with structural mutations and authorization divergences." });
    } catch (err: any) {
      addToast({ type: "critical", title: "Comparison Failed", description: err.message || "Could not compare releases." });
    } finally {
      setLoading(false);
    }
  };

  const structural = diffData?.structural_summary;
  const behavioral = diffData?.behavioral_summary;

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header Banner */}
      <div className="relative overflow-hidden rounded-2xl bg-gradient-to-r from-slate-900 via-indigo-950 to-slate-900 border border-slate-800 p-6 sm:p-8 text-white shadow-xl">
        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="flex items-start gap-4 sm:gap-5">
            <div className="shrink-0 p-2.5 rounded-2xl bg-white/10 border border-white/20">
              <Icon3D name="releases" size={48} />
            </div>
            <div>
              <div className="flex items-center gap-2.5 mb-1 flex-wrap">
                <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight">Real Release Comparison</h1>
                <Badge variant="primary" size="sm">Phase 13 Active</Badge>
              </div>
              <p className="text-slate-300 max-w-2xl text-xs sm:text-sm leading-relaxed">
                Two-panel comparative authorization analysis tracking structural endpoint mutations
                and behavioral broken-access-control regressions across software releases.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3 shrink-0">
            <Button
              variant="primary"
              size="md"
              disabled={loading || !baseReleaseId || !targetReleaseId}
              onClick={handleCompare}
              className="shadow-3d"
            >
              {loading ? (
                <>
                  <RefreshCw className="w-4 h-4 mr-2 animate-spin" />
                  Analyzing Diff...
                </>
              ) : (
                <>
                  <GitCompare className="w-4 h-4 mr-2" />
                  Run Release Comparison
                </>
              )}
            </Button>
          </div>
        </div>

        {/* Release Selector Bar */}
        <div className="relative z-10 mt-6 pt-6 border-t border-slate-800 grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="bg-slate-900/80 p-4 rounded-xl border border-slate-700/80">
            <label className="block text-[11px] font-bold text-slate-400 uppercase tracking-wider mb-2 font-mono">
              Baseline Release (Previous / Baseline)
            </label>
            <select
              value={baseReleaseId}
              onChange={(e) => setBaseReleaseId(e.target.value)}
              className="w-full bg-slate-800 text-white border border-slate-700 rounded-lg px-3 py-2 text-xs font-semibold focus:outline-none focus:ring-2 focus:ring-brand-primary"
            >
              <option value="">Select Baseline...</option>
              {releases.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.version} ({r.tag || "no tag"}) &mdash; {r.role}
                </option>
              ))}
            </select>
          </div>

          <div className="bg-slate-900/80 p-4 rounded-xl border border-slate-700/80">
            <label className="block text-[11px] font-bold text-slate-400 uppercase tracking-wider mb-2 font-mono">
              Candidate Release (Current / Candidate)
            </label>
            <select
              value={targetReleaseId}
              onChange={(e) => setTargetReleaseId(e.target.value)}
              className="w-full bg-slate-800 text-white border border-slate-700 rounded-lg px-3 py-2 text-xs font-semibold focus:outline-none focus:ring-2 focus:ring-brand-primary"
            >
              <option value="">Select Candidate...</option>
              {releases.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.version} ({r.tag || "no tag"}) &mdash; {r.role}
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {/* Summary KPI Cards if comparison data exists */}
      {diffData && (
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 sm:gap-4">
          <div className="p-4 rounded-xl bg-white border border-brand-border shadow-xs flex flex-col justify-between">
            <div className="flex items-center justify-between text-xs font-medium text-slate-500">
              <span className="font-mono text-[11px]">Net Endpoints</span>
              <Icon3D name="routes" size="sm" />
            </div>
            <div className="mt-2">
              <span className="text-xl sm:text-2xl font-bold font-mono text-slate-900">
                {structural?.net_change > 0 ? `+${structural.net_change}` : structural?.net_change}
              </span>
              <p className="text-[11px] text-slate-400 font-mono mt-0.5 truncate">
                {structural?.total_base_routes} &rarr; {structural?.total_target_routes}
              </p>
            </div>
          </div>

          <div className="p-4 rounded-xl bg-white border border-brand-border shadow-xs flex flex-col justify-between">
            <div className="flex items-center justify-between text-xs font-medium text-emerald-600">
              <span className="font-mono text-[11px]">Added Routes</span>
              <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
            </div>
            <div className="mt-2">
              <span className="text-xl sm:text-2xl font-bold font-mono text-emerald-600">
                +{structural?.added_count || 0}
              </span>
              <p className="text-[11px] text-slate-400 mt-0.5">New in candidate</p>
            </div>
          </div>

          <div className="p-4 rounded-xl bg-white border border-brand-border shadow-xs flex flex-col justify-between">
            <div className="flex items-center justify-between text-xs font-medium text-rose-600">
              <span className="font-mono text-[11px]">Removed Routes</span>
              <span className="w-2 h-2 rounded-full bg-rose-500" />
            </div>
            <div className="mt-2">
              <span className="text-xl sm:text-2xl font-bold font-mono text-rose-600">
                -{structural?.removed_count || 0}
              </span>
              <p className="text-[11px] text-slate-400 mt-0.5">Deprecated/deleted</p>
            </div>
          </div>

          <div className="p-4 rounded-xl bg-white border border-brand-border shadow-xs flex flex-col justify-between">
            <div className="flex items-center justify-between text-xs font-medium text-amber-600">
              <span className="font-mono text-[11px]">Modified Routes</span>
              <SlidersHorizontal className="w-3.5 h-3.5 text-amber-500" />
            </div>
            <div className="mt-2">
              <span className="text-xl sm:text-2xl font-bold font-mono text-amber-600">
                {structural?.modified_count || 0}
              </span>
              <p className="text-[11px] text-slate-400 mt-0.5">Handler / param updates</p>
            </div>
          </div>

          <div className="p-4 rounded-xl bg-white border border-brand-border shadow-xs flex flex-col justify-between">
            <div className="flex items-center justify-between text-xs font-medium text-rose-700">
              <span className="font-mono text-[11px]">BAC Regressions</span>
              <AlertTriangle className="w-3.5 h-3.5 text-rose-600" />
            </div>
            <div className="mt-2">
              <span className="text-xl sm:text-2xl font-bold font-mono text-rose-600">
                {behavioral?.regressions || 0}
              </span>
              <p className="text-[11px] text-rose-600 font-medium mt-0.5">Alerts</p>
            </div>
          </div>

          <div className="p-4 rounded-xl bg-white border border-brand-border shadow-xs flex flex-col justify-between">
            <div className="flex items-center justify-between text-xs font-medium text-indigo-600">
              <span className="font-mono text-[11px]">Safe Evolutions</span>
              <ShieldCheck className="w-3.5 h-3.5 text-indigo-500" />
            </div>
            <div className="mt-2">
              <span className="text-xl sm:text-2xl font-bold font-mono text-indigo-600">
                {(behavioral?.safe_tightenings || 0) + (behavioral?.safe_refactorings || 0)}
              </span>
              <p className="text-[11px] text-slate-400 mt-0.5">Legitimate updates</p>
            </div>
          </div>
        </div>
      )}

      {/* Main Diff Content */}
      {diffData ? (
        <Card className="p-5 sm:p-6">
          {/* Filter Tabs */}
          <div className="flex flex-wrap items-center justify-between gap-3 pb-5 border-b border-brand-border">
            <div className="flex items-center gap-1.5 bg-slate-100 p-1 rounded-xl">
              <button
                type="button"
                onClick={() => setActiveTab("all")}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-all cursor-pointer ${
                  activeTab === "all"
                    ? "bg-white text-brand-primary shadow-xs"
                    : "text-slate-600 hover:text-slate-900"
                }`}
              >
                All Changes
              </button>
              <button
                type="button"
                onClick={() => setActiveTab("structural")}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-all cursor-pointer ${
                  activeTab === "structural"
                    ? "bg-white text-brand-primary shadow-xs"
                    : "text-slate-600 hover:text-slate-900"
                }`}
              >
                Structural ({structural?.added_count + structural?.removed_count + structural?.modified_count + (structural?.versioned_count || 0) + (structural?.moved_count || 0)})
              </button>
              <button
                type="button"
                onClick={() => setActiveTab("behavioral")}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-all cursor-pointer ${
                  activeTab === "behavioral"
                    ? "bg-white text-brand-primary shadow-xs"
                    : "text-slate-600 hover:text-slate-900"
                }`}
              >
                Behavioral Divergences ({behavioral?.total_divergences || 0})
              </button>
            </div>

            <span className="text-xs text-slate-500 font-mono">
              Comparing <b>{diffData.base_release.version}</b> vs <b>{diffData.target_release.version}</b>
            </span>
          </div>

          {/* Tab 1: Structural Mutations Table */}
          {(activeTab === "all" || activeTab === "structural") && (
            <div className="mt-6 space-y-6">
              <h3 className="text-xs font-bold text-slate-800 uppercase tracking-wider font-mono flex items-center gap-2">
                <FileCode className="w-4 h-4 text-brand-primary" />
                Structural Endpoint Changes
              </h3>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {/* Added Routes Card */}
                <div className="border border-brand-border rounded-xl p-4 bg-slate-50/60">
                  <h4 className="text-xs font-semibold text-emerald-600 mb-3 flex items-center justify-between">
                    <span>Added Endpoints ({diffData.structural_details?.added?.length || 0})</span>
                    <Badge variant="success" size="sm">NEW</Badge>
                  </h4>
                  {diffData.structural_details?.added?.length === 0 ? (
                    <p className="text-xs text-slate-400 italic">No new endpoints added.</p>
                  ) : (
                    <div className="space-y-2 max-h-60 overflow-y-auto pr-1">
                      {diffData.structural_details.added.map((r: any, idx: number) => (
                        <div key={idx} className="flex items-center justify-between p-2 rounded-lg bg-white border border-slate-200 text-xs">
                          <div className="flex items-center gap-2 min-w-0">
                            <span className="font-mono font-bold text-emerald-600 px-1.5 py-0.5 rounded bg-emerald-50 text-[11px] shrink-0">{r.method}</span>
                            <span className="font-mono text-slate-800 truncate">{r.path_template}</span>
                          </div>
                          <span className="text-[10px] text-slate-400 font-mono truncate max-w-[120px] shrink-0">{r.handler || "handler"}</span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                {/* Removed Routes Card */}
                <div className="border border-brand-border rounded-xl p-4 bg-slate-50/60">
                  <h4 className="text-xs font-semibold text-rose-600 mb-3 flex items-center justify-between">
                    <span>Removed Endpoints ({diffData.structural_details?.removed?.length || 0})</span>
                    <Badge variant="critical" size="sm">DELETED</Badge>
                  </h4>
                  {diffData.structural_details?.removed?.length === 0 ? (
                    <p className="text-xs text-slate-400 italic">No endpoints removed.</p>
                  ) : (
                    <div className="space-y-2 max-h-60 overflow-y-auto pr-1">
                      {diffData.structural_details.removed.map((r: any, idx: number) => (
                        <div key={idx} className="flex items-center justify-between p-2 rounded-lg bg-white border border-slate-200 text-xs opacity-75">
                          <div className="flex items-center gap-2 min-w-0">
                            <span className="font-mono font-bold text-rose-600 line-through px-1.5 py-0.5 rounded bg-rose-50 text-[11px] shrink-0">{r.method}</span>
                            <span className="font-mono text-slate-800 line-through truncate">{r.path_template}</span>
                          </div>
                          <span className="text-[10px] text-slate-400 font-mono truncate max-w-[120px] shrink-0">{r.handler || "handler"}</span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>

              {/* Versioned & Moved Routes */}
              {(diffData.structural_details?.versioned?.length > 0 || diffData.structural_details?.moved?.length > 0) && (
                <div className="border border-brand-border rounded-xl p-4 bg-slate-50/60">
                  <h4 className="text-xs font-semibold text-brand-primary mb-3">
                    Versioned & Moved Endpoints (SRE Equivalence Mapping)
                  </h4>
                  <div className="space-y-2">
                    {[
                      ...(diffData.structural_details.versioned || []),
                      ...(diffData.structural_details.moved || []),
                    ].map((m: any, idx: number) => (
                      <div key={idx} className="flex items-center justify-between p-2.5 rounded-lg bg-white border border-slate-200 text-xs flex-wrap gap-2">
                        <div className="flex items-center gap-2.5">
                          <span className="font-mono font-bold text-brand-primary px-1.5 py-0.5 rounded bg-blue-50 text-[11px]">{m.method}</span>
                          <span className="font-mono text-slate-500">{m.base_path}</span>
                          <ArrowRight className="w-3.5 h-3.5 text-slate-400" />
                          <span className="font-mono font-semibold text-slate-900">{m.target_path}</span>
                        </div>
                        <div className="flex items-center gap-2">
                          <Badge variant="neutral" size="sm">{m.category}</Badge>
                          <span className="text-[11px] font-medium text-emerald-600 font-mono">
                            {(m.similarity * 100).toFixed(0)}% SRE Match
                          </span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Tab 2: Behavioral Divergences */}
          {(activeTab === "all" || activeTab === "behavioral") && (
            <div className="mt-8 space-y-4">
              <h3 className="text-xs font-bold text-slate-800 uppercase tracking-wider font-mono flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 text-rose-500" />
                Behavioral Access Control Divergences
              </h3>

              {diffData.behavioral_details?.length === 0 ? (
                <div className="p-8 text-center border border-dashed border-slate-300 rounded-xl bg-slate-50/50">
                  <ShieldCheck className="w-10 h-10 text-emerald-500 mx-auto mb-2" />
                  <p className="text-sm font-semibold text-slate-800">
                    No authorization regressions detected between these releases.
                  </p>
                  <p className="text-xs text-slate-500 mt-1">
                    All access control invariants and permission policies are preserved.
                  </p>
                </div>
              ) : (
                <div className="space-y-3">
                  {diffData.behavioral_details.map((b: any, idx: number) => {
                    const isRegression = b.diff_type === "REGRESSION";
                    return (
                      <div
                        key={idx}
                        className={`p-4 rounded-xl border transition-all ${
                          isRegression
                            ? "bg-rose-50/40 border-rose-200"
                            : "bg-indigo-50/30 border-indigo-200"
                        }`}
                      >
                        <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
                          <div className="flex items-start gap-3">
                            <span
                              className={`p-2 rounded-xl mt-0.5 shrink-0 ${
                                isRegression
                                  ? "bg-rose-100 text-rose-600"
                                  : "bg-indigo-100 text-indigo-600"
                              }`}
                            >
                              {isRegression ? <AlertTriangle className="w-4 h-4" /> : <ShieldCheck className="w-4 h-4" />}
                            </span>
                            <div>
                              <div className="flex items-center gap-2 flex-wrap">
                                <span className="font-mono text-xs font-bold text-slate-900">
                                  {b.finding_uid}
                                </span>
                                <Badge variant={isRegression ? "critical" : "primary"} size="sm">
                                  {b.diff_type}
                                </Badge>
                                <span className="text-xs font-semibold text-slate-700">
                                  {b.title}
                                </span>
                              </div>
                              <p className="font-mono text-xs text-slate-500 mt-1">
                                Route: {b.original_route} &rarr; Regressed: {b.regressed_route || "None"}
                              </p>
                            </div>
                          </div>

                          <div className="sm:text-right shrink-0">
                            <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-white border border-slate-200 text-slate-700 shadow-xs">
                              {b.effect_category}
                            </span>
                          </div>
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          )}
        </Card>
      ) : (
        <Card className="p-12 text-center">
          <div className="flex justify-center mb-4">
            <Icon3D name="releases" size="lg" />
          </div>
          <h3 className="text-base font-bold text-slate-800">
            Select Releases and Run Comparison
          </h3>
          <p className="text-xs text-slate-500 max-w-md mx-auto mt-1 leading-relaxed">
            Select a baseline release (e.g. earlier stable release) and candidate release to run
            structural path diffing and behavioral authorization verification.
          </p>
          <div className="mt-5">
            <Button
              variant="primary"
              disabled={loading || !baseReleaseId || !targetReleaseId}
              onClick={handleCompare}
            >
              <GitCompare className="w-4 h-4 mr-2" />
              Start Comparison Analysis
            </Button>
          </div>
        </Card>
      )}
    </div>
  );
};
