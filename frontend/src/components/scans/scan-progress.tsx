"use client";

import { Loader2 } from "lucide-react";
import { useEffect, useState } from "react";

import { formatDuration } from "@/lib/format";
import type { ScanSummary } from "@/types/api";

/**
 * In-flight scan indicator.
 *
 * Shows elapsed time and the timeout budget rather than a percentage bar:
 * nmap does not report progress that NetScope could turn into a percentage,
 * and a bar that advances on a guess is worse than no bar.
 */
export function ScanProgress({
  scan,
  timeoutSeconds,
}: {
  scan: ScanSummary;
  timeoutSeconds?: number;
}) {
  const started = scan.started_at ?? scan.created_at;
  const [elapsed, setElapsed] = useState(() => elapsedSince(started));

  useEffect(() => {
    const timer = setInterval(() => setElapsed(elapsedSince(started)), 1000);
    return () => clearInterval(timer);
  }, [started]);

  return (
    <div className="flex flex-wrap items-center gap-x-4 gap-y-2 rounded-panel border border-info/25 bg-info-subtle/20 px-4 py-3">
      <Loader2 className="size-4 shrink-0 animate-spin text-info" aria-hidden />
      <div className="min-w-0 flex-1">
        <p className="text-sm font-medium text-foreground">
          {scan.status === "queued"
            ? "Queued — waiting for a scanner slot"
            : "nmap is scanning"}
        </p>
        <p className="mt-0.5 text-xs text-muted">
          {scan.status === "queued"
            ? "The scan will start as soon as a concurrent slot frees up."
            : "Results appear here as soon as nmap finishes and the output is parsed."}
        </p>
      </div>
      <div className="text-right">
        <p className="eyebrow">Elapsed</p>
        <p className="tabular text-sm font-medium text-foreground" aria-live="polite">
          {formatDuration(elapsed)}
        </p>
        {timeoutSeconds ? (
          <p className="text-xs text-subtle">of {formatDuration(timeoutSeconds)} limit</p>
        ) : null}
      </div>
    </div>
  );
}

function elapsedSince(iso: string): number {
  const started = new Date(iso).getTime();
  if (Number.isNaN(started)) return 0;
  return Math.max(0, (Date.now() - started) / 1000);
}
