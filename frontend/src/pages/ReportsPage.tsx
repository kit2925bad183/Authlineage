import React, { useState } from "react";
import { FileText, Download, CheckCircle2, RotateCw, FileCode2, Sheet, FileOutput } from "lucide-react";
import { Project } from "../types";
import { Card } from "../components/Card";
import { Button } from "../components/Button";
import { api } from "../services/api";

interface ReportsPageProps {
  selectedProject: Project | null;
}

export const ReportsPage: React.FC<ReportsPageProps> = ({ selectedProject }) => {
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
    } catch (err: any) {
      alert(err.message || "Failed to generate report.");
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
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-navy-900 dark:text-white">Audit Report Generator</h2>
        <p className="text-xs text-slate-500 mt-1">
          Generate comprehensive security compliance, regression verification, and research evaluation reports in multiple formats.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left: Configuration */}
        <Card title="Report Options" subtitle="Configure scope and export format">
          <div className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                Report Type
              </label>
              <select
                value={reportType}
                onChange={(e) => setReportType(e.target.value)}
                className="w-full text-xs px-3 py-2 rounded-lg border border-slate-300 bg-white dark:bg-slate-800 dark:border-slate-700 text-slate-900 dark:text-slate-100 focus:ring-2 focus:ring-navy-600 focus:outline-none cursor-pointer"
              >
                <option value="project">Project Security Audit Report</option>
                <option value="benchmark">Controlled Benchmark Evaluation Report</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                Target Project
              </label>
              <div className="p-2 rounded-lg bg-slate-50 border border-slate-200 text-xs font-mono dark:bg-slate-800 dark:border-slate-700">
                {selectedProject?.name || "All Projects"}
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                Export Format
              </label>
              <div className="grid grid-cols-3 gap-2">
                <button
                  type="button"
                  onClick={() => setFormat("markdown")}
                  className={`p-2 rounded-lg border text-xs font-medium text-center transition-all cursor-pointer ${
                    format === "markdown"
                      ? "bg-navy-900 text-white border-navy-900"
                      : "bg-white text-slate-700 border-slate-200 hover:bg-slate-50 dark:bg-slate-800 dark:text-slate-300 dark:border-slate-700"
                  }`}
                >
                  Markdown
                </button>
                <button
                  type="button"
                  onClick={() => setFormat("json")}
                  className={`p-2 rounded-lg border text-xs font-medium text-center transition-all cursor-pointer ${
                    format === "json"
                      ? "bg-navy-900 text-white border-navy-900"
                      : "bg-white text-slate-700 border-slate-200 hover:bg-slate-50 dark:bg-slate-800 dark:text-slate-300 dark:border-slate-700"
                  }`}
                >
                  JSON
                </button>
                <button
                  type="button"
                  onClick={() => setFormat("csv")}
                  className={`p-2 rounded-lg border text-xs font-medium text-center transition-all cursor-pointer ${
                    format === "csv"
                      ? "bg-navy-900 text-white border-navy-900"
                      : "bg-white text-slate-700 border-slate-200 hover:bg-slate-50 dark:bg-slate-800 dark:text-slate-300 dark:border-slate-700"
                  }`}
                >
                  CSV
                </button>
              </div>
            </div>

            <Button
              variant="primary"
              className="w-full mt-2"
              onClick={handleGenerate}
              disabled={loading}
              icon={loading ? <RotateCw className="w-4 h-4 animate-spin" /> : <FileOutput className="w-4 h-4" />}
            >
              {loading ? "Generating Report..." : "Generate Report"}
            </Button>
          </div>
        </Card>

        {/* Right: Generated Report Viewer */}
        <div className="lg:col-span-2">
          <Card
            title="Generated Audit Report"
            subtitle={generatedContent ? `Format: ${format.toUpperCase()} | Ready for export` : "No report generated yet"}
            action={
              generatedContent && (
                <Button variant="outline" size="sm" icon={<Download className="w-3.5 h-3.5" />} onClick={handleDownload}>
                  Download File
                </Button>
              )
            }
          >
            {generatedContent ? (
              <div className="p-4 rounded-lg bg-slate-900 text-slate-100 font-mono text-xs overflow-auto max-h-[500px] border border-slate-800 leading-relaxed">
                <pre>{generatedContent}</pre>
              </div>
            ) : (
              <div className="py-20 text-center text-slate-500">
                <FileText className="w-12 h-12 mx-auto text-slate-300 mb-2" />
                <p className="text-sm font-medium">Click "Generate Report" to compile data.</p>
                <p className="text-xs text-slate-400 mt-1">Preserves provenance, timestamps, and safety assertions.</p>
              </div>
            )}
          </Card>
        </div>
      </div>
    </div>
  );
};

