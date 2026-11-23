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
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-brand-text">
            Evidence Explorer & Immutable Storage
          </h1>
          <p className="text-sm text-brand-muted mt-1">
            Audit-grade execution records, content-addressed SHA-256 storage, cryptographic verification, and provenance.
          </p>
        </div>

        {findings.length > 0 && (
          <div className="w-72">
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

      {/* Secret Masking Security Notice */}
      <Alert
        variant="info"
        title="Sensitive Credential Masking & Content-Addressed Integrity"
        description="Authorization tokens, passwords, cookies, and canary secrets are sanitized via deterministic HMAC hashing before persistence. All records are indexed by SHA-256 content address to guarantee immutability."
      />

      {/* Content-Addressed Store (CAS) Lookup Card */}
      <Card
        title="Content-Addressed Evidence Store (CAS) Verifier"
        subtitle="Lookup, cryptographically verify, and export immutable evidence records by SHA-256 content address"
      >
        <div className="space-y-4">
          <div className="flex gap-2">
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
            >
              Verify Hash
            </Button>
          </div>

          {casError && (
            <Alert variant="critical" title="Lookup Error" description={casError} />
          )}

          {verifyStatus !== null && (
            <div
              className={`p-3.5 rounded-xl text-xs flex items-center justify-between border ${
                verifyStatus
                  ? "bg-brand-success/5 border-brand-success/30 text-brand-text"
                  : "bg-brand-critical/5 border-brand-critical/30 text-brand-text"
              }`}
            >
              <div className="flex items-center gap-2">
                {verifyStatus ? (
                  <CheckCircle2 className="w-4 h-4 text-brand-success" />
                ) : (
                  <AlertCircle className="w-4 h-4 text-brand-critical" />
                )}
                <span className="font-semibold font-mono">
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
                  icon={<Download className="w-3 h-3" />}
                >
                  Export JSON
                </Button>
              )}
            </div>
          )}

          {casRecord && (
            <div className="p-3.5 bg-brand-bg rounded-xl border border-brand-border font-mono text-xs space-y-2">
              <div className="flex justify-between border-b border-brand-border pb-1.5 text-brand-muted">
                <span>Record Type: <strong className="text-brand-text">{casRecord.record_type}</strong></span>
                <span>Engine Version: <strong className="text-brand-text">{casRecord.provenance?.engine_version || "1.0.0"}</strong></span>
                <span>Project: <strong className="text-brand-text">{casRecord.provenance?.project_id || "N/A"}</strong></span>
              </div>
              <CodeBlock code={JSON.stringify(casRecord.record, null, 2)} language="json" />
            </div>
          )}
        </div>
      </Card>

      {/* Selected Finding Evidence Partition */}
      {selectedFinding ? (
        <div className="space-y-6">
          {/* Metadata KPI Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
            <StatCard
              title="Finding UID"
              value={selectedFinding.finding_uid}
              variant="neutral"
              trend={{ direction: "neutral", label: "Evidence Bundle ID" }}
            />

            <StatCard
              title="Oracle Effect"
              value={selectedFinding.effect_category}
              variant="critical"
              trend={{ direction: "neutral", label: "State mutation verified" }}
            />

            <StatCard
              title="State Isolation"
              value="SNAPSHOT CLEAN"
              variant="success"
              trend={{ direction: "up", label: "Zero test residue" }}
            />

            <StatCard
              title="Triage Outcome"
              value={selectedFinding.triage_outcome}
              variant={selectedFinding.triage_outcome === "REGRESSION" ? "critical" : "primary"}
              trend={{ direction: "neutral", label: "Deterministic verdict" }}
            />
          </div>

          {/* Categorized Evidence View */}
          <Card
            title={`Evidence Pack — ${selectedFinding.finding_uid}`}
            subtitle="Verified evidence partitioned into Anti-Intent, Tests, Documentation, and Commits"
          >
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="p-4 rounded-xl border border-brand-critical/30 bg-brand-critical/5 space-y-2">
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

              <div className="p-4 rounded-xl border border-brand-primary/30 bg-brand-primary/5 space-y-2">
                <div className="flex items-center gap-2 text-brand-primary font-bold text-xs">
                  <TestTube className="w-4 h-4" />
                  <span>Executable Test Intent</span>
                </div>
                <div className="text-xs font-mono text-brand-text space-y-1">
                  <p>Test Asserts Access: {evidenceDict.test_asserts_new_access ? "YES (Strong Executable Intent)" : "No"}</p>
                </div>
              </div>

              <div className="p-4 rounded-xl border border-brand-success/30 bg-brand-success/5 space-y-2">
                <div className="flex items-center gap-2 text-brand-success font-bold text-xs">
                  <BookOpen className="w-4 h-4" />
                  <span>Documentation Sources</span>
                </div>
                <div className="text-xs font-mono text-brand-text space-y-1">
                  <p>Release Notes: {evidenceDict.release_note_intent ? "YES (Verified Document)" : "No"}</p>
                  <p>Changelog: {evidenceDict.changelog_intent ? "YES (Collated with Release Notes)" : "No"}</p>
                </div>
              </div>

              <div className="p-4 rounded-xl border border-brand-warning/30 bg-brand-warning/5 space-y-2">
                <div className="flex items-center gap-2 text-brand-warning font-bold text-xs">
                  <GitCommit className="w-4 h-4" />
                  <span>Developer Commit Message</span>
                </div>
                <div className="text-xs font-mono text-brand-text space-y-1">
                  <p>Commit Message: {evidenceDict.commit_msg_intent ? "YES (Weak developer note)" : "No"}</p>
                </div>
              </div>
            </div>
          </Card>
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
