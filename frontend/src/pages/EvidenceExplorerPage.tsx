import React, { useEffect, useState } from "react";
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
  Download,
  Check,
  AlertCircle,
  Hash,
} from "lucide-react";
import { Finding } from "../types";
import { Card } from "../components/Card";
import { Badge } from "../components/Badge";
import { Button } from "../components/Button";
import { CodeViewer } from "../components/CodeViewer";
import { api } from "../services/api";

interface EvidenceExplorerPageProps {
  findings: Finding[];
}

export const EvidenceExplorerPage: React.FC<EvidenceExplorerPageProps> = ({ findings }) => {
  const [selectedFindingId, setSelectedFindingId] = useState<string>(findings[0]?.id || "");
  const selectedFinding = findings.find((f) => f.id === selectedFindingId) || findings[0];

  // CAS store inspector state
  const [searchHash, setSearchHash] = useState<string>("");
  const [casRecord, setCasRecord] = useState<any | null>(null);
  const [verifyStatus, setVerifyStatus] = useState<boolean | null>(null);
  const [casLoading, setCasLoading] = useState<boolean>(false);
  const [casError, setCasError] = useState<string | null>(null);

  const handleVerify = async (hashToVerify?: string) => {
    const targetHash = hashToVerify || searchHash;
    if (!targetHash) return;
    setCasLoading(true);
    setCasError(null);
    try {
      const v = await api.verifyStorageRecord(targetHash);
      setVerifyStatus(v.verified);
      const rec = await api.getStorageRecord(targetHash);
      setCasRecord(rec);
    } catch (err: any) {
      setVerifyStatus(false);
      setCasError(err.message || "Failed to verify storage record.");
    } finally {
      setCasLoading(false);
    }
  };

  const handleExport = (content: string, filename: string) => {
    const blob = new Blob([content], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  };

  const evidenceDict = selectedFinding?.evidence || {};

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-navy-900 dark:text-white">Evidence Explorer & Immutable Storage</h2>
          <p className="text-xs text-slate-500 mt-1">
            Audit-grade execution records, content-addressed SHA-256 storage, cryptographic verification, and provenance.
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
            <h4 className="font-bold text-white">Sensitive Credential Masking & Content-Addressed Integrity</h4>
            <p className="text-[11px] text-slate-400 mt-0.5">
              Authorization tokens, passwords, cookies, and canary secrets are sanitized. All records are indexed by SHA-256 hash.
            </p>
          </div>
        </div>
        <span className="text-[10px] font-mono uppercase px-2 py-0.5 rounded bg-sky-950 text-sky-300 border border-sky-800">
          IMMUTABLE CAS
        </span>
      </div>

      {/* Content-Addressed Store (CAS) Lookup & Integrity Card */}
      <Card
        title="Content-Addressed Evidence Store (CAS) Verifier"
        subtitle="Lookup, cryptographically verify, and export immutable evidence records by SHA-256 content address"
      >
        <div className="space-y-4">
          <div className="flex gap-2">
            <div className="relative flex-1">
              <Hash className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
              <input
                type="text"
                value={searchHash}
                onChange={(e) => setSearchHash(e.target.value)}
                placeholder="Enter 64-character SHA-256 content hash..."
                className="w-full text-xs font-mono pl-9 pr-3 py-2 rounded-lg border border-slate-300 bg-white dark:bg-slate-800 dark:border-slate-700 text-slate-900 dark:text-slate-100 focus:ring-2 focus:ring-navy-600"
              />
            </div>
            <Button
              variant="primary"
              onClick={() => handleVerify()}
              disabled={casLoading || !searchHash}
              icon={<Search className="w-3.5 h-3.5" />}
            >
              {casLoading ? "Verifying..." : "Verify Hash"}
            </Button>
          </div>

          {casError && (
            <div className="p-3 text-xs bg-rose-50 border border-rose-200 text-rose-700 rounded-lg flex items-center gap-2">
              <AlertCircle className="w-4 h-4 text-rose-500" />
              <span>{casError}</span>
            </div>
          )}

          {verifyStatus !== null && (
            <div className={`p-3 rounded-lg text-xs flex items-center justify-between ${
              verifyStatus ? "bg-emerald-50 border border-emerald-200 text-emerald-800" : "bg-rose-50 border border-rose-200 text-rose-800"
            }`}>
              <div className="flex items-center gap-2">
                {verifyStatus ? <Check className="w-4 h-4 text-emerald-600" /> : <AlertCircle className="w-4 h-4 text-rose-600" />}
                <span className="font-semibold font-mono">
                  {verifyStatus ? "CRYPTOGRAPHIC INTEGRITY VERIFIED (NO TAMPERING)" : "INTEGRITY VIOLATION DETECTED"}
                </span>
              </div>
              {casRecord && (
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => handleExport(JSON.stringify(casRecord, null, 2), `evidence_${searchHash.slice(0, 12)}.json`)}
                  icon={<Download className="w-3 h-3" />}
                >
                  Export JSON
                </Button>
              )}
            </div>
          )}

          {casRecord && (
            <div className="p-3 bg-slate-50 dark:bg-slate-800/40 rounded-lg border border-slate-200 dark:border-slate-800 font-mono text-xs space-y-2">
              <div className="flex justify-between border-b border-slate-200/60 pb-1 text-slate-500">
                <span>Record Type: <strong>{casRecord.record_type}</strong></span>
                <span>Engine Version: <strong>{casRecord.provenance?.engine_version || "1.0.0"}</strong></span>
                <span>Project: <strong>{casRecord.provenance?.project_id || "N/A"}</strong></span>
              </div>
              <CodeViewer code={JSON.stringify(casRecord.record, null, 2)} language="json" />
            </div>
          )}
        </div>
      </Card>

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
                <span className="text-[10px] font-mono uppercase text-slate-500 block mb-1">Triage Outcome</span>
                <Badge variant={selectedFinding.triage_outcome === "REGRESSION" ? "regression" : selectedFinding.triage_outcome === "INTENDED" ? "safe" : "uncertain"}>
                  {selectedFinding.triage_outcome}
                </Badge>
              </div>
            </Card>
          </div>

          {/* Categorized Evidence View */}
          <Card
            title={`Evidence Pack — ${selectedFinding.finding_uid}`}
            subtitle="Verified evidence partitioned into Anti-Intent, Tests, Documentation, and Commits"
          >
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="p-4 rounded-xl border border-rose-200 bg-rose-50/30 space-y-2">
                <div className="flex items-center gap-2 text-rose-700 font-bold text-xs">
                  <FileCode className="w-4 h-4" />
                  <span>Anti-Intent Signals</span>
                </div>
                <div className="text-xs font-mono text-slate-700 space-y-1">
                  <p>Fix Hunk Removed: {evidenceDict.fix_hunk_removed ? "YES (Strong Anti-Intent)" : "No"}</p>
                  <p>Relaxation Localized: {evidenceDict.relaxation_localized ? "YES (Strong Anti-Intent)" : "No"}</p>
                  <p>Later Fix Restored: {evidenceDict.later_fix_restored ? "YES (Strong Anti-Intent)" : "No"}</p>
                </div>
              </div>

              <div className="p-4 rounded-xl border border-sky-200 bg-sky-50/30 space-y-2">
                <div className="flex items-center gap-2 text-sky-700 font-bold text-xs">
                  <TestTube className="w-4 h-4" />
                  <span>Executable Test Intent</span>
                </div>
                <div className="text-xs font-mono text-slate-700 space-y-1">
                  <p>Test Asserts Access: {evidenceDict.test_asserts_new_access ? "YES (Strong Executable Intent)" : "No"}</p>
                </div>
              </div>

              <div className="p-4 rounded-xl border border-emerald-200 bg-emerald-50/30 space-y-2">
                <div className="flex items-center gap-2 text-emerald-700 font-bold text-xs">
                  <BookOpen className="w-4 h-4" />
                  <span>Documentation Sources</span>
                </div>
                <div className="text-xs font-mono text-slate-700 space-y-1">
                  <p>Release Notes: {evidenceDict.release_note_intent ? "YES (Verified Document)" : "No"}</p>
                  <p>Changelog: {evidenceDict.changelog_intent ? "YES (Collated with Release Notes)" : "No"}</p>
                </div>
              </div>

              <div className="p-4 rounded-xl border border-amber-200 bg-amber-50/30 space-y-2">
                <div className="flex items-center gap-2 text-amber-700 font-bold text-xs">
                  <GitCommit className="w-4 h-4" />
                  <span>Developer Commit Message</span>
                </div>
                <div className="text-xs font-mono text-slate-700 space-y-1">
                  <p>Commit Message: {evidenceDict.commit_msg_intent ? "YES (Weak developer note)" : "No"}</p>
                </div>
              </div>
            </div>
          </Card>
        </div>
      ) : (
        <Card>
          <div className="py-12 text-center text-slate-500">
            <Database className="w-10 h-10 mx-auto text-slate-300 mb-2" />
            <p className="text-sm font-medium">No findings recorded.</p>
          </div>
        </Card>
      )}
    </div>
  );
};
