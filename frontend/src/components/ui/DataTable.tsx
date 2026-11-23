import React from "react";
import { LoadingSkeleton } from "./LoadingSkeleton";
import { EmptyState } from "./EmptyState";

export interface ColumnDef<T> {
  key: string;
  header: React.ReactNode;
  width?: string;
  className?: string;
  render?: (item: T, index: number) => React.ReactNode;
}

export interface DataTableProps<T> {
  columns: ColumnDef<T>[];
  data: T[];
  loading?: boolean;
  emptyText?: string;
  emptyDescription?: string;
  keyExtractor?: (item: T, index: number) => string;
  onRowClick?: (item: T) => void;
  className?: string;
}

export function DataTable<T extends Record<string, any>>({
  columns,
  data,
  loading = false,
  emptyText = "No items found",
  emptyDescription,
  keyExtractor,
  onRowClick,
  className = "",
}: DataTableProps<T>) {
  if (loading) {
    return <LoadingSkeleton variant="table" count={5} className={className} />;
  }

  if (data.length === 0) {
    return <EmptyState title={emptyText} description={emptyDescription} className={className} />;
  }

  return (
    <div
      className={`bg-white rounded-xl border border-brand-border overflow-hidden shadow-xs ${className}`}
    >
      <div className="overflow-x-auto">
        <table className="w-full text-left border-collapse text-xs">
          <thead>
            <tr className="bg-brand-bg border-b border-brand-border text-brand-muted font-semibold uppercase tracking-wider text-[10px]">
              {columns.map((col) => (
                <th
                  key={col.key}
                  style={col.width ? { width: col.width } : undefined}
                  className={`px-4 py-3 select-none ${col.className || ""}`}
                >
                  {col.header}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-brand-border text-brand-text">
            {data.map((item, index) => {
              const rowKey = keyExtractor
                ? keyExtractor(item, index)
                : item.id || item.key || index;

              return (
                <tr
                  key={rowKey}
                  onClick={() => onRowClick && onRowClick(item)}
                  className={`transition-colors ${
                    onRowClick ? "cursor-pointer hover:bg-brand-bg/60" : "hover:bg-brand-bg/40"
                  }`}
                >
                  {columns.map((col) => (
                    <td key={col.key} className={`px-4 py-3 align-middle ${col.className || ""}`}>
                      {col.render ? col.render(item, index) : item[col.key]}
                    </td>
                  ))}
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
