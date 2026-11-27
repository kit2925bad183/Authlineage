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
  MessageSquare,
  History,
  Send,
  Sparkles,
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
  DataTable,
  ColumnDef,
} from "../components/ui";
import { Icon3D } from "../components/icons3d/Icon3D";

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

  // Interactive state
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
    const term = (searchTerm || "").toLowerCase();
    return (findings || []).filter((f) => {
      const matchesSearch =
        !term ||
        (f.finding_uid || "").toLowerCase().includes(term) ||
        (f.title || "").toLowerCase().includes(term) ||
        (f.original_route || "").toLowerCase().includes(term) ||
        (f.regressed_route && f.regressed_route.toLowerCase().includes(term));
      const matchesSeverity =
        severityFilter === "all" || (f.severity || "").toUpperCase() === (severityFilter || "").toUpperCase();
      const matchesClassification =
        classificationFilter === "all" ||
        (f.triage_outcome || "").toUpperCase() === (classificationFilter || "").toUpperCase();
      return matchesSearch && matchesSeverity && matchesClassification;
    });
  }, [findings, searchTerm, severityFilter, classificationFilter]);

  // Aggregate stats
  const criticalCount = useMemo(
    () => (findings || []).filter((f) => f?.severity === "CRITICAL").length,
    [findings]
  );
  const highCount = useMemo(
    () => (findings || []).filter((f) => f?.severity === "HIGH").length,
    [findings]
  );
  const regressionCount = useMemo(
    () => (findings || []).filter((f) => f?.triage_outcome === "REGRESSION").length,
    [findings]
  );
  const intendedCount = useMemo(
    () => (findings || []).filter((f) => f?.triage_outcome === "INTENDED").length,
    [findings]
  );

  const getSeverityBadgeVariant = (sev: string) => {
    switch ((sev || "").toUpperCase()) {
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
          icon={<Eye className="w-3 h-3 text-brand-primary" />}
          onClick={() => onSelectFinding(f)}
        >
          Inspect
        </Button>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      {/* Header with 3D Iconography & Telemetry */}
      <div className="relative overflow-hidden rounded-2xl bg-white p-6 shadow-3d border border-brand-border">
        <div className="absolute top-0 right-0 -mt-8 -mr-8 w-64 h-64 bg-gradient-to-bl from-brand-critical/10 via-brand-secondary/5 to-transparent rounded-full blur-2xl pointer-events-none" />

        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="flex items-start sm:items-center gap-4">
            <div className="flex-shrink-0 p-2.5 rounded-2xl bg-gradient-to-br from-brand-soft-red to-white shadow-soft-sm border border-brand-border">
              <Icon3D name="findings" size={44} />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-2xl font-bold tracking-tight text-brand-text">
                  Security Regression Findings
                </h1>
                <span className="px-2.5 py-0.5 rounded-full text-[11px] font-bold uppercase tracking-wider bg-brand-soft-red text-brand-critical border border-brand-critical/20">
                  {findings.length} Total Findings
                </span>
              </div>
              <p className="text-sm text-brand-muted mt-1 max-w-2xl">
                Confirmed broken access control regressions, canary leaks, and unauthorized state mutation alerts across software releases.
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* KPI Stats with 3D Icons */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="card-soft-3d p-4 flex items-center justify-between">
          <div>
            <div className="text-[11px] uppercase font-bold tracking-wider text-brand-muted">Critical Severities</div>
            <div className="text-2xl font-black text-brand-critical mt-1">{criticalCount}</div>
            <div className="text-xs text-brand-muted font-medium mt-0.5">High-Impact Leaks</div>
          </div>
          <Icon3D name="shield" size={38} />
        </div>

        <div className="card-soft-3d p-4 flex items-center justify-between">
          <div>
            <div className="text-[11px] uppercase font-bold tracking-wider text-brand-muted">High Severities</div>
            <div className="text-2xl font-black text-brand-critical mt-1">{highCount}</div>
            <div className="text-xs text-brand-muted font-medium mt-0.5">Elevated Risks</div>
          </div>
          <Icon3D name="findings" size={38} />
        </div>

        <div className="card-soft-3d p-4 flex items-center justify-between">
          <div>
            <div className="text-[11px] uppercase font-bold tracking-wider text-brand-muted">Confirmed Regressions</div>
            <div className="text-2xl font-black text-brand-critical mt-1">{regressionCount}</div>
            <div className="text-xs text-brand-muted font-medium mt-0.5">Policy Broken</div>
          </div>
          <Icon3D name="triage" size={38} />
        </div>

        <div className="card-soft-3d p-4 flex items-center justify-between">
          <div>
            <div className="text-[11px] uppercase font-bold tracking-wider text-brand-muted">Intended Evolutions</div>
            <div className="text-2xl font-black text-brand-success mt-1">{intendedCount}</div>
            <div className="text-xs text-brand-success font-medium mt-0.5">Documented Updates</div>
          </div>
          <Icon3D name="sparkle" size={38} />
        </div>
      </div>

      {/* Filter and Search Bar */}
      <div className="bg-white rounded-2xl p-4 shadow-soft-sm border border-brand-border">
        <div className="flex flex-col lg:flex-row items-stretch lg:items-center justify-between gap-3">
          <div className="flex flex-1 flex-col sm:flex-row items-stretch sm:items-center gap-3">
            <div className="w-full sm:max-w-md">
              <SearchInput
                placeholder="Search finding ID, title, or route..."
                value={searchTerm}
                onChange={setSearchTerm}
              />
            </div>

            <div className="w-full sm:w-44">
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

            <div className="w-full sm:w-48">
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

          <span className="text-xs text-brand-muted font-medium">
            Showing <strong className="text-brand-text">{filteredFindings.length}</strong> of {findings.length}
          </span>
        </div>
      </div>

      {/* Findings Table */}
      {filteredFindings.length === 0 ? (
        <EmptyState
          icon={<ShieldAlert className="w-10 h-10" />}
          title="No security findings match filters"
          description={
            searchTerm || severityFilter !== "all" || classificationFilter !== "all"
              ? "No findings match your current filter query. Try resetting your search or severity selection."
              : "Zero authorization regressions detected! All releases currently adhere strictly to their baseline security invariants."
          }
          actionLabel={searchTerm || severityFilter !== "all" ? "Reset Filters" : undefined}
          onAction={() => {
            setSearchTerm("");
            setSeverityFilter("all");
            setClassificationFilter("all");
          }}
        />
      ) : (
        <div className="bg-white rounded-2xl shadow-soft-sm border border-brand-border overflow-hidden">
          <DataTable columns={columns} data={filteredFindings} keyExtractor={(f) => f.id} />
        </div>
      )}

      {/* Finding Detail Drawer */}
      <Drawer
        isOpen={!!selectedFinding}
        onClose={() => onSelectFinding(null)}
        title={selectedFinding ? `${selectedFinding.finding_uid}: ${selectedFinding.title}` : "Finding Detail"}
        subtitle="Forensic evidence trace & authorization regression triage"
        width="lg"
      >
        {selectedFinding && (
          <div className="space-y-6">
            {/* Header Status & Severity */}
            <div className="flex items-center justify-between p-4 bg-brand-bg rounded-2xl border border-brand-border">
              <div className="flex items-center gap-2">
                <Badge variant={getSeverityBadgeVariant(selectedFinding.severity)} size="md">
                  {selectedFinding.severity}
                </Badge>
                <Badge variant={getTriageBadgeVariant(selectedFinding.triage_outcome)} size="md">
                  {selectedFinding.triage_outcome}
                </Badge>
              </div>
              <span className="text-xs font-mono text-brand-muted">
                {new Date(selectedFinding.created_at).toLocaleString()}
              </span>
            </div>

            {/* Workflow Status Controls */}
            <div className="card-soft-3d p-4 bg-white">
              <div className="flex items-center justify-between mb-3">
                <span className="text-xs font-bold uppercase tracking-wider text-brand-muted">
                  Workflow Status: <strong className="text-brand-primary font-mono">{selectedFinding.workflow_status || "open"}</strong>
                </span>
                <span className="text-[11px] text-brand-muted">Change Status:</span>
              </div>
              <div className="flex flex-wrap gap-2">
                {["open", "under_review", "confirmed_bug", "fixed", "dismissed_intended"].map((status) => (
                  <button
                    key={status}
                    type="button"
                    disabled={updatingStatus}
                    onClick={() => handleStatusChange(status)}
                    className={`px-3 py-1.5 rounded-lg text-xs font-mono font-medium border transition-all ${
                      (selectedFinding.workflow_status || "open") === status
                        ? "bg-brand-primary text-white border-brand-primary shadow-soft-sm"
                        : "bg-brand-bg text-brand-muted border-brand-border hover:text-brand-text hover:bg-white"
                    }`}
                  >
                    {status}
                  </button>
                ))}
              </div>
            </div>

            {/* Route Transition Visual */}
            <div className="p-4 bg-brand-bg rounded-2xl border border-brand-border space-y-3">
              <div className="text-xs font-bold uppercase tracking-wider text-brand-muted">
                Endpoint Transition Map
              </div>
              <div className="flex items-center justify-between text-xs font-mono bg-white p-3 rounded-xl border border-brand-border">
                <span className="text-brand-text">{selectedFinding.original_route}</span>
                <ArrowRight className="w-4 h-4 text-brand-critical stroke-[2.5]" />
                <span className="text-brand-critical font-bold">{selectedFinding.regressed_route || selectedFinding.original_route}</span>
              </div>
            </div>

            {/* Attack Evidence & Canary Leak Trace */}
            <div>
              <h4 className="text-xs font-bold uppercase tracking-wider text-brand-muted mb-2">
                Attack Witness & Observable Canary Leak Trace
              </h4>
              <CodeBlock
                code={
                  typeof selectedFinding.evidence === "object"
                    ? JSON.stringify(selectedFinding.evidence, null, 2)
                    : selectedFinding.evidence || "No raw evidence payload attached."
                }
                language="json"
              />
            </div>

            {/* Investigation Notes & Comment Thread */}
            <div className="space-y-3">
              <h4 className="text-xs font-bold uppercase tracking-wider text-brand-muted flex items-center gap-1.5">
                <MessageSquare className="w-3.5 h-3.5 text-brand-primary" />
                Security Team Investigation Notes ({comments.length})
              </h4>

              <div className="space-y-2 max-h-48 overflow-y-auto">
                {comments.length === 0 ? (
                  <div className="p-3 text-xs text-brand-muted italic bg-brand-bg rounded-xl border border-brand-border">
                    No investigation notes recorded yet.
                  </div>
                ) : (
                  comments.map((c, i) => (
                    <div key={c.id || i} className="p-3 bg-white rounded-xl border border-brand-border shadow-xs text-xs">
                      <div className="flex items-center justify-between text-[11px] text-brand-muted mb-1">
                        <span className="font-semibold text-brand-text">{c.author || "SecOps Analyst"}</span>
                        <span>{new Date(c.created_at).toLocaleString()}</span>
                      </div>
                      <p className="text-brand-text">{c.comment || c.content}</p>
                    </div>
                  ))
                )}
              </div>

              <form onSubmit={handleAddComment} className="flex gap-2">
                <input
                  type="text"
                  placeholder="Add an investigation note..."
                  value={commentText}
                  onChange={(e) => setCommentText(e.target.value)}
                  className="flex-1 text-xs rounded-xl border border-brand-border bg-white px-3 py-2 text-brand-text focus:outline-hidden focus:ring-2 focus:ring-brand-primary"
                />
                <Button
                  type="submit"
                  size="sm"
                  variant="primary"
                  loading={submittingComment}
                  icon={<Send className="w-3.5 h-3.5" />}
                >
                  Post
                </Button>
              </form>
            </div>

            {/* Audit Trail Timeline */}
            <div className="space-y-2">
              <h4 className="text-xs font-bold uppercase tracking-wider text-brand-muted flex items-center gap-1.5">
                <History className="w-3.5 h-3.5 text-brand-secondary" />
                Audit Trail Timeline
              </h4>
              <div className="bg-brand-bg rounded-xl p-3 border border-brand-border text-xs space-y-2 max-h-40 overflow-y-auto">
                {auditTrail.length === 0 ? (
                  <div className="text-brand-muted italic text-[11px]">No audit events logged.</div>
                ) : (
                  auditTrail.map((a, i) => (
                    <div key={a.id || i} className="flex items-center justify-between text-[11px] border-b border-brand-border/40 pb-1.5 last:border-b-0">
                      <span className="font-mono text-brand-text font-medium">{a.action || a.event}</span>
                      <span className="text-brand-muted">{new Date(a.created_at).toLocaleString()}</span>
                    </div>
                  ))
                )}
              </div>
            </div>

            {/* Navigate to Content-Addressed Evidence */}
            {onNavigateToEvidence && (
              <Button
                variant="outline"
                className="w-full text-xs shadow-soft-sm"
                icon={<ExternalLink className="w-3.5 h-3.5 text-brand-primary" />}
                onClick={() => {
                  onNavigateToEvidence(selectedFinding.id);
                  onSelectFinding(null);
                }}
              >
                Inspect Content-Addressed Evidence Record in Vault
              </Button>
            )}
          </div>
        )}
      </Drawer>
    </div>
  );
};
