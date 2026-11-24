import React from "react";

export type Icon3DName =
  | "dashboard"
  | "shield"
  | "applications"
  | "releases"
  | "routes"
  | "triage"
  | "timeline"
  | "findings"
  | "evidence"
  | "experiments"
  | "integrations"
  | "reports"
  | "bell"
  | "settings"
  | "analysis"
  | "database"
  | "code"
  | "sparkle";

export interface Icon3DProps {
  name: Icon3DName;
  size?: "sm" | "md" | "lg" | "xl" | number;
  className?: string;
  style?: React.CSSProperties;
}

const SIZE_MAP: Record<string, string> = {
  sm: "w-6 h-6",
  md: "w-10 h-10",
  lg: "w-14 h-14",
  xl: "w-20 h-20",
};

const renderIconSvg = (name: Icon3DName) => {
  switch (name) {
    case "dashboard":
      return (
        <svg viewBox="0 0 64 64" fill="none" className="w-full h-full">
          <defs>
            <linearGradient id="db-grad-1" x1="8" y1="12" x2="32" y2="44" gradientUnits="userSpaceOnUse">
              <stop stopColor="#315EF6" />
              <stop offset="1" stopColor="#17243B" />
            </linearGradient>
            <linearGradient id="db-grad-2" x1="28" y1="20" x2="56" y2="56" gradientUnits="userSpaceOnUse">
              <stop stopColor="#6856D9" />
              <stop offset="1" stopColor="#20B49A" />
            </linearGradient>
            <filter id="db-shadow" x="0" y="4" width="64" height="60" filterUnits="userSpaceOnUse">
              <feDropShadow dx="0" dy="4" stdDeviation="4" floodColor="#17243B" floodOpacity="0.18" />
            </filter>
          </defs>
          <g filter="url(#db-shadow)">
            <rect x="8" y="14" width="28" height="38" rx="8" fill="url(#db-grad-1)" />
            <rect x="24" y="22" width="32" height="30" rx="8" fill="url(#db-grad-2)" />
            <rect x="28" y="26" width="24" height="4" rx="2" fill="#FFFFFF" fillOpacity="0.6" />
            <rect x="28" y="34" width="16" height="4" rx="2" fill="#FFFFFF" fillOpacity="0.4" />
            <circle cx="44" cy="43" r="5" fill="#FFFFFF" fillOpacity="0.9" />
            <rect x="14" y="24" width="6" height="18" rx="3" fill="#FFFFFF" fillOpacity="0.3" />
            <rect x="14" y="32" width="6" height="10" rx="3" fill="#20B49A" />
          </g>
        </svg>
      );

    case "shield":
      return (
        <svg viewBox="0 0 64 64" fill="none" className="w-full h-full">
          <defs>
            <linearGradient id="sh-left" x1="12" y1="8" x2="32" y2="56" gradientUnits="userSpaceOnUse">
              <stop stopColor="#315EF6" />
              <stop offset="1" stopColor="#1B3CB3" />
            </linearGradient>
            <linearGradient id="sh-right" x1="32" y1="8" x2="52" y2="56" gradientUnits="userSpaceOnUse">
              <stop stopColor="#6856D9" />
              <stop offset="1" stopColor="#20B49A" />
            </linearGradient>
            <linearGradient id="sh-crest" x1="24" y1="20" x2="40" y2="40" gradientUnits="userSpaceOnUse">
              <stop stopColor="#FFFFFF" />
              <stop offset="1" stopColor="#E0E7FF" />
            </linearGradient>
            <filter id="sh-shadow" x="4" y="4" width="56" height="58" filterUnits="userSpaceOnUse">
              <feDropShadow dx="0" dy="6" stdDeviation="5" floodColor="#315EF6" floodOpacity="0.25" />
            </filter>
          </defs>
          <g filter="url(#sh-shadow)">
            <path d="M32 8L14 16C14 36 22 49 32 56V8Z" fill="url(#sh-left)" />
            <path d="M32 8L50 16C50 36 42 49 32 56V8Z" fill="url(#sh-right)" />
            <path d="M16 17L32 10L48 17" stroke="#FFFFFF" strokeWidth="2" strokeLinecap="round" strokeOpacity="0.7" />
            <path d="M25 32L30 37L40 26" stroke="url(#sh-crest)" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round" />
          </g>
        </svg>
      );

    case "applications":
      return (
        <svg viewBox="0 0 64 64" fill="none" className="w-full h-full">
          <defs>
            <linearGradient id="app-cube-top" x1="16" y1="12" x2="48" y2="28" gradientUnits="userSpaceOnUse">
              <stop stopColor="#6856D9" />
              <stop offset="1" stopColor="#8E7DF2" />
            </linearGradient>
            <linearGradient id="app-cube-left" x1="10" y1="28" x2="32" y2="56" gradientUnits="userSpaceOnUse">
              <stop stopColor="#315EF6" />
              <stop offset="1" stopColor="#17243B" />
            </linearGradient>
            <linearGradient id="app-cube-right" x1="32" y1="28" x2="54" y2="56" gradientUnits="userSpaceOnUse">
              <stop stopColor="#20B49A" />
              <stop offset="1" stopColor="#15826F" />
            </linearGradient>
            <filter id="app-shadow" x="4" y="8" width="56" height="52" filterUnits="userSpaceOnUse">
              <feDropShadow dx="0" dy="5" stdDeviation="4" floodColor="#17243B" floodOpacity="0.18" />
            </filter>
          </defs>
          <g filter="url(#app-shadow)">
            <path d="M32 12L52 23L32 34L12 23L32 12Z" fill="url(#app-cube-top)" />
            <path d="M12 23L32 34V54L12 43V23Z" fill="url(#app-cube-left)" />
            <path d="M32 34L52 23V43L32 54V34Z" fill="url(#app-cube-right)" />
            <path d="M26 21L23 23L26 25M38 21L41 23L38 25" stroke="#FFFFFF" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
          </g>
        </svg>
      );

    case "releases":
      return (
        <svg viewBox="0 0 64 64" fill="none" className="w-full h-full">
          <defs>
            <linearGradient id="rel-ring" x1="10" y1="12" x2="54" y2="52" gradientUnits="userSpaceOnUse">
              <stop stopColor="#20B49A" />
              <stop offset="1" stopColor="#315EF6" />
            </linearGradient>
            <filter id="rel-shadow" x="6" y="8" width="52" height="52" filterUnits="userSpaceOnUse">
              <feDropShadow dx="0" dy="4" stdDeviation="4" floodColor="#20B49A" floodOpacity="0.25" />
            </filter>
          </defs>
          <g filter="url(#rel-shadow)">
            <path d="M18 16V48" stroke="#CBD5E1" strokeWidth="6" strokeLinecap="round" />
            <path d="M18 32C28 32 34 22 46 22" stroke="url(#rel-ring)" strokeWidth="6" strokeLinecap="round" />
            <circle cx="18" cy="18" r="7" fill="#315EF6" stroke="#FFFFFF" strokeWidth="2.5" />
            <circle cx="18" cy="46" r="7" fill="#17243B" stroke="#FFFFFF" strokeWidth="2.5" />
            <circle cx="46" cy="22" r="9" fill="#20B49A" stroke="#FFFFFF" strokeWidth="3" />
            <circle cx="46" cy="22" r="3.5" fill="#FFFFFF" />
          </g>
        </svg>
      );

    case "routes":
      return (
        <svg viewBox="0 0 64 64" fill="none" className="w-full h-full">
          <defs>
            <linearGradient id="rt-grad" x1="12" y1="12" x2="52" y2="52" gradientUnits="userSpaceOnUse">
              <stop stopColor="#315EF6" />
              <stop offset="0.5" stopColor="#6856D9" />
              <stop offset="1" stopColor="#20B49A" />
            </linearGradient>
            <filter id="rt-shadow" x="6" y="8" width="52" height="52" filterUnits="userSpaceOnUse">
              <feDropShadow dx="0" dy="4" stdDeviation="4" floodColor="#315EF6" floodOpacity="0.2" />
            </filter>
          </defs>
          <g filter="url(#rt-shadow)">
            <path d="M16 46L32 18L48 46" stroke="url(#rt-grad)" strokeWidth="5" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M22 36H42" stroke="url(#rt-grad)" strokeWidth="4" strokeLinecap="round" />
            <circle cx="32" cy="18" r="8" fill="#315EF6" stroke="#FFFFFF" strokeWidth="2.5" />
            <circle cx="16" cy="46" r="7" fill="#6856D9" stroke="#FFFFFF" strokeWidth="2.5" />
            <circle cx="48" cy="46" r="7" fill="#20B49A" stroke="#FFFFFF" strokeWidth="2.5" />
            <circle cx="32" cy="18" r="3" fill="#FFFFFF" />
          </g>
        </svg>
      );

    case "triage":
      return (
        <svg viewBox="0 0 64 64" fill="none" className="w-full h-full">
          <defs>
            <linearGradient id="tr-pillar" x1="30" y1="12" x2="34" y2="52" gradientUnits="userSpaceOnUse">
              <stop stopColor="#17243B" />
              <stop offset="1" stopColor="#334E68" />
            </linearGradient>
            <linearGradient id="tr-pan-left" x1="12" y1="28" x2="26" y2="40" gradientUnits="userSpaceOnUse">
              <stop stopColor="#EF4444" />
              <stop offset="1" stopColor="#DC2626" />
            </linearGradient>
            <linearGradient id="tr-pan-right" x1="38" y1="24" x2="52" y2="36" gradientUnits="userSpaceOnUse">
              <stop stopColor="#10B981" />
              <stop offset="1" stopColor="#059669" />
            </linearGradient>
          </defs>
          <rect x="30" y="14" width="4" height="38" rx="2" fill="url(#tr-pillar)" />
          <path d="M20 52H44" stroke="#17243B" strokeWidth="4" strokeLinecap="round" />
          <path d="M16 22L48 20" stroke="#6856D9" strokeWidth="4" strokeLinecap="round" />
          <circle cx="32" cy="15" r="5" fill="#315EF6" />
          <path d="M16 22L12 36H26L22 22" stroke="#EF4444" strokeWidth="1.5" />
          <ellipse cx="19" cy="36" rx="7" ry="2.5" fill="url(#tr-pan-left)" />
          <path d="M48 20L44 32H56L52 20" stroke="#10B981" strokeWidth="1.5" />
          <ellipse cx="50" cy="32" rx="7" ry="2.5" fill="url(#tr-pan-right)" />
        </svg>
      );

    case "timeline":
      return (
        <svg viewBox="0 0 64 64" fill="none" className="w-full h-full">
          <defs>
            <linearGradient id="tl-clock" x1="14" y1="12" x2="50" y2="52" gradientUnits="userSpaceOnUse">
              <stop stopColor="#315EF6" />
              <stop offset="1" stopColor="#6856D9" />
            </linearGradient>
          </defs>
          <circle cx="32" cy="32" r="22" fill="url(#tl-clock)" />
          <circle cx="32" cy="32" r="17" fill="#FFFFFF" />
          <path d="M32 20V32L41 37" stroke="#315EF6" strokeWidth="3" strokeLinecap="round" />
          <circle cx="32" cy="32" r="3" fill="#17243B" />
          <circle cx="32" cy="10" r="3" fill="#20B49A" />
        </svg>
      );

    case "findings":
      return (
        <svg viewBox="0 0 64 64" fill="none" className="w-full h-full">
          <defs>
            <linearGradient id="fd-grad" x1="14" y1="14" x2="50" y2="50" gradientUnits="userSpaceOnUse">
              <stop stopColor="#EF4444" />
              <stop offset="1" stopColor="#F59E0B" />
            </linearGradient>
            <filter id="fd-shadow" x="6" y="8" width="52" height="52" filterUnits="userSpaceOnUse">
              <feDropShadow dx="0" dy="5" stdDeviation="4" floodColor="#EF4444" floodOpacity="0.25" />
            </filter>
          </defs>
          <g filter="url(#fd-shadow)">
            <path d="M32 10L52 48H12L32 10Z" fill="url(#fd-grad)" rx="4" />
            <path d="M32 24V34" stroke="#FFFFFF" strokeWidth="4" strokeLinecap="round" />
            <circle cx="32" cy="41" r="2.5" fill="#FFFFFF" />
          </g>
        </svg>
      );

    case "evidence":
      return (
        <svg viewBox="0 0 64 64" fill="none" className="w-full h-full">
          <defs>
            <linearGradient id="ev-vault" x1="12" y1="12" x2="52" y2="52" gradientUnits="userSpaceOnUse">
              <stop stopColor="#17243B" />
              <stop offset="1" stopColor="#2448C7" />
            </linearGradient>
          </defs>
          <rect x="12" y="14" width="40" height="36" rx="8" fill="url(#ev-vault)" />
          <circle cx="32" cy="32" r="10" fill="#20B49A" />
          <circle cx="32" cy="32" r="5" fill="#FFFFFF" />
          <rect x="42" y="28" width="6" height="8" rx="2" fill="#FFFFFF" fillOpacity="0.8" />
        </svg>
      );

    case "experiments":
      return (
        <svg viewBox="0 0 64 64" fill="none" className="w-full h-full">
          <defs>
            <linearGradient id="ex-fluid" x1="16" y1="36" x2="48" y2="52" gradientUnits="userSpaceOnUse">
              <stop stopColor="#20B49A" />
              <stop offset="1" stopColor="#315EF6" />
            </linearGradient>
          </defs>
          <path d="M26 12H38V22L48 44C50 48 47 52 42 52H22C17 52 14 48 16 44L26 22V12Z" stroke="#315EF6" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round" />
          <path d="M19 44L24 34H40L45 44C47 48 44 50 40 50H24C20 50 17 48 19 44Z" fill="url(#ex-fluid)" />
          <circle cx="28" cy="42" r="2" fill="#FFFFFF" fillOpacity="0.8" />
          <circle cx="36" cy="38" r="1.5" fill="#FFFFFF" fillOpacity="0.8" />
        </svg>
      );

    case "integrations":
      return (
        <svg viewBox="0 0 64 64" fill="none" className="w-full h-full">
          <defs>
            <linearGradient id="in-grad-1" x1="12" y1="12" x2="36" y2="36" gradientUnits="userSpaceOnUse">
              <stop stopColor="#315EF6" />
              <stop offset="1" stopColor="#6856D9" />
            </linearGradient>
            <linearGradient id="in-grad-2" x1="28" y1="28" x2="52" y2="52" gradientUnits="userSpaceOnUse">
              <stop stopColor="#20B49A" />
              <stop offset="1" stopColor="#159B72" />
            </linearGradient>
          </defs>
          <rect x="12" y="14" width="22" height="22" rx="6" fill="url(#in-grad-1)" />
          <rect x="30" y="28" width="22" height="22" rx="6" fill="url(#in-grad-2)" />
          <path d="M24 36H30V42" stroke="#FFFFFF" strokeWidth="2.5" strokeLinecap="round" />
        </svg>
      );

    case "reports":
      return (
        <svg viewBox="0 0 64 64" fill="none" className="w-full h-full">
          <defs>
            <linearGradient id="rp-doc" x1="14" y1="10" x2="50" y2="54" gradientUnits="userSpaceOnUse">
              <stop stopColor="#FFFFFF" />
              <stop offset="1" stopColor="#EEF2FF" />
            </linearGradient>
          </defs>
          <rect x="14" y="10" width="36" height="44" rx="6" fill="url(#rp-doc)" stroke="#CBD5E1" strokeWidth="2" />
          <path d="M20 22H44M20 30H38M20 38H32" stroke="#315EF6" strokeWidth="2.5" strokeLinecap="round" />
          <circle cx="40" cy="38" r="5" fill="#20B49A" />
        </svg>
      );

    case "bell":
      return (
        <svg viewBox="0 0 64 64" fill="none" className="w-full h-full">
          <defs>
            <linearGradient id="bl-grad" x1="16" y1="14" x2="48" y2="48" gradientUnits="userSpaceOnUse">
              <stop stopColor="#F59E0B" />
              <stop offset="1" stopColor="#D97706" />
            </linearGradient>
          </defs>
          <path d="M32 10C24 10 20 18 20 28V38L14 44H50L44 38V28C44 18 40 10 32 10Z" fill="url(#bl-grad)" />
          <circle cx="32" cy="50" r="4" fill="#B45309" />
          <circle cx="44" cy="14" r="5" fill="#EF4444" stroke="#FFFFFF" strokeWidth="2" />
        </svg>
      );

    case "settings":
      return (
        <svg viewBox="0 0 64 64" fill="none" className="w-full h-full">
          <defs>
            <linearGradient id="st-grad" x1="16" y1="16" x2="48" y2="48" gradientUnits="userSpaceOnUse">
              <stop stopColor="#64748B" />
              <stop offset="1" stopColor="#1E293B" />
            </linearGradient>
          </defs>
          <circle cx="32" cy="32" r="14" fill="url(#st-grad)" />
          <circle cx="32" cy="32" r="6" fill="#FFFFFF" />
          <path d="M32 8V14M32 50V56M8 32H14M50 32H56M15 15L19 19M45 45L49 49M15 49L19 45M45 19L49 15" stroke="#475569" strokeWidth="4" strokeLinecap="round" />
        </svg>
      );

    case "database":
      return (
        <svg viewBox="0 0 64 64" fill="none" className="w-full h-full">
          <defs>
            <linearGradient id="db-disk-1" x1="14" y1="12" x2="50" y2="28" gradientUnits="userSpaceOnUse">
              <stop stopColor="#315EF6" />
              <stop offset="1" stopColor="#17243B" />
            </linearGradient>
            <linearGradient id="db-disk-2" x1="14" y1="26" x2="50" y2="42" gradientUnits="userSpaceOnUse">
              <stop stopColor="#6856D9" />
              <stop offset="1" stopColor="#2448C7" />
            </linearGradient>
            <linearGradient id="db-disk-3" x1="14" y1="40" x2="50" y2="56" gradientUnits="userSpaceOnUse">
              <stop stopColor="#20B49A" />
              <stop offset="1" stopColor="#15826F" />
            </linearGradient>
          </defs>
          <ellipse cx="32" cy="18" rx="20" ry="7" fill="url(#db-disk-1)" />
          <path d="M12 18V28C12 31.866 20.9543 35 32 35C43.0457 35 52 31.866 52 28V18" stroke="#17243B" strokeWidth="2" fill="url(#db-disk-2)" />
          <path d="M12 32V42C12 45.866 20.9543 49 32 49C43.0457 49 52 45.866 52 42V32" stroke="#17243B" strokeWidth="2" fill="url(#db-disk-3)" />
          <circle cx="44" cy="24" r="2" fill="#20B49A" />
          <circle cx="44" cy="38" r="2" fill="#20B49A" />
        </svg>
      );

    case "code":
      return (
        <svg viewBox="0 0 64 64" fill="none" className="w-full h-full">
          <defs>
            <linearGradient id="cd-bg" x1="10" y1="12" x2="54" y2="52" gradientUnits="userSpaceOnUse">
              <stop stopColor="#17243B" />
              <stop offset="1" stopColor="#1E2E4A" />
            </linearGradient>
          </defs>
          <rect x="10" y="14" width="44" height="36" rx="8" fill="url(#cd-bg)" stroke="#315EF6" strokeWidth="2" />
          <circle cx="18" cy="22" r="2" fill="#EF4444" />
          <circle cx="24" cy="22" r="2" fill="#F59E0B" />
          <circle cx="30" cy="22" r="2" fill="#10B981" />
          <path d="M22 34L17 38L22 42M42 34L47 38L42 42M35 30L29 46" stroke="#20B49A" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      );

    case "sparkle":
      return (
        <svg viewBox="0 0 64 64" fill="none" className="w-full h-full">
          <defs>
            <linearGradient id="spk-grad" x1="12" y1="12" x2="52" y2="52" gradientUnits="userSpaceOnUse">
              <stop stopColor="#6856D9" />
              <stop offset="0.5" stopColor="#315EF6" />
              <stop offset="1" stopColor="#20B49A" />
            </linearGradient>
          </defs>
          <path d="M32 8C32 20 20 32 8 32C20 32 32 44 32 56C32 44 44 32 56 32C44 32 32 20 32 8Z" fill="url(#spk-grad)" />
          <circle cx="48" cy="16" r="4" fill="#20B49A" />
          <circle cx="16" cy="48" r="3" fill="#6856D9" />
        </svg>
      );

    case "analysis":
    default:
      return (
        <svg viewBox="0 0 64 64" fill="none" className="w-full h-full">
          <defs>
            <linearGradient id="an-grad" x1="12" y1="12" x2="52" y2="52" gradientUnits="userSpaceOnUse">
              <stop stopColor="#315EF6" />
              <stop offset="1" stopColor="#20B49A" />
            </linearGradient>
          </defs>
          <circle cx="32" cy="32" r="22" fill="url(#an-grad)" />
          <polygon points="27,22 43,32 27,42" fill="#FFFFFF" />
        </svg>
      );
  }
};

export const Icon3D: React.FC<Icon3DProps> = ({ name, size = "md", className = "", style }) => {
  const isNum = typeof size === "number";
  const sizeClass = isNum ? "" : (SIZE_MAP[size] || SIZE_MAP.md);
  const inlineStyle: React.CSSProperties = isNum
    ? { width: `${size}px`, height: `${size}px`, ...style }
    : (style || {});

  return (
    <span
      className={`inline-flex items-center justify-center flex-shrink-0 ${sizeClass} ${className}`}
      style={inlineStyle}
    >
      {renderIconSvg(name)}
    </span>
  );
};
