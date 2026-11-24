import React from "react";
import { Search, Play, Server, Database, Sparkles, FolderGit2, Activity } from "lucide-react";
import { Project } from "../types";
import { Button } from "./ui/Button";
import { Breadcrumb } from "./ui/Breadcrumb";
import { StatusIndicator } from "./ui/StatusIndicator";
import { NotificationsPopover } from "./notifications/NotificationsPopover";

interface NavbarProps {
  projects: Project[];
  selectedProject: Project | null;
  onSelectProject: (proj: Project) => void;
  onRunAnalysisClick: () => void;
  onOpenCommandPalette: () => void;
  onOpenJobsDrawer?: () => void;
  onNavigateTab?: (tab: string) => void;
  currentTabName: string;
}

export const Navbar: React.FC<NavbarProps> = ({
  projects,
  selectedProject,
  onSelectProject,
  onRunAnalysisClick,
  onOpenCommandPalette,
  onOpenJobsDrawer,
  onNavigateTab,
  currentTabName,
}) => {
  const breadcrumbItems = [
    { label: "Workspace" },
    { label: currentTabName.charAt(0).toUpperCase() + currentTabName.slice(1), active: true },
  ];

  return (
    <header className="h-16 bg-white border-b border-brand-border px-6 flex items-center justify-between sticky top-0 z-30 select-none shadow-xs">
      {/* Left: Breadcrumbs & Project Context */}
      <div className="flex items-center gap-4">
        <Breadcrumb items={breadcrumbItems} />

        <div className="h-4 w-px bg-slate-200 hidden sm:block" />

        {/* Application Selector */}
        {projects.length > 0 && (
          <div className="hidden sm:flex items-center gap-2">
            <FolderGit2 className="w-3.5 h-3.5 text-slate-400" />
            <select
              id="navbar-project-select"
              value={selectedProject?.id || ""}
              onChange={(e) => {
                const p = projects.find((item) => item.id === e.target.value);
                if (p) onSelectProject(p);
              }}
              className="text-xs font-semibold bg-slate-50 border border-brand-border rounded-md px-2.5 py-1 text-brand-text hover:border-slate-300 focus:outline-none focus:ring-1 focus:ring-brand-primary cursor-pointer transition-colors"
            >
              {projects.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name} ({p.framework})
                </option>
              ))}
            </select>
          </div>
        )}
      </div>

      {/* Center: Global Search & Command Palette Trigger */}
      <div className="flex-1 max-w-md mx-6 hidden md:block">
        <button
          type="button"
          onClick={onOpenCommandPalette}
          className="w-full flex items-center justify-between px-3 py-1.5 text-xs bg-slate-50 hover:bg-slate-100/80 border border-brand-border rounded-md text-brand-text-muted transition-all hover:border-slate-300 shadow-xs"
        >
          <div className="flex items-center gap-2.5">
            <Search className="w-3.5 h-3.5 text-slate-400" />
            <span>Search routes, releases, findings...</span>
          </div>
          <kbd className="text-[10px] font-mono font-semibold text-slate-500 bg-white border border-slate-200 px-1.5 py-0.5 rounded shadow-xs">
            Ctrl + K
          </kbd>
        </button>
      </div>

      {/* Right: Engine Status & Actions */}
      <div className="flex items-center gap-3">
        {/* Engine Pills */}
        <div className="hidden lg:flex items-center gap-2 text-[11px] font-medium text-slate-600 bg-slate-50 border border-brand-border px-2.5 py-1 rounded-md">
          <StatusIndicator status="healthy" size="sm" />
          <span>API 127.0.0.1:5000</span>
        </div>

        {/* Mobile Search Button */}
        <button
          type="button"
          onClick={onOpenCommandPalette}
          aria-label="Search"
          className="p-2 rounded-md border border-brand-border text-slate-500 hover:text-brand-text hover:bg-slate-50 md:hidden"
        >
          <Search className="w-4 h-4" />
        </button>

        {/* Background Jobs Button */}
        {onOpenJobsDrawer && (
          <button
            type="button"
            onClick={onOpenJobsDrawer}
            aria-label="Background Tasks"
            title="View Background Jobs & Workers"
            className="p-2 rounded-md border border-brand-border text-slate-500 hover:text-brand-text hover:bg-slate-50 transition-colors cursor-pointer"
          >
            <Activity className="w-4 h-4" />
          </button>
        )}

        {/* Notifications Popover */}
        <NotificationsPopover onNavigateTab={onNavigateTab} />

        {/* Run Analysis Action */}
        <Button
          size="sm"
          variant="primary"
          icon={Play}
          onClick={onRunAnalysisClick}
          className="shadow-xs"
        >
          Run Analysis
        </Button>
      </div>
    </header>
  );
};
