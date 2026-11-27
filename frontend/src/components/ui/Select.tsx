import React from "react";
import { ChevronDown } from "lucide-react";

export interface SelectOption {
  value: string;
  label: string;
}

export interface SelectProps extends React.SelectHTMLAttributes<HTMLSelectElement> {
  label?: string;
  options: SelectOption[];
  error?: string;
  helperText?: string;
}

export const Select: React.FC<SelectProps> = ({
  label,
  options,
  error,
  helperText,
  className = "",
  id,
  ...props
}) => {
  const selectId = id || (label && typeof label === "string" ? label.toLowerCase().replace(/\s+/g, "-") : undefined);

  return (
    <div className="flex flex-col gap-1 w-full">
      {label && (
        <label htmlFor={selectId} className="text-xs font-semibold text-brand-text">
          {label}
        </label>
      )}

      <div className="relative flex items-center w-full">
        <select
          id={selectId}
          className={`w-full appearance-none bg-white border border-brand-border rounded-lg px-3 py-1.5 pr-8 h-9 text-xs text-brand-text transition-all duration-150 focus:outline-none focus:ring-2 focus:ring-brand-primary focus:border-transparent hover:border-slate-300 disabled:bg-slate-50 disabled:text-slate-400 cursor-pointer ${
            error ? "border-brand-critical focus:ring-brand-critical/40" : ""
          } ${className}`}
          {...props}
        >
          {options.map((opt) => (
            <option key={opt.value} value={opt.value}>
              {opt.label}
            </option>
          ))}
        </select>
        <div className="absolute right-2.5 pointer-events-none text-brand-muted">
          <ChevronDown className="w-4 h-4" />
        </div>
      </div>

      {error ? (
        <span className="text-[11px] text-brand-critical">{error}</span>
      ) : helperText ? (
        <span className="text-[11px] text-brand-muted">{helperText}</span>
      ) : null}
    </div>
  );
};
