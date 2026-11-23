import React from "react";
import { Info, CheckCircle2, AlertTriangle, AlertCircle } from "lucide-react";

export interface AlertProps {
  variant?: "info" | "success" | "warning" | "critical";
  title?: string;
  description?: string;
  children?: React.ReactNode;
  className?: string;
}

export const Alert: React.FC<AlertProps> = ({
  variant = "info",
  title,
  description,
  children,
  className = "",
}) => {
  const icons = {
    info: Info,
    success: CheckCircle2,
    warning: AlertTriangle,
    critical: AlertCircle,
  };

  const styles = {
    info: "bg-brand-primary/5 border-brand-primary/20 text-brand-primary",
    success: "bg-brand-success/5 border-brand-success/20 text-brand-success",
    warning: "bg-brand-warning/5 border-brand-warning/20 text-brand-warning",
    critical: "bg-brand-critical/5 border-brand-critical/20 text-brand-critical",
  }[variant];

  const iconColors = {
    info: "text-brand-primary",
    success: "text-brand-success",
    warning: "text-brand-warning",
    critical: "text-brand-critical",
  }[variant];

  const Icon = icons[variant];
  const content = description || children;

  return (
    <div className={`flex items-start gap-3 p-3.5 rounded-xl border text-xs ${styles} ${className}`}>
      <Icon className={`w-4.5 h-4.5 flex-shrink-0 mt-0.5 ${iconColors}`} />
      <div className="flex-1">
        {title && <h5 className="font-bold mb-0.5 text-brand-text">{title}</h5>}
        {content && <div className="leading-relaxed opacity-95 text-brand-muted">{content}</div>}
      </div>
    </div>
  );
};
