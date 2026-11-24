import React from "react";

interface ComparisonBarProps {
  label: string;
  baselineLabel?: string;
  candidateLabel?: string;
  baselineVal?: number;
  candidateVal?: number;
  baseline?: number;
  candidate?: number;
  max?: number;
  unit?: string;
  inverseBetter?: boolean; // If true, lower is better (e.g. regressions, FPR)
}

export const ComparisonBar: React.FC<ComparisonBarProps> = ({
  label,
  baselineLabel = "Baseline",
  candidateLabel = "Candidate",
  baselineVal,
  candidateVal,
  baseline,
  candidate,
  unit = "",
  inverseBetter = false,
}) => {
  const bVal = baselineVal ?? baseline ?? 0;
  const cVal = candidateVal ?? candidate ?? 0;
  const max = Math.max(bVal, cVal, 1);
  const basePct = Math.round((bVal / max) * 100);
  const candPct = Math.round((cVal / max) * 100);

  const diff = cVal - bVal;
  const isBetter = inverseBetter ? diff < 0 : diff > 0;
  const isWorse = inverseBetter ? diff > 0 : diff < 0;

  return (
    <div className="p-3.5 bg-slate-50/70 border border-brand-border rounded-xl space-y-2">
      <div className="flex items-center justify-between text-xs">
        <span className="font-bold text-brand-navy">{label}</span>
        {diff !== 0 && (
          <span
            className={`font-mono font-bold text-[10px] px-1.5 py-0.5 rounded ${
              isBetter
                ? "bg-emerald-100 text-emerald-800"
                : isWorse
                ? "bg-rose-100 text-rose-800"
                : "bg-slate-100 text-slate-700"
            }`}
          >
            {diff > 0 ? `+${diff}` : diff} {unit}
          </span>
        )}
      </div>

      {/* Baseline Bar */}
      <div className="space-y-1">
        <div className="flex justify-between text-[11px] text-slate-500 font-medium">
          <span>{baselineLabel}</span>
          <span className="font-mono font-bold text-slate-700">{bVal} {unit}</span>
        </div>
        <div className="w-full h-2 bg-slate-200/70 rounded-full overflow-hidden">
          <div className="h-full bg-slate-400 rounded-full" style={{ width: `${basePct}%` }} />
        </div>
      </div>

      {/* Candidate Bar */}
      <div className="space-y-1">
        <div className="flex justify-between text-[11px] text-slate-500 font-medium">
          <span>{candidateLabel}</span>
          <span className="font-mono font-bold text-brand-primary">{cVal} {unit}</span>
        </div>
        <div className="w-full h-2 bg-slate-200/70 rounded-full overflow-hidden">
          <div
            className={`h-full rounded-full transition-all duration-500 ${
              isWorse ? "bg-rose-500" : isBetter ? "bg-emerald-500" : "bg-brand-primary"
            }`}
            style={{ width: `${candPct}%` }}
          />
        </div>
      </div>
    </div>
  );
};
