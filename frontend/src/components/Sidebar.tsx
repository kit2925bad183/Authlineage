import React from "react";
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
  ShieldCheck,
  Server,
} from "lucide-react";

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
}

export const Sidebar: React.FC<SidebarProps> = ({ currentTab, onSelectTab, findingsCount = 0 }) => {
  const navSections = [
    {
      title: "OVERVIEW & ASSETS",
      items: [
        { id: "dashboard" as NavTab, label: "Overview Dashboard", icon: LayoutDashboard },
        { id: "projects" as NavTab, label: "Projects", icon: FolderGit2 },
        { id: "releases" as NavTab, label: "Release Topologies", icon: GitBranch },
        { id: "routes" as NavTab, label: "Route Inventory", icon: Network },
      ],
    },
    {
      title: "RESEARCH WORKSPACE",
      items: [
        { id: "analysis" as NavTab, label: "Run Analysis", icon: PlaySquare, highlight: true },
        { id: "sre" as NavTab, label: "SRE Inspector", icon: Compass },
        { id: "triage" as NavTab, label: "Policy Triage", icon: Scale },
        { id: "timeline" as NavTab, label: "Regression Timeline", icon: GitCommitHorizontal },
        { id: "findings" as NavTab, label: "Security Findings", icon: ShieldAlert, badge: findingsCount },
      ],
    },
    {
      title: "EVALUATION & AUDIT",
      items: [
        { id: "benchmarks" as NavTab, label: "Benchmark Lab", icon: FlaskConical },
        { id: "experiments" as NavTab, label: "Experimental Results", icon: LineChart },
        { id: "integrations" as NavTab, label: "App Integrations", icon: Server },
        { id: "evidence" as NavTab, label: "Evidence Explorer", icon: FileSearch },
        { id: "reports" as NavTab, label: "Report Generator", icon: FileText },
        { id: "settings" as NavTab, label: "Settings & Health", icon: Settings },
      ],
    },
  ];

  return (
    <aside className="w-64 bg-slate-900 border-r border-slate-800 flex flex-col flex-shrink-0 text-slate-300 min-h-screen">
      {/* Brand Header */}
      <div className="h-16 px-5 border-b border-slate-800 flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-navy-600 flex items-center justify-center text-white shadow-xs">
            <ShieldCheck className="w-5 h-5 text-sky-300" />
          </div>
          <div>
            <h1 className="text-sm font-bold tracking-tight text-white flex items-center gap-1.5">
              AUTHLINEAGE
              <span className="text-[10px] font-semibold uppercase px-1.5 py-0.5 rounded bg-sky-950 text-sky-400 border border-sky-800">
                RESEARCH
              </span>
            </h1>
            <p className="text-[10px] text-slate-400 font-mono">v1.0.0 • Local Engine</p>
          </div>
        </div>
      </div>

      {/* Navigation Groups */}
      <div className="flex-1 px-3 py-4 space-y-6 overflow-y-auto">
        {navSections.map((section, idx) => (
          <div key={idx}>
            <p className="px-3 text-[10px] font-bold uppercase tracking-wider text-slate-500 mb-1.5 font-mono">
              {section.title}
            </p>
            <div className="space-y-0.5">
              {section.items.map((item) => {
                const Icon = item.icon;
                const isActive = currentTab === item.id;
                return (
                  <button
                    key={item.id}
                    onClick={() => onSelectTab(item.id)}
                    className={`w-full flex items-center justify-between px-3 py-2 rounded-lg text-xs font-medium transition-colors cursor-pointer ${
                      isActive
                        ? "bg-navy-700/80 text-white font-semibold shadow-xs"
                        : "text-slate-400 hover:text-slate-100 hover:bg-slate-800/60"
                    } ${item.highlight && !isActive ? "text-sky-400 font-semibold" : ""}`}
                  >
                    <div className="flex items-center gap-2.5">
                      <Icon className={`w-4 h-4 ${isActive ? "text-sky-400" : "text-slate-400"}`} />
                      <span>{item.label}</span>
                    </div>
                    {item.badge !== undefined && item.badge > 0 && (
                      <span className="px-1.5 py-0.2 rounded-full text-[10px] font-bold bg-rose-500/20 text-rose-400 border border-rose-500/30">
                        {item.badge}
                      </span>
                    )}
                  </button>
                );
              })}
            </div>
          </div>
        ))}
      </div>

      {/* Sandbox Security Guard Footer Indicator */}
      <div className="p-3 border-t border-slate-800/80 bg-slate-950/40">
        <div className="p-2.5 rounded-lg bg-slate-900/90 border border-slate-800 flex items-center justify-between text-[11px]">
          <div className="flex items-center gap-2">
            <div className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
            <span className="text-slate-300 font-mono text-[10px]">No-Egress Sandbox</span>
          </div>
          <span className="text-[10px] text-emerald-400 font-semibold uppercase">ACTIVE</span>
        </div>
      </div>
    </aside>
  );
};

