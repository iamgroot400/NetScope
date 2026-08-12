"use client";

import { useEffect, useState } from "react";

import { Tooltip } from "@/components/ui/tooltip";
import { getScannerStatus } from "@/lib/client";
import { cn } from "@/lib/utils";
import type { ScannerStatus } from "@/types/api";

/**
 * Live scanner state in the top bar.
 *
 * Every value here comes from `/api/scanner/status` — if the backend is down or
 * nmap is missing, this says so rather than showing a reassuring green dot.
 */
export function ScannerIndicator() {
  const [status, setStatus] = useState<ScannerStatus | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      try {
        const next = await getScannerStatus();
        if (!cancelled) {
          setStatus(next);
          setFailed(false);
        }
      } catch {
        if (!cancelled) setFailed(true);
      }
    }

    load();
    // Cheap poll so an active-scan count stays roughly current.
    const timer = setInterval(load, 15_000);
    return () => {
      cancelled = true;
      clearInterval(timer);
    };
  }, []);

  if (failed) {
    return (
      <StatusPill tone="danger" label="API unreachable">
        The NetScope API is not responding. If you started NetScope with Docker,
        check that the backend container is running.
      </StatusPill>
    );
  }

  if (!status) {
    return <div className="h-6 w-32 skeleton rounded-control" aria-hidden />;
  }

  if (!status.nmap_available) {
    return (
      <StatusPill tone="warning" label="nmap not found">
        Scans cannot run until nmap is installed and on PATH. It ships inside
        the backend container when you use Docker Compose.
      </StatusPill>
    );
  }

  const busy = status.active_scans > 0;
  return (
    <StatusPill
      tone={busy ? "info" : "success"}
      label={busy ? `${status.active_scans} scan running` : `nmap ${status.nmap_version ?? "ready"}`}
      pulse={busy}
    >
      <span className="block">
        nmap {status.nmap_version ?? "unknown"} · {status.nmap_path ?? "on PATH"}
      </span>
      <span className="mt-1 block text-subtle">
        {status.privileged_scans_enabled ? "Privileged" : "Unprivileged"} mode ·{" "}
        {status.active_scans}/{status.max_concurrent_scans} concurrent ·{" "}
        {status.scan_timeout_seconds}s timeout
      </span>
    </StatusPill>
  );
}

function StatusPill({
  tone,
  label,
  pulse,
  children,
}: {
  tone: "success" | "warning" | "danger" | "info";
  label: string;
  pulse?: boolean;
  children: React.ReactNode;
}) {
  const tones = {
    success: "text-success",
    warning: "text-warning",
    danger: "text-danger",
    info: "text-info",
  } as const;

  return (
    <Tooltip content={children} side="bottom">
      <button
        type="button"
        className="flex items-center gap-2 rounded-control border border-border px-2.5 py-1 text-xs text-muted transition-colors hover:border-border-strong"
      >
        <span
          aria-hidden
          className={cn(
            "size-1.5 rounded-full bg-current",
            tones[tone],
            pulse && "animate-[status-pulse_2s_ease-in-out_infinite]",
          )}
        />
        <span className="data text-[12px]">{label}</span>
      </button>
    </Tooltip>
  );
}
