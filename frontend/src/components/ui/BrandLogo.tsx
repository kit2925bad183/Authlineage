import React from "react";

interface BrandLogoProps {
  variant?: "full" | "icon";
  size?: "sm" | "md" | "lg";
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
  }[size];

  const textSize = {
    sm: "text-xs",
    md: "text-sm",
    lg: "text-base",
  }[size];

  return (
    <div className={`flex items-center gap-2.5 select-none ${className}`}>
      {/* Dynamic Security Lineage Mark */}
      <div className={`${iconDimensions} flex-shrink-0 relative flex items-center justify-center`}>
        <svg
          viewBox="0 0 36 36"
          fill="none"
          xmlns="http://www.w3.org/2000/svg"
          className="w-full h-full drop-shadow-xs"
        >
          {/* Outer Protective Boundary Shield (Hexagon / Shield) */}
          <path
            d="M18 2L32 8V18C32 26.5 25.5 32.5 18 34.5C10.5 32.5 4 26.5 4 18V8L18 2Z"
            fill="url(#shield-gradient)"
            stroke="#2448C7"
            strokeWidth="1.5"
            strokeLinejoin="round"
          />

          {/* Interconnected Route Nodes Lineage */}
          <line x1="11" y1="21" x2="18" y2="13" stroke="#FFFFFF" strokeWidth="1.8" strokeLinecap="round" opacity="0.9" />
          <line x1="18" y1="13" x2="25" y2="19" stroke="#FFFFFF" strokeWidth="1.8" strokeLinecap="round" opacity="0.9" />

          {/* Route Nodes */}
          <circle cx="11" cy="21" r="2.5" fill="#EEF2FF" stroke="#315EF6" strokeWidth="1.5" />
          <circle cx="18" cy="13" r="3" fill="#FFFFFF" stroke="#315EF6" strokeWidth="1.8" />
          <circle cx="25" cy="19" r="2.5" fill="#EEF2FF" stroke="#315EF6" strokeWidth="1.5" />

          {/* Central Verification Check Emblem */}
          <path
            d="M14.5 25.5L17 28L22 23"
            stroke="#159B72"
            strokeWidth="2.2"
            strokeLinecap="round"
            strokeLinejoin="round"
          />

          <defs>
            <linearGradient id="shield-gradient" x1="18" y1="2" x2="18" y2="34.5" gradientUnits="userSpaceOnUse">
              <stop stopColor="#315EF6" />
              <stop offset="1" stopColor="#1E3EA8" />
            </linearGradient>
          </defs>
        </svg>
      </div>

      {variant === "full" && (
        <div className="flex flex-col">
          <div className="flex items-center gap-1.5">
            <span
              className={`font-bold tracking-tight ${
                isDark ? "text-white" : "text-brand-text"
              } ${textSize}`}
            >
              AUTHLINEAGE
            </span>
            <span className="text-[9px] font-bold tracking-wider uppercase px-1.5 py-0.5 rounded-sm bg-brand-primary-light text-brand-primary border border-brand-border-focus/40">
              PRO
            </span>
          </div>
          <span className="text-[10px] text-brand-text-muted font-medium tracking-tight">
            Authorization Intelligence
          </span>
        </div>
      )}
    </div>
  );
};

