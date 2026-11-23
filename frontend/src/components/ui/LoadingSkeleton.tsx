import React from "react";

export interface LoadingSkeletonProps {
  variant?: "text" | "card" | "table" | "stat";
  count?: number;
  className?: string;
}

export const LoadingSkeleton: React.FC<LoadingSkeletonProps> = ({
  variant = "text",
  count = 1,
  className = "",
}) => {
  const items = Array.from({ length: count });

  if (variant === "card") {
    return (
      <div className={`space-y-4 ${className}`}>
        {items.map((_, i) => (
          <div key={i} className="bg-white rounded-lg border border-brand-border p-4.5 animate-pulse">
            <div className="flex items-center justify-between mb-3">
              <div className="h-4 bg-slate-200 rounded w-1/3" />
              <div className="h-6 w-16 bg-slate-200 rounded" />
            </div>
            <div className="space-y-2">
              <div className="h-3 bg-slate-100 rounded w-full" />
              <div className="h-3 bg-slate-100 rounded w-4/5" />
            </div>
          </div>
        ))}
      </div>
    );
  }

  if (variant === "stat") {
    return (
      <div className={`grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 ${className}`}>
        {items.map((_, i) => (
          <div key={i} className="bg-white rounded-lg border border-brand-border p-4 animate-pulse">
            <div className="flex items-center justify-between mb-2">
              <div className="h-3 bg-slate-200 rounded w-1/2" />
              <div className="h-8 w-8 bg-slate-200 rounded-md" />
            </div>
            <div className="h-7 bg-slate-200 rounded w-1/3 mb-1" />
            <div className="h-3 bg-slate-100 rounded w-3/4" />
          </div>
        ))}
      </div>
    );
  }

  if (variant === "table") {
    return (
      <div className={`bg-white rounded-lg border border-brand-border overflow-hidden animate-pulse ${className}`}>
        <div className="h-10 bg-slate-100 border-b border-brand-border" />
        <div className="divide-y divide-slate-100">
          {items.map((_, i) => (
            <div key={i} className="h-12 px-4 flex items-center gap-4">
              <div className="h-4 bg-slate-200 rounded w-1/6" />
              <div className="h-4 bg-slate-100 rounded w-2/5" />
              <div className="h-4 bg-slate-200 rounded w-1/8 ml-auto" />
            </div>
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className={`space-y-2.5 ${className}`}>
      {items.map((_, i) => (
        <div key={i} className="h-4 bg-slate-200 rounded animate-pulse w-full" />
      ))}
    </div>
  );
};

