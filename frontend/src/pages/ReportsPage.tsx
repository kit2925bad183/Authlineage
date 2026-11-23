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
      if (typeof res === "string") {
        setGeneratedContent(res);
      } else {
        setGeneratedContent(JSON.stringify(res, null, 2));
      }
      addToast({
        title: "Report Generated Successfully",
        description: `Compiled ${reportType} report in ${format.toUpperCase()} format.`,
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
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-brand-text">
          Audit Report Generator
        </h1>
        <p className="text-sm text-brand-muted mt-1">
          Generate comprehensive security compliance, regression verification, and research evaluation reports in multiple formats.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left: Configuration Form */}
        <Card title="Report Options" subtitle="Configure scope, target project & format">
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
              <label className="block text-xs font-semibold text-brand-text mb-1">
                Target Application Project
              </label>
              <div className="p-2.5 rounded-lg bg-brand-bg border border-brand-border text-xs font-mono text-brand-text">
                {selectedProject ? `${selectedProject.name} (${selectedProject.framework.toUpperCase()})` : "All Projects"}
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-brand-text mb-1.5">
                Export Format
              </label>
              <div className="grid grid-cols-3 gap-2">
                {[
                  { id: "markdown", label: "Markdown", icon: <FileText className="w-3.5 h-3.5" /> },
                  { id: "json", label: "JSON", icon: <FileCode2 className="w-3.5 h-3.5" /> },
                  { id: "csv", label: "CSV", icon: <Sheet className="w-3.5 h-3.5" /> },
                ].map((fmt) => (
                  <button
                    key={fmt.id}
                    type="button"
                    onClick={() => setFormat(fmt.id)}
                    className={`p-2.5 rounded-lg border text-xs font-medium text-center transition-all flex flex-col items-center justify-center gap-1 ${
                      format === fmt.id
                        ? "bg-brand-primary text-white border-brand-primary shadow-xs font-semibold"
                        : "bg-brand-surface text-brand-muted border-brand-border hover:text-brand-text hover:bg-brand-bg"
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
              className="w-full mt-2"
              onClick={handleGenerate}
              loading={loading}
              icon={<FileOutput className="w-4 h-4" />}
            >
              {loading ? "Compiling Audit Report..." : "Generate Report"}
            </Button>
          </div>
        </Card>

        {/* Right: Generated Report Viewer */}
        <div className="lg:col-span-2">
          <Card
            title="Generated Audit Report Document"
            subtitle={
              generatedContent
                ? `Format: ${format.toUpperCase()} | Ready for export & cryptographic signing`
                : "No report generated yet"
            }
            action={
              generatedContent && (
                <div className="flex items-center gap-2">
                  <CopyButton text={generatedContent} label="Copy Text" />
                  <Button
                    variant="primary"
                    size="xs"
                    icon={<Download className="w-3.5 h-3.5" />}
                    onClick={handleDownload}
                  >
                    Download File
                  </Button>
                </div>
              )
            }
          >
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
          </Card>
        </div>
      </div>
    </div>
  );
};
