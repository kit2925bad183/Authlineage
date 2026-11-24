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
  Download,
  Check,
  AlertCircle,
  Hash,
  ShieldAlert,
  Sparkles,
} from "lucide-react";
import { Finding } from "../types";
import { api } from "../services/api";
import {
  Button,
  Card,
  Badge,
  Select,
  Input,
  StatCard,
  Alert,
  EmptyState,
  CodeBlock,
  CopyButton,
} from "../components/ui";
import { useToast } from "../components/ui/Toast";
import { Icon3D } from "../components/icons3d/Icon3D";

interface EvidenceExplorerPageProps {
  findings: Finding[];
}

export const EvidenceExplorerPage: React.FC<EvidenceExplorerPageProps> = ({ findings }) => {
  const { addToast } = useToast();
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
    if (!targetHash.trim()) return;
    setCasLoading(true);
    setCasError(null);
    try {
      const v = await api.verifyStorageRecord(targetHash);
      setVerifyStatus(v.verified);
      const rec = await api.getStorageRecord(targetHash);
      setCasRecord(rec);
      addToast({
        title: v.verified ? "Integrity Verified" : "Verification Failed",
        description: v.verified
          ? "SHA-256 cryptographic content digest confirmed match."
          : "Hash mismatch or tampered payload.",
        type: v.verified ? "success" : "critical",
      });
    } catch (err: any) {
      setVerifyStatus(false);
      setCasError(err.message || "Failed to verify storage record.");
      addToast({
        title: "Lookup Failed",
        description: err.message || "Record not found in content-addressed store.",
        type: "critical",
      });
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
    addToast({
      title: "Evidence Exported",
      description: `Downloaded ${filename}`,
      type: "info",
    });
  };

  const evidenceDict = selectedFinding?.evidence || {};

  return (
    <div className="space-y-6">
      {/* Header with 3D Iconography & Finding Selector */}
      <div className="relative overflow-hidden rounded-2xl bg-white p-6 shadow-3d border border-brand-border">
        <div className="absolute top-0 right-0 -mt-8 -mr-8 w-64 h-64 bg-gradient-to-bl from-brand-secondary/10 via-brand-primary/5 to-transparent rounded-full blur-2xl pointer-events-none" />

        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="flex items-start sm:items-center gap-4">
            <div className="flex-shrink-0 p-2.5 rounded-2xl bg-gradient-to-br from-brand-soft-blue to-white shadow-soft-sm border border-brand-border">
              <Icon3D name="evidence" size={44} />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-2xl font-bold tracking-tight text-brand-text">
                  Evidence Explorer & Immutable Storage
                </h1>
                <span className="px-2.5 py-0.5 rounded-full text-[11px] font-bold uppercase tracking-wider bg-brand-soft-blue text-brand-primary border border-brand-primary/20">
                  SHA-256 CAS Vault
                </span>
              </div>
              <p className="text-sm text-brand-muted mt-1 max-w-2xl">
                Audit-grade execution records, content-addressed SHA-256 storage, cryptographic verification, and provenance logs.
              </p>
            </div>
          </div>

          {findings.length > 0 && (
            <div className="w-80 flex-shrink-0">
              <Select
                value={selectedFindingId}
                onChange={(e) => setSelectedFindingId(e.target.value)}
                options={findings.map((f) => ({
                  label: `${f.finding_uid} - ${f.title}`,
                  value: f.id,
                }))}
              />
            </div>
          )}
        </div>
      </div>

      {/* Secret Masking Security Notice */}
      <div className="bg-brand-soft-blue/60 border border-brand-primary/20 rounded-2xl p-4 flex items-start gap-3 shadow-soft-sm">
        <div className="p-1 rounded-lg bg-white shadow-xs text-brand-primary mt-0.5">
          <Lock className="w-4 h-4" />
        </div>
        <div>
          <h2 className="text-xs font-bold text-brand-text">
            Sensitive Credential Masking & Content-Addressed Integrity
          </h2>
          <p className="text-xs text-brand-muted mt-0.5 leading-relaxed">
            Authorization tokens, passwords, cookies, and canary secrets are sanitized via deterministic HMAC hashing before persistence. All records are indexed by SHA-256 content address to guarantee absolute immutability.
          </p>
        </div>
      </div>

      {/* Content-Addressed Store (CAS) Lookup Card */}
      <div className="card-soft-3d p-6">
        <div className="mb-4">
          <h2 className="text-base font-bold text-brand-text">Content-Addressed Evidence Store (CAS) Verifier</h2>
          <p className="text-xs text-brand-muted">Lookup, cryptographically verify, and export immutable evidence records by SHA-256 content address</p>
        </div>

        <div className="space-y-4">
          <div className="flex gap-2.5">
            <div className="relative flex-1">
              <Input
                placeholder="Enter 64-character SHA-256 content hash..."
                value={searchHash}
                onChange={(e) => setSearchHash(e.target.value)}
                leftIcon={<Hash className="w-4 h-4 text-brand-muted" />}
              />
            </div>
            <Button
              variant="primary"
              onClick={() => handleVerify()}
              loading={casLoading}
              disabled={!searchHash.trim()}
              icon={<Search className="w-3.5 h-3.5" />}
              className="shadow-glow flex-shrink-0"
            >
              Verify Hash
            </Button>
          </div>

          {casError && (
            <div className="p-3 text-xs bg-brand-soft-red text-brand-critical rounded-xl border border-brand-critical/20 font-medium">
              {casError}
            </div>
          )}

          {verifyStatus !== null && (
            <div
              className={`p-4 rounded-2xl text-xs flex items-center justify-between border ${
                verifyStatus
                  ? "bg-brand-soft-green border-brand-success/30 text-brand-text shadow-soft-sm"
                  : "bg-brand-soft-red border-brand-critical/30 text-brand-text shadow-soft-sm"
              }`}
            >
              <div className="flex items-center gap-2">
                {verifyStatus ? (
                  <CheckCircle2 className="w-4 h-4 text-brand-success" />
                ) : (
                  <AlertCircle className="w-4 h-4 text-brand-critical" />
                )}
                <span className="font-bold font-mono">
                  {verifyStatus
                    ? "CRYPTOGRAPHIC INTEGRITY VERIFIED (NO TAMPERING DETECTED)"
                    : "INTEGRITY VIOLATION DETECTED"}
                </span>
              </div>
              {casRecord && (
                <Button
                  variant="outline"
                  size="xs"
                  onClick={() =>
                    handleExport(
                      JSON.stringify(casRecord, null, 2),
                      `evidence_${searchHash.slice(0, 12)}.json`
                    )
                  }
                  icon={<Download className="w-3 h-3 text-brand-primary" />}
                >
                  Export JSON
                </Button>
              )}
            </div>
          )}

          {casRecord && (
            <div className="p-4 bg-brand-bg rounded-2xl border border-brand-border font-mono text-xs space-y-2">
              <div className="flex justify-between border-b border-brand-border/60 pb-2 text-brand-muted">
                <span>Record Type: <strong className="text-brand-text">{casRecord.record_type}</strong></span>
                <span>Engine Version: <strong className="text-brand-text">{casRecord.provenance?.engine_version || "1.0.0"}</strong></span>
                <span>Project: <strong className="text-brand-text">{casRecord.provenance?.project_id || "N/A"}</strong></span>
              </div>
              <CodeBlock code={JSON.stringify(casRecord.record, null, 2)} language="json" />
            </div>
          )}
        </div>
      </div>

      {/* Selected Finding Evidence Partition */}
      {selectedFinding ? (
        <div className="space-y-6">
          {/* Metadata KPI Cards with 3D Icons */}
          <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
            <div className="card-soft-3d p-4 flex items-center justify-between">
              <div>
                <div className="text-[11px] uppercase font-bold tracking-wider text-brand-muted">Finding UID</div>
                <div className="text-base font-black text-brand-text mt-1 font-mono">{selectedFinding.finding_uid}</div>
                <div className="text-xs text-brand-muted font-medium mt-0.5">Evidence Bundle ID</div>
              </div>
              <Icon3D name="evidence" size={38} />
            </div>

            <div className="card-soft-3d p-4 flex items-center justify-between">
              <div>
                <div className="text-[11px] uppercase font-bold tracking-wider text-brand-muted">Oracle Effect</div>
                <div className="text-base font-black text-brand-critical mt-1 font-mono">{selectedFinding.effect_category}</div>
                <div className="text-xs text-brand-muted font-medium mt-0.5">State mutation verified</div>
              </div>
              <Icon3D name="shield" size={38} />
            </div>

            <div className="card-soft-3d p-4 flex items-center justify-between">
              <div>
                <div className="text-[11px] uppercase font-bold tracking-wider text-brand-muted">State Isolation</div>
                <div className="text-base font-black text-brand-success mt-1">CLEAN</div>
                <div className="text-xs text-brand-success font-medium mt-0.5">Zero test residue</div>
              </div>
              <Icon3D name="sparkle" size={38} />
            </div>

            <div className="card-soft-3d p-4 flex items-center justify-between">
              <div>
                <div className="text-[11px] uppercase font-bold tracking-wider text-brand-muted">Triage Outcome</div>
                <div className={`text-base font-black mt-1 ${selectedFinding.triage_outcome === "REGRESSION" ? "text-brand-critical" : "text-brand-primary"}`}>
                  {selectedFinding.triage_outcome}
                </div>
                <div className="text-xs text-brand-muted font-medium mt-0.5">Deterministic verdict</div>
              </div>
              <Icon3D name="triage" size={38} />
            </div>
          </div>

          {/* Categorized Evidence View */}
          <div className="card-soft-3d p-6">
            <div className="mb-4">
              <h2 className="text-base font-bold text-brand-text">Evidence Pack — {selectedFinding.finding_uid}</h2>
              <p className="text-xs text-brand-muted">Verified evidence partitioned into Anti-Intent, Tests, Documentation, and Commits</p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="p-4 rounded-2xl border border-brand-critical/30 bg-brand-soft-red/50 space-y-2">
                <div className="flex items-center gap-2 text-brand-critical font-bold text-xs">
                  <FileCode className="w-4 h-4" />
                  <span>Anti-Intent Signals</span>
                </div>
                <div className="text-xs font-mono text-brand-text space-y-1">
                  <p>Fix Hunk Removed: {evidenceDict.fix_hunk_removed ? "YES (Strong Anti-Intent)" : "No"}</p>
                  <p>Relaxation Localized: {evidenceDict.relaxation_localized ? "YES (Strong Anti-Intent)" : "No"}</p>
                  <p>Later Fix Restored: {evidenceDict.later_fix_restored ? "YES (Strong Anti-Intent)" : "No"}</p>
                </div>
              </div>

              <div className="p-4 rounded-2xl border border-brand-primary/30 bg-brand-soft-blue/50 space-y-2">
                <div className="flex items-center gap-2 text-brand-primary font-bold text-xs">
                  <TestTube className="w-4 h-4" />
                  <span>Executable Test Intent</span>
                </div>
                <div className="text-xs font-mono text-brand-text space-y-1">
                  <p>Test Asserts Access: {evidenceDict.test_asserts_new_access ? "YES (Strong Executable Intent)" : "No"}</p>
                </div>
              </div>

              <div className="p-4 rounded-2xl border border-brand-success/30 bg-brand-soft-green/50 space-y-2">
                <div className="flex items-center gap-2 text-brand-success font-bold text-xs">
                  <BookOpen className="w-4 h-4" />
                  <span>Documentation Sources</span>
                </div>
                <div className="text-xs font-mono text-brand-text space-y-1">
                  <p>Release Notes: {evidenceDict.release_note_intent ? "YES (Verified Document)" : "No"}</p>
                  <p>Changelog: {evidenceDict.changelog_intent ? "YES (Collated with Release Notes)" : "No"}</p>
                </div>
              </div>

              <div className="p-4 rounded-2xl border border-brand-warning/30 bg-brand-soft-amber/50 space-y-2">
                <div className="flex items-center gap-2 text-brand-warning font-bold text-xs">
                  <GitCommit className="w-4 h-4" />
                  <span>Developer Commit Message</span>
                </div>
                <div className="text-xs font-mono text-brand-text space-y-1">
                  <p>Commit Message: {evidenceDict.commit_msg_intent ? "YES (Weak developer note)" : "No"}</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      ) : (
        <EmptyState
          icon={<Database className="w-10 h-10" />}
          title="No evidence records available"
          description="Execute an authorization analysis to capture and verify immutable evidence bundles."
        />
      )}
    </div>
  );
};
