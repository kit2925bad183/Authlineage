import React from "react";
import { Search, Play, ShieldAlert, Database, Server } from "lucide-react";
import { Project } from "../types";
import { Button } from "./Button";

interface NavbarProps {
  projects: Project[];
  selectedProject: Project | null;
  onSelectProject: (proj: Project) => void;
  onRunAnalysisClick: () => void;
  currentTabName: string;
}

export const Navbar: React.FC<NavbarProps> = ({
  projects,
  selectedProject,
  onSelectProject,
  onRunAnalysisClick,
  currentTabName,
}) => {
  return (
    <header className="h-16 bg-white border-b border-slate-200 px-6 flex items-center justify-between sticky top-0 z-20 dark:bg-slate-900 dark:border-slate-800">
      {/* Left: Active Section & Project Selector */}
      <div className="flex items-center gap-4">
        <div>
          <span className="text-xs uppercase font-mono font-bold tracking-wider text-slate-400">WORKSPACE</span>
          <h2 className="text-sm font-bold text-navy-900 dark:text-white capitalize">{currentTabName}</h2>
        </div>

        <div className="h-6 w-px bg-slate-200 dark:bg-slate-800 mx-1" />

        {/* Project Selector Dropdown */}
        <div className="flex items-center gap-2">
          <label htmlFor="project-select" className="text-xs font-medium text-slate-500">
            Target:
          </label>
          <select
            id="project-select"
            value={selectedProject?.id || ""}
            onChange={(e) => {
              const p = projects.find((item) => item.id === e.target.value);
              if (p) onSelectProject(p);
            }}
            className="text-xs font-semibold bg-slate-50 border border-slate-300 rounded-lg px-2.5 py-1.5 text-navy-900 focus:ring-2 focus:ring-navy-600 focus:outline-none dark:bg-slate-800 dark:border-slate-700 dark:text-slate-100 cursor-pointer"
          >
            {projects.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name} ({p.framework})
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Right Actions & Health Indicators */}
      <div className="flex items-center gap-4">
        {/* Status Pills */}
        <div className="hidden md:flex items-center gap-3">
          <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-slate-100 border border-slate-200 text-[11px] font-mono text-slate-600 dark:bg-slate-800 dark:border-slate-700 dark:text-slate-300">
            <Server className="w-3.5 h-3.5 text-sky-600 dark:text-sky-400" />
            <span>Flask API: 127.0.0.1:5000</span>
          </div>
          <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-slate-100 border border-slate-200 text-[11px] font-mono text-slate-600 dark:bg-slate-800 dark:border-slate-700 dark:text-slate-300">
            <Database className="w-3.5 h-3.5 text-emerald-600 dark:text-emerald-400" />
            <span>SQLite WAL</span>
          </div>
        </div>

        {/* Quick Action Button */}
        <Button
          size="sm"
          variant="primary"
          icon={<Play className="w-3.5 h-3.5 text-sky-300 fill-current" />}
          onClick={onRunAnalysisClick}
        >
          Run Analysis
        </Button>
      </div>
    </header>
  );
};

