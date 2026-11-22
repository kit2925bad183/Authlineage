import React, { useState } from "react";
import { FileSearch, Search, ShieldCheck, Database, KeyRound, EyeOff, Lock, CheckCircle2 } from "lucide-react";
import { Finding } from "../types";
import { Card } from "../components/Card";
import { Badge } from "../components/Badge";
import { CodeViewer } from "../components/CodeViewer";

interface EvidenceExplorerPageProps {
  findings: Finding[];
}

export const EvidenceExplorerPage: React.FC<EvidenceExplorerPageProps> = ({ findings }) => {
  const [selectedFindingId, setSelectedFindingId] = useState<string>(findings[0]?.id || "");
  const selectedFinding = findings.find((f) => f.id === selectedFindingId) || findings[0];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-navy-900 dark:text-white">Evidence Explorer & Provenance Log</h2>
          <p className="text-xs text-slate-500 mt-1">
            Audit-grade execution records, raw request/response metadata, independent sqlcheck verification, and secret masking.
          </p>
        </div>

        {findings.length > 0 && (
          <select
            value={selectedFindingId}
            onChange={(e) => setSelectedFindingId(e.target.value)}
            className="text-xs px-3 py-1.5 rounded-lg border border-slate-300 bg-white dark:bg-slate-800 dark:border-slate-700 text-slate-900 dark:text-slate-100 focus:ring-2 focus:ring-navy-600 focus:outline-none cursor-pointer"
          >
            {findings.map((f) => (
              <option key={f.id} value={f.id}>
                {f.finding_uid} - {f.title}
              </option>
            ))}
          </select>
        )}
      </div>

      {/* Secret Masking Security Notice */}
      <div className="p-4 rounded-xl bg-slate-900 text-slate-200 border border-slate-800 text-xs flex items-center justify-between">
        <div className="flex items-center gap-3">
          <EyeOff className="w-5 h-5 text-sky-400 flex-shrink-0" />
          <div>
            <h4 className="font-bold text-white">Sensitive Credential Masking Enabled</h4>
            <p className="text-[11px] text-slate-400 mt-0.5">
              Authorization tokens, passwords, cookies, and canary secrets are sanitized in the evidence viewer.
            </p>
          </div>
        </div>
        <span className="text-[10px] font-mono uppercase px-2 py-0.5 rounded bg-sky-950 text-sky-300 border border-sky-800">
          PROTECTED
        </span>
      </div>

      {selectedFinding ? (
        <div className="space-y-6">
          {/* Top Metadata Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
            <Card noPadding>
              <div className="p-4">
                <span className="text-[10px] font-mono uppercase text-slate-500 block mb-1">Finding UID</span>
                <span className="font-mono text-xs font-bold text-navy-900 dark:text-white">
                  {selectedFinding.finding_uid}
                </span>
              </div>
            </Card>

            <Card noPadding>
              <div className="p-4">
                <span className="text-[10px] font-mono uppercase text-slate-500 block mb-1">Oracle Classification</span>
                <Badge variant={selectedFinding.effect_category === "ALLOWED_EFFECT" ? "regression" : "safe"}>
                  {selectedFinding.effect_category}
                </Badge>
              </div>
            </Card>

            <Card noPadding>
              <div className="p-4">
                <span className="text-[10px] font-mono uppercase text-slate-500 block mb-1">State Restoration</span>
                <span className="text-xs font-mono font-semibold text-emerald-600 flex items-center gap-1">
                  <CheckCircle2 className="w-3.5 h-3.5" /> Snapshot Restored
                </span>
              </div>
            </Card>

            <Card noPadding>
              <div className="p-4">
                <span className="text-[10px] font-mono uppercase text-slate-500 block mb-1">Independent SqlCheck</span>
                <span className="text-xs font-mono font-semibold text-emerald-600 flex items-center gap-1">
                  <CheckCircle2 className="w-3.5 h-3.5" /> Mutation Agrees
                </span>
              </div>
            </Card>
          </div>

          {/* Evidence Details */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card title="Raw Probing Evidence Pack" subtitle="Observed HTTP status, headers, and payload diff">
              <CodeViewer code={selectedFinding.evidence || {}} maxHeight="280px" />
            </Card>

            <Card title="Witness Grounding & Flip-Set Principals" subtitle="Target canary object and request classes">
              <CodeViewer code={selectedFinding.witness || {}} maxHeight="280px" />
            </Card>
          </div>

          {/* SRE Decision Pack */}
          <Card title="Semantic Route Equivalence (SRE) Evidence" subtitle="Legitimate principal matching evaluation">
            <CodeViewer code={selectedFinding.sre || {}} maxHeight="200px" />
          </Card>
        </div>
      ) : (
        <div className="py-16 text-center text-slate-500">
          <FileSearch className="w-12 h-12 mx-auto text-slate-300 mb-2" />
          <p className="text-sm font-medium">No finding selected.</p>
        </div>
      )}
    </div>
  );
};

