import React, { useEffect, useState } from "react";
import { api } from "../services/api";
import { Finding, Project } from "../types";
import { Card } from "../components/Card";
import { Badge } from "../components/Badge";
import { Button } from "../components/Button";
import { Icon3D } from "../components/icons3d/Icon3D";
import { NavTab } from "../components/Sidebar";

interface InvestigationWorkspacePageProps {
  selectedProject?: Project | null;
  initialFindingId?: string;
  onNavigate?: (tab: NavTab, findingId?: string) => void;
}

export const InvestigationWorkspacePage: React.FC<InvestigationWorkspacePageProps> = ({
  selectedProject,
  initialFindingId,
  onNavigate,
}) => {
  const [findings, setFindings] = useState<Finding[]>([]);
  const [selectedFindingId, setSelectedFindingId] = useState<string>(initialFindingId || "");
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // Deep-dive intelligence state
  const [contextData, setContextData] = useState<any>(null);
  const [riskData, setRiskData] = useState<any>(null);
  const [qualityData, setQualityData] = useState<any>(null);
  const [recommendations, setRecommendations] = useState<any[]>([]);
  const [notes, setNotes] = useState<any[]>([]);
  const [newNoteText, setNewNoteText] = useState<string>("");
  const [authorEmail, setAuthorEmail] = useState<string>("analyst@company.com");

  // Assistant Chat State
  const [assistantQuery, setAssistantQuery] = useState<string>("");
  const [assistantLoading, setAssistantLoading] = useState<boolean>(false);
  const [assistantChatHistory, setAssistantChatHistory] = useState<Array<{ q: string; a: any }>>([]);

  // Link findings
  const [links, setLinks] = useState<any[]>([]);
  const [targetFindingId, setTargetFindingId] = useState<string>("");
  const [linkType, setLinkType] = useState<string>("SHARES_RESOURCE");

  useEffect(() => {
    loadFindings();
  }, [selectedProject]);

  useEffect(() => {
    if (initialFindingId && initialFindingId !== selectedFindingId) {
      setSelectedFindingId(initialFindingId);
    }
  }, [initialFindingId]);

  useEffect(() => {
    if (selectedFindingId) {
      loadFindingDetails(selectedFindingId);
    }
  }, [selectedFindingId]);

  const loadFindings = async () => {
    try {
      setLoading(true);
      const res = await api.getFindings(selectedProject ? { projectId: selectedProject.id } : undefined);
      setFindings(res);
      if (initialFindingId) {
        setSelectedFindingId(initialFindingId);
      } else if (res.length > 0 && !selectedFindingId) {
        setSelectedFindingId(res[0].id);
      }
    } catch (err: any) {
      setError(err.message || "Failed to load findings");
    } finally {
      setLoading(false);
    }
  };

  const loadFindingDetails = async (findingId: string) => {
    try {
      setError(null);
      const [ctx, rsk, qlt, recs, nts, lnks] = await Promise.all([
        api.getFindingContext(findingId),
        api.getFindingRisk(findingId),
        api.getEvidenceQuality(findingId),
        api.getRecommendations(findingId),
        api.getInvestigationNotes(findingId),
        api.getFindingLinks(findingId),
      ]);
      setContextData(ctx);
      setRiskData(rsk);
      setQualityData(qlt);
      setRecommendations(recs.recommendations || []);
      setNotes(nts.notes || []);
      setLinks(lnks.links || []);
    } catch (err: any) {
      setError(err.message || "Failed to load finding details");
    }
  };

  const handleSelectFinding = (id: string) => {
    setSelectedFindingId(id);
  };

  const handleAddNote = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newNoteText.trim() || !selectedFindingId) return;
    try {
      await api.addInvestigationNote(selectedFindingId, authorEmail, newNoteText);
      setNewNoteText("");
      const updatedNotes = await api.getInvestigationNotes(selectedFindingId);
      setNotes(updatedNotes.notes || []);
    } catch (err: any) {
      setError(err.message || "Failed to add investigation note");
    }
  };

  const handleAskAssistant = async (queryText?: string) => {
    const q = queryText || assistantQuery;
    if (!q.trim() || !selectedFindingId) return;
    try {
      setAssistantLoading(true);
      const resp = await api.queryAssistant(selectedFindingId, q);
      setAssistantChatHistory((prev) => [...prev, { q, a: resp }]);
      setAssistantQuery("");
    } catch (err: any) {
      setError(err.message || "Assistant query failed");
    } finally {
      setAssistantLoading(false);
    }
  };

  const handleLinkFindings = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!targetFindingId || !selectedFindingId || !contextData?.finding?.project_id) return;
    try {
      await api.linkFindings(
        contextData.finding.project_id,
        selectedFindingId,
        targetFindingId,
        linkType,
        "Linked via Investigation Workspace",
        true
      );
      setTargetFindingId("");
      const updatedLinks = await api.getFindingLinks(selectedFindingId);
      setLinks(updatedLinks.links || []);
    } catch (err: any) {
      setError(err.message || "Failed to link findings");
    }
  };

  const fMeta = contextData?.finding;
  const rMeta = contextData?.route_metadata;

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Top Banner & Finding Selector */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-brand-border pb-6">
        <div>
          <div className="flex items-center gap-3">
            <Icon3D name="code" size={36} />
            <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-brand-navy">
              Security Investigation Workspace
            </h1>
          </div>
          <p className="mt-1 text-sm text-brand-muted max-w-2xl">
            Multi-dimensional authorization analysis workspace with explainable risk scoring, 9-dimension evidence audit, and read-only AI investigation assistance.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <select
            value={selectedFindingId}
            onChange={(e) => handleSelectFinding(e.target.value)}
            className="bg-white border border-brand-border text-brand-navy text-sm rounded-lg px-3.5 py-2 outline-none focus:ring-2 focus:ring-brand-primary/20 focus:border-brand-primary max-w-xs font-mono shadow-xs"
          >
            {findings.map((f) => (
              <option key={f.id} value={f.id}>
                [{f.triage_outcome || f.severity}] {f.original_route || f.id.slice(0, 12)}
              </option>
            ))}
          </select>

          <Button variant="outline" onClick={() => onNavigate && onNavigate("intelligence")}>
            Dashboard
          </Button>
        </div>
      </div>

      {error && (
        <div className="p-4 bg-red-50 border border-red-200 rounded-xl text-red-700 text-sm flex items-center justify-between shadow-xs">
          <span>{error}</span>
          <button onClick={() => setError(null)} className="text-red-500 hover:text-red-700 font-medium">
            Dismiss
          </button>
        </div>
      )}

      {/* Finding Status Bar */}
      {fMeta && (
        <div className="p-4 bg-white border border-brand-border rounded-xl shadow-xs flex flex-wrap items-center justify-between gap-4">
          <div className="flex flex-wrap items-center gap-3">
            <Badge
              variant={
                fMeta.triage_outcome === "REGRESSION"
                  ? "regression"
                  : fMeta.triage_outcome === "UNCERTAIN"
                  ? "uncertain"
                  : "safe"
              }
            >
              {fMeta.triage_outcome}
            </Badge>
            <Badge variant="info">{fMeta.severity}</Badge>
            <span className="font-mono text-sm font-bold text-brand-navy">
              {fMeta.method} {fMeta.path_template}
            </span>
          </div>

          <div className="flex flex-wrap items-center gap-4 text-xs font-mono">
            <span className="text-brand-muted">
              Diff: HTTP <strong className="text-emerald-700">{fMeta.baseline_status || "403"}</strong> →{" "}
              <strong className="text-red-600">{fMeta.candidate_status || "200"}</strong>
            </span>
            <span className="text-brand-muted">
              Audit Ready:{" "}
              <strong className={qualityData?.is_audit_ready ? "text-emerald-600" : "text-amber-600"}>
                {qualityData?.is_audit_ready ? "YES (Verified)" : "NO (Gaps Present)"}
              </strong>
            </span>
          </div>
        </div>
      )}

      {/* 3-Panel Deep Dive Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* ================= LEFT PANEL: Overview, Risk & Notes ================= */}
        <div className="space-y-6">
          {/* Risk Score Card */}
          <div className="p-5 sm:p-6 bg-white border border-brand-border rounded-xl shadow-xs space-y-4">
            <div className="flex items-center justify-between border-b border-brand-border pb-3">
              <h2 className="text-base sm:text-lg font-bold text-brand-navy flex items-center gap-2">
                <Icon3D name="shield" size={20} />
                Multi-Factor Risk
              </h2>
              <Badge
                variant={
                  riskData?.level === "CRITICAL"
                    ? "regression"
                    : riskData?.level === "HIGH"
                    ? "uncertain"
                    : "neutral"
                }
              >
                {riskData?.level || "CALCULATING"}
              </Badge>
            </div>

            <div className="flex items-baseline gap-2">
              <span className="text-4xl font-extrabold text-amber-600 font-mono">
                {riskData?.score ?? "--"}
              </span>
              <span className="text-brand-muted text-sm font-mono">/ 100 Risk Score</span>
            </div>

            <p className="text-xs text-brand-muted leading-relaxed">
              {riskData?.explanation || "Calculating transparent multi-factor risk score..."}
            </p>

            {/* Factor Scores Breakdown */}
            {riskData?.factor_scores && (
              <div className="space-y-2 pt-2 border-t border-brand-border text-xs">
                <span className="font-semibold text-brand-navy">Factor Drivers:</span>
                {Object.entries(riskData.factor_scores).map(([factor, score]: [string, any]) => (
                  <div key={factor} className="flex items-center justify-between text-brand-muted">
                    <span className="capitalize">{factor.replace(/_/g, " ")}</span>
                    <span className="font-mono font-bold text-brand-navy">
                      {Math.round(score * 100)}%
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Investigation Notes Thread */}
          <div className="p-5 sm:p-6 bg-white border border-brand-border rounded-xl shadow-xs space-y-4">
            <h2 className="text-base sm:text-lg font-bold text-brand-navy border-b border-brand-border pb-3">
              Investigation Notes ({notes.length})
            </h2>

            <div className="space-y-3 max-h-60 overflow-y-auto pr-1">
              {notes.length > 0 ? (
                notes.map((n) => (
                  <div key={n.id} className="p-3 bg-slate-50/70 rounded-lg border border-slate-200 text-xs space-y-1">
                    <div className="flex items-center justify-between text-brand-muted text-[11px]">
                      <span className="font-semibold text-brand-primary">{n.author || n.author_email}</span>
                      <span>{n.created_at}</span>
                    </div>
                    <p className="text-brand-navy whitespace-pre-wrap">{n.note_text}</p>
                  </div>
                ))
              ) : (
                <p className="text-xs text-brand-muted italic">No investigation notes recorded yet.</p>
              )}
            </div>

            {/* Add Note Form */}
            <form onSubmit={handleAddNote} className="space-y-2 pt-2 border-t border-brand-border">
              <textarea
                value={newNoteText}
                onChange={(e) => setNewNoteText(e.target.value)}
                placeholder="Add analyst note or inspection observation..."
                className="w-full bg-slate-50/70 border border-brand-border rounded-lg p-2.5 text-xs text-brand-navy outline-none focus:bg-white focus:ring-2 focus:ring-brand-primary/20 focus:border-brand-primary resize-none h-20 transition-all"
              />
              <Button type="submit" variant="primary" size="sm" className="w-full">
                Save Investigation Note
              </Button>
            </form>
          </div>
        </div>

        {/* ================= CENTER PANEL: Differential, Code & Evidence Quality ================= */}
        <div className="space-y-6">
          {/* Differential Comparison Card */}
          <div className="p-5 sm:p-6 bg-white border border-brand-border rounded-xl shadow-xs space-y-4">
            <h2 className="text-base sm:text-lg font-bold text-brand-navy border-b border-brand-border pb-3">
              Differential Authorization Evidence
            </h2>

            <div className="grid grid-cols-2 gap-3 sm:gap-4 text-center">
              <div className="p-3 bg-emerald-50/50 rounded-lg border border-emerald-200">
                <div className="text-xs text-emerald-800 font-medium">Baseline Release</div>
                <div className="text-2xl font-mono font-bold text-emerald-700 mt-1">
                  HTTP {fMeta?.baseline_status || "403"}
                </div>
                <div className="text-[11px] text-emerald-600 mt-1">Expected Forbidden</div>
              </div>

              <div className="p-3 bg-red-50/50 rounded-lg border border-red-200">
                <div className="text-xs text-red-800 font-medium">Candidate Release</div>
                <div className="text-2xl font-mono font-bold text-red-600 mt-1">
                  HTTP {fMeta?.candidate_status || "200"}
                </div>
                <div className="text-[11px] text-red-500 mt-1">Unauthorized Allow</div>
              </div>
            </div>

            {/* Route Implementation Localization */}
            <div className="p-3.5 bg-slate-50/80 rounded-lg border border-slate-200 space-y-1.5 text-xs">
              <span className="font-semibold text-brand-navy">Source Code Localization:</span>
              <div className="font-mono text-brand-primary font-medium">
                {rMeta?.file_path || "src/views/accounts.py"}:{rMeta?.line_number || "42"}
              </div>
              <div className="text-brand-muted">
                Handler: <span className="font-mono text-brand-navy">{rMeta?.handler || "accounts.delete"}</span>
              </div>
              <div className="text-brand-muted">
                Declared Guards:{" "}
                <span className="font-mono text-amber-700 font-medium">
                  {rMeta?.guards ? JSON.stringify(rMeta.guards) : "None (Missing Decorator)"}
                </span>
              </div>
            </div>
          </div>

          {/* Evidence Quality & Completeness Audit (9 Dimensions) */}
          <div className="p-5 sm:p-6 bg-white border border-brand-border rounded-xl shadow-xs space-y-4">
            <div className="flex flex-wrap items-center justify-between border-b border-brand-border pb-3 gap-2">
              <div>
                <h2 className="text-base sm:text-lg font-bold text-brand-navy">Evidence Audit & Completeness</h2>
                <p className="text-xs text-brand-muted">Evaluated across 9 objective verification dimensions.</p>
              </div>
              <Badge variant={qualityData?.quality_band === "HIGH" ? "safe" : "uncertain"}>
                {qualityData?.quality_band || "INSUFFICIENT"} ({qualityData?.overall_score || 0}/100)
              </Badge>
            </div>

            {/* Missing Evidence Items Alert Box */}
            {qualityData?.missing_items?.length > 0 && (
              <div className="p-3 rounded-lg bg-amber-50 border border-amber-200 text-xs space-y-1">
                <span className="font-bold text-amber-800">Missing Evidence Gaps:</span>
                <ul className="list-disc list-inside text-amber-700 space-y-0.5">
                  {qualityData.missing_items.map((m: string, idx: number) => (
                    <li key={idx}>{m}</li>
                  ))}
                </ul>
              </div>
            )}

            {/* 9 Dimensions Checklist */}
            {qualityData?.dimensions && (
              <div className="space-y-2 max-h-56 overflow-y-auto pr-1 text-xs">
                {Object.entries(qualityData.dimensions).map(([dimKey, dim]: [string, any]) => (
                  <div
                    key={dimKey}
                    className="p-2.5 rounded-lg bg-slate-50/70 border border-slate-200 flex items-center justify-between gap-2"
                  >
                    <div className="space-y-0.5">
                      <div className="font-semibold text-brand-navy flex items-center gap-1.5">
                        <span className={dim.passed ? "text-emerald-600 font-bold" : "text-red-500 font-bold"}>
                          {dim.passed ? "✓" : "✗"}
                        </span>
                        {dim.name}
                      </div>
                      <p className="text-[11px] text-brand-muted">{dim.details}</p>
                    </div>
                    <span className="font-mono text-xs font-bold text-brand-muted shrink-0">
                      {dim.score}/{dim.max_score} pts
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* ================= RIGHT PANEL: Assistant & Recommendations ================= */}
        <div className="space-y-6">
          {/* Read-Only AI Security Assistant */}
          <div className="p-5 sm:p-6 bg-white border border-brand-border rounded-xl shadow-xs space-y-4">
            <div className="border-b border-brand-border pb-3">
              <h2 className="text-base sm:text-lg font-bold text-brand-navy flex items-center gap-2">
                <Icon3D name="code" size={20} />
                Investigation Assistant
              </h2>
              <p className="text-[11px] text-brand-muted mt-0.5">
                Read-only explainable assistant. Cites verified records, highlights evidence gaps, and defends against instruction overrides.
              </p>
            </div>

            {/* Pre-canned Question Pills */}
            <div className="flex flex-wrap gap-1.5 text-xs">
              {[
                "Why was this classified as a regression?",
                "What guards were changed or removed?",
                "What evidence is missing?",
                "What should I inspect next?",
              ].map((pill) => (
                <button
                  key={pill}
                  onClick={() => handleAskAssistant(pill)}
                  disabled={assistantLoading}
                  className="px-2 py-1 rounded-md bg-slate-100 hover:bg-brand-primary/10 border border-slate-200 text-slate-600 hover:text-brand-primary text-[11px] transition-colors cursor-pointer"
                >
                  {pill}
                </button>
              ))}
            </div>

            {/* Chat Response Area */}
            <div className="space-y-3 max-h-72 overflow-y-auto pr-1">
              {assistantChatHistory.length > 0 ? (
                assistantChatHistory.map((item, idx) => (
                  <div key={idx} className="space-y-2 text-xs">
                    <div className="p-2.5 rounded-lg bg-brand-primary/10 border border-brand-primary/20 text-brand-primary font-medium">
                      Q: {item.q}
                    </div>
                    <div className="p-3.5 rounded-lg bg-slate-50 border border-slate-200 text-brand-navy whitespace-pre-wrap leading-relaxed space-y-2 shadow-xs">
                      <div>{item.a.answer}</div>

                      {item.a.citations?.length > 0 && (
                        <div className="pt-2 border-t border-slate-200 text-[11px] text-brand-muted space-y-0.5">
                          <span className="font-bold text-brand-navy">Cited Records:</span>
                          <div className="flex flex-wrap gap-1 mt-1">
                            {item.a.citations.map((c: any, cidx: number) => (
                              <span
                                key={cidx}
                                className="px-1.5 py-0.5 rounded bg-white border border-slate-200 font-mono text-[10px] text-brand-navy shadow-xs"
                              >
                                {c.ref}
                              </span>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  </div>
                ))
              ) : (
                <p className="text-xs text-brand-muted italic text-center py-4">
                  Select a suggested question above or type an investigation inquiry.
                </p>
              )}
            </div>

            {/* Assistant Input Bar */}
            <form
              onSubmit={(e) => {
                e.preventDefault();
                handleAskAssistant();
              }}
              className="flex gap-2 pt-2 border-t border-brand-border"
            >
              <input
                type="text"
                value={assistantQuery}
                onChange={(e) => setAssistantQuery(e.target.value)}
                placeholder="Ask investigation question..."
                className="flex-1 bg-slate-50/70 border border-brand-border rounded-lg px-3 py-2 text-xs text-brand-navy outline-none focus:bg-white focus:ring-2 focus:ring-brand-primary/20 focus:border-brand-primary"
              />
              <Button type="submit" variant="primary" size="sm" disabled={assistantLoading}>
                {assistantLoading ? "..." : "Ask"}
              </Button>
            </form>
          </div>

          {/* Next-Step Action Recommendations */}
          <div className="p-5 sm:p-6 bg-white border border-brand-border rounded-xl shadow-xs space-y-4">
            <h2 className="text-base sm:text-lg font-bold text-brand-navy border-b border-brand-border pb-3">
              Action Recommendations ({recommendations.length})
            </h2>

            <div className="space-y-3 max-h-72 overflow-y-auto pr-1">
              {recommendations.length > 0 ? (
                recommendations.map((rec) => (
                  <div
                    key={rec.id}
                    className="p-3 rounded-lg bg-slate-50/70 border border-slate-200 text-xs space-y-1.5"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-bold text-brand-navy">{rec.title}</span>
                      <Badge
                        variant={
                          rec.priority === "P0_CRITICAL"
                            ? "regression"
                            : rec.priority === "P1_HIGH"
                            ? "uncertain"
                            : "neutral"
                        }
                      >
                        {rec.priority}
                      </Badge>
                    </div>
                    <p className="text-brand-muted">{rec.description}</p>
                    {rec.repro_command && (
                      <div className="p-2 bg-white rounded border border-slate-200 font-mono text-[10px] text-brand-primary break-all">
                        {rec.repro_command}
                      </div>
                    )}
                  </div>
                ))
              ) : (
                <p className="text-xs text-brand-muted italic">No immediate action recommendations.</p>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* ================= BOTTOM PANEL: Linked Findings & Relationships ================= */}
      <div className="p-5 sm:p-6 bg-white border border-brand-border rounded-xl shadow-xs space-y-4">
        <div className="flex items-center justify-between border-b border-brand-border pb-3">
          <div>
            <h2 className="text-base sm:text-lg font-bold text-brand-navy">Linked Findings & Correlations</h2>
            <p className="text-xs text-brand-muted">Connected findings sharing handlers, schemas, or resources.</p>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Links List */}
          <div className="space-y-2">
            <h3 className="text-xs font-semibold text-brand-navy">Existing Links ({links.length})</h3>
            {links.length > 0 ? (
              links.map((lk) => (
                <div key={lk.id} className="p-2.5 rounded-lg bg-slate-50/70 border border-slate-200 text-xs flex items-center justify-between font-mono">
                  <div>
                    <span className="text-brand-primary font-bold">[{lk.relationship_type}]</span>{" "}
                    <span className="text-brand-muted">Target: {lk.target_finding_id}</span>
                  </div>
                  <span className="text-[11px] text-brand-muted">{lk.created_at}</span>
                </div>
              ))
            ) : (
              <p className="text-xs text-brand-muted italic">No linked findings established yet.</p>
            )}
          </div>

          {/* Create Link Form */}
          <form onSubmit={handleLinkFindings} className="space-y-3 p-3.5 bg-slate-50/70 rounded-lg border border-slate-200">
            <h3 className="text-xs font-semibold text-brand-navy">Link to Another Finding</h3>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              <select
                value={targetFindingId}
                onChange={(e) => setTargetFindingId(e.target.value)}
                className="bg-white border border-brand-border rounded-lg px-2.5 py-1.5 text-xs text-brand-navy outline-none focus:ring-1 focus:ring-brand-primary"
              >
                <option value="">Select target finding...</option>
                {findings
                  .filter((f) => f.id !== selectedFindingId)
                  .map((f) => (
                    <option key={f.id} value={f.id}>
                      {f.original_route || f.id.slice(0, 10)}
                    </option>
                  ))}
              </select>

              <select
                value={linkType}
                onChange={(e) => setLinkType(e.target.value)}
                className="bg-white border border-brand-border rounded-lg px-2.5 py-1.5 text-xs text-brand-navy outline-none focus:ring-1 focus:ring-brand-primary"
              >
                <option value="SHARES_RESOURCE">SHARES_RESOURCE</option>
                <option value="SHARES_HANDLER">SHARES_HANDLER</option>
                <option value="SAME_POLICY">SAME_POLICY</option>
                <option value="RELATED">RELATED</option>
              </select>
            </div>
            <Button type="submit" variant="primary" size="sm" className="w-full">
              Create Finding Link
            </Button>
          </form>
        </div>
      </div>
    </div>
  );
};
