import React, { useState, useMemo } from "react";
import {
  GitBranch,
  Plus,
  Tag,
  CheckCircle2,
  Clock,
  ArrowRight,
  GitCommit,
  Network,
  FileCode,
  SlidersHorizontal,
  ChevronRight,
  AlertCircle,
  Eye,
} from "lucide-react";
import { Project, Release } from "../types";
import { api } from "../services/api";
import {
  Button,
  Card,
  Badge,
  Modal,
  Select,
  Input,
  EmptyState,
  StatCard,
  CodeBlock,
  DataTable,
  ColumnDef,
} from "../components/ui";
import { useToast } from "../components/ui/Toast";

interface ReleasesPageProps {
  selectedProject: Project | null;
  releases: Release[];
  onRefresh: () => void;
}

export const ReleasesPage: React.FC<ReleasesPageProps> = ({
  selectedProject,
  releases,
  onRefresh,
}) => {
  const { addToast } = useToast();
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [selectedRelease, setSelectedRelease] = useState<Release | null>(null);

  // Release comparison state
  const [compareSourceId, setCompareSourceId] = useState<string>("");
  const [compareTargetId, setCompareTargetId] = useState<string>("");

  const [formData, setFormData] = useState({
    version: "",
    tag: "",
    commit_hash: "",
    role: "later" as Release["role"],
    config: "{}",
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedProject) return;
    setLoading(true);
    setError(null);
    try {
      let parsedCfg = {};
      try {
        parsedCfg = JSON.parse(formData.config);
      } catch (_) {
        throw new Error("Invalid JSON in release configuration");
      }
      await api.createRelease(selectedProject.id, {
        version: formData.version,
        tag: formData.tag || `v${formData.version}`,
        commit_hash: formData.commit_hash,
        role: formData.role,
        config: parsedCfg,
      });
      addToast({
        title: "Release Candidate Registered",
        description: `Release ${formData.version} (${formData.role}) added successfully.`,
        type: "success",
      });
      setIsModalOpen(false);
      setFormData({ version: "", tag: "", commit_hash: "", role: "later", config: "{}" });
      onRefresh();
    } catch (err: any) {
      setError(err.message || "Failed to create release");
    } finally {
      setLoading(false);
    }
  };

  const getRoleBadge = (role: Release["role"]) => {
    switch (role) {
      case "vulnerable":
        return <Badge variant="critical">VULNERABLE BASELINE</Badge>;
      case "fixed":
        return <Badge variant="success">FIXED REFERENCE</Badge>;
      case "later":
        return <Badge variant="primary">LATER CANDIDATE</Badge>;
      case "intermediate":
        return <Badge variant="subtle">INTERMEDIATE</Badge>;
      default:
        return <Badge variant="neutral">{String(role).toUpperCase()}</Badge>;
    }
  };

  // Compare releases resolution
  const sourceRelease = useMemo(
    () => releases.find((r) => r.id === compareSourceId),
    [releases, compareSourceId]
  );
  const targetRelease = useMemo(
    () => releases.find((r) => r.id === compareTargetId),
    [releases, compareTargetId]
  );

  const columns: ColumnDef<Release>[] = [
    {
      key: "version",
      header: "Version & Tag",
      render: (rel) => (
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-brand-primary/10 text-brand-primary flex items-center justify-center font-bold text-xs">
            <Tag className="w-4 h-4" />
          </div>
          <div>
            <span className="font-semibold text-sm text-brand-text block">{rel.version}</span>
            <span className="text-[11px] text-brand-muted font-mono block">tag: {rel.tag}</span>
          </div>
        </div>
      ),
    },
    {
      key: "role",
      header: "Topology Role",
      render: (rel) => getRoleBadge(rel.role),
    },
    {
      key: "commit",
      header: "Commit Hash",
      render: (rel) =>
        rel.commit_hash ? (
          <span className="font-mono text-xs px-2 py-0.5 rounded bg-brand-bg border border-brand-border text-brand-text">
            {rel.commit_hash.substring(0, 8)}
          </span>
        ) : (
          <span className="text-xs text-brand-muted italic">N/A</span>
        ),
    },
    {
      key: "routes",
      header: "Introspected Routes",
      render: (rel) => (
        <div className="flex items-center gap-1.5 text-xs text-brand-text">
          <Network className="w-3.5 h-3.5 text-brand-muted" />
          <span className="font-mono font-semibold">{rel.route_count || 0}</span>
          <span className="text-brand-muted">endpoints</span>
        </div>
      ),
    },
    {
      key: "status",
      header: "Status",
      render: (rel) => (
        <div className="flex items-center gap-1.5 text-xs text-brand-success font-medium">
          <CheckCircle2 className="w-3.5 h-3.5" />
          <span className="capitalize">{rel.status || "Indexed"}</span>
        </div>
      ),
    },
    {
      key: "actions",
      header: "Inspection",
      className: "text-right",
      render: (rel) => (
        <Button
          variant="outline"
          size="xs"
          icon={<Eye className="w-3 h-3" />}
          onClick={() => setSelectedRelease(rel)}
        >
          View Spec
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
            Release Topologies — {selectedProject?.name || "All Applications"}
          </h1>
          <p className="text-sm text-brand-muted mt-1">
            Track vulnerable, fixed, and candidate release snapshots with Git commit lineage and authorization policy provenance.
          </p>
        </div>
        <Button
          variant="primary"
          icon={<Plus className="w-4 h-4" />}
          onClick={() => setIsModalOpen(true)}
          disabled={!selectedProject}
        >
          Register Release
        </Button>
      </div>

      {/* KPI Stats */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          title="Total Releases"
          value={releases.length}
          icon={<GitBranch className="w-5 h-5" />}
          variant="primary"
        />
        <StatCard
          title="Vulnerable Baselines"
          value={releases.filter((r) => r.role === "vulnerable").length}
          icon={<AlertCircle className="w-5 h-5" />}
          variant="critical"
        />
        <StatCard
          title="Fixed References"
          value={releases.filter((r) => r.role === "fixed").length}
          icon={<CheckCircle2 className="w-5 h-5" />}
          variant="success"
        />
        <StatCard
          title="Candidates Analyzed"
          value={releases.filter((r) => r.role === "later").length}
          icon={<Clock className="w-5 h-5" />}
          variant="neutral"
        />
      </div>

      {/* Release Timeline Progression */}
      {releases.length > 0 && (
        <Card
          title="Release Lineage Timeline"
          subtitle="Sequential progression from vulnerable baseline to candidate releases"
        >
          <div className="relative pt-2 pb-4 overflow-x-auto">
            <div className="flex items-center gap-4 min-w-[650px]">
              {releases.map((rel, idx) => (
                <React.Fragment key={rel.id}>
                  <div className="flex-1 bg-brand-bg border border-brand-border rounded-xl p-3.5 shadow-xs hover:border-brand-primary/40 transition-colors">
                    <div className="flex items-center justify-between mb-2">
                      <span className="font-bold text-sm text-brand-text font-mono">
                        {rel.version}
                      </span>
                      {getRoleBadge(rel.role)}
                    </div>
                    <div className="space-y-1 text-xs text-brand-muted">
                      <div className="flex items-center gap-1 font-mono text-[11px]">
                        <GitCommit className="w-3 h-3 text-brand-muted flex-shrink-0" />
                        <span>{rel.commit_hash?.substring(0, 8) || "N/A"}</span>
                      </div>
                      <div className="flex items-center gap-1">
                        <Network className="w-3 h-3 text-brand-muted flex-shrink-0" />
                        <span>{rel.route_count || 0} routes</span>
                      </div>
                    </div>
                  </div>
                  {idx < releases.length - 1 && (
                    <div className="flex items-center justify-center text-brand-muted flex-shrink-0">
                      <ArrowRight className="w-5 h-5" />
                    </div>
                  )}
                </React.Fragment>
              ))}
            </div>
          </div>
        </Card>
      )}

      {/* Side-by-side Release Comparison Tool */}
      {releases.length >= 2 && (
        <Card
          title="Release Delta & Comparison Inspector"
          subtitle="Compare route counts, policy models, and commit intervals between two release snapshots"
        >
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
            <Select
              label="Baseline Release (Reference)"
              value={compareSourceId}
              onChange={(e) => setCompareSourceId(e.target.value)}
              options={[
                { label: "-- Select Baseline Release --", value: "" },
                ...releases.map((r) => ({
                  label: `${r.version} (${r.role}) - ${r.commit_hash?.substring(0, 7) || "no-hash"}`,
                  value: r.id,
                })),
              ]}
            />
            <Select
              label="Target Release (Candidate)"
              value={compareTargetId}
              onChange={(e) => setCompareTargetId(e.target.value)}
              options={[
                { label: "-- Select Target Release --", value: "" },
                ...releases.map((r) => ({
                  label: `${r.version} (${r.role}) - ${r.commit_hash?.substring(0, 7) || "no-hash"}`,
                  value: r.id,
                })),
              ]}
            />
          </div>

          {sourceRelease && targetRelease ? (
            <div className="bg-brand-bg rounded-xl p-4 border border-brand-border">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-center">
                <div className="bg-brand-surface p-3 rounded-lg border border-brand-border">
                  <span className="text-xs text-brand-muted uppercase font-semibold">Route Delta</span>
                  <div className="text-lg font-bold font-mono text-brand-text mt-1">
                    {(targetRelease.route_count || 0) - (sourceRelease.route_count || 0) > 0 ? "+" : ""}
                    {(targetRelease.route_count || 0) - (sourceRelease.route_count || 0)} routes
                  </div>
                  <span className="text-[11px] text-brand-muted">
                    {sourceRelease.route_count || 0} → {targetRelease.route_count || 0}
                  </span>
                </div>

                <div className="bg-brand-surface p-3 rounded-lg border border-brand-border">
                  <span className="text-xs text-brand-muted uppercase font-semibold">Topology Transition</span>
                  <div className="flex items-center justify-center gap-2 mt-1">
                    <span className="text-xs font-semibold">{sourceRelease.role.toUpperCase()}</span>
                    <ChevronRight className="w-3.5 h-3.5 text-brand-muted" />
                    <span className="text-xs font-semibold text-brand-primary">
                      {targetRelease.role.toUpperCase()}
                    </span>
                  </div>
                  <span className="text-[11px] text-brand-muted">SRE Candidate Pair</span>
                </div>

                <div className="bg-brand-surface p-3 rounded-lg border border-brand-border">
                  <span className="text-xs text-brand-muted uppercase font-semibold">Git Commit Distance</span>
                  <div className="text-sm font-mono font-bold text-brand-text mt-1 truncate">
                    {sourceRelease.commit_hash?.substring(0, 7)}..{targetRelease.commit_hash?.substring(0, 7)}
                  </div>
                  <span className="text-[11px] text-brand-success font-medium">Bisection Ready</span>
                </div>
              </div>
            </div>
          ) : (
            <div className="text-center py-4 text-xs text-brand-muted bg-brand-bg rounded-xl border border-dashed border-brand-border">
              Select both a baseline and a target release above to inspect architectural deltas.
            </div>
          )}
        </Card>
      )}

      {/* Releases Table */}
      {releases.length === 0 ? (
        <EmptyState
          icon={<GitBranch className="w-10 h-10" />}
          title="No releases registered"
          description={
            selectedProject
              ? `Project "${selectedProject.name}" has no registered releases yet. Add vulnerable, fixed, and target releases to begin analysis.`
              : "Select a project to view and manage its registered release snapshots."
          }
          actionLabel={selectedProject ? "Register Release" : undefined}
          onAction={selectedProject ? () => setIsModalOpen(true) : undefined}
        />
      ) : (
        <DataTable columns={columns} data={releases} keyExtractor={(r) => r.id} />
      )}

      {/* Inspect Release Config Modal */}
      {selectedRelease && (
        <Modal
          isOpen={true}
          onClose={() => setSelectedRelease(null)}
          title={`Release Specification: ${selectedRelease.version}`}
          subtitle={`Topology Role: ${selectedRelease.role.toUpperCase()} | Tag: ${selectedRelease.tag}`}
          maxWidth="lg"
        >
          <div className="space-y-4">
            <div>
              <div className="flex items-center justify-between mb-2">
                <h4 className="text-xs font-semibold text-brand-text">
                  Release Configuration JSON & Policy Declarations
                </h4>
                <span className="text-[11px] font-mono text-brand-muted">
                  Commit: {selectedRelease.commit_hash || "N/A"}
                </span>
              </div>
              <CodeBlock
                code={
                  typeof selectedRelease.config === "string"
                    ? selectedRelease.config
                    : JSON.stringify(selectedRelease.config || {}, null, 2)
                }
                language="json"
              />
            </div>

            <div className="p-3.5 rounded-lg bg-brand-primary/5 border border-brand-primary/20 text-xs text-brand-text space-y-1">
              <span className="font-bold text-brand-primary">Provenance Semantic Context:</span>
              <p className="text-[11px] leading-relaxed text-brand-muted">
                {selectedRelease.role === "vulnerable"
                  ? "Baseline release where authorization guard was flawed, missing, or permitted unauthorized principals."
                  : selectedRelease.role === "fixed"
                  ? "Reference fix release establishing the witness flip-set (strictly denies unauthorized requests and sets oracle expected status)."
                  : "Later candidate release subject to semantic route equivalence (SRE) and policy evolution triage."}
              </p>
            </div>
          </div>
        </Modal>
      )}

      {/* Register Release Modal */}
      <Modal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        title="Register Release Snapshot"
        subtitle={`Adding release topology to project: ${selectedProject?.name}`}
        maxWidth="lg"
      >
        <form onSubmit={handleSubmit} className="space-y-4">
          {error && (
            <div className="p-3 rounded-lg bg-brand-critical/10 border border-brand-critical/20 text-brand-critical text-xs">
              {error}
            </div>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <Input
              label="Version *"
              placeholder="e.g. 1.2.0"
              value={formData.version}
              onChange={(e) => setFormData({ ...formData, version: e.target.value })}
              required
              helperText="SemVer format recommended."
            />

            <Input
              label="Git Tag (Optional)"
              placeholder="e.g. v1.2.0"
              value={formData.tag}
              onChange={(e) => setFormData({ ...formData, tag: e.target.value })}
              helperText="Matching repository release tag."
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <Select
              label="Release Role *"
              value={formData.role}
              onChange={(e) => setFormData({ ...formData, role: e.target.value as Release["role"] })}
              options={[
                { label: "Later Release (Candidate)", value: "later" },
                { label: "Fixed Release (Reference)", value: "fixed" },
                { label: "Vulnerable Release (Baseline)", value: "vulnerable" },
                { label: "Intermediate Release", value: "intermediate" },
              ]}
              helperText="Role in regression detection pipeline."
            />

            <Input
              label="Commit Hash"
              placeholder="e.g. 7c9d0e2"
              value={formData.commit_hash}
              onChange={(e) => setFormData({ ...formData, commit_hash: e.target.value })}
              helperText="Git SHA for bisection and blame localization."
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-brand-text mb-1">
              Configuration JSON (ReleaseSpec parameters)
            </label>
            <textarea
              rows={4}
              value={formData.config}
              onChange={(e) => setFormData({ ...formData, config: e.target.value })}
              placeholder='{ "env": { "DEBUG": "false" } }'
              className="w-full text-xs font-mono px-3 py-2 rounded-lg border border-brand-border bg-brand-surface text-brand-text focus:ring-2 focus:ring-brand-primary focus:outline-none"
            />
          </div>

          <div className="pt-3 border-t border-brand-border flex justify-end gap-2">
            <Button variant="outline" type="button" onClick={() => setIsModalOpen(false)}>
              Cancel
            </Button>
            <Button variant="primary" type="submit" loading={loading}>
              Register Release
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
