import React, { useState, useMemo } from "react";
import {
  FolderGit2,
  Plus,
  ExternalLink,
  Trash2,
  GitBranch,
  Network,
  ShieldAlert,
  LayoutGrid,
  List,
  CheckCircle2,
  ArrowRight,
  Search,
  Globe,
  Layers,
  Sparkles,
} from "lucide-react";
import { Project } from "../types";
import { api } from "../services/api";
import { OnboardingWizardModal } from "../components/onboarding/OnboardingWizardModal";
import {
  Button,
  Card,
  Badge,
  Modal,
  SearchInput,
  Select,
  Input,
  EmptyState,
  StatCard,
  ConfirmDialog,
  DataTable,
  ColumnDef,
} from "../components/ui";
import { useToast } from "../components/ui/Toast";
import { Icon3D } from "../components/icons3d/Icon3D";
import { CircularProgress } from "../components/charts/CircularProgress";

interface ProjectsPageProps {
  projects: Project[];
  onRefresh: () => void;
  onSelectProject: (p: Project) => void;
}

export const ProjectsPage: React.FC<ProjectsPageProps> = ({
  projects,
  onRefresh,
  onSelectProject,
}) => {
  const { addToast } = useToast();
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [isOnboardingOpen, setIsOnboardingOpen] = useState(false);
  const [deleteConfirm, setDeleteConfirm] = useState<{ id: string; name: string } | null>(null);
  const [viewMode, setViewMode] = useState<"grid" | "table">("grid");
  const [searchQuery, setSearchQuery] = useState("");
  const [frameworkFilter, setFrameworkFilter] = useState("all");

  const [formData, setFormData] = useState({
    name: "",
    slug: "",
    framework: "flask",
    description: "",
    repo_url: "",
  });
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Filtered projects
  const filteredProjects = useMemo(() => {
    const q = (searchQuery || "").toLowerCase();
    const fwFilter = (frameworkFilter || "all").toLowerCase();
    return projects.filter((p) => {
      const matchesSearch =
        !q ||
        (p.name || "").toLowerCase().includes(q) ||
        (p.slug && p.slug.toLowerCase().includes(q)) ||
        (p.description && p.description.toLowerCase().includes(q));
      const matchesFramework =
        fwFilter === "all" || (p.framework || "").toLowerCase() === fwFilter;
      return matchesSearch && matchesFramework;
    });
  }, [projects, searchQuery, frameworkFilter]);

  // Aggregate stats
  const totalReleases = useMemo(
    () => projects.reduce((acc, p) => acc + (p.release_count || 0), 0),
    [projects]
  );
  const totalRoutes = useMemo(
    () => projects.reduce((acc, p) => acc + (p.route_count || 0), 0),
    [projects]
  );
  const totalFindings = useMemo(
    () => projects.reduce((acc, p) => acc + (p.findings_count || 0), 0),
    [projects]
  );

  // Framework counts
  const frameworkCounts = useMemo(() => {
    const counts: Record<string, number> = { flask: 0, django: 0, fastapi: 0, express: 0 };
    projects.forEach((p) => {
      const fw = (p.framework || "").toLowerCase();
      if (counts[fw] !== undefined) counts[fw]++;
      else counts[fw] = 1;
    });
    return counts;
  }, [projects]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!formData.name.trim()) {
      setError("Project name is required.");
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      await api.createProject(formData);
      addToast({
        title: "Project Registered",
        description: `Successfully registered application "${formData.name}".`,
        type: "success",
      });
      setIsModalOpen(false);
      setFormData({ name: "", slug: "", framework: "flask", description: "", repo_url: "" });
      onRefresh();
    } catch (err: any) {
      setError(err.message || "Failed to create project");
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async () => {
    if (!deleteConfirm) return;
    try {
      await api.deleteProject(deleteConfirm.id);
      addToast({
        title: "Project Deleted",
        description: `Removed project "${deleteConfirm.name}" and associated records.`,
        type: "info",
      });
      setDeleteConfirm(null);
      onRefresh();
    } catch (err: any) {
      addToast({
        title: "Delete Failed",
        description: err.message || "Failed to delete project",
        type: "critical",
      });
    }
  };

  const frameworkBadgeVariant = (fw: string) => {
    switch (fw.toLowerCase()) {
      case "flask":
        return "primary";
      case "django":
        return "secondary";
      case "fastapi":
        return "success";
      default:
        return "subtle";
    }
  };

  const columns: ColumnDef<Project>[] = [
    {
      key: "name",
      header: "Application Name",
      render: (p) => (
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-brand-primary/10 to-brand-secondary/10 border border-brand-primary/20 flex items-center justify-center font-bold text-xs text-brand-primary shadow-xs">
            {(p?.name || "P").charAt(0).toUpperCase()}
          </div>
          <div>
            <div
              className="font-semibold text-brand-text text-sm hover:text-brand-primary cursor-pointer transition-colors"
              onClick={() => onSelectProject(p)}
            >
              {p.name}
            </div>
            <div className="text-xs text-brand-muted font-mono">{p.slug || "no-slug"}</div>
          </div>
        </div>
      ),
    },
    {
      key: "framework",
      header: "Framework",
      render: (p) => (
        <Badge variant={frameworkBadgeVariant(p.framework)} size="sm">
          {(p?.framework || "").toUpperCase()}
        </Badge>
      ),
    },
    {
      key: "releases",
      header: "Releases",
      render: (p) => (
        <span className="font-mono text-sm text-brand-text font-medium">{p.release_count || 0}</span>
      ),
    },
    {
      key: "routes",
      header: "Monitored Routes",
      render: (p) => (
        <span className="font-mono text-sm text-brand-text font-medium">{p.route_count || 0}</span>
      ),
    },
    {
      key: "findings",
      header: "Findings",
      render: (p) => (
        <span
          className={`font-mono text-sm font-semibold ${(p.findings_count || 0) > 0 ? "text-brand-critical" : "text-brand-success"
            }`}
        >
          {p.findings_count || 0}
        </span>
      ),
    },
    {
      key: "actions",
      header: "Actions",
      className: "text-right",
      render: (p) => (
        <div className="flex items-center justify-end gap-2">
          <Button
            size="xs"
            variant="outline"
            onClick={() => onSelectProject(p)}
            icon={<ArrowRight className="w-3 h-3" />}
          >
            Select
          </Button>
          <Button
            size="xs"
            variant="ghost"
            onClick={() => setDeleteConfirm({ id: p.id, name: p.name })}
            className="text-brand-muted hover:text-brand-critical"
          >
            <Trash2 className="w-3.5 h-3.5" />
          </Button>
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      {/* Page Header with 3D Iconography & Telemetry */}
      <div className="relative overflow-hidden rounded-2xl bg-white p-6 shadow-3d border border-brand-border">
        <div className="absolute top-0 right-0 -mt-8 -mr-8 w-64 h-64 bg-gradient-to-bl from-brand-primary/10 via-brand-secondary/5 to-transparent rounded-full blur-2xl pointer-events-none" />

        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="flex items-start sm:items-center gap-4">
            <div className="flex-shrink-0 p-2.5 rounded-2xl bg-gradient-to-br from-brand-soft-blue to-white shadow-soft-sm border border-brand-border">
              <Icon3D name="applications" size={44} />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-2xl font-bold tracking-tight text-brand-text">
                  Monitored Application Repositories
                </h1>
                <span className="px-2.5 py-0.5 rounded-full text-[11px] font-bold uppercase tracking-wider bg-brand-soft-blue text-brand-primary border border-brand-primary/20">
                  {projects.length} Registered
                </span>
              </div>
              <p className="text-sm text-brand-muted mt-1 max-w-2xl">
                Manage target web application architectures, framework adapters, and release topologies for automated authorization regression verification.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2.5 flex-shrink-0">
            <Button
              variant="outline"
              icon={<Globe className="w-4 h-4 text-brand-secondary" />}
              onClick={() => setIsOnboardingOpen(true)}
              className="shadow-soft-sm border-brand-border hover:border-brand-secondary"
            >
              Onboard App (Wizard)
            </Button>
            <Button
              variant="primary"
              icon={<Plus className="w-4 h-4" />}
              onClick={() => setIsModalOpen(true)}
              className="shadow-glow"
            >
              Register Application
            </Button>
          </div>
        </div>
      </div>

      {/* KPI Stat Cards with 3D Icons & Progress Indicators */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="card-soft-3d p-4 flex items-center justify-between">
          <div>
            <div className="text-[11px] uppercase font-bold tracking-wider text-brand-muted">Monitored Apps</div>
            <div className="text-2xl font-black text-brand-text mt-1">{projects.length}</div>
            <div className="text-xs text-brand-secondary font-medium mt-0.5">Active Target Repos</div>
          </div>
          <Icon3D name="applications" size={38} />
        </div>

        <div className="card-soft-3d p-4 flex items-center justify-between">
          <div>
            <div className="text-[11px] uppercase font-bold tracking-wider text-brand-muted">Tracked Releases</div>
            <div className="text-2xl font-black text-brand-text mt-1">{totalReleases}</div>
            <div className="text-xs text-brand-muted font-medium mt-0.5">Version Lineages</div>
          </div>
          <Icon3D name="releases" size={38} />
        </div>

        <div className="card-soft-3d p-4 flex items-center justify-between">
          <div>
            <div className="text-[11px] uppercase font-bold tracking-wider text-brand-muted">Registered Routes</div>
            <div className="text-2xl font-black text-brand-text mt-1">{totalRoutes}</div>
            <div className="text-xs text-brand-success font-medium mt-0.5">Under Policy Guard</div>
          </div>
          <Icon3D name="routes" size={38} />
        </div>

        <div className="card-soft-3d p-4 flex items-center justify-between">
          <div>
            <div className="text-[11px] uppercase font-bold tracking-wider text-brand-muted">BAC Regressions</div>
            <div className={`text-2xl font-black mt-1 ${totalFindings > 0 ? "text-brand-critical" : "text-brand-success"}`}>
              {totalFindings}
            </div>
            <div className="text-xs text-brand-muted font-medium mt-0.5">
              {totalFindings > 0 ? "Flagged Violations" : "Zero Regressions"}
            </div>
          </div>
          <Icon3D name="shield" size={38} />
        </div>
      </div>

      {/* Filter and Control Bar */}
      <div className="bg-white rounded-2xl p-4 shadow-soft-sm border border-brand-border">
        <div className="flex flex-col md:flex-row items-stretch md:items-center justify-between gap-3">
          <div className="flex flex-1 flex-col sm:flex-row items-stretch sm:items-center gap-3">
            <div className="w-full sm:max-w-sm">
              <SearchInput
                placeholder="Search projects by name, slug or description..."
                value={searchQuery}
                onChange={setSearchQuery}
              />
            </div>
            <div className="w-full sm:w-48">
              <Select
                value={frameworkFilter}
                onChange={(e) => setFrameworkFilter(e.target.value)}
                options={[
                  { label: "All Frameworks", value: "all" },
                  { label: "Flask Adapters", value: "flask" },
                  { label: "Django Adapters", value: "django" },
                  { label: "FastAPI Adapters", value: "fastapi" },
                  { label: "Express / Node", value: "express" },
                ]}
              />
            </div>
          </div>

          <div className="flex items-center gap-2">
            <span className="text-xs text-brand-muted font-medium">
              Showing <strong className="text-brand-text">{filteredProjects.length}</strong> of {projects.length}
            </span>
            <div className="border-l border-brand-border h-4 mx-1" />
            <div className="flex items-center bg-brand-bg rounded-xl p-1 border border-brand-border">
              <button
                type="button"
                onClick={() => setViewMode("grid")}
                className={`p-1.5 rounded-lg text-xs transition-all ${viewMode === "grid"
                    ? "bg-white text-brand-primary shadow-soft-sm font-semibold"
                    : "text-brand-muted hover:text-brand-text"
                  }`}
                aria-label="Grid view"
              >
                <LayoutGrid className="w-4 h-4" />
              </button>
              <button
                type="button"
                onClick={() => setViewMode("table")}
                className={`p-1.5 rounded-lg text-xs transition-all ${viewMode === "table"
                    ? "bg-white text-brand-primary shadow-soft-sm font-semibold"
                    : "text-brand-muted hover:text-brand-text"
                  }`}
                aria-label="Table view"
              >
                <List className="w-4 h-4" />
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Projects Content: Grid or Table */}
      {filteredProjects.length === 0 ? (
        <EmptyState
          icon={<FolderGit2 className="w-10 h-10" />}
          title={searchQuery || frameworkFilter !== "all" ? "No matching projects" : "No projects registered yet"}
          description={
            searchQuery || frameworkFilter !== "all"
              ? "No monitored applications match your search filter. Try clearing your query or filter."
              : "Register your first web application target to start mapping endpoints and analyzing authorization policies."
          }
          actionLabel="Register Application"
          onAction={() => setIsModalOpen(true)}
        />
      ) : viewMode === "grid" ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {filteredProjects.map((proj) => (
            <div
              key={proj.id}
              className="card-soft-3d p-5 flex flex-col justify-between transition-all duration-300 hover:scale-[1.01]"
            >
              <div>
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-center gap-3">
                    <div className="w-12 h-12 rounded-2xl bg-gradient-to-br from-brand-primary/10 via-brand-secondary/5 to-white border border-brand-primary/20 flex items-center justify-center font-black text-brand-primary text-base shadow-soft-sm">
                      {((proj?.name || "PR").substring(0, 2)).toUpperCase()}
                    </div>
                    <div>
                      <h3
                        onClick={() => onSelectProject(proj)}
                        className="text-base font-bold text-brand-text hover:text-brand-primary cursor-pointer transition-colors"
                      >
                        {proj.name}
                      </h3>
                      <div className="flex items-center gap-2 mt-1">
                        <Badge variant={frameworkBadgeVariant(proj.framework)} size="sm">
                          {(proj?.framework || "").toUpperCase()}
                        </Badge>
                        {proj.slug && (
                          <span className="text-[11px] font-mono text-brand-muted truncate max-w-[120px]">
                            {proj.slug}
                          </span>
                        )}
                      </div>
                    </div>
                  </div>

                  <button
                    onClick={() => setDeleteConfirm({ id: proj.id, name: proj.name })}
                    className="p-1.5 rounded-lg text-brand-muted hover:text-brand-critical hover:bg-brand-soft-red/50 transition-colors"
                    title="Delete project"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>

                <p className="text-xs text-brand-muted mt-3.5 line-clamp-2 leading-relaxed">
                  {proj.description || "Production web application endpoint mapping under AuthLineage continuous verification."}
                </p>

                {proj.repo_url && (
                  <div className="mt-3 flex items-center gap-1.5 text-xs text-brand-muted font-mono truncate bg-brand-bg px-2.5 py-1.5 rounded-lg border border-brand-border/60">
                    <ExternalLink className="w-3.5 h-3.5 text-brand-secondary flex-shrink-0" />
                    <span className="truncate">{proj.repo_url}</span>
                  </div>
                )}
              </div>

              <div className="mt-5 pt-4 border-t border-brand-border/60">
                <div className="grid grid-cols-3 text-center gap-2 py-2 mb-4 bg-brand-bg/60 rounded-xl border border-brand-border/40">
                  <div>
                    <span className="block font-mono font-bold text-brand-text text-sm">
                      {proj.release_count || 0}
                    </span>
                    <span className="text-[10px] text-brand-muted uppercase tracking-wider font-semibold">
                      Releases
                    </span>
                  </div>
                  <div>
                    <span className="block font-mono font-bold text-brand-text text-sm">
                      {proj.route_count || 0}
                    </span>
                    <span className="text-[10px] text-brand-muted uppercase tracking-wider font-semibold">
                      Routes
                    </span>
                  </div>
                  <div>
                    <span
                      className={`block font-mono font-bold text-sm ${(proj.findings_count || 0) > 0 ? "text-brand-critical" : "text-brand-success"
                        }`}
                    >
                      {proj.findings_count || 0}
                    </span>
                    <span className="text-[10px] text-brand-muted uppercase tracking-wider font-semibold">
                      Findings
                    </span>
                  </div>
                </div>

                <Button
                  variant="primary"
                  size="sm"
                  className="w-full text-xs shadow-soft-sm"
                  onClick={() => onSelectProject(proj)}
                  icon={<ArrowRight className="w-3.5 h-3.5" />}
                >
                  Inspect Architecture
                </Button>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <DataTable columns={columns} data={filteredProjects} keyExtractor={(p) => p.id} />
      )}

      {/* Register Project Modal */}
      <Modal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        title="Register Application Target"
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
              Application Name *
            </label>
            <Input
              placeholder="e.g. Acme Core API"
              value={formData.name}
              onChange={(e) => {
                const name = e.target.value;
                setFormData({
                  ...formData,
                  name,
                  slug: (name || "").toLowerCase().replace(/[^a-z0-9]+/g, "-"),
                });
              }}
              required
            />
          </div>

          <div>
            <label className="block text-xs font-bold uppercase tracking-wider text-brand-text mb-1">
              Slug Identifier
            </label>
            <Input
              placeholder="e.g. acme-core-api"
              value={formData.slug}
              onChange={(e) => setFormData({ ...formData, slug: e.target.value })}
            />
          </div>

          <div>
            <label className="block text-xs font-bold uppercase tracking-wider text-brand-text mb-1">
              Backend Framework Architecture
            </label>
            <Select
              value={formData.framework}
              onChange={(e) => setFormData({ ...formData, framework: e.target.value })}
              options={[
                { label: "Flask (Python)", value: "flask" },
                { label: "Django (Python)", value: "django" },
                { label: "FastAPI (Python ASGI)", value: "fastapi" },
                { label: "Express.js (Node)", value: "express" },
              ]}
            />
          </div>

          <div>
            <label className="block text-xs font-bold uppercase tracking-wider text-brand-text mb-1">
              Git Repository URL (Optional)
            </label>
            <Input
              placeholder="https://github.com/org/repo.git"
              value={formData.repo_url}
              onChange={(e) => setFormData({ ...formData, repo_url: e.target.value })}
            />
          </div>

          <div>
            <label className="block text-xs font-bold uppercase tracking-wider text-brand-text mb-1">
              Description
            </label>
            <textarea
              className="w-full text-xs rounded-xl border border-brand-border bg-white p-3 text-brand-text focus:outline-hidden focus:ring-2 focus:ring-brand-primary"
              rows={3}
              placeholder="Describe the application scope, authorization model, and target services..."
              value={formData.description}
              onChange={(e) => setFormData({ ...formData, description: e.target.value })}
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
              loading={submitting}
            >
              Register Target
            </Button>
          </div>
        </form>
      </Modal>

      {/* Onboarding Wizard Modal */}
      <OnboardingWizardModal
        isOpen={isOnboardingOpen}
        onClose={() => setIsOnboardingOpen(false)}
        onComplete={() => {
          setIsOnboardingOpen(false);
          onRefresh();
        }}
      />

      {/* Delete Confirmation Dialog */}
      <ConfirmDialog
        isOpen={!!deleteConfirm}
        onClose={() => setDeleteConfirm(null)}
        onConfirm={handleDelete}
        title="Delete Monitored Application"
        message={`Are you sure you want to delete "${deleteConfirm?.name}"? All associated releases, extracted routes, SRE pairs, and verification findings will be permanently removed.`}
        confirmLabel="Delete Application"
        variant="critical"
      />
    </div>
  );
};
