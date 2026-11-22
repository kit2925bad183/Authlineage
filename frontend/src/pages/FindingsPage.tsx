import React, { useState } from "react";
import {
  ShieldAlert,
  Search,
  Filter,
  Copy,
  Check,
  ExternalLink,
  ChevronRight,
  Terminal,
  FileCheck2,
  AlertTriangle,
  Flame,
  ArrowRight,
} from "lucide-react";
import { Finding } from "../types";
import { Card } from "../components/Card";
import { Badge } from "../components/Badge";
import { Button } from "../components/Button";
import { Modal } from "../components/Modal";
import { CodeViewer } from "../components/CodeViewer";

interface FindingsPageProps {
  findings: Finding[];
  selectedFinding: Finding | null;
  onSelectFinding: (f: Finding | null) => void;
}

export const FindingsPage: React.FC<FindingsPageProps> = ({ findings, selectedFinding, onSelectFinding }) => {
  const [searchTerm, setSearchTerm] = useState("");
  const [severityFilter, setSeverityFilter] = useState("");
  const [copied, setCopied] = useState(false);

  const filteredFindings = findings.filter((f) => {
    const matchesSearch =
      f.finding_uid.toLowerCase().includes(searchTerm.toLowerCase()) ||
      f.title.toLowerCase().includes(searchTerm.toLowerCase()) ||
      f.original_route.toLowerCase().includes(searchTerm.toLowerCase()) ||
      (f.regressed_route && f.regressed_route.toLowerCase().includes(searchTerm.toLowerCase()));
    const matchesSeverity = severityFilter === "" || f.severity === severityFilter;
    return matchesSearch && matchesSeverity;
  });

  const handleCopyRepro = (steps: string) => {
    navigator.clipboard.writeText(steps);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-navy-900 dark:text-white">Security Regression Findings</h2>
          <p className="text-xs text-slate-500 mt-1">
            Confirmed broken access control regressions, canary leaks, and unauthorized state mutation alerts.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <span className="text-xs font-mono px-3 py-1.5 rounded-lg bg-rose-50 text-rose-700 border border-rose-200 dark:bg-rose-950 dark:text-rose-300 dark:border-rose-900 font-semibold">
            {findings.length} Findings Total
          </span>
        </div>
      </div>

      {/* Filter and Search */}
      <Card noPadding>
        <div className="p-4 border-b border-slate-100 dark:border-slate-800 flex flex-wrap items-center justify-between gap-4">
          <div className="relative flex-1 min-w-[240px] max-w-md">
            <Search className="w-4 h-4 absolute left-3 top-2.5 text-slate-400" />
            <input
              type="text"
              placeholder="Search finding ID, title, or route..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-full text-xs pl-9 pr-3 py-2 rounded-lg border border-slate-200 bg-slate-50 dark:bg-slate-800 dark:border-slate-700 text-slate-900 dark:text-slate-100 focus:ring-2 focus:ring-navy-600 focus:outline-none"
            />
          </div>

          <div className="flex items-center gap-2">
            <span className="text-xs text-slate-500 font-medium">Severity:</span>
            <select
              value={severityFilter}
              onChange={(e) => setSeverityFilter(e.target.value)}
              className="text-xs px-2.5 py-1.5 rounded-lg border border-slate-200 bg-white dark:bg-slate-800 dark:border-slate-700 text-slate-700 dark:text-slate-200 focus:ring-2 focus:ring-navy-600 focus:outline-none cursor-pointer"
            >
              <option value="">All Severities</option>
              <option value="CRITICAL">CRITICAL</option>
              <option value="HIGH">HIGH</option>
              <option value="MEDIUM">MEDIUM</option>
              <option value="LOW">LOW</option>
            </select>
          </div>
        </div>

        {/* Findings List */}
        <div className="divide-y divide-slate-100 dark:divide-slate-800">
          {filteredFindings.length > 0 ? (
            filteredFindings.map((f) => (
              <div
                key={f.id}
                onClick={() => onSelectFinding(f)}
                className="p-4 hover:bg-slate-50/80 transition-all cursor-pointer flex flex-col md:flex-row md:items-center justify-between gap-4 dark:hover:bg-slate-800/40"
              >
                <div className="space-y-1.5 flex-1">
                  <div className="flex items-center gap-2">
                    <Badge variant={f.severity === "CRITICAL" ? "regression" : "uncertain"}>
                      {f.severity}
                    </Badge>
                    <span className="font-mono text-xs font-bold text-navy-900 dark:text-white">
                      {f.finding_uid}
                    </span>
                    <span className="text-xs font-mono text-slate-400">[{f.category}]</span>
                  </div>

                  <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100">{f.title}</h3>

                  <div className="flex flex-wrap items-center gap-4 text-xs font-mono text-slate-500">
                    <div>
                      Original Route: <span className="text-slate-800 dark:text-slate-200">{f.original_route}</span>
                    </div>
                    {f.regressed_route && (
                      <div className="flex items-center gap-1 text-rose-600 font-semibold">
                        <ArrowRight className="w-3 h-3" />
                        <span>{f.regressed_route}</span>
                      </div>
                    )}
                  </div>
                </div>

                <div className="flex md:flex-col items-center md:items-end justify-between gap-2">
                  <Badge
                    variant={
                      f.triage_outcome === "REGRESSION"
                        ? "regression"
                        : f.triage_outcome === "INTENDED"
                        ? "intended"
                        : "uncertain"
                    }
                  >
                    {f.triage_outcome}
                  </Badge>
                  <span className="text-[11px] font-mono text-slate-400">
                    {new Date(f.created_at).toLocaleDateString()}
                  </span>
                </div>
              </div>
            ))
          ) : (
            <div className="py-12 text-center text-slate-500">
              <ShieldAlert className="w-10 h-10 mx-auto text-slate-300 dark:text-slate-700 mb-2" />
              <p className="text-sm font-medium">No matching findings found.</p>
            </div>
          )}
        </div>
      </Card>

      {/* Finding Detail Modal */}
      {selectedFinding && (
        <Modal
          isOpen={true}
          onClose={() => onSelectFinding(null)}
          title={`${selectedFinding.finding_uid}: ${selectedFinding.title}`}
          subtitle={`Severity: ${selectedFinding.severity} | Category: ${selectedFinding.category}`}
          maxWidth="max-w-4xl"
        >
          <div className="space-y-6">
            {/* Top Overview Pills */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 dark:bg-slate-800/40 dark:border-slate-800">
                <span className="text-[10px] font-mono uppercase text-slate-500 block">Triage Outcome</span>
                <Badge
                  variant={
                    selectedFinding.triage_outcome === "REGRESSION"
                      ? "regression"
                      : selectedFinding.triage_outcome === "INTENDED"
                      ? "intended"
                      : "uncertain"
                  }
                >
                  {selectedFinding.triage_outcome}
                </Badge>
              </div>

              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 dark:bg-slate-800/40 dark:border-slate-800">
                <span className="text-[10px] font-mono uppercase text-slate-500 block">Oracle Effect</span>
                <span className="text-xs font-mono font-bold text-rose-600 block mt-0.5">
                  {selectedFinding.effect_category}
                </span>
              </div>

              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 dark:bg-slate-800/40 dark:border-slate-800">
                <span className="text-[10px] font-mono uppercase text-slate-500 block">Original Route</span>
                <span className="text-xs font-mono font-semibold text-slate-800 dark:text-slate-200 truncate block mt-0.5">
                  {selectedFinding.original_route}
                </span>
              </div>

              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 dark:bg-slate-800/40 dark:border-slate-800">
                <span className="text-[10px] font-mono uppercase text-slate-500 block">Candidate Route</span>
                <span className="text-xs font-mono font-semibold text-rose-600 truncate block mt-0.5">
                  {selectedFinding.regressed_route || "Same as original"}
                </span>
              </div>
            </div>

            {/* Reproduction Steps */}
            <div>
              <div className="flex items-center justify-between mb-2">
                <h4 className="text-xs font-bold text-navy-900 dark:text-white uppercase tracking-wider font-mono">
                  Reproduction Instructions (Deterministic)
                </h4>
                <button
                  onClick={() => handleCopyRepro(selectedFinding.reproduction_steps || "")}
                  className="flex items-center gap-1 text-xs text-slate-500 hover:text-navy-900 cursor-pointer dark:hover:text-white"
                >
                  {copied ? <Check className="w-3.5 h-3.5 text-emerald-500" /> : <Copy className="w-3.5 h-3.5" />}
                  <span>{copied ? "Copied" : "Copy Steps"}</span>
                </button>
              </div>
              <div className="p-4 rounded-lg bg-slate-900 text-slate-100 font-mono text-xs overflow-x-auto leading-relaxed border border-slate-800">
                <pre>{selectedFinding.reproduction_steps || "N/A"}</pre>
              </div>
            </div>

            {/* Remediation Advice */}
            <div className="p-4 rounded-lg bg-emerald-50/60 border border-emerald-200 dark:bg-emerald-950/30 dark:border-emerald-800">
              <h4 className="text-xs font-bold text-emerald-900 dark:text-emerald-300 uppercase tracking-wider font-mono mb-1">
                Remediation Guidance
              </h4>
              <p className="text-xs text-emerald-950 dark:text-emerald-200 leading-relaxed">
                {selectedFinding.remediation || "Re-apply authorization check to matched endpoint."}
              </p>
            </div>

            {/* Structured Evidence & Witness Metadata */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <h4 className="text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1.5">
                  Evidence Pack (Canary Disclosure & State Diff):
                </h4>
                <CodeViewer code={selectedFinding.evidence || {}} maxHeight="200px" />
              </div>
              <div>
                <h4 className="text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1.5">
                  Witness & SRE Mapping Metadata:
                </h4>
                <CodeViewer code={{ witness: selectedFinding.witness, sre: selectedFinding.sre }} maxHeight="200px" />
              </div>
            </div>
          </div>
        </Modal>
      )}
    </div>
  );
};

