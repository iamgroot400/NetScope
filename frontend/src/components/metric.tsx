import type { ReactNode } from "react";

import { cn } from "@/lib/utils";

/**
 * A single readout in an instrument row.
 *
 * Deliberately not a card: metrics live inside one bordered strip divided by
 * hairlines, which reads as a panel of gauges rather than four floating tiles.
 */
export function Metric({
  label,
  value,
  hint,
  tone = "default",
}: {
  label: string;
  value: ReactNode;
  hint?: ReactNode;
  tone?: "default" | "success" | "warning" | "danger" | "muted";
}) {
  const tones = {
    default: "text-foreground",
    success: "text-success",
    warning: "text-warning",
    danger: "text-danger",
    muted: "text-muted",
  } as const;

  return (
    <div className="min-w-0 px-4 py-3.5 sm:px-5">
      <p className="eyebrow truncate">{label}</p>
      <p className={cn("mt-1.5 text-metric font-semibold tabular tracking-tight", tones[tone])}>
        {value}
      </p>
      {hint ? <p className="mt-0.5 truncate text-xs text-subtle">{hint}</p> : null}
    </div>
  );
}

/** Bordered strip that lays metrics out with dividing hairlines. */
export function MetricRow({
  children,
  columns = 4,
  className,
}: {
  children: ReactNode;
  columns?: 3 | 4 | 5;
  className?: string;
}) {
  const gridColumns = {
    3: "sm:grid-cols-3",
    4: "sm:grid-cols-2 lg:grid-cols-4",
    5: "sm:grid-cols-2 lg:grid-cols-5",
  } as const;

  return (
    <div
      className={cn(
        "grid grid-cols-1 divide-y divide-border overflow-hidden rounded-panel border border-border bg-surface",
        "sm:divide-x sm:divide-y-0",
        gridColumns[columns],
        // On the 4/5-column layouts the rows wrap, so restore horizontal rules.
        columns !== 3 && "sm:[&>*:nth-child(n+3)]:border-t sm:lg:[&>*:nth-child(n+3)]:border-t-0",
        className,
      )}
    >
      {children}
    </div>
  );
}

/** Label/value pair used in detail panels and definition lists. */
export function Field({
  label,
  children,
  mono = false,
}: {
  label: string;
  children: ReactNode;
  mono?: boolean;
}) {
  return (
    <div className="min-w-0">
      <dt className="eyebrow">{label}</dt>
      <dd
        className={cn(
          "mt-1 break-words text-sm text-foreground",
          mono && "data text-foreground",
        )}
      >
        {children}
      </dd>
    </div>
  );
}
