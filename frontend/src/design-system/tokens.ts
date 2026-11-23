/**
 * AuthLineage Design Tokens
 * Centralized design system definitions for colors, typography, spacing, shadows, and status maps.
 */

export const colors = {
  bg: "#F6F8FC",
  surface: "#FFFFFF",
  surfaceSubtle: "#F0F4FA",
  primary: "#315EF6",
  primaryDark: "#2448C7",
  primaryLight: "#EEF2FF",
  secondary: "#6557D9",
  success: "#159B72",
  warning: "#D99525",
  critical: "#DC4B55",
  text: "#182338",
  textMuted: "#69778D",
  border: "#E5EAF2",
  borderFocus: "#B4C6FC",
} as const;

export const statusMap = {
  // Authorization regression states
  REGRESSION: {
    label: "Accidental Regression",
    variant: "critical" as const,
    bg: "bg-red-50",
    text: "text-red-700",
    border: "border-red-200",
    dot: "bg-red-500",
  },
  INTENDED: {
    label: "Intended Policy Change",
    variant: "success" as const,
    bg: "bg-emerald-50",
    text: "text-emerald-700",
    border: "border-emerald-200",
    dot: "bg-emerald-500",
  },
  UNCERTAIN: {
    label: "Uncertain Investigation",
    variant: "warning" as const,
    bg: "bg-amber-50",
    text: "text-amber-800",
    border: "border-amber-200",
    dot: "bg-amber-500",
  },
  NO_RELAXATION: {
    label: "No Relaxation Observed",
    variant: "neutral" as const,
    bg: "bg-slate-100",
    text: "text-slate-700",
    border: "border-slate-200",
    dot: "bg-slate-400",
  },
  INSUFFICIENT: {
    label: "Insufficient Evidence",
    variant: "neutral" as const,
    bg: "bg-slate-100",
    text: "text-slate-600",
    border: "border-slate-200",
    dot: "bg-slate-400",
  },
  // SRE Mapping decisions
  MATCHED: {
    label: "Matched (Strong)",
    variant: "success" as const,
    bg: "bg-emerald-50",
    text: "text-emerald-700",
    border: "border-emerald-200",
    dot: "bg-emerald-500",
  },
  MATCHED_WEAK: {
    label: "Matched (Weak)",
    variant: "warning" as const,
    bg: "bg-amber-50",
    text: "text-amber-700",
    border: "border-amber-200",
    dot: "bg-amber-500",
  },
  NOT_FOUND_VERIFIED: {
    label: "Route Removed",
    variant: "neutral" as const,
    bg: "bg-slate-100",
    text: "text-slate-700",
    border: "border-slate-200",
    dot: "bg-slate-400",
  },
  ABSTAIN: {
    label: "SRE Abstained",
    variant: "warning" as const,
    bg: "bg-amber-50",
    text: "text-amber-800",
    border: "border-amber-200",
    dot: "bg-amber-500",
  },
} as const;

export type StatusKey = keyof typeof statusMap;

