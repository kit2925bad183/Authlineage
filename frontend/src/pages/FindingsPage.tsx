import React, { useState, useMemo } from "react";
import {
  ShieldAlert,
  Search,
  Filter,
  Copy,
  Check,
  ExternalLink,
  Terminal,
  FileCheck2,
  AlertTriangle,
  Flame,
  ArrowRight,
  Eye,
  CheckCircle2,
  Clock,
  ShieldCheck,
} from "lucide-react";
import { Finding } from "../types";
import {
  Button,
  Card,
  Badge,
  SearchInput,
  Select,
  Modal,
  Drawer,
  EmptyState,
  CodeBlock,
  CopyButton,
  StatCard,
  DataTable,
  ColumnDef,
} from "../components/ui";

interface FindingsPageProps {
  findings: Finding[];
  selectedFinding: Finding | null;
  onSelectFinding: (f: Finding | null) => void;
  onNavigateToEvidence?: (evidenceId?: string) => void;
}

export const FindingsPage: React.FC<FindingsPageProps> = ({
  findings,
  selectedFinding,
  onSelectFinding,
  onNavigateToEvidence,
}) => {
  const [searchTerm, setSearchTerm] = useState("");
  const [severityFilter, setSeverityFilter] = useState("all");
  const [classificationFilter, setClassificationFilter] = useState("all");

  const filteredFindings = useMemo(() => {
    return findings.filter((f) => {
      const matchesSearch =
        f.finding_uid.toLowerCase().includes(searchTerm.toLowerCase()) ||
        f.title.toLowerCase().includes(searchTerm.toLowerCase()) ||
        f.original_route.toLowerCase().includes(searchTerm.toLowerCase()) ||
        (f.regressed_route && f.regressed_route.toLowerCase().includes(searchTerm.toLowerCase()));
      const matchesSeverity =
        severityFilter === "all" || f.severity.toUpperCase() === severityFilter.toUpperCase();
      const matchesClassification =
        classificationFilter === "all" ||
        f.triage_outcome.toUpperCase() === classificationFilter.toUpperCase();
      return matchesSearch && matchesSeverity && matchesClassification;
    });
  }, [findings, searchTerm, severityFilter, classificationFilter]);

  // Aggregate stats
  const criticalCount = useMemo(
    () => findings.filter((f) => f.severity === "CRITICAL").length,
    [findings]
  );
  const highCount = useMemo(
    () => findings.filter((f) => f.severity === "HIGH").length,
    [findings]
  );
  const regressionCount = useMemo(
    () => findings.filter((f) => f.triage_outcome === "REGRESSION").length,
    [findings]
  );
  const intendedCount = useMemo(
    () => findings.filter((f) => f.triage_outcome === "INTENDED").length,
    [findings]
  );

  const getSeverityBadgeVariant = (sev: string) => {
    switch (sev.toUpperCase()) {
      case "CRITICAL":
        return "critical";
      case "HIGH":
        return "critical";
      case "MEDIUM":
        return "warning";
      case "LOW":
        return "neutral";
      default:
        return "neutral";
    }
  };

  const getTriageBadgeVariant = (outcome: string) => {
    switch (outcome?.toUpperCase()) {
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

  const columns: ColumnDef<Finding>[] = [
    {
      key: "severity",
      header: "Severity",
      render: (f) => (
        <Badge variant={getSeverityBadgeVariant(f.severity)} size="sm">
          {f.severity}
        </Badge>
      ),
    },
    {
      key: "uid",
      header: "Finding UID & Title",
      render: (f) => (
        <div>
          <div
            className="font-mono text-xs font-bold text-brand-text hover:text-brand-primary cursor-pointer transition-colors"
            onClick={() => onSelectFinding(f)}
          >
            {f.finding_uid}
          </div>
          <div className="text-xs text-brand-muted line-clamp-1 mt-0.5">{f.title}</div>
        </div>
      ),
    },
    {
      key: "routes",
      header: "Route Transition",
      render: (f) => (
        <div className="font-mono text-xs text-brand-text">
          <div className="text-brand-muted truncate max-w-[200px]">{f.original_route}</div>
          {f.regressed_route && (
            <div className="flex items-center gap-1 text-brand-critical font-semibold truncate max-w-[200px]">
              <ArrowRight className="w-3 h-3 flex-shrink-0" />
              <span>{f.regressed_route}</span>
            </div>
          )}
        </div>
      ),
    },
    {
      key: "triage",
      header: "Triage Outcome",
      render: (f) => (
        <Badge variant={getTriageBadgeVariant(f.triage_outcome)} size="sm">
          {f.triage_outcome}
        </Badge>
      ),
    },
    {
      key: "category",
      header: "Effect Category",
      render: (f) => (
        <span className="font-mono text-xs text-brand-muted">{f.effect_category || f.category}</span>
      ),
    },
    {
      key: "date",
      header: "Detected",
      render: (f) => (
        <span className="text-xs text-brand-muted">
          {new Date(f.created_at).toLocaleDateString()}
        </span>
      ),
    },
    {
      key: "actions",
      header: "Detail",
      className: "text-right",
      render: (f) => (
        <Button
          variant="outline"
          size="xs"
          icon={<Eye className="w-3 h-3" />}
          onClick={() => onSelectFinding(f)}
        >
          Inspect
        </Button>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-brand-text">
            Security Regression Findings
          </h1>
          <p className="text-sm text-brand-muted mt-1">
            Confirmed broken access control regressions, canary leaks, and unauthorized state mutation alerts.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <span className="text-xs font-mono px-3 py-1.5 rounded-lg bg-brand-critical/10 text-brand-critical border border-brand-critical/20 font-semibold flex items-center gap-1.5">
            <ShieldAlert className="w-4 h-4" />
            {findings.length} Total Findings
          </span>
        </div>
      </div>

      {/* KPI Stats */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          title="Critical Severities"
          value={criticalCount}
          icon={<Flame className="w-5 h-5" />}
          variant="critical"
        />
        <StatCard
          title="High Severities"
          value={highCount}
          icon={<AlertTriangle className="w-5 h-5" />}
          variant="warning"
        />
        <StatCard
          title="Confirmed Regressions"
          value={regressionCount}
          icon={<ShieldAlert className="w-5 h-5" />}
          variant="critical"
        />
        <StatCard
          title="Intended Evolutions"
          value={intendedCount}
          icon={<ShieldCheck className="w-5 h-5" />}
          variant="success"
        />
      </div>

      {/* Filter and Search Bar */}
      <Card padding="sm">
        <div className="flex flex-col lg:flex-row items-stretch lg:items-center justify-between gap-3">
          <div className="flex flex-1 items-center gap-3">
            <div className="w-full max-w-md">
              <SearchInput
                placeholder="Search finding ID, title, or route..."
                value={searchTerm}
                onChange={setSearchTerm}
              />
            </div>

            <div className="w-40">
              <Select
                value={severityFilter}
                onChange={(e) => setSeverityFilter(e.target.value)}
                options={[
                  { label: "All Severities", value: "all" },
                  { label: "CRITICAL", value: "CRITICAL" },
                  { label: "HIGH", value: "HIGH" },
                  { label: "MEDIUM", value: "MEDIUM" },
                  { label: "LOW", value: "LOW" },
                ]}
              />
            </div>

            <div className="w-44">
              <Select
                value={classificationFilter}
                onChange={(e) => setClassificationFilter(e.target.value)}
                options={[
                  { label: "All Classifications", value: "all" },
                  { label: "REGRESSION", value: "REGRESSION" },
                  { label: "INTENDED", value: "INTENDED" },
                  { label: "UNCERTAIN", value: "UNCERTAIN" },
                  { label: "NO_RELAXATION", value: "NO_RELAXATION" },
                ]}
              />
            </div>
          </div>

          <div className="text-xs text-brand-muted font-medium">
            Showing {filteredFindings.length} of {findings.length} findings
          </div>
        </div>
      </Card>

      {/* Findings Table */}
      {filteredFindings.length === 0 ? (
        <EmptyState
          icon={<ShieldCheck className="w-10 h-10" />}
          title={findings.length === 0 ? "No regression findings detected" : "No matching findings"}
          description={
            findings.length === 0
              ? "All analyzed releases maintain required authorization invariants. No broken-access-control regressions detected."
              : "No findings match your current search and severity filters. Try clearing your filters."
          }
          actionLabel={searchTerm || severityFilter !== "all" ? "Reset Filters" : undefined}
          onAction={() => {
            setSearchTerm("");
            setSeverityFilter("all");
            setClassificationFilter("all");
          }}
        />
      ) : (
        <DataTable columns={columns} data={filteredFindings} keyExtractor={(f) => f.id} />
      )}

      {/* Finding Detail Drawer */}
      <Drawer
        isOpen={!!selectedFinding}
        onClose={() => onSelectFinding(null)}
        title={selectedFinding ? `${selectedFinding.finding_uid}: ${selectedFinding.title}` : "Finding Detail"}
        subtitle="Forensic evidence, reproduction curl, and remediation steps"
        width="xl"
      >
        {selectedFinding && (
          <div className="space-y-6">
            {/* Overview Pills */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              <div className="p-3 rounded-xl bg-brand-bg border border-brand-border">
                <span className="text-[10px] font-mono uppercase text-brand-muted block font-semibold">Severity</span>
                <Badge variant={getSeverityBadgeVariant(selectedFinding.severity)} size="sm">
                  {selectedFinding.severity}
                </Badge>
              </div>

              <div className="p-3 rounded-xl bg-brand-bg border border-brand-border">
                <span className="text-[10px] font-mono uppercase text-brand-muted block font-semibold">Triage Outcome</span>
                <Badge variant={getTriageBadgeVariant(selectedFinding.triage_outcome)} size="sm">
                  {selectedFinding.triage_outcome}
                </Badge>
              </div>

              <div className="p-3 rounded-xl bg-brand-bg border border-brand-border">
                <span className="text-[10px] font-mono uppercase text-brand-muted block font-semibold">Effect Category</span>
                <span className="text-xs font-mono font-bold text-brand-text block mt-0.5">
                  {selectedFinding.effect_category || selectedFinding.category}
                </span>
              </div>

              <div className="p-3 rounded-xl bg-brand-bg border border-brand-border">
                <span className="text-[10px] font-mono uppercase text-brand-muted block font-semibold">Detected</span>
                <span className="text-xs font-mono font-medium text-brand-text block mt-0.5">
                  {new Date(selectedFinding.created_at).toLocaleDateString()}
                </span>
              </div>
            </div>

            {/* Route Evolution */}
            <div className="p-3.5 bg-brand-bg rounded-xl border border-brand-border space-y-2">
              <h4 className="text-xs font-bold text-brand-text uppercase tracking-wider font-mono">
                Route Evolution Context
              </h4>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs font-mono">
                <div className="p-2.5 bg-brand-surface rounded-lg border border-brand-border">
                  <span className="text-brand-muted text-[10px] uppercase block font-semibold">Original Endpoint</span>
                  <span className="text-brand-text font-bold mt-0.5 block truncate">
                    {selectedFinding.original_route}
                  </span>
                </div>
                <div className="p-2.5 bg-brand-surface rounded-lg border border-brand-border">
                  <span className="text-brand-muted text-[10px] uppercase block font-semibold">Regressed Endpoint</span>
                  <span className="text-brand-critical font-bold mt-0.5 block truncate">
                    {selectedFinding.regressed_route || "Same as original route"}
                  </span>
                </div>
              </div>
            </div>

            {/* Reproduction Instructions */}
            <div>
              <div className="flex items-center justify-between mb-2">
                <h4 className="text-xs font-bold text-brand-text uppercase tracking-wider font-mono">
                  Reproduction Script (Deterministic)
                </h4>
                <CopyButton text={selectedFinding.reproduction_steps || ""} label="Copy Commands" />
              </div>
              <CodeBlock
                code={selectedFinding.reproduction_steps || "# No reproduction script available."}
                language="bash"
              />
            </div>

            {/* Remediation Guidance */}
            <div className="p-4 rounded-xl bg-brand-success/10 border border-brand-success/30">
              <h4 className="text-xs font-bold text-brand-success uppercase tracking-wider font-mono mb-1">
                Remediation Guidance
              </h4>
              <p className="text-xs text-brand-text leading-relaxed">
                {selectedFinding.remediation || "Re-apply authorization check to the candidate endpoint."}
              </p>
            </div>

            {/* Structured Evidence & SRE Specs */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <h4 className="text-xs font-semibold text-brand-text mb-1.5">
                  Evidence Pack (Canary Disclosure):
                </h4>
                <CodeBlock
                  code={JSON.stringify(selectedFinding.evidence || {}, null, 2)}
                  language="json"
                />
              </div>
              <div>
                <h4 className="text-xs font-semibold text-brand-text mb-1.5">
                  Witness & SRE Mapping Metadata:
                </h4>
                <CodeBlock
                  code={JSON.stringify(
                    { witness: selectedFinding.witness, sre: selectedFinding.sre },
                    null,
                    2
                  )}
                  language="json"
                />
              </div>
            </div>

            {/* Actions */}
            <div className="pt-4 border-t border-brand-border flex items-center justify-end gap-2">
              <Button variant="outline" size="sm" onClick={() => onSelectFinding(null)}>
                Close
              </Button>
              {onNavigateToEvidence && (
                <Button
                  variant="primary"
                  size="sm"
                  icon={<ExternalLink className="w-4 h-4" />}
                  onClick={() => onNavigateToEvidence(selectedFinding.id)}
                >
                  View in Evidence Store
                </Button>
              )}
            </div>
          </div>
        )}
      </Drawer>
    </div>
  );
};
