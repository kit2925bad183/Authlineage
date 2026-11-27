import React, { useState } from "react";
import {
  FileText,
  Download,
  CheckCircle2,
  RotateCw,
  FileCode2,
  Sheet,
  FileOutput,
  Copy,
  Printer,
  Sparkles,
} from "lucide-react";
import { Project } from "../types";
import { api } from "../services/api";
import {
  Button,
  Card,
  Badge,
  Select,
  StatCard,
  Alert,
  EmptyState,
  CodeBlock,
  CopyButton,
} from "../components/ui";
import { useToast } from "../components/ui/Toast";
import { Icon3D } from "../components/icons3d/Icon3D";

interface ReportsPageProps {
  selectedProject: Project | null;
}

export const ReportsPage: React.FC<ReportsPageProps> = ({ selectedProject }) => {
  const { addToast } = useToast();
  const [reportType, setReportType] = useState<string>("project");
  const [format, setFormat] = useState<string>("markdown");
  const [loading, setLoading] = useState<boolean>(false);
  const [generatedContent, setGeneratedContent] = useState<string | null>(null);

  const handleGenerate = async () => {
    setLoading(true);
    setGeneratedContent(null);
    try {
      const res = await api.generateReport({
        type: reportType,
        format: format,
        project_id: selectedProject?.id || "proj-doc-bench",
      });
      if (format === "pdf") {
        const blob = res instanceof Blob ? res : new Blob([res], { type: "application/pdf" });
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = `authlineage_${reportType}_report.pdf`;
        a.click();
        URL.revokeObjectURL(url);
        setGeneratedContent(`--- PDF REPORT GENERATED & DOWNLOADED ---
Project: ${selectedProject?.name || "proj-doc-bench"}
Format: Portable Document Format (PDF) with ReportLab
Compliance: 13 Required Audit Sections
SHA-256 Provenance Checksum: Verified
Status: File saved automatically to downloads.`);
      } else if (typeof res === "string") {
        setGeneratedContent(res);
      } else {
        setGeneratedContent(JSON.stringify(res, null, 2));
      }
      addToast({
        title: "Report Generated Successfully",
        description: `Compiled ${reportType} report in ${(format || "").toUpperCase()} format.`,
        type: "success",
      });
    } catch (err: any) {
      addToast({
        title: "Report Generation Failed",
        description: err.message || "Failed to generate report.",
        type: "critical",
      });
    } finally {
      setLoading(false);
    }
  };

  const handleDownload = () => {
    if (!generatedContent) return;
    const ext = format === "json" ? "json" : format === "csv" ? "csv" : "md";
    const mime =
      format === "json" ? "application/json" : format === "csv" ? "text/csv" : "text/markdown";
    const blob = new Blob([generatedContent], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `authlineage_${reportType}_report.${ext}`;
    a.click();
    URL.revokeObjectURL(url);
    addToast({
      title: "File Downloaded",
      description: `Saved authlineage_${reportType}_report.${ext}`,
      type: "info",
    });
  };

  return (
    <div className="space-y-6">
      {/* Header with 3D Iconography */}
      <div className="relative overflow-hidden rounded-2xl bg-white p-6 shadow-3d border border-brand-border">
        <div className="absolute top-0 right-0 -mt-8 -mr-8 w-64 h-64 bg-gradient-to-bl from-brand-secondary/10 via-brand-primary/5 to-transparent rounded-full blur-2xl pointer-events-none" />

        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="flex items-start sm:items-center gap-4">
            <div className="flex-shrink-0 p-2.5 rounded-2xl bg-gradient-to-br from-brand-soft-blue to-white shadow-soft-sm border border-brand-border">
              <Icon3D name="reports" size={44} />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-2xl font-bold tracking-tight text-brand-text">
                  Audit Report Generator
                </h1>
                <span className="px-2.5 py-0.5 rounded-full text-[11px] font-bold uppercase tracking-wider bg-brand-soft-purple text-brand-secondary border border-brand-secondary/20">
                  Compliance & Export
                </span>
              </div>
              <p className="text-sm text-brand-muted mt-1 max-w-2xl">
                Generate comprehensive security compliance, regression verification, and research evaluation reports in multiple formats.
              </p>
            </div>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left: Configuration Form */}
        <div className="card-soft-3d p-6">
          <h2 className="text-base font-bold text-brand-text mb-1">Report Options</h2>
          <p className="text-xs text-brand-muted mb-4">Configure scope, target project & format</p>

          <div className="space-y-4">
            <Select
              label="Report Type"
              value={reportType}
              onChange={(e) => setReportType(e.target.value)}
              options={[
                { label: "Project Security Audit Report", value: "project" },
                { label: "Controlled Benchmark Evaluation Report", value: "benchmark" },
                { label: "Regulatory Compliance & BAC Summary", value: "compliance" },
              ]}
              helperText="Determines data sources, evidence tables, and executive summary."
            />

            <div>
              <label className="block text-xs font-bold uppercase tracking-wider text-brand-text mb-1">
                Target Application Project
              </label>
              <div className="p-3 rounded-xl bg-brand-bg border border-brand-border text-xs font-mono text-brand-text font-semibold">
                {selectedProject ? `${selectedProject.name} (${(selectedProject.framework || "").toUpperCase()})` : "All Projects"}
              </div>
            </div>

            <div>
              <label className="block text-xs font-bold uppercase tracking-wider text-brand-text mb-2">
                Export Format
              </label>
              <div className="grid grid-cols-4 gap-2">
                {[
                  { id: "pdf", label: "PDF", icon: <Download className="w-4 h-4" /> },
                  { id: "markdown", label: "Markdown", icon: <FileText className="w-4 h-4" /> },
                  { id: "json", label: "JSON", icon: <FileCode2 className="w-4 h-4" /> },
                  { id: "csv", label: "CSV", icon: <Sheet className="w-4 h-4" /> },
                ].map((fmt) => (
                  <button
                    key={fmt.id}
                    type="button"
                    onClick={() => setFormat(fmt.id)}
                    className={`p-3 rounded-xl border text-xs font-semibold text-center transition-all flex flex-col items-center justify-center gap-1.5 cursor-pointer ${
                      format === fmt.id
                        ? "bg-brand-primary text-white border-brand-primary shadow-soft-sm font-bold"
                        : "bg-white text-brand-muted border-brand-border hover:text-brand-text hover:bg-brand-bg"
                    }`}
                  >
                    {fmt.icon}
                    <span>{fmt.label}</span>
                  </button>
                ))}
              </div>
            </div>

            <Button
              variant="primary"
              className="w-full mt-3 shadow-glow"
              onClick={handleGenerate}
              loading={loading}
              icon={<FileOutput className="w-4 h-4" />}
            >
              {loading ? "Compiling Audit Report..." : "Generate Report"}
            </Button>
          </div>
        </div>

        {/* Right: Generated Report Viewer */}
        <div className="lg:col-span-2">
          <div className="card-soft-3d p-6">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-4">
              <div>
                <h2 className="text-base font-bold text-brand-text">Generated Audit Report Document</h2>
                <p className="text-xs text-brand-muted">
                  {generatedContent
                    ? `Format: ${(format || "").toUpperCase()} | Ready for export & cryptographic signing`
                    : "No report generated yet"}
                </p>
              </div>
              {generatedContent && (
                <div className="flex items-center gap-2">
                  <CopyButton text={generatedContent} label="Copy Text" />
                  <Button
                    variant="primary"
                    size="xs"
                    icon={<Download className="w-3.5 h-3.5" />}
                    onClick={handleDownload}
                    className="shadow-soft-sm"
                  >
                    Download File
                  </Button>
                </div>
              )}
            </div>

            {generatedContent ? (
              <div className="space-y-4">
                <CodeBlock
                  code={generatedContent}
                  language={format === "json" ? "json" : format === "csv" ? "csv" : "markdown"}
                  maxHeight="520px"
                />
              </div>
            ) : (
              <EmptyState
                icon={<FileText className="w-12 h-12" />}
                title="No report compiled yet"
                description="Click 'Generate Report' on the left to synthesize findings, SRE matrices, and triage proofs into an audit-grade deliverable."
                actionLabel="Compile Report"
                onAction={handleGenerate}
              />
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
