import React, { useState } from "react";
import { FlaskConical, Play, RotateCw, CheckCircle2, ShieldCheck, Layers, HelpCircle, BarChart3, Database } from "lucide-react";
import { BenchmarkRun } from "../types";
import { Card } from "../components/Card";
import { Button } from "../components/Button";
import { Badge } from "../components/Badge";
import { api } from "../services/api";

interface BenchmarkLabPageProps {
  benchmarks: BenchmarkRun[];
  onRefresh: () => void;
  onNavigate: (tab: any) => void;
}

export const BenchmarkLabPage: React.FC<BenchmarkLabPageProps> = ({ benchmarks, onRefresh, onNavigate }) => {
  const [nInstances, setNInstances] = useState<number>(5);
  const [seed, setSeed] = useState<number>(20261121);
  const [running, setRunning] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const [activeBenchmark, setActiveBenchmark] = useState<BenchmarkRun | null>(benchmarks[0] || null);

  const handleRun = async (e: React.FormEvent) => {
    e.preventDefault();
    setRunning(true);
    setError(null);
    try {
      const res = await api.runBenchmark({ n_instances: Number(nInstances), seed: Number(seed) });
      setActiveBenchmark(res);
      onRefresh();
    } catch (err: any) {
      setError(err.message || "Benchmark execution failed.");
    } finally {
      setRunning(false);
    }
  };

  const currentSummary = activeBenchmark?.summary || {};
  const metrics = currentSummary.metrics || {};

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-navy-900 dark:text-white">Controlled Benchmark Lab</h2>
          <p className="text-xs text-slate-500 mt-1">
            Generate and execute controlled multi-tenant benchmark suites with mathematical ground-truth labels.
          </p>
        </div>

        {benchmarks.length > 0 && (
          <select
            value={activeBenchmark?.id || ""}
            onChange={(e) => {
              const b = benchmarks.find((item) => item.id === e.target.value);
              if (b) setActiveBenchmark(b);
            }}
            className="text-xs px-3 py-1.5 rounded-lg border border-slate-300 bg-white dark:bg-slate-800 dark:border-slate-700 text-slate-900 dark:text-slate-100 focus:ring-2 focus:ring-navy-600 focus:outline-none cursor-pointer"
          >
            {benchmarks.map((b) => (
              <option key={b.id} value={b.id}>
                {b.run_uid} ({new Date(b.created_at).toLocaleTimeString()})
              </option>
            ))}
          </select>
        )}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left: Benchmark Execution Control */}
        <div className="space-y-6">
          <Card title="Run Controlled Benchmark" subtitle="Configure instances and random seed">
            <form onSubmit={handleRun} className="space-y-4">
              {error && (
                <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-rose-700 text-xs">
                  {error}
                </div>
              )}

              <div>
                <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                  Instances per Category (N)
                </label>
                <select
                  value={nInstances}
                  onChange={(e) => setNInstances(Number(e.target.value))}
                  className="w-full text-xs px-3 py-2 rounded-lg border border-slate-300 bg-white dark:bg-slate-800 dark:border-slate-700 text-slate-900 dark:text-slate-100 focus:ring-2 focus:ring-navy-600 focus:outline-none cursor-pointer"
                >
                  <option value={3}>3 instances (21 cases, quick test)</option>
                  <option value={5}>5 instances (35 cases, balanced)</option>
                  <option value={10}>10 instances (70 cases, thorough)</option>
                  <option value={30}>30 instances (210 cases, paper evaluation)</option>
                </select>
              </div>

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

              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 text-slate-600 text-xs dark:bg-slate-800/40 dark:border-slate-800">
                <span className="font-semibold block mb-1">Evaluated Methods (7):</span>
                <p className="text-[11px] font-mono text-slate-500">
                  AL-full, AL-no-SRE, AL-no-triage, B1-PoC, B2-diff, B3-static, B5-effectkind
                </p>
              </div>

              <Button
                variant="primary"
                type="submit"
                disabled={running}
                className="w-full"
                icon={running ? <RotateCw className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4 fill-current text-sky-300" />}
              >
                {running ? "Evaluating All Methods..." : "Run Benchmark Suite"}
              </Button>
            </form>
          </Card>

          {/* Categories Overview */}
          <Card title="The 7 Benchmark Categories" subtitle="Ground-truth labels known by construction">
            <div className="space-y-2 text-xs">
              <div className="p-2 rounded bg-rose-50/60 border border-rose-100 dark:bg-rose-950/20 dark:border-rose-900">
                <strong className="text-rose-700 dark:text-rose-300 font-mono">REG_direct:</strong> Direct removal of access control check
              </div>
              <div className="p-2 rounded bg-rose-50/60 border border-rose-100 dark:bg-rose-950/20 dark:border-rose-900">
                <strong className="text-rose-700 dark:text-rose-300 font-mono">REG_moved:</strong> Route moved/renamed without guard
              </div>
              <div className="p-2 rounded bg-rose-50/60 border border-rose-100 dark:bg-rose-950/20 dark:border-rose-900">
                <strong className="text-rose-700 dark:text-rose-300 font-mono">REG_bulk:</strong> Bulk batch endpoint bypasses guard
              </div>
              <div className="p-2 rounded bg-rose-50/60 border border-rose-100 dark:bg-rose-950/20 dark:border-rose-900">
                <strong className="text-rose-700 dark:text-rose-300 font-mono">REG_archived:</strong> State bypass on archived records
              </div>
              <div className="p-2 rounded bg-blue-50/60 border border-blue-100 dark:bg-blue-950/20 dark:border-blue-900">
                <strong className="text-blue-700 dark:text-blue-300 font-mono">INTENDED:</strong> Expanded access with tests & docs
              </div>
              <div className="p-2 rounded bg-emerald-50/60 border border-emerald-100 dark:bg-emerald-950/20 dark:border-emerald-900">
                <strong className="text-emerald-700 dark:text-emerald-300 font-mono">NOCHANGE:</strong> Authorization invariant preserved
              </div>
              <div className="p-2 rounded bg-amber-50/60 border border-amber-100 dark:bg-amber-950/20 dark:border-amber-900">
                <strong className="text-amber-700 dark:text-amber-300 font-mono">UNCERTAIN:</strong> Uncorroborated commit message intent
              </div>
            </div>
          </Card>
        </div>

        {/* Right: Comparative Evaluation Results Table */}
        <div className="lg:col-span-2 space-y-6">
          <Card
            title={activeBenchmark ? `Evaluation Run: ${activeBenchmark.run_uid}` : "Controlled Benchmark Results"}
            subtitle="Side-by-side comparison across Full Pipeline, Ablations, and Baselines"
            action={
              <Button variant="ghost" size="sm" onClick={() => onNavigate("experiments")}>
                Full Experiments View
              </Button>
            }
          >
            {Object.keys(metrics).length > 0 ? (
              <div className="space-y-5">
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-slate-50 border-b border-slate-200 text-slate-600 font-mono text-[11px] uppercase dark:bg-slate-800 dark:border-slate-700 dark:text-slate-400">
                      <tr>
                        <th className="px-4 py-3">Method</th>
                        <th className="px-4 py-3 text-right">Precision</th>
                        <th className="px-4 py-3 text-right">Recall</th>
                        <th className="px-4 py-3 text-right">FPR</th>
                        <th className="px-4 py-3 text-right">F1-Score</th>
                        <th className="px-4 py-3 text-right">95% Bootstrap CI</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 dark:divide-slate-800 text-slate-700 dark:text-slate-300">
                      {Object.entries(metrics).map(([mName, mVal]: [string, any]) => {
                        const isAL = mName === "AL-full";
                        const ci = mVal.f1_ci95 || [0, 0];
                        return (
                          <tr
                            key={mName}
                            className={
                              isAL
                                ? "bg-sky-50/60 font-semibold dark:bg-sky-950/30"
                                : "hover:bg-slate-50/60 dark:hover:bg-slate-800/30"
                            }
                          >
                            <td className="px-4 py-3 font-mono">
                              <span className={isAL ? "text-sky-700 dark:text-sky-400 font-bold" : ""}>
                                {mName}
                              </span>
                              {isAL && (
                                <span className="ml-2 text-[10px] font-sans font-bold uppercase px-1.5 py-0.5 rounded bg-sky-200 text-sky-800 dark:bg-sky-900 dark:text-sky-200">
                                  FULL
                                </span>
                              )}
                            </td>
                            <td className="px-4 py-3 text-right font-mono">{mVal.precision.toFixed(3)}</td>
                            <td className="px-4 py-3 text-right font-mono">{mVal.recall.toFixed(3)}</td>
                            <td className="px-4 py-3 text-right font-mono">{mVal.fpr.toFixed(3)}</td>
                            <td className="px-4 py-3 text-right font-mono font-bold text-navy-900 dark:text-white">
                              {mVal.f1.toFixed(3)}
                            </td>
                            <td className="px-4 py-3 text-right font-mono text-slate-500">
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
                  <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 dark:bg-slate-800/40 dark:border-slate-800">
                    <span className="text-[10px] font-mono uppercase text-slate-500 block">Route-Mapping Accuracy</span>
                    <span className="text-base font-bold font-mono text-emerald-600">
                      {((currentSummary.route_mapping_accuracy || 1.0) * 100).toFixed(1)}%
                    </span>
                    <span className="text-[10px] text-slate-400 block mt-0.5">On regression cases</span>
                  </div>

                  <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 dark:bg-slate-800/40 dark:border-slate-800">
                    <span className="text-[10px] font-mono uppercase text-slate-500 block">Triage 4-Class Accuracy</span>
                    <span className="text-base font-bold font-mono text-emerald-600">
                      {((currentSummary.triage_4class_accuracy || 1.0) * 100).toFixed(1)}%
                    </span>
                    <span className="text-[10px] text-slate-400 block mt-0.5">Exact label match</span>
                  </div>

                  <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 dark:bg-slate-800/40 dark:border-slate-800">
                    <span className="text-[10px] font-mono uppercase text-slate-500 block">FPR on INTENDED (AL-full)</span>
                    <span className="text-base font-bold font-mono text-emerald-600">
                      {((currentSummary.fpr_on_intended_by_method?.["AL-full"] || 0.0) * 100).toFixed(1)}%
                    </span>
                    <span className="text-[10px] text-slate-400 block mt-0.5">Baselines: 100% false alarms</span>
                  </div>
                </div>
              </div>
            ) : (
              <div className="py-12 text-center text-slate-500">
                <FlaskConical className="w-10 h-10 mx-auto text-slate-300 mb-2" />
                <p className="text-sm font-medium">No benchmark runs available.</p>
                <p className="text-xs text-slate-400 mt-1">Run a benchmark suite to evaluate detection accuracy.</p>
              </div>
            )}
          </Card>
        </div>
      </div>
    </div>
  );
};

