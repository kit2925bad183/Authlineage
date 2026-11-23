import React from "react";
import { ChevronRight, Home } from "lucide-react";

export interface BreadcrumbItem {
  label: string;
  href?: string;
  active?: boolean;
  onClick?: () => void;
}

export interface BreadcrumbProps {
  items: BreadcrumbItem[];
  showHome?: boolean;
  onHomeClick?: () => void;
  className?: string;
}

export const Breadcrumb: React.FC<BreadcrumbProps> = ({
  items,
  showHome = true,
  onHomeClick,
  className = "",
}) => {
  return (
    <nav aria-label="Breadcrumb" className={`flex items-center gap-1.5 text-xs text-brand-text-muted ${className}`}>
      {showHome && (
        <button
          type="button"
          onClick={onHomeClick}
          aria-label="Home"
          className="hover:text-brand-text transition-colors p-0.5 rounded hover:bg-slate-100"
        >
          <Home className="w-3.5 h-3.5" />
        </button>
      )}

      {showHome && items.length > 0 && <ChevronRight className="w-3.5 h-3.5 text-slate-400 flex-shrink-0" />}

      {items.map((item, idx) => {
        const isLast = idx === items.length - 1;

        return (
          <React.Fragment key={idx}>
            {item.active || isLast ? (
              <span className="font-semibold text-brand-text" aria-current="page">
                {item.label}
              </span>
            ) : item.onClick ? (
              <button
                type="button"
                onClick={item.onClick}
                className="hover:text-brand-text transition-colors font-medium hover:underline"
              >
                {item.label}
              </button>
            ) : (
              <span className="font-medium text-slate-500">{item.label}</span>
            )}

            {!isLast && <ChevronRight className="w-3.5 h-3.5 text-slate-400 flex-shrink-0" />}
          </React.Fragment>
        );
      })}
    </nav>
  );
};

