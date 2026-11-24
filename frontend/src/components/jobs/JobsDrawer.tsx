import React, { useEffect, useState, useCallback } from "react";
import {
  Activity,
  CheckCircle2,
  AlertTriangle,
  Clock,
  XCircle,
  RefreshCw,
  Ban,
  Layers,
} from "lucide-react";
import { Drawer } from "../ui/Drawer";
import { Button } from "../ui/Button";
import { Badge } from "../ui/Badge";
import { api } from "../../services/api";
import { Job } from "../../types";
import { useToast } from "../ui/Toast";

interface JobsDrawerProps {
  isOpen: boolean;
  onClose: () => void;
}

export const JobsDrawer: React.FC<JobsDrawerProps> = ({ isOpen, onClose }) => {
  const { toast } = useToast();
  const [jobs, setJobs] = useState<Job[]>([]);
  const [loading, setLoading] = useState<boolean>(false);
  const [cancellingId, setCancellingId] = useState<string | null>(null);

  const fetchJobs = useCallback(async () => {
    try {
      const data = await api.getJobs();
      setJobs(data);
    } catch (err: any) {
      console.error("Failed to fetch jobs:", err);
    }
  }, []);

  useEffect(() => {
    if (isOpen) {
      setLoading(true);
      fetchJobs().finally(() => setLoading(false));

      // 3-second polling interval while drawer is open
      const interval = setInterval(fetchJobs, 3000);
      return () => clearInterval(interval);
    }
  }, [isOpen, fetchJobs]);

  const handleCancel = async (jobId: string) => {
    setCancellingId(jobId);
    try {
      await api.cancelJob(jobId);
      toast.success("Job Cancelled", `Cancelled background job ${jobId}`);
      await fetchJobs();
    } catch (err: any) {
      toast.error("Cancel Failed", err.message);
    } finally {
      setCancellingId(null);
    }
  };

  const getStatusBadge = (status: Job["status"]) => {
    switch (status) {
      case "SUCCEEDED":
        return <Badge variant="success" size="sm">SUCCEEDED</Badge>;
      case "RUNNING":
        return <Badge variant="primary" size="sm">RUNNING</Badge>;
      case "FAILED":
        return <Badge variant="critical" size="sm">FAILED</Badge>;
      case "CANCELLED":
        return <Badge variant="neutral" size="sm">CANCELLED</Badge>;
      default:
        return <Badge variant="warning" size="sm">QUEUED</Badge>;
    }
  };

  return (
    <Drawer
      isOpen={isOpen}
      onClose={onClose}
      title="Background Tasks & Jobs"
      width="md"
    >
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <span className="text-xs text-brand-text-muted">
            Asynchronous background workers ({jobs.length} jobs)
          </span>
          <Button
            variant="ghost"
            size="sm"
            icon={RefreshCw}
            loading={loading}
            onClick={fetchJobs}
          >
            Refresh
          </Button>
        </div>

        {jobs.length === 0 ? (
          <div className="text-center py-12 border border-dashed border-brand-border rounded-lg">
            <Layers className="w-8 h-8 text-slate-300 mx-auto mb-2" />
            <p className="text-xs text-brand-text-muted">No background jobs executed yet.</p>
          </div>
        ) : (
          <div className="space-y-3">
            {jobs.map((job) => {
              const isRunning = job.status === "RUNNING";
              const isQueued = job.status === "QUEUED";
              const progressPct = Math.round((job.progress || 0) * 100);

              return (
                <div
                  key={job.id}
                  className="p-3.5 bg-white border border-brand-border rounded-lg shadow-xs space-y-2.5 transition-all hover:border-slate-300"
                >
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="text-xs font-mono font-bold text-brand-text">{job.id}</span>
                        {getStatusBadge(job.status)}
                      </div>
                      <p className="text-[11px] text-slate-500 font-medium mt-0.5">
                        Type: <span className="font-semibold text-brand-text">{job.job_type}</span>
                      </p>
                    </div>

                    {(isRunning || isQueued) && (
                      <Button
                        variant="outline"
                        size="sm"
                        icon={Ban}
                        loading={cancellingId === job.id}
                        onClick={() => handleCancel(job.id)}
                        className="text-rose-600 hover:bg-rose-50 border-rose-200"
                      >
                        Cancel
                      </Button>
                    )}
                  </div>

                  {/* Progress Bar */}
                  {(isRunning || isQueued || job.status === "SUCCEEDED") && (
                    <div className="space-y-1">
                      <div className="flex justify-between text-[10px] text-slate-500 font-medium">
                        <span>{job.message || "Processing..."}</span>
                        <span>{progressPct}%</span>
                      </div>
                      <div className="w-full h-1.5 bg-slate-100 rounded-full overflow-hidden">
                        <div
                          className={`h-full transition-all duration-300 ${
                            job.status === "SUCCEEDED"
                              ? "bg-emerald-500"
                              : isRunning
                              ? "bg-brand-primary"
                              : "bg-amber-400"
                          }`}
                          style={{ width: `${progressPct}%` }}
                        />
                      </div>
                    </div>
                  )}

                  {job.error_message && (
                    <div className="p-2 bg-rose-50 border border-rose-100 rounded text-[11px] font-mono text-rose-700">
                      {job.error_message}
                    </div>
                  )}

                  <div className="flex items-center justify-between text-[10px] text-slate-400 pt-1 border-t border-slate-50">
                    <span>Started: {new Date(job.created_at).toLocaleTimeString()}</span>
                    {job.completed_at && (
                      <span>Completed: {new Date(job.completed_at).toLocaleTimeString()}</span>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </Drawer>
  );
};
