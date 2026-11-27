import React, { useState, useEffect } from "react";
import {
  Clock,
  Shield,
  Activity,
  AlertTriangle,
  CheckCircle2,
  Search,
  Filter,
  ArrowRight,
  GitCommit,
  User,
  Zap,
} from "lucide-react";
import { Project } from "../types";
import { api } from "../services/api";
import {
  Button,
  Card,
  Badge,
} from "../components/ui";
import { useToast } from "../components/ui/Toast";
import { Icon3D } from "../components/icons3d/Icon3D";

interface InvestigationTimelinePageProps {
  selectedProject: Project | null;
}

export const InvestigationTimelinePage: React.FC<InvestigationTimelinePageProps> = ({
  selectedProject,
}) => {
  const { addToast } = useToast();
  const [events, setEvents] = useState<any[]>([]);
  const [summary, setSummary] = useState<any | null>(null);
  const [loading, setLoading] = useState(false);
  const [selectedSeverity, setSelectedSeverity] = useState<string>("");
  const [selectedEventType, setSelectedEventType] = useState<string>("");
  const [searchQuery, setSearchQuery] = useState("");

  const loadTimeline = async () => {
    setLoading(true);
    try {
      const [evData, sumData] = await Promise.all([
        api.getTimelineEvents({
          projectId: selectedProject?.id,
          severity: selectedSeverity || undefined,
          eventType: selectedEventType || undefined,
          limit: 100,
        }),
        api.getTimelineSummary(selectedProject?.id),
      ]);
      setEvents(evData);
      setSummary(sumData);
    } catch (err: any) {
      addToast({ type: "critical", title: "Failed to Load Timeline", description: err.message });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadTimeline();
  }, [selectedProject?.id, selectedSeverity, selectedEventType]);

  const filteredEvents = (Array.isArray(events) ? events : []).filter((e) => {
    if (!searchQuery) return true;
    const q = (searchQuery || "").toLowerCase();
    return (
      (e?.title && e.title.toLowerCase().includes(q)) ||
      (e?.description && e.description.toLowerCase().includes(q)) ||
      (e?.actor && e.actor.toLowerCase().includes(q)) ||
      (e?.event_type && e.event_type.toLowerCase().includes(q))
    );
  });

  const getSeverityBadgeVariant = (severity: string): "critical" | "warning" | "success" | "neutral" | "primary" => {
    switch ((severity || "").toUpperCase()) {
      case "CRITICAL":
      case "HIGH":
        return "critical";
      case "WARNING":
        return "warning";
      case "INFO":
        return "success";
      default:
        return "neutral";
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header Banner */}
      <div className="relative overflow-hidden rounded-2xl bg-gradient-to-r from-slate-900 via-indigo-950 to-slate-900 border border-slate-800 p-6 sm:p-8 text-white shadow-xl">
        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="flex items-start gap-4 sm:gap-5">
            <div className="shrink-0 p-2.5 rounded-2xl bg-white/10 border border-white/20">
              <Icon3D name="timeline" size={48} />
            </div>
            <div>
              <div className="flex items-center gap-2.5 mb-1 flex-wrap">
                <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight">Security Investigation Timeline</h1>
                <Badge variant="primary" size="sm">Phase 13 Active</Badge>
              </div>
              <p className="text-slate-300 max-w-2xl text-xs sm:text-sm leading-relaxed">
                Chronological security event history consolidating continuous monitor triggers,
                manual probes, automated scans, and BAC regressions across application release cycles.
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Aggregate Event Telemetry */}
      {summary && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 sm:gap-4">
          <div className="p-4 rounded-xl bg-white border border-brand-border shadow-xs flex items-center justify-between">
            <div>
              <span className="text-[11px] text-slate-400 font-mono uppercase font-bold">Total Events</span>
              <p className="text-xl sm:text-2xl font-bold font-mono text-slate-900 mt-1">{summary.total_events || 0}</p>
            </div>
            <Clock className="w-5 h-5 text-brand-primary" />
          </div>

          <div className="p-4 rounded-xl bg-white border border-brand-border shadow-xs flex items-center justify-between">
            <div>
              <span className="text-[11px] text-rose-600 font-mono uppercase font-bold">Critical / High Alerts</span>
              <p className="text-xl sm:text-2xl font-bold font-mono text-rose-600 mt-1">
                {(summary.by_severity?.CRITICAL || 0) + (summary.by_severity?.HIGH || 0)}
              </p>
            </div>
            <AlertTriangle className="w-5 h-5 text-rose-500" />
          </div>

          <div className="p-4 rounded-xl bg-white border border-brand-border shadow-xs flex items-center justify-between">
            <div>
              <span className="text-[11px] text-amber-600 font-mono uppercase font-bold">Policy Warnings</span>
              <p className="text-xl sm:text-2xl font-bold font-mono text-amber-600 mt-1">{summary.by_severity?.WARNING || 0}</p>
            </div>
            <Shield className="w-5 h-5 text-amber-500" />
          </div>

          <div className="p-4 rounded-xl bg-white border border-brand-border shadow-xs flex items-center justify-between">
            <div>
              <span className="text-[11px] text-emerald-600 font-mono uppercase font-bold">Operational Audits</span>
              <p className="text-xl sm:text-2xl font-bold font-mono text-emerald-600 mt-1">{summary.by_severity?.INFO || 0}</p>
            </div>
            <CheckCircle2 className="w-5 h-5 text-emerald-500" />
          </div>
        </div>
      )}

      {/* Filter Toolbar */}
      <Card className="p-4">
        <div className="flex flex-col sm:flex-row items-center justify-between gap-3">
          <div className="relative w-full sm:w-72">
            <Search className="w-4 h-4 absolute left-3 top-2.5 text-slate-400" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search timeline..."
              className="w-full bg-slate-50 border border-slate-200 rounded-lg pl-9 pr-3 py-1.5 text-xs focus:outline-none focus:ring-1 focus:ring-brand-primary"
            >
            </input>
          </div>

          <div className="flex items-center gap-2.5 w-full sm:w-auto">
            <select
              value={selectedSeverity}
              onChange={(e) => setSelectedSeverity(e.target.value)}
              className="bg-slate-50 border border-slate-200 rounded-lg px-2.5 py-1.5 text-xs text-slate-700 font-medium focus:outline-none focus:ring-1 focus:ring-brand-primary"
            >
              <option value="">All Severities</option>
              <option value="CRITICAL">Critical</option>
              <option value="HIGH">High</option>
              <option value="WARNING">Warning</option>
              <option value="INFO">Info</option>
            </select>

            <select
              value={selectedEventType}
              onChange={(e) => setSelectedEventType(e.target.value)}
              className="bg-slate-50 border border-slate-200 rounded-lg px-2.5 py-1.5 text-xs text-slate-700 font-medium focus:outline-none focus:ring-1 focus:ring-brand-primary"
            >
              <option value="">All Event Types</option>
              <option value="principal_created">Principal Events</option>
              <option value="scenario_created">Scenario Events</option>
              <option value="monitor_triggered">Monitor Triggers</option>
              <option value="scan_initiated">Scan Initiated</option>
              <option value="regression_detected">Regressions</option>
            </select>
          </div>
        </div>
      </Card>

      {/* Chronological Timeline Stream */}
      {filteredEvents.length === 0 && !loading ? (
        <Card className="p-12 text-center">
          <div className="flex justify-center mb-4">
            <Icon3D name="findings" size="lg" />
          </div>
          <h3 className="text-base font-bold text-slate-800">No Events Match Query</h3>
          <p className="text-xs text-slate-400 max-w-sm mx-auto mt-1 leading-relaxed">
            Try adjusting your search query or severity filter to view more operational history.
          </p>
        </Card>
      ) : (
        <div className="relative pl-6 sm:pl-8 border-l-2 border-indigo-100 space-y-5">
          {filteredEvents.map((evt) => {
            const isAlert = evt.severity === "CRITICAL" || evt.severity === "HIGH";

            return (
              <div key={evt.id} className="relative group animate-fade-in">
                {/* Node Dot */}
                <div
                  className={`absolute -left-[31px] sm:-left-[39px] top-4 w-5 h-5 rounded-full flex items-center justify-center border-2 ${
                    isAlert
                      ? "bg-rose-50 border-rose-500 text-rose-500 shadow-xs"
                      : "bg-white border-brand-primary text-brand-primary shadow-xs"
                  }`}
                >
                  <span className="w-1.5 h-1.5 rounded-full bg-current" />
                </div>

                {/* Event Card */}
                <Card className={`p-4 transition-all hover:shadow-card ${isAlert ? "border-rose-200 bg-rose-50/20" : ""}`}>
                  <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-2.5">
                    <div className="space-y-1 min-w-0">
                      <div className="flex items-center gap-2 flex-wrap">
                        <span className="font-mono text-xs font-bold text-slate-900">
                          {evt.title}
                        </span>
                        <Badge variant={getSeverityBadgeVariant(evt.severity)} size="sm">
                          {evt.severity}
                        </Badge>
                        <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-slate-100 text-slate-600 font-semibold">
                          {evt.event_type}
                        </span>
                      </div>

                      <p className="text-xs text-slate-600 leading-relaxed font-sans">{evt.description}</p>
                    </div>

                    <div className="sm:text-right shrink-0">
                      <span className="text-[11px] text-slate-400 font-mono block">
                        {new Date(evt.created_at).toLocaleString()}
                      </span>
                      <span className="text-[10px] text-slate-500 font-mono flex items-center sm:justify-end gap-1 mt-0.5">
                        <User className="w-3 h-3 text-slate-400" />
                        {evt.actor || "system-engine"}
                      </span>
                    </div>
                  </div>

                  {/* Metadata Capsule */}
                  {evt.metadata && Object.keys(evt.metadata).length > 0 && (
                    <div className="mt-3 pt-2.5 border-t border-slate-100 flex flex-wrap items-center gap-3 text-[11px] font-mono text-slate-500">
                      {Object.entries(evt.metadata).map(([k, v]: any) => (
                        <div key={k} className="flex items-center gap-1">
                          <span className="text-slate-400">{k}:</span>
                          <span className="text-slate-700 font-semibold">{String(v)}</span>
                        </div>
                      ))}
                    </div>
                  )}
                </Card>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
