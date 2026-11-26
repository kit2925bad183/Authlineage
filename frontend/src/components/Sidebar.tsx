import React, { useState } from "react";
import {
  ChevronLeft,
  ChevronRight,
  ShieldCheck,
  Building2,
  Lock,
  Download,
  X,
} from "lucide-react";
import { BrandLogo } from "./ui/BrandLogo";
import { StatusIndicator } from "./ui/StatusIndicator";
import { Icon3D, Icon3DName } from "./icons3d/Icon3D";

export type NavTab =
  | "dashboard"
  | "projects"
  | "releases"
  | "release_compare"
  | "routes"
  | "principals"
  | "scenarios"
  | "monitors"
  | "analysis"
  | "sre"
  | "triage"
  | "timeline"
  | "investigation_timeline"
  | "findings"
  | "intelligence"
  | "auth_graph"
  | "investigation_workspace"
  | "benchmarks"
  | "experiments"
  | "integrations"
  | "evidence"
  | "reports"
  | "settings"
  | "admin_settings"
  | "release_readiness";

export interface SidebarProps {
  currentTab: NavTab;
  onSelectTab: (tab: NavTab) => void;
  findingsCount?: number;
  apiHealthy?: boolean;
  userRole?: string;
  onInstallPwa?: () => void;
  isMobileOpen?: boolean;
  onCloseMobile?: () => void;
}

interface NavItemDef {
  id: NavTab;
  label: string;
  icon3d: Icon3DName;
  badge?: number;
  highlight?: boolean;
}

interface NavSectionDef {
  title: string;
  items: NavItemDef[];
}

