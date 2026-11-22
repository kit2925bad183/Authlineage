import React from "react";

interface BadgeProps {
  children: React.ReactNode;
  variant?: "safe" | "regression" | "intended" | "uncertain" | "neutral" | "info" | "method";
  size?: "sm" | "md";
}

export const Badge: React.FC<BadgeProps> = ({ children, variant = "neutral", size = "md" }) => {
  const sizeClasses = size === "sm" ? "px-2 py-0.5 text-xs font-semibold" : "px-2.5 py-1 text-xs font-semibold";

  const variantClasses = {
    safe: "bg-emerald-50 text-emerald-700 border border-emerald-200 dark:bg-emerald-950/40 dark:text-emerald-400 dark:border-emerald-800",
    regression: "bg-rose-50 text-rose-700 border border-rose-200 dark:bg-rose-950/40 dark:text-rose-400 dark:border-rose-800",
    intended: "bg-blue-50 text-blue-700 border border-blue-200 dark:bg-blue-950/40 dark:text-blue-400 dark:border-blue-800",
    uncertain: "bg-amber-50 text-amber-700 border border-amber-200 dark:bg-amber-950/40 dark:text-amber-400 dark:border-amber-800",
    neutral: "bg-slate-100 text-slate-700 border border-slate-200 dark:bg-slate-800 dark:text-slate-300 dark:border-slate-700",
    info: "bg-sky-50 text-sky-700 border border-sky-200 dark:bg-sky-950/40 dark:text-sky-400 dark:border-sky-800",
    method: "bg-indigo-50 text-indigo-700 border border-indigo-200 font-mono text-xs dark:bg-indigo-950/40 dark:text-indigo-400 dark:border-indigo-800",
  }[variant];

  return (
    <span className={`inline-flex items-center rounded-md font-medium tracking-tight ${sizeClasses} ${variantClasses}`}>
      {children}
    </span>
  );
};

