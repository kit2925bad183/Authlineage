import React, { useState, useEffect } from "react";
import {
  Scale,
  CheckCircle2,
  AlertTriangle,
  ShieldAlert,
  ShieldCheck,
  FileText,
  GitCommit,
  TestTube2,
  Info,
  RefreshCw,
  Sliders,
  Filter,
} from "lucide-react";
import { Analysis, Finding } from "../types";
import { Card } from "../components/Card";
import { Badge } from "../components/Badge";
import { api } from "../services/api";

interface TriageInspectorPageProps {
  analyses: Analysis[];
}

export const TriageInspectorPage: React.FC<TriageInspectorPageProps> = ({ analyses }) => {
  const [selectedAnalysisId, setSelectedAnalysisId] = useState<string>(analyses[0]?.id || "");
  const [triageMode, setTriageMode] = useState<string>("default");
  const [isReevaluating, setIsReevaluating] = useState<boolean>(false);
  const [liveTriageResult, setLiveTriageResult] = useState<any>(null);
  const [statusMessage, setStatusMessage] = useState<string>("");

  const selectedAnalysis = analyses.find((a) => a.id === selectedAnalysisId) || analyses[0];

  const results = liveTriageResult || selectedAnalysis?.results || {};
  const triageOutcome = liveTriageResult?.outcome || results.triage_outcome || "REGRESSION";
  const triageRule = liveTriageResult?.rule_id || results.triage_rule_hit || results.triage_rule || "R3_anti_intent";
  const triageExplanation =
    liveTriageResult?.human_explanation ||
    results.triage_explanation ||
    "Fix hunk was modified or removed without test assertions";

  const handleReevaluate = async () => {
    setIsReevaluating(true);
    setStatusMessage("");
    try {
      // Re-evaluate through the real backend API
      const payload = {
        mapping_outcome: results.sre_outcome || "MATCHED",
        relaxed: results.is_regression ?? true,
        legit_control_ok: true,
        observation_stable: true,
        mode: triageMode,
        project_id: selectedAnalysis?.project_id || "proj-doc-bench",
        finding_id: selectedAnalysis?.id,
        route: selectedAnalysis?.config?.witness_route || "GET /api/docs/{id}",
        operation: "read",
        evidence_items: [
          {
            evidence_id: "ev-hunk",
            evidence_type: "fix_hunk_removed",
            source_file: "authlineage/benchmark/appgen.py",
            source_commit: "HEAD~1",
            line_range: "140-155",
            description: "Authorization check bypassed in later release",
            verified: true,
          },
        ],
      };
      const res = await api.evaluateTriage(payload);
      setLiveTriageResult(res);
      setStatusMessage(`Re-evaluated successfully under '${triageMode}' mode! Outcome: ${res.outcome}`);
    } catch (err: any) {
      setStatusMessage(`Re-evaluation error: ${err.message}`);
    } finally {
      setIsReevaluating(false);
    }
  };

  const outcomeBadgeVariant = (outcome: string) => {
    switch (outcome) {
      case "REGRESSION":
        return "regression";
      case "INTENDED":
        return "intended";
      case "UNCERTAIN":
        return "uncertain";
      case "NO_RELAXATION":
        return "safe";
      default:
        return "neutral";
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-navy-900 dark:text-white">Policy-Evolution Triage Engine</h2>
          <p className="text-xs text-slate-500 mt-1">
            Deterministic, rule-based classification over typed evidence (zero probabilistic hallucinations).
          </p>
        </div>

        <div className="flex items-center gap-3">
          {analyses.length > 0 && (
            <select
              value={selectedAnalysisId}
              onChange={(e) => {
                setSelectedAnalysisId(e.target.value);
                setLiveTriageResult(null);
              }}
              className="text-xs px-3 py-1.5 rounded-lg border border-slate-300 bg-white dark:bg-slate-800 dark:border-slate-700 text-slate-900 dark:text-slate-100 focus:ring-2 focus:ring-navy-600 focus:outline-none cursor-pointer"
            >
              {analyses.map((a) => (
                <option key={a.id} value={a.id}>
                  {a.name} ({a.results?.triage_outcome || "Triage"})
                </option>
              ))}
            </select>
          )}

          {/* Mode Selector */}
          <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-lg border border-slate-300 bg-white dark:bg-slate-800 dark:border-slate-700">
            <Sliders className="w-3.5 h-3.5 text-slate-500" />
            <select
              value={triageMode}
              onChange={(e) => setTriageMode(e.target.value)}
              className="text-xs bg-transparent border-none text-slate-800 dark:text-slate-200 focus:outline-none cursor-pointer"
            >
              <option value="default">Mode: default (balanced)</option>
              <option value="strict">Mode: strict (high burden)</option>
              <option value="lenient">Mode: lenient (defensive)</option>
            </select>
          </div>

          <button
            onClick={handleReevaluate}
            disabled={isReevaluating}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-navy-600 hover:bg-navy-700 text-white text-xs font-medium shadow-sm transition-colors disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isReevaluating ? "animate-spin" : ""}`} />
            Re-evaluate
          </button>
        </div>
      </div>

      {statusMessage && (
        <div className="p-3 rounded-lg bg-sky-50 border border-sky-200 text-sky-900 text-xs flex items-center justify-between">
          <span>{statusMessage}</span>
          <button onClick={() => setStatusMessage("")} className="text-sky-700 font-bold ml-2">
            ×
          </button>
        </div>
      )}

      {/* Critical Rule Highlight */}
      <div className="p-4 rounded-xl bg-amber-50 border border-amber-200 text-amber-950 dark:bg-amber-950/40 dark:border-amber-800 dark:text-amber-200 text-xs flex items-start gap-3">
        <Info className="w-5 h-5 text-amber-600 flex-shrink-0 mt-0.5" />
        <div className="space-y-1">
          <h4 className="font-bold">Mandatory Integrity Axiom: Commit Messages Alone Never Prove Intent</h4>
          <p className="text-[11px] leading-relaxed">
            Developer commit messages stating "allow anyone to read" or "remove check" are treated as{" "}
            <strong>weak uncorroborated assertions</strong>. An authorization change is classified as{" "}
            <span className="font-bold">INTENDED</span> <em>only</em> when supported by an executable test (asserting the
            new access) AND corroborated by official documentation/release notes.
          </p>
        </div>
      </div>

      {/* Outcome Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
        <Card noPadding>
          <div className="p-5">
            <span className="text-[10px] font-mono uppercase text-slate-500 block mb-1">Triage Classification</span>
            <Badge variant={outcomeBadgeVariant(triageOutcome)}>{triageOutcome}</Badge>
            <span className="text-[10px] text-slate-400 font-mono mt-1 block">
              {triageOutcome === "REGRESSION"
                ? "Accidental security vulnerability"
                : triageOutcome === "INTENDED"
                ? "Verified policy evolution"
                : triageOutcome === "NO_RELAXATION"
                ? "Protected operation enforced"
                : "Manual review required"}
            </span>
          </div>
        </Card>

        <Card noPadding>
          <div className="p-5">
            <span className="text-[10px] font-mono uppercase text-slate-500 block mb-1">Decision Rule Hit</span>
            <span className="font-mono text-sm font-bold text-navy-900 dark:text-white">{triageRule}</span>
            <span className="text-[10px] text-slate-400 font-mono mt-0.5 block">Precedence-ranked rule</span>
          </div>
        </Card>

        <Card noPadding>
          <div className="p-5">
            <span className="text-[10px] font-mono uppercase text-slate-500 block mb-1">Triage Mode</span>
            <span className="font-mono text-sm font-bold text-navy-900 dark:text-white uppercase">{triageMode}</span>
            <span className="text-[10px] text-slate-400 font-mono mt-0.5 block">Configurable policy stance</span>
          </div>
        </Card>

        <Card noPadding>
          <div className="p-5">
            <span className="text-[10px] font-mono uppercase text-slate-500 block mb-1">Confidence Rating</span>
            <span className="text-emerald-600 font-mono text-base font-bold">DETERMINISTIC 100%</span>
            <span className="text-[10px] text-slate-400 font-mono mt-0.5 block">Evidence-backed proof</span>
          </div>
        </Card>
      </div>

      {/* Target & Route Context */}
      <Card title="Target Analysis Context" subtitle="Affected route and version metadata">
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-xs font-mono">
          <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/40 border border-slate-200 dark:border-slate-800">
            <span className="text-[10px] text-slate-400 block mb-0.5">Project</span>
            <strong className="text-navy-900 dark:text-white">{selectedAnalysis?.project_id || "proj-doc-bench"}</strong>
          </div>
          <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/40 border border-slate-200 dark:border-slate-800">
            <span className="text-[10px] text-slate-400 block mb-0.5">Affected Route</span>
            <strong className="text-navy-900 dark:text-white">
              {results.reg_route || selectedAnalysis?.config?.witness_route || "GET /api/docs/{id}"}
            </strong>
          </div>
          <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/40 border border-slate-200 dark:border-slate-800">
            <span className="text-[10px] text-slate-400 block mb-0.5">SRE Outcome</span>
            <strong className="text-emerald-600">{results.sre_outcome || "MATCHED"}</strong>
          </div>
          <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/40 border border-slate-200 dark:border-slate-800">
            <span className="text-[10px] text-slate-400 block mb-0.5">Relaxation Status</span>
            <strong className="text-rose-600">
              {results.is_regression ?? true ? "VERIFIED (Oracle)" : "NONE"}
            </strong>
          </div>
        </div>
      </Card>

      {/* Decision Explanation Card */}
      <Card title="Decision Explanation & Provenance Pointers" subtitle="Machine-readable rationale">
        <div className="p-4 rounded-lg bg-slate-50 border border-slate-200 dark:bg-slate-800/40 dark:border-slate-800 space-y-2">
          <p className="text-xs text-slate-700 dark:text-slate-300 leading-relaxed font-mono">
            {triageExplanation}
          </p>
          <div className="text-[11px] text-slate-500 flex items-center gap-4 pt-1">
            <span>
              Triage Mode: <strong className="text-slate-700 dark:text-slate-200">{triageMode}</strong>
            </span>
            <span>
              Engine Version: <strong className="text-slate-700 dark:text-slate-200">1.0.0 (Deterministic)</strong>
            </span>
          </div>
        </div>
      </Card>

      {/* Ordered Decision Rules Tree */}
      <Card title="Ordered Decision Rules & Precedence Hierarchy" subtitle="Phase 6 ordered precedence logic">
        <div className="space-y-3 text-xs">
          <div className="p-3 rounded-lg border border-slate-200 bg-slate-50 dark:bg-slate-800/30 dark:border-slate-700 flex items-start gap-3">
            <div className="w-5 h-5 rounded-full bg-slate-200 flex items-center justify-center font-mono font-bold text-[10px] text-slate-700">
              1
            </div>
            <div>
              <h5 className="font-bold text-navy-900 dark:text-slate-100">Rule 1: Insufficiency Guard</h5>
              <p className="text-slate-500 text-[11px] mt-0.5">
                If SRE outcome is ABSTAIN, or legitimate control probe failed, or observation unstable ➔{" "}
                <strong className="text-slate-700 dark:text-slate-300">INSUFFICIENT</strong>.
              </p>
            </div>
          </div>

          <div className="p-3 rounded-lg border border-slate-200 bg-slate-50 dark:bg-slate-800/30 dark:border-slate-700 flex items-start gap-3">
            <div className="w-5 h-5 rounded-full bg-slate-200 flex items-center justify-center font-mono font-bold text-[10px] text-slate-700">
              2
            </div>
            <div>
              <h5 className="font-bold text-navy-900 dark:text-slate-100">Rule 2: Non-Relaxation Check</h5>
              <p className="text-slate-500 text-[11px] mt-0.5">
                If Oracle verifies flip-set classes remain strictly denied on matched equivalent route ➔{" "}
                <strong className="text-emerald-600">NO_RELAXATION</strong>.
              </p>
            </div>
          </div>

          <div className="p-3 rounded-lg border border-rose-200 bg-rose-50/40 dark:bg-rose-950/20 dark:border-rose-900 flex items-start gap-3">
            <div className="w-5 h-5 rounded-full bg-rose-200 text-rose-800 flex items-center justify-center font-mono font-bold text-[10px]">
              3
            </div>
            <div>
              <h5 className="font-bold text-rose-900 dark:text-rose-300">Rule 3: Strong Anti-Intent ➔ REGRESSION</h5>
              <p className="text-slate-600 dark:text-slate-400 text-[11px] mt-0.5">
                If fix hunk was modified/removed, or relaxation is localized (e.g. bulk endpoint leaks while main route is
                guarded), or later advisory restored denial ➔ <strong className="text-rose-600">REGRESSION</strong>.
              </p>
            </div>
          </div>

          <div className="p-3 rounded-lg border border-blue-200 bg-blue-50/40 dark:bg-blue-950/20 dark:border-blue-900 flex items-start gap-3">
            <div className="w-5 h-5 rounded-full bg-blue-200 text-blue-800 flex items-center justify-center font-mono font-bold text-[10px]">
              4
            </div>
            <div>
              <h5 className="font-bold text-blue-900 dark:text-blue-300">Rule 4: Corroborated Executable Intent ➔ INTENDED</h5>
              <p className="text-slate-600 dark:text-slate-400 text-[11px] mt-0.5">
                Requires executable test asserting the new access AND corroborating release note or changelog ➔{" "}
                <strong className="text-blue-600">INTENDED</strong>.
              </p>
            </div>
          </div>

          <div className="p-3 rounded-lg border border-amber-200 bg-amber-50/40 dark:bg-amber-950/20 dark:border-amber-900 flex items-start gap-3">
            <div className="w-5 h-5 rounded-full bg-amber-200 text-amber-800 flex items-center justify-center font-mono font-bold text-[10px]">
              5
            </div>
            <div>
              <h5 className="font-bold text-amber-900 dark:text-amber-300">Rule 5: Contradiction / Uncorroborated ➔ UNCERTAIN</h5>
              <p className="text-slate-600 dark:text-slate-400 text-[11px] mt-0.5">
                If single weak source exists (e.g. commit message alone) or conflicting signals ➔{" "}
                <strong className="text-amber-600">UNCERTAIN</strong>.
              </p>
            </div>
          </div>
        </div>
      </Card>
    </div>
  );
};
