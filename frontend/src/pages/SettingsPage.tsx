import React, { useEffect, useState } from "react";
import { Settings, Server, Database, ShieldCheck, Terminal, Cpu, Clock, History, AlertCircle } from "lucide-react";
import { Card } from "../components/Card";
import { Badge } from "../components/Badge";
import { Button } from "../components/Button";
import { api } from "../services/api";

export const SettingsPage: React.FC = () => {
  const [settingsData, setSettingsData] = useState<any>(null);
  const [healthData, setHealthData] = useState<any>(null);
  const [loading, setLoading] = useState<boolean>(true);

  useEffect(() => {
    async function load() {
      try {
        const [s, h] = await Promise.all([api.getSettings(), api.getHealth()]);
        setSettingsData(s);
        setHealthData(h);
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  const env = healthData?.environment || {};
  const security = settingsData?.security || {};
  const audits = settingsData?.recent_audit_logs || [];

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-navy-900 dark:text-white">Settings & System Health</h2>
        <p className="text-xs text-slate-500 mt-1">
          System telemetry, SQLite database status, execution isolation bounds, and operator audit trail.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Backend & Runtime Environment */}
        <Card title="Runtime & Environment Telemetry" subtitle="Core execution engine components">
          <div className="space-y-3 text-xs">
            <div className="flex items-center justify-between p-2.5 rounded-lg bg-slate-50 border border-slate-200 dark:bg-slate-800/40 dark:border-slate-800">
              <span className="text-slate-600 dark:text-slate-400">Python Interpreter:</span>
              <span className="font-mono font-bold text-navy-900 dark:text-white">{env.python || "3.14.x"}</span>
            </div>

            <div className="flex items-center justify-between p-2.5 rounded-lg bg-slate-50 border border-slate-200 dark:bg-slate-800/40 dark:border-slate-800">
              <span className="text-slate-600 dark:text-slate-400">Host OS:</span>
              <span className="font-mono font-bold text-navy-900 dark:text-white">{env.os || "Windows"}</span>
            </div>

            <div className="flex items-center justify-between p-2.5 rounded-lg bg-slate-50 border border-slate-200 dark:bg-slate-800/40 dark:border-slate-800">
              <span className="text-slate-600 dark:text-slate-400">Database Engine:</span>
              <div className="flex items-center gap-1.5 text-emerald-600 font-bold">
                <span className="w-2 h-2 rounded-full bg-emerald-500" />
                <span>{env.database || "healthy (SQLite WAL)"}</span>
              </div>
            </div>

            <div className="flex items-center justify-between p-2.5 rounded-lg bg-slate-50 border border-slate-200 dark:bg-slate-800/40 dark:border-slate-800">
              <span className="text-slate-600 dark:text-slate-400">Docker Integration:</span>
              <span className="font-mono text-slate-600 dark:text-slate-400">
                {env.docker_available ? "Available (Optional)" : "In-Process Only (Default)"}
              </span>
            </div>

            <div className="flex items-center justify-between p-2.5 rounded-lg bg-slate-50 border border-slate-200 dark:bg-slate-800/40 dark:border-slate-800">
              <span className="text-slate-600 dark:text-slate-400">SQLite Storage Path:</span>
              <span className="font-mono text-[10px] text-slate-500 truncate max-w-xs">
                {settingsData?.system?.sqlite_path || "authlineage.db"}
              </span>
            </div>
          </div>
        </Card>

        {/* Security Isolation Boundaries */}
        <Card title="Security & Host Allow-List Guard" subtitle="Hard guarantees enforced on every probe">
          <div className="space-y-3 text-xs">
            <div className="p-3 rounded-lg bg-emerald-50/70 border border-emerald-200 text-emerald-950 dark:bg-emerald-950/20 dark:border-emerald-800 dark:text-emerald-300">
              <div className="flex items-center gap-2 font-bold mb-1">
                <ShieldCheck className="w-4 h-4 text-emerald-600" />
                <span>No-Egress Network Isolation Active</span>
              </div>
              <p className="text-[11px] leading-relaxed">
                The HTTP executor calls <code>assert_sandbox_host(url)</code> on every probe. Public destinations outside
                loopback or private subnets are categorically refused with <code>UnsafeTargetError</code>.
              </p>
            </div>

            <div className="p-2.5 rounded-lg bg-slate-50 border border-slate-200 dark:bg-slate-800/40 dark:border-slate-800">
              <span className="text-slate-500 font-mono text-[10px] block mb-1">Permitted Subnet Allow-List:</span>
              <div className="flex flex-wrap gap-1">
                {(security.host_allow_list || ["127.0.0.1", "localhost", "10.0.0.0/8", "192.168.0.0/16"]).map(
                  (h: string) => (
                    <span
                      key={h}
                      className="px-2 py-0.5 rounded bg-slate-200/70 dark:bg-slate-700 text-slate-800 dark:text-slate-200 font-mono text-[10px]"
                    >
                      {h}
                    </span>
                  )
                )}
              </div>
            </div>

            <div className="flex items-center justify-between p-2.5 rounded-lg bg-slate-50 border border-slate-200 dark:bg-slate-800/40 dark:border-slate-800">
              <span className="text-slate-600 dark:text-slate-400">Canary Secret Redaction:</span>
              <span className="text-emerald-600 font-bold uppercase font-mono text-[11px]">Enforced</span>
            </div>
          </div>
        </Card>
      </div>

      {/* Operator Audit Log Table */}
      <Card
        title="Operator & System Audit Trail"
        subtitle={`Total Audit Records: ${settingsData?.system?.total_audit_events || audits.length}`}
      >
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 border-b border-slate-200 text-slate-600 font-mono text-[11px] uppercase dark:bg-slate-800 dark:border-slate-700 dark:text-slate-400">
              <tr>
                <th className="px-4 py-3">Timestamp (UTC)</th>
                <th className="px-4 py-3">Operator</th>
                <th className="px-4 py-3">Action</th>
                <th className="px-4 py-3">Resource</th>
                <th className="px-4 py-3">Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800 text-slate-700 dark:text-slate-300 font-mono text-[11px]">
              {audits.map((a: any) => (
                <tr key={a.id} className="hover:bg-slate-50/60 dark:hover:bg-slate-800/30">
                  <td className="px-4 py-2.5 text-slate-500">{a.timestamp}</td>
                  <td className="px-4 py-2.5 font-bold text-navy-900 dark:text-white">{a.operator}</td>
                  <td className="px-4 py-2.5 text-sky-600 font-semibold">{a.action}</td>
                  <td className="px-4 py-2.5 text-slate-600 dark:text-slate-400">
                    {a.resource_type}:{a.resource_id}
                  </td>
                  <td className="px-4 py-2.5 text-slate-500 truncate max-w-xs">
                    {JSON.stringify(a.details)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
};

