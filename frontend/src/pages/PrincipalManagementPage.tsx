import React, { useState, useEffect } from "react";
import {
  Users,
  UserPlus,
  Shield,
  Key,
  Lock,
  Building,
  CheckCircle2,
  AlertCircle,
  RefreshCw,
  Trash2,
  Check,
  Eye,
  Sliders,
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
  EmptyState,
} from "../components/ui";
import { useToast } from "../components/ui/Toast";
import { Icon3D } from "../components/icons3d/Icon3D";

interface PrincipalManagementPageProps {
  selectedProject: Project | null;
}

export const PrincipalManagementPage: React.FC<PrincipalManagementPageProps> = ({
  selectedProject,
}) => {
  const { addToast } = useToast();
  const [principals, setPrincipals] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [validatingId, setValidatingId] = useState<string | null>(null);
  const [validationResult, setValidationResult] = useState<any | null>(null);

  // Form State
  const [formData, setFormData] = useState({
    name: "",
    role: "authenticated_user",
    tenant_id: "",
    permissions: "read:all",
    token: "",
    api_key: "",
    username: "",
    password: "",
  });

  const loadPrincipals = async () => {
    if (!selectedProject) return;
    setLoading(true);
    try {
      const data = await api.getPrincipals(selectedProject.id);
      setPrincipals(data);
    } catch (err: any) {
      addToast({ type: "error", title: "Failed to Load", message: err.message });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadPrincipals();
  }, [selectedProject?.id]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedProject) return;
    try {
      const perms = formData.permissions.split(",").map((s) => s.trim()).filter(Boolean);
      const credentials: any = {};
      if (formData.token) credentials.token = formData.token;
      if (formData.api_key) credentials.api_key = formData.api_key;
      if (formData.username && formData.password) {
        credentials.username = formData.username;
        credentials.password = formData.password;
      }

      await api.createPrincipal(selectedProject.id, {
        name: formData.name,
        role: formData.role,
        tenant_id: formData.tenant_id || undefined,
        permissions: perms,
        credentials,
      });

      addToast({ type: "success", title: "Principal Registered", message: `Test persona '${formData.name}' created.` });
      setIsModalOpen(false);
      setFormData({
        name: "",
        role: "authenticated_user",
        tenant_id: "",
        permissions: "read:all",
        token: "",
        api_key: "",
        username: "",
        password: "",
      });
      loadPrincipals();
    } catch (err: any) {
      addToast({ type: "error", title: "Creation Failed", message: err.message });
    }
  };

  const handleValidate = async (id: string) => {
    setValidatingId(id);
    try {
      const res = await api.validatePrincipal(id);
      setValidationResult(res);
      addToast({ type: "success", title: "Principal Validated", message: `${res.name} header synthesis verified.` });
    } catch (err: any) {
      addToast({ type: "error", title: "Validation Failed", message: err.message });
    } finally {
      setValidatingId(null);
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm("Are you sure you want to remove this test principal?")) return;
    try {
      await api.deletePrincipal(id);
      addToast({ type: "success", title: "Principal Removed", message: "Principal successfully deleted." });
      loadPrincipals();
    } catch (err: any) {
      addToast({ type: "error", title: "Delete Failed", message: err.message });
    }
  };

  const getRoleBadgeVariant = (role: string): "critical" | "success" | "warning" | "neutral" | "primary" => {
    switch (role) {
      case "admin":
        return "critical";
      case "resource_owner":
        return "success";
      case "other_tenant_user":
        return "warning";
      case "anonymous":
        return "neutral";
      default:
        return "primary";
    }
  };

  return (
    <div className="space-y-8 animate-fade-in">
      {/* Header Banner */}
      <div className="relative overflow-hidden rounded-3xl bg-gradient-to-r from-slate-900 via-indigo-950 to-slate-900 border border-slate-800 p-8 text-white shadow-2xl">
        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="flex items-start gap-5">
            <Icon3D name="shield" size={56} className="shadow-lg shadow-indigo-500/20" />
            <div>
              <div className="flex items-center gap-3 mb-1">
                <h1 className="text-3xl font-extrabold tracking-tight">Test Principals & Permissions</h1>
                <Badge variant="primary">Phase 13 Active</Badge>
              </div>
              <p className="text-slate-300 max-w-2xl text-sm leading-relaxed">
                Manage test authorization personas across access control hierarchies: anonymous, resource
                owner, other-tenant identity, and administrative credentials with HMAC secret masking.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <Button
              variant="outline"
              size="md"
              onClick={loadPrincipals}
              disabled={loading}
              className="text-white border-slate-700 hover:bg-slate-800"
            >
              <RefreshCw className={`w-4 h-4 mr-2 ${loading ? "animate-spin" : ""}`} />
              Refresh
            </Button>
            <Button
              variant="primary"
              size="md"
              onClick={() => setIsModalOpen(true)}
              className="shadow-xl shadow-indigo-600/30"
            >
              <UserPlus className="w-4 h-4 mr-2" />
              Add Test Principal
            </Button>
          </div>
        </div>
      </div>

      {/* Validation Result Banner */}
      {validationResult && (
        <Card className="p-6 bg-emerald-50/50 dark:bg-emerald-950/20 border-emerald-200 dark:border-emerald-900/60 animate-fade-in">
          <div className="flex items-start justify-between gap-4">
            <div className="flex items-start gap-3">
              <CheckCircle2 className="w-5 h-5 text-emerald-600 mt-0.5" />
              <div>
                <h4 className="text-sm font-bold text-slate-900 dark:text-white">
                  Verification Passed: {validationResult.name} ({validationResult.role})
                </h4>
                <p className="text-xs text-slate-600 dark:text-slate-300 mt-1">
                  Tenant Isolation:{" "}
                  <b>{validationResult.has_tenant_isolation ? validationResult.tenant_id : "Global / Shared"}</b>{" "}
                  &bull; Configured Permissions: <b>{validationResult.permission_count}</b>
                </p>
                <div className="mt-3 bg-white dark:bg-slate-900 p-3 rounded-xl border border-emerald-200 dark:border-emerald-800 text-xs font-mono">
                  <span className="text-[10px] text-slate-400 uppercase font-sans font-bold block mb-1">Synthesized HTTP Headers</span>
                  {Object.entries(validationResult.headers_preview || {}).map(([k, v]: any) => (
                    <div key={k} className="text-slate-700 dark:text-slate-300">
                      <span className="text-indigo-600 dark:text-indigo-400 font-semibold">{k}:</span> {v}
                    </div>
                  ))}
                </div>
              </div>
            </div>
            <button
              onClick={() => setValidationResult(null)}
              className="text-xs text-slate-400 hover:text-slate-600 dark:hover:text-slate-200"
            >
              Dismiss
            </button>
          </div>
        </Card>
      )}

      {/* Principals Roster */}
      {principals.length === 0 && !loading ? (
        <Card className="p-12 text-center">
          <Icon3D name="routes" size={64} className="mx-auto mb-4" />
          <h3 className="text-lg font-bold text-slate-800 dark:text-slate-200">
            No Test Principals Configured
          </h3>
          <p className="text-sm text-slate-500 dark:text-slate-400 max-w-md mx-auto mt-2">
            Configure authorization personas like anonymous, resource owner, other tenant, and admin
            to test access boundaries against your API routes.
          </p>
          <div className="mt-6">
            <Button variant="primary" onClick={() => setIsModalOpen(true)}>
              <UserPlus className="w-4 h-4 mr-2" />
              Add First Principal
            </Button>
          </div>
        </Card>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {principals.map((p) => (
            <Card key={p.id} className="p-6 flex flex-col justify-between hover:shadow-md transition-all">
              <div>
                <div className="flex items-start justify-between gap-3 mb-3">
                  <div className="flex items-center gap-3">
                    <span className="p-2.5 rounded-xl bg-indigo-50 dark:bg-indigo-950/60 text-indigo-600 border border-indigo-100 dark:border-indigo-900">
                      <Shield className="w-5 h-5" />
                    </span>
                    <div>
                      <h3 className="text-base font-bold text-slate-900 dark:text-white">{p.name}</h3>
                      <span className="text-[11px] font-mono text-slate-400">{p.id}</span>
                    </div>
                  </div>
                  <Badge variant={getRoleBadgeVariant(p.role)} size="sm">
                    {p.role}
                  </Badge>
                </div>

                {/* Details */}
                <div className="space-y-2 mt-4 text-xs text-slate-600 dark:text-slate-300">
                  <div className="flex items-center justify-between py-1 border-b border-slate-100 dark:border-slate-800">
                    <span className="text-slate-400 flex items-center gap-1.5">
                      <Building className="w-3.5 h-3.5" /> Tenant ID
                    </span>
                    <span className="font-mono font-medium">{p.tenant_id || "default"}</span>
                  </div>

                  <div className="flex items-center justify-between py-1 border-b border-slate-100 dark:border-slate-800">
                    <span className="text-slate-400 flex items-center gap-1.5">
                      <Lock className="w-3.5 h-3.5" /> Credential Masking
                    </span>
                    <span className="font-mono text-[11px] text-emerald-600 dark:text-emerald-400">
                      {p.has_credentials ? "HMAC Redacted" : "None"}
                    </span>
                  </div>

                  <div className="py-1">
                    <span className="text-slate-400 block mb-1.5">Permissions ({p.permissions?.length || 0})</span>
                    <div className="flex flex-wrap gap-1">
                      {p.permissions?.length === 0 ? (
                        <span className="text-slate-400 italic text-[11px]">No specific permissions</span>
                      ) : (
                        p.permissions.map((perm: string) => (
                          <span
                            key={perm}
                            className="px-2 py-0.5 rounded-md bg-slate-100 dark:bg-slate-800 text-[10px] font-mono text-slate-700 dark:text-slate-300"
                          >
                            {perm}
                          </span>
                        ))
                      )}
                    </div>
                  </div>
                </div>
              </div>

              {/* Actions */}
              <div className="pt-4 mt-4 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between">
                <Button
                  variant="outline"
                  size="sm"
                  disabled={validatingId === p.id}
                  onClick={() => handleValidate(p.id)}
                >
                  <Key className="w-3.5 h-3.5 mr-1.5 text-indigo-500" />
                  {validatingId === p.id ? "Probing..." : "Probe Headers"}
                </Button>

                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => handleDelete(p.id)}
                  className="text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/40"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </Button>
              </div>
            </Card>
          ))}
        </div>
      )}

      {/* Add Principal Modal */}
      <Modal isOpen={isModalOpen} onClose={() => setIsModalOpen(false)} title="Register New Test Principal">
        <form onSubmit={handleCreate} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">
              Principal Display Name *
            </label>
            <Input
              value={formData.name}
              onChange={(e) => setFormData({ ...formData, name: e.target.value })}
              placeholder="e.g. Tenant B Admin or Anonymous Prober"
              required
            />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">
                Access Persona Role *
              </label>
              <select
                value={formData.role}
                onChange={(e) => setFormData({ ...formData, role: e.target.value })}
                className="w-full bg-slate-50 dark:bg-slate-900 border border-slate-300 dark:border-slate-700 rounded-xl px-3 py-2 text-sm"
              >
                <option value="anonymous">anonymous (No Credentials)</option>
                <option value="authenticated_user">authenticated_user</option>
                <option value="resource_owner">resource_owner</option>
                <option value="other_tenant_user">other_tenant_user</option>
                <option value="admin">admin (Superuser)</option>
                <option value="custom_role">custom_role</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">
                Tenant ID (Isolation boundary)
              </label>
              <Input
                value={formData.tenant_id}
                onChange={(e) => setFormData({ ...formData, tenant_id: e.target.value })}
                placeholder="e.g. tenant-corp-a"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">
              Permissions (Comma-separated)
            </label>
            <Input
              value={formData.permissions}
              onChange={(e) => setFormData({ ...formData, permissions: e.target.value })}
              placeholder="read:documents, write:records"
            />
          </div>

          {formData.role !== "anonymous" && (
            <div className="pt-2 border-t border-slate-200 dark:border-slate-800 space-y-3">
              <span className="text-xs font-bold text-slate-500 uppercase tracking-wider block">
                Authentication Secrets (Stored with HMAC Masking)
              </span>

              <div>
                <label className="block text-xs text-slate-500 mb-1">Bearer Token</label>
                <Input
                  type="password"
                  value={formData.token}
                  onChange={(e) => setFormData({ ...formData, token: e.target.value })}
                  placeholder="Bearer token secret..."
                />
              </div>

              <div>
                <label className="block text-xs text-slate-500 mb-1">API Key</label>
                <Input
                  type="password"
                  value={formData.api_key}
                  onChange={(e) => setFormData({ ...formData, api_key: e.target.value })}
                  placeholder="X-API-Key secret..."
                />
              </div>
            </div>
          )}

          <div className="pt-4 flex justify-end gap-3">
            <Button variant="outline" type="button" onClick={() => setIsModalOpen(false)}>
              Cancel
            </Button>
            <Button variant="primary" type="submit">
              Register Principal
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
