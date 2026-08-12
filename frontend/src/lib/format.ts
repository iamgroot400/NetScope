/** Display formatting helpers shared across pages. */

import type { ScanProfileKey, ScanStatus } from "@/types/api";

export const PROFILE_LABELS: Record<ScanProfileKey, string> = {
  quick: "Quick",
  service: "Service",
  full_tcp: "Full TCP",
  custom: "Custom",
};

/** Human-readable duration: "42s", "3m 12s", "1h 04m". */
export function formatDuration(seconds: number | null | undefined): string {
  if (seconds === null || seconds === undefined) return "—";
  if (seconds < 1) return `${(seconds * 1000).toFixed(0)}ms`;
  if (seconds < 60) return `${seconds.toFixed(seconds < 10 ? 2 : 0)}s`;

  const total = Math.round(seconds);
  const hours = Math.floor(total / 3600);
  const minutes = Math.floor((total % 3600) / 60);
  const secs = total % 60;

  if (hours > 0) return `${hours}h ${String(minutes).padStart(2, "0")}m`;
  return `${minutes}m ${String(secs).padStart(2, "0")}s`;
}

/** Absolute local timestamp. Backend sends UTC with an explicit offset. */
export function formatDateTime(value: string | null | undefined): string {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "—";
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}

/** Relative time such as "4 minutes ago"; falls back to a date past a week. */
export function formatRelative(value: string | null | undefined): string {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "—";

  const diffSeconds = (date.getTime() - Date.now()) / 1000;
  const absolute = Math.abs(diffSeconds);

  if (absolute > 604_800) return formatDateTime(value);

  const formatter = new Intl.RelativeTimeFormat(undefined, { numeric: "auto" });
  const divisions: [number, Intl.RelativeTimeFormatUnit][] = [
    [60, "second"],
    [3600, "minute"],
    [86_400, "hour"],
    [604_800, "day"],
  ];

  if (absolute < 60) return formatter.format(Math.round(diffSeconds), "second");
  for (let index = 1; index < divisions.length; index += 1) {
    const [limit, unit] = divisions[index];
    if (absolute < limit) {
      const [previousLimit] = divisions[index - 1];
      return formatter.format(Math.round(diffSeconds / previousLimit), unit);
    }
  }
  return formatter.format(Math.round(diffSeconds / 604_800), "week");
}

export function formatLatency(seconds: number | null | undefined): string {
  if (seconds === null || seconds === undefined) return "—";
  return `${(seconds * 1000).toFixed(seconds < 0.01 ? 2 : 1)} ms`;
}

/** Compact integer display: 1234 → "1,234". */
export function formatNumber(value: number | null | undefined): string {
  if (value === null || value === undefined) return "—";
  return new Intl.NumberFormat().format(value);
}

/** "OpenSSH 8.9p1" from a product/version pair. */
export function formatVersion(
  product: string | null | undefined,
  version: string | null | undefined,
): string {
  const parts = [product, version].filter(Boolean);
  return parts.length ? parts.join(" ") : "—";
}

export const STATUS_LABELS: Record<ScanStatus, string> = {
  queued: "Queued",
  running: "Running",
  completed: "Completed",
  failed: "Failed",
  timeout: "Timed out",
  cancelled: "Cancelled",
};

export const ACTIVE_STATUSES: ScanStatus[] = ["queued", "running"];

export function isActive(status: ScanStatus): boolean {
  return ACTIVE_STATUSES.includes(status);
}

/** Sort IPv4 addresses numerically so .9 comes before .10. */
export function compareIpAddresses(a: string, b: string): number {
  const parse = (value: string) => {
    const octets = value.split(".");
    if (octets.length !== 4) return null;
    const numbers = octets.map(Number);
    if (numbers.some((octet) => Number.isNaN(octet))) return null;
    return numbers.reduce((total, octet) => total * 256 + octet, 0);
  };

  const left = parse(a);
  const right = parse(b);
  if (left !== null && right !== null) return left - right;
  return a.localeCompare(b);
}
