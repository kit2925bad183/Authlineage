import React from "react";

export interface RadialRing {
  label: string;
  value: number; // 0 to 100
  color: string;
}

interface RadialMetricProps {
  title: string;
  subtitle?: string;
  rings: RadialRing[];
  centerValue?: string | number;
  centerSubtitle?: string;
  size?: number;
  className?: string;
}

export const RadialMetric: React.FC<RadialMetricProps> = ({
  title,
  subtitle,
  rings,
  centerValue,
  centerSubtitle,
  size = 190,
  className = "",
}) => {
  const strokeWidth = 10;
  const gap = 4;
  const center = size / 2;

  return (
    <div className={`p-5 rounded-2xl bg-white border border-brand-border shadow-card ${className}`}>
      <div className="mb-4">
        <h3 className="text-sm font-bold text-brand-navy tracking-tight">{title}</h3>
        {subtitle && <p className="text-xs text-brand-text-muted mt-0.5">{subtitle}</p>}
      </div>

      <div className="flex flex-col sm:flex-row items-center justify-between gap-6">
        <div className="relative flex items-center justify-center shrink-0" style={{ width: size, height: size }}>
          <svg width={size} height={size} className="rotate-[-90deg]">
            {rings.map((ring, idx) => {
              const radius = center - strokeWidth / 2 - idx * (strokeWidth + gap);
              const circumference = 2 * Math.PI * radius;
              const fraction = Math.max(0, Math.min(100, ring.value)) / 100;
              const strokeDashoffset = circumference - fraction * circumference;

              return (
                <React.Fragment key={idx}>
                  {/* Track */}
                  <circle
                    cx={center}
                    cy={center}
                    r={radius}
                    stroke="#F1F5F9"
                    strokeWidth={strokeWidth}
                    fill="transparent"
                  />
                  {/* Active Segment */}
                  <circle
                    cx={center}
                    cy={center}
                    r={radius}
                    stroke={ring.color}
                    strokeWidth={strokeWidth}
                    strokeDasharray={circumference}
                    strokeDashoffset={strokeDashoffset}
                    strokeLinecap="round"
                    fill="transparent"
                    className="transition-all duration-700 ease-out"
                  />
                </React.Fragment>
              );
            })}
          </svg>

          {/* Center Text */}
          <div className="absolute inset-0 flex flex-col items-center justify-center text-center pointer-events-none">
            {centerValue !== undefined && (
              <span className="text-2xl font-bold font-mono text-brand-navy">{centerValue}</span>
            )}
            {centerSubtitle && (
              <span className="text-[10px] font-bold uppercase tracking-wider text-brand-text-muted">
                {centerSubtitle}
              </span>
            )}
          </div>
        </div>

        {/* Legend */}
        <div className="flex-1 w-full space-y-2">
          {rings.map((ring, idx) => (
            <div key={idx} className="flex items-center justify-between p-2 rounded-lg bg-slate-50 text-xs">
              <div className="flex items-center gap-2">
                <span className="w-2.5 h-2.5 rounded-full shrink-0" style={{ backgroundColor: ring.color }} />
                <span className="font-semibold text-brand-text">{ring.label}</span>
              </div>
              <span className="font-mono font-bold text-brand-navy">{ring.value}%</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

