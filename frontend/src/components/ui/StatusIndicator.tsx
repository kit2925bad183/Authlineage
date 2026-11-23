import React from "react";

export interface StatusIndicatorProps {
  status: "healthy" | "warning" | "critical" | "offline" | "running";
  label?: string;
  size?: "sm" | "md";
  className?: string;
}

export const StatusIndicator: React.FC<StatusIndicatorProps> = ({
  status,
  label,
  size = "md",
  className = "",
}) => {
  const dotStyles = {
    healthy: "bg-emerald-500",
    warning: "bg-amber-500",
    critical: "bg-red-500",
    offline: "bg-slate-400",
    running: "bg-brand-primary animate-pulse",
  }[status];

  const dotSize = size === "sm" ? "w-1.5 h-1.5" : "w-2 h-2";

  return (
    <div className={`inline-flex items-center gap-1.5 select-none ${className}`}>
      <span className={`rounded-full ${dotSize} ${dotStyles} flex-shrink-0`} />
      {label && (
        <span className={`text-brand-text font-medium ${size === "sm" ? "text-xs" : "text-sm"}`}>
          {label}
        </span>
      )}
    </div>
  );
};

