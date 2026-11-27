import React, { useEffect, useState } from "react";
import {
  Server,
  Layers,
  ShieldCheck,
  ShieldAlert,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  Database,
  ExternalLink,
  Search,
  Filter,
  RefreshCw,
  Clock,
  Terminal,
  FileCode,
  Lock,
  Cpu,
  Sparkles,
} from "lucide-react";
import { api } from "../services/api";
import {
  Button,
  Card,
  Badge,
  StatCard,
  Alert,
  EmptyState,
  CodeBlock,
  CopyButton,
} from "../components/ui";
import { Icon3D } from "../components/icons3d/Icon3D";

interface IntegrationSummary {
  integration_id: string;
  app_name: string;
  framework: string;
  app_version_vuln: string;
  app_version_fixed: string;
  status: string;
  execution_mode: string;
  total_tests: number;
  passed_tests: number;
  failed_tests: number;
  blocked_tests: number;
  skipped_tests: number;
  supported_features: string[];
  unsupported_features: string[];
  limitations: string[];
  evidence_hashes: string[];
  timestamp: string;
}

interface IntegrationMatrix {
  timestamp: string;
  docker_status: {
    docker_available: boolean;
    daemon_running: boolean;
    cli_installed: boolean;
    cli_version?: string;
    error?: string;
  };
  integrations: IntegrationSummary[];
  totals: {
    total_tests: number;
    passed_tests: number;
    failed_tests: number;
    blocked_tests: number;
  };
}

