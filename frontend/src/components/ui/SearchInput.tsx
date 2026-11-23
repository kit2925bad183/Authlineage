import React from "react";
import { Search, X } from "lucide-react";

export interface SearchInputProps {
  value: string;
  onChange: (val: string) => void;
  onClear?: () => void;
  placeholder?: string;
  className?: string;
  size?: "sm" | "md";
  autoFocus?: boolean;
}

export const SearchInput: React.FC<SearchInputProps> = ({
  value,
  onChange,
  onClear,
  placeholder = "Search...",
  className = "",
  size = "md",
  autoFocus = false,
}) => {
  const handleClear = () => {
    onChange("");
    if (onClear) onClear();
  };

  const heightClass = size === "sm" ? "h-8 text-xs" : "h-9 text-sm";

  return (
    <div className={`relative flex items-center w-full ${className}`}>
      <div className="absolute left-3 pointer-events-none text-slate-400">
        <Search className="w-3.5 h-3.5" />
      </div>

      <input
        type="text"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        autoFocus={autoFocus}
        className={`w-full bg-white border border-brand-border rounded-md pl-8.5 pr-8 transition-all duration-150 text-brand-text placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-brand-primary focus:border-transparent hover:border-slate-300 ${heightClass}`}
      />

      {value && (
        <button
          type="button"
          onClick={handleClear}
          aria-label="Clear search"
          className="absolute right-2.5 text-slate-400 hover:text-slate-600 p-0.5 rounded-full hover:bg-slate-100 transition-colors"
        >
          <X className="w-3.5 h-3.5" />
        </button>
      )}
    </div>
  );
};

