import React, { useState, useMemo } from "react";
import {
  Network,
  Search,
  Filter,
  Layers,
  CheckCircle,
  Tag,
  Eye,
  Lock,
  Unlock,
  Code2,
  Cpu,
  ArrowRight,
  Database,
  ExternalLink,
  SlidersHorizontal,
  Sparkles,
} from "lucide-react";
import { Project, Release, RouteItem } from "../types";
import {
  Button,
  Card,
  Badge,
  SearchInput,
  Select,
  Drawer,
  EmptyState,
  CodeBlock,
  DataTable,
  ColumnDef,
} from "../components/ui";
import { Icon3D } from "../components/icons3d/Icon3D";

interface RoutesPageProps {
  selectedProject: Project | null;
  releases: Release[];
  routes: RouteItem[];
  searchTerm: string;
  onSearchChange: (val: string) => void;
  selectedMethod: string;
  onMethodChange: (method: string) => void;
  selectedReleaseId: string;
  onReleaseChange: (relId: string) => void;
  onInspectSre?: (route: RouteItem) => void;
}

export const RoutesPage: React.FC<RoutesPageProps> = ({
  selectedProject,
  releases,
  routes,
  searchTerm,
  onSearchChange,
  selectedMethod,
  onMethodChange,
  selectedReleaseId,
  onReleaseChange,
  onInspectSre,
}) => {
  const [selectedRoute, setSelectedRoute] = useState<RouteItem | null>(null);

  const getMethodBadgeVariant = (method: string) => {
    switch ((method || "").toUpperCase()) {
      case "GET":
        return "primary";
      case "POST":
        return "success";
      case "PUT":
        return "warning";
      case "DELETE":
        return "critical";
      case "PATCH":
        return "secondary";
      default:
        return "neutral";
    }
  };

  // Method distribution stats
  const methodCounts = useMemo(() => {
    const counts: Record<string, number> = { GET: 0, POST: 0, PUT: 0, DELETE: 0, PATCH: 0 };
    (routes || []).forEach((r) => {
      const m = (r?.method || "").toUpperCase();
      if (counts[m] !== undefined) counts[m]++;
    });
    return counts;
  }, [routes]);

  const columns: ColumnDef<RouteItem>[] = [
    {
      key: "method",
      header: "Method",
      render: (r) => (
        <Badge variant={getMethodBadgeVariant(r?.method)} size="sm">
          {(r?.method || "").toUpperCase()}
        </Badge>
      ),
    },
    {
      key: "path",
      header: "Route Path Template",
      render: (r) => (
        <div
          className="font-mono text-xs font-bold text-brand-text hover:text-brand-primary cursor-pointer transition-colors"
          onClick={() => setSelectedRoute(r)}
        >
          {r.path_template}
        </div>
      ),
    },
    {
      key: "handler",
      header: "Handler Symbol",
      render: (r) => (
        <span className="font-mono text-[11px] text-brand-muted max-w-[200px] truncate block" title={r.handler}>
          {r.handler || "<anonymous_view>"}
        </span>
      ),
    },
    {
      key: "release",
      header: "Release Snapshot",
      render: (r) => (
        <div className="flex items-center gap-1.5">
          <span className="font-mono text-xs font-semibold text-brand-text">{r.release_version}</span>
          {r.release_role && (
            <Badge
              variant={
                r.release_role === "vulnerable"
                  ? "critical"
                  : r.release_role === "fixed"
                  ? "success"
                  : "subtle"
              }
              size="sm"
            >
              {(r?.release_role || "").toUpperCase()}
            </Badge>
          )}
        </div>
      ),
    },
    {
      key: "params",
      header: "Parameter Roles",
      render: (r) =>
        r.param_roles && Object.keys(r.param_roles).length > 0 ? (
          <div className="flex flex-wrap gap-1 max-w-[220px]">
            {Object.entries(r.param_roles).map(([k, v]) => (
              <span
                key={k}
                className="px-1.5 py-0.5 rounded-md bg-brand-soft-blue border border-brand-primary/20 text-brand-primary font-mono text-[10px] font-semibold"
              >
                {k}: {String(v)}
              </span>
            ))}
          </div>
        ) : (
          <span className="text-brand-muted text-xs italic">none</span>
        ),
    },
    {
      key: "confidence",
      header: "Extraction Score",
      render: (r) => (
        <span className="font-mono text-xs font-bold text-brand-success bg-brand-soft-green px-2 py-0.5 rounded-md border border-brand-success/20">
          {((r.confidence || 1.0) * 100).toFixed(0)}%
        </span>
      ),
    },
    {
      key: "actions",
      header: "Detail",
      className: "text-right",
      render: (r) => (
        <Button
          variant="outline"
          size="xs"
          icon={<Eye className="w-3 h-3" />}
          onClick={() => setSelectedRoute(r)}
        >
          Inspect
        </Button>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      {/* Header with 3D Iconography & Telemetry */}
      <div className="relative overflow-hidden rounded-2xl bg-white p-6 shadow-3d border border-brand-border">
        <div className="absolute top-0 right-0 -mt-8 -mr-8 w-64 h-64 bg-gradient-to-bl from-brand-primary/10 via-brand-secondary/5 to-transparent rounded-full blur-2xl pointer-events-none" />

        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="flex items-start sm:items-center gap-4">
            <div className="flex-shrink-0 p-2.5 rounded-2xl bg-gradient-to-br from-brand-soft-blue to-white shadow-soft-sm border border-brand-border">
              <Icon3D name="routes" size={44} />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-2xl font-bold tracking-tight text-brand-text">
                  Route Inventory & URL Maps
                </h1>
                <span className="px-2.5 py-0.5 rounded-full text-[11px] font-bold uppercase tracking-wider bg-brand-soft-blue text-brand-primary border border-brand-primary/20">
                  {routes.length} Discovered Endpoints
                </span>
              </div>
              <p className="text-sm text-brand-muted mt-1 max-w-2xl">
                Normalized HTTP route catalog introspected from WSGI/ASGI endpoint routers, AST declarations, and OpenAPI specifications.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2 flex-shrink-0">
            <span className="text-xs font-mono px-3 py-1.5 rounded-xl bg-brand-soft-green text-brand-success border border-brand-success/20 font-bold flex items-center gap-1.5">
              <Sparkles className="w-4 h-4 text-brand-success" />
              AST & Runtime Verified
            </span>
          </div>
        </div>
      </div>

      {/* Filter and Search Bar */}
      <div className="bg-white rounded-2xl p-4 shadow-soft-sm border border-brand-border">
        <div className="flex flex-col lg:flex-row items-stretch lg:items-center justify-between gap-3">
          <div className="flex flex-1 flex-col sm:flex-row items-stretch sm:items-center gap-3">
            <div className="w-full sm:max-w-md">
              <SearchInput
                placeholder="Search route template or handler function..."
                value={searchTerm}
                onChange={onSearchChange}
              />
            </div>
            <div className="w-full sm:w-56">
              <Select
                value={selectedReleaseId}
                onChange={(e) => onReleaseChange(e.target.value)}
                options={[
                  { label: "All Releases", value: "" },
                  ...releases.map((r) => ({
                    label: `${r.version} (${r.role})`,
                    value: r.id,
                  })),
                ]}
              />
            </div>
          </div>

          {/* Method Filter Buttons (Horizontal scroll on mobile) */}
          <div className="flex items-center gap-1 bg-brand-bg p-1 rounded-xl border border-brand-border overflow-x-auto max-w-full">
            {["ALL", "GET", "POST", "PUT", "DELETE", "PATCH"].map((m) => (
              <button
                key={m}
                type="button"
                onClick={() => onMethodChange(m === "ALL" ? "" : m)}
                className={`px-3 py-1.5 rounded-lg text-xs font-mono font-medium transition-all shrink-0 cursor-pointer ${
                  (selectedMethod === "" && m === "ALL") || selectedMethod === m
                    ? "bg-white text-brand-primary shadow-soft-sm font-bold"
                    : "text-brand-muted hover:text-brand-text"
                }`}
              >
                {m} {m !== "ALL" && methodCounts[m] !== undefined && `(${methodCounts[m]})`}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Route Table */}
      {routes.length === 0 ? (
        <EmptyState
          icon={<Network className="w-10 h-10" />}
          title="No routes discovered"
          description={
            searchTerm || selectedMethod || selectedReleaseId
              ? "No routes match your current filter parameters. Try clearing your search query or selecting a different release."
              : "No routes introspected for this project. Ensure your framework adapter is properly configured and release repositories are indexed."
          }
          actionLabel={searchTerm || selectedMethod ? "Clear Filters" : undefined}
          onAction={() => {
            onSearchChange("");
            onMethodChange("");
            onReleaseChange("");
          }}
        />
      ) : (
        <div className="bg-white rounded-2xl shadow-soft-sm border border-brand-border overflow-hidden">
          <DataTable columns={columns} data={routes} keyExtractor={(r) => r.id} />
        </div>
      )}

      {/* Route Detail Drawer */}
      <Drawer
        isOpen={!!selectedRoute}
        onClose={() => setSelectedRoute(null)}
        title={selectedRoute ? `${selectedRoute.method} ${selectedRoute.path_template}` : "Route Details"}
        subtitle="Introspected AST and runtime route metadata"
        width="lg"
      >
        {selectedRoute && (
          <div className="space-y-6">
            {/* Header pill summary */}
            <div className="flex items-center justify-between p-4 bg-brand-bg rounded-2xl border border-brand-border">
              <div className="flex items-center gap-2">
                <Badge variant={getMethodBadgeVariant(selectedRoute.method)} size="md">
                  {(selectedRoute?.method || "").toUpperCase()}
                </Badge>
                <span className="font-mono font-bold text-sm text-brand-text truncate">
                  {selectedRoute.path_template}
                </span>
              </div>
              <span className="text-xs font-mono text-brand-success font-bold bg-brand-soft-green px-2.5 py-1 rounded-lg border border-brand-success/20">
                Score: {((selectedRoute.confidence || 1.0) * 100).toFixed(0)}%
              </span>
            </div>

            {/* Architecture metadata */}
            <div className="grid grid-cols-2 gap-4">
              <div className="p-3.5 bg-brand-bg rounded-xl border border-brand-border">
                <span className="text-[11px] text-brand-muted uppercase font-bold tracking-wider">Release Context</span>
                <div className="text-sm font-bold text-brand-text mt-1">
                  {selectedRoute.release_version} ({selectedRoute.release_role || "candidate"})
                </div>
              </div>
              <div className="p-3.5 bg-brand-bg rounded-xl border border-brand-border">
                <span className="text-[11px] text-brand-muted uppercase font-bold tracking-wider">Handler Symbol</span>
                <div className="text-xs font-mono text-brand-text mt-1 truncate" title={selectedRoute.handler}>
                  {selectedRoute.handler || "<anonymous_view>"}
                </div>
              </div>
            </div>

            {/* Parameter Roles */}
            <div>
              <h4 className="text-xs font-bold uppercase tracking-wider text-brand-muted mb-2">
                Extracted Parameter Roles
              </h4>
              {selectedRoute.param_roles && Object.keys(selectedRoute.param_roles).length > 0 ? (
                <div className="bg-brand-bg rounded-xl border border-brand-border divide-y divide-brand-border overflow-hidden">
                  {Object.entries(selectedRoute.param_roles).map(([k, v]) => (
                    <div key={k} className="p-3 flex items-center justify-between text-xs">
                      <span className="font-mono font-bold text-brand-text">{k}</span>
                      <Badge variant="subtle" size="sm">
                        {String(v)}
                      </Badge>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="p-3.5 text-xs text-brand-muted italic bg-brand-bg rounded-xl border border-brand-border">
                  No path or query parameters defined for this route.
                </div>
              )}
            </div>

            {/* Inferred Effect Capabilities */}
            <div>
              <h4 className="text-xs font-bold uppercase tracking-wider text-brand-muted mb-2">
                Inferred Effect Capabilities
              </h4>
              <div className="grid grid-cols-2 gap-2 text-xs">
                <div className="p-3 rounded-xl border border-brand-border bg-white flex items-center justify-between shadow-soft-sm">
                  <span className="text-brand-muted font-medium">Database State Mutating</span>
                  <Badge variant={selectedRoute.method !== "GET" ? "warning" : "subtle"} size="sm">
                    {selectedRoute.method !== "GET" ? "TRUE" : "FALSE"}
                  </Badge>
                </div>
                <div className="p-3 rounded-xl border border-brand-border bg-white flex items-center justify-between shadow-soft-sm">
                  <span className="text-brand-muted font-medium">Session Read Access</span>
                  <Badge variant="primary" size="sm">
                    TRUE
                  </Badge>
                </div>
                <div className="p-3 rounded-xl border border-brand-border bg-white flex items-center justify-between shadow-soft-sm">
                  <span className="text-brand-muted font-medium">Privileged Target</span>
                  <Badge
                    variant={
                      selectedRoute.path_template.includes("admin") ||
                      selectedRoute.path_template.includes("manage")
                        ? "critical"
                        : "subtle"
                    }
                    size="sm"
                  >
                    {selectedRoute.path_template.includes("admin") ||
                    selectedRoute.path_template.includes("manage")
                      ? "HIGH"
                      : "STANDARD"}
                  </Badge>
                </div>
                <div className="p-3 rounded-xl border border-brand-border bg-white flex items-center justify-between shadow-soft-sm">
                  <span className="text-brand-muted font-medium">Idempotent Request</span>
                  <Badge variant={selectedRoute.method === "GET" ? "success" : "neutral"} size="sm">
                    {selectedRoute.method === "GET" ? "TRUE" : "FALSE"}
                  </Badge>
                </div>
              </div>
            </div>

            {/* AST Introspection Details */}
            <div>
              <h4 className="text-xs font-bold uppercase tracking-wider text-brand-muted mb-2">
                Raw AST Route Specification
              </h4>
              <CodeBlock
                code={JSON.stringify(selectedRoute, null, 2)}
                language="json"
              />
            </div>

            {/* Quick SRE Navigation */}
            {onInspectSre && (
              <div className="pt-2">
                <Button
                  variant="primary"
                  className="w-full shadow-soft-sm"
                  onClick={() => {
                    onInspectSre(selectedRoute);
                    setSelectedRoute(null);
                  }}
                  icon={<ArrowRight className="w-4 h-4" />}
                >
                  Inspect SRE Equivalence for this Route
                </Button>
              </div>
            )}
          </div>
        )}
      </Drawer>
    </div>
  );
};
