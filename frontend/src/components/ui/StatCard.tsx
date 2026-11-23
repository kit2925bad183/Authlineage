import React from "react";
import { LucideIcon, ArrowUpRight, ArrowDownRight, Minus } from "lucide-react";

export type TrendDirection = "up" | "down" | "neutral";

export interface TrendConfig {
  direction?: TrendDirection;
  label?: string;
  value?: string;
}

export interface StatCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  icon?: LucideIcon | React.ReactNode;
  trend?: TrendDirection | TrendConfig;
  trendValue?: string;
  trendLabel?: string;
  variant?: "default" | "primary" | "critical" | "warning" | "success" | "neutral";
  className?: string;
  onClick?: () => void;
}

export const StatCard: React.FC<StatCardProps> = ({
  title,
  value,
  subtitle,
  icon,
  trend,
  trendValue,
  trendLabel,
  variant = "default",
  className = "",
  onClick,
}) => {
  const normalizedVariant = variant === "neutral" ? "default" : variant;

  const iconColors = {
    default: "bg-brand-bg text-brand-muted",
    primary: "bg-brand-primary/10 text-brand-primary",
    critical: "bg-brand-critical/10 text-brand-critical",
    warning: "bg-brand-warning/10 text-brand-warning",
    success: "bg-brand-success/10 text-brand-success",
  }[normalizedVariant];

  const trendIcons = {
    up: ArrowUpRight,
    down: ArrowDownRight,
    neutral: Minus,
  };

  const trendColors = {
    up: "text-brand-success bg-brand-success/10 border-brand-success/20",
    down: "text-brand-critical bg-brand-critical/10 border-brand-critical/20",
    neutral: "text-brand-muted bg-brand-bg border-brand-border",
  };

  let direction: TrendDirection | undefined;
  let label = trendLabel;
  let val = trendValue;

  if (typeof trend === "string") {
    direction = trend;
  } else if (trend && typeof trend === "object") {
    direction = trend.direction || "neutral";
    label = trend.label || label;
    val = trend.value || val;
  }

  const TrendIcon = direction ? trendIcons[direction] : null;

  const renderIcon = () => {
    if (!icon) return null;
    if (React.isValidElement(icon)) return icon;
    const IconComponent = icon as LucideIcon;
    return <IconComponent className="w-5 h-5" />;
  };

  return (
    <div
      onClick={onClick}
      className={`bg-white rounded-xl border border-brand-border p-4.5 shadow-xs flex flex-col justify-between ${
        onClick ? "cursor-pointer hover:shadow-card hover:border-slate-300 transition-all" : ""
      } ${className}`}
    >
      <div className="flex items-center justify-between gap-3 mb-2">
        <span className="text-xs font-semibold text-brand-muted uppercase tracking-wider">
          {title}
        </span>
        {icon && (
          <div className={`w-9 h-9 rounded-lg flex items-center justify-center flex-shrink-0 ${iconColors}`}>
            {renderIcon()}
          </div>
        )}
      </div>

      <div className="mt-1">
        <div className="text-2xl font-bold font-mono text-brand-text tracking-tight truncate">
          {value}
        </div>

        {subtitle && <p className="text-xs text-brand-muted mt-0.5">{subtitle}</p>}
      </div>

      {(direction || label || val) && (
        <div className="mt-3 pt-2.5 border-t border-brand-border/60 flex items-center gap-2 text-xs">
          {direction && TrendIcon && (
            <span
              className={`inline-flex items-center gap-0.5 px-1.5 py-0.5 rounded text-[10px] font-mono font-bold border ${trendColors[direction]}`}
            >
              <TrendIcon className="w-3 h-3" />
              {val}
            </span>
          )}
          {label && <span className="text-[11px] text-brand-muted truncate">{label}</span>}
        </div>
      )}
    </div>
  );
};
