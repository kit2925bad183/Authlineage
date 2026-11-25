import React from "react";

export interface BarItem {
  label: string;
  sublabel?: string;
  value: number;
  total?: number;
  color?: string;
  badge?: string;
}

interface HorizontalBarChartProps {
  title?: string;
  subtitle?: string;
  items: BarItem[];
  maxVal?: number;
  className?: string;
}

export const HorizontalBarChart: React.FC<HorizontalBarChartProps> = ({
  title,
  subtitle,
  items,
  maxVal,
  className = "",
}) => {
  const computedMax = maxVal || Math.max(...items.map((i) => i.value), 1);

  return (
    <div className={`p-5 rounded-2xl bg-white border border-brand-border shadow-card ${className}`}>
      {title && (
        <div className="mb-4">
          <h3 className="text-sm font-bold text-brand-navy tracking-tight">{title}</h3>
          {subtitle && <p className="text-xs text-brand-text-muted mt-0.5">{subtitle}</p>}
        </div>
      )}

      <div className="space-y-3.5">
        {items.map((item, idx) => {
          const pct = Math.min(100, Math.round((item.value / computedMax) * 100));
          const barColor = item.color || "#315EF6";

          return (
            <div key={idx} className="space-y-1.5">
              <div className="flex items-center justify-between text-xs">
                <div className="flex items-center gap-2">
                  <span className="font-semibold text-brand-text">{item.label}</span>
                  {item.sublabel && (
                    <span className="text-[11px] text-brand-text-muted">({item.sublabel})</span>
                  )}
                  {item.badge && (
                    <span className="text-[10px] font-mono px-1.5 py-0.2 rounded bg-slate-100 text-slate-600 font-bold">
                      {item.badge}
                    </span>
                  )}
                </div>
                <div className="flex items-center gap-2 font-mono">
                  <span className="font-bold text-brand-navy">{item.value}</span>
                  {item.total !== undefined && (
                    <span className="text-slate-400">/ {item.total}</span>
                  )}
                  <span className="text-[11px] text-slate-500 font-medium w-8 text-right">
                    {pct}%
                  </span>
                </div>
              </div>

              {/* Bar track */}
              <div className="w-full h-2.5 bg-slate-100 rounded-full overflow-hidden">
                <div
                  className="h-full rounded-full transition-all duration-700 ease-out"
                  style={{
                    width: `${pct}%`,
                    backgroundColor: barColor,
                  }}
                />
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};

