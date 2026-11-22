import React, { useState } from "react";
import { GitBranch, Plus, Tag, CheckCircle2, ShieldAlert, ShieldCheck, Clock, FileText } from "lucide-react";
import { Project, Release } from "../types";
import { Card } from "../components/Card";
import { Badge } from "../components/Badge";
import { Button } from "../components/Button";
import { Modal } from "../components/Modal";
import { CodeViewer } from "../components/CodeViewer";
import { api } from "../services/api";

interface ReleasesPageProps {
  selectedProject: Project | null;
  releases: Release[];
  onRefresh: () => void;
}

export const ReleasesPage: React.FC<ReleasesPageProps> = ({ selectedProject, releases, onRefresh }) => {
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [selectedRelease, setSelectedRelease] = useState<Release | null>(null);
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
        throw new Error("Invalid JSON in release config");
      }
      await api.createRelease(selectedProject.id, {
        version: formData.version,
        tag: formData.tag || `v${formData.version}`,
        commit_hash: formData.commit_hash,
        role: formData.role,
        config: parsedCfg,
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
        return <Badge variant="regression">VULNERABLE BASELINE</Badge>;
      case "fixed":
        return <Badge variant="safe">FIXED REFERENCE</Badge>;
      case "later":
        return <Badge variant="uncertain">LATER TARGET</Badge>;
      case "intermediate":
        return <Badge variant="neutral">INTERMEDIATE</Badge>;
      default:
        return <Badge variant="neutral">{role}</Badge>;
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-navy-900 dark:text-white">
            Release Topologies — {selectedProject?.name || "All Projects"}
          </h2>
          <p className="text-xs text-slate-500 mt-1">
            Track vulnerable, fixed, and subsequent release candidate snapshots with full commit ancestry and policy provenance.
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

      {/* Releases Table */}
      <Card noPadding>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 border-b border-slate-200 text-slate-600 font-mono text-[11px] uppercase tracking-wider dark:bg-slate-800/60 dark:border-slate-800 dark:text-slate-400">
              <tr>
                <th className="px-6 py-3.5">Version & Tag</th>
                <th className="px-6 py-3.5">Role Classification</th>
                <th className="px-6 py-3.5">Git Commit Ancestry</th>
                <th className="px-6 py-3.5">Introspected Routes</th>
                <th className="px-6 py-3.5">Status</th>
                <th className="px-6 py-3.5 text-right">Inspection</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800 text-slate-700 dark:text-slate-300">
              {releases.map((rel) => (
                <tr key={rel.id} className="hover:bg-slate-50/70 transition-colors dark:hover:bg-slate-800/40">
                  <td className="px-6 py-4 font-medium text-navy-900 dark:text-slate-100">
                    <div className="flex items-center gap-2">
                      <Tag className="w-3.5 h-3.5 text-sky-600 flex-shrink-0" />
                      <div>
                        <span className="font-bold text-sm">{rel.version}</span>
                        <span className="text-[10px] text-slate-400 font-mono block">tag: {rel.tag}</span>
                      </div>
                    </div>
                  </td>
                  <td className="px-6 py-4">{getRoleBadge(rel.role)}</td>
                  <td className="px-6 py-4 font-mono text-[11px] text-slate-500">
                    {rel.commit_hash ? (
                      <span className="px-2 py-1 rounded bg-slate-100 border border-slate-200 dark:bg-slate-800 dark:border-slate-700">
                        {rel.commit_hash}
                      </span>
                    ) : (
                      "N/A"
                    )}
                  </td>
                  <td className="px-6 py-4">
                    <span className="font-mono font-semibold text-slate-900 dark:text-slate-100">
                      {rel.route_count || 0}
                    </span>{" "}
                    endpoints
                  </td>
                  <td className="px-6 py-4">
                    <div className="flex items-center gap-1.5 text-emerald-600 font-medium">
                      <CheckCircle2 className="w-3.5 h-3.5" />
                      <span className="capitalize">{rel.status}</span>
                    </div>
                  </td>
                  <td className="px-6 py-4 text-right">
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => setSelectedRelease(rel)}
                    >
                      View Config
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      {/* Inspect Release Config Modal */}
      {selectedRelease && (
        <Modal
          isOpen={true}
          onClose={() => setSelectedRelease(null)}
          title={`Release Configuration: ${selectedRelease.version}`}
          subtitle={`Role: ${selectedRelease.role} | Tag: ${selectedRelease.tag}`}
        >
          <div className="space-y-4">
            <div>
              <h4 className="text-xs font-semibold text-slate-700 dark:text-slate-300 mb-2">
                Release Spec & Declarative Authorization Behaviour
              </h4>
              <CodeViewer code={selectedRelease.config || {}} />
            </div>

            <div className="p-3.5 rounded-lg bg-sky-50 border border-sky-200 text-xs text-sky-900 dark:bg-sky-950/40 dark:border-sky-800 dark:text-sky-300 space-y-1">
              <span className="font-bold">Provenance Classification:</span>
              <p className="text-[11px] leading-relaxed">
                {selectedRelease.role === "vulnerable"
                  ? "Baseline release where authorization guard is missing or flawed (allows unauthorized principals)."
                  : selectedRelease.role === "fixed"
                  ? "Reference fix release establishing the witness flip-set (strictly denies unauthorized requests)."
                  : "Later candidate release subject to semantic route equivalence and policy evolution triage."}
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
        subtitle={`Adding release to project: ${selectedProject?.name}`}
      >
        <form onSubmit={handleSubmit} className="space-y-4">
          {error && (
            <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-rose-700 text-xs">
              {error}
            </div>
          )}

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                Version *
              </label>
              <input
                type="text"
                required
                value={formData.version}
                onChange={(e) => setFormData({ ...formData, version: e.target.value })}
                placeholder="e.g. 1.2.0"
                className="w-full text-xs px-3 py-2 rounded-lg border border-slate-300 bg-white dark:bg-slate-800 dark:border-slate-700 text-slate-900 dark:text-slate-100 focus:ring-2 focus:ring-navy-600 focus:outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                Git Tag (Optional)
              </label>
              <input
                type="text"
                value={formData.tag}
                onChange={(e) => setFormData({ ...formData, tag: e.target.value })}
                placeholder="e.g. v1.2.0"
                className="w-full text-xs px-3 py-2 rounded-lg border border-slate-300 bg-white dark:bg-slate-800 dark:border-slate-700 text-slate-900 dark:text-slate-100 focus:ring-2 focus:ring-navy-600 focus:outline-none"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                Release Role *
              </label>
              <select
                value={formData.role}
                onChange={(e) => setFormData({ ...formData, role: e.target.value as Release["role"] })}
                className="w-full text-xs px-3 py-2 rounded-lg border border-slate-300 bg-white dark:bg-slate-800 dark:border-slate-700 text-slate-900 dark:text-slate-100 focus:ring-2 focus:ring-navy-600 focus:outline-none"
              >
                <option value="later">Later Release (Candidate)</option>
                <option value="fixed">Fixed Release (Reference)</option>
                <option value="vulnerable">Vulnerable Release (Baseline)</option>
                <option value="intermediate">Intermediate Release</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                Commit Hash
              </label>
              <input
                type="text"
                value={formData.commit_hash}
                onChange={(e) => setFormData({ ...formData, commit_hash: e.target.value })}
                placeholder="e.g. 7c9d0e2"
                className="w-full text-xs px-3 py-2 rounded-lg border border-slate-300 bg-white dark:bg-slate-800 dark:border-slate-700 text-slate-900 dark:text-slate-100 focus:ring-2 focus:ring-navy-600 focus:outline-none font-mono"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
              Configuration JSON (ReleaseSpec parameters)
            </label>
            <textarea
              rows={4}
              value={formData.config}
              onChange={(e) => setFormData({ ...formData, config: e.target.value })}
              className="w-full text-xs font-mono px-3 py-2 rounded-lg border border-slate-300 bg-white dark:bg-slate-800 dark:border-slate-700 text-slate-900 dark:text-slate-100 focus:ring-2 focus:ring-navy-600 focus:outline-none"
            />
          </div>

          <div className="pt-3 border-t border-slate-100 dark:border-slate-800 flex justify-end gap-2">
            <Button variant="outline" type="button" onClick={() => setIsModalOpen(false)}>
              Cancel
            </Button>
            <Button variant="primary" type="submit" disabled={loading}>
              {loading ? "Registering..." : "Register Release"}
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

