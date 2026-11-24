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
import { api } from "../services/api";
import { useToast } from "../components/ui/Toast";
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
  onRefreshFindings?: () => void;
}

export const FindingsPage: React.FC<FindingsPageProps> = ({
  findings,
  selectedFinding,
  onSelectFinding,
  onNavigateToEvidence,
  onRefreshFindings,
}) => {
  const { addToast } = useToast();
  const [searchTerm, setSearchTerm] = useState("");
  const [severityFilter, setSeverityFilter] = useState("all");
  const [classificationFilter, setClassificationFilter] = useState("all");

  // Phase 12 Interactive state
  const [updatingStatus, setUpdatingStatus] = useState(false);
  const [commentText, setCommentText] = useState("");
  const [submittingComment, setSubmittingComment] = useState(false);
  const [comments, setComments] = useState<any[]>([]);
  const [auditTrail, setAuditTrail] = useState<any[]>([]);

  // Load comments & audit when finding is selected
  React.useEffect(() => {
    if (selectedFinding) {
      api.getFindingComments(selectedFinding.id).then(setComments).catch(() => {});
      api.getFindingAudit(selectedFinding.id).then(setAuditTrail).catch(() => {});
    }
  }, [selectedFinding]);

  const handleStatusChange = async (newStatus: string) => {
    if (!selectedFinding) return;
    setUpdatingStatus(true);
    try {
      const updated = await api.updateFinding(selectedFinding.id, { workflow_status: newStatus });
      addToast({
        title: "Status Updated",
        description: `Finding moved to ${newStatus}`,
        type: "success",
      });
      onSelectFinding({ ...selectedFinding, ...updated });
      if (onRefreshFindings) onRefreshFindings();
      const audit = await api.getFindingAudit(selectedFinding.id);
      setAuditTrail(audit);
    } catch (err: any) {
      addToast({
        title: "Update Failed",
        description: err.message || "Failed to update workflow status",
        type: "critical",
      });
    } finally {
      setUpdatingStatus(false);
    }
  };

  const handleAddComment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFinding || !commentText.trim()) return;
    setSubmittingComment(true);
    try {
      const newComment = await api.addFindingComment(selectedFinding.id, commentText.trim());
      setComments((prev) => [...prev, newComment]);
      setCommentText("");
      addToast({
        title: "Note Added",
        description: "Investigation note recorded in audit trail.",
        type: "info",
      });
      const audit = await api.getFindingAudit(selectedFinding.id);
      setAuditTrail(audit);
    } catch (err: any) {
      addToast({
        title: "Comment Failed",
        description: err.message || "Failed to post comment",
        type: "critical",
      });
    } finally {
      setSubmittingComment(false);
    }
  };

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

            {/* Risk Prioritization & Workflow Action Bar */}
            <div className="p-4 rounded-xl bg-slate-50 border border-brand-border space-y-3">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                {/* Prioritization Score Gauge */}
                <div>
                  <span className="text-[10px] font-mono uppercase text-brand-muted block font-semibold">
                    Risk Prioritization Score
                  </span>
                  <div className="flex items-center gap-2 mt-0.5">
                    <span className="text-xl font-bold font-mono text-brand-text">
                      {selectedFinding.priority_score ?? 85.0}
                    </span>
                    <span className="text-xs text-slate-400 font-mono">/ 100.0</span>
                    <Badge variant={selectedFinding.priority_score && selectedFinding.priority_score >= 80 ? "critical" : "primary"} size="sm">
                      {selectedFinding.priority_breakdown?.tier || (selectedFinding.severity === "CRITICAL" ? "CRITICAL" : "HIGH")}
                    </Badge>
                  </div>
                </div>

                {/* Workflow Status Selector */}
                <div>
                  <span className="text-[10px] font-mono uppercase text-brand-muted block font-semibold mb-1">
                    Workflow Triage Status
                  </span>
                  <select
                    value={selectedFinding.workflow_status || "OPEN"}
                    disabled={updatingStatus}
                    onChange={(e) => handleStatusChange(e.target.value)}
                    className="text-xs font-semibold bg-white border border-brand-border rounded-md px-3 py-1.5 text-brand-text hover:border-slate-300 focus:outline-none focus:ring-1 focus:ring-brand-primary cursor-pointer shadow-xs"
                  >
                    <option value="OPEN">OPEN (Unreviewed)</option>
                    <option value="TRIAGED">TRIAGED (Confirmed Invariant)</option>
                    <option value="IN_PROGRESS">IN_PROGRESS (Remediation)</option>
                    <option value="RESOLVED">RESOLVED (Verified Fixed)</option>
                    <option value="FALSE_POSITIVE">FALSE_POSITIVE (Intentional)</option>
                  </select>
                </div>
              </div>

              {/* Priority Breakdown Pills */}
              {selectedFinding.priority_breakdown && (
                <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-slate-200/60 text-[10px] font-mono text-slate-600">
                  <span className="bg-white px-2 py-0.5 rounded border border-slate-200">
                    Severity: +{selectedFinding.priority_breakdown.severity_weight}
                  </span>
                  <span className="bg-white px-2 py-0.5 rounded border border-slate-200">
                    Triage: +{selectedFinding.priority_breakdown.triage_outcome_weight}
                  </span>
                  <span className="bg-white px-2 py-0.5 rounded border border-slate-200">
                    Effect: +{selectedFinding.priority_breakdown.effect_impact_weight}
                  </span>
                  <span className="bg-white px-2 py-0.5 rounded border border-slate-200">
                    Confidence: +{selectedFinding.priority_breakdown.witness_confidence_weight}
                  </span>
                </div>
              )}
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

            {/* Investigation Comments & Audit Trail */}
            <div className="p-4 bg-slate-50 border border-brand-border rounded-xl space-y-3">
              <h4 className="text-xs font-bold text-brand-text uppercase tracking-wider font-mono">
                Investigation Notes & Comments ({comments.length})
              </h4>

              <div className="space-y-2 max-h-48 overflow-y-auto">
                {comments.length === 0 ? (
                  <p className="text-xs text-slate-400 italic">No investigation comments recorded yet.</p>
                ) : (
                  comments.map((c) => (
                    <div key={c.id} className="p-2.5 bg-white border border-brand-border rounded-lg text-xs space-y-1">
                      <div className="flex items-center justify-between text-[10px] text-slate-400">
                        <span className="font-semibold text-slate-700">{c.author}</span>
                        <span>{new Date(c.created_at).toLocaleString()}</span>
                      </div>
                      <p className="text-slate-800 text-[11px]">{c.comment_text}</p>
                    </div>
                  ))
                )}
              </div>

              <form onSubmit={handleAddComment} className="flex gap-2 pt-1">
                <input
                  type="text"
                  placeholder="Add note or investigation finding..."
                  value={commentText}
                  onChange={(e) => setCommentText(e.target.value)}
                  className="flex-1 text-xs border border-brand-border rounded-md px-3 py-1.5 focus:outline-none focus:ring-1 focus:ring-brand-primary"
                />
                <Button size="sm" variant="primary" type="submit" loading={submittingComment}>
                  Add Note
                </Button>
              </form>

              {auditTrail.length > 0 && (
                <div className="pt-2 border-t border-slate-200/60">
                  <span className="text-[10px] font-mono uppercase text-slate-500 font-semibold block mb-1">
                    State Transition Audit Trail:
                  </span>
                  <div className="space-y-1 text-[10px] font-mono text-slate-500">
                    {auditTrail.slice(0, 4).map((a) => (
                      <div key={a.id} className="flex justify-between">
                        <span>{a.actor}: {a.action} ({a.previous_state} → {a.new_state})</span>
                        <span>{new Date(a.created_at).toLocaleTimeString()}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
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
