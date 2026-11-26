import React, { useState, useEffect } from "react";
import {
  Activity,
  Plus,
  Play,
  Trash2,
  Radio,
  RotateCw,
  Copy,
  Clock,
  ChevronRight,
  ShieldAlert,
} from "lucide-react";
import { Project } from "../types";
import { api } from "../services/api";
import {
  Button,
  Card,
  Badge,
  Modal,
  Input,
  Select,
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
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [triggeringId, setTriggeringId] = useState<string | null>(null);

  // Form State
  const [formData, setFormData] = useState({
    name: "",
    trigger_type: "on_release",
    comparison_strategy: "previous_release",
    webhook_secret: "whsec_live_9a7d3",
    retry_count: 3,
    timeout_seconds: 300,
    notification_channels: ["ui"],
  });

  const loadMonitors = async () => {
    setLoading(true);
    try {
      const data = await api.getMonitors(selectedProject?.id);
      setMonitors(data);
    } catch (err: any) {
      addToast({ type: "critical", title: "Failed to Load", description: err.message });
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
      addToast({ type: "success", title: "Monitor Configured", description: `Active monitor '${formData.name}' created.` });
      setIsModalOpen(false);
      setFormData({
        name: "",
        trigger_type: "on_release",
        comparison_strategy: "previous_release",
        webhook_secret: "whsec_live_9a7d3",
        retry_count: 3,
        timeout_seconds: 300,
        notification_channels: ["ui"],
      });
      loadMonitors();
    } catch (err: any) {
      addToast({ type: "critical", title: "Creation Failed", description: err.message });
    }
  };

  const handleTrigger = async (id: string) => {
    setTriggeringId(id);
    try {
      const res = await api.triggerMonitor(id);
      addToast({
        type: "success",
        title: "Monitor Triggered",
        description: `Comparison run '${res.run_id}' executed. Result: ${res.status}`,
      });
      loadMonitors();
    } catch (err: any) {
      addToast({ type: "critical", title: "Trigger Failed", description: err.message });
    } finally {
      setTriggeringId(null);
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm("Are you sure you want to delete this monitor?")) return;
    try {
      await api.deleteMonitor(id);
      addToast({ type: "success", title: "Monitor Deleted", description: "Continuous monitor removed." });
      loadMonitors();
    } catch (err: any) {
      addToast({ type: "critical", title: "Delete Failed", description: err.message });
    }
  };

  const webhookUrl = `${window.location.origin}/api/monitors/webhook/gh-push`;

  const copyWebhookUrl = () => {
    navigator.clipboard.writeText(webhookUrl);
    addToast({ type: "success", title: "Copied", description: "Webhook endpoint copied to clipboard." });
  };

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header Banner */}
      <div className="relative overflow-hidden rounded-2xl bg-gradient-to-r from-slate-900 via-indigo-950 to-slate-900 border border-slate-800 p-6 sm:p-8 text-white shadow-xl">
        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="flex items-start gap-4 sm:gap-5">
            <div className="shrink-0 p-2.5 rounded-2xl bg-white/10 border border-white/20">
              <Icon3D name="routes" size={48} />
            </div>
            <div>
              <div className="flex items-center gap-2.5 mb-1 flex-wrap">
                <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight">Continuous Authorization Monitors</h1>
                <Badge variant="primary" size="sm">Phase 13 Active</Badge>
              </div>
              <p className="text-slate-300 max-w-2xl text-xs sm:text-sm leading-relaxed">
                Automate regression detection across CI/CD releases. Trigger comparative SRE and PET analyses
                automatically when new application builds or Git tags are published.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2.5 shrink-0">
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
              className="shadow-3d"
            >
              <Plus className="w-4 h-4 mr-2" />
              Configure Monitor
            </Button>
          </div>
        </div>
      </div>

      {/* CI/CD Integration Webhook Card */}
      <Card className="p-5 sm:p-6 bg-gradient-to-r from-slate-900 to-indigo-950 border border-slate-800 text-white shadow-md">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="flex items-start gap-3 min-w-0">
            <Radio className="w-5 h-5 text-indigo-400 mt-0.5 animate-pulse shrink-0" />
            <div className="min-w-0">
              <h3 className="text-sm font-bold">CI/CD Webhook Listener Endpoint</h3>
              <p className="text-xs text-slate-300 mt-0.5 leading-relaxed">
                Post GitHub / GitLab push or release tags here to automatically trigger regression comparison.
              </p>
              <div className="flex items-center gap-2 mt-3 font-mono text-xs bg-black/40 p-2.5 rounded-lg border border-slate-700 max-w-xl">
                <span className="text-indigo-400 font-bold shrink-0">POST</span>
                <span className="text-slate-200 select-all truncate">{webhookUrl}</span>
                <button
                  type="button"
                  onClick={copyWebhookUrl}
                  className="ml-auto p-1 text-slate-400 hover:text-white transition-colors cursor-pointer shrink-0"
                >
                  <Copy className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>
          </div>

          <div className="md:text-right shrink-0">
            <Badge variant="success" size="sm">Active Listener</Badge>
            <p className="text-[11px] text-slate-400 mt-1 font-mono">Deduplication: On</p>
          </div>
        </div>
      </Card>

      {/* Monitors Roster */}
      {monitors.length === 0 && !loading ? (
        <Card className="p-12 text-center">
          <div className="flex justify-center mb-4">
            <Icon3D name="applications" size="lg" />
          </div>
          <h3 className="text-base font-bold text-slate-800">
            No Active Monitors Configured
          </h3>
          <p className="text-xs text-slate-500 max-w-md mx-auto mt-1 leading-relaxed">
            Set up a continuous monitor to watch releases and catch authorization regressions automatically
            without manual security audits.
          </p>
          <div className="mt-5">
            <Button variant="primary" onClick={() => setIsModalOpen(true)}>
              <Plus className="w-4 h-4 mr-2" />
              Configure First Monitor
            </Button>
          </div>
        </Card>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 sm:gap-6">
          {monitors.map((m) => (
            <Card key={m.id} className="p-5 flex flex-col justify-between hover:shadow-card transition-all">
              <div>
                <div className="flex items-start justify-between gap-3 mb-3">
                  <div className="flex items-center gap-2.5">
                    <span className="p-2 rounded-xl bg-indigo-50 text-brand-primary border border-indigo-100">
                      <Activity className="w-4 h-4" />
                    </span>
                    <div>
                      <h3 className="text-sm font-bold text-slate-900">{m.name}</h3>
                      <span className="text-[10px] font-mono text-slate-400 block truncate">{m.id}</span>
                    </div>
                  </div>
                  <Badge variant={m.enabled ? "success" : "neutral"} size="sm">
                    {m.enabled ? "ENABLED" : "PAUSED"}
                  </Badge>
                </div>

                <div className="space-y-1.5 text-xs text-slate-600 pt-2 border-t border-slate-100">
                  <div className="flex items-center justify-between py-1 border-b border-slate-100">
                    <span className="text-slate-400">Trigger Mechanism</span>
                    <span className="font-mono font-bold text-brand-primary uppercase text-[11px]">
                      {m.trigger_type}
                    </span>
                  </div>

                  <div className="flex items-center justify-between py-1 border-b border-slate-100">
                    <span className="text-slate-400">Comparison Strategy</span>
                    <span className="font-mono font-medium text-slate-800">{m.comparison_strategy}</span>
                  </div>

                  <div className="flex items-center justify-between py-1 border-b border-slate-100">
                    <span className="text-slate-400">Retry / Timeout</span>
                    <span className="font-mono text-slate-600">
                      {m.retry_count} retries &bull; {m.timeout_seconds}s timeout
                    </span>
                  </div>

                  <div className="flex items-center justify-between py-1">
                    <span className="text-slate-400">Last Status</span>
                    <span className="font-semibold text-slate-800">
                      {m.last_status || "IDLE"}
                    </span>
                  </div>
                </div>
              </div>

              <div className="pt-4 mt-4 border-t border-slate-100 flex items-center justify-between">
                <Button
                  variant="primary"
                  size="xs"
                  disabled={triggeringId === m.id}
                  onClick={() => handleTrigger(m.id)}
                >
                  <Play className={`w-3 h-3 mr-1 ${triggeringId === m.id ? "animate-spin" : ""}`} />
                  {triggeringId === m.id ? "Triggering..." : "Trigger Check"}
                </Button>

                <Button
                  variant="ghost"
                  size="xs"
                  onClick={() => handleDelete(m.id)}
                  className="text-rose-600 hover:bg-rose-50"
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
          <Input
            label="Monitor Name"
            placeholder="e.g. Master Branch Nightly Authorization Check"
            value={formData.name}
            onChange={(e) => setFormData({ ...formData, name: e.target.value })}
            required
          />

          <div className="grid grid-cols-2 gap-3">
            <Select
              label="Trigger Trigger Type"
              value={formData.trigger_type}
              onChange={(e) => setFormData({ ...formData, trigger_type: e.target.value })}
              options={[
                { value: "on_release", label: "On Every New Release" },
                { value: "nightly", label: "Nightly Cron Run" },
                { value: "webhook", label: "CI/CD Webhook Invocations" },
              ]}
            />
            <Select
              label="Comparison Strategy"
              value={formData.comparison_strategy}
              onChange={(e) => setFormData({ ...formData, comparison_strategy: e.target.value })}
              options={[
                { value: "previous_release", label: "Against Immediate Previous" },
                { value: "stable_baseline", label: "Against Known Stable Release" },
              ]}
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <Input
              label="Max Retries"
              type="number"
              value={formData.retry_count}
              onChange={(e) => setFormData({ ...formData, retry_count: parseInt(e.target.value) || 3 })}
            />
            <Input
              label="Timeout (seconds)"
              type="number"
              value={formData.timeout_seconds}
              onChange={(e) => setFormData({ ...formData, timeout_seconds: parseInt(e.target.value) || 300 })}
            />
          </div>

          <div className="flex justify-end gap-2 pt-4 border-t border-slate-100">
            <Button variant="outline" type="button" onClick={() => setIsModalOpen(false)}>
              Cancel
            </Button>
            <Button variant="primary" type="submit">
              Start Monitor
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
