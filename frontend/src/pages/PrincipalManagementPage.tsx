import React, { useState, useEffect } from "react";
import {
  Users,
  UserPlus,
  Shield,
  Key,
  CheckCircle2,
  RefreshCw,
  Trash2,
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
      addToast({ type: "critical", title: "Failed to Load", description: err.message });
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

      addToast({ type: "success", title: "Principal Registered", description: `Test persona '${formData.name}' created.` });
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
      addToast({ type: "critical", title: "Creation Failed", description: err.message });
    }
  };

  const handleValidate = async (id: string) => {
    setValidatingId(id);
    try {
      const res = await api.validatePrincipal(id);
      setValidationResult(res);
      addToast({ type: "success", title: "Principal Validated", description: `${res.name} header synthesis verified.` });
    } catch (err: any) {
      addToast({ type: "critical", title: "Validation Failed", description: err.message });
    } finally {
      setValidatingId(null);
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm("Are you sure you want to remove this test principal?")) return;
    try {
      await api.deletePrincipal(id);
      addToast({ type: "success", title: "Principal Removed", description: "Principal successfully deleted." });
      loadPrincipals();
    } catch (err: any) {
      addToast({ type: "critical", title: "Delete Failed", description: err.message });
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
    <div className="space-y-6 animate-fade-in">
      {/* Header Banner */}
      <div className="relative overflow-hidden rounded-2xl bg-gradient-to-r from-slate-900 via-indigo-950 to-slate-900 border border-slate-800 p-6 sm:p-8 text-white shadow-xl">
        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="flex items-start gap-4 sm:gap-5">
            <div className="shrink-0 p-2.5 rounded-2xl bg-white/10 border border-white/20">
              <Icon3D name="shield" size={48} />
            </div>
            <div>
              <div className="flex items-center gap-2.5 mb-1 flex-wrap">
                <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight">Test Principals & Permissions</h1>
                <Badge variant="primary" size="sm">Phase 13 Active</Badge>
              </div>
              <p className="text-slate-300 max-w-2xl text-xs sm:text-sm leading-relaxed">
                Manage test authorization personas across access control hierarchies: anonymous, resource
                owner, other-tenant identity, and administrative credentials with HMAC secret masking.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2.5 shrink-0">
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
              className="shadow-3d"
            >
              <UserPlus className="w-4 h-4 mr-2" />
              Add Test Principal
            </Button>
          </div>
        </div>
      </div>

      {/* Validation Result Banner */}
      {validationResult && (
        <Card className="p-5 bg-emerald-50/60 border-emerald-200 animate-fade-in">
          <div className="flex items-start justify-between gap-4">
            <div className="flex items-start gap-3">
              <CheckCircle2 className="w-5 h-5 text-emerald-600 mt-0.5 shrink-0" />
              <div>
                <h4 className="text-sm font-bold text-slate-900">
                  Verification Passed: {validationResult.name} ({validationResult.role})
                </h4>
                <p className="text-xs text-slate-600 mt-0.5">
                  Tenant Isolation:{" "}
                  <b>{validationResult.has_tenant_isolation ? validationResult.tenant_id : "Global / Shared"}</b>{" "}
                  &bull; Configured Permissions: <b>{validationResult.permission_count}</b>
                </p>
                <div className="mt-2.5 bg-white p-3 rounded-lg border border-emerald-200 text-xs font-mono">
                  <span className="text-[10px] text-slate-400 uppercase font-sans font-bold block mb-1">Synthesized HTTP Headers</span>
                  {Object.entries(validationResult.headers_preview || {}).map(([k, v]: any) => (
                    <div key={k} className="text-slate-700">
                      <span className="text-brand-primary font-semibold">{k}:</span> {v}
                    </div>
                  ))}
                </div>
              </div>
            </div>
            <button
              type="button"
              onClick={() => setValidationResult(null)}
              className="text-xs font-semibold text-slate-400 hover:text-slate-600 cursor-pointer"
            >
              Dismiss
            </button>
          </div>
        </Card>
      )}

      {/* Principals Roster */}
      {principals.length === 0 && !loading ? (
        <Card className="p-12 text-center">
          <div className="flex justify-center mb-4">
            <Icon3D name="routes" size="lg" />
          </div>
          <h3 className="text-base font-bold text-slate-800">
            No Test Principals Configured
          </h3>
          <p className="text-xs text-slate-500 max-w-md mx-auto mt-1 leading-relaxed">
            Configure authorization personas like anonymous, resource owner, other tenant, and admin
            to test access boundaries against your API routes.
          </p>
          <div className="mt-5">
            <Button variant="primary" onClick={() => setIsModalOpen(true)}>
              <UserPlus className="w-4 h-4 mr-2" />
              Add First Principal
            </Button>
          </div>
        </Card>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 sm:gap-6">
          {principals.map((p) => (
            <Card key={p.id} className="p-5 flex flex-col justify-between hover:shadow-card transition-all">
              <div>
                <div className="flex items-start justify-between gap-3 mb-3">
                  <div className="flex items-center gap-2.5">
                    <span className="p-2 rounded-xl bg-slate-100 text-slate-700 border border-slate-200">
                      <Users className="w-4 h-4" />
                    </span>
                    <div>
                      <h3 className="text-sm font-bold text-slate-900">{p.name}</h3>
                      <span className="text-[10px] font-mono text-slate-400 truncate block">{p.id}</span>
                    </div>
                  </div>
                  <Badge variant={getRoleBadgeVariant(p.role)} size="sm">
                    {(p?.role || "").toUpperCase()}
                  </Badge>
                </div>

                <div className="space-y-2 text-xs text-slate-600 pt-2 border-t border-slate-100">
                  <div className="flex items-center justify-between">
                    <span className="text-slate-400">Tenant ID:</span>
                    <span className="font-mono font-semibold text-slate-800">
                      {p.tenant_id || "Global"}
                    </span>
                  </div>

                  <div className="flex items-center justify-between">
                    <span className="text-slate-400">Permissions:</span>
                    <span className="font-mono text-brand-primary font-medium">
                      {(p.permissions || []).length} assigned
                    </span>
                  </div>

                  <div className="flex items-center justify-between">
                    <span className="text-slate-400">Auth Method:</span>
                    <span className="font-mono text-slate-600">
                      {p.credentials?.token ? "Bearer Token" : p.credentials?.api_key ? "API Key" : "Basic / Cookie"}
                    </span>
                  </div>
                </div>

                {/* Permissions Pill Cloud */}
                {(p.permissions || []).length > 0 && (
                  <div className="flex flex-wrap gap-1 mt-3 pt-2 border-t border-slate-100">
                    {p.permissions.slice(0, 4).map((perm: string) => (
                      <span key={perm} className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-slate-100 text-slate-700">
                        {perm}
                      </span>
                    ))}
                    {p.permissions.length > 4 && (
                      <span className="text-[10px] font-mono text-slate-400 px-1 py-0.5">
                        +{p.permissions.length - 4} more
                      </span>
                    )}
                  </div>
                )}
              </div>

              <div className="pt-4 mt-4 border-t border-slate-100 flex items-center justify-between">
                <Button
                  variant="outline"
                  size="xs"
                  disabled={validatingId === p.id}
                  onClick={() => handleValidate(p.id)}
                >
                  <Key className="w-3 h-3 mr-1" />
                  {validatingId === p.id ? "Synthesizing..." : "Synthesize Header"}
                </Button>

                <Button
                  variant="ghost"
                  size="xs"
                  onClick={() => handleDelete(p.id)}
                  className="text-rose-600 hover:bg-rose-50"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </Button>
              </div>
            </Card>
          ))}
        </div>
      )}

      {/* Add Principal Modal */}
      <Modal isOpen={isModalOpen} onClose={() => setIsModalOpen(false)} title="Register Test Principal">
        <form onSubmit={handleCreate} className="space-y-4">
          <Input
            label="Principal Display Name"
            placeholder="e.g. Org Tenant Admin, Alice (Victim), Malloy (Attacker)"
            value={formData.name}
            onChange={(e) => setFormData({ ...formData, name: e.target.value })}
            required
          />

          <div className="grid grid-cols-2 gap-3">
            <Select
              label="Role Persona"
              value={formData.role}
              onChange={(e) => setFormData({ ...formData, role: e.target.value })}
              options={[
                { value: "authenticated_user", label: "Authenticated User (Regular)" },
                { value: "resource_owner", label: "Resource Owner (Victim)" },
                { value: "other_tenant_user", label: "Other Tenant User (Attacker)" },
                { value: "admin", label: "Tenant Administrator" },
                { value: "anonymous", label: "Anonymous / Guest" },
              ]}
            />

            <Input
              label="Tenant ID (Isolation Scope)"
              placeholder="e.g. tenant-org-42"
              value={formData.tenant_id}
              onChange={(e) => setFormData({ ...formData, tenant_id: e.target.value })}
            />
          </div>

          <Input
            label="Discrete Permissions (comma-separated)"
            placeholder="e.g. read:profile, write:documents, billing:view"
            value={formData.permissions}
            onChange={(e) => setFormData({ ...formData, permissions: e.target.value })}
          />

          <div className="pt-2 border-t border-slate-100 space-y-3">
            <span className="text-xs font-semibold text-slate-700 block">Synthesized Credentials (Simulated)</span>
            <div className="grid grid-cols-2 gap-3">
              <Input
                label="Bearer Token"
                placeholder="eyJh..."
                value={formData.token}
                onChange={(e) => setFormData({ ...formData, token: e.target.value })}
              />
              <Input
                label="API Key"
                placeholder="live_..."
                value={formData.api_key}
                onChange={(e) => setFormData({ ...formData, api_key: e.target.value })}
              />
            </div>
          </div>

          <div className="flex justify-end gap-2 pt-4 border-t border-slate-100">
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
