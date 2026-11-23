import React from "react";
import { AlertTriangle, AlertCircle } from "lucide-react";
import { Modal } from "./Modal";
import { Button } from "./Button";

export interface ConfirmDialogProps {
  isOpen: boolean;
  onConfirm: () => void;
  onCancel?: () => void;
  onClose?: () => void;
  title: string;
  message?: string;
  description?: string;
  confirmLabel?: string;
  cancelLabel?: string;
  isDestructive?: boolean;
  variant?: "critical" | "warning" | "default";
  loading?: boolean;
}

export const ConfirmDialog: React.FC<ConfirmDialogProps> = ({
  isOpen,
  onConfirm,
  onCancel,
  onClose,
  title,
  message,
  description,
  confirmLabel = "Confirm",
  cancelLabel = "Cancel",
  isDestructive = false,
  variant,
  loading = false,
}) => {
  const handleCancel = onClose || onCancel || (() => {});
  const isCrit = isDestructive || variant === "critical";
  const bodyText = description || message;

  return (
    <Modal
      isOpen={isOpen}
      onClose={handleCancel}
      size="sm"
      footer={
        <>
          <Button variant="outline" size="sm" onClick={handleCancel} disabled={loading}>
            {cancelLabel}
          </Button>
          <Button
            variant={isCrit ? "destructive" : "primary"}
            size="sm"
            onClick={onConfirm}
            loading={loading}
          >
            {confirmLabel}
          </Button>
        </>
      }
    >
      <div className="flex items-start gap-3">
        <div
          className={`p-2 rounded-lg flex-shrink-0 ${
            isCrit ? "bg-brand-critical/10 text-brand-critical" : "bg-brand-warning/10 text-brand-warning"
          }`}
        >
          {isCrit ? <AlertCircle className="w-5 h-5" /> : <AlertTriangle className="w-5 h-5" />}
        </div>
        <div>
          <h4 className="text-sm font-bold text-brand-text mb-1">{title}</h4>
          {bodyText && <p className="text-xs text-brand-muted leading-relaxed">{bodyText}</p>}
        </div>
      </div>
    </Modal>
  );
};
