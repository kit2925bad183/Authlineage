import React from "react";

interface BrandLogoProps {
  variant?: "full" | "icon";
  size?: "sm" | "md" | "lg" | "xl";
  className?: string;
  isDark?: boolean;
}

export const BrandLogo: React.FC<BrandLogoProps> = ({
  variant = "full",
  size = "md",
  className = "",
  isDark = false,
}) => {
  const iconDimensions = {
    sm: "w-6 h-6",
    md: "w-8 h-8",
    lg: "w-10 h-10",
    xl: "w-12 h-12",
  }[size];

  const titleSize = {
    sm: "text-xs",
    md: "text-sm",
    lg: "text-base",
    xl: "text-lg",
  }[size];

  return (
    <div className={`flex items-center gap-2.5 select-none ${className}`}>
      {/* Precision Geometric Lineage Mark */}
      <div className={`${iconDimensions} flex-shrink-0 relative flex items-center justify-center`}>
        <svg
          viewBox="0 0 48 48"
          fill="none"
          xmlns="http://www.w3.org/2000/svg"
          className="w-full h-full drop-shadow-sm transition-transform duration-200 hover:scale-105"
        >
          <defs>
            <linearGradient id="bl-shield-bg" x1="24" y1="2" x2="24" y2="46" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="#1E293B" />
              <stop offset="100%" stopColor="#0F172A" />
            </linearGradient>
            <linearGradient id="bl-accent-flow" x1="12" y1="12" x2="36" y2="36" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="#38BDF8" />
              <stop offset="50%" stopColor="#3B82F6" />
              <stop offset="100%" stopColor="#10B981" />
            </linearGradient>
          </defs>

          {/* Outer Defense Shield */}
          <path
            d="M24 3L41 10V24C41 34.5 33.5 42.5 24 45C14.5 42.5 7 34.5 7 24V10L24 3Z"
            fill="url(#bl-shield-bg)"
            stroke={isDark ? "#475569" : "#334155"}
            strokeWidth="1.5"
            strokeLinejoin="round"
          />

          {/* Lineage Paths (A-L Monogram Geometric Invariant) */}
          <path
            d="M16 29L24 13L32 29"
            stroke="url(#bl-accent-flow)"
            strokeWidth="2.5"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <path
            d="M19 23H29"
            stroke="#38BDF8"
            strokeWidth="2"
            strokeLinecap="round"
            opacity="0.85"
          />
          <path
            d="M24 13V35"
            stroke="#10B981"
            strokeWidth="2"
            strokeLinecap="round"
            strokeDasharray="2 3"
          />

          {/* Identity & Verification Nodes */}
          <circle cx="24" cy="13" r="3.2" fill="#38BDF8" stroke="#FFFFFF" strokeWidth="1.5" />
          <circle cx="16" cy="29" r="2.8" fill="#0F172A" stroke="#38BDF8" strokeWidth="2" />
          <circle cx="32" cy="29" r="2.8" fill="#0F172A" stroke="#10B981" strokeWidth="2" />
          <circle cx="24" cy="35" r="2.2" fill="#10B981" stroke="#FFFFFF" strokeWidth="1" />

          {/* Invariant Checkmark */}
          <path
            d="M22 24L23.5 25.5L26.5 22.5"
            stroke="#FFFFFF"
            strokeWidth="1.4"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      </div>

      {variant === "full" && (
        <div className="flex flex-col">
          <div className="flex items-center gap-1.5">
            <span
              className={`font-black tracking-tight font-sans ${
                isDark ? "text-white" : "text-slate-900"
              } ${titleSize}`}
            >
              AUTHLINEAGE
            </span>
            <span className="text-[9px] font-bold tracking-wider uppercase px-1.5 py-0.2 rounded bg-indigo-50 text-indigo-700 border border-indigo-200">
              RC1
            </span>
          </div>
          <span className="text-[10px] text-slate-500 font-medium tracking-tight">
            Authorization Intelligence
          </span>
        </div>
      )}
    </div>
  );
};
