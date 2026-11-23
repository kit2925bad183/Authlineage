import React from "react";

export interface CardProps {
  children?: React.ReactNode;
  title?: string;
  subtitle?: string;
  action?: React.ReactNode;
  header?: React.ReactNode;
  footer?: React.ReactNode;
  padding?: "none" | "sm" | "md" | "lg";
  hoverable?: boolean;
  className?: string;
  onClick?: () => void;
}

export const Card: React.FC<CardProps> = ({
  children,
  title,
  subtitle,
  action,
  header,
  footer,
  padding = "md",
  hoverable = false,
  className = "",
  onClick,
}) => {
  const paddingStyles = {
    none: "",
    sm: "p-3",
    md: "p-4.5",
    lg: "p-6",
  }[padding];

  const hoverStyles = hoverable
    ? "transition-all duration-150 hover:border-slate-300 hover:shadow-card cursor-pointer"
    : "";

  const renderHeader = () => {
    if (header) {
      return (
        <div className="px-5 py-3.5 border-b border-brand-border flex items-center justify-between">
          {header}
        </div>
      );
    }
    if (title || subtitle || action) {
      return (
        <div className="px-5 py-3.5 border-b border-brand-border flex flex-wrap items-center justify-between gap-3">
          <div>
            {title && <h3 className="text-sm font-bold text-brand-text">{title}</h3>}
            {subtitle && <p className="text-xs text-brand-muted mt-0.5">{subtitle}</p>}
          </div>
          {action && <div className="flex items-center gap-2">{action}</div>}
        </div>
      );
    }
    return null;
  };

  return (
    <div
      onClick={onClick}
      className={`bg-white rounded-xl border border-brand-border shadow-xs ${hoverStyles} ${className}`}
    >
      {renderHeader()}

      {children && <div className={paddingStyles}>{children}</div>}

      {footer && (
        <div className="px-5 py-3 bg-brand-bg border-t border-brand-border rounded-b-xl">
          {footer}
        </div>
      )}
    </div>
  );
};
