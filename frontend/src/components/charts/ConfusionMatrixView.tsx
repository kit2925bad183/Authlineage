import React from "react";

interface ConfusionMatrixViewProps {
  tp: number;
  fp: number;
  fn: number;
  tn: number;
  title?: string;
  subtitle?: string;
  className?: string;
}

export const ConfusionMatrixView: React.FC<ConfusionMatrixViewProps> = ({
  tp,
  fp,
  fn,
  tn,
  title = "Empirical Confusion Matrix",
  subtitle = "Evaluated against ground-truth invariant violations",
  className = "",
}) => {
  const precision = tp + fp > 0 ? (tp / (tp + fp)) * 100 : 0;
  const recall = tp + fn > 0 ? (tp / (tp + fn)) * 100 : 0;
  const f1 = precision + recall > 0 ? (2 * precision * recall) / (precision + recall) : 0;

  return (
    <div className={`p-5 rounded-2xl bg-white border border-brand-border shadow-card ${className}`}>
      <div className="mb-4">
        <h3 className="text-sm font-bold text-brand-navy tracking-tight">{title}</h3>
        {subtitle && <p className="text-xs text-brand-text-muted mt-0.5">{subtitle}</p>}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6 items-center">
        {/* 2x2 Matrix Grid */}
        <div className="space-y-2 select-none">
          <div className="text-[11px] font-bold text-slate-400 uppercase tracking-wider text-center">
            Predicted Class (Engine Output)
          </div>

          <div className="flex gap-2">
            <div className="w-16 flex items-center justify-center text-[10px] font-bold text-slate-400 uppercase tracking-wider rotate-[-90deg]">
              Ground Truth
            </div>

            <div className="flex-1 grid grid-cols-2 gap-2 text-center font-mono">
              {/* TP Cell */}
              <div className="p-3.5 rounded-xl bg-emerald-50 border border-emerald-200">
                <span className="text-[10px] uppercase font-bold text-emerald-800 block">True Positive</span>
                <span className="text-xl font-bold text-emerald-950 mt-1 block">{tp}</span>
                <span className="text-[10px] text-emerald-600 block mt-0.5">Correct Regressions</span>
              </div>

              {/* FN Cell */}
              <div className="p-3.5 rounded-xl bg-rose-50 border border-rose-200">
                <span className="text-[10px] uppercase font-bold text-rose-800 block">False Negative</span>
                <span className="text-xl font-bold text-rose-950 mt-1 block">{fn}</span>
                <span className="text-[10px] text-rose-600 block mt-0.5">Missed Regressions</span>
              </div>

              {/* FP Cell */}
              <div className="p-3.5 rounded-xl bg-amber-50 border border-amber-200">
                <span className="text-[10px] uppercase font-bold text-amber-800 block">False Positive</span>
                <span className="text-xl font-bold text-amber-950 mt-1 block">{fp}</span>
                <span className="text-[10px] text-amber-600 block mt-0.5">Intended Alarm</span>
              </div>

              {/* TN Cell */}
              <div className="p-3.5 rounded-xl bg-blue-50 border border-blue-200">
                <span className="text-[10px] uppercase font-bold text-blue-800 block">True Negative</span>
                <span className="text-xl font-bold text-blue-950 mt-1 block">{tn}</span>
                <span className="text-[10px] text-blue-600 block mt-0.5">Safe Preserved</span>
              </div>
            </div>
          </div>
        </div>

        {/* Derived Statistical Scores */}
        <div className="space-y-3 p-4 rounded-xl bg-slate-50 border border-brand-border">
          <span className="text-xs font-bold text-brand-navy block">Derived Evaluation Metrics:</span>

          <div className="flex items-center justify-between text-xs">
            <span className="text-slate-600 font-medium">Precision (PPV):</span>
            <span className="font-mono font-bold text-emerald-700 bg-emerald-100/60 px-2 py-0.5 rounded">
              {precision.toFixed(1)}%
            </span>
          </div>

          <div className="flex items-center justify-between text-xs">
            <span className="text-slate-600 font-medium">Recall (Sensitivity):</span>
            <span className="font-mono font-bold text-blue-700 bg-blue-100/60 px-2 py-0.5 rounded">
              {recall.toFixed(1)}%
            </span>
          </div>

          <div className="flex items-center justify-between text-xs pt-2 border-t border-slate-200/60">
            <span className="text-brand-navy font-bold">Composite F1-Score:</span>
            <span className="font-mono font-bold text-base text-brand-primary">
              {f1.toFixed(1)}%
            </span>
          </div>
        </div>
      </div>
    </div>
  );
};

