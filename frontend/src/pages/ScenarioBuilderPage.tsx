import React, { useState, useEffect } from "react";
import {
  Play,
  Plus,
  Sliders,
  CheckCircle2,
  AlertTriangle,
  RefreshCw,
  Trash2,
  Layers,
  Database,
  ArrowRight,
  ShieldAlert,
  Send,
  Zap,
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

interface ScenarioBuilderPageProps {
  selectedProject: Project | null;
}

export const ScenarioBuilderPage: React.FC<ScenarioBuilderPageProps> = ({
  selectedProject,
}) => {
  const { addToast } = useToast();
  const [scenarios, setScenarios] = useState<any[]>([]);
  const [principals, setPrincipals] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [runningId, setRunningId] = useState<string | null>(null);
  const [runningAll, setRunningAll] = useState(false);
  const [batchResult, setBatchResult] = useState<any | null>(null);
  const [lastResults, setLastResults] = useState<{ [id: string]: any }>({});
  const [isModalOpen, setIsModalOpen] = useState(false);

  const [formData, setFormData] = useState({
    name: "",
    description: "",
    method: "GET",
    route: "/api/resources/{id}",
    principal_id: "",
    resource_id: "res-101",
    tenant_id: "",
    operation_type: "read",
    expected_legitimate_status: 200,
    expected_unauthorized_status: 403,
  });

  const loadData = async () => {
    if (!selectedProject) return;
    setLoading(true);
    try {
      const [scenData, princData] = await Promise.all([
        api.getScenarios(selectedProject.id),
        api.getPrincipals(selectedProject.id),
      ]);
      setScenarios(scenData);
      setPrincipals(princData);
      if (princData.length > 0 && !formData.principal_id) {
        setFormData((prev) => ({ ...prev, principal_id: princData[0].id }));
      }
    } catch (err: any) {
      addToast({ type: "error", title: "Failed to Load Scenarios", message: err.message });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [selectedProject?.id]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedProject) return;
    try {
      await api.createScenario(selectedProject.id, formData);
      addToast({ type: "success", title: "Scenario Created", message: `Defined scenario '${formData.name}'.` });
      setIsModalOpen(false);
      setFormData({
        name: "",
        description: "",
        method: "GET",
        route: "/api/resources/{id}",
        principal_id: principals[0]?.id || "",
        resource_id: "res-101",
        tenant_id: "",
        operation_type: "read",
        expected_legitimate_status: 200,
        expected_unauthorized_status: 403,
      });
      loadData();
    } catch (err: any) {
      addToast({ type: "error", title: "Creation Failed", message: err.message });
    }
  };

  const handleRunSingle = async (id: string) => {
    setRunningId(id);
    try {
      const res = await api.runScenario(id);
      setLastResults((prev) => ({ ...prev, [id]: res }));
      if (res.outcome === "PASS") {
        addToast({ type: "success", title: "Scenario Passed", message: `Status ${res.actual_status} matched invariant.` });
      } else if (res.outcome === "REGRESSION") {
        addToast({ type: "error", title: "Regression Detected", message: `Unexpected status ${res.actual_status} (expected ${res.expected_unauthorized_status}).` });
      } else {
        addToast({ type: "warning", title: "Scenario Failed", message: `Outcome: ${res.outcome}` });
      }
    } catch (err: any) {
      addToast({ type: "error", title: "Execution Failed", message: err.message });
    } finally {
      setRunningId(null);
    }
  };

  const handleRunAll = async () => {
    if (!selectedProject) return;
    setRunningAll(true);
    try {
      const res = await api.runAllScenarios(selectedProject.id);
      setBatchResult(res);
      // Map individual results into dictionary
      const resultMap: any = {};
      res.results.forEach((r: any) => {
        resultMap[r.scenario_id] = r;
      });
      setLastResults(resultMap);

      if (res.regressions > 0) {
        addToast({
          type: "error",
          title: "Batch Scan Complete",
          message: `${res.regressions} authorization regression(s) detected!`,
        });
      } else {
        addToast({
          type: "success",
          title: "All Scenarios Verified",
          message: `${res.passed}/${res.total_scenarios} scenarios passed successfully.`,
        });
      }
    } catch (err: any) {
      addToast({ type: "error", title: "Batch Run Failed", message: err.message });
    } finally {
      setRunningAll(false);
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm("Are you sure you want to delete this scenario?")) return;
    try {
      await api.deleteScenario(id);
      addToast({ type: "success", title: "Scenario Deleted", message: "Scenario removed." });
      loadData();
    } catch (err: any) {
      addToast({ type: "error", title: "Delete Failed", message: err.message });
    }
  };

  return (
    <div className="space-y-8 animate-fade-in">
      {/* Header Banner */}
      <div className="relative overflow-hidden rounded-3xl bg-gradient-to-r from-slate-900 via-indigo-950 to-slate-900 border border-slate-800 p-8 text-white shadow-2xl">
        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="flex items-start gap-5">
            <Icon3D name="code" size={56} className="shadow-lg shadow-indigo-500/20" />
            <div>
              <div className="flex items-center gap-3 mb-1">
                <h1 className="text-3xl font-extrabold tracking-tight">Authorization Scenario Builder</h1>
                <Badge variant="primary">Phase 13 Active</Badge>
              </div>
              <p className="text-slate-300 max-w-2xl text-sm leading-relaxed">
                Design custom broken-access-control probing matrices specifying HTTP methods, route templates,
                target principal personas, operations, and expected access invariants.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <Button
              variant="outline"
              size="md"
              onClick={handleRunAll}
              disabled={runningAll || scenarios.length === 0}
              className="text-white border-slate-700 hover:bg-slate-800"
            >
              <Zap className={`w-4 h-4 mr-2 ${runningAll ? "animate-spin" : ""}`} />
              Run All Scenarios ({scenarios.length})
            </Button>
            <Button
              variant="primary"
              size="md"
              onClick={() => setIsModalOpen(true)}
              className="shadow-xl shadow-indigo-600/30"
            >
              <Plus className="w-4 h-4 mr-2" />
              Build Scenario
            </Button>
          </div>
        </div>
      </div>

      {/* Batch Execution Results Summary */}
      {batchResult && (
        <div className="grid grid-cols-1 sm:grid-cols-4 gap-4 animate-fade-in">
          <div className="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm flex items-center justify-between">
            <div>
              <span className="text-xs text-slate-400 font-medium">Total Evaluated</span>
              <p className="text-2xl font-bold text-slate-900 dark:text-white mt-1">{batchResult.total_scenarios}</p>
            </div>
            <Icon3D name="routes" size={28} />
          </div>

          <div className="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm flex items-center justify-between">
            <div>
              <span className="text-xs text-emerald-500 font-medium">Passed Invariants</span>
              <p className="text-2xl font-bold text-emerald-600 mt-1">{batchResult.passed}</p>
            </div>
            <CheckCircle2 className="w-6 h-6 text-emerald-500" />
          </div>

          <div className="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm flex items-center justify-between">
            <div>
              <span className="text-xs text-rose-500 font-medium">BAC Regressions</span>
              <p className="text-2xl font-bold text-rose-600 mt-1">{batchResult.regressions}</p>
            </div>
            <AlertTriangle className="w-6 h-6 text-rose-500" />
          </div>

          <div className="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm flex items-center justify-between">
            <div>
              <span className="text-xs text-amber-500 font-medium">Failed / Errors</span>
              <p className="text-2xl font-bold text-amber-600 mt-1">{batchResult.failed}</p>
            </div>
            <ShieldAlert className="w-6 h-6 text-amber-500" />
          </div>
        </div>
      )}

      {/* Scenarios Table */}
      {scenarios.length === 0 && !loading ? (
        <Card className="p-12 text-center">
          <Icon3D name="releases" size={64} className="mx-auto mb-4" />
          <h3 className="text-lg font-bold text-slate-800 dark:text-slate-200">
            No Authorization Scenarios Defined
          </h3>
          <p className="text-sm text-slate-500 dark:text-slate-400 max-w-md mx-auto mt-2">
            Build repeatable security scenarios to assert that routes enforce proper access boundaries
            across read, create, update, delete, bulk, or nested operations.
          </p>
          <div className="mt-6">
            <Button variant="primary" onClick={() => setIsModalOpen(true)}>
              <Plus className="w-4 h-4 mr-2" />
              Create First Scenario
            </Button>
          </div>
        </Card>
      ) : (
        <div className="space-y-4">
          {scenarios.map((s) => {
            const runInfo = lastResults[s.id];
            const princ = principals.find((p) => p.id === s.principal_id);

            return (
              <Card key={s.id} className="p-5 flex flex-col md:flex-row md:items-center justify-between gap-4 hover:shadow-md transition-all">
                <div className="flex items-start gap-4">
                  <span className="p-3 rounded-2xl bg-indigo-50 dark:bg-indigo-950/60 text-indigo-600 border border-indigo-100 dark:border-indigo-900">
                    <Layers className="w-5 h-5" />
                  </span>

                  <div>
                    <div className="flex items-center gap-3">
                      <h4 className="text-sm font-bold text-slate-900 dark:text-white">{s.name}</h4>
                      <Badge variant="neutral" size="sm">{s.operation_type}</Badge>
                      {runInfo && (
                        <Badge
                          variant={
                            runInfo.outcome === "PASS"
                              ? "success"
                              : runInfo.outcome === "REGRESSION"
                              ? "critical"
                              : "warning"
                          }
                          size="sm"
                        >
                          {runInfo.outcome}
                        </Badge>
                      )}
                    </div>

                    <div className="flex flex-wrap items-center gap-3 mt-2 text-xs font-mono text-slate-600 dark:text-slate-300">
                      <span className="px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 font-bold text-indigo-600 dark:text-indigo-400">
                        {s.method}
                      </span>
                      <span>{s.route}</span>
                      <span className="text-slate-400">&bull;</span>
                      <span className="font-sans text-slate-500">
                        Persona: <b>{princ ? `${princ.name} (${princ.role})` : "Unassigned"}</b>
                      </span>
                      <span className="text-slate-400">&bull;</span>
                      <span className="text-slate-500 font-sans">
                        Expect: <b>{s.expected_legitimate_status}</b> / <b>{s.expected_unauthorized_status}</b>
                      </span>
                    </div>

                    {runInfo && (
                      <div className="mt-2 text-[11px] text-slate-500 flex items-center gap-3">
                        <span>Actual Status: <b className="font-mono text-slate-800 dark:text-slate-200">{runInfo.actual_status}</b></span>
                        <span>Latency: <b className="font-mono">{runInfo.latency_ms}ms</b></span>
                        <span className="italic">Executed at {runInfo.executed_at?.slice(11, 19)} UTC</span>
                      </div>
                    )}
                  </div>
                </div>

                <div className="flex items-center gap-2 self-end md:self-center">
                  <Button
                    variant="primary"
                    size="sm"
                    disabled={runningId === s.id}
                    onClick={() => handleRunSingle(s.id)}
                    className="shadow-sm"
                  >
                    <Play className={`w-3.5 h-3.5 mr-1.5 ${runningId === s.id ? "animate-spin" : ""}`} />
                    {runningId === s.id ? "Probing..." : "Run Test"}
                  </Button>

                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => handleDelete(s.id)}
                    className="text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/40"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </Button>
                </div>
              </Card>
            );
          })}
        </div>
      )}

      {/* Create Scenario Modal */}
      <Modal isOpen={isModalOpen} onClose={() => setIsModalOpen(false)} title="Build Authorization Test Scenario">
        <form onSubmit={handleCreate} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">
              Scenario Name *
            </label>
            <Input
              value={formData.name}
              onChange={(e) => setFormData({ ...formData, name: e.target.value })}
              placeholder="e.g. Prevent Tenant B Document Exfiltration"
              required
            />
          </div>

          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">HTTP Method</label>
              <select
                value={formData.method}
                onChange={(e) => setFormData({ ...formData, method: e.target.value })}
                className="w-full bg-slate-50 dark:bg-slate-900 border border-slate-300 dark:border-slate-700 rounded-xl px-3 py-2 text-sm font-mono"
              >
                <option value="GET">GET</option>
                <option value="POST">POST</option>
                <option value="PUT">PUT</option>
                <option value="DELETE">DELETE</option>
                <option value="PATCH">PATCH</option>
              </select>
            </div>

            <div className="col-span-2">
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">Route Path Template *</label>
              <Input
                value={formData.route}
                onChange={(e) => setFormData({ ...formData, route: e.target.value })}
                placeholder="/api/documents/{id}"
                required
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">Test Principal Persona</label>
              <select
                value={formData.principal_id}
                onChange={(e) => setFormData({ ...formData, principal_id: e.target.value })}
                className="w-full bg-slate-50 dark:bg-slate-900 border border-slate-300 dark:border-slate-700 rounded-xl px-3 py-2 text-sm"
              >
                {principals.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name} ({p.role})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">Operation Classification</label>
              <select
                value={formData.operation_type}
                onChange={(e) => setFormData({ ...formData, operation_type: e.target.value })}
                className="w-full bg-slate-50 dark:bg-slate-900 border border-slate-300 dark:border-slate-700 rounded-xl px-3 py-2 text-sm"
              >
                <option value="read">read (Retrieve record)</option>
                <option value="create">create (Insert record)</option>
                <option value="update">update (Modify record)</option>
                <option value="delete">delete (Purge record)</option>
                <option value="list">list (Query collection)</option>
                <option value="bulk">bulk (Batch mass mutation)</option>
                <option value="archived">archived (Access tombstoned)</option>
                <option value="nested">nested (Sub-resource hierarchy)</option>
              </select>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">Resource ID</label>
              <Input
                value={formData.resource_id}
                onChange={(e) => setFormData({ ...formData, resource_id: e.target.value })}
                placeholder="doc-101"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">Tenant ID</label>
              <Input
                value={formData.tenant_id}
                onChange={(e) => setFormData({ ...formData, tenant_id: e.target.value })}
                placeholder="tenant-corp-a"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4 pt-2 border-t border-slate-200 dark:border-slate-800">
            <div>
              <label className="block text-xs font-semibold text-emerald-600 dark:text-emerald-400 mb-1">Expected Legitimate HTTP Status</label>
              <Input
                type="number"
                value={formData.expected_legitimate_status}
                onChange={(e) => setFormData({ ...formData, expected_legitimate_status: Number(e.target.value) })}
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-rose-600 dark:text-rose-400 mb-1">Expected Unauthorized HTTP Status</label>
              <Input
                type="number"
                value={formData.expected_unauthorized_status}
                onChange={(e) => setFormData({ ...formData, expected_unauthorized_status: Number(e.target.value) })}
              />
            </div>
          </div>

          <div className="pt-4 flex justify-end gap-3">
            <Button variant="outline" type="button" onClick={() => setIsModalOpen(false)}>
              Cancel
            </Button>
            <Button variant="primary" type="submit">
              Save Scenario
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
