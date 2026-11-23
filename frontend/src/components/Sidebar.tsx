import React, { useState } from "react";
import {
  LayoutDashboard,
  FolderGit2,
  GitBranch,
  Network,
  PlaySquare,
  Compass,
  Scale,
  GitCommitHorizontal,
  ShieldAlert,
  FlaskConical,
  LineChart,
  FileSearch,
  FileText,
  Settings,
  Server,
  ChevronLeft,
  ChevronRight,
  ExternalLink,
} from "lucide-react";
import { BrandLogo } from "./ui/BrandLogo";
import { StatusIndicator } from "./ui/StatusIndicator";

export type NavTab =
  | "dashboard"
  | "projects"
  | "releases"
  | "routes"
  | "analysis"
  | "sre"
  | "triage"
  | "timeline"
  | "findings"
  | "benchmarks"
  | "experiments"
  | "integrations"
  | "evidence"
  | "reports"
  | "settings";

interface SidebarProps {
  currentTab: NavTab;
  onSelectTab: (tab: NavTab) => void;
  findingsCount?: number;
  apiHealthy?: boolean;
}

export const Sidebar: React.FC<SidebarProps> = ({
  currentTab,
  onSelectTab,
  findingsCount = 0,
  apiHealthy = true,
}) => {
  const [isCollapsed, setIsCollapsed] = useState(false);

  const navSections = [
    {
      title: "OVERVIEW",
      items: [
        { id: "dashboard" as NavTab, label: "Dashboard", icon: LayoutDashboard },
      ],
    },
    {
      title: "APPLICATION SECURITY",
      items: [
        { id: "projects" as NavTab, label: "Applications", icon: FolderGit2 },
        { id: "releases" as NavTab, label: "Releases & Lineage", icon: GitBranch },
        { id: "routes" as NavTab, label: "Route Explorer", icon: Network },
      ],
    },
    {
      title: "ANALYSIS",
      items: [
        { id: "analysis" as NavTab, label: "Run Analysis", icon: PlaySquare, highlight: true },
        { id: "sre" as NavTab, label: "SRE Inspector", icon: Compass },
        { id: "triage" as NavTab, label: "Policy Triage", icon: Scale },
        { id: "timeline" as NavTab, label: "Regression Timeline", icon: GitCommitHorizontal },
        { id: "findings" as NavTab, label: "Security Findings", icon: ShieldAlert, badge: findingsCount },
      ],
    },
    {
      title: "RESEARCH & AUDIT",
      items: [
        { id: "benchmarks" as NavTab, label: "Benchmark Lab", icon: FlaskConical },
        { id: "experiments" as NavTab, label: "Experimental Results", icon: LineChart },
        { id: "integrations" as NavTab, label: "App Integrations", icon: Server },
        { id: "evidence" as NavTab, label: "Evidence Explorer", icon: FileSearch },
      ],
    },
    {
      title: "SYSTEM",
      items: [
        { id: "reports" as NavTab, label: "Reports & Exports", icon: FileText },
        { id: "settings" as NavTab, label: "Settings & Health", icon: Settings },
      ],
    },
  ];

  return (
    <aside
      className={`bg-white border-r border-brand-border flex flex-col flex-shrink-0 transition-all duration-200 select-none min-h-screen relative z-20 ${
        isCollapsed ? "w-18" : "w-64"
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
          className="w-6 h-6 rounded-md border border-brand-border bg-slate-50 flex items-center justify-center text-slate-400 hover:text-brand-text hover:bg-slate-100 transition-colors"
        >
          {isCollapsed ? <ChevronRight className="w-3.5 h-3.5" /> : <ChevronLeft className="w-3.5 h-3.5" />}
        </button>
      </div>

      {/* Navigation Sections */}
      <div className="flex-1 px-3 py-4 space-y-5 overflow-y-auto">
        {navSections.map((section, idx) => (
          <div key={idx} className="space-y-1">
            {!isCollapsed && (
              <h3 className="px-3 text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-1.5">
                {section.title}
              </h3>
            )}

            <div className="space-y-0.5">
              {section.items.map((item) => {
                const isActive = currentTab === item.id;
                const Icon = item.icon;

                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => onSelectTab(item.id)}
                    title={isCollapsed ? item.label : undefined}
                    className={`w-full flex items-center gap-3 px-3 py-2 rounded-md text-xs font-medium transition-all group relative ${
                      isActive
                        ? "bg-brand-primary-light text-brand-primary font-semibold shadow-xs"
                        : "text-brand-text-muted hover:text-brand-text hover:bg-slate-50"
                    } ${item.highlight && !isActive ? "text-indigo-600 bg-indigo-50/40" : ""}`}
                  >
                    <Icon
                      className={`w-4 h-4 flex-shrink-0 transition-colors ${
                        isActive
                          ? "text-brand-primary"
                          : item.highlight
                          ? "text-indigo-600"
                          : "text-slate-400 group-hover:text-slate-600"
                      }`}
                    />

                    {!isCollapsed && (
                      <span className="truncate flex-1 text-left">{item.label}</span>
                    )}

                    {!isCollapsed && item.badge !== undefined && item.badge > 0 && (
                      <span className="text-[10px] font-bold px-1.5 py-0.2 rounded-full bg-red-100 text-red-700 border border-red-200">
                        {item.badge}
                      </span>
                    )}

                    {isCollapsed && item.badge !== undefined && item.badge > 0 && (
                      <span className="absolute top-1.5 right-1.5 w-2 h-2 rounded-full bg-red-500" />
                    )}
                  </button>
                );
              })}
            </div>
          </div>
        ))}
      </div>

      {/* Engine Status Footer */}
      <div className="p-3 border-t border-brand-border bg-slate-50/70">
        {isCollapsed ? (
          <div className="flex justify-center" title={apiHealthy ? "Engine: Connected" : "Engine: Offline"}>
            <StatusIndicator status={apiHealthy ? "healthy" : "critical"} size="sm" />
          </div>
        ) : (
          <div className="flex items-center justify-between text-[11px] px-1">
            <div className="flex items-center gap-2">
              <StatusIndicator status={apiHealthy ? "healthy" : "critical"} size="sm" />
              <span className="font-medium text-brand-text">Local Engine</span>
            </div>
            <span className="text-[10px] font-mono text-slate-400">v1.0.0</span>
          </div>
        )}
      </div>
    </aside>
  );
};
