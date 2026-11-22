import React, { useEffect, useState } from "react";
import {
  GitCommitHorizontal,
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
} from "lucide-react";
import { Project, Release } from "../types";
import { Card } from "../components/Card";
import { Badge } from "../components/Badge";
import { Button } from "../components/Button";
import { api } from "../services/api";

interface TimelinePageProps {
  selectedProject: Project | null;
  releases: Release[];
}

export const TimelinePage: React.FC<TimelinePageProps> = ({ selectedProject, releases }) => {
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
    } catch (_) {}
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
          // If version has 'reg' or 'vuln' -> ALLOWED, else DENIED
          state = r.version.includes("reg") || r.version.includes("direct") || r.version.includes("moved") ? "ALLOWED" : "DENIED";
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
      await loadHistory();
    } catch (err: any) {
      setErrorMsg(err.message || "Localization evaluation failed");
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-navy-900 dark:text-white">
            Regression Timeline & Bisection Localization
          </h2>
          <p className="text-xs text-slate-500 mt-1">
            Chronological authorization policy evolution, transition points, and bisection localization bounds.
          </p>
        </div>

        <Button
          variant="primary"
          icon={<Play className="w-4 h-4 text-emerald-400" />}
          onClick={runBisection}
          disabled={running}
        >
          {running ? "Bisecting Releases..." : "Run Bisection Localization"}
        </Button>
      </div>

      {errorMsg && (
        <div className="p-3 text-xs bg-rose-50 border border-rose-200 text-rose-700 rounded-lg flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 text-rose-500 flex-shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      {/* Active Localization Verdict Card */}
      {activeResult && (
        <div className="bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 p-5 shadow-sm space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 dark:border-slate-800 pb-3">
            <div className="flex items-center gap-2">
              <span className="text-xs font-semibold text-slate-500">Verdict:</span>
              <Badge
                variant={
                  activeResult.outcome === "LOCALIZED"
                    ? "regression"
                    : activeResult.outcome === "AMBIGUOUS_RANGE"
                    ? "uncertain"
                    : activeResult.outcome === "NO_REGRESSION_OBSERVED"
                    ? "safe"
                    : "neutral"
                }
                size="md"
              >
                {activeResult.outcome}
              </Badge>
              <span className="font-mono text-xs text-slate-400">
                (Algorithm: Bisection {activeResult.algorithm_version || "1.0.0"})
              </span>
            </div>

            {runs.length > 1 && (
              <select
                className="text-xs font-mono border rounded px-2 py-1 bg-slate-50 dark:bg-slate-800 dark:border-slate-700"
                value={selectedRunId}
                onChange={async (e) => {
                  setSelectedRunId(e.target.value);
                  const detail = await api.getLocalizationDetail(e.target.value);
                  setActiveResult(detail);
                }}
              >
                {runs.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.id} — {r.outcome} ({r.created_at})
                  </option>
                ))}
              </select>
            )}
          </div>

          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="p-3 bg-slate-50 dark:bg-slate-800/40 rounded-lg border border-slate-200/80 dark:border-slate-800">
              <span className="text-[10px] text-slate-400 uppercase font-semibold">First Affected Release</span>
              <p className="text-sm font-mono font-bold text-navy-900 dark:text-white mt-1">
                {activeResult.first_affected_release ? (
                  <span className="text-rose-600 dark:text-rose-400">
                    {activeResult.first_affected_release}
                  </span>
                ) : (
                  <span className="text-slate-400">Not pinpointed (ambiguous)</span>
                )}
              </p>
            </div>

            <div className="p-3 bg-slate-50 dark:bg-slate-800/40 rounded-lg border border-slate-200/80 dark:border-slate-800">
              <span className="text-[10px] text-slate-400 uppercase font-semibold">Previous Unaffected Release</span>
              <p className="text-sm font-mono font-bold text-emerald-600 dark:text-emerald-400 mt-1">
                {activeResult.previous_unaffected_release || "None"}
              </p>
            </div>

            <div className="p-3 bg-slate-50 dark:bg-slate-800/40 rounded-lg border border-slate-200/80 dark:border-slate-800">
              <span className="text-[10px] text-slate-400 uppercase font-semibold">Uncertainty Bounds</span>
              <p className="text-xs font-mono text-slate-700 dark:text-slate-300 mt-1">
                [{activeResult.lower_bound || "start"}, {activeResult.upper_bound || "end"}]
              </p>
            </div>

            <div className="p-3 bg-slate-50 dark:bg-slate-800/40 rounded-lg border border-slate-200/80 dark:border-slate-800">
              <span className="text-[10px] text-slate-400 uppercase font-semibold">Evaluated / Skipped</span>
              <p className="text-xs font-mono text-slate-700 dark:text-slate-300 mt-1">
                {activeResult.releases_evaluated?.length || 0} evaluated / {activeResult.releases_skipped?.length || 0} skipped
              </p>
            </div>
          </div>

          {/* Reasoning Trace Log */}
          {activeResult.reasoning_trace && activeResult.reasoning_trace.length > 0 && (
            <div className="mt-3 p-3 bg-slate-900 text-slate-100 rounded-lg font-mono text-[11px] space-y-1">
              <span className="text-slate-400 font-bold block mb-1">Bisection Reasoning Trace:</span>
              {activeResult.reasoning_trace.map((t: string, i: number) => (
                <div key={i} className="text-slate-300 flex items-start gap-2">
                  <span className="text-slate-500">{i + 1}.</span>
                  <span>{t}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Timeline Card */}
      <Card
        title={`Release Chronology — ${selectedProject?.name || "Target App"}`}
        subtitle="Chronological release lineage tracking authorization invariants"
      >
        <div className="relative border-l-2 border-slate-200 dark:border-slate-800 ml-4 pl-6 space-y-8 py-2">
          {releases.map((rel, idx) => {
            const isVuln = rel.role === "vulnerable";
            const isFixed = rel.role === "fixed";
            const isLater = rel.role === "later";
            const isFirstAffected = activeResult?.first_affected_release === rel.id;
            const isPrevSafe = activeResult?.previous_unaffected_release === rel.id;

            return (
              <div key={rel.id} className="relative group">
                {/* Node icon on line */}
                <div
                  className={`absolute -left-[33px] top-1 w-5 h-5 rounded-full border-2 bg-white flex items-center justify-center dark:bg-slate-900 ${
                    isFirstAffected
                      ? "border-rose-600 bg-rose-100 text-rose-600 ring-4 ring-rose-200"
                      : isVuln
                      ? "border-rose-500 text-rose-500"
                      : isFixed
                      ? "border-emerald-500 text-emerald-500"
                      : "border-sky-500 text-sky-500"
                  }`}
                >
                  <div
                    className={`w-2 h-2 rounded-full ${
                      isFirstAffected
                        ? "bg-rose-600"
                        : isVuln
                        ? "bg-rose-500"
                        : isFixed
                        ? "bg-emerald-500"
                        : "bg-sky-500"
                    }`}
                  />
                </div>

                <div
                  className={`border rounded-xl p-4 space-y-2 transition-all ${
                    isFirstAffected
                      ? "bg-rose-50/40 border-rose-300 dark:bg-rose-950/20 dark:border-rose-800 shadow-sm"
                      : "bg-slate-50 border-slate-200/90 dark:bg-slate-800/40 dark:border-slate-800"
                  }`}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-sm font-bold text-navy-900 dark:text-white">
                        {rel.version}
                      </span>
                      <span className="text-xs text-slate-400 font-mono">({rel.tag})</span>
                      <Badge
                        variant={isVuln ? "regression" : isFixed ? "safe" : "uncertain"}
                        size="sm"
                      >
                        {rel.role.toUpperCase()}
                      </Badge>
                      {isFirstAffected && (
                        <Badge variant="regression" size="sm">
                          REGRESSION PINPOINT (LOCALIZED)
                        </Badge>
                      )}
                      {isPrevSafe && (
                        <Badge variant="safe" size="sm">
                          LAST VERIFIED SAFE
                        </Badge>
                      )}
                    </div>

                    <span className="text-[11px] font-mono text-slate-400">
                      Commit: {rel.commit_hash || "N/A"}
                    </span>
                  </div>

                  <p className="text-xs text-slate-600 dark:text-slate-400">
                    {isVuln
                      ? "Flawed access control: unauthenticated / unauthorized principal permitted to perform sensitive operation."
                      : isFixed
                      ? "Authorization fix introduced: establishes reference policy and isolates witness flip-set."
                      : rel.version.includes("direct")
                      ? "Vulnerability re-introduced: access guard removed from route."
                      : rel.version.includes("moved")
                      ? "Regression via route migration: route moved to /api/v2/documents/{id} without access check."
                      : rel.version.includes("bulk")
                      ? "Regression via bulk endpoint: /api/docs/bulk_get bypasses authorization check."
                      : rel.version.includes("intended")
                      ? "Intended policy expansion: legitimate tenant access enabled with tests and release notes."
                      : "Candidate release under monitoring."}
                  </p>

                  <div className="pt-2 border-t border-slate-200/60 dark:border-slate-700/60 flex items-center justify-between text-[11px] text-slate-500 font-mono">
                    <span>Introspected Endpoints: {rel.route_count || 0}</span>
                    <span>Build State: {rel.status}</span>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </Card>
    </div>
  );
};
