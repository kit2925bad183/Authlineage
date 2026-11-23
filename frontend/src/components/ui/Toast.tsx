import React, { createContext, useContext, useState, useCallback } from "react";
import { CheckCircle2, AlertTriangle, AlertCircle, Info, X } from "lucide-react";

export type ToastType = "success" | "warning" | "error" | "info" | "critical";

export interface ToastItem {
  id: string;
  type: ToastType;
  title: string;
  message?: string;
  description?: string;
  duration?: number;
}

interface ToastContextType {
  toasts: ToastItem[];
  addToast: (toast: Omit<ToastItem, "id">) => void;
  removeToast: (id: string) => void;
  toast: {
    success: (title: string, message?: string) => void;
    warning: (title: string, message?: string) => void;
    error: (title: string, message?: string) => void;
    info: (title: string, message?: string) => void;
    critical: (title: string, message?: string) => void;
  };
}

const ToastContext = createContext<ToastContextType | undefined>(undefined);

export const ToastProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [toasts, setToasts] = useState<ToastItem[]>([]);

  const removeToast = useCallback((id: string) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const addToast = useCallback(
    ({ type, title, message, description, duration = 4000 }: Omit<ToastItem, "id">) => {
      const id = Math.random().toString(36).substring(2, 9);
      const normalizedType: ToastType = type === "critical" ? "error" : type;
      const text = description || message;
      const newToast: ToastItem = {
        id,
        type: normalizedType,
        title,
        message: text,
        description: text,
        duration,
      };

      setToasts((prev) => [newToast, ...prev].slice(0, 5)); // Keep max 5

      if (duration > 0) {
        setTimeout(() => {
          removeToast(id);
        }, duration);
      }
    },
    [removeToast]
  );

  const toast = {
    success: (title: string, message?: string) => addToast({ type: "success", title, message }),
    warning: (title: string, message?: string) => addToast({ type: "warning", title, message }),
    error: (title: string, message?: string) => addToast({ type: "error", title, message }),
    critical: (title: string, message?: string) => addToast({ type: "error", title, message }),
    info: (title: string, message?: string) => addToast({ type: "info", title, message }),
  };

  return (
    <ToastContext.Provider value={{ toasts, addToast, removeToast, toast }}>
      {children}
      {/* Toast Overlay Container */}
      <div
        aria-live="polite"
        className="fixed bottom-4 right-4 z-50 flex flex-col gap-2.5 max-w-sm w-full pointer-events-none"
      >
        {toasts.map((t) => (
          <ToastCard key={t.id} toast={t} onClose={() => removeToast(t.id)} />
        ))}
      </div>
    </ToastContext.Provider>
  );
};

export const useToast = () => {
  const context = useContext(ToastContext);
  if (!context) {
    throw new Error("useToast must be used within a ToastProvider");
  }
  return context;
};

const ToastCard: React.FC<{ toast: ToastItem; onClose: () => void }> = ({ toast, onClose }) => {
  const icons = {
    success: CheckCircle2,
    warning: AlertTriangle,
    error: AlertCircle,
    critical: AlertCircle,
    info: Info,
  };

  const colors = {
    success: "bg-white border-emerald-200 text-emerald-800",
    warning: "bg-white border-amber-200 text-amber-800",
    error: "bg-white border-rose-200 text-rose-800",
    critical: "bg-white border-rose-200 text-rose-800",
    info: "bg-white border-brand-primary/20 text-brand-primary",
  };

  const iconColors = {
    success: "text-emerald-500",
    warning: "text-amber-500",
    error: "text-rose-500",
    critical: "text-rose-500",
    info: "text-brand-primary",
  };

  const Icon = icons[toast.type] || Info;

  return (
    <div
      className={`pointer-events-auto flex items-start gap-3 p-3.5 rounded-xl border shadow-dropdown animate-fade-in ${colors[toast.type] || colors.info}`}
    >
      <Icon className={`w-5 h-5 flex-shrink-0 mt-0.5 ${iconColors[toast.type] || iconColors.info}`} />
      <div className="flex-1 min-w-0">
        <h4 className="text-xs font-bold text-brand-text">{toast.title}</h4>
        {(toast.description || toast.message) && (
          <p className="text-[11px] text-brand-muted mt-0.5 leading-relaxed">
            {toast.description || toast.message}
          </p>
        )}
      </div>
      <button
        onClick={onClose}
        className="text-brand-muted hover:text-brand-text p-0.5 rounded transition-colors"
      >
        <X className="w-3.5 h-3.5" />
      </button>
    </div>
  );
};
