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
  Sparkles,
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
  CodeBlock,
  DataTable,
  ColumnDef,
} from "../components/ui";
import { useToast } from "../components/ui/Toast";
import { Icon3D } from "../components/icons3d/Icon3D";
import { ComparisonBar } from "../components/charts/ComparisonBar";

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
          <span className="font-mono text-xs px-2 py-0.5 rounded-lg bg-brand-bg border border-brand-border text-brand-text">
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
      {/* Header with 3D Icon & Context */}
      <div className="relative overflow-hidden rounded-2xl bg-white p-6 shadow-3d border border-brand-border">
        <div className="absolute top-0 right-0 -mt-8 -mr-8 w-64 h-64 bg-gradient-to-bl from-brand-secondary/10 via-brand-primary/5 to-transparent rounded-full blur-2xl pointer-events-none" />

        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="flex items-start sm:items-center gap-4">
            <div className="flex-shrink-0 p-2.5 rounded-2xl bg-gradient-to-br from-brand-soft-purple to-white shadow-soft-sm border border-brand-border">
              <Icon3D name="releases" size={44} />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-2xl font-bold tracking-tight text-brand-text">
                  Release Topologies — {selectedProject?.name || "All Applications"}
                </h1>
                <span className="px-2.5 py-0.5 rounded-full text-[11px] font-bold uppercase tracking-wider bg-brand-soft-purple text-brand-secondary border border-brand-secondary/20">
                  {releases.length} Versions
                </span>
              </div>
              <p className="text-sm text-brand-muted mt-1 max-w-2xl">
                Track vulnerable, fixed, and candidate release snapshots with Git commit lineage and authorization policy provenance.
              </p>
            </div>
          </div>

          <Button
            variant="primary"
            icon={<Plus className="w-4 h-4" />}
            onClick={() => setIsModalOpen(true)}
            disabled={!selectedProject}
            className="shadow-glow flex-shrink-0"
          >
            Register Release
          </Button>
        </div>
      </div>

      {/* KPI Stats with 3D Icons */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="card-soft-3d p-4 flex items-center justify-between">
          <div>
            <div className="text-[11px] uppercase font-bold tracking-wider text-brand-muted">Total Releases</div>
            <div className="text-2xl font-black text-brand-text mt-1">{releases.length}</div>
            <div className="text-xs text-brand-primary font-medium mt-0.5">Topological Snapshots</div>
          </div>
          <Icon3D name="releases" size={38} />
        </div>

        <div className="card-soft-3d p-4 flex items-center justify-between">
          <div>
            <div className="text-[11px] uppercase font-bold tracking-wider text-brand-muted">Vulnerable Baselines</div>
            <div className="text-2xl font-black text-brand-critical mt-1">
              {(releases || []).filter((r) => r?.role === "vulnerable").length}
            </div>
            <div className="text-xs text-brand-muted font-medium mt-0.5">Flawed Reference Points</div>
          </div>
          <Icon3D name="shield" size={38} />
        </div>

        <div className="card-soft-3d p-4 flex items-center justify-between">
          <div>
            <div className="text-[11px] uppercase font-bold tracking-wider text-brand-muted">Fixed References</div>
            <div className="text-2xl font-black text-brand-success mt-1">
              {(releases || []).filter((r) => r?.role === "fixed").length}
            </div>
            <div className="text-xs text-brand-muted font-medium mt-0.5">Authoritative Fixes</div>
          </div>
          <Icon3D name="sparkle" size={38} />
        </div>

        <div className="card-soft-3d p-4 flex items-center justify-between">
          <div>
            <div className="text-[11px] uppercase font-bold tracking-wider text-brand-muted">Candidates Analyzed</div>
            <div className="text-2xl font-black text-brand-text mt-1">
              {(releases || []).filter((r) => r?.role === "later").length}
            </div>
            <div className="text-xs text-brand-secondary font-medium mt-0.5">Under SRE Evaluation</div>
          </div>
          <Icon3D name="timeline" size={38} />
        </div>
      </div>

      {/* Release Timeline Progression */}
      {releases.length > 0 && (
        <div className="card-soft-3d p-6">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-base font-bold text-brand-text">Release Lineage Timeline</h2>
              <p className="text-xs text-brand-muted">Sequential progression from vulnerable baseline to candidate releases</p>
            </div>
            <span className="text-xs font-mono font-medium text-brand-muted bg-brand-bg px-2.5 py-1 rounded-lg border border-brand-border">
              {releases.length} nodes in graph
            </span>
          </div>

          <div className="relative pt-2 pb-4 overflow-x-auto">
            <div className="flex items-center gap-4 min-w-[650px]">
              {releases.map((rel, idx) => (
                <React.Fragment key={rel.id}>
                  <div className="flex-1 bg-white border border-brand-border rounded-2xl p-4 shadow-soft-sm hover:border-brand-primary/40 hover:shadow-card-hover transition-all duration-200">
                    <div className="flex items-center justify-between mb-2.5">
                      <span className="font-bold text-sm text-brand-text font-mono">
                        {rel.version}
                      </span>
                      {getRoleBadge(rel.role)}
                    </div>
                    <div className="space-y-1.5 text-xs text-brand-muted">
                      <div className="flex items-center gap-1.5 font-mono text-[11px] bg-brand-bg px-2 py-1 rounded-md">
                        <GitCommit className="w-3.5 h-3.5 text-brand-muted flex-shrink-0" />
                        <span className="truncate">{rel.commit_hash?.substring(0, 8) || "N/A"}</span>
                      </div>
                      <div className="flex items-center justify-between pt-1">
                        <span className="text-[11px] text-brand-muted">Introspected routes:</span>
                        <span className="font-mono font-bold text-brand-text">{rel.route_count || 0}</span>
                      </div>
                    </div>
                  </div>
                  {idx < releases.length - 1 && (
                    <div className="flex items-center justify-center text-brand-secondary flex-shrink-0">
                      <ArrowRight className="w-5 h-5 stroke-[2.5]" />
                    </div>
                  )}
                </React.Fragment>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Side-by-side Release Comparison Tool with ComparisonBar */}
      {releases.length >= 2 && (
        <div className="card-soft-3d p-6">
          <div className="mb-4">
            <h2 className="text-base font-bold text-brand-text">Release Delta & Comparison Inspector</h2>
            <p className="text-xs text-brand-muted">Compare route counts, policy models, and commit intervals between two release snapshots</p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-5">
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
            <div className="bg-brand-bg rounded-2xl p-5 border border-brand-border space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-center">
                <div className="bg-white p-4 rounded-xl border border-brand-border shadow-soft-sm">
                  <span className="text-[11px] text-brand-muted uppercase font-bold tracking-wider">Route Delta</span>
                  <div className="text-xl font-black font-mono text-brand-text mt-1">
                    {(targetRelease.route_count || 0) - (sourceRelease.route_count || 0) > 0 ? "+" : ""}
                    {(targetRelease.route_count || 0) - (sourceRelease.route_count || 0)} routes
                  </div>
                  <span className="text-xs text-brand-muted mt-0.5 block">
                    {sourceRelease.route_count || 0} → {targetRelease.route_count || 0}
                  </span>
                </div>

                <div className="bg-white p-4 rounded-xl border border-brand-border shadow-soft-sm">
                  <span className="text-[11px] text-brand-muted uppercase font-bold tracking-wider">Topology Transition</span>
                  <div className="flex items-center justify-center gap-2 mt-2">
                    <span className="text-xs font-bold text-brand-text">{(sourceRelease?.role || "").toUpperCase()}</span>
                    <ChevronRight className="w-4 h-4 text-brand-secondary" />
                    <span className="text-xs font-bold text-brand-primary">
                      {(targetRelease?.role || "").toUpperCase()}
                    </span>
                  </div>
                  <span className="text-xs text-brand-muted mt-1 block">SRE Candidate Pair</span>
                </div>

                <div className="bg-white p-4 rounded-xl border border-brand-border shadow-soft-sm">
                  <span className="text-[11px] text-brand-muted uppercase font-bold tracking-wider">Git Commit Distance</span>
                  <div className="text-sm font-mono font-bold text-brand-text mt-2 truncate">
                    {sourceRelease.commit_hash?.substring(0, 7)}..{targetRelease.commit_hash?.substring(0, 7)}
                  </div>
                  <span className="text-xs text-brand-success font-semibold mt-1 block">Bisection Ready</span>
                </div>
              </div>

              {/* Visual Invariant Comparison Bar */}
              <div className="bg-white p-4 rounded-xl border border-brand-border shadow-soft-sm">
                <ComparisonBar
                  label="Introspected Endpoints Delta"
                  baseline={sourceRelease.route_count || 0}
                  candidate={targetRelease.route_count || 0}
                  max={Math.max((sourceRelease.route_count || 1), (targetRelease.route_count || 1)) * 1.3}
                  baselineLabel={`v${sourceRelease.version} (${sourceRelease.role})`}
                  candidateLabel={`v${targetRelease.version} (${targetRelease.role})`}
                />
              </div>
            </div>
          ) : (
            <div className="text-center py-6 text-xs text-brand-muted bg-brand-bg rounded-2xl border border-dashed border-brand-border">
              Select both a baseline and a candidate release above to inspect architectural deltas and commit distance.
            </div>
          )}
        </div>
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
        <div className="bg-white rounded-2xl shadow-soft-sm border border-brand-border overflow-hidden">
          <DataTable columns={columns} data={releases} keyExtractor={(r) => r.id} />
        </div>
      )}

      {/* Inspect Release Config Modal */}
      {selectedRelease && (
        <Modal
          isOpen={true}
          onClose={() => setSelectedRelease(null)}
          title={`Release Specification: ${selectedRelease.version}`}
          subtitle={`Topology Role: ${(selectedRelease?.role || "").toUpperCase()} | Tag: ${selectedRelease.tag || "N/A"}`}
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

            <div className="p-3.5 rounded-xl bg-brand-soft-blue border border-brand-primary/20 text-xs text-brand-text space-y-1">
              <span className="font-bold text-brand-primary">Provenance Semantic Context:</span>
              <p className="text-[11px] leading-relaxed text-brand-muted">
                {selectedRelease.role === "vulnerable"
                  ? "Baseline release where authorization guard was flawed, missing, or permitted unauthorized principals."
                  : selectedRelease.role === "fixed"
                  ? "Authoritative reference release demonstrating intended authorization guard after vulnerability remediation."
                  : "Release candidate undergoing automated Semantic Route Equivalence mapping and Policy Evolution Triage."}
              </p>
            </div>
          </div>
        </Modal>
      )}

      {/* Register Release Modal */}
      <Modal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        title="Register Release Candidate"
        subtitle={`Application: ${selectedProject?.name || "Selected App"}`}
        size="md"
      >
        <form onSubmit={handleSubmit} className="space-y-4">
          {error && (
            <div className="p-3 text-xs bg-brand-soft-red text-brand-critical rounded-xl border border-brand-critical/20 font-medium">
              {error}
            </div>
          )}

          <div>
            <label className="block text-xs font-bold uppercase tracking-wider text-brand-text mb-1">
              Release Version *
            </label>
            <Input
              placeholder="e.g. 1.2.0"
              value={formData.version}
              onChange={(e) => setFormData({ ...formData, version: e.target.value })}
              required
            />
          </div>

          <div>
            <label className="block text-xs font-bold uppercase tracking-wider text-brand-text mb-1">
              Git Tag
            </label>
            <Input
              placeholder="e.g. v1.2.0"
              value={formData.tag}
              onChange={(e) => setFormData({ ...formData, tag: e.target.value })}
            />
          </div>

          <div>
            <label className="block text-xs font-bold uppercase tracking-wider text-brand-text mb-1">
              Commit Hash
            </label>
            <Input
              placeholder="e.g. 7f8a9c2d..."
              value={formData.commit_hash}
              onChange={(e) => setFormData({ ...formData, commit_hash: e.target.value })}
            />
          </div>

          <div>
            <label className="block text-xs font-bold uppercase tracking-wider text-brand-text mb-1">
              Topology Role
            </label>
            <Select
              value={formData.role}
              onChange={(e) => setFormData({ ...formData, role: e.target.value as Release["role"] })}
              options={[
                { label: "Later Candidate (Analysis Target)", value: "later" },
                { label: "Vulnerable Baseline (Flawed Release)", value: "vulnerable" },
                { label: "Fixed Reference (Remediated Release)", value: "fixed" },
                { label: "Intermediate (Bisection Candidate)", value: "intermediate" },
              ]}
            />
          </div>

          <div>
            <label className="block text-xs font-bold uppercase tracking-wider text-brand-text mb-1">
              Release Configuration JSON
            </label>
            <textarea
              className="w-full text-xs font-mono rounded-xl border border-brand-border bg-white p-3 text-brand-text focus:outline-hidden focus:ring-2 focus:ring-brand-primary"
              rows={4}
              value={formData.config}
              onChange={(e) => setFormData({ ...formData, config: e.target.value })}
            />
          </div>

          <div className="flex justify-end gap-2.5 pt-4 border-t border-brand-border">
            <Button
              type="button"
              variant="outline"
              onClick={() => setIsModalOpen(false)}
            >
              Cancel
            </Button>
            <Button
              type="submit"
              variant="primary"
              loading={loading}
            >
              Register Candidate
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
