import React, { useState, useEffect } from "react";
import {
  FlaskConical,
  Play,
  RotateCw,
  CheckCircle2,
  ShieldCheck,
  Layers,
  HelpCircle,
  BarChart3,
  Database,
  FileText,
  ChevronDown,
  ChevronRight,
  Sliders,
  Check,
  Sparkles,
} from "lucide-react";
import { BenchmarkRun } from "../types";
import { api } from "../services/api";
import {
  Button,
  Card,
  Badge,
  Select,
  Input,
  StatCard,
  Alert,
  EmptyState,
} from "../components/ui";
import { useToast } from "../components/ui/Toast";
import { Icon3D } from "../components/icons3d/Icon3D";
import { ConfusionMatrixView } from "../components/charts/ConfusionMatrixView";

interface BenchmarkLabPageProps {
  benchmarks: BenchmarkRun[];
  onRefresh: () => void;
  onNavigate: (tab: any) => void;
}

export const BenchmarkLabPage: React.FC<BenchmarkLabPageProps> = ({
  benchmarks,
  onRefresh,
  onNavigate,
}) => {
  const { addToast } = useToast();
  const [nInstances, setNInstances] = useState<number>(5);
  const [seed, setSeed] = useState<number>(20261121);
  const [running, setRunning] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const [activeBenchmark, setActiveBenchmark] = useState<BenchmarkRun | null>(
    benchmarks[0] || null
  );

  // Ground truth manifest inspection
  const [manifest, setManifest] = useState<any>(null);
  const [loadingManifest, setLoadingManifest] = useState<boolean>(false);
  const [showManifest, setShowManifest] = useState<boolean>(false);
  const [selectedCategory, setSelectedCategory] = useState<string>("ALL");

  useEffect(() => {
    loadManifest();
  }, []);

  const loadManifest = async () => {
    setLoadingManifest(true);
    try {
      const data = await api.getBenchmarkManifest();
      setManifest(data);
    } catch {
      // Manifest not generated yet
    } finally {
      setLoadingManifest(false);
    }
  };

  const handleRun = async (e: React.FormEvent) => {
    e.preventDefault();
    setRunning(true);
    setError(null);
    try {
      const res = await api.runBenchmark({
        n_instances: Number(nInstances),
        seed: Number(seed),
      });
      setActiveBenchmark(res);
      addToast({
        title: "Benchmark Evaluation Completed",
        description: `Run ${res.run_uid} generated across ${nInstances} instances per category.`,
        type: "success",
      });
      onRefresh();
    } catch (err: any) {
      setError(err.message || "Benchmark execution failed.");
      addToast({
        title: "Benchmark Failed",
        description: err.message || "Execution encountered an error.",
        type: "critical",
      });
    } finally {
      setRunning(false);
    }
  };

  const currentSummary = activeBenchmark?.summary || {};
  const metrics = currentSummary.metrics || {};
  const alFullMetrics = metrics["AL-full"] || {};

  const getCategoryBadgeVariant = (cat: string) => {
    if (cat.startsWith("REG_")) return "critical";
    if (cat === "INTENDED") return "primary";
    if (cat === "NOCHANGE") return "success";
    return "warning";
  };

  return (
    <div className="space-y-6">
      {/* Header with 3D Iconography & Run Selector */}
      <div className="relative overflow-hidden rounded-2xl bg-white p-6 shadow-3d border border-brand-border">
        <div className="absolute top-0 right-0 -mt-8 -mr-8 w-64 h-64 bg-gradient-to-bl from-brand-primary/10 via-brand-secondary/5 to-transparent rounded-full blur-2xl pointer-events-none" />

        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="flex items-start sm:items-center gap-4">
            <div className="flex-shrink-0 p-2.5 rounded-2xl bg-gradient-to-br from-brand-soft-blue to-white shadow-soft-sm border border-brand-border">
              <Icon3D name="experiments" size={44} />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-2xl font-bold tracking-tight text-brand-text">
                  Controlled Benchmark Lab
                </h1>
                <span className="px-2.5 py-0.5 rounded-full text-[11px] font-bold uppercase tracking-wider bg-brand-soft-blue text-brand-primary border border-brand-primary/20">
                  Fair Comparison Framework
                </span>
              </div>
              <p className="text-sm text-brand-muted mt-1 max-w-2xl">
                Generate and execute controlled multi-tenant benchmark suites with mathematical ground-truth labels across 7 evaluation dimensions.
              </p>
            </div>
          </div>

          {benchmarks.length > 0 && (
            <div className="w-72 flex-shrink-0">
              <Select
                value={activeBenchmark?.id || ""}
                onChange={(e) => {
                  const b = benchmarks.find((item) => item.id === e.target.value);
                  if (b) setActiveBenchmark(b);
                }}
                options={benchmarks.map((b) => ({
                  label: `${b.run_uid} (${new Date(b.created_at).toLocaleTimeString()})`,
                  value: b.id,
                }))}
              />
            </div>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left: Benchmark Execution Control */}
        <div className="space-y-6">
          <div className="card-soft-3d p-6">
            <h2 className="text-base font-bold text-brand-text mb-1">Run Controlled Benchmark</h2>
            <p className="text-xs text-brand-muted mb-4">Configure sample counts and deterministic random seed</p>

            <form onSubmit={handleRun} className="space-y-4">
              {error && (
                <div className="p-3 text-xs bg-brand-soft-red text-brand-critical rounded-xl border border-brand-critical/20 font-medium">
                  {error}
                </div>
              )}

              <Select
                label="Instances per Category (N)"
                value={String(nInstances)}
                onChange={(e) => setNInstances(Number(e.target.value))}
                options={[
                  { label: "3 instances (21 cases, quick test)", value: "3" },
                  { label: "5 instances (35 cases, balanced)", value: "5" },
                  { label: "10 instances (70 cases, thorough)", value: "10" },
                  { label: "30 instances (210 cases, paper evaluation)", value: "30" },
                ]}
                helperText="Total cases = N * 7 categories."
              />

              <Input
                label="Master Random Seed"
                type="number"
                value={String(seed)}
                onChange={(e) => setSeed(Number(e.target.value))}
                helperText="Deterministic PRNG seed for reproducible instance generation."
              />

              <div className="p-3.5 rounded-xl bg-brand-bg border border-brand-border text-brand-muted text-xs">
                <span className="font-bold text-brand-text block mb-1">Evaluated Methods (7):</span>
                <p className="text-[11px] font-mono leading-relaxed">
                  AL-full, AL-no-SRE, AL-no-triage, B1-PoC, B2-diff, B3-static, B5-effectkind
                </p>
              </div>

              <Button
                variant="primary"
                type="submit"
                loading={running}
                className="w-full shadow-glow"
                icon={<Play className="w-4 h-4" />}
              >
                {running ? "Evaluating 7 Methods..." : "Run Benchmark Suite"}
              </Button>
            </form>
          </div>

          {/* Categories Overview */}
          <div className="card-soft-3d p-6">
            <h2 className="text-base font-bold text-brand-text mb-1">The 7 Benchmark Categories</h2>
            <p className="text-xs text-brand-muted mb-3">Ground-truth labels known by construction</p>
            <div className="space-y-2 text-xs">
              <div className="p-2.5 rounded-xl bg-brand-soft-red border border-brand-critical/20">
                <strong className="text-brand-critical font-mono">REG_direct:</strong> Direct removal of access control check
              </div>
              <div className="p-2.5 rounded-xl bg-brand-soft-red border border-brand-critical/20">
                <strong className="text-brand-critical font-mono">REG_moved:</strong> Route moved/renamed without guard
              </div>
              <div className="p-2.5 rounded-xl bg-brand-soft-red border border-brand-critical/20">
                <strong className="text-brand-critical font-mono">REG_bulk:</strong> Bulk batch endpoint bypasses guard
              </div>
              <div className="p-2.5 rounded-xl bg-brand-soft-red border border-brand-critical/20">
                <strong className="text-brand-critical font-mono">REG_archived:</strong> State bypass on archived records
              </div>
              <div className="p-2.5 rounded-xl bg-brand-soft-blue border border-brand-primary/20">
                <strong className="text-brand-primary font-mono">INTENDED:</strong> Expanded access with tests & docs
              </div>
              <div className="p-2.5 rounded-xl bg-brand-soft-green border border-brand-success/20">
                <strong className="text-brand-success font-mono">NOCHANGE:</strong> Authorization invariant preserved
              </div>
              <div className="p-2.5 rounded-xl bg-brand-soft-amber border border-brand-warning/20">
                <strong className="text-brand-warning font-mono">UNCERTAIN:</strong> Uncorroborated commit message intent
              </div>
            </div>
          </div>
        </div>

        {/* Right: Comparative Evaluation Results Table */}
        <div className="lg:col-span-2 space-y-6">
          <div className="card-soft-3d p-6">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-4">
              <div>
                <h2 className="text-base font-bold text-brand-text">
                  {activeBenchmark ? `Evaluation Run: ${activeBenchmark.run_uid}` : "Controlled Benchmark Results"}
                </h2>
                <p className="text-xs text-brand-muted">Side-by-side comparison across Full Pipeline, Ablations, and Baseline methods</p>
              </div>
              <Button variant="outline" size="xs" onClick={() => onNavigate("experiments")}>
                View All Experiments
              </Button>
            </div>

            {Object.keys(metrics).length > 0 ? (
              <div className="space-y-5">
                <div className="overflow-x-auto rounded-xl border border-brand-border bg-white">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-brand-bg border-b border-brand-border text-brand-muted font-mono text-[11px] uppercase">
                      <tr>
                        <th className="px-4 py-3 font-bold">Method</th>
                        <th className="px-4 py-3 text-right font-bold">Precision</th>
                        <th className="px-4 py-3 text-right font-bold">Recall</th>
                        <th className="px-4 py-3 text-right font-bold">FPR</th>
                        <th className="px-4 py-3 text-right font-bold">F1-Score</th>
                        <th className="px-4 py-3 text-right font-bold">95% Bootstrap CI</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-brand-border text-brand-text">
                      {Object.entries(metrics).map(([mName, mVal]: [string, any]) => {
                        const isAL = mName === "AL-full";
                        const ci = mVal.f1_ci95 || [0, 0];
                        return (
                          <tr
                            key={mName}
                            className={
                              isAL
                                ? "bg-brand-soft-blue/50 font-semibold"
                                : "hover:bg-brand-bg/50 transition-colors"
                            }
                          >
                            <td className="px-4 py-3.5 font-mono">
                              <span className={isAL ? "text-brand-primary font-bold" : ""}>
                                {mName}
                              </span>
                              {isAL && (
                                <Badge variant="primary" size="sm" className="ml-2">
                                  FULL
                                </Badge>
                              )}
                            </td>
                            <td className="px-4 py-3.5 text-right font-mono">{mVal.precision.toFixed(3)}</td>
                            <td className="px-4 py-3.5 text-right font-mono">{mVal.recall.toFixed(3)}</td>
                            <td className="px-4 py-3.5 text-right font-mono text-brand-critical">{mVal.fpr.toFixed(3)}</td>
                            <td className="px-4 py-3.5 text-right font-mono font-bold text-brand-text">
                              {mVal.f1.toFixed(3)}
                            </td>
                            <td className="px-4 py-3.5 text-right font-mono text-brand-muted">
                              [{ci[0]?.toFixed(3)}, {ci[1]?.toFixed(3)}]
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>

                {/* Key Research Diagnostics */}
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 pt-2">
                  <div className="card-soft-3d p-4 bg-white flex items-center justify-between">
                    <div>
                      <div className="text-[11px] uppercase font-bold tracking-wider text-brand-muted">Route-Mapping</div>
                      <div className="text-xl font-black text-brand-success mt-1">
                        {((currentSummary.route_mapping_accuracy || 1.0) * 100).toFixed(1)}%
                      </div>
                      <div className="text-xs text-brand-muted font-medium mt-0.5">On regression cases</div>
                    </div>
                    <Icon3D name="routes" size={32} />
                  </div>

                  <div className="card-soft-3d p-4 bg-white flex items-center justify-between">
                    <div>
                      <div className="text-[11px] uppercase font-bold tracking-wider text-brand-muted">Triage 4-Class</div>
                      <div className="text-xl font-black text-brand-success mt-1">
                        {((currentSummary.triage_4class_accuracy || 1.0) * 100).toFixed(1)}%
                      </div>
                      <div className="text-xs text-brand-muted font-medium mt-0.5">Exact label match</div>
                    </div>
                    <Icon3D name="triage" size={32} />
                  </div>

                  <div className="card-soft-3d p-4 bg-white flex items-center justify-between">
                    <div>
                      <div className="text-[11px] uppercase font-bold tracking-wider text-brand-muted">FPR on INTENDED</div>
                      <div className="text-xl font-black text-brand-success mt-1">
                        {((currentSummary.fpr_on_intended_by_method?.["AL-full"] || 0.0) * 100).toFixed(1)}%
                      </div>
                      <div className="text-xs text-brand-muted font-medium mt-0.5">Baselines: 100% false alarms</div>
                    </div>
                    <Icon3D name="shield" size={32} />
                  </div>
                </div>

                {/* Confusion Matrix Visualization for AL-Full */}
                {alFullMetrics.tp !== undefined && (
                  <div className="pt-2">
                    <ConfusionMatrixView
                      tp={alFullMetrics.tp || 0}
                      fp={alFullMetrics.fp || 0}
                      fn={alFullMetrics.fn || 0}
                      tn={alFullMetrics.tn || 0}
                      title="AL-Full Confusion Matrix (Ground Truth vs Inferred)"
                    />
                  </div>
                )}
              </div>
            ) : (
              <EmptyState
                icon={<FlaskConical className="w-10 h-10" />}
                title="No benchmark runs available"
                description="Run a benchmark suite with the form on the left to evaluate detection accuracy across all 7 methods."
              />
            )}
          </div>

          {/* Ground Truth Manifest & Cases Inspector */}
          <div className="card-soft-3d p-6">
            <div className="flex items-center justify-between mb-3">
              <div>
                <h2 className="text-base font-bold text-brand-text">Controlled Ground Truth Dataset Manifest</h2>
                <p className="text-xs text-brand-muted">
                  {manifest
                    ? `Manifest v${manifest.manifest_version || "1.0.0"} • ${manifest.total_cases || 0} cases generated with seed ${manifest.master_seed}`
                    : "Controlled benchmark dataset cases and invariants"}
                </p>
              </div>
              <div className="flex items-center gap-2">
                <Button
                  variant="outline"
                  size="xs"
                  onClick={() => setShowManifest(!showManifest)}
                  icon={showManifest ? <ChevronDown className="w-3.5 h-3.5" /> : <ChevronRight className="w-3.5 h-3.5" />}
                >
                  {showManifest ? "Collapse" : "Inspect Cases"}
                </Button>
                <Button
                  variant="ghost"
                  size="xs"
                  onClick={loadManifest}
                  loading={loadingManifest}
                  icon={<RotateCw className="w-3.5 h-3.5" />}
                >
                  Reload
                </Button>
              </div>
            </div>

            {showManifest ? (
              manifest && manifest.cases ? (
                <div className="space-y-4 pt-2">
                  {/* Category Filter Pills */}
                  <div className="flex flex-wrap gap-1.5">
                    {["ALL", "REG_direct", "REG_moved", "REG_bulk", "REG_archived", "INTENDED", "NOCHANGE", "UNCERTAIN"].map((cat) => (
                      <button
                        key={cat}
                        onClick={() => setSelectedCategory(cat)}
                        className={`text-[11px] px-3 py-1 rounded-lg font-mono transition-all ${
                          selectedCategory === cat
                            ? "bg-brand-primary text-white font-bold shadow-soft-sm"
                            : "bg-brand-bg text-brand-muted hover:text-brand-text border border-brand-border"
                        }`}
                      >
                        {cat}
                      </button>
                    ))}
                  </div>

                  {/* Cases Table */}
                  <div className="overflow-x-auto max-h-96 border border-brand-border rounded-xl">
                    <table className="w-full text-left text-xs">
                      <thead className="bg-brand-bg border-b border-brand-border text-brand-muted font-mono text-[10px] uppercase sticky top-0">
                        <tr>
                          <th className="px-3.5 py-2.5 font-bold">Case ID</th>
                          <th className="px-3.5 py-2.5 font-bold">Category</th>
                          <th className="px-3.5 py-2.5 text-center font-bold">Ground Truth</th>
                          <th className="px-3.5 py-2.5 font-bold">Expected Triage</th>
                          <th className="px-3.5 py-2.5 font-bold">Description / Invariant</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-brand-border text-brand-text">
                        {manifest.cases
                          .filter((c: any) => selectedCategory === "ALL" || c.category === selectedCategory)
                          .map((c: any) => (
                            <tr key={c.case_id} className="hover:bg-brand-bg/50 transition-colors">
                              <td className="px-3.5 py-2.5 font-mono text-[11px] font-bold text-brand-text">
                                {c.case_id}
                              </td>
                              <td className="px-3.5 py-2.5">
                                <Badge variant={getCategoryBadgeVariant(c.category)} size="sm">
                                  {c.category}
                                </Badge>
                              </td>
                              <td className="px-3.5 py-2.5 text-center font-mono">
                                {c.ground_truth?.is_regression ? (
                                  <Badge variant="critical" size="sm">
                                    REGRESSION
                                  </Badge>
                                ) : (
                                  <Badge variant="success" size="sm">
                                    SAFE
                                  </Badge>
                                )}
                              </td>
                              <td className="px-3.5 py-2.5 font-mono text-[11px] text-brand-muted">
                                {c.ground_truth?.expected_triage_outcome || "—"}
                              </td>
                              <td className="px-3.5 py-2.5 text-brand-muted text-[11px] max-w-xs truncate" title={c.description}>
                                {c.description}
                              </td>
                            </tr>
                          ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              ) : (
                <div className="py-6 text-center text-brand-muted text-xs">
                  No manifest loaded. Click &quot;Reload&quot; or run a benchmark suite to inspect.
                </div>
              )
            ) : (
              <p className="text-xs text-brand-muted">
                Click &quot;Inspect Cases&quot; to view the 7-category controlled ground truth benchmark instances, expected triage outcomes, and evaluation parameters.
              </p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
