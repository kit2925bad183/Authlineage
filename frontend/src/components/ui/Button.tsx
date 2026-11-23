import React from "react";
import { LucideIcon, Loader2 } from "lucide-react";

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "secondary" | "outline" | "ghost" | "destructive" | "subtle";
  size?: "xs" | "sm" | "md" | "lg";
  loading?: boolean;
  icon?: LucideIcon | React.ReactNode;
  iconPosition?: "left" | "right";
  children?: React.ReactNode;
}

export const Button: React.FC<ButtonProps> = ({
  variant = "primary",
  size = "md",
  loading = false,
  icon,
  iconPosition = "left",
  children,
  className = "",
  disabled,
  ...props
}) => {
  const baseStyles =
    "inline-flex items-center justify-center font-medium rounded-md transition-all duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-primary focus-visible:ring-offset-2 disabled:opacity-50 disabled:cursor-not-allowed select-none active:scale-[0.98] cursor-pointer";

  const variantStyles = {
    primary:
      "bg-brand-primary text-white hover:bg-brand-primary-dark shadow-xs border border-transparent",
    secondary:
      "bg-brand-secondary text-white hover:opacity-95 shadow-xs border border-transparent",
    outline:
      "bg-white text-brand-text border border-brand-border hover:bg-slate-50 hover:border-slate-300 shadow-xs",
    subtle:
      "bg-brand-primary-light text-brand-primary hover:bg-indigo-100/70 border border-brand-primary/20",
    ghost:
      "bg-transparent text-brand-text hover:bg-slate-100/80 text-brand-muted hover:text-brand-text",
    destructive:
      "bg-brand-critical text-white hover:bg-red-700 shadow-xs border border-transparent",
  }[variant];

  const sizeStyles = {
    xs: "text-xs px-2 py-1 gap-1 h-7",
    sm: "text-xs px-3 py-1.5 gap-1.5 h-8",
    md: "text-sm px-4 py-2 gap-2 h-9",
    lg: "text-sm px-5 py-2.5 gap-2.5 h-11 font-semibold",
  }[size];

  const renderIcon = () => {
    if (loading) {
      return <Loader2 className="w-3.5 h-3.5 animate-spin flex-shrink-0" />;
    }
    if (!icon) return null;
    if (React.isValidElement(icon)) {
      return icon;
    }
    const IconComp = icon as LucideIcon;
    return <IconComp className="w-3.5 h-3.5 flex-shrink-0" />;
  };

  return (
    <button
      className={`${baseStyles} ${variantStyles} ${sizeStyles} ${className}`}
      disabled={disabled || loading}
      {...props}
    >
      {iconPosition === "left" && renderIcon()}
      {children}
      {iconPosition === "right" && renderIcon()}
    </button>
  );
};
