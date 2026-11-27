import React from "react";
import { LucideIcon } from "lucide-react";

export interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
  helperText?: string;
  icon?: LucideIcon | React.ReactNode;
  leftIcon?: LucideIcon | React.ReactNode;
  rightIcon?: LucideIcon | React.ReactNode;
  iconPosition?: "left" | "right";
}

export const Input: React.FC<InputProps> = ({
  label,
  error,
  helperText,
  icon,
  leftIcon,
  rightIcon,
  iconPosition = "left",
  className = "",
  id,
  ...props
}) => {
  const inputId = id || (label && typeof label === "string" ? label.toLowerCase().replace(/\s+/g, "-") : undefined);

  const effectiveLeftIcon = leftIcon || (iconPosition === "left" ? icon : undefined);
  const effectiveRightIcon = rightIcon || (iconPosition === "right" ? icon : undefined);

  const renderIcon = (ico?: LucideIcon | React.ReactNode) => {
    if (!ico) return null;
    if (React.isValidElement(ico)) return ico;
    const IconComp = ico as LucideIcon;
    return <IconComp className="w-4 h-4" />;
  };

  return (
    <div className="flex flex-col gap-1 w-full">
      {label && (
        <label
          htmlFor={inputId}
          className="text-xs font-semibold text-brand-text flex items-center justify-between"
        >
          <span>{label}</span>
          {props.required && <span className="text-brand-critical text-[11px]">*</span>}
        </label>
      )}

      <div className="relative flex items-center w-full">
        {effectiveLeftIcon && (
          <div className="absolute left-3 pointer-events-none text-brand-muted flex items-center">
            {renderIcon(effectiveLeftIcon)}
          </div>
        )}

        <input
          id={inputId}
          className={`w-full bg-white border text-xs rounded-lg transition-all duration-150 px-3 py-2 h-9 placeholder:text-brand-muted text-brand-text focus:outline-none focus:ring-2 focus:ring-brand-primary focus:border-transparent disabled:bg-slate-50 disabled:text-slate-400 disabled:cursor-not-allowed ${
            error
              ? "border-brand-critical focus:ring-brand-critical/30 text-brand-critical"
              : "border-brand-border hover:border-slate-300"
          } ${effectiveLeftIcon ? "pl-9" : ""} ${effectiveRightIcon ? "pr-9" : ""} ${className}`}
          {...props}
        />

        {effectiveRightIcon && (
          <div className="absolute right-3 pointer-events-none text-brand-muted flex items-center">
            {renderIcon(effectiveRightIcon)}
          </div>
        )}
      </div>

      {error ? (
        <span className="text-[11px] text-brand-critical">{error}</span>
      ) : helperText ? (
        <span className="text-[11px] text-brand-muted">{helperText}</span>
      ) : null}
    </div>
  );
};
