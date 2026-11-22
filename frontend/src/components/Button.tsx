import React from "react";

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "secondary" | "danger" | "outline" | "ghost";
  size?: "sm" | "md" | "lg";
  icon?: React.ReactNode;
}

export const Button: React.FC<ButtonProps> = ({
  children,
  variant = "primary",
  size = "md",
  icon,
  className = "",
  disabled,
  ...props
}) => {
  const sizeClasses = {
    sm: "px-2.5 py-1.5 text-xs font-medium rounded",
    md: "px-3.5 py-2 text-sm font-medium rounded-md",
    lg: "px-4 py-2.5 text-base font-medium rounded-md",
  }[size];

  const variantClasses = {
    primary:
      "bg-navy-800 text-white hover:bg-navy-900 border border-navy-900 shadow-sm focus:ring-2 focus:ring-navy-600 focus:outline-none disabled:opacity-50",
    secondary:
      "bg-slate-100 text-slate-800 hover:bg-slate-200 border border-slate-200 shadow-sm disabled:opacity-50 dark:bg-slate-800 dark:text-slate-100 dark:border-slate-700",
    danger:
      "bg-rose-600 text-white hover:bg-rose-700 border border-rose-700 shadow-sm disabled:opacity-50",
    outline:
      "bg-white text-slate-700 hover:bg-slate-50 border border-slate-300 shadow-sm disabled:opacity-50 dark:bg-slate-900 dark:text-slate-200 dark:border-slate-700",
    ghost:
      "bg-transparent text-slate-600 hover:bg-slate-100 hover:text-slate-900 disabled:opacity-50 dark:text-slate-400 dark:hover:bg-slate-800",
  }[variant];

  return (
    <button
      className={`inline-flex items-center justify-center gap-2 transition-all cursor-pointer ${sizeClasses} ${variantClasses} ${className}`}
      disabled={disabled}
      {...props}
    >
      {icon && <span className="flex-shrink-0">{icon}</span>}
      {children}
    </button>
  );
};

