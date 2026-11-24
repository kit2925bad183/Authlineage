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
    return projects.filter((p) => {
      const matchesSearch =
        p.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
        (p.slug && p.slug.toLowerCase().includes(searchQuery.toLowerCase())) ||
        (p.description && p.description.toLowerCase().includes(searchQuery.toLowerCase()));
      const matchesFramework =
        frameworkFilter === "all" || p.framework.toLowerCase() === frameworkFilter.toLowerCase();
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
          <div className="w-8 h-8 rounded-lg bg-brand-primary/10 text-brand-primary flex items-center justify-center font-bold text-xs">
            {p.name.charAt(0).toUpperCase()}
          </div>
          <div>
            <div className="font-semibold text-brand-text text-sm hover:text-brand-primary cursor-pointer" onClick={() => onSelectProject(p)}>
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
          {p.framework.toUpperCase()}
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
          className={`font-mono text-sm font-semibold ${
            (p.findings_count || 0) > 0 ? "text-brand-critical" : "text-brand-success"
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
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-brand-text">
            Monitored Application Repositories
          </h1>
          <p className="text-sm text-brand-muted mt-1">
            Manage target web application architectures, framework adapters, and release topologies for authorization analysis.
          </p>
        </div>
        <div className="flex items-center gap-2.5">
          <Button
            variant="outline"
            icon={<Globe className="w-4 h-4" />}
            onClick={() => setIsOnboardingOpen(true)}
          >
            Onboard App (Wizard)
          </Button>
          <Button
            variant="primary"
            icon={<Plus className="w-4 h-4" />}
            onClick={() => setIsModalOpen(true)}
          >
            Register Application
          </Button>
        </div>
      </div>

      {/* KPI Stat Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          title="Monitored Projects"
          value={projects.length}
          icon={<FolderGit2 className="w-5 h-5" />}
          variant="primary"
        />
        <StatCard
          title="Tracked Releases"
          value={totalReleases}
          icon={<GitBranch className="w-5 h-5" />}
          variant="neutral"
        />
        <StatCard
          title="Registered Routes"
          value={totalRoutes}
          icon={<Network className="w-5 h-5" />}
          variant="success"
        />
        <StatCard
          title="Detected Regressions"
          value={totalFindings}
          icon={<ShieldAlert className="w-5 h-5" />}
          variant={totalFindings > 0 ? "critical" : "neutral"}
        />
      </div>

      {/* Filter and Control Bar */}
      <Card padding="sm">
        <div className="flex flex-col md:flex-row items-stretch md:items-center justify-between gap-3">
          <div className="flex flex-1 items-center gap-3">
            <div className="w-full max-w-sm">
              <SearchInput
                placeholder="Search projects by name, slug or description..."
                value={searchQuery}
                onChange={setSearchQuery}
              />
            </div>
            <div className="w-44">
              <Select
                value={frameworkFilter}
                onChange={(e) => setFrameworkFilter(e.target.value)}
                options={[
                  { label: "All Frameworks", value: "all" },
                  { label: "Flask", value: "flask" },
                  { label: "Django", value: "django" },
                  { label: "FastAPI", value: "fastapi" },
                  { label: "Express", value: "express" },
                ]}
              />
            </div>
          </div>

          <div className="flex items-center gap-2">
            <span className="text-xs text-brand-muted font-medium">
              Showing {filteredProjects.length} of {projects.length}
            </span>
            <div className="border-l border-brand-border h-4 mx-1" />
            <div className="flex items-center bg-brand-bg rounded-lg p-0.5 border border-brand-border">
              <button
                type="button"
                onClick={() => setViewMode("grid")}
                className={`p-1.5 rounded-md text-xs transition-colors ${
                  viewMode === "grid"
                    ? "bg-brand-surface text-brand-primary shadow-xs font-semibold"
                    : "text-brand-muted hover:text-brand-text"
                }`}
                aria-label="Grid view"
              >
                <LayoutGrid className="w-4 h-4" />
              </button>
              <button
                type="button"
                onClick={() => setViewMode("table")}
                className={`p-1.5 rounded-md text-xs transition-colors ${
                  viewMode === "table"
                    ? "bg-brand-surface text-brand-primary shadow-xs font-semibold"
                    : "text-brand-muted hover:text-brand-text"
                }`}
                aria-label="Table view"
              >
                <List className="w-4 h-4" />
              </button>
            </div>
          </div>
        </div>
      </Card>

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
            <Card
              key={proj.id}
              hoverable
              className="flex flex-col justify-between"
            >
              <div>
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-xl bg-brand-primary/10 text-brand-primary flex items-center justify-center font-bold text-sm shadow-xs">
                      {proj.name.substring(0, 2).toUpperCase()}
                    </div>
                    <div>
                      <h3
                        onClick={() => onSelectProject(proj)}
                        className="text-base font-semibold text-brand-text hover:text-brand-primary cursor-pointer transition-colors"
                      >
                        {proj.name}
                      </h3>
                      <div className="flex items-center gap-2 mt-0.5">
                        <Badge variant={frameworkBadgeVariant(proj.framework)} size="sm">
                          {proj.framework.toUpperCase()}
                        </Badge>
                        {proj.slug && (
                          <span className="text-[11px] font-mono text-brand-muted">
                            {proj.slug}
                          </span>
                        )}
                      </div>
                    </div>
                  </div>

                  <button
                    onClick={() => setDeleteConfirm({ id: proj.id, name: proj.name })}
                    className="p-1 rounded text-brand-muted hover:text-brand-critical transition-colors"
                    title="Delete project"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>

                <p className="text-xs text-brand-muted mt-3 line-clamp-2 leading-relaxed">
                  {proj.description || "No project description provided."}
                </p>

                {proj.repo_url && (
                  <div className="mt-3 flex items-center gap-1.5 text-xs text-brand-muted font-mono truncate">
                    <ExternalLink className="w-3.5 h-3.5 text-brand-muted flex-shrink-0" />
                    <span className="truncate">{proj.repo_url}</span>
                  </div>
                )}
              </div>

              <div className="mt-5 pt-4 border-t border-brand-border">
                <div className="grid grid-cols-3 text-center text-xs mb-4">
                  <div>
                    <span className="block font-mono font-bold text-brand-text text-sm">
                      {proj.release_count || 0}
                    </span>
                    <span className="text-[10px] text-brand-muted uppercase tracking-wider">
                      Releases
                    </span>
                  </div>
                  <div>
                    <span className="block font-mono font-bold text-brand-text text-sm">
                      {proj.route_count || 0}
                    </span>
                    <span className="text-[10px] text-brand-muted uppercase tracking-wider">
                      Routes
                    </span>
                  </div>
                  <div>
                    <span
                      className={`block font-mono font-bold text-sm ${
                        (proj.findings_count || 0) > 0 ? "text-brand-critical" : "text-brand-success"
                      }`}
                    >
                      {proj.findings_count || 0}
                    </span>
                    <span className="text-[10px] text-brand-muted uppercase tracking-wider">
                      Findings
                    </span>
                  </div>
                </div>

                <Button
                  variant="outline"
                  size="sm"
                  className="w-full text-xs"
                  onClick={() => onSelectProject(proj)}
                  icon={<ArrowRight className="w-3.5 h-3.5" />}
                >
                  Inspect Architecture
                </Button>
              </div>
            </Card>
          ))}
        </div>
      ) : (
        <DataTable columns={columns} data={filteredProjects} keyExtractor={(p) => p.id} />
      )}

      {/* Modal for Creating Project */}
      <Modal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        title="Register Application Target"
        subtitle="Configure a repository and framework adapter for automated authorization regression analysis"
        maxWidth="lg"
      >
        <form onSubmit={handleSubmit} className="space-y-4">
          {error && (
            <div className="p-3 rounded-lg bg-brand-critical/10 border border-brand-critical/20 text-brand-critical text-xs">
              {error}
            </div>
          )}

          <Input
            label="Project Name *"
            placeholder="e.g. Identity & Access Service"
            value={formData.name}
            onChange={(e) => setFormData({ ...formData, name: e.target.value })}
            required
            helperText="Human-readable identifier for this application repository."
          />

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <Select
              label="Framework Adapter *"
              value={formData.framework}
              onChange={(e) => setFormData({ ...formData, framework: e.target.value })}
              options={[
                { label: "Flask (Werkzeug URL Map)", value: "flask" },
                { label: "Django (URLconf Resolver)", value: "django" },
                { label: "FastAPI (OpenAPI / Starlette)", value: "fastapi" },
                { label: "Express (Node.js Route Stack)", value: "express" },
              ]}
              helperText="Determines AST route extraction and handler introspection."
            />

            <Input
              label="Project Slug (Optional)"
              placeholder="e.g. id-service"
              value={formData.slug}
              onChange={(e) => setFormData({ ...formData, slug: e.target.value })}
              helperText="Unique URL-safe identifier for CLI and API queries."
            />
          </div>

          <Input
            label="Repository URL or Local Path"
            placeholder="e.g. https://github.com/org/repo or local://fixtures/app"
            value={formData.repo_url}
            onChange={(e) => setFormData({ ...formData, repo_url: e.target.value })}
            helperText="Source repository location for release checkout and commit bisection."
          />

          <div>
            <label className="block text-xs font-semibold text-brand-text mb-1">
              Description
            </label>
            <textarea
              rows={3}
              value={formData.description}
              onChange={(e) => setFormData({ ...formData, description: e.target.value })}
              placeholder="Authorization scope, user role definitions, sensitive data boundaries..."
              className="w-full text-xs px-3 py-2 rounded-lg border border-brand-border bg-brand-surface text-brand-text focus:ring-2 focus:ring-brand-primary focus:outline-none transition-colors"
            />
          </div>

          <div className="pt-3 border-t border-brand-border flex justify-end gap-2">
            <Button variant="outline" type="button" onClick={() => setIsModalOpen(false)}>
              Cancel
            </Button>
            <Button variant="primary" type="submit" loading={submitting}>
              Register Project
            </Button>
          </div>
        </form>
      </Modal>

      {/* Application Onboarding Wizard Modal */}
      <OnboardingWizardModal
        isOpen={isOnboardingOpen}
        onClose={() => setIsOnboardingOpen(false)}
        onProjectCreated={(newProject) => {
          onRefresh();
          onSelectProject(newProject);
        }}
      />

      {/* Confirmation Dialog for Project Deletion */}
      <ConfirmDialog
        isOpen={!!deleteConfirm}
        onClose={() => setDeleteConfirm(null)}
        onConfirm={handleDelete}
        title="Delete Monitored Project"
        description={`Are you sure you want to delete "${deleteConfirm?.name}"? All associated release manifests, discovered routes, and historical triage findings will be permanently removed.`}
        confirmLabel="Delete Project"
        variant="critical"
      />
    </div>
  );
};
