import { ArrowRight } from "lucide-react";
import Link from "next/link";

import { ScanStatusBadge } from "@/components/status-badge";
import { PROFILE_LABELS, formatDuration, formatRelative } from "@/lib/format";
import type { ScanSummary } from "@/types/api";

/**
 * The most recent scan, given top billing.
 *
 * On a recon dashboard the question is almost always "what did I just run, and
 * how did it go?" — so that answer sits above the aggregate counters.
 */
export function LatestScanStrip({ scan }: { scan: ScanSummary }) {
  return (
    <Link
      href={`/scans/${scan.id}`}
      className="group block rounded-panel border border-border bg-surface transition-colors hover:border-border-strong"
    >
      <div className="flex flex-col gap-4 p-5 lg:flex-row lg:items-center lg:justify-between">
        <div className="min-w-0">
          <p className="eyebrow mb-1.5">Most recent scan</p>
          <div className="flex flex-wrap items-center gap-x-3 gap-y-1.5">
            <span className="data text-lg font-medium text-foreground">{scan.target}</span>
            <ScanStatusBadge status={scan.status} />
          </div>
          <p className="mt-1.5 text-xs text-subtle">
            {PROFILE_LABELS[scan.profile]} profile · started {formatRelative(scan.created_at)}
          </p>
        </div>

        <div className="flex items-center gap-6 lg:gap-8">
          <Readout label="Hosts up" value={scan.hosts_up} />
          <Readout label="Open ports" value={scan.open_ports_total} />
          <Readout label="Duration" value={formatDuration(scan.duration_seconds)} />
          <ArrowRight
            className="hidden size-4 shrink-0 text-subtle transition-colors group-hover:text-foreground lg:block"
            aria-hidden
          />
        </div>
      </div>

      {scan.error_message ? (
        <p className="border-t border-border px-5 py-2.5 text-xs text-danger">
          {scan.error_message}
        </p>
      ) : null}
    </Link>
  );
}

function Readout({ label, value }: { label: string; value: string | number }) {
  return (
    <div>
      <p className="eyebrow">{label}</p>
      <p className="mt-0.5 text-base font-medium tabular text-foreground">{value}</p>
    </div>
  );
}
