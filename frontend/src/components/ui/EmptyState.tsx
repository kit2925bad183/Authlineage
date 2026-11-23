import React from "react";
import { LucideIcon, Inbox } from "lucide-react";
import { Button } from "./Button";

export interface EmptyStateProps {
  icon?: LucideIcon | React.ReactNode;
  title: string;
  description?: string;
  action?: React.ReactNode;
  actionLabel?: string;
  onAction?: () => void;
  className?: string;
}

export const EmptyState: React.FC<EmptyStateProps> = ({
  icon,
  title,
  description,
  action,
  actionLabel,
  onAction,
  className = "",
}) => {
  const renderIcon = () => {
    if (!icon) return <Inbox className="w-6 h-6" />;
    if (React.isValidElement(icon)) return icon;
    const IconComp = icon as LucideIcon;
    return <IconComp className="w-6 h-6" />;
  };

  return (
    <div
      className={`flex flex-col items-center justify-center p-8 text-center bg-white border border-dashed border-brand-border rounded-xl ${className}`}
    >
      <div className="w-12 h-12 rounded-full bg-brand-bg flex items-center justify-center text-brand-muted mb-3">
        {renderIcon()}
      </div>

      <h3 className="text-sm font-bold text-brand-text mb-1">{title}</h3>

      {description && (
        <p className="text-xs text-brand-muted max-w-sm mb-4 leading-relaxed">
          {description}
        </p>
      )}

      {action ? (
        <div>{action}</div>
      ) : actionLabel && onAction ? (
        <Button variant="primary" size="sm" onClick={onAction}>
          {actionLabel}
        </Button>
      ) : null}
    </div>
  );
};
