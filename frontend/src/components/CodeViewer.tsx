import React, { useState } from "react";
import { Copy, Check } from "lucide-react";

interface CodeViewerProps {
  code: string | object;
  language?: string;
  maxHeight?: string;
}

export const CodeViewer: React.FC<CodeViewerProps> = ({ code, language = "json", maxHeight = "320px" }) => {
  const [copied, setCopied] = useState(false);
  const formatted = typeof code === "object" ? JSON.stringify(code, null, 2) : code;

  const handleCopy = () => {
    navigator.clipboard.writeText(formatted);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="relative rounded-lg bg-slate-900 border border-slate-800 text-slate-100 font-mono text-xs overflow-hidden">
      <div className="flex items-center justify-between px-3 py-1.5 bg-slate-950/70 border-b border-slate-800 text-[11px] text-slate-400">
        <span className="uppercase tracking-wider font-semibold">{language}</span>
        <button
          onClick={handleCopy}
          className="flex items-center gap-1 hover:text-white transition-colors cursor-pointer"
          title="Copy to clipboard"
        >
          {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
          {copied ? "Copied" : "Copy"}
        </button>
      </div>
      <pre
        className="p-4 overflow-auto leading-relaxed select-text"
        style={{ maxHeight }}
      >
        <code>{formatted}</code>
      </pre>
    </div>
  );
};

