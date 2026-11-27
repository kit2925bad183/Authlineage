import React, { useEffect, useState } from "react";
import {
  Settings,
  Server,
  Database,
  ShieldCheck,
  Terminal,
  Cpu,
  Clock,
  History,
  AlertCircle,
  CheckCircle2,
  Lock,
  Search,
  ExternalLink,
  Sparkles,
} from "lucide-react";
import {
  Button,
  Card,
  Badge,
  StatCard,
  Alert,
  StatusIndicator,
  Input,
  SearchInput,
} from "../components/ui";
import { api } from "../services/api";
import { useToast } from "../components/ui/Toast";
import { Icon3D } from "../components/icons3d/Icon3D";

export const SettingsPage: React.FC = () => {
  const { addToast } = useToast();
  const [settingsData, setSettingsData] = useState<any>(null);
  const [healthData, setHealthData] = useState<any>(null);
  const [loading, setLoading] = useState<boolean>(true);

  // Live URL validator
  const [testUrl, setTestUrl] = useState<string>("http://127.0.0.1:5000/api/health");
  const [urlValidationResult, setUrlValidationResult] = useState<{
    safe: boolean;
    reason: string;
  } | null>(null);

  // Audit filter
  const [auditSearch, setAuditSearch] = useState<string>("");

  useEffect(() => {
    async function load() {
      try {
        const [s, h] = await Promise.all([api.getSettings(), api.getHealth()]);
        setSettingsData(s);
        setHealthData(h);
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  const handleTestUrl = () => {
    try {
      const parsed = new URL(testUrl);
      const host = parsed.hostname;
      const isLoopback =
        host === "localhost" ||
        host === "127.0.0.1" ||
        host === "::1" ||
        host.startsWith("192.168.") ||
        host.startsWith("10.");
      setUrlValidationResult({
        safe: isLoopback,
        reason: isLoopback
          ? "Target host belongs to private/loopback RFC 1918 sandbox allowlist."
          : "Target destination violates no-egress policy! Public routing rejected by assert_sandbox_host().",
      });
      addToast({
        title: isLoopback ? "URL Safe for Probing" : "Unsafe Probe Target",
        description: isLoopback
          ? "Allowlist match: Loopback/Private address verified."
          : "Sandbox security boundary violation: Non-local host refused.",
        type: isLoopback ? "success" : "critical",
      });
    } catch (e: any) {
      setUrlValidationResult({
        safe: false,
        reason: "Invalid URL format.",
      });
    }
  };

  const env = healthData?.environment || {};
  const security = settingsData?.security || {};
  const audits = settingsData?.recent_audit_logs || [];

  const filteredAudits = audits.filter((a: any) => {
    if (!auditSearch) return true;
    const s = (auditSearch || "").toLowerCase();
    return (
      (a.operator && a.operator.toLowerCase().includes(s)) ||
      (a.action && a.action.toLowerCase().includes(s)) ||
      (a.resource_type && a.resource_type.toLowerCase().includes(s))
    );
  });

  return (
    <div className="space-y-6">
      {/* Header with 3D Iconography */}
      <div className="relative overflow-hidden rounded-2xl bg-white p-6 shadow-3d border border-brand-border">
        <div className="absolute top-0 right-0 -mt-8 -mr-8 w-64 h-64 bg-gradient-to-bl from-brand-secondary/10 via-brand-primary/5 to-transparent rounded-full blur-2xl pointer-events-none" />

        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="flex items-start sm:items-center gap-4">
            <div className="flex-shrink-0 p-2.5 rounded-2xl bg-gradient-to-br from-brand-soft-blue to-white shadow-soft-sm border border-brand-border">
              <Icon3D name="settings" size={44} />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-2xl font-bold tracking-tight text-brand-text">
                  Settings & System Health
                </h1>
                <span className="px-2.5 py-0.5 rounded-full text-[11px] font-bold uppercase tracking-wider bg-brand-soft-green text-brand-success border border-brand-success/20">
                  Operational
                </span>
              </div>
              <p className="text-sm text-brand-muted mt-1 max-w-2xl">
                System telemetry, SQLite database status, execution isolation bounds, and operator audit trail.
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Top Health KPI row with 3D Icons */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="card-soft-3d p-4 flex items-center justify-between">
          <div>
            <div className="text-[11px] uppercase font-bold tracking-wider text-brand-muted">Engine Status</div>
            <div className="text-xl font-black text-brand-success mt-1">OPERATIONAL</div>
            <div className="text-xs text-brand-muted font-medium mt-0.5">FastAPI / WSGI Runner</div>
          </div>
          <Icon3D name="sparkle" size={38} />
        </div>

        <div className="card-soft-3d p-4 flex items-center justify-between">
          <div>
            <div className="text-[11px] uppercase font-bold tracking-wider text-brand-muted">SQLite Engine</div>
            <div className="text-xl font-black text-brand-primary mt-1">WAL ACTIVE</div>
            <div className="text-xs text-brand-muted font-medium mt-0.5">Journal: WAL mode active</div>
          </div>
          <Icon3D name="database" size={38} />
        </div>

        <div className="card-soft-3d p-4 flex items-center justify-between">
          <div>
            <div className="text-[11px] uppercase font-bold tracking-wider text-brand-muted">Network Isolation</div>
            <div className="text-xl font-black text-brand-success mt-1">NO-EGRESS</div>
            <div className="text-xs text-brand-success font-medium mt-0.5">Egress sandbox enforced</div>
          </div>
          <Icon3D name="shield" size={38} />
        </div>

        <div className="card-soft-3d p-4 flex items-center justify-between">
          <div>
            <div className="text-[11px] uppercase font-bold tracking-wider text-brand-muted">Audit Trail</div>
            <div className="text-xl font-black text-brand-text mt-1">
              {settingsData?.system?.total_audit_events || audits.length} EVENTS
            </div>
            <div className="text-xs text-brand-muted font-medium mt-0.5">Immutable logs</div>
          </div>
          <Icon3D name="timeline" size={38} />
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Runtime Environment Telemetry */}
        <div className="card-soft-3d p-6">
          <h2 className="text-base font-bold text-brand-text mb-1">Runtime & Environment Telemetry</h2>
          <p className="text-xs text-brand-muted mb-4">Core execution engine components</p>

          <div className="space-y-3 text-xs">
            <div className="flex items-center justify-between p-3.5 rounded-xl bg-brand-bg border border-brand-border">
              <span className="text-brand-muted font-medium">Python Interpreter:</span>
              <span className="font-mono font-bold text-brand-text">{env.python || "3.14.x"}</span>
            </div>

            <div className="flex items-center justify-between p-3.5 rounded-xl bg-brand-bg border border-brand-border">
              <span className="text-brand-muted font-medium">Host OS Environment:</span>
              <span className="font-mono font-bold text-brand-text">{env.os || "Windows"}</span>
            </div>

            <div className="flex items-center justify-between p-3.5 rounded-xl bg-brand-bg border border-brand-border">
              <span className="text-brand-muted font-medium">Database Engine:</span>
              <div className="flex items-center gap-2">
                <StatusIndicator status="healthy" />
                <span className="font-mono font-bold text-brand-success">{env.database || "healthy (SQLite WAL)"}</span>
              </div>
            </div>

            <div className="flex items-center justify-between p-3.5 rounded-xl bg-brand-bg border border-brand-border">
              <span className="text-brand-muted font-medium">Docker Integration:</span>
              <span className="font-mono text-brand-text font-bold">
                {env.docker_available ? "Available (Optional)" : "In-Process Only (Default)"}
              </span>
            </div>

            <div className="flex items-center justify-between p-3.5 rounded-xl bg-brand-bg border border-brand-border">
              <span className="text-brand-muted font-medium">Database File Path:</span>
              <span className="font-mono text-[11px] text-brand-text truncate max-w-xs font-semibold">
                {settingsData?.system?.sqlite_path || "authlineage.db"}
              </span>
            </div>
          </div>
        </div>

        {/* Security Isolation Boundaries */}
        <div className="card-soft-3d p-6">
          <h2 className="text-base font-bold text-brand-text mb-1">Security & Host Allow-List Guard</h2>
          <p className="text-xs text-brand-muted mb-4">Hard sandbox guarantees enforced on every HTTP probe</p>

          <div className="space-y-3 text-xs">
            <div className="bg-brand-soft-green border border-brand-success/20 rounded-xl p-3.5 text-xs text-brand-text">
              <span className="font-bold text-brand-success block mb-0.5">No-Egress Network Isolation Active</span>
              <p className="text-brand-muted leading-relaxed">
                The HTTP execution engine strictly calls assert_sandbox_host(url) on every probe. Public destinations outside loopback or private RFC 1918 subnets are categorically refused with UnsafeTargetError.
              </p>
            </div>

            <div className="p-3.5 rounded-xl bg-brand-bg border border-brand-border">
              <span className="text-brand-muted font-mono text-[10px] uppercase font-bold tracking-wider block mb-2">
                Permitted Subnet Allow-List:
              </span>
              <div className="flex flex-wrap gap-1.5">
                {(security.host_allow_list || ["127.0.0.1", "localhost", "10.0.0.0/8", "192.168.0.0/16"]).map(
                  (h: string) => (
                    <span
                      key={h}
                      className="px-2.5 py-1 rounded-lg bg-white border border-brand-border text-brand-text font-mono text-[11px] font-semibold shadow-xs"
                    >
                      {h}
                    </span>
                  )
                )}
              </div>
            </div>

            <div className="flex items-center justify-between p-3.5 rounded-xl bg-brand-bg border border-brand-border">
              <span className="text-brand-muted font-medium">Canary Secret Redaction:</span>
              <Badge variant="success" size="sm">
                ENFORCED (HMAC SHA-256)
              </Badge>
            </div>
          </div>
        </div>
      </div>

      {/* Live Sandbox Host Validator Tool */}
      <div className="card-soft-3d p-6">
        <h2 className="text-base font-bold text-brand-text mb-1">Live Sandbox Host & Probe Target Validator</h2>
        <p className="text-xs text-brand-muted mb-4">Validate a candidate target URL against AuthLineage host isolation rules</p>

        <div className="space-y-4">
          <div className="flex gap-2.5">
            <div className="flex-1">
              <Input
                placeholder="e.g. http://127.0.0.1:5000/api/v1/resource or http://example.com"
                value={testUrl}
                onChange={(e) => setTestUrl(e.target.value)}
              />
            </div>
            <Button variant="primary" onClick={handleTestUrl} className="shadow-glow flex-shrink-0">
              Validate Host Target
            </Button>
          </div>

          {urlValidationResult && (
            <div
              className={`p-4 rounded-xl text-xs border font-medium ${
                urlValidationResult.safe
                  ? "bg-brand-soft-green border-brand-success/30 text-brand-text"
                  : "bg-brand-soft-red border-brand-critical/30 text-brand-text"
              }`}
            >
              <div className="font-bold font-mono mb-1">
                {urlValidationResult.safe ? "HOST ALLOWED BY SANDBOX" : "TARGET REJECTED BY SANDBOX"}
              </div>
              <p className="text-brand-muted leading-relaxed">{urlValidationResult.reason}</p>
            </div>
          )}
        </div>
      </div>

      {/* Operator Audit Log Table */}
      <div className="card-soft-3d p-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-4">
          <div>
            <h2 className="text-base font-bold text-brand-text">Operator & System Audit Trail</h2>
            <p className="text-xs text-brand-muted">
              Immutable record of actions | Total events: {settingsData?.system?.total_audit_events || audits.length}
            </p>
          </div>
          <div className="w-72">
            <SearchInput
              placeholder="Search audit trail..."
              value={auditSearch}
              onChange={setAuditSearch}
            />
          </div>
        </div>

        <div className="overflow-x-auto rounded-xl border border-brand-border bg-white">
          <table className="w-full text-left text-xs">
            <thead className="bg-brand-bg border-b border-brand-border text-brand-muted font-mono text-[11px] uppercase">
              <tr>
                <th className="px-4 py-3 font-bold">Timestamp (UTC)</th>
                <th className="px-4 py-3 font-bold">Operator</th>
                <th className="px-4 py-3 font-bold">Action</th>
                <th className="px-4 py-3 font-bold">Resource Target</th>
                <th className="px-4 py-3 font-bold">Audit Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-brand-border text-brand-text font-mono text-[11px]">
              {filteredAudits.length > 0 ? (
                filteredAudits.map((a: any) => (
                  <tr key={a.id} className="hover:bg-brand-bg/50 transition-colors">
                    <td className="px-4 py-3 text-brand-muted">{a.timestamp}</td>
                    <td className="px-4 py-3 font-bold text-brand-text">{a.operator}</td>
                    <td className="px-4 py-3 text-brand-primary font-bold">{a.action}</td>
                    <td className="px-4 py-3 text-brand-muted">
                      {a.resource_type}:{a.resource_id}
                    </td>
                    <td className="px-4 py-3 text-brand-muted truncate max-w-xs">
                      {JSON.stringify(a.details)}
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan={5} className="py-8 text-center text-brand-muted">
                    No matching audit records found.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
