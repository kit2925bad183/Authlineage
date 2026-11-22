import React from "react";
import { GitCommitHorizontal, GitBranch, ShieldAlert, ShieldCheck, Clock, ArrowRight, AlertTriangle, Layers } from "lucide-react";
import { Project, Release } from "../types";
import { Card } from "../components/Card";
import { Badge } from "../components/Badge";

interface TimelinePageProps {
  selectedProject: Project | null;
  releases: Release[];
}

export const TimelinePage: React.FC<TimelinePageProps> = ({ selectedProject, releases }) => {
  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-navy-900 dark:text-white">
          Regression Timeline & Bisection Localization
        </h2>
        <p className="text-xs text-slate-500 mt-1">
          Chronological authorization policy evolution, transition points, and bisection localization bounds.
        </p>
      </div>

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

            return (
              <div key={rel.id} className="relative group">
                {/* Node icon on line */}
                <div
                  className={`absolute -left-[33px] top-1 w-5 h-5 rounded-full border-2 bg-white flex items-center justify-center dark:bg-slate-900 ${
                    isVuln
                      ? "border-rose-500 text-rose-500"
                      : isFixed
                      ? "border-emerald-500 text-emerald-500"
                      : "border-sky-500 text-sky-500"
                  }`}
                >
                  <div
                    className={`w-2 h-2 rounded-full ${
                      isVuln ? "bg-rose-500" : isFixed ? "bg-emerald-500" : "bg-sky-500"
                    }`}
                  />
                </div>

                <div className="bg-slate-50 border border-slate-200/90 rounded-xl p-4 dark:bg-slate-800/40 dark:border-slate-800 space-y-2">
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
                    <span>State: {rel.status}</span>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </Card>

      {/* Bisection Localization Principles */}
      <Card
        title="Bisection Localization & Ambiguity Handling"
        subtitle="Binary search over ordered commit tags with honest error intervals"
      >
        <div className="space-y-3 text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
          <p>
            When a regression is detected across a range of releases, AuthLineage performs{" "}
            <strong>bisection localization</strong> over the git release DAG. Unlike naive linear searches, it evaluates
            each intermediate release's buildability:
          </p>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
            <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 dark:bg-slate-800/40 dark:border-slate-800">
              <h5 className="font-bold text-navy-900 dark:text-slate-100 mb-1">
                Deterministic Pinpoint
              </h5>
              <p className="text-[11px]">
                If all intermediate releases compile and start cleanly, bisection isolates the exact commit introducing the
                regression in $O(\log N)$ evaluations.
              </p>
            </div>
            <div className="p-3 rounded-lg bg-amber-50/50 border border-amber-200 dark:bg-amber-950/20 dark:border-amber-900">
              <h5 className="font-bold text-amber-900 dark:text-amber-200 mb-1">
                Honest Ambiguous Interval
              </h5>
              <p className="text-[11px]">
                If an intermediate commit is unbuildable, AuthLineage returns an honest ambiguous range [v_last_safe,
                v_first_failing] rather than a fabricated pinpoint.
              </p>
            </div>
          </div>
        </div>
      </Card>
    </div>
  );
};