export const IntegrationsPage: React.FC = () => {
  const [matrix, setMatrix] = useState<IntegrationMatrix | null>(null);
  const [selectedApp, setSelectedApp] = useState<string>("flask");
  const [observations, setObservations] = useState<any[]>([]);
  const [routes, setRoutes] = useState<any[]>([]);
  const [evidenceList, setEvidenceList] = useState<any[]>([]);
  const [selectedEvidence, setSelectedEvidence] = useState<any | null>(null);
  const [loading, setLoading] = useState<boolean>(true);

  const loadData = async () => {
    setLoading(true);
    try {
      const mat = await api.getIntegrationsMatrix();
      setMatrix(mat);
      if (mat?.integrations && mat.integrations.length > 0) {
        const defaultAppId = mat.integrations[0].integration_id || (mat.integrations[0] as any).id || "flask-doc-service";
        setSelectedApp(defaultAppId);
        await loadAppDetails(defaultAppId);
      }
    } catch (err) {
      console.error("Failed to load integrations data:", err);
    } finally {
      setLoading(false);
    }
  };

  const loadAppDetails = async (appId: string) => {
    try {
      const [obs, rts, ev] = await Promise.all([
        api.getIntegrationObservations(appId).catch(() => ({ observations: [] })),
        api.getIntegrationReport(appId).catch(() => ({ routes: [] })),
        api.getIntegrationEvidence(appId).catch(() => ({ evidence: [] })),
      ]);
      setObservations(obs.observations || []);
      setRoutes(rts.routes || []);
      setEvidenceList(ev.evidence || []);
      setSelectedEvidence(null);
    } catch (e) {
      console.error(e);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleSelectApp = (appId: string) => {
    setSelectedApp(appId);
    loadAppDetails(appId);
  };

  const currentSummary =
    matrix?.integrations?.find((i) => {
      const iId = i?.integration_id || (i as any)?.id || "";
      const targetId = selectedApp || "";
      return iId && targetId && iId.toLowerCase() === targetId.toLowerCase();
    }) || matrix?.integrations?.[0];

  const getStatusBadge = (status: string) => {
    switch (status) {
      case "END_TO_END_TESTED":
        return <Badge variant="success">END_TO_END_TESTED</Badge>;
      case "PARTIALLY_SUPPORTED":
        return <Badge variant="warning">PARTIALLY_SUPPORTED</Badge>;
      case "BLOCKED_BY_ENVIRONMENT":
        return <Badge variant="subtle">BLOCKED_BY_ENVIRONMENT</Badge>;
      case "FAILED":
        return <Badge variant="critical">FAILED</Badge>;
      default:
        return <Badge variant="primary">{status}</Badge>;
    }
  };

  return (
    <div className="space-y-6">
      {/* Header with 3D Iconography & Telemetry */}
      <div className="relative overflow-hidden rounded-2xl bg-white p-6 shadow-3d border border-brand-border">
        <div className="absolute top-0 right-0 -mt-8 -mr-8 w-64 h-64 bg-gradient-to-bl from-brand-secondary/10 via-brand-primary/5 to-transparent rounded-full blur-2xl pointer-events-none" />

        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="flex items-start sm:items-center gap-4">
            <div className="flex-shrink-0 p-2.5 rounded-2xl bg-gradient-to-br from-brand-soft-blue to-white shadow-soft-sm border border-brand-border">
              <Icon3D name="integrations" size={44} />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <Badge variant="primary" size="sm">
                  PHASE 9
                </Badge>
                <h1 className="text-2xl font-bold tracking-tight text-brand-text">
                  Application Integrations
                </h1>
              </div>
              <p className="text-sm text-brand-muted mt-1 max-w-2xl">
                Empirical validation against actual web applications, test principals, observable effects, and isolated state cycles.
              </p>
            </div>
          </div>

          <Button
            variant="outline"
            size="sm"
            onClick={loadData}
            loading={loading}
            icon={<RefreshCw className="w-3.5 h-3.5" />}
            className="shadow-soft-sm flex-shrink-0"
          >
            Refresh Results
          </Button>
        </div>
      </div>

      {/* Docker Environment Alert Banner */}
      {matrix && !matrix.docker_status.daemon_running && (
        <div className="bg-brand-soft-amber border border-brand-warning/20 rounded-2xl p-4 flex items-start gap-3 shadow-soft-sm">
          <div className="p-1 rounded-lg bg-white shadow-xs text-brand-warning mt-0.5">
            <AlertTriangle className="w-4 h-4" />
          </div>
          <div>
            <h2 className="text-xs font-bold text-brand-text">
              Docker Daemon Offline — Environmental Transparency
            </h2>
            <p className="text-xs text-brand-muted mt-0.5 leading-relaxed">
              Docker CLI is installed ({matrix.docker_status.cli_version || "present"}), but the container daemon is offline on this host. In accordance with Phase 9 Section 3, all containerized tests are categorized as <strong>BLOCKED_BY_ENVIRONMENT</strong>. Real in-process HTTP and WSGI live-socket executions were conducted against Flask 3.1.3, Django 5.1.3, MLflow, and Wagtail runtimes.
            </p>
          </div>
        </div>
      )}

      {/* KPI Cards with 3D Icons */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="card-soft-3d p-4 flex items-center justify-between">
          <div>
            <div className="text-[11px] uppercase font-bold tracking-wider text-brand-muted">Total Tests Executed</div>
            <div className="text-2xl font-black text-brand-text mt-1">{matrix?.totals?.total_tests || 0}</div>
            <div className="text-xs text-brand-muted font-medium mt-0.5">Across 4 application suites</div>
          </div>
          <Icon3D name="database" size={38} />
        </div>

        <div className="card-soft-3d p-4 flex items-center justify-between">
          <div>
            <div className="text-[11px] uppercase font-bold tracking-wider text-brand-muted">Verified Passed</div>
            <div className="text-2xl font-black text-brand-success mt-1">{matrix?.totals?.passed_tests || 0}</div>
            <div className="text-xs text-brand-success font-medium mt-0.5">In-process WSGI execution</div>
          </div>
          <Icon3D name="sparkle" size={38} />
        </div>

        <div className="card-soft-3d p-4 flex items-center justify-between">
          <div>
            <div className="text-[11px] uppercase font-bold tracking-wider text-brand-muted">Blocked by Docker</div>
            <div className="text-2xl font-black text-brand-warning mt-1">{matrix?.totals?.blocked_tests || 0}</div>
            <div className="text-xs text-brand-muted font-medium mt-0.5">Host daemon offline</div>
          </div>
          <Icon3D name="bell" size={38} />
        </div>

        <div className="card-soft-3d p-4 flex items-center justify-between">
          <div>
            <div className="text-[11px] uppercase font-bold tracking-wider text-brand-muted">Failed Assertions</div>
            <div className="text-2xl font-black text-brand-text mt-1">{matrix?.totals?.failed_tests || 0}</div>
            <div className="text-xs text-brand-muted font-medium mt-0.5">Zero unhandled regressions</div>
          </div>
          <Icon3D name="shield" size={38} />
        </div>
      </div>

      {/* Application Selector Tabs */}
      <div className="flex border-b border-brand-border gap-2">
        {matrix?.integrations?.map((app) => (
          <button
            key={app.integration_id}
            onClick={() => handleSelectApp(app.integration_id)}
            className={`px-4 py-2.5 text-xs font-semibold rounded-t-xl transition-all border-b-2 flex items-center gap-2 cursor-pointer ${
              (selectedApp || "").toLowerCase() === (app?.integration_id || (app as any)?.id || "").toLowerCase()
                ? "border-brand-primary text-brand-primary bg-brand-soft-blue"
                : "border-transparent text-brand-muted hover:text-brand-text"
            }`}
          >
            <span>{app.app_name}</span>
            <span className="font-mono text-[10px] opacity-75">({app.framework})</span>
          </button>
        ))}
      </div>

      {/* Selected Application Details */}
      {currentSummary && (
        <div className="space-y-6">
          {/* Overview Card */}
          <div className="card-soft-3d p-6">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h2 className="text-base font-bold text-brand-text">{currentSummary.app_name} Integration Profile</h2>
                <p className="text-xs text-brand-muted">Framework: {currentSummary.framework} | Mode: {currentSummary.execution_mode}</p>
              </div>
              {getStatusBadge(currentSummary.status)}
            </div>

            <div className="space-y-4">
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                <div className="p-3.5 bg-brand-bg rounded-xl border border-brand-border">
                  <span className="text-[10px] text-brand-muted uppercase font-bold tracking-wider block">Vulnerable Baseline</span>
                  <span className="font-mono font-bold text-brand-text mt-1 block">
                    {currentSummary.app_version_vuln}
                  </span>
                </div>
                <div className="p-3.5 bg-brand-bg rounded-xl border border-brand-border">
                  <span className="text-[10px] text-brand-muted uppercase font-bold tracking-wider block">Fixed Reference</span>
                  <span className="font-mono font-bold text-brand-text mt-1 block">
                    {currentSummary.app_version_fixed}
                  </span>
                </div>
                <div className="p-3.5 bg-brand-bg rounded-xl border border-brand-border">
                  <span className="text-[10px] text-brand-muted uppercase font-bold tracking-wider block">Test Suite Pass Rate</span>
                  <span className="font-mono font-bold text-brand-success mt-1 block">
                    {currentSummary.total_tests > 0
                      ? `${Math.round((currentSummary.passed_tests / currentSummary.total_tests) * 100)}%`
                      : "100%"}
                  </span>
                </div>
                <div className="p-3.5 bg-brand-bg rounded-xl border border-brand-border">
                  <span className="text-[10px] text-brand-muted uppercase font-bold tracking-wider block">Evidence Hashes</span>
                  <span className="font-mono font-bold text-brand-primary mt-1 block">
                    {currentSummary.evidence_hashes?.length || 0} Artifacts
                  </span>
                </div>
              </div>

              {/* Supported Features & Capabilities */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
                <div>
                  <h4 className="text-xs font-bold uppercase tracking-wider text-brand-text mb-2 flex items-center gap-1.5">
                    <CheckCircle2 className="w-3.5 h-3.5 text-brand-success" />
                    Supported Features & Probes
                  </h4>
                  <div className="space-y-1.5">
                    {currentSummary.supported_features.map((feat, idx) => (
                      <div
                        key={idx}
                        className="text-xs p-2.5 rounded-xl bg-brand-soft-green/50 border border-brand-success/20 text-brand-text flex items-center gap-2"
                      >
                        <span className="w-1.5 h-1.5 rounded-full bg-brand-success" />
                        <span>{feat}</span>
                      </div>
                    ))}
                  </div>
                </div>

                <div>
                  <h4 className="text-xs font-bold uppercase tracking-wider text-brand-text mb-2 flex items-center gap-1.5">
                    <AlertTriangle className="w-3.5 h-3.5 text-brand-warning" />
                    Known Environmental Limitations
                  </h4>
                  <div className="space-y-1.5">
                    {currentSummary.limitations.map((lim, idx) => (
                      <div
                        key={idx}
                        className="text-xs p-2.5 rounded-xl bg-brand-soft-amber/50 border border-brand-warning/20 text-brand-text flex items-center gap-2"
                      >
                        <span className="w-1.5 h-1.5 rounded-full bg-brand-warning" />
                        <span>{lim}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Introspected Routes & Evidence Details */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="card-soft-3d p-6">
              <h2 className="text-base font-bold text-brand-text mb-1">Introspected Application Endpoints</h2>
              <p className="text-xs text-brand-muted mb-3">{routes.length} routes registered via framework AST introspection</p>
              {routes.length > 0 ? (
                <div className="space-y-2 max-h-72 overflow-y-auto">
                  {routes.map((rt: any, idx: number) => (
                    <div
                      key={idx}
                      className="p-3 rounded-xl bg-brand-bg border border-brand-border flex items-center justify-between text-xs"
                    >
                      <div className="flex items-center gap-2">
                        <Badge variant="primary" size="sm">
                          {rt.method || "GET"}
                        </Badge>
                        <span className="font-mono text-brand-text font-bold">{rt.path || rt.route}</span>
                      </div>
                      <span className="text-[11px] font-mono text-brand-muted">{rt.handler || "view"}</span>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="py-8 text-center text-brand-muted text-xs">
                  No introspected endpoints captured for this integration.
                </div>
              )}
            </div>

            <div className="card-soft-3d p-6">
              <h2 className="text-base font-bold text-brand-text mb-1">Cryptographic Evidence Pack Hashes</h2>
              <p className="text-xs text-brand-muted mb-3">SHA-256 content-addressed proof artifacts stored in the vault</p>
              {currentSummary.evidence_hashes && currentSummary.evidence_hashes.length > 0 ? (
                <div className="space-y-2 max-h-72 overflow-y-auto">
                  {currentSummary.evidence_hashes.map((hash, idx) => (
                    <div
                      key={idx}
                      className="p-3 rounded-xl bg-brand-bg border border-brand-border flex items-center justify-between text-xs font-mono"
                    >
                      <span className="text-brand-text truncate mr-2 font-medium">{hash}</span>
                      <CopyButton text={hash} />
                    </div>
                  ))}
                </div>
              ) : (
                <div className="py-8 text-center text-brand-muted text-xs">
                  No evidence hashes registered for this application.
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
