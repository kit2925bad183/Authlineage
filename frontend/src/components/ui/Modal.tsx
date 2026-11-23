import React, { useEffect } from "react";
import { X } from "lucide-react";

export interface ModalProps {
  isOpen: boolean;
  onClose: () => void;
  title?: string;
  subtitle?: string;
  description?: string;
  children: React.ReactNode;
  footer?: React.ReactNode;
  size?: "sm" | "md" | "lg" | "xl" | "2xl";
  maxWidth?: string;
  className?: string;
}

export const Modal: React.FC<ModalProps> = ({
  isOpen,
  onClose,
  title,
  subtitle,
  description,
  children,
  footer,
  size = "md",
  maxWidth,
  className = "",
}) => {
  // Close on Escape key
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape" && isOpen) {
        onClose();
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  const sizeStyles = maxWidth
    ? maxWidth.startsWith("max-w-")
      ? maxWidth
      : `max-w-[${maxWidth}]`
    : {
        sm: "max-w-sm",
        md: "max-w-md",
        lg: "max-w-lg",
        xl: "max-w-xl",
        "2xl": "max-w-2xl",
      }[size];

  const subText = subtitle || description;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/40 backdrop-blur-xs animate-fade-in">
      {/* Click outside backdrop */}
      <div className="fixed inset-0" onClick={onClose} />

      {/* Modal Dialog */}
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby={title ? "modal-title" : undefined}
        className={`relative w-full ${sizeStyles} bg-white rounded-xl shadow-modal border border-brand-border overflow-hidden z-10 flex flex-col max-h-[90vh] ${className}`}
      >
        {/* Modal Header */}
        {(title || subText) && (
          <div className="px-5 py-4 border-b border-brand-border flex items-start justify-between">
            <div className="min-w-0 pr-4">
              {title && (
                <h3 id="modal-title" className="text-base font-bold text-brand-text truncate">
                  {title}
                </h3>
              )}
              {subText && (
                <p className="text-xs text-brand-muted mt-0.5 leading-relaxed">{subText}</p>
              )}
            </div>
            <button
              onClick={onClose}
              className="text-brand-muted hover:text-brand-text p-1 rounded-md transition-colors"
              aria-label="Close modal"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        )}

        {/* Modal Body */}
        <div className="px-5 py-4 overflow-y-auto flex-1 text-xs text-brand-text">{children}</div>

        {/* Modal Footer */}
        {footer && (
          <div className="px-5 py-3 bg-brand-bg border-t border-brand-border flex items-center justify-end gap-2">
            {footer}
          </div>
        )}
      </div>
    </div>
  );
};
