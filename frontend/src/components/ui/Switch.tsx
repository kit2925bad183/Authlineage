import React from "react";

export interface SwitchProps {
  checked: boolean;
  onChange: (checked: boolean) => void;
  label?: string;
  description?: string;
  disabled?: boolean;
  className?: string;
}

export const Switch: React.FC<SwitchProps> = ({
  checked,
  onChange,
  label,
  description,
  disabled = false,
  className = "",
}) => {
  return (
    <label
      className={`inline-flex items-center gap-3 cursor-pointer select-none ${
        disabled ? "opacity-50 cursor-not-allowed" : ""
      } ${className}`}
    >
      <div className="relative inline-flex items-center">
        <input
          type="checkbox"
          checked={checked}
          disabled={disabled}
          onChange={(e) => onChange(e.target.checked)}
          className="sr-only"
        />
        <div
          className={`w-9 h-5 rounded-full transition-colors duration-200 ease-in-out ${
            checked ? "bg-brand-primary" : "bg-slate-300"
          }`}
        >
          <div
            className={`w-4 h-4 rounded-full bg-white shadow-xs transform transition-transform duration-200 ease-in-out mt-0.5 ml-0.5 ${
              checked ? "translate-x-4" : "translate-x-0"
            }`}
          />
        </div>
      </div>

      {(label || description) && (
        <div className="flex flex-col">
          {label && <span className="text-xs font-semibold text-brand-text">{label}</span>}
          {description && <span className="text-[11px] text-brand-text-muted">{description}</span>}
        </div>
      )}
    </label>
  );
};

