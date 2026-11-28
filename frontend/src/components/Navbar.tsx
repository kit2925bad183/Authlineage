import React from "react";
import {
  Search,
  Play,
  FolderGit2,
  Activity,
  LogOut,
  Menu,
} from "lucide-react";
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
  currentUser?: { email: string; full_name?: string; role?: string } | null;
  onLogout?: () => void;
  onInstallPwa?: () => void;
  onOpenMobileSidebar?: () => void;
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
  currentUser,
  onLogout,
  onOpenMobileSidebar,
}) => {
  const formatTabName = (name: string) => {
    if (!name) return "";
    return name
      .split("_")
      .map((w) => (w ? w.charAt(0).toUpperCase() + w.slice(1) : ""))
      .join(" ");
  };

  const breadcrumbItems = [
    { label: "Workspace" },
    { label: formatTabName(currentTabName), active: true },
  ];

  return (
    <header className="h-16 bg-white border-b border-brand-border px-3 sm:px-6 flex items-center justify-between sticky top-0 z-30 select-none shadow-xs">
      {/* Left: Mobile Menu Toggle + Breadcrumbs & Project Selector */}
      <div className="flex items-center gap-2 sm:gap-4 min-w-0">
        {/* Hamburger Menu Toggle (Mobile / Tablet < lg) */}
        {onOpenMobileSidebar && (
          <button
            type="button"
            onClick={onOpenMobileSidebar}
            aria-label="Open sidebar menu"
            className="lg:hidden p-1.5 -ml-1 text-slate-500 hover:text-brand-navy hover:bg-slate-100 rounded-lg transition-colors cursor-pointer"
          >
            <Menu className="w-5 h-5" />
          </button>
        )}

        {/* Breadcrumb (Hidden on tiny mobile to preserve room for project selector) */}
        <div className="hidden md:flex items-center">
          <Breadcrumb items={breadcrumbItems} />
        </div>

        <div className="h-4 w-px bg-slate-200 hidden md:block" />

        {/* Application Selector */}
        {projects.length > 0 && (
          <div className="flex items-center gap-1.5 min-w-0">
            <FolderGit2 className="w-3.5 h-3.5 text-slate-400 shrink-0 hidden xs:block" />
            <select
              id="navbar-project-select"
              value={selectedProject?.id || ""}
              onChange={(e) => {
                const p = projects.find((item) => item.id === e.target.value);
                if (p) onSelectProject(p);
              }}
              className="text-xs font-semibold bg-slate-50 border border-brand-border rounded-lg px-2 py-1 text-brand-text hover:border-slate-300 focus:outline-none focus:ring-1 focus:ring-brand-primary cursor-pointer transition-colors max-w-[130px] sm:max-w-[200px] md:max-w-none truncate"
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
      <div className="flex-1 max-w-lg mx-3 sm:mx-6 hidden sm:block">
        <button
          type="button"
          onClick={onOpenCommandPalette}
          title="Search authorization routes, findings, releases and actions (Ctrl + K)"
          className="w-full flex items-center justify-between px-3.5 py-2 text-xs bg-slate-50 hover:bg-slate-100/90 border border-slate-200 hover:border-brand-primary/50 rounded-xl text-slate-500 hover:text-slate-800 transition-all shadow-xs group cursor-pointer focus:outline-none focus:ring-2 focus:ring-brand-primary/20"
        >
          <div className="flex items-center gap-2.5 min-w-0">
            <Search className="w-4 h-4 text-slate-400 group-hover:text-brand-primary transition-colors shrink-0" />
            <span className="truncate font-medium text-slate-500 group-hover:text-slate-700">
              Search routes, releases, findings, CVEs...
            </span>
          </div>
          <div className="flex items-center gap-1 shrink-0 ml-2">
            <kbd className="text-[10px] font-mono font-bold text-slate-500 bg-white border border-slate-200 px-1.5 py-0.5 rounded shadow-2xs group-hover:border-brand-primary/30">
              Ctrl + K
            </kbd>
          </div>
        </button>
      </div>

      {/* Right: Engine Status & Actions */}
      <div className="flex items-center gap-1.5 sm:gap-2.5 shrink-0">
        {/* Core Engine Pill (Desktop only) */}
        <div className="hidden xl:flex items-center gap-2 text-[11px] font-medium text-slate-600 bg-slate-50 border border-brand-border px-2.5 py-1 rounded-lg">
          <StatusIndicator status="healthy" size="sm" />
          <span className="font-mono">127.0.0.1:5000</span>
        </div>

        {/* Mobile Search Button (< md) */}
        <button
          type="button"
          onClick={onOpenCommandPalette}
          aria-label="Search"
          className="p-1.5 sm:p-2 rounded-lg border border-brand-border text-slate-500 hover:text-brand-text hover:bg-slate-50 md:hidden cursor-pointer"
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
            className="p-1.5 sm:p-2 rounded-lg border border-brand-border text-slate-500 hover:text-brand-text hover:bg-slate-50 transition-colors cursor-pointer"
          >
            <Activity className="w-4 h-4" />
          </button>
        )}

        {/* Notifications Popover */}
        <NotificationsPopover onNavigateTab={onNavigateTab} />

        {/* Run Analysis Action Button */}
        <Button
          size="sm"
          variant="primary"
          icon={Play}
          onClick={onRunAnalysisClick}
          className="shadow-xs shrink-0"
        >
          <span className="hidden sm:inline">Run Analysis</span>
          <span className="sm:hidden text-xs">Run</span>
        </Button>

        {/* User Profile Capsule & Logout */}
        {currentUser && (
          <div className="flex items-center gap-1.5 sm:gap-2 pl-1.5 sm:pl-2 border-l border-slate-200">
            <div className="hidden 2xl:flex flex-col items-end text-right">
              <span className="text-xs font-semibold text-slate-900 leading-tight">
                {currentUser.full_name || (currentUser.email ? currentUser.email.split("@")[0] : "User")}
              </span>
              <span className="text-[10px] font-mono text-indigo-600 font-bold leading-tight">
                {currentUser.role || "MEMBER"}
              </span>
            </div>
            <div
              className="w-7 h-7 sm:w-8 sm:h-8 rounded-full bg-slate-100 border border-slate-200 flex items-center justify-center text-slate-700 font-bold text-xs shrink-0"
              title={`${currentUser.email || "user@authlineage.org"} (${currentUser.role || "MEMBER"})`}
            >
              {((currentUser.full_name || currentUser.email || "U")[0] || "U").toUpperCase()}
            </div>
            {onLogout && (
              <button
                type="button"
                onClick={onLogout}
                title="Sign out of AuthLineage"
                className="p-1 sm:p-1.5 rounded-lg text-slate-400 hover:text-red-600 hover:bg-red-50 transition-colors cursor-pointer"
              >
                <LogOut className="w-3.5 h-3.5 sm:w-4 sm:h-4" />
              </button>
            )}
          </div>
        )}
      </div>
    </header>
  );
};
