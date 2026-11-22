import React, { useState } from "react";
import { FolderGit2, Plus, ExternalLink, Trash2, Edit2, Shield, Calendar, GitBranch, Network } from "lucide-react";
import { Project } from "../types";
import { Card } from "../components/Card";
import { Button } from "../components/Button";
import { Badge } from "../components/Badge";
import { Modal } from "../components/Modal";
import { api } from "../services/api";

interface ProjectsPageProps {
  projects: Project[];
  onRefresh: () => void;
  onSelectProject: (p: Project) => void;
}

export const ProjectsPage: React.FC<ProjectsPageProps> = ({ projects, onRefresh, onSelectProject }) => {
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [formData, setFormData] = useState({
    name: "",
    slug: "",
    framework: "flask",
    description: "",
    repo_url: "",
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      await api.createProject(formData);
      setIsModalOpen(false);
      setFormData({ name: "", slug: "", framework: "flask", description: "", repo_url: "" });
      onRefresh();
    } catch (err: any) {
      setError(err.message || "Failed to create project");
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (id: string, name: string) => {
    if (window.confirm(`Are you sure you want to delete project "${name}"? This will delete all its registered releases and routes.`)) {
      try {
        await api.deleteProject(id);
        onRefresh();
      } catch (err: any) {
        alert(err.message || "Failed to delete project");
      }
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-navy-900 dark:text-white">Monitored Application Repositories</h2>
          <p className="text-xs text-slate-500 mt-1">
            Manage target applications, frameworks, release topologies, and authorization analysis configurations.
          </p>
        </div>
        <Button
          variant="primary"
          icon={<Plus className="w-4 h-4" />}
          onClick={() => setIsModalOpen(true)}
        >
          Register New Project
        </Button>
      </div>

      {/* Projects Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
        {projects.map((proj) => (
          <div
            key={proj.id}
            className="bg-white border border-slate-200 rounded-xl p-5 shadow-xs hover:shadow-sm transition-all flex flex-col justify-between dark:bg-slate-900 dark:border-slate-800"
          >
            <div>
              <div className="flex items-start justify-between">
                <div className="flex items-center gap-2">
                  <div className="p-2 rounded-lg bg-sky-50 dark:bg-sky-950 text-sky-600">
                    <FolderGit2 className="w-5 h-5" />
                  </div>
                  <div>
                    <h3 className="text-sm font-bold text-navy-900 dark:text-slate-100">{proj.name}</h3>
                    <Badge variant="method" size="sm">
                      {proj.framework.toUpperCase()}
                    </Badge>
                  </div>
                </div>
                <button
                  onClick={() => handleDelete(proj.id, proj.name)}
                  className="p-1 rounded text-slate-400 hover:text-rose-600 hover:bg-rose-50 transition-colors cursor-pointer dark:hover:bg-rose-950"
                  title="Delete project"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>

              <p className="text-xs text-slate-600 dark:text-slate-400 mt-3 line-clamp-3 leading-relaxed">
                {proj.description || "No description provided."}
              </p>

              {proj.repo_url && (
                <div className="mt-3 flex items-center gap-1.5 text-xs text-slate-500 font-mono truncate">
                  <ExternalLink className="w-3.5 h-3.5 text-slate-400 flex-shrink-0" />
                  <span className="truncate">{proj.repo_url}</span>
                </div>
              )}
            </div>

            <div className="mt-5 pt-4 border-t border-slate-100 dark:border-slate-800">
              <div className="grid grid-cols-3 text-center text-xs text-slate-500 mb-4">
                <div>
                  <span className="block font-mono font-bold text-navy-900 dark:text-slate-100 text-sm">
                    {proj.release_count || 0}
                  </span>
                  <span className="text-[10px]">Releases</span>
                </div>
                <div>
                  <span className="block font-mono font-bold text-navy-900 dark:text-slate-100 text-sm">
                    {proj.route_count || 0}
                  </span>
                  <span className="text-[10px]">Routes</span>
                </div>
                <div>
                  <span className="block font-mono font-bold text-rose-600 text-sm">
                    {proj.findings_count || 0}
                  </span>
                  <span className="text-[10px]">Findings</span>
                </div>
              </div>

              <Button
                variant="outline"
                size="sm"
                className="w-full text-xs"
                onClick={() => onSelectProject(proj)}
              >
                Select Target Project
              </Button>
            </div>
          </div>
        ))}
      </div>

      {/* Modal for Creating Project */}
      <Modal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        title="Register Application Target"
        subtitle="Define a repository and framework adapter for authorization regression analysis"
      >
        <form onSubmit={handleSubmit} className="space-y-4">
          {error && (
            <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-rose-700 text-xs">
              {error}
            </div>
          )}

          <div>
            <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
              Project Name *
            </label>
            <input
              type="text"
              required
              value={formData.name}
              onChange={(e) => setFormData({ ...formData, name: e.target.value })}
              placeholder="e.g. Identity Management Service"
              className="w-full text-xs px-3 py-2 rounded-lg border border-slate-300 bg-white dark:bg-slate-800 dark:border-slate-700 text-slate-900 dark:text-slate-100 focus:ring-2 focus:ring-navy-600 focus:outline-none"
            />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                Framework Adapter *
              </label>
              <select
                value={formData.framework}
                onChange={(e) => setFormData({ ...formData, framework: e.target.value })}
                className="w-full text-xs px-3 py-2 rounded-lg border border-slate-300 bg-white dark:bg-slate-800 dark:border-slate-700 text-slate-900 dark:text-slate-100 focus:ring-2 focus:ring-navy-600 focus:outline-none"
              >
                <option value="flask">Flask (Werkzeug URL Map)</option>
                <option value="django">Django (URLconf Resolver)</option>
                <option value="fastapi">FastAPI (OpenAPI / Starlette)</option>
                <option value="express">Express (Node.js Adapter)</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                Slug (Optional)
              </label>
              <input
                type="text"
                value={formData.slug}
                onChange={(e) => setFormData({ ...formData, slug: e.target.value })}
                placeholder="e.g. id-mgmt"
                className="w-full text-xs px-3 py-2 rounded-lg border border-slate-300 bg-white dark:bg-slate-800 dark:border-slate-700 text-slate-900 dark:text-slate-100 focus:ring-2 focus:ring-navy-600 focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
              Repository URL or Local Path
            </label>
            <input
              type="text"
              value={formData.repo_url}
              onChange={(e) => setFormData({ ...formData, repo_url: e.target.value })}
              placeholder="e.g. https://github.com/org/repo or local://fixtures/app"
              className="w-full text-xs px-3 py-2 rounded-lg border border-slate-300 bg-white dark:bg-slate-800 dark:border-slate-700 text-slate-900 dark:text-slate-100 focus:ring-2 focus:ring-navy-600 focus:outline-none font-mono"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
              Description
            </label>
            <textarea
              rows={3}
              value={formData.description}
              onChange={(e) => setFormData({ ...formData, description: e.target.value })}
              placeholder="Scope of authorization policies and access control boundaries..."
              className="w-full text-xs px-3 py-2 rounded-lg border border-slate-300 bg-white dark:bg-slate-800 dark:border-slate-700 text-slate-900 dark:text-slate-100 focus:ring-2 focus:ring-navy-600 focus:outline-none"
            />
          </div>

          <div className="pt-3 border-t border-slate-100 dark:border-slate-800 flex justify-end gap-2">
            <Button variant="outline" type="button" onClick={() => setIsModalOpen(false)}>
              Cancel
            </Button>
            <Button variant="primary" type="submit" disabled={loading}>
              {loading ? "Registering..." : "Register Project"}
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

