import React, { useState } from "react";
import {
  Play,
  CheckCircle2,
  AlertCircle,
  Clock,
  ShieldAlert,
  ShieldCheck,
  Compass,
  Scale,
  Layers,
  ChevronRight,
  RotateCw,
  Fingerprint,
  FileCode2,
} from "lucide-react";
import { Analysis, Project, Release } from "../types";
import { Card } from "../components/Card";
import { Button } from "../components/Button";
import { Badge } from "../components/Badge";
import { CodeViewer } from "../components/CodeViewer";
import { api } from "../services/api";

interface AnalysisRunnerPageProps {
  selectedProject: Project | null;
  releases: Release[];
  onAnalysisCompleted: () => void;
  onNavigate: (tab: any) => void;
}

export const AnalysisRunnerPage: React.FC<AnalysisRunnerPageProps> = ({
  selectedProject,
  releases,
  onAnalysisCompleted,
  onNavigate,
}) => {
  const vulnReleases = releases.filter((r) => r.role === "vulnerable");
  const fixedReleases = releases.filter((r) => r.role === "fixed");
  const laterReleases = releases.filter((r) => r.role === "later");

  const [vulnRelId, setVulnRelId] = useState<string>(vulnReleases[0]?.id || "");
  const [fixedRelId, setFixedRelId] = useState<string>(fixedReleases[0]?.id || "");
  const [laterRelId, setLaterRelId] = useState<string>(laterReleases[0]?.id || "");
  const [analysisName, setAnalysisName] = useState<string>("");
  const [seed, setSeed] = useState<number>(42);
  const [triageMode, setTriageMode] = useState<string>("default");

  const [running, setRunning] = useState(false);
  const [currentStep, setCurrentStep] = useState<number>(0);
  const [completedAnalysis, setCompletedAnalysis] = useState<Analysis | null>(null);
  const [error, setError] = useState<string | null>(null);

  const steps = [
    { title: "Target Environment Setup", desc: "Initialize in-process sandbox targets" },
    { title: "Route Inventory Extraction", desc: "Introspect WSGI / ASGI URL maps" },
    { title: "Principal Configuration", desc: "Configure owner, same-tenant, other-tenant" },
    { title: "Witness Construction", desc: "Execute flip-set isolation across vuln & fixed" },
    { title: "Controlled Probing", desc: "Snapshot, probe, state diff & independent sqlcheck" },
    { title: "Semantic Route Equivalence", desc: "Probe candidates with legitimate principals only" },
    { title: "Policy Evolution Triage", desc: "Evaluate typed evidence and commit assertions" },
    { title: "Structured Finding Synthesis", desc: "Generate reproducible finding records" },
  ];

  const handleStartAnalysis = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedProject || !vulnRelId || !fixedRelId || !laterRelId) {
      setError("Please select vulnerable baseline, fixed reference, and later candidate releases.");
      return;
    }

    setRunning(true);
    setError(null);
    setCompletedAnalysis(null);
    setCurrentStep(1);

    // Simulate progress steps while backend completes
    const interval = setInterval(() => {
      setCurrentStep((prev) => (prev < 7 ? prev + 1 : prev));
    }, 450);

    try {
      const result = await api.runAnalysis({
        project_id: selectedProject.id,
        vuln_rel_id: vulnRelId,
        fixed_rel_id: fixedRelId,
        later_rel_id: laterRelId,
        name: analysisName || `Analysis ${new Date().toLocaleTimeString()}`,
        seed: Number(seed),
        triage_mode: triageMode,
      });
      clearInterval(interval);
      setCurrentStep(8);
      setCompletedAnalysis(result);
      onAnalysisCompleted();
    } catch (err: any) {
      clearInterval(interval);
      setError(err.message || "Analysis execution failed.");
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h2 className="text-xl font-bold text-navy-900 dark:text-white">Authorization Regression Analysis</h2>
        <p className="text-xs text-slate-500 mt-1">
          Execute the complete 11-stage research workflow to construct BAC witnesses, match semantic route equivalence,
          and triage policy evolution.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column: Configuration Form */}
        <div className="lg:col-span-1">
          <Card title="Analysis Parameters" subtitle="Select release targets & execution configuration">
            <form onSubmit={handleStartAnalysis} className="space-y-4">
              {error && (
                <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-rose-700 text-xs flex items-start gap-2">
                  <AlertCircle className="w-4 h-4 mt-0.5 flex-shrink-0" />
                  <span>{error}</span>
                </div>
              )}

              <div>
                <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                  Analysis Name (Optional)
                </label>
                <input
                  type="text"
                  value={analysisName}
                  onChange={(e) => setAnalysisName(e.target.value)}
                  placeholder="e.g. Sprint 24 Authorization Audit"
                  className="w-full text-xs px-3 py-2 rounded-lg border border-slate-300 bg-white dark:bg-slate-800 dark:border-slate-700 text-slate-900 dark:text-slate-100 focus:ring-2 focus:ring-navy-600 focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                  1. Vulnerable Release (Baseline) *
                </label>
                <select
                  required
                  value={vulnRelId}
                  onChange={(e) => setVulnRelId(e.target.value)}
                  className="w-full text-xs px-3 py-2 rounded-lg border border-slate-300 bg-white dark:bg-slate-800 dark:border-slate-700 text-slate-900 dark:text-slate-100 focus:ring-2 focus:ring-navy-600 focus:outline-none cursor-pointer"
                >
                  <option value="">Select Vulnerable Release...</option>
                  {(vulnReleases.length > 0 ? vulnReleases : releases).map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.version} ({r.role})
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                  2. Fixed Release (Reference) *
                </label>
                <select
                  required
                  value={fixedRelId}
                  onChange={(e) => setFixedRelId(e.target.value)}
                  className="w-full text-xs px-3 py-2 rounded-lg border border-slate-300 bg-white dark:bg-slate-800 dark:border-slate-700 text-slate-900 dark:text-slate-100 focus:ring-2 focus:ring-navy-600 focus:outline-none cursor-pointer"
                >
                  <option value="">Select Fixed Release...</option>
                  {(fixedReleases.length > 0 ? fixedReleases : releases).map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.version} ({r.role})
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                  3. Later Release (Candidate) *
                </label>
                <select
                  required
                  value={laterRelId}
                  onChange={(e) => setLaterRelId(e.target.value)}
                  className="w-full text-xs px-3 py-2 rounded-lg border border-slate-300 bg-white dark:bg-slate-800 dark:border-slate-700 text-slate-900 dark:text-slate-100 focus:ring-2 focus:ring-navy-600 focus:outline-none cursor-pointer"
                >
                  <option value="">Select Later Candidate Release...</option>
                  {(laterReleases.length > 0 ? laterReleases : releases).map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.version} ({r.role})
                    </option>
                  ))}
                </select>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                    Random Seed
                  </label>
                  <input
                    type="number"
                    value={seed}
                    onChange={(e) => setSeed(Number(e.target.value))}
                    className="w-full text-xs px-3 py-2 rounded-lg border border-slate-300 bg-white dark:bg-slate-800 dark:border-slate-700 text-slate-900 dark:text-slate-100 font-mono"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                    Triage Mode
                  </label>
                  <select
                    value={triageMode}
                    onChange={(e) => setTriageMode(e.target.value)}
                    className="w-full text-xs px-3 py-2 rounded-lg border border-slate-300 bg-white dark:bg-slate-800 dark:border-slate-700 text-slate-900 dark:text-slate-100 focus:ring-2 focus:ring-navy-600 focus:outline-none cursor-pointer"
                  >
                    <option value="default">Default</option>
                    <option value="strict">Strict</option>
                    <option value="lenient">Lenient</option>
                  </select>
                </div>
              </div>

              <div className="pt-2">
                <Button
                  variant="primary"
                  type="submit"
                  disabled={running}
                  className="w-full"
                  icon={running ? <RotateCw className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4 fill-current text-sky-300" />}
                >
                  {running ? "Executing 11-Stage Pipeline..." : "Execute Authorization Analysis"}
                </Button>
              </div>
            </form>
          </Card>
        </div>

        {/* Right Column: Execution Stepper & Live Results */}
        <div className="lg:col-span-2 space-y-6">
          {/* Stepper Card */}
          <Card
            title="Analysis Stepper Execution"
            subtitle="Deterministic stage-by-stage verification pipeline"
          >
            <div className="space-y-3">
              {steps.map((step, idx) => {
                const stepNum = idx + 1;
                const isDone = currentStep > stepNum || (currentStep === 8 && !running);
                const isCurrent = currentStep === stepNum && running;

                return (
                  <div
                    key={idx}
                    className={`flex items-start gap-3 p-3 rounded-lg border transition-all ${
                      isDone
                        ? "bg-emerald-50/50 border-emerald-200 text-emerald-950 dark:bg-emerald-950/20 dark:border-emerald-800 dark:text-emerald-300"
                        : isCurrent
                        ? "bg-sky-50 border-sky-300 shadow-xs dark:bg-sky-950/40 dark:border-sky-700"
                        : "bg-slate-50/50 border-slate-200/60 opacity-60 dark:bg-slate-800/20 dark:border-slate-800"
                    }`}
                  >
                    <div className="mt-0.5">
                      {isDone ? (
                        <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                      ) : isCurrent ? (
                        <RotateCw className="w-4 h-4 text-sky-600 animate-spin" />
                      ) : (
                        <div className="w-4 h-4 rounded-full border border-slate-300 flex items-center justify-center text-[10px] font-mono text-slate-500">
                          {stepNum}
                        </div>
                      )}
                    </div>
                    <div className="flex-1">
                      <div className="flex items-center justify-between">
                        <h4 className="text-xs font-bold text-navy-900 dark:text-slate-100">{step.title}</h4>
                        {isDone && <span className="text-[10px] font-mono text-emerald-600 font-semibold">VERIFIED</span>}
                        {isCurrent && <span className="text-[10px] font-mono text-sky-600 font-semibold animate-pulse">RUNNING</span>}
                      </div>
                      <p className="text-[11px] text-slate-500 mt-0.5">{step.desc}</p>
                    </div>
                  </div>
                );
              })}
            </div>
          </Card>

          {/* Result Card */}
          {completedAnalysis && (
            <Card
              title="Execution Results & Finding Summary"
              subtitle={`Analysis ID: ${completedAnalysis.id} | Status: ${completedAnalysis.status.toUpperCase()}`}
              action={
                <Button variant="outline" size="sm" onClick={() => onNavigate("findings")}>
                  Inspect in Findings Workspace
                </Button>
              }
            >
              <div className="space-y-4">
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                  <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 dark:bg-slate-800/40 dark:border-slate-800">
                    <span className="text-[10px] font-mono uppercase text-slate-500 block">SRE Outcome</span>
                    <span className="text-sm font-bold font-mono text-navy-900 dark:text-white">
                      {completedAnalysis.results?.sre_outcome || "N/A"}
                    </span>
                  </div>
                  <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 dark:bg-slate-800/40 dark:border-slate-800">
                    <span className="text-[10px] font-mono uppercase text-slate-500 block">SRE Soft Score</span>
                    <span className="text-sm font-bold font-mono text-navy-900 dark:text-white">
                      {completedAnalysis.results?.sre_score !== undefined
                        ? completedAnalysis.results.sre_score.toFixed(3)
                        : "N/A"}
                    </span>
                  </div>
                  <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 dark:bg-slate-800/40 dark:border-slate-800">
                    <span className="text-[10px] font-mono uppercase text-slate-500 block">Triage Outcome</span>
                    <Badge
                      variant={
                        completedAnalysis.results?.triage_outcome === "REGRESSION"
                          ? "regression"
                          : completedAnalysis.results?.triage_outcome === "INTENDED"
                          ? "intended"
                          : "uncertain"
                      }
                    >
                      {completedAnalysis.results?.triage_outcome || "N/A"}
                    </Badge>
                  </div>
                  <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 dark:bg-slate-800/40 dark:border-slate-800">
                    <span className="text-[10px] font-mono uppercase text-slate-500 block">Is Regression</span>
                    <span
                      className={`text-sm font-bold font-mono ${
                        completedAnalysis.results?.is_regression ? "text-rose-600" : "text-emerald-600"
                      }`}
                    >
                      {completedAnalysis.results?.is_regression ? "CONFIRMED TRUE" : "FALSE"}
                    </span>
                  </div>
                </div>

                {/* Witness & Canary Details */}
                <div>
                  <h4 className="text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1.5">
                    Witness Specification & Flip Set:
                  </h4>
                  <CodeViewer code={completedAnalysis.witness || {}} maxHeight="180px" />
                </div>

                {/* Findings generated */}
                {completedAnalysis.findings && completedAnalysis.findings.length > 0 && (
                  <div>
                    <h4 className="text-xs font-semibold text-slate-700 dark:text-slate-300 mb-2">
                      Generated Findings ({completedAnalysis.findings.length}):
                    </h4>
                    <div className="space-y-2">
                      {completedAnalysis.findings.map((f) => (
                        <div
                          key={f.id}
                          className="p-3 rounded-lg border border-rose-200 bg-rose-50/40 flex items-center justify-between dark:bg-rose-950/20 dark:border-rose-900"
                        >
                          <div>
                            <div className="flex items-center gap-2">
                              <Badge variant="regression">{f.severity}</Badge>
                              <span className="text-xs font-mono font-bold text-navy-900 dark:text-white">
                                {f.finding_uid}
                              </span>
                            </div>
                            <h5 className="text-xs font-semibold text-slate-800 dark:text-slate-200 mt-1">
                              {f.title}
                            </h5>
                          </div>
                          <Button
                            variant="primary"
                            size="sm"
                            onClick={() => onNavigate("findings")}
                          >
                            Details
                          </Button>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
};

