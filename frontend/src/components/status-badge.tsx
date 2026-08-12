import { Badge, Dot } from "@/components/ui/badge";
import { STATUS_LABELS } from "@/lib/format";
import { cn } from "@/lib/utils";
import type { HostState, RiskSeverity, ScanStatus } from "@/types/api";

type Tone = "neutral" | "success" | "warning" | "danger" | "info" | "primary";

const SCAN_STATUS_TONES: Record<ScanStatus, Tone> = {
  queued: "neutral",
  running: "info",
  completed: "success",
  failed: "danger",
  timeout: "warning",
  cancelled: "neutral",
};

export function ScanStatusBadge({
  status,
  className,
}: {
  status: ScanStatus;
  className?: string;
}) {
  const running = status === "running" || status === "queued";
  return (
    <Badge tone={SCAN_STATUS_TONES[status]} className={className}>
      <Dot className={cn(running && "animate-[pulse-soft_2s_ease-in-out_infinite]")} />
      {STATUS_LABELS[status]}
    </Badge>
  );
}

/**
 * Port state. Only `open` gets a positive colour — filtered is genuinely
 * ambiguous (a firewall dropped the probe), so it reads as a warning rather
 * than a failure.
 */
export function PortStateBadge({ state }: { state: string }) {
  const tone: Tone =
    state === "open"
      ? "success"
      : state === "filtered" || state === "open|filtered"
        ? "warning"
        : "neutral";
  return <Badge tone={tone}>{state}</Badge>;
}

export function HostStateBadge({ state }: { state: HostState }) {
  const tone: Tone = state === "up" ? "success" : state === "down" ? "neutral" : "warning";
  return (
    <Badge tone={tone}>
      <Dot />
      {state}
    </Badge>
  );
}

const SEVERITY_TONES: Record<RiskSeverity, Tone> = {
  high: "danger",
  medium: "warning",
  low: "info",
  info: "neutral",
};

export function SeverityBadge({ severity }: { severity: RiskSeverity }) {
  return (
    <Badge tone={SEVERITY_TONES[severity]} className="uppercase tracking-wide">
      {severity}
    </Badge>
  );
}
