import React, { useState, useEffect } from "react";
import {
  Activity,
  Plus,
  Play,
  RotateCw,
  Clock,
  Radio,
  CheckCircle2,
  AlertTriangle,
  Copy,
  ExternalLink,
  Shield,
  Trash2,
  Terminal,
  GitBranch,
} from "lucide-react";
import { Project } from "../types";
import { api } from "../services/api";
import {
  Button,
  Card,
  Badge,
  Modal,
  Input,
} from "../components/ui";
import { useToast } from "../components/ui/Toast";
import { Icon3D } from "../components/icons3d/Icon3D";

interface MonitoringPageProps {
  selectedProject: Project | null;
}

export const MonitoringPage: React.FC<MonitoringPageProps> = ({
  selectedProject,
}) => {
  const { addToast } = useToast();
  const [monitors, setMonitors] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [triggeringId, setTriggeringId] = useState<string | null>(null);
  const [isModalOpen, setIsModalOpen] = useState(false);

  const [formData, setFormData] = useState({
    name: "",
    trigger_type: "webhook",
    comparison_strategy: "parent_release",
    schedule_cron: "0 2 * * *",
    retry_count: 2,
    timeout_seconds: 60,
    webhook_secret: "secret-token-demo",
  });

  const loadMonitors = async () => {
    if (!selectedProject) return;
    setLoading(true);
    try {
      const data = await api.getMonitors(selectedProject.id);
      setMonitors(data);
    } catch (err: any) {
      addToast({ type: "error", title: "Failed to Load Monitors", message: err.message });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadMonitors();
  }, [selectedProject?.id]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedProject) return;
    try {
      await api.createMonitor(selectedProject.id, formData);
      addToast({ type: "success", title: "Monitor Created", message: `Configured '${formData.name}'.` });
      setIsModalOpen(false);
      setFormData({
        name: "",
        trigger_type: "webhook",
        comparison_strategy: "parent_release",
        schedule_cron: "0 2 * * *",
        retry_count: 2,
        timeout_seconds: 60,
        webhook_secret: "secret-token-demo",
      });
      loadMonitors();
    } catch (err: any) {
      addToast({ type: "error", title: "Creation Failed", message: err.message });
    }
  };

  const handleTrigger = async (id: string) => {
    setTriggeringId(id);
    try {
      const res = await api.triggerMonitor(id);
      if (res.status === "QUEUED") {
        addToast({
          type: "success",
          title: "Scan Queued",
          message: `Triggered comparison ${res.base_release} -> ${res.target_release} (Job ${res.job_id}).`,
        });
      } else if (res.status === "DEDUPLICATED") {
        addToast({
          type: "info",
          title: "Deduplicated",
          message: res.message || "Release already analyzed.",
        });
      } else {
        addToast({
          type: "warning",
          title: "Notice",
          message: res.message || res.status,
        });
      }
      loadMonitors();
    } catch (err: any) {
      addToast({ type: "error", title: "Trigger Failed", message: err.message });
    } finally {
      setTriggeringId(null);
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm("Are you sure you want to delete this monitor?")) return;
    try {
      await api.deleteMonitor(id);
      addToast({ type: "success", title: "Monitor Deleted", message: "Monitor removed." });
      loadMonitors();
    } catch (err: any) {
      addToast({ type: "error", title: "Delete Failed", message: err.message });
    }
  };

  const webhookUrl = selectedProject
    ? `${window.location.origin}/api/projects/${selectedProject.id}/webhook`
    : "";

  const copyWebhookUrl = () => {
    navigator.clipboard.writeText(webhookUrl);
    addToast({ type: "success", title: "Copied", message: "CI Webhook URL copied to clipboard." });
  };

  return (
    <div className="space-y-8 animate-fade-in">
      {/* Header Banner */}
      <div className="relative overflow-hidden rounded-3xl bg-gradient-to-r from-slate-900 via-indigo-950 to-slate-900 border border-slate-800 p-8 text-white shadow-2xl">
        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="flex items-start gap-5">
            <Icon3D name="releases" size={56} className="shadow-lg shadow-indigo-500/20" />
            <div>
              <div className="flex items-center gap-3 mb-1">
                <h1 className="text-3xl font-extrabold tracking-tight">Continuous Authorization Monitoring</h1>
                <Badge variant="primary">Phase 13 Active</Badge>
              </div>
              <p className="text-slate-300 max-w-2xl text-sm leading-relaxed">
                Automate broken-access-control detection across CI/CD commits, GitHub/GitLab webhooks,
                and scheduled runs with intelligent deduplication and retry policies.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <Button
              variant="outline"
              size="md"
              onClick={loadMonitors}
              disabled={loading}
              className="text-white border-slate-700 hover:bg-slate-800"
            >
              <RotateCw className={`w-4 h-4 mr-2 ${loading ? "animate-spin" : ""}`} />
              Refresh
            </Button>
            <Button
              variant="primary"
              size="md"
              onClick={() => setIsModalOpen(true)}
              className="shadow-xl shadow-indigo-600/30"
            >
              <Plus className="w-4 h-4 mr-2" />
              Configure Monitor
            </Button>
          </div>
        </div>
      </div>

      {/* CI/CD Integration Webhook Card */}
      <Card className="p-6 bg-gradient-to-r from-slate-900 to-indigo-950 border border-slate-800 text-white">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="flex items-start gap-3">
            <Radio className="w-5 h-5 text-indigo-400 mt-0.5 animate-pulse" />
            <div>
              <h3 className="text-sm font-bold">CI/CD Webhook Listener Endpoint</h3>
              <p className="text-xs text-slate-300 mt-0.5">
                Post GitHub / GitLab push or release tags here to automatically trigger regression comparison.
              </p>
              <div className="flex items-center gap-2 mt-3 font-mono text-xs bg-black/40 p-2.5 rounded-xl border border-slate-700/80">
                <span className="text-indigo-400 font-bold">POST</span>
                <span className="text-slate-200 select-all">{webhookUrl}</span>
                <button
                  onClick={copyWebhookUrl}
                  className="ml-auto p-1 text-slate-400 hover:text-white transition-colors"
                >
                  <Copy className="w-4 h-4" />
                </button>
              </div>
            </div>
          </div>

          <div className="text-right">
            <Badge variant="success" size="sm">Active Listener</Badge>
            <p className="text-[11px] text-slate-400 mt-1">Deduplication: On</p>
          </div>
        </div>
      </Card>

      {/* Monitors Roster */}
      {monitors.length === 0 && !loading ? (
        <Card className="p-12 text-center">
          <Icon3D name="applications" size={64} className="mx-auto mb-4" />
          <h3 className="text-lg font-bold text-slate-800 dark:text-slate-200">
            No Active Monitors Configured
          </h3>
          <p className="text-sm text-slate-500 dark:text-slate-400 max-w-md mx-auto mt-2">
            Set up a continuous monitor to watch releases and catch authorization regressions automatically
            without manual security audits.
          </p>
          <div className="mt-6">
            <Button variant="primary" onClick={() => setIsModalOpen(true)}>
              <Plus className="w-4 h-4 mr-2" />
              Configure First Monitor
            </Button>
          </div>
        </Card>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {monitors.map((m) => (
            <Card key={m.id} className="p-6 flex flex-col justify-between hover:shadow-md transition-all">
              <div>
                <div className="flex items-start justify-between gap-3 mb-3">
                  <div className="flex items-center gap-3">
                    <span className="p-2.5 rounded-xl bg-indigo-50 dark:bg-indigo-950/60 text-indigo-600 border border-indigo-100 dark:border-indigo-900">
                      <Activity className="w-5 h-5" />
                    </span>
                    <div>
                      <h3 className="text-base font-bold text-slate-900 dark:text-white">{m.name}</h3>
                      <span className="text-[11px] font-mono text-slate-400">{m.id}</span>
                    </div>
                  </div>
                  <Badge variant={m.enabled ? "success" : "neutral"} size="sm">
                    {m.enabled ? "ENABLED" : "PAUSED"}
                  </Badge>
                </div>

                <div className="space-y-2 mt-4 text-xs text-slate-600 dark:text-slate-300">
                  <div className="flex items-center justify-between py-1 border-b border-slate-100 dark:border-slate-800">
                    <span className="text-slate-400">Trigger Mechanism</span>
                    <span className="font-mono font-bold text-indigo-600 dark:text-indigo-400 uppercase">
                      {m.trigger_type}
                    </span>
                  </div>

                  <div className="flex items-center justify-between py-1 border-b border-slate-100 dark:border-slate-800">
                    <span className="text-slate-400">Comparison Strategy</span>
                    <span className="font-mono font-medium">{m.comparison_strategy}</span>
                  </div>

                  <div className="flex items-center justify-between py-1 border-b border-slate-100 dark:border-slate-800">
                    <span className="text-slate-400">Retry / Timeout</span>
                    <span className="font-mono">
                      {m.retry_count} retries &bull; {m.timeout_seconds}s timeout
                    </span>
                  </div>

                  <div className="flex items-center justify-between py-1">
                    <span className="text-slate-400">Last Status</span>
                    <span className="font-semibold text-slate-800 dark:text-slate-200">
                      {m.last_status || "IDLE"}
                    </span>
                  </div>
                </div>
              </div>

              <div className="pt-4 mt-4 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between">
                <Button
                  variant="primary"
                  size="sm"
                  disabled={triggeringId === m.id}
                  onClick={() => handleTrigger(m.id)}
                >
                  <Play className={`w-3.5 h-3.5 mr-1.5 ${triggeringId === m.id ? "animate-spin" : ""}`} />
                  {triggeringId === m.id ? "Triggering..." : "Trigger Check"}
                </Button>

                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => handleDelete(m.id)}
                  className="text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/40"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </Button>
              </div>
            </Card>
          ))}
        </div>
      )}

      {/* Configure Monitor Modal */}
      <Modal isOpen={isModalOpen} onClose={() => setIsModalOpen(false)} title="Configure Continuous Monitor">
        <form onSubmit={handleCreate} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">
              Monitor Name *
            </label>
            <Input
              value={formData.name}
              onChange={(e) => setFormData({ ...formData, name: e.target.value })}
              placeholder="e.g. Production CI Authorization Gate"
              required
            />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">
                Trigger Type
              </label>
              <select
                value={formData.trigger_type}
                onChange={(e) => setFormData({ ...formData, trigger_type: e.target.value })}
                className="w-full bg-slate-50 dark:bg-slate-900 border border-slate-300 dark:border-slate-700 rounded-xl px-3 py-2 text-sm"
              >
                <option value="webhook">webhook (CI/CD push/tag)</option>
                <option value="release_tag">release_tag (Auto on release)</option>
                <option value="schedule">schedule (Periodic cron)</option>
                <option value="manual">manual (On-demand only)</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">
                Comparison Strategy
              </label>
              <select
                value={formData.comparison_strategy}
                onChange={(e) => setFormData({ ...formData, comparison_strategy: e.target.value })}
                className="w-full bg-slate-50 dark:bg-slate-900 border border-slate-300 dark:border-slate-700 rounded-xl px-3 py-2 text-sm"
              >
                <option value="parent_release">parent_release (Immediate predecessor)</option>
                <option value="latest_stable">latest_stable (Latest stable release)</option>
                <option value="pinned_baseline">pinned_baseline (Target pinned ID)</option>
              </select>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">
                Retry Limit on Flaky Errors
              </label>
              <Input
                type="number"
                value={formData.retry_count}
                onChange={(e) => setFormData({ ...formData, retry_count: Number(e.target.value) })}
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">
                Timeout Bounds (Seconds)
              </label>
              <Input
                type="number"
                value={formData.timeout_seconds}
                onChange={(e) => setFormData({ ...formData, timeout_seconds: Number(e.target.value) })}
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">
              Webhook Secret Token (Optional HMAC signature verification)
            </label>
            <Input
              type="password"
              value={formData.webhook_secret}
              onChange={(e) => setFormData({ ...formData, webhook_secret: e.target.value })}
              placeholder="HMAC secret token..."
            />
          </div>

          <div className="pt-4 flex justify-end gap-3">
            <Button variant="outline" type="button" onClick={() => setIsModalOpen(false)}>
              Cancel
            </Button>
            <Button variant="primary" type="submit">
              Save Monitor
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

