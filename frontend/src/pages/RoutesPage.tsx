import React, { useState } from "react";
import { Network, Search, Filter, Layers, CheckCircle, Tag } from "lucide-react";
import { Project, Release, RouteItem } from "../types";
import { Card } from "../components/Card";
import { Badge } from "../components/Badge";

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
}) => {
  const getMethodBadge = (method: string) => {
    switch (method.toUpperCase()) {
      case "GET":
        return <Badge variant="info">GET</Badge>;
      case "POST":
        return <Badge variant="safe">POST</Badge>;
      case "PUT":
        return <Badge variant="uncertain">PUT</Badge>;
      case "DELETE":
        return <Badge variant="regression">DELETE</Badge>;
      default:
        return <Badge variant="neutral">{method}</Badge>;
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-navy-900 dark:text-white">
            Route Inventory & URL Maps
          </h2>
          <p className="text-xs text-slate-500 mt-1">
            Normalized HTTP route catalog introspected from containerized WSGI/ASGI endpoint routers.
          </p>
        </div>

        {/* Total Count Pill */}
        <div className="flex items-center gap-2">
          <span className="text-xs font-mono px-3 py-1.5 rounded-lg bg-navy-50 text-navy-800 border border-navy-200 dark:bg-navy-950 dark:text-navy-300 dark:border-navy-800 font-semibold">
            {routes.length} Discovered Routes
          </span>
        </div>
      </div>

      {/* Filter and Search Bar */}
      <Card noPadding>
        <div className="p-4 border-b border-slate-100 flex flex-wrap items-center justify-between gap-4 dark:border-slate-800">
          <div className="flex items-center gap-3 flex-1 min-w-[240px]">
            <div className="relative w-full max-w-md">
              <Search className="w-4 h-4 absolute left-3 top-2.5 text-slate-400" />
              <input
                type="text"
                placeholder="Search route template or handler symbol..."
                value={searchTerm}
                onChange={(e) => onSearchChange(e.target.value)}
                className="w-full text-xs pl-9 pr-3 py-2 rounded-lg border border-slate-200 bg-slate-50 dark:bg-slate-800 dark:border-slate-700 text-slate-900 dark:text-slate-100 focus:ring-2 focus:ring-navy-600 focus:outline-none"
              />
            </div>
          </div>

          <div className="flex items-center gap-3">
            {/* Release filter */}
            <select
              value={selectedReleaseId}
              onChange={(e) => onReleaseChange(e.target.value)}
              className="text-xs px-2.5 py-1.5 rounded-lg border border-slate-200 bg-white dark:bg-slate-800 dark:border-slate-700 text-slate-700 dark:text-slate-200 focus:ring-2 focus:ring-navy-600 focus:outline-none cursor-pointer"
            >
              <option value="">All Releases</option>
              {releases.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.version} ({r.role})
                </option>
              ))}
            </select>

            {/* Method filter */}
            <div className="flex items-center gap-1 bg-slate-100 p-1 rounded-lg border border-slate-200 dark:bg-slate-800 dark:border-slate-700">
              {["ALL", "GET", "POST", "PUT", "DELETE"].map((m) => (
                <button
                  key={m}
                  onClick={() => onMethodChange(m === "ALL" ? "" : m)}
                  className={`px-2.5 py-1 rounded text-xs font-mono font-medium transition-colors cursor-pointer ${
                    (selectedMethod === "" && m === "ALL") || selectedMethod === m
                      ? "bg-white text-navy-900 shadow-xs font-bold dark:bg-slate-900 dark:text-white"
                      : "text-slate-500 hover:text-slate-800 dark:text-slate-400"
                  }`}
                >
                  {m}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Route Table */}
        <div className="overflow-x-auto max-h-[600px] overflow-y-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 border-b border-slate-200 text-slate-600 font-mono text-[11px] uppercase tracking-wider sticky top-0 z-10 dark:bg-slate-800/80 dark:border-slate-800 dark:text-slate-400">
              <tr>
                <th className="px-6 py-3">Method</th>
                <th className="px-6 py-3">Normalized Route Template</th>
                <th className="px-6 py-3">Handler Symbol</th>
                <th className="px-6 py-3">Release & Role</th>
                <th className="px-6 py-3">Parameter Roles</th>
                <th className="px-6 py-3 text-right">Confidence</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800 text-slate-700 dark:text-slate-300">
              {routes.map((r) => (
                <tr key={r.id} className="hover:bg-slate-50/70 transition-colors dark:hover:bg-slate-800/40">
                  <td className="px-6 py-3 whitespace-nowrap">{getMethodBadge(r.method)}</td>
                  <td className="px-6 py-3 font-mono font-semibold text-slate-900 dark:text-slate-100">
                    {r.path_template}
                  </td>
                  <td className="px-6 py-3 font-mono text-[11px] text-slate-500 max-w-xs truncate">
                    {r.handler || "<inline_view_func>"}
                  </td>
                  <td className="px-6 py-3 whitespace-nowrap">
                    <span className="font-semibold text-navy-900 dark:text-slate-100 mr-2">
                      {r.release_version}
                    </span>
                    {r.release_role && (
                      <span className="text-[10px] font-mono uppercase px-1.5 py-0.5 rounded bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-400">
                        {r.release_role}
                      </span>
                    )}
                  </td>
                  <td className="px-6 py-3">
                    {r.param_roles && Object.keys(r.param_roles).length > 0 ? (
                      <div className="flex flex-wrap gap-1">
                        {Object.entries(r.param_roles).map(([k, v]) => (
                          <span
                            key={k}
                            className="px-1.5 py-0.5 rounded bg-indigo-50 border border-indigo-200 text-indigo-700 font-mono text-[10px] dark:bg-indigo-950/40 dark:border-indigo-800 dark:text-indigo-400"
                          >
                            {k}: {v}
                          </span>
                        ))}
                      </div>
                    ) : (
                      <span className="text-slate-400 text-[11px]">None</span>
                    )}
                  </td>
                  <td className="px-6 py-3 text-right font-mono text-emerald-600 font-bold">
                    {(r.confidence * 100).toFixed(0)}%
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
};

