import Link from "next/link";

import { SeverityBadge } from "@/components/status-badge";
import type { RiskIndicator } from "@/types/api";

/**
 * Observations derived from what the scan actually saw.
 *
 * These are exposure notes, not vulnerability findings — NetScope never probes
 * for exploitability, and the wording here is careful to say so rather than
 * implying a CVE-grade result.
 */
export function RiskObservations({ indicators }: { indicators: RiskIndicator[] }) {
  return (
    <ul className="divide-y divide-border">
      {indicators.map((indicator, index) => (
        <li key={index} className="flex flex-col gap-2 px-5 py-3.5 sm:flex-row sm:gap-4">
          <div className="shrink-0 pt-0.5">
            <SeverityBadge severity={indicator.severity} />
          </div>
          <div className="min-w-0 flex-1">
            <p className="text-sm font-medium text-foreground">{indicator.title}</p>
            <p className="mt-0.5 text-xs leading-relaxed text-muted">
              {indicator.description}
            </p>
            <div className="mt-1.5 flex flex-wrap gap-x-3 gap-y-1">
              {indicator.hosts.slice(0, 6).map((host) => (
                <Link
                  key={host}
                  href={`/hosts/${encodeURIComponent(host)}`}
                  className="data text-xs text-primary hover:underline"
                >
                  {host}
                </Link>
              ))}
              {indicator.hosts.length > 6 ? (
                <span className="text-xs text-subtle">
                  +{indicator.hosts.length - 6} more
                </span>
              ) : null}
            </div>
          </div>
        </li>
      ))}
    </ul>
  );
}
