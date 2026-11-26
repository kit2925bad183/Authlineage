import React from "react";
import {
  Shield,
  ArrowRight,
  GitBranch,
  Search,
  Layers,
  Database,
  CheckCircle2,
  AlertTriangle,
  FileText,
  Lock,
  Terminal,
  Activity,
  ExternalLink,
  ChevronRight,
  Play,
  Key,
  Award,
} from "lucide-react";
import { BrandLogo } from "../components/ui/BrandLogo";
import { Button, Card, Badge } from "../components/ui";

interface LandingPageProps {
  onGetStarted: () => void;
  onExploreDemo: (role?: "admin" | "user") => void;
}

export const LandingPage: React.FC<LandingPageProps> = ({
  onGetStarted,
  onExploreDemo,
}) => {
  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 font-sans selection:bg-indigo-500 selection:text-white">
      {/* Top Navigation Bar */}
      <header className="sticky top-0 z-40 bg-white/80 backdrop-blur-md border-b border-slate-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <BrandLogo size="md" variant="full" />

          <nav className="hidden md:flex items-center gap-8 text-sm font-medium text-slate-600">
            <a href="#problem" className="hover:text-slate-900 transition-colors">
              The Challenge
            </a>
            <a href="#architecture" className="hover:text-slate-900 transition-colors">
              Research Architecture
            </a>
            <a href="#workflow" className="hover:text-slate-900 transition-colors">
              Workflow
            </a>
            <a href="#benchmark" className="hover:text-slate-900 transition-colors">
              Empirical Results
            </a>
          </nav>

          <div className="flex items-center gap-3">
            <Button
              variant="outline"
              size="sm"
              onClick={() => onExploreDemo("admin")}
              className="hidden sm:inline-flex border-slate-300 text-slate-700 hover:bg-slate-100"
            >
              Demo Access
            </Button>
            <Button
              variant="primary"
              size="sm"
              onClick={onGetStarted}
              className="bg-indigo-600 hover:bg-indigo-700 text-white shadow-sm"
            >
              <span>Sign In</span>
              <ArrowRight className="w-4 h-4 ml-1.5" />
            </Button>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative overflow-hidden pt-12 pb-20 lg:pt-20 lg:pb-28 bg-gradient-to-b from-white via-slate-50 to-slate-100 border-b border-slate-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 relative z-10">
          <div className="text-center max-w-3xl mx-auto space-y-6">
            <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-indigo-50 border border-indigo-200 text-indigo-700 text-xs font-semibold tracking-wide">
              <Award className="w-4 h-4 text-indigo-600" />
              <span>Phase 18 Verified Release Candidate • v1.0.0-rc1</span>
            </div>

            <h1 className="text-4xl sm:text-5xl lg:text-6xl font-black text-slate-900 tracking-tight leading-tight">
              Understand Authorization. <br className="hidden sm:block" />
              <span className="text-transparent bg-clip-text bg-gradient-to-r from-indigo-600 via-blue-600 to-emerald-600">
                Trace Evidence. Validate Security.
              </span>
            </h1>

            <p className="text-base sm:text-lg text-slate-600 leading-relaxed font-normal">
              AuthLineage is an evidence-based security research and authorization intelligence platform.
              Systematically detect, verify, and localize <strong>broken access control (BAC) regressions</strong> introduced
              across software releases without alert fatigue from intentional policy changes.
            </p>

            {/* CTAs */}
            <div className="flex flex-col sm:flex-row items-center justify-center gap-4 pt-4">
              <Button
                size="lg"
                onClick={onGetStarted}
                className="w-full sm:w-auto px-8 py-3 bg-indigo-600 hover:bg-indigo-700 text-white font-bold text-sm shadow-md hover:shadow-lg transition-all"
              >
                <span>Get Started</span>
                <ArrowRight className="w-4 h-4 ml-2" />
              </Button>
              <Button
                variant="outline"
                size="lg"
                onClick={() => onExploreDemo("admin")}
                className="w-full sm:w-auto px-8 py-3 border-slate-300 text-slate-700 hover:bg-white font-bold text-sm bg-white shadow-xs"
              >
                <Play className="w-4 h-4 mr-2 text-indigo-600 fill-indigo-600" />
                <span>Explore Live Demo (Admin)</span>
              </Button>
              <Button
                variant="outline"
                size="lg"
                onClick={() => onExploreDemo("user")}
                className="w-full sm:w-auto px-6 py-3 border-slate-300 text-slate-600 hover:bg-white font-medium text-sm bg-white shadow-xs"
              >
                <span>User Role</span>
              </Button>
            </div>

            <div className="flex items-center justify-center gap-6 pt-4 text-xs font-medium text-slate-500">
              <span className="flex items-center gap-1.5">
                <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                Zero Fabricated Findings
              </span>
              <span className="flex items-center gap-1.5">
                <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                Deterministic Seed Lock
              </span>
              <span className="flex items-center gap-1.5">
                <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                Apache 2.0 Open Source
              </span>
            </div>
          </div>

          {/* Interactive UI Preview Showcase Card */}
          <div className="mt-14 max-w-5xl mx-auto rounded-2xl overflow-hidden border border-slate-200/80 shadow-2xl bg-white">
            <div className="bg-slate-900 px-4 py-3 border-b border-slate-800 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <span className="w-3 h-3 rounded-full bg-rose-500 inline-block" />
                <span className="w-3 h-3 rounded-full bg-amber-500 inline-block" />
                <span className="w-3 h-3 rounded-full bg-emerald-500 inline-block" />
                <span className="text-xs text-slate-400 font-mono ml-2">auth-lineage-intelligence-preview</span>
              </div>
              <Badge variant="outline" className="text-xs text-indigo-300 border-indigo-700/50 bg-indigo-950/50 font-mono">
                LIVE ORACLE RUNTIME
              </Badge>
            </div>

            <div className="p-6 md:p-8 bg-gradient-to-br from-slate-900 to-slate-950 text-white">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
                <div className="bg-slate-800/60 p-4 rounded-xl border border-slate-700">
                  <div className="text-xs text-slate-400 font-medium uppercase tracking-wider">Detection Metric</div>
                  <div className="text-2xl font-black text-emerald-400 mt-1">F1 = 1.000</div>
                  <div className="text-xs text-slate-400 mt-1">210 controlled benchmark cases</div>
                </div>
                <div className="bg-slate-800/60 p-4 rounded-xl border border-slate-700">
                  <div className="text-xs text-slate-400 font-medium uppercase tracking-wider">Semantic Route Matching</div>
                  <div className="text-2xl font-black text-white mt-1">100.0% Accuracy</div>
                  <div className="text-xs text-slate-400 mt-1">Refactored & bulk route alignment</div>
                </div>
                <div className="bg-slate-800/60 p-4 rounded-xl border border-slate-700">
                  <div className="text-xs text-slate-400 font-medium uppercase tracking-wider">Statistical Significance</div>
                  <div className="text-2xl font-black text-indigo-300 mt-1">p = 9.999e-6</div>
                  <div className="text-xs text-slate-400 mt-1">Clustered Monte Carlo sign-flip test</div>
                </div>
              </div>

              {/* Sample Evidence Trace */}
              <div className="bg-black/50 rounded-xl p-4 border border-slate-800 font-mono text-xs space-y-2">
                <div className="flex items-center justify-between text-slate-400 pb-2 border-b border-slate-800">
                  <span>DISCOVERED REGRESSION: REF-VAULT-001</span>
                  <span className="text-rose-400 font-bold">ACCIDENTAL_REGRESSION</span>
                </div>
                <div className="text-slate-300">
                  <span className="text-indigo-400">R1 (v1.0.0):</span> DELETE /api/v1/documents/doc-a1 (Principal: viewer) -&gt; <span className="text-rose-400 font-bold">403 FORBIDDEN</span> [Rows Deleted: 0]
                </div>
                <div className="text-slate-300">
                  <span className="text-indigo-400">R2 (v1.0.1):</span> DELETE /api/v2/docs/doc-a1 (Principal: viewer) -&gt; <span className="text-emerald-400 font-bold">200 OK</span> [<span className="text-rose-400 font-bold">Rows Mutated: -1 in 'documents' table</span>]
                </div>
                <div className="text-emerald-400 pt-1">
                  ✓ Verified via Database State Delta Oracle: Unintended Privilege Escalation Confirmed.
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Problem Formulation Section */}
      <section id="problem" className="py-16 md:py-24 bg-white border-b border-slate-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-3xl mx-auto mb-16 space-y-4">
            <span className="text-xs font-bold uppercase tracking-wider text-indigo-600 bg-indigo-50 px-3 py-1 rounded-full border border-indigo-200">
              The Security Challenge
            </span>
            <h2 className="text-3xl font-black text-slate-900 tracking-tight">
              Why Authorization Regressions Break Traditional Testing
            </h2>
            <p className="text-slate-600 text-sm sm:text-base leading-relaxed">
              Broken Access Control (BAC) remains the #1 category in the OWASP Top 10. When web applications evolve, authorization boundaries silently decay.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            <Card className="p-6 bg-slate-50 border-slate-200 hover:border-slate-300 transition-all">
              <div className="w-10 h-10 rounded-lg bg-rose-100 text-rose-600 flex items-center justify-center mb-4">
                <GitBranch className="w-5 h-5" />
              </div>
              <h3 className="text-base font-bold text-slate-900 mb-2">Syntactic Route Refactoring</h3>
              <p className="text-xs text-slate-600 leading-relaxed">
                When endpoints are renamed or moved (e.g. from <code className="bg-slate-200 px-1 py-0.5 rounded">/doc/:id</code> to <code className="bg-slate-200 px-1 py-0.5 rounded">/v2/bulk/docs</code>), naive proof-of-concept replays fail with 404s, missing 50% of real authorization regressions.
              </p>
            </Card>

            <Card className="p-6 bg-slate-50 border-slate-200 hover:border-slate-300 transition-all">
              <div className="w-10 h-10 rounded-lg bg-amber-100 text-amber-600 flex items-center justify-center mb-4">
                <AlertTriangle className="w-5 h-5" />
              </div>
              <h3 className="text-base font-bold text-slate-900 mb-2">Intentional Policy Drift</h3>
              <p className="text-xs text-slate-600 leading-relaxed">
                Developers deliberately make endpoints public or alter permission matrices. Unstructured differential testing triggers overwhelming false alarms (66.7% FPR) on intentional changes, burying genuine flaws.
              </p>
            </Card>

            <Card className="p-6 bg-slate-50 border-slate-200 hover:border-slate-300 transition-all">
              <div className="w-10 h-10 rounded-lg bg-indigo-100 text-indigo-600 flex items-center justify-center mb-4">
                <Database className="w-5 h-5" />
              </div>
              <h3 className="text-base font-bold text-slate-900 mb-2">Silent State Mutations</h3>
              <p className="text-xs text-slate-600 leading-relaxed">
                HTTP status codes alone do not prove access control safety. In our real-world evaluations, endpoints returned identical 200 OK codes while secretly deleting database records belonging to cross-tenant accounts.
              </p>
            </Card>
          </div>
        </div>
      </section>

      {/* Research Innovations Section */}
      <section id="architecture" className="py-16 md:py-24 bg-slate-50 border-b border-slate-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-3xl mx-auto mb-16 space-y-4">
            <span className="text-xs font-bold uppercase tracking-wider text-emerald-700 bg-emerald-50 px-3 py-1 rounded-full border border-emerald-200">
              Core Technical Contributions
            </span>
            <h2 className="text-3xl font-black text-slate-900 tracking-tight">
              The AuthLineage Research Architecture
            </h2>
            <p className="text-slate-600 text-sm sm:text-base leading-relaxed">
              Three interconnected formal mechanisms establish deterministic, verifiable proofs of authorization evolution.
            </p>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
            <div className="bg-white p-8 rounded-2xl border border-slate-200 shadow-sm space-y-4">
              <div className="w-12 h-12 rounded-xl bg-indigo-50 text-indigo-600 flex items-center justify-center font-bold text-lg">
                SRE
              </div>
              <h3 className="text-lg font-bold text-slate-900">Semantic Route Equivalence</h3>
              <p className="text-xs text-slate-600 leading-relaxed">
                Decouples route alignment from attack success. Uses legitimate principal behaviors, schema similarities, and effect classes to map mutated URLs across releases ($e_1 \sim e_2$), achieving 100% route-mapping accuracy.
              </p>
              <div className="pt-2 text-xs font-mono text-indigo-600">
                Formula: Hard constraints (e1, e2, e5, e6) + Soft Jaccard schema score
              </div>
            </div>

            <div className="bg-white p-8 rounded-2xl border border-slate-200 shadow-sm space-y-4">
              <div className="w-12 h-12 rounded-xl bg-emerald-50 text-emerald-600 flex items-center justify-center font-bold text-lg">
                PET
              </div>
              <h3 className="text-lg font-bold text-slate-900">Policy Evolution Triage</h3>
              <p className="text-xs text-slate-600 leading-relaxed">
                A deterministic 4-class triage engine (<code className="text-indigo-600">ACCIDENTAL_REGRESSION</code>, <code className="text-indigo-600">INTENDED_CHANGE</code>, <code className="text-indigo-600">NO_RELAXATION</code>, <code className="text-indigo-600">UNCERTAIN</code>) that separates accidental privilege drops from deliberate refactorings.
              </p>
              <div className="pt-2 text-xs font-mono text-emerald-600">
                FPR on Intended Changes: 0.0% vs 66.7% in differential baselines
              </div>
            </div>

            <div className="bg-white p-8 rounded-2xl border border-slate-200 shadow-sm space-y-4">
              <div className="w-12 h-12 rounded-xl bg-blue-50 text-blue-600 flex items-center justify-center font-bold text-lg">
                CAS
              </div>
              <h3 className="text-lg font-bold text-slate-900">Dynamic Effect & CAS Store</h3>
              <p className="text-xs text-slate-600 leading-relaxed">
                Every probe observes status codes, state mutation deltas ($\Delta s$), and pre-seeded canary token leakages ($\kappa$). Every finding is linked to an immutable, content-addressed SHA-256 JSON audit record in the evidence store.
              </p>
              <div className="pt-2 text-xs font-mono text-blue-600">
                Non-repudiation: 39 cryptographically verified artifacts on disk
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 6-Step Workflow Section */}
      <section id="workflow" className="py-16 md:py-24 bg-white border-b border-slate-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-3xl mx-auto mb-16 space-y-4">
            <span className="text-xs font-bold uppercase tracking-wider text-indigo-600 bg-indigo-50 px-3 py-1 rounded-full border border-indigo-200">
              End-to-End Methodology
            </span>
            <h2 className="text-3xl font-black text-slate-900 tracking-tight">
              The Real-World Analysis Lifecycle
            </h2>
            <p className="text-slate-600 text-sm sm:text-base leading-relaxed">
              From application onboarding to developer-centric remediation reports.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {[
              {
                step: "01",
                title: "Register Application",
                desc: "Connect target repository with native framework introspection for Flask, Django, or OpenAPI definitions.",
              },
              {
                step: "02",
                title: "Ingest Release Pairs",
                desc: "Index Release R1 (baseline/fixed) and Release R2 (candidate) route inventories with normalized parameter templates.",
              },
              {
                step: "03",
                title: "Semantic Route Alignment",
                desc: "SRE engine discovers equivalent endpoint pairs across syntactic refactorings, moved paths, and batch consolidations.",
              },
              {
                step: "04",
                title: "Differential Dynamic Probing",
                desc: "Executes targeted HTTP probes across test principals (Admin, Editor, Viewer, Anon) with database snapshot resets.",
              },
              {
                step: "05",
                title: "Policy Evolution Triage",
                desc: "Classifies observations into 4 distinct buckets, eliminating false alarms on intended public API changes.",
              },
              {
                step: "06",
                title: "Audit & SARIF Remediation",
                desc: "Inspect side-by-side wire diffs, table mutations, and export standardized SARIF 2.1.0 security reports.",
              },
            ].map((s) => (
              <div key={s.step} className="p-6 rounded-xl border border-slate-200 bg-slate-50 relative">
                <span className="text-2xl font-black text-indigo-400 font-mono block mb-2">{s.step}</span>
                <h3 className="text-base font-bold text-slate-900 mb-1">{s.title}</h3>
                <p className="text-xs text-slate-600 leading-relaxed">{s.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Empirical Benchmark Results */}
      <section id="benchmark" className="py-16 md:py-24 bg-slate-900 text-white">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-3xl mx-auto mb-16 space-y-4">
            <span className="text-xs font-bold uppercase tracking-wider text-emerald-400 bg-emerald-950/60 px-3 py-1 rounded-full border border-emerald-700/50">
              Verified Experimental Findings
            </span>
            <h2 className="text-3xl font-black text-white tracking-tight">
              Rigorous Evaluation on 210 Benchmark Cases
            </h2>
            <p className="text-slate-400 text-sm sm:text-base leading-relaxed">
              AuthLineage Full evaluated against 6 baselines and ablations across 30 independent synthetic application archetypes.
            </p>
          </div>

          <div className="overflow-x-auto rounded-xl border border-slate-800 bg-slate-950">
            <table className="w-full text-left text-xs font-sans">
              <thead className="bg-slate-900 text-slate-400 uppercase text-[11px] font-semibold border-b border-slate-800">
                <tr>
                  <th className="py-3 px-4">Method Evaluated</th>
                  <th className="py-3 px-4">Accuracy</th>
                  <th className="py-3 px-4">Precision</th>
                  <th className="py-3 px-4">Recall</th>
                  <th className="py-3 px-4">F1-Score</th>
                  <th className="py-3 px-4">FPR on Intended</th>
                  <th className="py-3 px-4">Hypothesis</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800 font-mono">
                <tr className="bg-indigo-950/40 text-white font-bold">
                  <td className="py-3 px-4 text-emerald-400 font-sans">AuthLineage Full (Proposed)</td>
                  <td className="py-3 px-4">1.000</td>
                  <td className="py-3 px-4">1.000</td>
                  <td className="py-3 px-4">1.000</td>
                  <td className="py-3 px-4 text-emerald-300">1.000</td>
                  <td className="py-3 px-4 text-emerald-300">0.0%</td>
                  <td className="py-3 px-4 text-emerald-400 font-sans">SUPPORTED</td>
                </tr>
                <tr className="text-slate-300">
                  <td className="py-3 px-4 font-sans">AuthLineage (No SRE Ablation)</td>
                  <td className="py-3 px-4">0.714</td>
                  <td className="py-3 px-4">1.000</td>
                  <td className="py-3 px-4 text-rose-400">0.500</td>
                  <td className="py-3 px-4">0.667</td>
                  <td className="py-3 px-4">0.0%</td>
                  <td className="py-3 px-4 text-slate-400 font-sans">Recall drop on moved routes</td>
                </tr>
                <tr className="text-slate-300">
                  <td className="py-3 px-4 font-sans">AuthLineage (No Triage Ablation)</td>
                  <td className="py-3 px-4">0.714</td>
                  <td className="py-3 px-4">0.667</td>
                  <td className="py-3 px-4">1.000</td>
                  <td className="py-3 px-4">0.800</td>
                  <td className="py-3 px-4 text-rose-400">66.7%</td>
                  <td className="py-3 px-4 text-slate-400 font-sans">High false positive rate</td>
                </tr>
                <tr className="text-slate-300">
                  <td className="py-3 px-4 font-sans">Differential Replay All Routes (Baseline)</td>
                  <td className="py-3 px-4">0.714</td>
                  <td className="py-3 px-4">0.667</td>
                  <td className="py-3 px-4">1.000</td>
                  <td className="py-3 px-4">0.800</td>
                  <td className="py-3 px-4 text-rose-400">66.7%</td>
                  <td className="py-3 px-4 text-slate-400 font-sans">Strongest baseline</td>
                </tr>
                <tr className="text-slate-400">
                  <td className="py-3 px-4 font-sans">Naive PoC Replay (Baseline)</td>
                  <td className="py-3 px-4">0.429</td>
                  <td className="py-3 px-4">0.500</td>
                  <td className="py-3 px-4 text-rose-400">0.500</td>
                  <td className="py-3 px-4">0.500</td>
                  <td className="py-3 px-4 text-rose-400">66.7%</td>
                  <td className="py-3 px-4 text-slate-500 font-sans">Misses refactored routes</td>
                </tr>
              </tbody>
            </table>
          </div>

          <div className="mt-6 flex flex-col sm:flex-row items-center justify-between text-xs text-slate-400 gap-4">
            <div>
              * Clustered Monte Carlo sign-flip test: <code className="text-indigo-300">p = 9.9999e-6 &lt; 0.05</code> (30/30 clusters favor AuthLineage).
            </div>
            <div className="flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-emerald-400" />
              <span>Reproducible from frozen seed: 20261121</span>
            </div>
          </div>
        </div>
      </section>

      {/* Target Applications Section */}
      <section className="py-16 bg-white border-b border-slate-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 text-center space-y-6">
          <h2 className="text-xl font-bold text-slate-900 uppercase tracking-wider">
            Empirically Evaluated on Real-World Framework Ecosystems
          </h2>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-6 pt-4">
            <div className="p-4 rounded-xl border border-slate-200 bg-slate-50">
              <div className="font-bold text-slate-900 text-sm">Flask 3.1.3</div>
              <div className="text-xs text-emerald-600 mt-1">6/6 Tests Passed</div>
            </div>
            <div className="p-4 rounded-xl border border-slate-200 bg-slate-50">
              <div className="font-bold text-slate-900 text-sm">Django 5.1.3</div>
              <div className="text-xs text-emerald-600 mt-1">5/5 Tests Passed</div>
            </div>
            <div className="p-4 rounded-xl border border-slate-200 bg-slate-50">
              <div className="font-bold text-slate-900 text-sm">MLflow Tracking</div>
              <div className="text-xs text-slate-600 mt-1">v3.10 vs v3.11</div>
            </div>
            <div className="p-4 rounded-xl border border-slate-200 bg-slate-50">
              <div className="font-bold text-slate-900 text-sm">Wagtail CMS</div>
              <div className="text-xs text-slate-600 mt-1">v6.3.5 vs v6.3.6</div>
            </div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="bg-slate-900 text-slate-400 py-12 text-xs border-t border-slate-800">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex flex-col md:flex-row items-center justify-between gap-6 pb-8 border-b border-slate-800">
            <BrandLogo size="md" variant="full" isDark={true} />
            <div className="flex flex-wrap items-center gap-6 text-slate-400">
              <span className="hover:text-white cursor-pointer" onClick={onGetStarted}>Sign In</span>
              <span className="hover:text-white cursor-pointer" onClick={() => onExploreDemo("admin")}>Demo Admin</span>
              <span className="hover:text-white cursor-pointer" onClick={() => onExploreDemo("user")}>Demo User</span>
              <span>Apache License 2.0</span>
            </div>
          </div>
          <div className="pt-6 flex flex-col sm:flex-row items-center justify-between gap-4 text-slate-500">
            <div>
              © 2026 AuthLineage Research and Engineering. Released under Apache 2.0.
            </div>
            <div className="flex items-center gap-3">
              <span>Release Candidate: v1.0.0-rc1</span>
              <span>•</span>
              <span>PWA Ready</span>
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
};

export default LandingPage;