export const Sidebar: React.FC<SidebarProps> = ({
  currentTab,
  onSelectTab,
  findingsCount = 0,
  apiHealthy = true,
  userRole,
  onInstallPwa,
  isMobileOpen = false,
  onCloseMobile,
}) => {
  const [isCollapsed, setIsCollapsed] = useState(false);

  const rawNavSections: NavSectionDef[] = [
    {
      title: "OVERVIEW",
      items: [
        { id: "dashboard", label: "Dashboard", icon3d: "dashboard" },
      ],
    },
    {
      title: "SECURITY ASSETS",
      items: [
        { id: "projects", label: "Applications", icon3d: "applications" },
        { id: "releases", label: "Releases & Lineage", icon3d: "releases" },
        { id: "release_compare", label: "Release Diff", icon3d: "releases" },
        { id: "routes", label: "Route Explorer", icon3d: "routes" },
        { id: "principals", label: "Test Principals", icon3d: "shield" },
        { id: "scenarios", label: "Scenario Builder", icon3d: "code" },
      ],
    },
    {
      title: "ANALYSIS ENGINE",
      items: [
        { id: "analysis", label: "Run Analysis", icon3d: "analysis", highlight: true },
        { id: "monitors", label: "Continuous Monitors", icon3d: "routes" },
        { id: "sre", label: "SRE Inspector", icon3d: "routes" },
        { id: "triage", label: "Policy Triage", icon3d: "triage" },
        { id: "investigation_timeline", label: "Security Timeline", icon3d: "findings" },
        { id: "timeline", label: "Bisection Timeline", icon3d: "timeline" },
        { id: "findings", label: "Security Findings", icon3d: "findings", badge: findingsCount },
      ],
    },
    {
      title: "SECURITY INTELLIGENCE",
      items: [
        { id: "intelligence", label: "Risk Intelligence", icon3d: "shield", highlight: true },
        { id: "auth_graph", label: "Relationship Graph", icon3d: "routes" },
        { id: "investigation_workspace", label: "Investigation Workspace", icon3d: "code" },
      ],
    },
    {
      title: "RESEARCH & BENCHMARK",
      items: [
        { id: "benchmarks", label: "Benchmark Lab", icon3d: "experiments" },
        { id: "experiments", label: "Experimental Results", icon3d: "experiments" },
        { id: "integrations", label: "App Integrations", icon3d: "integrations" },
        { id: "evidence", label: "Evidence Explorer", icon3d: "evidence" },
      ],
    },
    {
      title: "SYSTEM & AUDIT",
      items: [
        { id: "reports", label: "Reports & Exports", icon3d: "reports" },
        { id: "settings", label: "Settings & Keys", icon3d: "settings" },
        { id: "admin_settings", label: "Enterprise Admin & DR", icon3d: "shield", highlight: true },
        { id: "release_readiness", label: "Release Readiness (RC)", icon3d: "experiments", highlight: true },
      ],
    },
  ];

  // If user is logged in with a non-admin role, hide admin_settings
  const navSections = rawNavSections.map((section) => ({
    ...section,
    items: section.items.filter((item) => {
      if (item.id === "admin_settings" && userRole && userRole !== "ADMIN") {
        return false;
      }
      return true;
    }),
  }));

  const handleItemClick = (tab: NavTab) => {
    onSelectTab(tab);
    if (onCloseMobile) {
      onCloseMobile();
    }
  };

  // Reusable Nav Content
  const renderNavBody = (collapsed: boolean) => (
    <div className="flex-1 px-3 py-3 space-y-4 overflow-y-auto">
      {navSections.map((section, idx) => (
        <div key={idx} className="space-y-1">
          {!collapsed && (
            <h3 className="px-3 text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-1 font-mono">
              {section.title}
            </h3>
          )}

          <div className="space-y-0.5">
            {section.items.map((item) => {
              const isActive = currentTab === item.id;

              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => handleItemClick(item.id)}
                  title={collapsed ? item.label : undefined}
                  className={`w-full flex items-center gap-3 px-3 py-2 rounded-xl text-xs font-semibold transition-all group relative cursor-pointer ${
                    isActive
                      ? "bg-gradient-to-r from-blue-50 to-indigo-50/40 text-brand-primary border border-brand-border shadow-xs"
                      : "text-slate-600 hover:text-brand-navy hover:bg-slate-50 border border-transparent"
                  } ${item.highlight && !isActive ? "text-indigo-600 bg-indigo-50/30" : ""}`}
                >
                  {/* Active Left Indicator Pill */}
                  {isActive && (
                    <span className="absolute left-0 top-1.5 bottom-1.5 w-1 bg-brand-primary rounded-r" />
                  )}

                  {/* 3D Icon Presentation */}
                  <div className="shrink-0 flex items-center justify-center">
                    <Icon3D name={item.icon3d} size="sm" />
                  </div>

                  {!collapsed && (
                    <span className="truncate flex-1 text-left">{item.label}</span>
                  )}

                  {/* Badge Counter */}
                  {!collapsed && item.badge !== undefined && item.badge > 0 && (
                    <span className="text-[10px] font-bold font-mono px-1.5 py-0.2 rounded-full bg-rose-100 text-rose-700 border border-rose-200">
                      {item.badge}
                    </span>
                  )}

                  {collapsed && item.badge !== undefined && item.badge > 0 && (
                    <span className="absolute top-1.5 right-1.5 w-2 h-2 rounded-full bg-rose-500" />
                  )}
                </button>
              );
            })}
          </div>
        </div>
      ))}
    </div>
  );

  return (
    <>
      {/* 1. Mobile Drawer Backdrop & Slide-over Navigation (< lg) */}
      {isMobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          {/* Backdrop */}
          <div
            className="fixed inset-0 bg-slate-900/50 backdrop-blur-xs transition-opacity animate-fade-in"
            onClick={onCloseMobile}
            aria-hidden="true"
          />

          {/* Drawer Canvas */}
          <div className="relative flex flex-col w-72 max-w-[85vw] bg-white h-full z-10 shadow-2xl border-r border-slate-200 animate-slide-right">
            {/* Mobile Header with Close Button */}
            <div className="h-16 px-4 border-b border-brand-border flex items-center justify-between">
              <BrandLogo variant="full" size="md" />
              <button
                type="button"
                onClick={onCloseMobile}
                aria-label="Close navigation"
                className="w-8 h-8 rounded-lg text-slate-400 hover:text-slate-800 hover:bg-slate-100 flex items-center justify-center transition-colors cursor-pointer"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Workspace Context Capsule */}
            <div className="px-3.5 pt-3.5 pb-1">
              <div className="flex items-center justify-between p-2 rounded-xl bg-slate-50 border border-brand-border/80 text-xs">
                <div className="flex items-center gap-2 min-w-0">
                  <div className="w-6 h-6 rounded-lg bg-brand-primary/10 text-brand-primary flex items-center justify-center shrink-0">
                    <Building2 className="w-3.5 h-3.5" />
                  </div>
                  <div className="min-w-0">
                    <span className="font-bold text-brand-navy truncate block text-[11px] leading-tight">
                      Security Ops
                    </span>
                    <span className="text-[10px] text-slate-400 font-mono truncate block">
                      Primary Workspace
                    </span>
                  </div>
                </div>
                <span className="text-[9px] font-mono font-bold px-1.5 py-0.5 rounded bg-brand-primary/10 text-brand-primary">
                  LIVE
                </span>
              </div>
            </div>

            {/* Nav Body */}
            {renderNavBody(false)}

            {/* Mobile Footer */}
            {onInstallPwa && (
              <div className="px-3 pb-2">
                <button
                  type="button"
                  onClick={onInstallPwa}
                  className="w-full flex items-center justify-center gap-2 py-2 px-3 text-xs font-semibold text-indigo-700 bg-indigo-50 hover:bg-indigo-100 border border-indigo-200 rounded-xl transition-colors cursor-pointer"
                >
                  <Download className="w-3.5 h-3.5" />
                  <span>Install Desktop App</span>
                </button>
              </div>
            )}

            <div className="p-3 border-t border-brand-border bg-slate-50">
              <div className="flex items-center justify-between text-[11px] px-1">
                <div className="flex items-center gap-2">
                  <StatusIndicator status={apiHealthy ? "healthy" : "critical"} size="sm" />
                  <span className="font-semibold text-brand-navy">Core Engine</span>
                </div>
                <span className="text-[10px] font-mono text-slate-400">127.0.0.1:5000</span>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* 2. Desktop Collapsible Sidebar (>= lg) */}
      <aside
        className={`hidden lg:flex bg-white border-r border-brand-border flex-col flex-shrink-0 transition-all duration-200 select-none min-h-screen relative z-20 ${
          isCollapsed ? "w-18" : "w-68"
        }`}
      >
        {/* Brand Header */}
        <div className="h-16 px-4 border-b border-brand-border flex items-center justify-between">
          <div className="flex items-center overflow-hidden">
            <BrandLogo variant={isCollapsed ? "icon" : "full"} size="md" />
          </div>

          <button
            type="button"
            onClick={() => setIsCollapsed(!isCollapsed)}
            aria-label={isCollapsed ? "Expand sidebar" : "Collapse sidebar"}
            className="w-6 h-6 rounded-md border border-brand-border bg-slate-50 flex items-center justify-center text-slate-400 hover:text-brand-navy hover:bg-slate-100 transition-colors cursor-pointer"
          >
            {isCollapsed ? <ChevronRight className="w-3.5 h-3.5" /> : <ChevronLeft className="w-3.5 h-3.5" />}
          </button>
        </div>

        {/* Workspace Context Capsule */}
        {!isCollapsed && (
          <div className="px-3.5 pt-3.5 pb-1">
            <div className="flex items-center justify-between p-2 rounded-xl bg-slate-50 border border-brand-border/80 text-xs">
              <div className="flex items-center gap-2 min-w-0">
                <div className="w-6 h-6 rounded-lg bg-brand-primary/10 text-brand-primary flex items-center justify-center shrink-0">
                  <Building2 className="w-3.5 h-3.5" />
                </div>
                <div className="min-w-0">
                  <span className="font-bold text-brand-navy truncate block text-[11px] leading-tight">
                    Security Ops
                  </span>
                  <span className="text-[10px] text-slate-400 font-mono truncate block">
                    Primary Workspace
                  </span>
                </div>
              </div>
              <span className="text-[9px] font-mono font-bold px-1.5 py-0.5 rounded bg-brand-primary/10 text-brand-primary">
                LIVE
              </span>
            </div>
          </div>
        )}

        {/* Navigation Sections */}
        {renderNavBody(isCollapsed)}

        {/* Install PWA Prompt Button (if installable) */}
        {onInstallPwa && !isCollapsed && (
          <div className="px-3 pb-2">
            <button
              type="button"
              onClick={onInstallPwa}
              className="w-full flex items-center justify-center gap-2 py-2 px-3 text-xs font-semibold text-indigo-700 bg-indigo-50/80 hover:bg-indigo-100/80 border border-indigo-200/80 rounded-xl transition-colors cursor-pointer"
            >
              <Download className="w-3.5 h-3.5" />
              <span>Install Desktop App</span>
            </button>
          </div>
        )}

        {/* Engine Status & Security Footer */}
        <div className="p-3 border-t border-brand-border bg-slate-50/80">
          {isCollapsed ? (
            <div className="flex justify-center" title={apiHealthy ? "Sandbox: Enforced (No-Egress)" : "Engine: Offline"}>
              <StatusIndicator status={apiHealthy ? "healthy" : "critical"} size="sm" />
            </div>
          ) : (
            <div className="space-y-2">
              <div className="flex items-center justify-between text-[11px] px-1">
                <div className="flex items-center gap-2">
                  <StatusIndicator status={apiHealthy ? "healthy" : "critical"} size="sm" />
                  <span className="font-semibold text-brand-navy">Core Engine</span>
                </div>
                <span className="text-[10px] font-mono text-slate-400">127.0.0.1:5000</span>
              </div>

              <div className="flex items-center justify-between px-1 text-[10px] text-slate-500 font-mono pt-1 border-t border-slate-200/60">
                <span className="flex items-center gap-1">
                  <Lock className="w-2.5 h-2.5 text-emerald-600" /> Egress Blocked
                </span>
                <span className="font-bold text-slate-700">v1.0.0-PROD</span>
              </div>
            </div>
          )}
        </div>
      </aside>
    </>
  );
};
