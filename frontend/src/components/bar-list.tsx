import type { ReactNode } from "react";

import { cn } from "@/lib/utils";

export interface BarListItem {
  /** Primary label — a port number, service name, or OS family. */
  label: ReactNode;
  /** Optional secondary label shown next to the primary one. */
  meta?: ReactNode;
  value: number;
  href?: string;
}

/**
 * Ranked distribution as labelled proportional bars.
 *
 * Chosen over a chart library deliberately: for "top ports" and "OS spread"
 * the reader wants the exact values and the ordering, and a bar behind the row
 * conveys relative weight without axes, legends or a runtime dependency.
 */
export function BarList({
  items,
  emptyMessage = "No data yet.",
  className,
}: {
  items: BarListItem[];
  emptyMessage?: string;
  className?: string;
}) {
  if (items.length === 0) {
    return <p className="px-5 py-6 text-sm text-subtle">{emptyMessage}</p>;
  }

  const max = Math.max(...items.map((item) => item.value), 1);

  return (
    <ul className={cn("divide-y divide-border", className)}>
      {items.map((item, index) => {
        const percentage = Math.max((item.value / max) * 100, 2);
        return (
          <li key={index} className="relative">
            {/* The bar sits behind the row rather than beside it, so the label
                and value stay on a single reading line. */}
            <div
              aria-hidden
              className="absolute inset-y-0 left-0 bg-primary-subtle/25"
              style={{ width: `${percentage}%` }}
            />
            <div className="relative flex items-center justify-between gap-3 px-5 py-2">
              <div className="flex min-w-0 items-baseline gap-2.5">
                <span className="data shrink-0 text-foreground">{item.label}</span>
                {item.meta ? (
                  <span className="truncate text-xs text-muted">{item.meta}</span>
                ) : null}
              </div>
              <span className="shrink-0 text-sm tabular text-muted">{item.value}</span>
            </div>
          </li>
        );
      })}
    </ul>
  );
}
