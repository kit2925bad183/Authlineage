import React, { useState, useEffect } from "react";
import {
  Clock,
  Filter,
  Shield,
  AlertTriangle,
  CheckCircle2,
  Activity,
  Layers,
  FileCode,
  UserCheck,
  RotateCw,
  Search,
  ChevronDown,
} from "lucide-react";
import { Project } from "../types";
import { api } from "../services/api";
import {
  Button,
  Card,
  Badge,
  Input,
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
      const [evts, sum] = await Promise.all([
        api.getTimelineEvents({
          projectId: selectedProject?.id,
          severity: selectedSeverity || undefined,
          eventType: selectedEventType || undefined,
          limit: 100,
        }),
        api.getTimelineSummary(selectedProject?.id),
      ]);
      setEvents(evts);
      setSummary(sum);
    } catch (err: any) {
      addToast({ type: "error", title: "Failed to Load Timeline", message: err.message });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadTimeline();
  }, [selectedProject?.id, selectedSeverity, selectedEventType]);

  const filteredEvents = events.filter((e) => {
    if (!searchQuery) return true;
    const q = searchQuery.toLowerCase();
    return (
      e.title?.toLowerCase().includes(q) ||
      e.description?.toLowerCase().includes(q) ||
      e.event_type?.toLowerCase().includes(q) ||
      e.actor?.toLowerCase().includes(q)
    );
  });

  const getEventIcon = (type: string, severity: string) => {
    if (severity === "CRITICAL" || severity === "HIGH") {
      return <AlertTriangle className="w-4 h-4 text-rose-500" />;
    }
    if (type.includes("principal")) {
      return <UserCheck className="w-4 h-4 text-indigo-500" />;
    }
    if (type.includes("monitor")) {
      return <Activity className="w-4 h-4 text-cyan-500" />;
    }
    if (type.includes("scenario")) {
      return <Layers className="w-4 h-4 text-purple-500" />;
    }
    return <Clock className="w-4 h-4 text-emerald-500" />;
  };

  const getSeverityBadgeVariant = (severity: string): "critical" | "warning" | "primary" => {
    switch (severity?.toUpperCase()) {
      case "CRITICAL":
        return "critical";
      case "HIGH":
        return "critical";
      case "WARNING":
        return "warning";
      case "INFO":
      default:
        return "primary";
    }
  };

  return (
    <div className="space-y-8 animate-fade-in">
      {/* Header Banner */}
      <div className="relative overflow-hidden rounded-3xl bg-gradient-to-r from-slate-900 via-indigo-950 to-slate-900 border border-slate-800 p-8 text-white shadow-2xl">
        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="flex items-start gap-5">
            <Icon3D name="findings" size={56} className="shadow-lg shadow-indigo-500/20" />
            <div>
              <div className="flex items-center gap-3 mb-1">
                <h1 className="text-3xl font-extrabold tracking-tight">Security Investigation Timeline</h1>
                <Badge variant="primary">Phase 13 Active</Badge>
              </div>
              <p className="text-slate-300 max-w-2xl text-sm leading-relaxed">
                Immutable, chronological provenance trail of all security scans, policy evolutions,
                authorization regressions, monitor triggers, and principal credential audits.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <Button
              variant="outline"
              size="md"
              onClick={loadTimeline}
              disabled={loading}
              className="text-white border-slate-700 hover:bg-slate-800"
            >
              <RotateCw className={`w-4 h-4 mr-2 ${loading ? "animate-spin" : ""}`} />
              Refresh Events
            </Button>
          </div>
        </div>
      </div>

      {/* Summary Metrics */}
      {summary && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
          <div className="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm flex items-center justify-between">
            <div>
              <span className="text-xs text-slate-400 font-medium">Total Events Recorded</span>
              <p className="text-2xl font-bold text-slate-900 dark:text-white mt-1">{summary.total_events}</p>
            </div>
            <Clock className="w-6 h-6 text-indigo-500" />
          </div>

          <div className="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm flex items-center justify-between">
            <div>
              <span className="text-xs text-rose-500 font-medium">Critical / High Alerts</span>
              <p className="text-2xl font-bold text-rose-600 mt-1">
                {(summary.by_severity?.CRITICAL || 0) + (summary.by_severity?.HIGH || 0)}
              </p>
            </div>
            <AlertTriangle className="w-6 h-6 text-rose-500" />
          </div>

          <div className="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm flex items-center justify-between">
            <div>
              <span className="text-xs text-amber-500 font-medium">Policy Warnings</span>
              <p className="text-2xl font-bold text-amber-600 mt-1">{summary.by_severity?.WARNING || 0}</p>
            </div>
            <Shield className="w-6 h-6 text-amber-500" />
          </div>

          <div className="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm flex items-center justify-between">
            <div>
              <span className="text-xs text-emerald-500 font-medium">Operational Audits</span>
              <p className="text-2xl font-bold text-emerald-600 mt-1">{summary.by_severity?.INFO || 0}</p>
            </div>
            <CheckCircle2 className="w-6 h-6 text-emerald-500" />
          </div>
        </div>
      )}

      {/* Filter Toolbar */}
      <Card className="p-4">
        <div className="flex flex-col sm:flex-row items-center justify-between gap-4">
          <div className="relative w-full sm:w-72">
            <Search className="w-4 h-4 absolute left-3 top-3 text-slate-400" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search timeline..."
              className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl pl-9 pr-3 py-2 text-xs focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>

          <div className="flex items-center gap-3 w-full sm:w-auto">
            <select
              value={selectedSeverity}
              onChange={(e) => setSelectedSeverity(e.target.value)}
              className="bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl px-3 py-2 text-xs text-slate-700 dark:text-slate-300"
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
              className="bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl px-3 py-2 text-xs text-slate-700 dark:text-slate-300"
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
          <Icon3D name="findings" size={64} className="mx-auto mb-4" />
          <h3 className="text-lg font-bold text-slate-800 dark:text-slate-200">No Events Match Query</h3>
          <p className="text-sm text-slate-400 max-w-sm mx-auto mt-1">
            Try adjusting your search query or severity filter to view more operational history.
          </p>
        </Card>
      ) : (
        <div className="relative pl-6 sm:pl-8 border-l-2 border-indigo-100 dark:border-indigo-950 space-y-6">
          {filteredEvents.map((evt) => {
            const isAlert = evt.severity === "CRITICAL" || evt.severity === "HIGH";

            return (
              <div key={evt.id} className="relative group animate-fade-in">
                {/* Node Dot */}
                <div
                  className={`absolute -left-[31px] sm:-left-[39px] top-4 w-6 h-6 rounded-full flex items-center justify-center border-2 ${
                    isAlert
                      ? "bg-rose-50 dark:bg-rose-950 border-rose-500 text-rose-500 shadow-md shadow-rose-500/30"
                      : "bg-white dark:bg-slate-900 border-indigo-500 text-indigo-500 shadow-md shadow-indigo-500/20"
                  }`}
                >
                  <span className="w-2 h-2 rounded-full bg-current" />
                </div>

                {/* Event Card */}
                <Card className="p-5 hover:shadow-md transition-all">
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-2">
                    <div className="flex items-center gap-3">
                      <span className="p-2 rounded-xl bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
                        {getEventIcon(evt.event_type, evt.severity)}
                      </span>
                      <div>
                        <h4 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
                          {evt.title}
                          <Badge variant={getSeverityBadgeVariant(evt.severity)} size="sm">
                            {evt.severity}
                          </Badge>
                        </h4>
                        <span className="text-[11px] font-mono text-slate-400">
                          {evt.event_type} &bull; Actor: <b>{evt.actor}</b>
                        </span>
                      </div>
                    </div>

                    <div className="text-right text-xs font-mono text-slate-400">
                      {evt.created_at?.slice(0, 19).replace("T", " ")} UTC
                    </div>
                  </div>

                  {evt.description && (
                    <p className="text-xs text-slate-600 dark:text-slate-300 mt-2 pl-11">
                      {evt.description}
                    </p>
                  )}

                  {evt.metadata && Object.keys(evt.metadata).length > 0 && (
                    <div className="mt-3 ml-11 p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-100 dark:border-slate-800 text-[11px] font-mono text-slate-500 dark:text-slate-400 flex flex-wrap gap-x-4 gap-y-1">
                      {Object.entries(evt.metadata).map(([k, v]: any) => (
                        <span key={k}>
                          <span className="text-slate-400">{k}:</span> <b className="text-slate-700 dark:text-slate-200">{String(v)}</b>
                        </span>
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

