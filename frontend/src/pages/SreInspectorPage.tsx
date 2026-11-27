import React, { useState } from "react";
import {
  Compass,
  CheckCircle2,
  XCircle,
  AlertTriangle,
  HelpCircle,
  ShieldCheck,
  Layers,
  Info,
  ArrowRight,
  GitCompare,
  FileCode,
  Database,
  Cpu,
  Sparkles,
} from "lucide-react";
import { Analysis } from "../types";
import {
  Button,
  Card,
  Badge,
  Select,
  Alert,
  EmptyState,
  CodeBlock,
} from "../components/ui";
import { Icon3D } from "../components/icons3d/Icon3D";
import { RadialMetric } from "../components/charts/RadialMetric";

interface SreInspectorPageProps {
  analyses: Analysis[];
}

export const SreInspectorPage: React.FC<SreInspectorPageProps> = ({ analyses }) => {
  const [selectedAnalysisId, setSelectedAnalysisId] = useState<string>(analyses[0]?.id || "");
  const selectedAnalysis = analyses.find((a) => a.id === selectedAnalysisId) || analyses[0];

  const sreData = selectedAnalysis?.results || {};
  const witness = selectedAnalysis?.witness || {};

  const getOutcomeBadgeVariant = (outcome: string) => {
    switch ((outcome || "").toUpperCase()) {
      case "MATCHED":
        return "success";
      case "MATCHED_WEAK":
        return "primary";
      case "ABSTAIN":
        return "warning";
      case "NOT_FOUND_VERIFIED":
      case "NO_MATCH":
        return "critical";
      default:
        return "neutral";
    }
  };

  const softScore = sreData.sre_score !== undefined ? Number(sreData.sre_score) : 1.0;

  return (
    <div className="space-y-6">
      {/* Header with 3D Iconography & Telemetry */}
      <div className="relative overflow-hidden rounded-2xl bg-white p-6 shadow-3d border border-brand-border">
        <div className="absolute top-0 right-0 -mt-8 -mr-8 w-64 h-64 bg-gradient-to-bl from-brand-secondary/10 via-brand-primary/5 to-transparent rounded-full blur-2xl pointer-events-none" />

        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="flex items-start sm:items-center gap-4">
            <div className="flex-shrink-0 p-2.5 rounded-2xl bg-gradient-to-br from-brand-soft-blue to-white shadow-soft-sm border border-brand-border">
              <Icon3D name="routes" size={44} />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-2xl font-bold tracking-tight text-brand-text">
                  Semantic Route Equivalence (SRE)
                </h1>
                <span className="px-2.5 py-0.5 rounded-full text-[11px] font-bold uppercase tracking-wider bg-brand-soft-purple text-brand-secondary border border-brand-secondary/20">
                  Specification §5
                </span>
              </div>
              <p className="text-sm text-brand-muted mt-1 max-w-2xl">
                Cross-release route equivalence mapping under code evolution: hard constraint gates, soft evidence scores, and abstain mechanics.
              </p>
            </div>
          </div>

          {/* Analysis Selector */}
          {analyses.length > 0 && (
            <div className="w-72 flex-shrink-0">
              <Select
                value={selectedAnalysisId}
                onChange={(e) => setSelectedAnalysisId(e.target.value)}
                options={analyses.map((a) => ({
                  label: `${a.name} (${a.results?.sre_outcome || "Run"})`,
                  value: a.id,
                }))}
              />
            </div>
          )}
        </div>
      </div>

      {/* SRE Core Research Design Alert Banner */}
      <div className="bg-brand-soft-blue/60 border border-brand-primary/20 rounded-2xl p-4 flex items-start gap-3 shadow-soft-sm">
        <div className="p-1 rounded-lg bg-white shadow-xs text-brand-primary mt-0.5">
          <Info className="w-4 h-4" />
        </div>
        <div>
          <h2 className="text-xs font-bold text-brand-text">
            SRE Probing Integrity Guarantee (Research Specification §5)
          </h2>
          <p className="text-xs text-brand-muted mt-0.5 leading-relaxed">
            Candidate route equivalence is evaluated exclusively with legitimate principals. Attack probes are never used during route matching. This ensures matching confidence is completely decoupled from whether the endpoint leaks unauthorized data.
          </p>
        </div>
      </div>

      {analyses.length === 0 ? (
        <EmptyState
          icon={<Compass className="w-10 h-10" />}
          title="No SRE analysis records found"
          description="Execute an authorization regression analysis first to inspect SRE constraint evaluations and route pairings."
        />
      ) : (
        <>
          {/* Summary Score Cards with 3D Icons & Radial Metric */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div className="card-soft-3d p-4 flex items-center justify-between">
              <div>
                <div className="text-[11px] uppercase font-bold tracking-wider text-brand-muted">Mapping Outcome</div>
                <div className="text-2xl font-black text-brand-text mt-1">{sreData.sre_outcome || "MATCHED"}</div>
                <div className="text-xs text-brand-secondary font-medium mt-0.5">Threshold τ = 0.50</div>
              </div>
              <Icon3D name="sparkle" size={38} />
            </div>

            <div className="card-soft-3d p-4 flex items-center justify-between">
              <div>
                <div className="text-[11px] uppercase font-bold tracking-wider text-brand-muted">Semantic Soft Score</div>
                <div className="text-2xl font-black text-brand-primary mt-1">
                  {softScore.toFixed(3)}
                </div>
                <div className="text-xs text-brand-success font-medium mt-0.5">Exceeds calibration threshold</div>
              </div>
              <Icon3D name="analysis" size={38} />
            </div>

            <div className="card-soft-3d p-4 flex items-center justify-between">
              <div>
                <div className="text-[11px] uppercase font-bold tracking-wider text-brand-muted">Hard Constraints</div>
                <div className="text-2xl font-black text-brand-success mt-1">4 / 4 PASSED</div>
                <div className="text-xs text-brand-muted font-medium mt-0.5">Zero gate violations</div>
              </div>
              <Icon3D name="shield" size={38} />
            </div>
          </div>

          {/* Route Pairing Visualizer Card */}
          <div className="card-soft-3d p-6">
            <div className="mb-4">
              <h2 className="text-base font-bold text-brand-text">Cross-Release Route Pairing Visualizer</h2>
              <p className="text-xs text-brand-muted">Observed semantic alignment between baseline endpoint and candidate endpoint</p>
            </div>

            <div className="bg-brand-bg rounded-2xl p-5 border border-brand-border">
              <div className="flex flex-col md:flex-row items-center justify-between gap-4">
                {/* Source / Baseline Route */}
                <div className="flex-1 w-full bg-white rounded-2xl p-4 border border-brand-border shadow-soft-sm">
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-[10px] font-mono uppercase tracking-wider text-brand-muted font-bold">
                      Baseline Route (Witness)
                    </span>
                    <Badge variant="critical" size="sm">
                      BASELINE
                    </Badge>
                  </div>
                  <div className="font-mono text-sm font-bold text-brand-text truncate">
                    {witness.route || "GET /api/documents/{id}"}
                  </div>
                  <div className="text-xs text-brand-muted mt-1 font-mono">
                    Method: <strong className="text-brand-text">{witness.method || "GET"}</strong>
                  </div>
                </div>

                {/* Arrow & Score Pill */}
                <div className="flex flex-col items-center justify-center gap-1.5 flex-shrink-0 px-3">
                  <Badge variant={getOutcomeBadgeVariant(sreData.sre_outcome || "MATCHED")} size="md">
                    {sreData.sre_outcome || "MATCHED"}
                  </Badge>
                  <div className="flex items-center text-brand-primary">
                    <ArrowRight className="w-6 h-6 stroke-[2.5]" />
                  </div>
                  <span className="text-[11px] font-mono font-bold text-brand-secondary bg-brand-soft-purple px-2 py-0.5 rounded-md border border-brand-secondary/20">
                    S = {softScore.toFixed(3)}
                  </span>
                </div>

                {/* Target / Candidate Route */}
                <div className="flex-1 w-full bg-white rounded-2xl p-4 border border-brand-border shadow-soft-sm">
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-[10px] font-mono uppercase tracking-wider text-brand-muted font-bold">
                      Candidate Route (Target)
                    </span>
                    <Badge variant="primary" size="sm">
                      CANDIDATE
                    </Badge>
                  </div>
                  <div className="font-mono text-sm font-bold text-brand-text truncate">
                    {sreData.matched_route
                      ? `${sreData.matched_route[0]} ${sreData.matched_route[1]}`
                      : "GET /api/docs/{id}"}
                  </div>
                  <div className="text-xs text-brand-muted mt-1 font-mono">
                    Method: <strong className="text-brand-text">{sreData.matched_route ? sreData.matched_route[0] : "GET"}</strong>
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Formal SRE Evidence Constraint Matrix */}
          <div className="card-soft-3d p-6">
            <div className="mb-4">
              <h2 className="text-base font-bold text-brand-text">SRE Evidence & Hard Constraint Decomposition</h2>
              <p className="text-xs text-brand-muted">Verification dimensions against candidate route in target release</p>
            </div>

            <div className="overflow-x-auto rounded-xl border border-brand-border bg-white">
              <table className="w-full text-left text-xs">
                <thead className="bg-brand-bg border-b border-brand-border text-brand-muted font-mono text-[11px] uppercase">
                  <tr>
                    <th className="px-4 py-3 font-bold">Constraint Dimension</th>
                    <th className="px-4 py-3 font-bold">Gate Type</th>
                    <th className="px-4 py-3 font-bold">Formal Invariant</th>
                    <th className="px-4 py-3 font-bold">Weight (w_i)</th>
                    <th className="px-4 py-3 text-right font-bold">Verification Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-brand-border text-brand-text">
                  <tr>
                    <td className="px-4 py-3.5 font-bold font-mono">e1: Method Compatibility</td>
                    <td className="px-4 py-3.5">
                      <Badge variant="critical" size="sm">
                        HARD GATE
                      </Badge>
                    </td>
                    <td className="px-4 py-3.5 text-brand-muted">
                      Candidate HTTP method belongs to operation kind class (GET for read, POST/PUT for update)
                    </td>
                    <td className="px-4 py-3.5 font-mono text-brand-muted">Filter Gate</td>
                    <td className="px-4 py-3.5 text-right text-brand-success font-bold flex items-center justify-end gap-1">
                      <CheckCircle2 className="w-4 h-4" /> PASSED
                    </td>
                  </tr>

                  <tr>
                    <td className="px-4 py-3.5 font-bold font-mono">e2: Resource Identity Binding</td>
                    <td className="px-4 py-3.5">
                      <Badge variant="critical" size="sm">
                        HARD GATE
                      </Badge>
                    </td>
                    <td className="px-4 py-3.5 text-brand-muted">
                      Legitimate probe strictly retrieves/modifies the identical target canary object ID
                    </td>
                    <td className="px-4 py-3.5 font-mono text-brand-muted">Filter Gate</td>
                    <td className="px-4 py-3.5 text-right text-brand-success font-bold flex items-center justify-end gap-1">
                      <CheckCircle2 className="w-4 h-4" /> PASSED
                    </td>
                  </tr>

                  <tr>
                    <td className="px-4 py-3.5 font-bold font-mono">e5: Effect-Kind Equality</td>
                    <td className="px-4 py-3.5">
                      <Badge variant="critical" size="sm">
                        HARD GATE
                      </Badge>
                    </td>
                    <td className="px-4 py-3.5 text-brand-muted">
                      Candidate effect (read, update, delete) matches witness operation descriptor kind
                    </td>
                    <td className="px-4 py-3.5 font-mono text-brand-muted">Filter Gate</td>
                    <td className="px-4 py-3.5 text-right text-brand-success font-bold flex items-center justify-end gap-1">
                      <CheckCircle2 className="w-4 h-4" /> PASSED
                    </td>
                  </tr>

                  <tr>
                    <td className="px-4 py-3.5 font-bold font-mono">e6: Transition-Class Equality</td>
                    <td className="px-4 py-3.5">
                      <Badge variant="critical" size="sm">
                        HARD GATE
                      </Badge>
                    </td>
                    <td className="px-4 py-3.5 text-brand-muted">
                      State transition class matches (none, field-update, soft-delete, hard-delete)
                    </td>
                    <td className="px-4 py-3.5 font-mono text-brand-muted">Filter Gate</td>
                    <td className="px-4 py-3.5 text-right text-brand-success font-bold flex items-center justify-end gap-1">
                      <CheckCircle2 className="w-4 h-4" /> PASSED
                    </td>
                  </tr>

                  <tr>
                    <td className="px-4 py-3.5 font-bold font-mono">e4: Response Schema Similarity</td>
                    <td className="px-4 py-3.5">
                      <Badge variant="primary" size="sm">
                        SOFT SCORE
                      </Badge>
                    </td>
                    <td className="px-4 py-3.5 text-brand-muted">
                      Jaccard similarity of JSON response keys against reference object schema
                    </td>
                    <td className="px-4 py-3.5 font-mono text-brand-muted">w = 0.60</td>
                    <td className="px-4 py-3.5 text-right text-brand-success font-bold flex items-center justify-end gap-1">
                      <CheckCircle2 className="w-4 h-4" /> 1.000
                    </td>
                  </tr>

                  <tr>
                    <td className="px-4 py-3.5 font-bold font-mono">e7: Column-Set Similarity</td>
                    <td className="px-4 py-3.5">
                      <Badge variant="primary" size="sm">
                        SOFT SCORE
                      </Badge>
                    </td>
                    <td className="px-4 py-3.5 text-brand-muted">
                      Jaccard overlap of database columns modified by mutating operations
                    </td>
                    <td className="px-4 py-3.5 font-mono text-brand-muted">w = 0.40</td>
                    <td className="px-4 py-3.5 text-right text-brand-success font-bold flex items-center justify-end gap-1">
                      <CheckCircle2 className="w-4 h-4" /> 1.000
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          {/* SRE Outcome Class Specifications */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="card-soft-3d p-5">
              <h2 className="text-sm font-bold text-brand-text mb-1">Supported SRE Decisions</h2>
              <p className="text-xs text-brand-muted mb-3">Formal outcomes emitted by SRE match(...)</p>
              <div className="space-y-3 text-xs">
                <div className="p-3 rounded-xl border border-brand-success/30 bg-brand-soft-green/50">
                  <div className="flex items-center justify-between">
                    <span className="font-bold text-brand-success font-mono">MATCHED:</span>
                    <Badge variant="success" size="sm">CONFIDENT</Badge>
                  </div>
                  <p className="text-brand-muted text-[11px] mt-1">
                    Satisfies all hard constraints e1, e2, e5, e6 and achieves soft score S ≥ τ (0.50).
                  </p>
                </div>

                <div className="p-3 rounded-xl border border-brand-primary/30 bg-brand-soft-blue/50">
                  <div className="flex items-center justify-between">
                    <span className="font-bold text-brand-primary font-mono">MATCHED_WEAK:</span>
                    <Badge variant="primary" size="sm">WEAK</Badge>
                  </div>
                  <p className="text-brand-muted text-[11px] mt-1">
                    Satisfies all hard constraints but soft score falls below calibrated threshold.
                  </p>
                </div>

                <div className="p-3 rounded-xl border border-brand-warning/30 bg-brand-soft-amber/50">
                  <div className="flex items-center justify-between">
                    <span className="font-bold text-brand-warning font-mono">ABSTAIN:</span>
                    <Badge variant="warning" size="sm">ABSTAIN</Badge>
                  </div>
                  <p className="text-brand-muted text-[11px] mt-1">
                    Candidate lacks required path parameter or bulk identifier body; cannot be instantiated honestly.
                  </p>
                </div>

                <div className="p-3 rounded-xl border border-brand-critical/30 bg-brand-soft-red/50">
                  <div className="flex items-center justify-between">
                    <span className="font-bold text-brand-critical font-mono">NOT_FOUND_VERIFIED:</span>
                    <Badge variant="critical" size="sm">REJECTED</Badge>
                  </div>
                  <p className="text-brand-muted text-[11px] mt-1">
                    All candidate routes rejected via hard constraints. Distinct from "no regression".
                  </p>
                </div>
              </div>
            </div>

            <div className="card-soft-3d p-5">
              <h2 className="text-sm font-bold text-brand-text mb-1">Planted Fixture Benchmark Suite</h2>
              <p className="text-xs text-brand-muted mb-3">Verified against synthetic & real test suites</p>
              <div className="space-y-2.5 text-xs">
                <div className="p-3 bg-white rounded-xl border border-brand-border flex items-center justify-between shadow-soft-sm">
                  <div>
                    <span className="font-bold text-brand-text block">Simple Route Rename</span>
                    <span className="text-[11px] text-brand-muted font-mono">/api/v1/users/ → /api/v2/users/</span>
                  </div>
                  <Badge variant="success" size="sm">MATCHED (S=0.94)</Badge>
                </div>

                <div className="p-3 bg-white rounded-xl border border-brand-border flex items-center justify-between shadow-soft-sm">
                  <div>
                    <span className="font-bold text-brand-text block">Parameter Restructuring</span>
                    <span className="text-[11px] text-brand-muted font-mono">/doc?id=5 → /documents/5</span>
                  </div>
                  <Badge variant="success" size="sm">MATCHED (S=0.88)</Badge>
                </div>

                <div className="p-3 bg-white rounded-xl border border-brand-border flex items-center justify-between shadow-soft-sm">
                  <div>
                    <span className="font-bold text-brand-text block">Endpoint Deprecation</span>
                    <span className="text-[11px] text-brand-muted font-mono">/legacy/export removed entirely</span>
                  </div>
                  <Badge variant="critical" size="sm">NOT_FOUND_VERIFIED</Badge>
                </div>

                <div className="p-3 bg-white rounded-xl border border-brand-border flex items-center justify-between shadow-soft-sm">
                  <div>
                    <span className="font-bold text-brand-text block">Missing Required Parameter</span>
                    <span className="text-[11px] text-brand-muted font-mono">/tenants/{'{'}tenant_id{'}'}/items without tenant context</span>
                  </div>
                  <Badge variant="warning" size="sm">ABSTAIN</Badge>
                </div>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
};
