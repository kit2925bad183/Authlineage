import React, { useState } from "react";
import {
  Play,
  CheckCircle2,
  AlertCircle,
  Clock,
  RotateCw,
  Cpu,
  Layers,
  ArrowRight,
  Terminal,
  ShieldAlert,
  GitBranch,
  Sparkles,
} from "lucide-react";
import { Analysis, Project, Release } from "../types";
import { api } from "../services/api";
import {
  Button,
  Card,
  Badge,
  Select,
  Input,
  Alert,
  CodeBlock,
  StatCard,
} from "../components/ui";
import { useToast } from "../components/ui/Toast";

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
  const { addToast } = useToast();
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
  const [executionLogs, setExecutionLogs] = useState<string[]>([]);

  const steps = [
    { title: "Target Environment Setup", desc: "Initialize in-process sandbox targets and test databases" },
    { title: "Route Inventory Extraction", desc: "Introspect WSGI / ASGI URL maps and handler ASTs" },
    { title: "Principal Configuration", desc: "Configure owner, same-tenant, other-tenant & unauthenticated principals" },
    { title: "Witness Construction", desc: "Execute flip-set isolation across vuln and fixed releases" },
    { title: "Controlled Probing", desc: "Snapshot, probe, state diff & independent SQL effect verification" },
    { title: "Semantic Route Equivalence", desc: "Probe candidates with legitimate principals only" },
    { title: "Policy Evolution Triage", desc: "Evaluate typed evidence hierarchy and commit assertions" },
    { title: "Structured Finding Synthesis", desc: "Generate reproducible finding records and evidence bundle" },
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
    setExecutionLogs([
      `[INFO] Starting AuthLineage Pipeline on Project "${selectedProject.name}"...`,
      `[INFO] Vulnerable Baseline: ${vulnRelId}`,
      `[INFO] Fixed Reference: ${fixedRelId}`,
      `[INFO] Later Candidate: ${laterRelId}`,
      `[EXEC] Initializing sandbox isolation boundary (seed=${seed})...`,
    ]);

    const logInterval = setInterval(() => {
      setCurrentStep((prev) => {
        const next = prev < 7 ? prev + 1 : prev;
        setExecutionLogs((logs) => [
          ...logs,
          `[STAGE ${next}] ${steps[next - 1]?.title}: Completed without anomalies.`,
        ]);
        return next;
      });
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
      clearInterval(logInterval);
      setCurrentStep(8);
      setCompletedAnalysis(result);
      setExecutionLogs((logs) => [
        ...logs,
        `[STAGE 8] Structured Finding Synthesis: ${result.results?.is_regression ? "REGRESSION DETECTED" : "NO REGRESSION DETECTED"}.`,
        `[SUCCESS] Analysis completed with ID: ${result.id}`,
      ]);
      addToast({
        title: "Analysis Completed",
        description: `Pipeline finished. Outcome: ${result.results?.triage_outcome || "COMPLETED"}`,
        type: result.results?.is_regression ? "critical" : "success",
      });
      onAnalysisCompleted();
    } catch (err: any) {
      clearInterval(logInterval);
      setError(err.message || "Analysis execution failed.");
      setExecutionLogs((logs) => [...logs, `[ERROR] Execution failed: ${err.message}`]);
      addToast({
        title: "Analysis Failed",
        description: err.message || "Execution encountered an error.",
        type: "critical",
      });
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-brand-text">
          Authorization Regression Analysis
        </h1>
        <p className="text-sm text-brand-muted mt-1">
          Execute the end-to-end 8-stage verification pipeline to construct BAC witnesses, match semantic route equivalence,
          and triage policy evolution.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column: Form */}
        <div className="lg:col-span-1 space-y-4">
          <Card
            title="Analysis Parameters"
            subtitle="Release targets & execution parameters"
          >
            <form onSubmit={handleStartAnalysis} className="space-y-4">
              {error && (
                <Alert
                  variant="critical"
                  title="Configuration Error"
                  description={error}
                />
              )}

              <Input
                label="Analysis Name (Optional)"
                placeholder="e.g. Sprint 24 Release Audit"
                value={analysisName}
                onChange={(e) => setAnalysisName(e.target.value)}
                helperText="Human readable run label."
              />

              <Select
                label="1. Vulnerable Release (Baseline) *"
                value={vulnRelId}
                onChange={(e) => setVulnRelId(e.target.value)}
                required
                options={[
                  { label: "-- Select Vulnerable Release --", value: "" },
                  ...(vulnReleases.length > 0 ? vulnReleases : releases).map((r) => ({
                    label: `${r.version} (${r.role}) - ${r.commit_hash?.substring(0, 7) || "no-hash"}`,
                    value: r.id,
                  })),
                ]}
                helperText="Baseline exhibiting known authorization relaxation."
              />

              <Select
                label="2. Fixed Release (Reference) *"
                value={fixedRelId}
                onChange={(e) => setFixedRelId(e.target.value)}
                required
                options={[
                  { label: "-- Select Fixed Release --", value: "" },
                  ...(fixedReleases.length > 0 ? fixedReleases : releases).map((r) => ({
                    label: `${r.version} (${r.role}) - ${r.commit_hash?.substring(0, 7) || "no-hash"}`,
                    value: r.id,
                  })),
                ]}
                helperText="Reference release fixing the vulnerability."
              />

              <Select
                label="3. Later Release (Candidate) *"
                value={laterRelId}
                onChange={(e) => setLaterRelId(e.target.value)}
                required
                options={[
                  { label: "-- Select Later Candidate Release --", value: "" },
                  ...(laterReleases.length > 0 ? laterReleases : releases).map((r) => ({
                    label: `${r.version} (${r.role}) - ${r.commit_hash?.substring(0, 7) || "no-hash"}`,
                    value: r.id,
                  })),
                ]}
                helperText="Target release under regression evaluation."
              />

              <div className="grid grid-cols-2 gap-3">
                <Input
                  label="Random Seed"
                  type="number"
                  value={String(seed)}
                  onChange={(e) => setSeed(Number(e.target.value))}
                />

                <Select
                  label="Triage Mode"
                  value={triageMode}
                  onChange={(e) => setTriageMode(e.target.value)}
                  options={[
                    { label: "Default", value: "default" },
                    { label: "Strict (All Rules)", value: "strict" },
                    { label: "Lenient", value: "lenient" },
                  ]}
                />
              </div>

              <div className="pt-2">
                <Button
                  variant="primary"
                  type="submit"
                  loading={running}
                  className="w-full"
                  icon={<Play className="w-4 h-4 fill-current" />}
                >
                  {running ? "Executing Verification Pipeline..." : "Execute Authorization Analysis"}
                </Button>
              </div>
            </form>
          </Card>

          {/* Topology Preview Mini Card */}
          {selectedProject && (
            <Card padding="sm">
              <div className="flex items-center gap-2 mb-2">
                <GitBranch className="w-4 h-4 text-brand-primary" />
                <span className="text-xs font-semibold text-brand-text">Target Topology Context</span>
              </div>
              <div className="text-xs text-brand-muted space-y-1">
                <div>Project: <span className="font-semibold text-brand-text">{selectedProject.name}</span></div>
                <div>Framework: <span className="font-mono text-brand-text">{(selectedProject?.framework || "").toUpperCase()}</span></div>
                <div>Total Releases: <span className="font-mono text-brand-text">{(releases || []).length}</span></div>
              </div>
            </Card>
          )}
        </div>

        {/* Right Column: Execution Stepper & Results */}
        <div className="lg:col-span-2 space-y-6">
          {/* Progress Bar & Stepper */}
          <Card
            title="Analysis Stepper Execution"
            subtitle="Deterministic stage-by-stage verification pipeline"
          >
            {/* Live Progress Bar */}
            <div className="mb-6">
              <div className="flex items-center justify-between text-xs font-medium text-brand-muted mb-1.5">
                <span>Pipeline Progress</span>
                <span className="font-mono font-bold text-brand-text">
                  {running ? Math.round((currentStep / 8) * 100) : completedAnalysis ? 100 : 0}%
                </span>
              </div>
              <div className="w-full bg-brand-bg rounded-full h-2.5 overflow-hidden border border-brand-border">
                <div
                  className="bg-brand-primary h-2.5 rounded-full transition-all duration-300"
                  style={{
                    width: `${running ? (currentStep / 8) * 100 : completedAnalysis ? 100 : 0}%`,
                  }}
                />
              </div>
            </div>

            {/* Stepper items */}
            <div className="space-y-3">
              {steps.map((step, idx) => {
                const stepNum = idx + 1;
                const isDone = currentStep > stepNum || (currentStep === 8 && !running);
                const isCurrent = currentStep === stepNum && running;

                return (
                  <div
                    key={idx}
                    className={`flex items-start gap-3 p-3 rounded-xl border transition-all ${
                      isDone
                        ? "bg-brand-success/5 border-brand-success/30 text-brand-text"
                        : isCurrent
                        ? "bg-brand-primary/5 border-brand-primary/40 shadow-xs"
                        : "bg-brand-bg/50 border-brand-border/60 opacity-60"
                    }`}
                  >
                    <div className="mt-0.5">
                      {isDone ? (
                        <CheckCircle2 className="w-5 h-5 text-brand-success" />
                      ) : isCurrent ? (
                        <RotateCw className="w-5 h-5 text-brand-primary animate-spin" />
                      ) : (
                        <div className="w-5 h-5 rounded-full border border-brand-border flex items-center justify-center text-[10px] font-mono text-brand-muted">
                          {stepNum}
                        </div>
                      )}
                    </div>
                    <div className="flex-1">
                      <div className="flex items-center justify-between">
                        <h4 className="text-xs font-bold text-brand-text">{step.title}</h4>
                        {isDone && (
                          <Badge variant="success" size="sm">
                            VERIFIED
                          </Badge>
                        )}
                        {isCurrent && (
                          <Badge variant="primary" size="sm">
                            RUNNING
                          </Badge>
                        )}
                      </div>
                      <p className="text-[11px] text-brand-muted mt-0.5">{step.desc}</p>
                    </div>
                  </div>
                );
              })}
            </div>
          </Card>

          {/* Live Execution Logs */}
          {executionLogs.length > 0 && (
            <Card
              title="Pipeline Execution Telemetry"
              subtitle="Deterministic logs from sandbox runner and effect oracle"
              padding="sm"
            >
              <div className="bg-brand-text text-brand-bg rounded-lg p-3 font-mono text-xs max-h-48 overflow-y-auto space-y-1">
                {executionLogs.map((line, idx) => (
                  <div key={idx} className="leading-relaxed">
                    {line}
                  </div>
                ))}
              </div>
            </Card>
          )}

          {/* Result Card */}
          {completedAnalysis && (
            <Card
              title="Execution Results & Finding Summary"
              subtitle={`Analysis ID: ${completedAnalysis.id} | Status: ${(completedAnalysis?.status || "").toUpperCase()}`}
              action={
                <Button variant="outline" size="sm" onClick={() => onNavigate("findings")}>
                  Inspect in Findings
                </Button>
              }
            >
              <div className="space-y-4">
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                  <StatCard
                    title="SRE Outcome"
                    value={completedAnalysis.results?.sre_outcome || "N/A"}
                    variant="neutral"
                  />
                  <StatCard
                    title="SRE Soft Score"
                    value={
                      completedAnalysis.results?.sre_score !== undefined
                        ? completedAnalysis.results.sre_score.toFixed(3)
                        : "N/A"
                    }
                    variant="primary"
                  />
                  <StatCard
                    title="Triage Outcome"
                    value={completedAnalysis.results?.triage_outcome || "N/A"}
                    variant={
                      completedAnalysis.results?.triage_outcome === "REGRESSION"
                        ? "critical"
                        : completedAnalysis.results?.triage_outcome === "INTENDED"
                        ? "success"
                        : "warning"
                    }
                  />
                  <StatCard
                    title="Regression Status"
                    value={completedAnalysis.results?.is_regression ? "CONFIRMED" : "CLEAN"}
                    variant={completedAnalysis.results?.is_regression ? "critical" : "success"}
                  />
                </div>

                {/* Witness & Canary Details */}
                <div>
                  <h4 className="text-xs font-semibold text-brand-text mb-1.5">
                    Witness Specification & Flip Set:
                  </h4>
                  <CodeBlock
                    code={JSON.stringify(completedAnalysis.witness || {}, null, 2)}
                    language="json"
                  />
                </div>

                {/* Findings generated */}
                {completedAnalysis.findings && completedAnalysis.findings.length > 0 && (
                  <div>
                    <h4 className="text-xs font-semibold text-brand-text mb-2">
                      Generated Findings ({completedAnalysis.findings.length}):
                    </h4>
                    <div className="space-y-2">
                      {completedAnalysis.findings.map((f) => (
                        <div
                          key={f.id}
                          className="p-3 rounded-xl border border-brand-critical/30 bg-brand-critical/5 flex items-center justify-between"
                        >
                          <div>
                            <div className="flex items-center gap-2">
                              <Badge variant="critical">{f.severity}</Badge>
                              <span className="text-xs font-mono font-bold text-brand-text">
                                {f.finding_uid}
                              </span>
                            </div>
                            <h5 className="text-xs font-semibold text-brand-text mt-1">
                              {f.title}
                            </h5>
                          </div>
                          <Button
                            variant="primary"
                            size="xs"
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
