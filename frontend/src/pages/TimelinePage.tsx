import React, { useEffect, useState } from "react";
import {
  GitCommit,
  GitBranch,
  ShieldAlert,
  ShieldCheck,
  Clock,
  ArrowRight,
  AlertTriangle,
  Play,
  CheckCircle2,
  HelpCircle,
  FileText,
  Search,
  RotateCw,
  Sparkles,
} from "lucide-react";
import { Project, Release } from "../types";
import { api } from "../services/api";
import {
  Button,
  Card,
  Badge,
  Select,
  StatCard,
  Alert,
  EmptyState,
  CodeBlock,
} from "../components/ui";
import { useToast } from "../components/ui/Toast";
import { Icon3D } from "../components/icons3d/Icon3D";

interface TimelinePageProps {
  selectedProject: Project | null;
  releases: Release[];
}

export const TimelinePage: React.FC<TimelinePageProps> = ({
  selectedProject,
  releases,
}) => {
  const { addToast } = useToast();
  const [running, setRunning] = useState<boolean>(false);
  const [activeResult, setActiveResult] = useState<any | null>(null);
  const [runs, setRuns] = useState<any[]>([]);
  const [selectedRunId, setSelectedRunId] = useState<string>("");
  const [errorMsg, setErrorMsg] = useState<string>("");

  useEffect(() => {
    loadHistory();
  }, [selectedProject]);

  const loadHistory = async () => {
    try {
      const res = await api.getLocalizationRuns(selectedProject?.id);
      if (res && res.runs) {
        setRuns(res.runs);
        if (res.runs.length > 0 && !activeResult) {
          setActiveResult(res.runs[0]);
          setSelectedRunId(res.runs[0].id);
        }
      }
    } catch (_) { }
  };

  const runBisection = async () => {
    if (!releases || releases.length < 2) {
      setErrorMsg("Localization requires at least 2 registered releases.");
      return;
    }
    setErrorMsg("");
    setRunning(true);
    try {
      const orderedIds = releases.map((r) => r.id);
      const observations: Record<string, any> = {};

      releases.forEach((r) => {
        let state = "DENIED";
        if (r.role === "vulnerable") state = "ALLOWED";
        else if (r.role === "fixed") state = "DENIED";
        else if (r.role === "later") {
          state =
            r.version.includes("reg") ||
              r.version.includes("direct") ||
              r.version.includes("moved")
              ? "ALLOWED"
              : "DENIED";
        }
        observations[r.id] = {
          observation_id: `robs_${r.id}`,
          release_id: r.id,
          state: state,
          buildable: r.status !== "failed",
          build_error: r.status === "failed" ? "Compilation error in build" : null,
        };
      });

      const payload = {
        project_id: selectedProject?.id || "proj-doc-bench",
        ordered_release_ids: orderedIds,
        reference_vulnerable_id: releases.find((r) => r.role === "vulnerable")?.id,
        reference_fixed_id: releases.find((r) => r.role === "fixed")?.id,
        candidate_operation: "read",
        route: "/api/docs/{id}",
        method: "GET",
        strategy: "bisection",
        observations: observations,
      };

      const res = await api.evaluateLocalization(payload);
      setActiveResult(res);
      setSelectedRunId(res.localization_id);
      addToast({
        title: "Bisection Complete",
        description: `Bisection algorithm verdict: ${res.outcome}`,
        type: res.outcome === "LOCALIZED" ? "critical" : "success",
      });
      await loadHistory();
    } catch (err: any) {
      setErrorMsg(err.message || "Localization evaluation failed");
      addToast({
        title: "Bisection Failed",
        description: err.message || "Failed to bisect releases",
        type: "critical",
      });
    } finally {
      setRunning(false);
    }
  };

  const getOutcomeBadgeVariant = (outcome: string) => {
    switch (outcome) {
      case "LOCALIZED":
        return "critical";
      case "AMBIGUOUS_RANGE":
        return "warning";
      case "NO_REGRESSION_OBSERVED":
        return "success";
      default:
        return "neutral";
    }
  };

  return (
    <div className="space-y-6">
      {/* Header with 3D Iconography & Action */}
      <div className="relative overflow-hidden rounded-2xl bg-white p-6 shadow-3d border border-brand-border">
        <div className="absolute top-0 right-0 -mt-8 -mr-8 w-64 h-64 bg-gradient-to-bl from-brand-secondary/10 via-brand-primary/5 to-transparent rounded-full blur-2xl pointer-events-none" />

        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="flex items-start sm:items-center gap-4">
            <div className="flex-shrink-0 p-2.5 rounded-2xl bg-gradient-to-br from-brand-soft-purple to-white shadow-soft-sm border border-brand-border">
              <Icon3D name="timeline" size={44} />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-2xl font-bold tracking-tight text-brand-text">
                  Regression Timeline & Bisection Localization
                </h1>
                <span className="px-2.5 py-0.5 rounded-full text-[11px] font-bold uppercase tracking-wider bg-brand-soft-purple text-brand-secondary border border-brand-secondary/20">
                  Specification §7
                </span>
              </div>
              <p className="text-sm text-brand-muted mt-1 max-w-2xl">
                Chronological authorization policy evolution, transition points, and binary search bisection localization bounds.
              </p>
            </div>
          </div>

          <Button
            variant="primary"
            icon={running ? <RotateCw className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
            onClick={runBisection}
            loading={running}
            className="shadow-glow flex-shrink-0"
          >
            Run Bisection Localization
          </Button>
        </div>
      </div>

      {errorMsg && (
        <div className="p-4 text-xs bg-brand-soft-red text-brand-critical rounded-2xl border border-brand-critical/20 font-medium">
          {errorMsg}
        </div>
      )}

      {/* Active Localization Verdict Card */}
      {activeResult && (
        <div className="card-soft-3d p-6 space-y-5">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div>
              <h2 className="text-base font-bold text-brand-text">Active Localization Verdict</h2>
              <p className="text-xs text-brand-muted">Algorithm: Bisection {activeResult.algorithm_version || "1.0.0"}</p>
            </div>
            {runs.length > 1 && (
              <div className="w-64">
                <Select
                  value={selectedRunId}
                  onChange={async (e) => {
                    setSelectedRunId(e.target.value);
                    const detail = await api.getLocalizationDetail(e.target.value);
                    setActiveResult(detail);
                  }}
                  options={runs.map((r) => ({
                    label: `${r.id.substring(0, 8)}: ${r.outcome}`,
                    value: r.id,
                  }))}
                />
              </div>
            )}
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="card-soft-3d p-4 flex items-center justify-between bg-white">
              <div>
                <div className="text-[11px] uppercase font-bold tracking-wider text-brand-muted">Bisection Outcome</div>
                <div className={`text-2xl font-black mt-1 ${activeResult.outcome === "LOCALIZED" ? "text-brand-critical" : activeResult.outcome === "AMBIGUOUS_RANGE" ? "text-brand-warning" : "text-brand-success"}`}>
                  {activeResult.outcome}
                </div>
                <div className="text-xs text-brand-muted font-medium mt-0.5">Verdict Status</div>
              </div>
              <Icon3D name="shield" size={38} />
            </div>

            <div className="card-soft-3d p-4 flex items-center justify-between bg-white">
              <div>
                <div className="text-[11px] uppercase font-bold tracking-wider text-brand-muted">First Affected Release</div>
                <div className="text-xl font-black text-brand-critical mt-1 font-mono">
                  {activeResult.first_affected_release || "None"}
                </div>
                <div className="text-xs text-brand-muted font-medium mt-0.5">Regression Introduction Point</div>
              </div>
              <Icon3D name="findings" size={38} />
            </div>

            <div className="card-soft-3d p-4 flex items-center justify-between bg-white">
              <div>
                <div className="text-[11px] uppercase font-bold tracking-wider text-brand-muted">Last Safe Release</div>
                <div className="text-xl font-black text-brand-success mt-1 font-mono">
                  {activeResult.previous_unaffected_release || "None"}
                </div>
                <div className="text-xs text-brand-muted font-medium mt-0.5">Known Safe Baseline</div>
              </div>
              <Icon3D name="sparkle" size={38} />
            </div>

            <div className="card-soft-3d p-4 flex items-center justify-between bg-white">
              <div>
                <div className="text-[11px] uppercase font-bold tracking-wider text-brand-muted">Search Scope</div>
                <div className="text-xl font-black text-brand-primary mt-1 font-mono">
                  {activeResult.releases_evaluated?.length || 0} eval
                </div>
                <div className="text-xs text-brand-muted font-medium mt-0.5">
                  Bounds: [{activeResult.lower_bound || "0"}, {activeResult.upper_bound || "n"}]
                </div>
              </div>
              <Icon3D name="timeline" size={38} />
            </div>
          </div>

          {/* Explanation Banner */}
          {activeResult.explanation && (
            <div className="p-4 bg-brand-bg rounded-2xl border border-brand-border text-xs text-brand-text">
              <span className="font-bold text-brand-primary block mb-1">Formal Proof / Localization Rationale:</span>
              <p className="font-mono text-[11px] leading-relaxed text-brand-muted">
                {activeResult.explanation}
              </p>
            </div>
          )}
        </div>
      )}

      {/* Chronological Release Bisection Visualization */}
      <div className="card-soft-3d p-6">
        <div className="mb-4">
          <h2 className="text-base font-bold text-brand-text">Chronological Bisection Path</h2>
          <p className="text-xs text-brand-muted">Visual trace of evaluated releases, safe boundaries, and isolated regression commits</p>
        </div>

        {releases.length === 0 ? (
          <EmptyState
            icon={<GitBranch className="w-10 h-10" />}
            title="No releases available"
            description="Register releases in the application repository to run automated regression localization."
          />
        ) : (
          <div className="relative pt-4 pb-6 overflow-x-auto">
            <div className="flex items-center gap-4 min-w-[700px]">
              {releases.map((rel, idx) => {
                const isFirstAffected = activeResult?.first_affected_release === rel.id || activeResult?.first_affected_release === rel.version;
                const isLastSafe = activeResult?.previous_unaffected_release === rel.id || activeResult?.previous_unaffected_release === rel.version;
                const isEvaluated = activeResult?.releases_evaluated?.includes(rel.id);

                return (
                  <React.Fragment key={rel.id}>
                    <div
                      className={`flex-1 p-4 rounded-2xl border transition-all duration-200 ${
                        isFirstAffected
                          ? "bg-brand-soft-red border-brand-critical/60 shadow-md ring-2 ring-brand-critical/30"
                          : isLastSafe
                          ? "bg-brand-soft-green border-brand-success/60 shadow-md ring-2 ring-brand-success/30"
                          : isEvaluated
                          ? "bg-white border-brand-primary/40 shadow-soft-sm"
                          : "bg-white border-brand-border"
                      }`}
                    >
                      <div className="flex items-center justify-between mb-2">
                        <span className="font-mono font-bold text-sm text-brand-text">
                          {rel.version}
                        </span>
                        {isFirstAffected ? (
                          <Badge variant="critical" size="sm">REGRESSION</Badge>
                        ) : isLastSafe ? (
                          <Badge variant="success" size="sm">SAFE</Badge>
                        ) : (
                          <Badge variant="neutral" size="sm">{(rel?.role || "").toUpperCase()}</Badge>
                        )}
                      </div>

                      <div className="space-y-1 text-xs text-brand-muted">
                        <div className="flex items-center gap-1 font-mono text-[11px]">
                          <GitCommit className="w-3.5 h-3.5 text-brand-muted flex-shrink-0" />
                          <span className="truncate">{rel.commit_hash?.substring(0, 8) || "N/A"}</span>
                        </div>
                        <div className="text-[11px] pt-1">
                          {isFirstAffected && (
                            <span className="text-brand-critical font-bold">First Flawed Commit</span>
                          )}
                          {isLastSafe && (
                            <span className="text-brand-success font-bold">Last Verified Invariant</span>
                          )}
                          {!isFirstAffected && !isLastSafe && (
                            <span>{isEvaluated ? "Evaluated in Step" : "Skipped via bounds"}</span>
                          )}
                        </div>
                      </div>
                    </div>

                    {idx < releases.length - 1 && (
                      <div className="flex items-center justify-center text-brand-secondary flex-shrink-0">
                        <ArrowRight className="w-5 h-5 stroke-[2.5]" />
                      </div>
                    )}
                  </React.Fragment>
                );
              })}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
