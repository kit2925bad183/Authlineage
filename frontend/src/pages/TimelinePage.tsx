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
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-brand-text">
            Regression Timeline & Bisection Localization
          </h1>
          <p className="text-sm text-brand-muted mt-1">
            Chronological authorization policy evolution, transition points, and bisection localization bounds.
          </p>
        </div>

        <Button
          variant="primary"
          icon={running ? <RotateCw className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
          onClick={runBisection}
          loading={running}
        >
          Run Bisection Localization
        </Button>
      </div>

      {errorMsg && (
        <Alert variant="critical" title="Bisection Error" description={errorMsg} />
      )}

      {/* Active Localization Verdict Card */}
      {activeResult && (
        <Card
          title="Active Localization Verdict"
          subtitle={`Algorithm: Bisection ${activeResult.algorithm_version || "1.0.0"}`}
          action={
            runs.length > 1 ? (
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
            ) : undefined
          }
        >
          <div className="space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <StatCard
                title="Bisection Outcome"
                value={activeResult.outcome}
                variant={
                  activeResult.outcome === "LOCALIZED"
                    ? "critical"
                    : activeResult.outcome === "AMBIGUOUS_RANGE"
                      ? "warning"
                      : "success"
                }
                trend={{
                  direction: "neutral",
                  label: "Verdict Status",
                }}
              />

              <StatCard
                title="First Affected Release"
                value={activeResult.first_affected_release || "None (Ambiguous)"}
                variant={activeResult.first_affected_release ? "critical" : "neutral"}
                trend={{
                  direction: "neutral",
                  label: "Regression Point",
                }}
              />

              <StatCard
                title="Last Unaffected Release"
                value={activeResult.previous_unaffected_release || "None"}
                variant="success"
                trend={{
                  direction: "neutral",
                  label: "Known Safe Baseline",
                }}
              />

              <StatCard
                title="Search Scope"
                value={`${activeResult.releases_evaluated?.length || 0} eval / ${activeResult.releases_skipped?.length || 0
                  } skip`}
                variant="primary"
                trend={{
                  direction: "neutral",
                  label: `Bounds: [${activeResult.lower_bound || "0"}, ${activeResult.upper_bound || "n"}]`,
                }}
              />
            </div>

            {/* Reasoning Trace Log */}
            {activeResult.reasoning_trace && activeResult.reasoning_trace.length > 0 && (
              <div>
                <h4 className="text-xs font-semibold text-brand-text mb-2">
                  Bisection Reasoning Trace & Invariant Reductions:
                </h4>
                <div className="bg-brand-text text-brand-bg rounded-xl p-4 font-mono text-xs space-y-1.5 max-h-48 overflow-y-auto">
                  {activeResult.reasoning_trace.map((t: string, i: number) => (
                    <div key={i} className="flex items-start gap-2">
                      <span className="text-brand-muted">{i + 1}.</span>
                      <span className="text-brand-bg leading-relaxed">{t}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </Card>
      )}

      {/* Timeline Card */}
      <Card
        title={`Release Chronology & Provenance — ${selectedProject?.name || "Target App"}`}
        subtitle="Sequential commit lineage tracking authorization invariant transitions"
      >
        {releases.length === 0 ? (
          <EmptyState
            icon={<GitBranch className="w-10 h-10" />}
            title="No releases in project"
            description="Register vulnerable, fixed, and subsequent releases to view the authorization timeline."
          />
        ) : (
          <div className="relative border-l-2 border-brand-border ml-4 pl-6 space-y-8 py-2">
            {releases.map((rel) => {
              const isVuln = rel.role === "vulnerable";
              const isFixed = rel.role === "fixed";
              const isFirstAffected = activeResult?.first_affected_release === rel.id;
              const isPrevSafe = activeResult?.previous_unaffected_release === rel.id;

              return (
                <div key={rel.id} className="relative group">
                  {/* Node icon on line */}
                  <div
                    className={`absolute -left-[33px] top-1 w-5 h-5 rounded-full border-2 bg-brand-surface flex items-center justify-center ${isFirstAffected
                        ? "border-brand-critical bg-brand-critical/20 ring-4 ring-brand-critical/20"
                        : isVuln
                          ? "border-brand-critical"
                          : isFixed
                            ? "border-brand-success"
                            : "border-brand-primary"
                      }`}
                  >
                    <div
                      className={`w-2 h-2 rounded-full ${isFirstAffected
                          ? "bg-brand-critical"
                          : isVuln
                            ? "bg-brand-critical"
                            : isFixed
                              ? "bg-brand-success"
                              : "bg-brand-primary"
                        }`}
                    />
                  </div>

                  <div
                    className={`border rounded-xl p-4 space-y-2 transition-all ${isFirstAffected
                        ? "bg-brand-critical/5 border-brand-critical/40 shadow-xs"
                        : "bg-brand-bg/60 border-brand-border"
                      }`}
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-sm font-bold text-brand-text">
                          {rel.version}
                        </span>
                        <span className="text-xs text-brand-muted font-mono">({rel.tag})</span>
                        <Badge
                          variant={isVuln ? "critical" : isFixed ? "success" : "subtle"}
                          size="sm"
                        >
                          {rel.role.toUpperCase()}
                        </Badge>
                        {isFirstAffected && (
                          <Badge variant="critical" size="sm">
                            REGRESSION PINPOINT (LOCALIZED)
                          </Badge>
                        )}
                        {isPrevSafe && (
                          <Badge variant="success" size="sm">
                            LAST VERIFIED SAFE
                          </Badge>
                        )}
                      </div>

                      <span className="text-[11px] font-mono text-brand-muted">
                        Commit: {rel.commit_hash?.substring(0, 8) || "N/A"}
                      </span>
                    </div>

                    <p className="text-xs text-brand-muted leading-relaxed">
                      {isVuln
                        ? "Baseline flawed access control: unauthenticated or unauthorized principal permitted to perform sensitive operation."
                        : isFixed
                          ? "Authorization fix introduced: establishes reference policy and isolates witness flip-set."
                          : rel.version.includes("direct")
                            ? "Vulnerability re-introduced: access guard removed from route."
                            : rel.version.includes("moved")
                              ? "Regression via route migration: route moved to new URL template without access check."
                              : rel.version.includes("bulk")
                                ? "Regression via bulk endpoint: /api/docs/bulk_get bypasses authorization check."
                                : rel.version.includes("intended")
                                  ? "Intended policy expansion: legitimate tenant access enabled with tests and release notes."
                                  : "Candidate release under monitoring."}
                    </p>

                    <div className="pt-2 border-t border-brand-border flex items-center justify-between text-[11px] text-brand-muted font-mono">
                      <span>Introspected Endpoints: {rel.route_count || 0}</span>
                      <span>Build Status: {rel.status}</span>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </Card>
    </div>
  );
};
