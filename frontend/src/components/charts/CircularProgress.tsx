import React from "react";

interface CircularProgressProps {
  value: number; // 0 to 100
  size?: number; // pixel diameter
  strokeWidth?: number;
  variant?: "teal" | "blue" | "indigo" | "red" | "orange";
  label?: string;
  sublabel?: string;
  showPercent?: boolean;
}

const COLOR_VARIANTS = {
  teal: { stroke: "#20B49A", bg: "#DDF5EC", glow: "ring-glow-teal" },
  blue: { stroke: "#315EF6", bg: "#E7EEFF", glow: "ring-glow-blue" },
  indigo: { stroke: "#6856D9", bg: "#EEE9FF", glow: "" },
  red: { stroke: "#EF4444", bg: "#FFE7E8", glow: "ring-glow-red" },
  orange: { stroke: "#F59E0B", bg: "#FFF0DF", glow: "" },
};

export const CircularProgress: React.FC<CircularProgressProps> = ({
  value,
  size = 110,
  strokeWidth = 9,
  variant = "teal",
  label,
  sublabel,
  showPercent = true,
}) => {
  const clamped = Math.max(0, Math.min(100, Math.round(value)));
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (clamped / 100) * circumference;
  const colors = COLOR_VARIANTS[variant];

  return (
    <div className="flex flex-col items-center justify-center select-none">
      <div className="relative flex items-center justify-center" style={{ width: size, height: size }}>
        <svg width={size} height={size} className="rotate-[-90deg]">
          {/* Background Track */}
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            stroke={colors.bg}
            strokeWidth={strokeWidth}
            fill="transparent"
          />
          {/* Active Arc */}
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            stroke={colors.stroke}
            strokeWidth={strokeWidth}
            strokeDasharray={circumference}
            strokeDashoffset={strokeDashoffset}
            strokeLinecap="round"
            fill="transparent"
            className={`transition-all duration-700 ease-out ${colors.glow}`}
          />
        </svg>

        {/* Center Text */}
        <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
          {showPercent && (
            <span className="text-xl font-bold font-mono tracking-tight text-brand-navy">
              {clamped}%
            </span>
          )}
          {sublabel && (
            <span className="text-[10px] font-semibold text-brand-text-muted uppercase tracking-wider">
              {sublabel}
            </span>
          )}
        </div>
      </div>

      {label && (
        <span className="text-xs font-semibold text-brand-text mt-2 text-center">
          {label}
        </span>
      )}
    </div>
  );
};

