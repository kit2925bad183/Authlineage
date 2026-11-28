import React, { useState, useEffect, useMemo } from "react";
import {
  Search,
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
  ArrowRight,
} from "lucide-react";
import { NavTab } from "../Sidebar";
import { Finding, RouteItem, Project } from "../../types";

export interface CommandPaletteProps {
  isOpen: boolean;
  onClose: () => void;
  onNavigate: (tab: NavTab) => void;
  findings?: Finding[];
  routes?: RouteItem[];
  projects?: Project[];
  onSelectFinding?: (finding: Finding) => void;
  onSelectProject?: (project: Project) => void;
}

export const CommandPalette: React.FC<CommandPaletteProps> = ({
  isOpen,
  onClose,
  onNavigate,
  findings = [],
  routes = [],
  projects = [],
  onSelectFinding,
  onSelectProject,
}) => {
  const [query, setQuery] = useState("");
  const [selectedIndex, setSelectedIndex] = useState(0);

  const navigationItems = [
    { id: "dashboard", label: "Dashboard Overview", category: "Overview", icon: LayoutDashboard, tab: "dashboard" as NavTab },
    { id: "projects", label: "Applications Management", category: "Application Security", icon: FolderGit2, tab: "projects" as NavTab },
    { id: "releases", label: "Release Topologies & Lineage", category: "Application Security", icon: GitBranch, tab: "releases" as NavTab },
    { id: "routes", label: "Route Inventory Explorer", category: "Application Security", icon: Network, tab: "routes" as NavTab },
    { id: "analysis", label: "Run Regression Analysis", category: "Analysis", icon: PlaySquare, tab: "analysis" as NavTab },
    { id: "sre", label: "Semantic Route Equivalence (SRE) Inspector", category: "Analysis", icon: Compass, tab: "sre" as NavTab },
    { id: "triage", label: "Policy Evolution Triage Engine", category: "Analysis", icon: Scale, tab: "triage" as NavTab },
    { id: "timeline", label: "Regression Timeline Localization", category: "Analysis", icon: GitCommitHorizontal, tab: "timeline" as NavTab },
    { id: "findings", label: "Security Findings & BAC Defects", category: "Analysis", icon: ShieldAlert, tab: "findings" as NavTab },
    { id: "benchmarks", label: "Benchmark Lab (AL-Bench-210)", category: "Research & Audit", icon: FlaskConical, tab: "benchmarks" as NavTab },
    { id: "experiments", label: "Experimental Results & Statistical Tests", category: "Research & Audit", icon: LineChart, tab: "experiments" as NavTab },
    { id: "integrations", label: "App Integrations (Flask, Django, MLflow, Wagtail)", category: "Research & Audit", icon: Server, tab: "integrations" as NavTab },
    { id: "evidence", label: "Content-Addressed Evidence Explorer", category: "Research & Audit", icon: FileSearch, tab: "evidence" as NavTab },
    { id: "reports", label: "Report Generator & Exports", category: "System", icon: FileText, tab: "reports" as NavTab },
    { id: "settings", label: "Security Settings & Audit Logs", category: "System", icon: Settings, tab: "settings" as NavTab },
  ];

  const q = (query || "").trim().toLowerCase();

  const filtered = useMemo(() => {
    if (!q) {
      return navigationItems.map((item) => ({
        ...item,
        onSelect: () => onNavigate(item.tab),
      }));
    }

    const results: Array<{
      id: string;
      label: string;
      category: string;
      icon: any;
      onSelect: () => void;
    }> = [];

    // 1. Findings matches
    (findings || [])
      .filter(
        (f) =>
          (f?.finding_uid || "").toLowerCase().includes(q) ||
          (f?.title || "").toLowerCase().includes(q) ||
          (f?.original_route || "").toLowerCase().includes(q) ||
          (f?.severity || "").toLowerCase().includes(q)
      )
      .slice(0, 4)
      .forEach((f) => {
        results.push({
          id: `finding-${f.id}`,
          label: `${f.finding_uid}: ${f.title}`,
          category: `Finding (${f.severity})`,
          icon: ShieldAlert,
          onSelect: () => {
            if (onSelectFinding) onSelectFinding(f);
            else onNavigate("findings");
          },
        });
      });

    // 2. Route matches
    (routes || [])
      .filter(
        (r) =>
          (r?.path_template || "").toLowerCase().includes(q) ||
          (r?.method || "").toLowerCase().includes(q) ||
          (r?.handler || "").toLowerCase().includes(q)
      )
      .slice(0, 4)
      .forEach((r) => {
        results.push({
          id: `route-${r.id}`,
          label: `${r.method} ${r.path_template}`,
          category: "Route",
          icon: Network,
          onSelect: () => onNavigate("routes"),
        });
      });

    // 3. Project matches
    (projects || [])
      .filter(
        (p) =>
          (p?.name || "").toLowerCase().includes(q) ||
          (p?.framework || "").toLowerCase().includes(q)
      )
      .slice(0, 3)
      .forEach((p) => {
        results.push({
          id: `proj-${p.id}`,
          label: `${p.name} (${p.framework})`,
          category: "Application",
          icon: FolderGit2,
          onSelect: () => {
            if (onSelectProject) onSelectProject(p);
            else onNavigate("releases");
          },
        });
      });

    // 4. Navigation pages
    navigationItems
      .filter(
        (item) =>
          (item.label || "").toLowerCase().includes(q) ||
          (item.category || "").toLowerCase().includes(q)
      )
      .forEach((item) => {
        results.push({
          ...item,
          onSelect: () => onNavigate(item.tab),
        });
      });

    return results;
  }, [q, findings, routes, projects, onNavigate, onSelectFinding, onSelectProject]);

  useEffect(() => {
    setSelectedIndex(0);
  }, [query]);

  // Handle keyboard navigation inside command palette
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (!isOpen) return;

      if (e.key === "ArrowDown") {
        e.preventDefault();
        setSelectedIndex((prev) => (prev < filtered.length - 1 ? prev + 1 : 0));
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        setSelectedIndex((prev) => (prev > 0 ? prev - 1 : filtered.length - 1));
      } else if (e.key === "Enter") {
        e.preventDefault();
        if (filtered[selectedIndex]) {
          filtered[selectedIndex].onSelect();
          onClose();
        }
      } else if (e.key === "Escape") {
        onClose();
      }
    };

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [isOpen, filtered, selectedIndex, onClose]);

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center pt-20 p-4 bg-slate-900/40 backdrop-blur-xs animate-fade-in">
      <div className="fixed inset-0" onClick={onClose} />

      <div
        role="dialog"
        aria-modal="true"
        className="relative w-full max-w-xl bg-white rounded-xl shadow-modal border border-brand-border overflow-hidden z-10"
      >
        {/* Search Input */}
        <div className="flex items-center px-4 py-3.5 border-b border-brand-border gap-3">
          <Search className="w-4.5 h-4.5 text-slate-400 flex-shrink-0" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search pages, routes, findings, releases... (↑↓ to navigate, Enter to select)"
            autoFocus
            className="w-full bg-transparent text-sm text-brand-text placeholder:text-slate-400 focus:outline-none font-medium"
          />
          <kbd className="hidden sm:inline-block text-[10px] font-semibold text-slate-400 bg-slate-100 border border-slate-200 px-1.5 py-0.5 rounded">
            ESC
          </kbd>
        </div>

        {/* Results List */}
        <div className="max-h-[380px] overflow-y-auto p-2 divide-y divide-slate-100">
          {filtered.length === 0 ? (
            <div className="p-8 text-center text-xs text-brand-text-muted">
              No results found for &ldquo;<span className="font-semibold">{query}</span>&rdquo;
            </div>
          ) : (
            filtered.map((item, idx) => {
              const isSelected = idx === selectedIndex;
              const Icon = item.icon;

              return (
                <div
                  key={item.id}
                  onClick={() => {
                    item.onSelect();
                    onClose();
                  }}
                  onMouseEnter={() => setSelectedIndex(idx)}
                  className={`flex items-center justify-between px-3.5 py-2.5 rounded-lg cursor-pointer transition-colors text-xs ${
                    isSelected ? "bg-brand-primary-light text-brand-primary" : "text-brand-text hover:bg-slate-50"
                  }`}
                >
                  <div className="flex items-center gap-3 min-w-0">
                    <div
                      className={`w-7 h-7 rounded-md flex items-center justify-center flex-shrink-0 ${
                        isSelected ? "bg-brand-primary text-white" : "bg-slate-100 text-slate-600"
                      }`}
                    >
                      <Icon className="w-3.5 h-3.5" />
                    </div>
                    <div className="flex flex-col min-w-0">
                      <span className="font-medium truncate">{item.label}</span>
                      <span className="text-[10px] text-slate-400">{item.category}</span>
                    </div>
                  </div>

                  <div className="flex items-center gap-1 text-[11px] text-slate-400">
                    <span>Jump</span>
                    <ArrowRight className="w-3 h-3" />
                  </div>
                </div>
              );
            })
          )}
        </div>

        {/* Footer */}
        <div className="px-4 py-2.5 bg-slate-50 border-t border-brand-border flex items-center justify-between text-[11px] text-slate-400">
          <div className="flex items-center gap-2">
            <span>Navigation:</span>
            <kbd className="px-1 py-0.5 bg-white border border-slate-200 rounded text-[10px]">↑</kbd>
            <kbd className="px-1 py-0.5 bg-white border border-slate-200 rounded text-[10px]">↓</kbd>
          </div>
          <div>
            <span>Select:</span> <kbd className="px-1.5 py-0.5 bg-white border border-slate-200 rounded text-[10px]">Enter</kbd>
          </div>
        </div>
      </div>
    </div>
  );
};

