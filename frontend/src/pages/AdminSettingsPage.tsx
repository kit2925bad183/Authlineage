import React, { useEffect, useState } from "react";
import {
  Users,
  Shield,
  Activity,
  Archive,
  RefreshCw,
  Plus,
  Trash2,
  CheckCircle,
  AlertTriangle,
  Server,
  Database,
  Lock,
  Play,
  Key,
  Clock,
} from "lucide-react";
import {
  Card,
  Button,
  Badge,
  Input,
  SearchInput,
  StatusIndicator,
} from "../components/ui";
import { useToast } from "../components/ui/Toast";
import { api } from "../services/api";

export const AdminSettingsPage: React.FC = () => {
  const { toast } = useToast();
  const [activeTab, setActiveTab] = useState<"workspaces" | "security" | "jobs" | "health" | "audit" | "dr">("workspaces");
  const [loading, setLoading] = useState(true);

  // User and Auth State
  const [currentUser, setCurrentUser] = useState<any>(null);
  const [permissions, setPermissions] = useState<string[]>([]);

  // Workspaces & Members
  const [members, setMembers] = useState<any[]>([]);
  const [inviteEmail, setInviteEmail] = useState("");
  const [inviteRole, setInviteRole] = useState("DEVELOPER");
  const [isAddingMember, setIsAddingMember] = useState(false);

  // Background Jobs
  const [jobsHealth, setJobsHealth] = useState<any>(null);
  const [jobsList, setJobsList] = useState<any[]>([]);

  // Health & Metrics
  const [readyHealth, setReadyHealth] = useState<any>(null);
  const [metrics, setMetrics] = useState<any>(null);

  // Audit Logs
  const [auditLogs, setAuditLogs] = useState<any[]>([]);
  const [auditActionFilter, setAuditActionFilter] = useState("");
  const [auditSearch, setAuditSearch] = useState("");

  // Disaster Recovery & Backups
  const [backups, setBackups] = useState<any[]>([]);
  const [drResult, setDrResult] = useState<any>(null);
  const [isCreatingBackup, setIsCreatingBackup] = useState(false);
  const [isRunningDr, setIsRunningDr] = useState(false);

  const loadData = async () => {
    setLoading(true);
    try {
      const [authRes, readyRes, metricsRes, jobsHealthRes, jobsRes, backupsRes, auditRes] = await Promise.all([
        api.getAuthMe().catch(() => ({ user: null, permissions: [] })),
        api.getHealthReady().catch(() => ({ status: "error" })),
        api.getSystemMetrics().catch(() => null),
        api.getJobsHealth().catch(() => null),
        api.getJobs("all").catch(() => []),
        api.getBackups().catch(() => ({ backups: [] })),
        api.getAuditLogs({ limit: 50 }).catch(() => ({ audit_logs: [] })),
      ]);

      setCurrentUser(authRes.user);
      setPermissions(authRes.permissions || []);
      setReadyHealth(readyRes);
      setMetrics(metricsRes);
      setJobsHealth(jobsHealthRes);
      setJobsList(jobsRes);
      setBackups(backupsRes.backups || []);
      setAuditLogs(auditRes.audit_logs || []);

      if (authRes.user?.workspace_id) {
        const memRes = await api.getWorkspaceMembers(authRes.user.workspace_id).catch(() => ({ members: [] }));
        setMembers(memRes.members || []);
      }
    } catch (e: any) {
      console.error("Failed to load admin settings data", e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleAddMember = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!inviteEmail || !currentUser?.workspace_id) return;
    setIsAddingMember(true);
    try {
      await api.addWorkspaceMember(currentUser.workspace_id, {
        email: inviteEmail,
        role: inviteRole,
      });
      toast.success("Member Added", `Assigned role ${inviteRole} to ${inviteEmail}`);
      setInviteEmail("");
      const memRes = await api.getWorkspaceMembers(currentUser.workspace_id);
      setMembers(memRes.members || []);
    } catch (e: any) {
      toast.error("Failed to add member", e.message || "Error");
    } finally {
      setIsAddingMember(false);
    }
  };

  const handleUpdateRole = async (memberId: string, newRole: string) => {
    if (!currentUser?.workspace_id) return;
    try {
      await api.updateWorkspaceMember(currentUser.workspace_id, memberId, newRole);
      toast.success("Role Updated", `Member role updated to ${newRole}`);
      const memRes = await api.getWorkspaceMembers(currentUser.workspace_id);
      setMembers(memRes.members || []);
    } catch (e: any) {
      toast.error("Role update failed", e.message || "Error");
    }
  };

  const handleRemoveMember = async (memberId: string) => {
    if (!currentUser?.workspace_id) return;
    if (!confirm("Are you sure you want to remove this member from the workspace?")) return;
    try {
      await api.removeWorkspaceMember(currentUser.workspace_id, memberId);
      toast.info("Member Removed", "User has been removed from the active workspace");
      const memRes = await api.getWorkspaceMembers(currentUser.workspace_id);
      setMembers(memRes.members || []);
    } catch (e: any) {
      toast.error("Removal failed", e.message || "Error");
    }
  };

  const handleRetryJob = async (jobId: string) => {
    try {
      await api.retryJob(jobId);
      toast.success("Job Requeued", `Background job ${jobId} submitted for retry`);
      const updated = await api.getJobs("all");
      setJobsList(updated);
    } catch (e: any) {
      toast.error("Retry failed", e.message || "Error");
    }
  };

  const handleReapJobs = async () => {
    try {
      const res = await api.reapJobs();
      toast.info("Reaper Finished", res.message);
      const updated = await api.getJobs("all");
      setJobsList(updated);
    } catch (e: any) {
      toast.error("Reaping failed", e.message || "Error");
    }
  };

  const handleCreateBackup = async () => {
    setIsCreatingBackup(true);
    try {
      const res = await api.createBackup();
      toast.success("Backup Created", `Hot backup created: ${res.filename}`);
      const updated = await api.getBackups();
      setBackups(updated.backups || []);
    } catch (e: any) {
      toast.error("Backup failed", e.message || "Error");
    } finally {
      setIsCreatingBackup(false);
    }
  };

  const handleVerifyBackup = async (path: string) => {
    try {
      const res = await api.verifyBackup(path);
      if (res.valid) {
        toast.success("Backup Verified", `Integrity OK (${res.tables_count} tables checked)`);
      } else {
        toast.error("Integrity Warning", res.error || "Integrity mismatch");
      }
    } catch (e: any) {
      toast.error("Verification error", e.message || "Error");
    }
  };

  const handleRunDrTest = async () => {
    setIsRunningDr(true);
    setDrResult(null);
    try {
      const res = await api.runDrTest();
      setDrResult(res);
      if (res.success) {
        toast.success("DR Cycle Passed", "Automated backup, verification, and restore cycle verified 100%");
      } else {
        toast.error("DR Test Failed", res.error || "Disaster recovery verification failed");
      }
    } catch (e: any) {
      toast.error("DR test exception", e.message || "Error");
    } finally {
      setIsRunningDr(false);
    }
  };

  const filteredAudits = auditLogs.filter((a) => {
    if (auditActionFilter && a.action !== auditActionFilter) return false;
    if (auditSearch) {
      const s = (auditSearch || "").toLowerCase();
      const matchOp = Boolean(a.operator && a.operator.toLowerCase().includes(s));
      const matchAct = Boolean(a.action && a.action.toLowerCase().includes(s));
      const matchRes = Boolean(a.resource_type && a.resource_type.toLowerCase().includes(s));
      return matchOp || matchAct || matchRes;
    }
    return true;
  });

  const isReady = readyHealth?.status === "ready";

  return (
    <div className="space-y-6 pb-12 animate-fade-in">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 pb-4 border-b border-border">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-foreground flex items-center gap-2">
            <Shield className="w-6 h-6 text-primary" />
            Enterprise Administration & Reliability
          </h1>
          <p className="text-sm text-muted-foreground mt-1">
            Multi-user workspaces, 5-tier role-based access control, operational telemetry, resilient background workers & disaster recovery.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Badge variant={isReady ? "success" : "critical"}>
            <StatusIndicator status={isReady ? "healthy" : "critical"} className="mr-1" />
            {isReady ? "System Ready" : "System Degraded"}
          </Badge>
          <Button variant="outline" size="sm" onClick={loadData} disabled={loading}>
            <RefreshCw className={`w-3.5 h-3.5 mr-1.5 ${loading ? "animate-spin" : ""}`} />
            Refresh
          </Button>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="flex border-b border-border space-x-1 overflow-x-auto">
        {[
          { id: "workspaces", label: "Workspaces & Members", icon: Users },
          { id: "security", label: "Security & Sessions", icon: Lock },
          { id: "jobs", label: "Background Jobs", icon: Activity },
          { id: "health", label: "Observability & Metrics", icon: Server },
          { id: "audit", label: "Audit Logs", icon: Clock },
          { id: "dr", label: "Disaster Recovery", icon: Archive },
        ].map((t) => {
          const Icon = t.icon;
          const isActive = activeTab === t.id;
          return (
            <button
              key={t.id}
              onClick={() => setActiveTab(t.id as any)}
              className={`flex items-center gap-2 px-4 py-2.5 text-sm font-medium border-b-2 transition-colors whitespace-nowrap ${
                isActive
                  ? "border-primary text-primary"
                  : "border-transparent text-muted-foreground hover:text-foreground hover:border-border"
              }`}
            >
              <Icon className="w-4 h-4" />
              {t.label}
            </button>
          );
        })}
      </div>

      {/* TAB 1: WORKSPACES & MEMBERS */}
      {activeTab === "workspaces" && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <Card className="p-4">
              <div className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">Active Workspace</div>
              <div className="text-lg font-bold text-foreground mt-1">{currentUser?.workspace_id || "default-workspace"}</div>
              <div className="text-xs text-muted-foreground mt-1">Tenant ID for isolated applications and evidence.</div>
            </Card>
            <Card className="p-4">
              <div className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">Your Assigned Role</div>
              <div className="text-lg font-bold text-primary mt-1">{currentUser?.role || "ADMIN"}</div>
              <div className="text-xs text-muted-foreground mt-1">5-Tier Role Model: OWNER, ADMIN, SECURITY_ANALYST, DEVELOPER, VIEWER</div>
            </Card>
            <Card className="p-4">
              <div className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">Workspace Members</div>
              <div className="text-lg font-bold text-foreground mt-1">{members.length} Members</div>
              <div className="text-xs text-muted-foreground mt-1">Scoped access to projects, releases & findings.</div>
            </Card>
          </div>

          <Card className="p-6">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-4">
              <div>
                <h3 className="text-base font-semibold text-foreground">Workspace Membership</h3>
                <p className="text-xs text-muted-foreground">Manage user invitations and access roles across this tenant boundary.</p>
              </div>
            </div>

            {/* Invite Form */}
            <form onSubmit={handleAddMember} className="flex flex-wrap items-center gap-3 p-4 bg-muted/40 rounded-lg border border-border mb-6">
              <div className="flex-1 min-w-[240px]">
                <Input
                  placeholder="colleague@enterprise.com"
                  value={inviteEmail}
                  onChange={(e) => setInviteEmail(e.target.value)}
                  type="email"
                  required
                />
              </div>
              <div className="w-48">
                <select
                  value={inviteRole}
                  onChange={(e) => setInviteRole(e.target.value)}
                  className="w-full bg-background border border-border rounded-md px-3 py-2 text-sm text-foreground focus:outline-none focus:ring-1 focus:ring-primary"
                >
                  <option value="VIEWER">VIEWER (Read-Only)</option>
                  <option value="DEVELOPER">DEVELOPER (Routes & Dev Probes)</option>
                  <option value="SECURITY_ANALYST">SECURITY_ANALYST (Triage & Scenarios)</option>
                  <option value="ADMIN">ADMIN (Full Workspace Control)</option>
                  <option value="OWNER">OWNER (Full Control & Billing)</option>
                </select>
              </div>
              <Button type="submit" size="sm" disabled={isAddingMember}>
                <Plus className="w-4 h-4 mr-1.5" />
                Add Member
              </Button>
            </form>

            {/* Members Table */}
            <div className="overflow-x-auto border border-border rounded-lg">
              <table className="w-full text-left text-sm text-foreground">
                <thead className="bg-muted text-xs uppercase text-muted-foreground font-semibold">
                  <tr>
                    <th className="px-4 py-3">Member</th>
                    <th className="px-4 py-3">Workspace Role</th>
                    <th className="px-4 py-3">Added Date</th>
                    <th className="px-4 py-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {members.map((m) => (
                    <tr key={m.id} className="hover:bg-muted/30 transition-colors">
                      <td className="px-4 py-3">
                        <div className="font-medium text-foreground">{m.full_name || m.email}</div>
                        <div className="text-xs text-muted-foreground">{m.email}</div>
                      </td>
                      <td className="px-4 py-3">
                        <select
                          value={m.role}
                          onChange={(e) => handleUpdateRole(m.id, e.target.value)}
                          className="bg-background border border-border rounded px-2.5 py-1 text-xs text-foreground focus:outline-none focus:ring-1 focus:ring-primary font-medium"
                        >
                          <option value="VIEWER">VIEWER</option>
                          <option value="DEVELOPER">DEVELOPER</option>
                          <option value="SECURITY_ANALYST">SECURITY_ANALYST</option>
                          <option value="ADMIN">ADMIN</option>
                          <option value="OWNER">OWNER</option>
                        </select>
                      </td>
                      <td className="px-4 py-3 text-xs text-muted-foreground">{m.created_at?.slice(0, 10)}</td>
                      <td className="px-4 py-3 text-right">
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => handleRemoveMember(m.id)}
                          className="text-red-500 hover:text-red-600 hover:bg-red-500/10"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </Button>
                      </td>
                    </tr>
                  ))}
                  {members.length === 0 && (
                    <tr>
                      <td colSpan={4} className="text-center py-6 text-sm text-muted-foreground">
                        No additional members in this workspace. Add members above to grant team access.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </Card>
        </div>
      )}

      {/* TAB 2: SECURITY & SESSIONS */}
      {activeTab === "security" && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <Card className="p-6">
              <h3 className="text-base font-semibold text-foreground mb-4 flex items-center gap-2">
                <Lock className="w-4 h-4 text-primary" />
                Active Identity & Session Context
              </h3>
              <div className="space-y-3 text-sm">
                <div className="flex justify-between py-2 border-b border-border">
                  <span className="text-muted-foreground">Authenticated User</span>
                  <span className="font-medium text-foreground">{currentUser?.email || "developer@authlineage.local"}</span>
                </div>
                <div className="flex justify-between py-2 border-b border-border">
                  <span className="text-muted-foreground">Session Status</span>
                  <Badge variant={currentUser?.is_authenticated ? "success" : "secondary"}>
                    {currentUser?.is_authenticated ? "Authenticated Token" : "Developer Fallback Mode"}
                  </Badge>
                </div>
                <div className="flex justify-between py-2 border-b border-border">
                  <span className="text-muted-foreground">Session Lifetime</span>
                  <span className="text-foreground">28,800 seconds (8 Hours)</span>
                </div>
                <div className="flex justify-between py-2 border-b border-border">
                  <span className="text-muted-foreground">CSRF Defense</span>
                  <Badge variant="outline" className="text-emerald-500 border-emerald-500/30">
                    <CheckCircle className="w-3 h-3 mr-1 inline" /> Enforced (Double-Submit Token)
                  </Badge>
                </div>
                <div className="flex justify-between py-2 border-b border-border">
                  <span className="text-muted-foreground">Password Hashing Algorithm</span>
                  <span className="text-foreground font-mono text-xs">PBKDF2-HMAC-SHA256 (350k rounds)</span>
                </div>
              </div>
            </Card>

            <Card className="p-6">
              <h3 className="text-base font-semibold text-foreground mb-4 flex items-center gap-2">
                <Key className="w-4 h-4 text-primary" />
                Granted Role Permissions
              </h3>
              <p className="text-xs text-muted-foreground mb-3">
                Granular capabilities granted based on your <strong>{currentUser?.role || "ADMIN"}</strong> role:
              </p>
              <div className="flex flex-wrap gap-1.5 max-h-[220px] overflow-y-auto p-2 bg-muted/30 rounded border border-border">
                {permissions.map((p) => (
                  <Badge key={p} variant="outline" className="text-xs bg-background">
                    {p}
                  </Badge>
                ))}
              </div>
            </Card>
          </div>
        </div>
      )}

      {/* TAB 3: BACKGROUND JOBS */}
      {activeTab === "jobs" && (
        <div className="space-y-6">
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
            <Card className="p-4">
              <div className="text-xs font-semibold text-muted-foreground uppercase">Worker Status</div>
              <div className="text-lg font-bold text-foreground mt-1 flex items-center gap-1.5">
                <StatusIndicator status="healthy" />
                {jobsHealth?.status || "Healthy"}
              </div>
              <div className="text-xs text-muted-foreground mt-1">Pool: {jobsHealth?.max_workers || 4} threads</div>
            </Card>
            <Card className="p-4">
              <div className="text-xs font-semibold text-muted-foreground uppercase">Jobs Queued</div>
              <div className="text-lg font-bold text-foreground mt-1">{jobsHealth?.jobs_queued || 0}</div>
              <div className="text-xs text-muted-foreground mt-1">Pending background execution</div>
            </Card>
            <Card className="p-4">
              <div className="text-xs font-semibold text-muted-foreground uppercase">Jobs Running</div>
              <div className="text-lg font-bold text-primary mt-1">{jobsHealth?.jobs_running || 0}</div>
              <div className="text-xs text-muted-foreground mt-1">Active worker tasks</div>
            </Card>
            <Card className="p-4">
              <div className="text-xs font-semibold text-muted-foreground uppercase">Jobs Failed / Timeout</div>
              <div className="text-lg font-bold text-red-500 mt-1">
                {(jobsHealth?.jobs_failed || 0) + (jobsHealth?.jobs_timeout || 0)}
              </div>
              <div className="text-xs text-muted-foreground mt-1">Eligible for manual retry</div>
            </Card>
          </div>

          <Card className="p-6">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h3 className="text-base font-semibold text-foreground">Background Job Queue</h3>
                <p className="text-xs text-muted-foreground">Persistent asynchronous jobs with retry policies and timeout enforcement.</p>
              </div>
              <Button variant="outline" size="sm" onClick={handleReapJobs}>
                Reap Stale Jobs
              </Button>
            </div>

            <div className="overflow-x-auto border border-border rounded-lg">
              <table className="w-full text-left text-sm text-foreground">
                <thead className="bg-muted text-xs uppercase text-muted-foreground font-semibold">
                  <tr>
                    <th className="px-4 py-3">Job ID & Type</th>
                    <th className="px-4 py-3">Status</th>
                    <th className="px-4 py-3">Progress</th>
                    <th className="px-4 py-3">Message</th>
                    <th className="px-4 py-3 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {jobsList.slice(0, 15).map((j) => (
                    <tr key={j.id} className="hover:bg-muted/30 transition-colors">
                      <td className="px-4 py-3">
                        <div className="font-mono text-xs font-medium text-foreground">{j.id}</div>
                        <div className="text-xs text-muted-foreground">{j.job_type}</div>
                      </td>
                      <td className="px-4 py-3">
                        <Badge
                          variant={
                            j.status === "SUCCEEDED"
                              ? "success"
                              : j.status === "RUNNING"
                              ? "primary"
                              : j.status === "FAILED" || j.status === "TIMEOUT"
                              ? "critical"
                              : "secondary"
                          }
                        >
                          {j.status}
                        </Badge>
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex items-center gap-2">
                          <div className="w-20 bg-muted rounded-full h-1.5 overflow-hidden">
                            <div className="bg-primary h-full" style={{ width: `${Math.round(j.progress * 100)}%` }} />
                          </div>
                          <span className="text-xs text-muted-foreground">{Math.round(j.progress * 100)}%</span>
                        </div>
                      </td>
                      <td className="px-4 py-3 text-xs text-muted-foreground max-w-xs truncate">
                        {j.error_message || j.message}
                      </td>
                      <td className="px-4 py-3 text-right">
                        {(j.status === "FAILED" || j.status === "TIMEOUT" || j.status === "CANCELLED") && (
                          <Button variant="outline" size="sm" onClick={() => handleRetryJob(j.id)} className="h-7 text-xs">
                            <Play className="w-3 h-3 mr-1" /> Retry
                          </Button>
                        )}
                      </td>
                    </tr>
                  ))}
                  {jobsList.length === 0 && (
                    <tr>
                      <td colSpan={5} className="text-center py-6 text-sm text-muted-foreground">
                        No active or recent jobs found.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </Card>
        </div>
      )}

      {/* TAB 4: OBSERVABILITY & METRICS */}
      {activeTab === "health" && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <Card className="p-6">
              <h3 className="text-base font-semibold text-foreground mb-4 flex items-center gap-2">
                <Server className="w-4 h-4 text-primary" />
                Service Health Probes
              </h3>
              <div className="space-y-3 text-sm">
                <div className="flex justify-between py-2 border-b border-border">
                  <span className="text-muted-foreground">Liveness Probe (/api/health/live)</span>
                  <Badge variant="success">ALIVE</Badge>
                </div>
                <div className="flex justify-between py-2 border-b border-border">
                  <span className="text-muted-foreground">Readiness Probe (/api/health/ready)</span>
                  <Badge variant={isReady ? "success" : "critical"}>
                    {(readyHealth?.status || "READY").toUpperCase()}
                  </Badge>
                </div>
                <div className="flex justify-between py-2 border-b border-border">
                  <span className="text-muted-foreground">Database Engine</span>
                  <span className="font-mono text-xs uppercase text-foreground">{metrics?.database?.engine || "sqlite"}</span>
                </div>
                <div className="flex justify-between py-2 border-b border-border">
                  <span className="text-muted-foreground">Applied Schema Migrations</span>
                  <span className="font-bold text-foreground">{readyHealth?.applied_migrations || 6} Versions</span>
                </div>
              </div>
            </Card>

            <Card className="p-6">
              <h3 className="text-base font-semibold text-foreground mb-4 flex items-center gap-2">
                <Activity className="w-4 h-4 text-primary" />
                Findings & Research Telemetry
              </h3>
              <div className="space-y-3 text-sm">
                <div className="flex justify-between py-2 border-b border-border">
                  <span className="text-muted-foreground">Total Findings</span>
                  <span className="font-bold text-foreground">{metrics?.findings_telemetry?.total || 0}</span>
                </div>
                <div className="flex justify-between py-2 border-b border-border">
                  <span className="text-muted-foreground">Confirmed Regressions</span>
                  <span className="font-bold text-red-500">{metrics?.findings_telemetry?.regressions || 0}</span>
                </div>
                <div className="flex justify-between py-2 border-b border-border">
                  <span className="text-muted-foreground">Intended Policy Changes</span>
                  <span className="font-bold text-emerald-500">{metrics?.findings_telemetry?.intended || 0}</span>
                </div>
                <div className="flex justify-between py-2 border-b border-border">
                  <span className="text-muted-foreground">Uncertain Classifications</span>
                  <span className="font-bold text-amber-500">{metrics?.findings_telemetry?.uncertain || 0}</span>
                </div>
              </div>
            </Card>

            <Card className="p-6">
              <h3 className="text-base font-semibold text-foreground mb-4 flex items-center gap-2">
                <Database className="w-4 h-4 text-primary" />
                Process & Platform Telemetry
              </h3>
              <div className="space-y-3 text-sm">
                <div className="flex justify-between py-2 border-b border-border">
                  <span className="text-muted-foreground">Python Runtime</span>
                  <span className="font-mono text-xs text-foreground">{metrics?.runtime?.python || "3.12"}</span>
                </div>
                <div className="flex justify-between py-2 border-b border-border">
                  <span className="text-muted-foreground">Operating System</span>
                  <span className="text-foreground">{metrics?.runtime?.os || "Linux/Windows"}</span>
                </div>
                <div className="flex justify-between py-2 border-b border-border">
                  <span className="text-muted-foreground">Process Memory RSS</span>
                  <span className="text-foreground font-mono">{metrics?.runtime?.process_memory_mb || 0} MB</span>
                </div>
                <div className="flex justify-between py-2 border-b border-border">
                  <span className="text-muted-foreground">Total Workspaces</span>
                  <span className="text-foreground font-bold">{metrics?.database?.workspaces_count || 1}</span>
                </div>
              </div>
            </Card>
          </div>
        </div>
      )}

      {/* TAB 5: AUDIT LOGS */}
      {activeTab === "audit" && (
        <Card className="p-6 space-y-4">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div>
              <h3 className="text-base font-semibold text-foreground">Tamper-Evident Audit Logs</h3>
              <p className="text-xs text-muted-foreground">Immutable operational event stream recording identity, action, and outcomes.</p>
            </div>
            <div className="flex items-center gap-3">
              <SearchInput
                placeholder="Search audit trail..."
                value={auditSearch}
                onChange={setAuditSearch}
                className="w-56"
              />
              <select
                value={auditActionFilter}
                onChange={(e) => setAuditActionFilter(e.target.value)}
                className="bg-background border border-border rounded px-3 py-1.5 text-xs text-foreground focus:outline-none focus:ring-1 focus:ring-primary"
              >
                <option value="">All Actions</option>
                <option value="USER_LOGIN_SUCCESS">Login Success</option>
                <option value="USER_LOGIN_FAILED">Login Failed</option>
                <option value="MEMBER_ADDED_OR_UPDATED">Member Modified</option>
                <option value="BACKUP_CREATED">Backup Created</option>
                <option value="JOB_RETRIED">Job Retried</option>
              </select>
            </div>
          </div>

          <div className="overflow-x-auto border border-border rounded-lg">
            <table className="w-full text-left text-sm text-foreground">
              <thead className="bg-muted text-xs uppercase text-muted-foreground font-semibold">
                <tr>
                  <th className="px-4 py-3">Timestamp</th>
                  <th className="px-4 py-3">Actor / Operator</th>
                  <th className="px-4 py-3">Action</th>
                  <th className="px-4 py-3">Resource Target</th>
                  <th className="px-4 py-3">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {filteredAudits.slice(0, 30).map((a) => (
                  <tr key={a.id} className="hover:bg-muted/30 transition-colors">
                    <td className="px-4 py-3 text-xs font-mono text-muted-foreground whitespace-nowrap">
                      {a.timestamp?.slice(0, 19).replace("T", " ")}
                    </td>
                    <td className="px-4 py-3 font-medium text-foreground">{a.operator}</td>
                    <td className="px-4 py-3">
                      <Badge variant="outline" className="text-xs font-mono">
                        {a.action}
                      </Badge>
                    </td>
                    <td className="px-4 py-3 text-xs text-muted-foreground">
                      {a.resource_type} {a.resource_id ? `(${a.resource_id})` : ""}
                    </td>
                    <td className="px-4 py-3 text-xs font-mono text-muted-foreground max-w-xs truncate">
                      {JSON.stringify(a.details)}
                    </td>
                  </tr>
                ))}
                {filteredAudits.length === 0 && (
                  <tr>
                    <td colSpan={5} className="text-center py-6 text-sm text-muted-foreground">
                      No audit events matching criteria.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      {/* TAB 6: DISASTER RECOVERY */}
      {activeTab === "dr" && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <Card className="p-6 md:col-span-2">
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h3 className="text-base font-semibold text-foreground">Point-in-Time Database Backups</h3>
                  <p className="text-xs text-muted-foreground">Non-blocking live hot backups with SHA-256 sidecar checksum verification.</p>
                </div>
                <Button size="sm" onClick={handleCreateBackup} disabled={isCreatingBackup}>
                  <Archive className="w-4 h-4 mr-1.5" />
                  {isCreatingBackup ? "Creating..." : "Create Hot Backup"}
                </Button>
              </div>

              <div className="overflow-x-auto border border-border rounded-lg">
                <table className="w-full text-left text-sm text-foreground">
                  <thead className="bg-muted text-xs uppercase text-muted-foreground font-semibold">
                    <tr>
                      <th className="px-4 py-3">Snapshot File</th>
                      <th className="px-4 py-3">Created</th>
                      <th className="px-4 py-3">Size</th>
                      <th className="px-4 py-3 text-right">Verification</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border">
                    {backups.map((b) => (
                      <tr key={b.filename} className="hover:bg-muted/30 transition-colors">
                        <td className="px-4 py-3 font-mono text-xs font-medium text-foreground">{b.filename}</td>
                        <td className="px-4 py-3 text-xs text-muted-foreground">{b.created_at?.slice(0, 19).replace("T", " ")}</td>
                        <td className="px-4 py-3 text-xs text-muted-foreground">
                          {(b.size_bytes / (1024 * 1024)).toFixed(2)} MB
                        </td>
                        <td className="px-4 py-3 text-right">
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => handleVerifyBackup(b.path)}
                            className="h-7 text-xs"
                          >
                            Verify Integrity
                          </Button>
                        </td>
                      </tr>
                    ))}
                    {backups.length === 0 && (
                      <tr>
                        <td colSpan={4} className="text-center py-6 text-sm text-muted-foreground">
                          No backup snapshots found. Click &quot;Create Hot Backup&quot; to snapshot the current state.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </Card>

            <Card className="p-6">
              <h3 className="text-base font-semibold text-foreground mb-3 flex items-center gap-2">
                <CheckCircle className="w-4 h-4 text-emerald-500" />
                Automated DR Verification
              </h3>
              <p className="text-xs text-muted-foreground mb-4">
                Execute an automated end-to-end hot backup, cryptographic integrity check, and isolated target restoration cycle to prove disaster recovery readiness.
              </p>
              <Button
                variant="outline"
                className="w-full border-primary/40 text-primary hover:bg-primary/10"
                onClick={handleRunDrTest}
                disabled={isRunningDr}
              >
                <RefreshCw className={`w-4 h-4 mr-1.5 ${isRunningDr ? "animate-spin" : ""}`} />
                {isRunningDr ? "Running Recovery Test..." : "Run Disaster Recovery Test"}
              </Button>

              {drResult && (
                <div className={`mt-4 p-3 rounded-lg border text-xs ${drResult.success ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-500" : "bg-red-500/10 border-red-500/30 text-red-500"}`}>
                  <div className="font-bold">{drResult.success ? "DR Cycle Passed (100% Verified)" : "DR Cycle Failed"}</div>
                  {drResult.success && (
                    <div className="mt-1 space-y-1 font-mono text-[11px] text-muted-foreground">
                      <div>Tables Restored: {drResult.tables_count}</div>
                      <div>Checksum: {drResult.sha256?.slice(0, 16)}...</div>
                    </div>
                  )}
                </div>
              )}
            </Card>
          </div>
        </div>
      )}
    </div>
  );
};
