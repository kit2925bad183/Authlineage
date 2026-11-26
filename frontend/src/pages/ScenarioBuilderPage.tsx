import React, { useState, useEffect } from "react";
import {
  Code,
  Play,
  Plus,
  Trash2,
  CheckCircle2,
  AlertTriangle,
  Zap,
  Sliders,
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
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [runningId, setRunningId] = useState<string | null>(null);
  const [runningAll, setRunningAll] = useState(false);
  const [lastResults, setLastResults] = useState<Record<string, any>>({});
  const [batchResult, setBatchResult] = useState<any | null>(null);

  // Form State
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
      const [scList, prList] = await Promise.all([
        api.getScenarios(selectedProject.id),
        api.getPrincipals(selectedProject.id),
      ]);
      setScenarios(scList);
      setPrincipals(prList);
      if (prList.length > 0 && !formData.principal_id) {
        setFormData((prev) => ({ ...prev, principal_id: prList[0].id }));
      }
    } catch (err: any) {
      addToast({ type: "critical", title: "Failed to Load", description: err.message });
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
      addToast({ type: "success", title: "Scenario Created", description: `Defined scenario '${formData.name}'.` });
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
      addToast({ type: "critical", title: "Creation Failed", description: err.message });
    }
  };

  const handleRunSingle = async (id: string) => {
    setRunningId(id);
    try {
      const res = await api.runScenario(id);
      setLastResults((prev) => ({ ...prev, [id]: res }));
      if (res.outcome === "PASS") {
        addToast({ type: "success", title: "Scenario Passed", description: `Status ${res.actual_status} matched invariant.` });
      } else if (res.outcome === "REGRESSION") {
        addToast({ type: "critical", title: "Regression Detected", description: `Unexpected status ${res.actual_status} (expected ${res.expected_unauthorized_status}).` });
      } else {
        addToast({ type: "warning", title: "Scenario Inconclusive", description: `Outcome: ${res.outcome}` });
      }
    } catch (err: any) {
      addToast({ type: "critical", title: "Execution Failed", description: err.message });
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
      const resultMap: any = {};
      res.results.forEach((r: any) => {
        resultMap[r.scenario_id] = r;
      });
      setLastResults(resultMap);

      if (res.regressions > 0) {
        addToast({
          type: "critical",
          title: "Batch Scan Complete",
          description: `${res.regressions} authorization regression(s) detected!`,
        });
      } else {
        addToast({
          type: "success",
          title: "All Scenarios Verified",
          description: `${res.passed}/${res.total_scenarios} scenarios passed successfully.`,
        });
      }
    } catch (err: any) {
      addToast({ type: "critical", title: "Batch Run Failed", description: err.message });
    } finally {
      setRunningAll(false);
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm("Are you sure you want to delete this scenario?")) return;
    try {
      await api.deleteScenario(id);
      addToast({ type: "success", title: "Scenario Deleted", description: "Scenario removed." });
      loadData();
    } catch (err: any) {
      addToast({ type: "critical", title: "Delete Failed", description: err.message });
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header Banner */}
      <div className="relative overflow-hidden rounded-2xl bg-gradient-to-r from-slate-900 via-indigo-950 to-slate-900 border border-slate-800 p-6 sm:p-8 text-white shadow-xl">
        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="flex items-start gap-4 sm:gap-5">
            <div className="shrink-0 p-2.5 rounded-2xl bg-white/10 border border-white/20">
              <Icon3D name="code" size={48} />
            </div>
            <div>
              <div className="flex items-center gap-2.5 mb-1 flex-wrap">
                <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight">Authorization Scenario Builder</h1>
                <Badge variant="primary" size="sm">Phase 13 Active</Badge>
              </div>
              <p className="text-slate-300 max-w-2xl text-xs sm:text-sm leading-relaxed">
                Design custom broken-access-control probing matrices specifying HTTP methods, route templates,
                target principal personas, operations, and expected access invariants.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2.5 shrink-0">
            <Button
              variant="outline"
              size="md"
              onClick={handleRunAll}
              disabled={runningAll || scenarios.length === 0}
              className="text-white border-slate-700 hover:bg-slate-800"
            >
              <Zap className={`w-4 h-4 mr-2 ${runningAll ? "animate-spin" : ""}`} />
              Run All ({scenarios.length})
            </Button>
            <Button
              variant="primary"
              size="md"
              onClick={() => setIsModalOpen(true)}
              className="shadow-3d"
            >
              <Plus className="w-4 h-4 mr-2" />
              Build Scenario
            </Button>
          </div>
        </div>
      </div>

      {/* Batch Execution Results Summary */}
      {batchResult && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 sm:gap-4 animate-fade-in">
          <div className="p-4 rounded-xl bg-white border border-brand-border shadow-xs flex items-center justify-between">
            <div>
              <span className="text-[11px] text-slate-400 font-mono uppercase font-bold">Total Evaluated</span>
              <p className="text-xl sm:text-2xl font-bold font-mono text-slate-900 mt-1">{batchResult.total_scenarios}</p>
            </div>
            <Icon3D name="routes" size="sm" />
          </div>

          <div className="p-4 rounded-xl bg-white border border-brand-border shadow-xs flex items-center justify-between">
            <div>
              <span className="text-[11px] text-emerald-600 font-mono uppercase font-bold">Passed</span>
              <p className="text-xl sm:text-2xl font-bold font-mono text-emerald-600 mt-1">{batchResult.passed}</p>
            </div>
            <CheckCircle2 className="w-6 h-6 text-emerald-500" />
          </div>

          <div className="p-4 rounded-xl bg-white border border-brand-border shadow-xs flex items-center justify-between">
            <div>
              <span className="text-[11px] text-rose-600 font-mono uppercase font-bold">Regressions</span>
              <p className="text-xl sm:text-2xl font-bold font-mono text-rose-600 mt-1">{batchResult.regressions}</p>
            </div>
            <AlertTriangle className="w-6 h-6 text-rose-500" />
          </div>

          <div className="p-4 rounded-xl bg-white border border-brand-border shadow-xs flex items-center justify-between">
            <div>
              <span className="text-[11px] text-amber-600 font-mono uppercase font-bold">Failed / Errors</span>
              <p className="text-xl sm:text-2xl font-bold font-mono text-amber-600 mt-1">{batchResult.failed}</p>
            </div>
            <ShieldAlert className="w-6 h-6 text-amber-500" />
          </div>
        </div>
      )}

      {/* Scenarios Table */}
      {scenarios.length === 0 && !loading ? (
        <Card className="p-12 text-center">
          <div className="flex justify-center mb-4">
            <Icon3D name="releases" size="lg" />
          </div>
          <h3 className="text-base font-bold text-slate-800">
            No Authorization Scenarios Defined
          </h3>
          <p className="text-xs text-slate-500 max-w-md mx-auto mt-1 leading-relaxed">
            Build repeatable security scenarios to assert that routes enforce proper access boundaries
            when queried by specific test identities.
          </p>
          <div className="mt-5">
            <Button variant="primary" onClick={() => setIsModalOpen(true)}>
              <Plus className="w-4 h-4 mr-2" />
              Build First Scenario
            </Button>
          </div>
        </Card>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 sm:gap-6">
          {scenarios.map((sc) => {
            const outcome = lastResults[sc.id];

            return (
              <Card key={sc.id} className="p-5 flex flex-col justify-between hover:shadow-card transition-all">
                <div>
                  <div className="flex items-start justify-between gap-3 mb-3">
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-xs font-bold px-2 py-0.5 rounded bg-blue-50 text-brand-primary">
                          {sc.method}
                        </span>
                        <h3 className="text-sm font-bold text-slate-900">{sc.name}</h3>
                      </div>
                      <span className="font-mono text-xs text-slate-600 mt-1 block truncate">
                        {sc.route}
                      </span>
                    </div>

                    {outcome ? (
                      <Badge
                        variant={outcome.outcome === "PASS" ? "success" : outcome.outcome === "REGRESSION" ? "critical" : "warning"}
                        size="sm"
                      >
                        {outcome.outcome}
                      </Badge>
                    ) : (
                      <Badge variant="neutral" size="sm">READY</Badge>
                    )}
                  </div>

                  <p className="text-xs text-slate-500 line-clamp-2 mb-3">
                    {sc.description || "Custom authorization assertion testing route isolation."}
                  </p>

                  <div className="space-y-1.5 text-xs text-slate-600 pt-2 border-t border-slate-100 font-mono">
                    <div className="flex items-center justify-between">
                      <span className="text-slate-400 font-sans">Testing Identity:</span>
                      <span className="text-indigo-600 font-semibold">{sc.principal_name || sc.principal_id}</span>
                    </div>
                    <div className="flex items-center justify-between">
                      <span className="text-slate-400 font-sans">Expected Legitimate:</span>
                      <span className="text-emerald-600">{sc.expected_legitimate_status} OK</span>
                    </div>
                    <div className="flex items-center justify-between">
                      <span className="text-slate-400 font-sans">Expected Unauthorized:</span>
                      <span className="text-amber-600">{sc.expected_unauthorized_status} Forbidden</span>
                    </div>

                    {outcome && (
                      <div className="mt-2.5 p-2 rounded-lg bg-slate-50 border border-slate-200 text-xs">
                        <div className="flex items-center justify-between">
                          <span className="font-sans font-bold text-slate-700">Actual Probe Status:</span>
                          <span className={`font-bold ${outcome.outcome === "PASS" ? "text-emerald-600" : "text-rose-600"}`}>
                            HTTP {outcome.actual_status}
                          </span>
                        </div>
                        <p className="text-[11px] font-sans text-slate-500 mt-1">{outcome.message}</p>
                      </div>
                    )}
                  </div>
                </div>

                <div className="pt-4 mt-4 border-t border-slate-100 flex items-center justify-between">
                  <Button
                    variant="primary"
                    size="xs"
                    disabled={runningId === sc.id}
                    onClick={() => handleRunSingle(sc.id)}
                  >
                    <Play className={`w-3 h-3 mr-1 ${runningId === sc.id ? "animate-spin" : ""}`} />
                    {runningId === sc.id ? "Executing..." : "Run Probe"}
                  </Button>

                  <Button
                    variant="ghost"
                    size="xs"
                    onClick={() => handleDelete(sc.id)}
                    className="text-rose-600 hover:bg-rose-50"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </Button>
                </div>
              </Card>
            );
          })}
        </div>
      )}

      {/* Build Scenario Modal */}
      <Modal isOpen={isModalOpen} onClose={() => setIsModalOpen(false)} title="Define Authorization Scenario">
        <form onSubmit={handleCreate} className="space-y-4">
          <Input
            label="Scenario Name"
            placeholder="e.g. Cross-Tenant Document Read Prevention"
            value={formData.name}
            onChange={(e) => setFormData({ ...formData, name: e.target.value })}
            required
          />

          <div className="grid grid-cols-3 gap-3">
            <Select
              label="HTTP Method"
              value={formData.method}
              onChange={(e) => setFormData({ ...formData, method: e.target.value })}
              options={[
                { value: "GET", label: "GET" },
                { value: "POST", label: "POST" },
                { value: "PUT", label: "PUT" },
                { value: "PATCH", label: "PATCH" },
                { value: "DELETE", label: "DELETE" },
              ]}
            />
            <div className="col-span-2">
              <Input
                label="Target Route Template"
                placeholder="/api/documents/{id}"
                value={formData.route}
                onChange={(e) => setFormData({ ...formData, route: e.target.value })}
                required
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <Select
              label="Probing Identity Persona"
              value={formData.principal_id}
              onChange={(e) => setFormData({ ...formData, principal_id: e.target.value })}
              options={principals.map((p) => ({ value: p.id, label: `${p.name} (${p.role})` }))}
            />
            <Select
              label="Operation Intent"
              value={formData.operation_type}
              onChange={(e) => setFormData({ ...formData, operation_type: e.target.value })}
              options={[
                { value: "read", label: "Read / Fetch" },
                { value: "write", label: "Write / Create" },
                { value: "update", label: "Update / Modify" },
                { value: "delete", label: "Delete / Destroy" },
              ]}
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <Input
              label="Expected Legitimate Code"
              type="number"
              value={formData.expected_legitimate_status}
              onChange={(e) => setFormData({ ...formData, expected_legitimate_status: parseInt(e.target.value) || 200 })}
            />
            <Input
              label="Expected Unauthorized Code"
              type="number"
              value={formData.expected_unauthorized_status}
              onChange={(e) => setFormData({ ...formData, expected_unauthorized_status: parseInt(e.target.value) || 403 })}
            />
          </div>

          <Input
            label="Scenario Description / Invariant Note"
            placeholder="Ensure Tenant B user cannot access Tenant A documents via IDOR."
            value={formData.description}
            onChange={(e) => setFormData({ ...formData, description: e.target.value })}
          />

          <div className="flex justify-end gap-2 pt-4 border-t border-slate-100">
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
