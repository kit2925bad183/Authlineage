import React from "react";
import { LucideIcon } from "lucide-react";

export interface IconButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  icon: LucideIcon;
  label: string; // Required for accessibility / screen readers
  variant?: "ghost" | "outline" | "subtle" | "primary" | "destructive";
  size?: "xs" | "sm" | "md" | "lg";
}

export const IconButton: React.FC<IconButtonProps> = ({
  icon: Icon,
  label,
  variant = "ghost",
  size = "md",
  className = "",
  disabled,
  ...props
}) => {
  const baseStyles =
    "inline-flex items-center justify-center rounded-md transition-all duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-primary focus-visible:ring-offset-2 disabled:opacity-40 disabled:cursor-not-allowed select-none active:scale-[0.96]";

  const variantStyles = {
    ghost: "text-brand-text-muted hover:text-brand-text hover:bg-slate-100",
    outline: "text-brand-text border border-brand-border bg-white hover:bg-slate-50",
    subtle: "bg-brand-primary-light text-brand-primary hover:bg-indigo-100",
    primary: "bg-brand-primary text-white hover:bg-brand-primary-dark shadow-xs",
    destructive: "text-brand-critical hover:bg-red-50",
  }[variant];

  const sizeStyles = {
    xs: "w-6 h-6 p-1",
    sm: "w-7 h-7 p-1.5",
    md: "w-8 h-8 p-1.5",
    lg: "w-10 h-10 p-2",
  }[size];

  const iconSizes = {
    xs: "w-3.5 h-3.5",
    sm: "w-4 h-4",
    md: "w-4.5 h-4.5",
    lg: "w-5 h-5",
  }[size];

  return (
    <button
      aria-label={label}
      title={label}
      disabled={disabled}
      className={`${baseStyles} ${variantStyles} ${sizeStyles} ${className}`}
      {...props}
    >
      <Icon className={iconSizes} />
    </button>
  );
};

