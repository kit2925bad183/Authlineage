import React from "react";

export interface BadgeProps {
  children: React.ReactNode;
  variant?:
    | "primary"
    | "secondary"
    | "success"
    | "warning"
    | "critical"
    | "neutral"
    | "outline"
    | "subtle";
  size?: "xs" | "sm" | "md";
  className?: string;
}

export const Badge: React.FC<BadgeProps> = ({
  children,
  variant = "neutral",
  size = "sm",
  className = "",
}) => {
  const variantStyles = {
    primary: "bg-brand-primary/10 text-brand-primary border-brand-primary/20",
    secondary: "bg-brand-secondary/10 text-brand-secondary border-brand-secondary/20",
    success: "bg-brand-success/10 text-brand-success border-brand-success/20",
    warning: "bg-brand-warning/10 text-brand-warning border-brand-warning/20",
    critical: "bg-brand-critical/10 text-brand-critical border-brand-critical/20",
    neutral: "bg-brand-bg text-brand-text border-brand-border",
    outline: "bg-white text-brand-muted border-brand-border",
    subtle: "bg-brand-bg text-brand-muted border-brand-border",
  }[variant];

  const sizeStyles = {
    xs: "text-[10px] px-1.5 py-0.2 gap-1 font-semibold",
    sm: "text-[11px] px-2 py-0.5 gap-1 font-medium",
    md: "text-xs px-2.5 py-1 gap-1.5 font-medium",
  }[size];

  return (
    <span
      className={`inline-flex items-center rounded-md border select-none transition-colors ${variantStyles} ${sizeStyles} ${className}`}
    >
      {children}
    </span>
  );
};
