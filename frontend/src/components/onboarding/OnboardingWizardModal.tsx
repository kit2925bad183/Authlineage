import React, { useState } from "react";
import {
  Globe,
  Radio,
  CheckCircle2,
  AlertTriangle,
  ArrowRight,
  ArrowLeft,
  Shield,
  Layers,
  Key,
  Server,
  Terminal,
} from "lucide-react";
import { Modal } from "../ui/Modal";
import { Button } from "../ui/Button";
import { Input } from "../ui/Input";
import { Badge } from "../ui/Badge";
import { Alert } from "../ui/Alert";
import { api } from "../../services/api";
import { useToast } from "../ui/Toast";
import { Project } from "../../types";

interface OnboardingWizardModalProps {
  isOpen: boolean;
  onClose: () => void;
  onProjectCreated?: (project: Project) => void;
  onComplete?: () => void;
}

export const OnboardingWizardModal: React.FC<OnboardingWizardModalProps> = ({
  isOpen,
  onClose,
  onProjectCreated,
  onComplete,
}) => {
  const { toast } = useToast();
  const [step, setStep] = useState<number>(1);

  // Step 1: Target configuration
  const [targetUrl, setTargetUrl] = useState<string>("http://127.0.0.1:8000");
  const [probing, setProbing] = useState<boolean>(false);
  const [probeResult, setProbeResult] = useState<any | null>(null);

  // Step 2: Route discovery
  const [openapiPath, setOpenapiPath] = useState<string>("/openapi.json");
  const [introspecting, setIntrospecting] = useState<boolean>(false);
  const [discoveredRoutes, setDiscoveredRoutes] = useState<any[]>([]);

  // Step 3: Principal verification
  const [authKind, setAuthKind] = useState<string>("bearer");
  const [probePath, setProbePath] = useState<string>("/api/health");
  const [authToken, setAuthToken] = useState<string>("test-token-bearer-123");
  const [verifyingPrincipal, setVerifyingPrincipal] = useState<boolean>(false);
  const [principalResult, setPrincipalResult] = useState<any | null>(null);

  // Step 4: Finalize
  const [appName, setAppName] = useState<string>("New Web Service");
  const [appSlug, setAppSlug] = useState<string>("new-web-svc");
  const [framework, setFramework] = useState<string>("flask");
  const [submitting, setSubmitting] = useState<boolean>(false);

  // Step 1 Probe action
  const handleProbe = async () => {
    setProbing(true);
    setProbeResult(null);
    try {
      const res = await api.probeOnboardingTarget(targetUrl);
      setProbeResult(res);
      if (res.detected_framework && res.detected_framework !== "generic") {
        setFramework(res.detected_framework);
      }
      if (res.reachable) {
        toast.success("Target Reachable", `Connected in ${res.latency_ms}ms (Detected: ${res.detected_framework})`);
      } else {
        toast.error("Probe Failed", res.error || "Cannot reach target host");
      }
    } catch (err: any) {
      toast.error("SSRF or Host Error", err.message || "Failed to reach destination");
      setProbeResult({ reachable: false, error: err.message });
    } finally {
      setProbing(false);
    }
  };

  // Step 2 Introspect action
  const handleIntrospect = async () => {
    setIntrospecting(true);
    try {
      const res = await api.introspectOnboardingRoutes(targetUrl, openapiPath);
      setDiscoveredRoutes(res.routes || []);
      toast.success("Route Discovery Complete", `Extracted ${res.routes?.length || 0} candidate endpoints`);
    } catch (err: any) {
      toast.error("Discovery Failed", err.message);
    } finally {
      setIntrospecting(false);
    }
  };

  // Step 3 Test principal action
  const handleVerifyPrincipal = async () => {
    setVerifyingPrincipal(true);
    setPrincipalResult(null);
    try {
      const credentials: any = {};
      if (authKind === "bearer") credentials.token = authToken;
      else if (authKind === "basic") {
        credentials.username = "admin";
        credentials.password = authToken;
      } else if (authKind === "cookie") credentials.cookie = authToken;

      const res = await api.verifyOnboardingPrincipal({
        target_url: targetUrl,
        probe_path: probePath,
        auth_kind: authKind,
        credentials,
      });
      setPrincipalResult(res);
      if (res.success) {
        toast.success("Authentication Verified", res.message);
      } else {
        toast.warning("Auth Probe Alert", res.message);
      }
    } catch (err: any) {
      toast.error("Principal Probe Error", err.message);
    } finally {
      setVerifyingPrincipal(false);
    }
  };

  // Step 4 Complete action
  const handleComplete = async () => {
    setSubmitting(true);
    try {
      const res = await api.completeOnboarding({
        name: appName,
        slug: appSlug,
        framework,
        target_url: targetUrl,
        routes: discoveredRoutes,
        version: "v1.0.0",
      });
      toast.success("Application Onboarded", res.message);
      onProjectCreated?.({
        id: res.project_id,
        name: appName,
        slug: appSlug,
        framework,
        description: `Onboarded application at ${targetUrl}`,
        repo_url: targetUrl,
        settings: {},
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
      });
      onComplete?.();
      onClose();
    } catch (err: any) {
      toast.error("Onboarding Failed", err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Onboard Application to AuthLineage"
      subtitle="Connect a local or staging service for continuous authorization regression detection"
      size="xl"
    >
      <div className="space-y-6">
        {/* Step Indicator */}
        <div className="flex items-center justify-between border-b border-brand-border pb-4">
          {[
            { num: 1, label: "Host Probe" },
            { num: 2, label: "Routes" },
            { num: 3, label: "Principals" },
            { num: 4, label: "Baseline" },
          ].map((s) => (
            <div key={s.num} className="flex items-center gap-2">
              <span
                className={`w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold transition-colors ${
                  step === s.num
                    ? "bg-brand-primary text-white"
                    : step > s.num
                    ? "bg-emerald-500 text-white"
                    : "bg-slate-100 text-slate-400"
                }`}
              >
                {step > s.num ? "✓" : s.num}
              </span>
              <span className={`text-xs font-semibold ${step === s.num ? "text-brand-text font-bold" : "text-slate-400"}`}>
                {s.label}
              </span>
            </div>
          ))}
        </div>

        {/* Step 1: Target Host Probe */}
        {step === 1 && (
          <div className="space-y-4">
            <Alert
              variant="info"
              title="Sandbox Security Enforced"
              description="AuthLineage strictly restricts automated probe traffic to loopback (127.0.0.1, localhost) and RFC 1918 private subnets. Public IPs are rejected."
            />
            <div>
              <label className="block text-xs font-semibold text-brand-text mb-1.5">
                Target Service URL (Local or Sandbox)
              </label>
              <div className="flex gap-2">
                <Input
                  value={targetUrl}
                  onChange={(e) => setTargetUrl(e.target.value)}
                  placeholder="http://127.0.0.1:8000"
                  leftIcon={Globe}
                  className="flex-1"
                />
                <Button variant="primary" icon={Radio} loading={probing} onClick={handleProbe}>
                  Test Connection
                </Button>
              </div>
            </div>

            {probeResult && (
              <div
                className={`p-4 rounded-lg border text-xs space-y-2 ${
                  probeResult.reachable
                    ? "bg-emerald-50/50 border-emerald-200 text-emerald-900"
                    : "bg-rose-50/50 border-rose-200 text-rose-900"
                }`}
              >
                <div className="flex items-center gap-2 font-bold">
                  {probeResult.reachable ? (
                    <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                  ) : (
                    <AlertTriangle className="w-4 h-4 text-rose-600" />
                  )}
                  <span>{probeResult.reachable ? "Connection Established" : "Connection Refused"}</span>
                </div>
                {probeResult.reachable ? (
                  <div className="grid grid-cols-3 gap-2 pt-1 font-medium">
                    <div>Latency: {probeResult.latency_ms} ms</div>
                    <div>HTTP Status: {probeResult.http_status || "N/A"}</div>
                    <div>Detected Framework: <span className="uppercase font-bold">{probeResult.detected_framework}</span></div>
                  </div>
                ) : (
                  <p className="font-mono text-[11px]">{probeResult.error}</p>
                )}
              </div>
            )}
          </div>
        )}

        {/* Step 2: Route Introspection */}
        {step === 2 && (
          <div className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-brand-text mb-1.5">
                OpenAPI / Swagger Schema Endpoint (Optional)
              </label>
              <div className="flex gap-2">
                <Input
                  value={openapiPath}
                  onChange={(e) => setOpenapiPath(e.target.value)}
                  placeholder="/openapi.json or /api/schema/"
                  leftIcon={Layers}
                  className="flex-1"
                />
                <Button variant="primary" icon={Server} loading={introspecting} onClick={handleIntrospect}>
                  Discover Routes
                </Button>
              </div>
            </div>

            {discoveredRoutes.length > 0 ? (
              <div className="border border-brand-border rounded-lg overflow-hidden max-h-56 overflow-y-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-50 border-b border-brand-border text-slate-500 font-semibold">
                    <tr>
                      <th className="px-3 py-2">Method</th>
                      <th className="px-3 py-2">Path Template</th>
                      <th className="px-3 py-2">Handler / Op</th>
                      <th className="px-3 py-2">Source</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 font-mono text-[11px]">
                    {discoveredRoutes.map((r, i) => (
                      <tr key={i} className="hover:bg-slate-50/50">
                        <td className="px-3 py-1.5 font-bold text-brand-primary">{r.method}</td>
                        <td className="px-3 py-1.5">{r.path_template}</td>
                        <td className="px-3 py-1.5 text-slate-600">{r.handler}</td>
                        <td className="px-3 py-1.5 text-slate-400">{r.source}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="text-xs text-brand-text-muted italic">
                Click &quot;Discover Routes&quot; to inspect endpoints from OpenAPI or starter heuristics.
              </p>
            )}
          </div>
        )}

        {/* Step 3: Principal & Credential Setup */}
        {step === 3 && (
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-brand-text mb-1">
                  Authentication Type
                </label>
                <select
                  value={authKind}
                  onChange={(e) => setAuthKind(e.target.value)}
                  className="w-full text-xs border border-brand-border rounded-md px-3 py-2 bg-white"
                >
                  <option value="bearer">Bearer Token (JWT / API Key)</option>
                  <option value="basic">HTTP Basic Authentication</option>
                  <option value="cookie">Session Cookie</option>
                  <option value="anonymous">Anonymous (No Auth)</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-brand-text mb-1">
                  Probe Path for Verification
                </label>
                <Input
                  value={probePath}
                  onChange={(e) => setProbePath(e.target.value)}
                  placeholder="/api/health or /api/me"
                />
              </div>
            </div>

            {authKind !== "anonymous" && (
              <div>
                <label className="block text-xs font-semibold text-brand-text mb-1">
                  Test Token or Secret (Masked in Logs)
                </label>
                <Input
                  type="password"
                  value={authToken}
                  onChange={(e) => setAuthToken(e.target.value)}
                  placeholder="Paste test authorization credentials"
                  leftIcon={Key}
                />
              </div>
            )}

            <Button
              variant="outline"
              icon={Shield}
              loading={verifyingPrincipal}
              onClick={handleVerifyPrincipal}
            >
              Verify Principal Authentication
            </Button>

            {principalResult && (
              <div
                className={`p-3 rounded-lg border text-xs font-medium ${
                  principalResult.success
                    ? "bg-emerald-50 border-emerald-200 text-emerald-800"
                    : "bg-amber-50 border-amber-200 text-amber-800"
                }`}
              >
                {principalResult.message}
              </div>
            )}
          </div>
        )}

        {/* Step 4: Baseline Ingestion & Complete */}
        {step === 4 && (
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-brand-text mb-1">Application Name</label>
                <Input value={appName} onChange={(e) => setAppName(e.target.value)} />
              </div>
              <div>
                <label className="block text-xs font-semibold text-brand-text mb-1">Slug Identifier</label>
                <Input value={appSlug} onChange={(e) => setAppSlug(e.target.value)} />
              </div>
            </div>

            <div className="bg-slate-50 border border-brand-border rounded-lg p-3 text-xs space-y-2">
              <div className="font-semibold text-brand-text">Summary of Baseline Ingestion:</div>
              <div className="flex justify-between text-slate-600">
                <span>Target Host:</span>
                <span className="font-mono font-bold text-slate-800">{targetUrl}</span>
              </div>
              <div className="flex justify-between text-slate-600">
                <span>Discovered Routes:</span>
                <span className="font-bold text-brand-primary">{discoveredRoutes.length} endpoints</span>
              </div>
              <div className="flex justify-between text-slate-600">
                <span>Framework:</span>
                <Badge variant="neutral" size="sm">{framework.toUpperCase()}</Badge>
              </div>
            </div>
          </div>
        )}

        {/* Modal Navigation Buttons */}
        <div className="flex items-center justify-between pt-4 border-t border-brand-border">
          {step > 1 ? (
            <Button variant="outline" size="sm" icon={ArrowLeft} onClick={() => setStep(step - 1)}>
              Back
            </Button>
          ) : (
            <div />
          )}

          {step < 4 ? (
            <Button
              variant="primary"
              size="sm"
              icon={ArrowRight}
              onClick={() => {
                if (step === 1 && (!probeResult || !probeResult.reachable)) {
                  toast.warning("Verification Recommended", "Please test the connection first to confirm target is reachable.");
                }
                setStep(step + 1);
              }}
            >
              Next Step
            </Button>
          ) : (
            <Button variant="primary" size="sm" icon={CheckCircle2} loading={submitting} onClick={handleComplete}>
              Complete Onboarding
            </Button>
          )}
        </div>
      </div>
    </Modal>
  );
};
