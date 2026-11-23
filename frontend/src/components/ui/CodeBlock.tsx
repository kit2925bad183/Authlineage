import React from "react";
import { CopyButton } from "./CopyButton";

export interface CodeBlockProps {
  code: string;
  language?: string;
  copyable?: boolean;
  maxHeight?: string;
  className?: string;
}

export const CodeBlock: React.FC<CodeBlockProps> = ({
  code,
  language,
  copyable = true,
  maxHeight = "360px",
  className = "",
}) => {
  return (
    <div className={`relative bg-slate-900 rounded-lg overflow-hidden border border-slate-800 text-slate-200 ${className}`}>
      {(language || copyable) && (
        <div className="flex items-center justify-between px-3 py-1.5 bg-slate-950/80 border-b border-slate-800/80 text-[11px] font-mono text-slate-400">
          <span>{language || "json"}</span>
          {copyable && <CopyButton text={code} label="Copy" className="text-slate-400 hover:text-white" />}
        </div>
      )}
      <pre
        style={{ maxHeight }}
        className="p-3.5 text-xs font-mono overflow-auto leading-relaxed select-all"
      >
        <code>{code}</code>
      </pre>
    </div>
  );
};

