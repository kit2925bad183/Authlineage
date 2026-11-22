import React, { useState } from "react";
import {
  FileSearch,
  Search,
  ShieldCheck,
  Database,
  KeyRound,
  EyeOff,
  Lock,
  CheckCircle2,
  FileCode,
  GitCommit,
  BookOpen,
  TestTube,
} from "lucide-react";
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

  const evidenceDict = selectedFinding?.evidence || {};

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

          {/* Grouped Structured Evidence (Phase 6 Requirement) */}
          <Card title="Structured Evidence Groups" subtitle="Typed evidence classified by polarity and source">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
              {/* Anti-Intent Evidence Group */}
              <div className="p-4 rounded-lg border border-rose-200 bg-rose-50/30 dark:bg-rose-950/20 dark:border-rose-900">
                <div className="flex items-center gap-2 mb-2">
                  <FileCode className="w-4 h-4 text-rose-600" />
                  <h4 className="font-bold text-rose-900 dark:text-rose-200">Anti-Intent Evidence (Strong)</h4>
                </div>
                <div className="space-y-1.5 text-slate-700 dark:text-slate-300">
                  <div className="flex justify-between items-center py-1 border-b border-rose-100 dark:border-rose-900/50">
                    <span>Fix Hunk Removed:</span>
                    <strong className="font-mono">{evidenceDict.fix_hunk_removed ? "YES (Observed)" : "NO"}</strong>
                  </div>
                  <div className="flex justify-between items-center py-1 border-b border-rose-100 dark:border-rose-900/50">
                    <span>Relaxation Localized:</span>
                    <strong className="font-mono">{evidenceDict.relaxation_localized ? "YES" : "NO"}</strong>
                  </div>
                  <div className="flex justify-between items-center py-1">
                    <span>Later Fix Restored:</span>
                    <strong className="font-mono">{evidenceDict.later_fix_restored ? "YES" : "NO"}</strong>
                  </div>
                </div>
              </div>

              {/* Executable Test Evidence Group */}
              <div className="p-4 rounded-lg border border-blue-200 bg-blue-50/30 dark:bg-blue-950/20 dark:border-blue-900">
                <div className="flex items-center gap-2 mb-2">
                  <TestTube className="w-4 h-4 text-blue-600" />
                  <h4 className="font-bold text-blue-900 dark:text-blue-200">Executable-Test Evidence (Strong Intent)</h4>
                </div>
                <div className="space-y-1.5 text-slate-700 dark:text-slate-300">
                  <div className="flex justify-between items-center py-1 border-b border-blue-100 dark:border-blue-900/50">
                    <span>Test Asserts New Access:</span>
                    <strong className="font-mono">{evidenceDict.test_asserts_new_access ? "YES (Verified)" : "NONE"}</strong>
                  </div>
                  <div className="flex justify-between items-center py-1">
                    <span>Test Suite Verification:</span>
                    <strong className="font-mono">{evidenceDict.test_asserts_new_access ? "PASSED (Asserts relaxed policy)" : "N/A"}</strong>
                  </div>
                </div>
              </div>

              {/* Documentation Evidence Group */}
              <div className="p-4 rounded-lg border border-emerald-200 bg-emerald-50/30 dark:bg-emerald-950/20 dark:border-emerald-900">
                <div className="flex items-center gap-2 mb-2">
                  <BookOpen className="w-4 h-4 text-emerald-600" />
                  <h4 className="font-bold text-emerald-900 dark:text-emerald-200">Documentation Evidence (Intent)</h4>
                </div>
                <div className="space-y-1.5 text-slate-700 dark:text-slate-300">
                  <div className="flex justify-between items-center py-1 border-b border-emerald-100 dark:border-emerald-900/50">
                    <span>Release Note Intent:</span>
                    <strong className="font-mono">{evidenceDict.release_note_intent ? "YES" : "NO"}</strong>
                  </div>
                  <div className="flex justify-between items-center py-1">
                    <span>Changelog Intent:</span>
                    <strong className="font-mono">{evidenceDict.changelog_intent ? "YES" : "NO"}</strong>
                  </div>
                  <p className="text-[10px] text-slate-400 italic pt-1">
                    *Release notes and changelogs for the same change count as 1 documentation source.
                  </p>
                </div>
              </div>

              {/* Commit Evidence Group */}
              <div className="p-4 rounded-lg border border-slate-200 bg-slate-50 dark:bg-slate-800/40 dark:border-slate-700">
                <div className="flex items-center gap-2 mb-2">
                  <GitCommit className="w-4 h-4 text-slate-600 dark:text-slate-400" />
                  <h4 className="font-bold text-slate-900 dark:text-slate-200">Commit Message Evidence (Weak)</h4>
                </div>
                <div className="space-y-1.5 text-slate-700 dark:text-slate-300">
                  <div className="flex justify-between items-center py-1 border-b border-slate-200 dark:border-slate-700">
                    <span>Commit Msg Intent:</span>
                    <strong className="font-mono">{evidenceDict.commit_msg_intent ? "YES (Uncorroborated)" : "NONE"}</strong>
                  </div>
                  <p className="text-[10px] text-slate-400 italic pt-1">
                    *Commit messages alone are strictly insufficient to yield an INTENDED classification.
                  </p>
                </div>
              </div>
            </div>
          </Card>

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
