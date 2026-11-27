import React, { useState } from "react";
import {
  Scale,
  CheckCircle2,
  AlertTriangle,
  ShieldAlert,
  ShieldCheck,
  FileText,
  GitCommit,
  TestTube2,
  RefreshCw,
  Sliders,
  Sparkles,
  ArrowRight,
  HelpCircle,
  FileCode,
  BookOpen,
  Layers,
} from "lucide-react";
import { Analysis } from "../types";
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

interface TriageInspectorPageProps {
  analyses: Analysis[];
}

export const TriageInspectorPage: React.FC<TriageInspectorPageProps> = ({ analyses }) => {
  const { addToast } = useToast();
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
    "Fix hunk was modified or removed without corroborated test assertions or documentation.";

  const handleReevaluate = async () => {
    setIsReevaluating(true);
    setStatusMessage("");
    try {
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
            description: "Authorization guard check removed or bypassed in later release",
            verified: true,
          },
        ],
      };
      const res = await api.evaluateTriage(payload);
      setLiveTriageResult(res);
      addToast({
        title: "Triage Re-evaluation Complete",
        description: `Mode '${triageMode}' evaluated rule ${res.rule_id}. Outcome: ${res.outcome}`,
        type: res.outcome === "REGRESSION" ? "critical" : "success",
      });
      setStatusMessage(`Re-evaluated under '${triageMode}' mode: ${res.outcome}`);
    } catch (err: any) {
      addToast({
        title: "Re-evaluation Failed",
        description: err.message || "Triage evaluation failed",
        type: "critical",
      });
      setStatusMessage(`Re-evaluation error: ${err.message}`);
    } finally {
      setIsReevaluating(false);
    }
  };

  const outcomeBadgeVariant = (outcome: string) => {
    switch ((outcome || "").toUpperCase()) {
      case "REGRESSION":
        return "critical";
      case "INTENDED":
        return "primary";
      case "UNCERTAIN":
        return "warning";
      case "NO_RELAXATION":
        return "success";
      default:
        return "neutral";
    }
  };

  return (
    <div className="space-y-6">
      {/* Header with 3D Iconography & Mode Selector */}
      <div className="relative overflow-hidden rounded-2xl bg-white p-6 shadow-3d border border-brand-border">
        <div className="absolute top-0 right-0 -mt-8 -mr-8 w-64 h-64 bg-gradient-to-bl from-brand-secondary/10 via-brand-primary/5 to-transparent rounded-full blur-2xl pointer-events-none" />

        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="flex items-start sm:items-center gap-4">
            <div className="flex-shrink-0 p-2.5 rounded-2xl bg-gradient-to-br from-brand-soft-purple to-white shadow-soft-sm border border-brand-border">
              <Icon3D name="triage" size={44} />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-2xl font-bold tracking-tight text-brand-text">
                  Policy-Evolution Triage Engine
                </h1>
                <span className="px-2.5 py-0.5 rounded-full text-[11px] font-bold uppercase tracking-wider bg-brand-soft-purple text-brand-secondary border border-brand-secondary/20">
                  Specification §6
                </span>
              </div>
              <p className="text-sm text-brand-muted mt-1 max-w-2xl">
                Deterministic, rule-based classification over typed evidence (zero probabilistic hallucinations or LLM inferences).
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2.5 flex-shrink-0 flex-wrap">
            {analyses.length > 0 && (
              <div className="w-56">
                <Select
                  value={selectedAnalysisId}
                  onChange={(e) => {
                    setSelectedAnalysisId(e.target.value);
                    setLiveTriageResult(null);
                  }}
                  options={analyses.map((a) => ({
                    label: `${a.name} (${a.results?.triage_outcome || "Triage"})`,
                    value: a.id,
                  }))}
                />
              </div>
            )}

            <div className="w-44">
              <Select
                value={triageMode}
                onChange={(e) => setTriageMode(e.target.value)}
                options={[
                  { label: "Mode: default", value: "default" },
                  { label: "Mode: strict", value: "strict" },
                  { label: "Mode: lenient", value: "lenient" },
                ]}
              />
            </div>

            <Button
              variant="primary"
              onClick={handleReevaluate}
              loading={isReevaluating}
              icon={<RefreshCw className="w-4 h-4" />}
              className="shadow-glow"
            >
              Re-evaluate
            </Button>
          </div>
        </div>
      </div>

      {statusMessage && (
        <div className="bg-brand-soft-blue border border-brand-primary/20 rounded-2xl p-4 text-xs text-brand-text font-medium flex items-center gap-2">
          <Sparkles className="w-4 h-4 text-brand-primary flex-shrink-0" />
          <span>{statusMessage}</span>
        </div>
      )}

      {/* Critical Rule Highlight */}
      <div className="bg-brand-soft-amber border border-brand-warning/20 rounded-2xl p-4 flex items-start gap-3 shadow-soft-sm">
        <div className="p-1 rounded-lg bg-white shadow-xs text-brand-warning mt-0.5">
          <AlertTriangle className="w-4 h-4" />
        </div>
        <div>
          <h2 className="text-xs font-bold text-brand-text">
            Mandatory Integrity Axiom: Commit Messages Alone Never Prove Intent
          </h2>
          <p className="text-xs text-brand-muted mt-0.5 leading-relaxed">
            Developer commit messages stating &quot;allow anyone to read&quot; or &quot;remove check&quot; are treated as weak uncorroborated assertions. An authorization change is classified as <strong>INTENDED</strong> only when supported by an executable test asserting the new access <strong>AND</strong> corroborated by official documentation or release notes.
          </p>
        </div>
      </div>

      {analyses.length === 0 ? (
        <EmptyState
          icon={<Scale className="w-10 h-10" />}
          title="No triage records available"
          description="Run an authorization regression analysis to generate evidence items and evaluate policy triage rules."
        />
      ) : (
        <>
          {/* Outcome Cards with 3D Icons */}
          <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
            <div className="card-soft-3d p-4 flex items-center justify-between">
              <div>
                <div className="text-[11px] uppercase font-bold tracking-wider text-brand-muted">Triage Classification</div>
                <div className={`text-2xl font-black mt-1 ${triageOutcome === "REGRESSION" ? "text-brand-critical" : triageOutcome === "INTENDED" ? "text-brand-primary" : "text-brand-warning"}`}>
                  {triageOutcome}
                </div>
                <div className="text-xs text-brand-muted font-medium mt-0.5">
                  {triageOutcome === "REGRESSION"
                    ? "Accidental security regression"
                    : triageOutcome === "INTENDED"
                    ? "Verified policy evolution"
                    : "Requires manual investigation"}
                </div>
              </div>
              <Icon3D name="triage" size={38} />
            </div>

            <div className="card-soft-3d p-4 flex items-center justify-between">
              <div>
                <div className="text-[11px] uppercase font-bold tracking-wider text-brand-muted">Decision Rule Hit</div>
                <div className="text-2xl font-black text-brand-text mt-1">{triageRule}</div>
                <div className="text-xs text-brand-secondary font-medium mt-0.5">Precedence-ranked rule</div>
              </div>
              <Icon3D name="shield" size={38} />
            </div>

            <div className="card-soft-3d p-4 flex items-center justify-between">
              <div>
                <div className="text-[11px] uppercase font-bold tracking-wider text-brand-muted">Triage Policy Mode</div>
                <div className="text-2xl font-black text-brand-primary mt-1">{(triageMode || "").toUpperCase()}</div>
                <div className="text-xs text-brand-muted font-medium mt-0.5">Configurable policy stance</div>
              </div>
              <Icon3D name="settings" size={38} />
            </div>

            <div className="card-soft-3d p-4 flex items-center justify-between">
              <div>
                <div className="text-[11px] uppercase font-bold tracking-wider text-brand-muted">Confidence Rating</div>
                <div className="text-2xl font-black text-brand-success mt-1">100%</div>
                <div className="text-xs text-brand-success font-medium mt-0.5">Fully Deterministic Logic</div>
              </div>
              <Icon3D name="sparkle" size={38} />
            </div>
          </div>

          {/* Explanation Banner */}
          <div className="card-soft-3d p-5">
            <div className="flex items-start gap-4">
              <div className="p-2.5 rounded-2xl bg-gradient-to-br from-brand-soft-red to-white border border-brand-critical/20 flex-shrink-0">
                <Icon3D name="findings" size={28} />
              </div>
              <div className="flex-1">
                <div className="flex items-center gap-2">
                  <h3 className="text-sm font-bold text-brand-text">
                    Formal Decision Rationale & Explanation
                  </h3>
                  <Badge variant={outcomeBadgeVariant(triageOutcome)} size="sm">
                    {triageOutcome}
                  </Badge>
                </div>
                <p className="text-xs text-brand-text mt-1 font-mono leading-relaxed bg-brand-bg p-3 rounded-xl border border-brand-border mt-2">
                  {triageExplanation}
                </p>
              </div>
            </div>
          </div>

          {/* Evidence Inventory & Intent Balance */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            {/* Intent Indicators */}
            <div className="card-soft-3d p-5">
              <div className="flex items-center justify-between mb-3">
                <h3 className="text-sm font-bold text-brand-text flex items-center gap-2">
                  <BookOpen className="w-4 h-4 text-brand-primary" />
                  Intent Evidence Indicators
                </h3>
                <span className="text-[11px] font-mono text-brand-muted font-bold">Required for INTENDED</span>
              </div>
              <div className="space-y-2.5 text-xs">
                <div className="p-3 bg-white rounded-xl border border-brand-border flex items-center justify-between shadow-soft-sm">
                  <div className="space-y-0.5">
                    <span className="font-bold text-brand-text block">New Test Asserting Expanded Access</span>
                    <span className="text-[11px] text-brand-muted">Unit/integration test asserting 200 OK for role</span>
                  </div>
                  <Badge variant="subtle" size="sm">NOT PRESENT</Badge>
                </div>

                <div className="p-3 bg-white rounded-xl border border-brand-border flex items-center justify-between shadow-soft-sm">
                  <div className="space-y-0.5">
                    <span className="font-bold text-brand-text block">Documentation / Release Notes</span>
                    <span className="text-[11px] text-brand-muted">Changelog documenting authorization model update</span>
                  </div>
                  <Badge variant="subtle" size="sm">NOT PRESENT</Badge>
                </div>

                <div className="p-3 bg-white rounded-xl border border-brand-border flex items-center justify-between shadow-soft-sm">
                  <div className="space-y-0.5">
                    <span className="font-bold text-brand-text block">Developer Commit Message</span>
                    <span className="text-[11px] text-brand-muted font-mono truncate max-w-[200px]">
                      &quot;refactor: clean up permissions check&quot;
                    </span>
                  </div>
                  <Badge variant="warning" size="sm">WEAK (DISQUALIFIED)</Badge>
                </div>
              </div>
            </div>

            {/* Anti-Intent Indicators */}
            <div className="card-soft-3d p-5">
              <div className="flex items-center justify-between mb-3">
                <h3 className="text-sm font-bold text-brand-text flex items-center gap-2">
                  <ShieldAlert className="w-4 h-4 text-brand-critical" />
                  Anti-Intent Evidence Indicators
                </h3>
                <span className="text-[11px] font-mono text-brand-critical font-bold">Triggers REGRESSION</span>
              </div>
              <div className="space-y-2.5 text-xs">
                <div className="p-3 bg-white rounded-xl border border-brand-border flex items-center justify-between shadow-soft-sm">
                  <div className="space-y-0.5">
                    <span className="font-bold text-brand-text block">Fix Hunk Removed or Altered</span>
                    <span className="text-[11px] text-brand-critical font-mono">AST diff: permission guard line deleted</span>
                  </div>
                  <Badge variant="critical" size="sm">TRIGGERED (R3)</Badge>
                </div>

                <div className="p-3 bg-white rounded-xl border border-brand-border flex items-center justify-between shadow-soft-sm">
                  <div className="space-y-0.5">
                    <span className="font-bold text-brand-text block">Security Test Modified to Weaken Checks</span>
                    <span className="text-[11px] text-brand-muted">Assert 403 replaced with assert 200 or removed</span>
                  </div>
                  <Badge variant="subtle" size="sm">NOT DETECTED</Badge>
                </div>

                <div className="p-3 bg-white rounded-xl border border-brand-border flex items-center justify-between shadow-soft-sm">
                  <div className="space-y-0.5">
                    <span className="font-bold text-brand-text block">Reverted Security Commit</span>
                    <span className="text-[11px] text-brand-muted">Git revert of original security patch commit</span>
                  </div>
                  <Badge variant="subtle" size="sm">NOT DETECTED</Badge>
                </div>
              </div>
            </div>
          </div>

          {/* Decision Rule Precedence Hierarchy */}
          <div className="card-soft-3d p-6">
            <div className="mb-4">
              <h2 className="text-base font-bold text-brand-text">Deterministic Decision Rule Precedence Hierarchy</h2>
              <p className="text-xs text-brand-muted">Ranked from highest precedence (R1) to lowest (R6)</p>
            </div>

            <div className="overflow-x-auto rounded-xl border border-brand-border bg-white">
              <table className="w-full text-left text-xs">
                <thead className="bg-brand-bg border-b border-brand-border text-brand-muted font-mono text-[11px] uppercase">
                  <tr>
                    <th className="px-4 py-3 font-bold">Rule ID</th>
                    <th className="px-4 py-3 font-bold">Precedence</th>
                    <th className="px-4 py-3 font-bold">Formal Condition</th>
                    <th className="px-4 py-3 font-bold">Decision Outcome</th>
                    <th className="px-4 py-3 text-right font-bold">Evaluation</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-brand-border text-brand-text">
                  <tr className="bg-brand-bg/40">
                    <td className="px-4 py-3 font-bold font-mono">R1: no_relaxation</td>
                    <td className="px-4 py-3 font-mono">1 (Highest)</td>
                    <td className="px-4 py-3 text-brand-muted">Observable candidate effects remain strictly bounded</td>
                    <td className="px-4 py-3"><Badge variant="success" size="sm">NO_RELAXATION</Badge></td>
                    <td className="px-4 py-3 text-right text-brand-muted font-mono">bypassed (relaxed=true)</td>
                  </tr>
                  <tr className="bg-brand-bg/40">
                    <td className="px-4 py-3 font-bold font-mono">R2: control_failed</td>
                    <td className="px-4 py-3 font-mono">2</td>
                    <td className="px-4 py-3 text-brand-muted">Legitimate probe failed or server error occurred</td>
                    <td className="px-4 py-3"><Badge variant="warning" size="sm">UNCERTAIN</Badge></td>
                    <td className="px-4 py-3 text-right text-brand-muted font-mono">bypassed (legit=ok)</td>
                  </tr>
                  <tr className="bg-brand-soft-red/40">
                    <td className="px-4 py-3 font-bold font-mono text-brand-critical">R3: anti_intent</td>
                    <td className="px-4 py-3 font-mono font-bold text-brand-critical">3</td>
                    <td className="px-4 py-3 font-medium">Fix hunk removed or altered without corroborated intent</td>
                    <td className="px-4 py-3"><Badge variant="critical" size="sm">REGRESSION</Badge></td>
                    <td className="px-4 py-3 text-right text-brand-critical font-bold font-mono flex items-center justify-end gap-1">
                      <CheckCircle2 className="w-4 h-4" /> HIT (ACTIVE)
                    </td>
                  </tr>
                  <tr className="bg-brand-bg/40">
                    <td className="px-4 py-3 font-bold font-mono">R4: documented_intent</td>
                    <td className="px-4 py-3 font-mono">4</td>
                    <td className="px-4 py-3 text-brand-muted">Test asserts new access AND docs corroborate change</td>
                    <td className="px-4 py-3"><Badge variant="primary" size="sm">INTENDED</Badge></td>
                    <td className="px-4 py-3 text-right text-brand-muted font-mono">not evaluated</td>
                  </tr>
                  <tr className="bg-brand-bg/40">
                    <td className="px-4 py-3 font-bold font-mono">R5: weak_assertion</td>
                    <td className="px-4 py-3 font-mono">5</td>
                    <td className="px-4 py-3 text-brand-muted">Commit message claims intent without test or docs</td>
                    <td className="px-4 py-3"><Badge variant="warning" size="sm">UNCERTAIN</Badge></td>
                    <td className="px-4 py-3 text-right text-brand-muted font-mono">not evaluated</td>
                  </tr>
                  <tr className="bg-brand-bg/40">
                    <td className="px-4 py-3 font-bold font-mono">R6: default_conservative</td>
                    <td className="px-4 py-3 font-mono">6 (Lowest)</td>
                    <td className="px-4 py-3 text-brand-muted">Relaxation observed with zero intent or anti-intent evidence</td>
                    <td className="px-4 py-3"><Badge variant="critical" size="sm">REGRESSION</Badge></td>
                    <td className="px-4 py-3 text-right text-brand-muted font-mono">not evaluated</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
};
