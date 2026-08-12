"use client";

import { ArrowRight, GitCompare, Minus, Plus, RefreshCw } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { formatRelative } from "@/lib/format";
import type { PortChange, ScanComparison, ScanSummary } from "@/types/api";

export function CompareView({
  scans,
  comparison,
  baselineId,
  currentId,
}: {
  scans: ScanSummary[];
  comparison: ScanComparison | null;
  baselineId: string;
  currentId: string;
}) {
  const router = useRouter();
  const [baseline, setBaseline] = useState(baselineId);
  const [current, setCurrent] = useState(currentId);

  const canCompare = baseline && current && baseline !== current;

  if (scans.length < 2) {
    return (
      <Card>
        <EmptyState
          icon={GitCompare}
          title="Not enough scans to compare"
          description="Comparison needs two completed scans. Run the same target twice to see what changed between them."
        />
      </Card>
    );
  }

  return (
    <div className="space-y-6">
      <Card>
        <div className="flex flex-col gap-3 p-5 lg:flex-row lg:items-end">
          <div className="flex-1 space-y-1.5">
            <label htmlFor="baseline" className="eyebrow block">
              Baseline (earlier)
            </label>
            <Select value={baseline} onValueChange={setBaseline}>
              <SelectTrigger id="baseline">
                <SelectValue placeholder="Select a scan" />
              </SelectTrigger>
              <SelectContent>
                {scans.map((scan) => (
                  <SelectItem key={scan.id} value={scan.id}>
                    {scan.target} — {formatRelative(scan.created_at)}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          <ArrowRight className="hidden size-4 shrink-0 self-center text-subtle lg:mb-2.5 lg:block" aria-hidden />

          <div className="flex-1 space-y-1.5">
            <label htmlFor="current" className="eyebrow block">
              Current (later)
            </label>
            <Select value={current} onValueChange={setCurrent}>
              <SelectTrigger id="current">
                <SelectValue placeholder="Select a scan" />
              </SelectTrigger>
              <SelectContent>
                {scans.map((scan) => (
                  <SelectItem key={scan.id} value={scan.id}>
                    {scan.target} — {formatRelative(scan.created_at)}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          <Button
            disabled={!canCompare}
            onClick={() =>
              router.push(
                `/scans/compare?baseline=${encodeURIComponent(baseline)}&current=${encodeURIComponent(current)}`,
              )
            }
          >
            Compare
          </Button>
        </div>
      </Card>

      {!comparison ? (
        <Card>
          <EmptyState
            icon={GitCompare}
            title="Select two scans"
            description="Choose an earlier scan and a later one, then compare them to see the delta."
          />
        </Card>
      ) : (
        <ComparisonResult comparison={comparison} />
      )}
    </div>
  );
}

function ComparisonResult({ comparison }: { comparison: ScanComparison }) {
  const unchanged =
    comparison.hosts_added.length === 0 &&
    comparison.hosts_removed.length === 0 &&
    comparison.ports_opened.length === 0 &&
    comparison.ports_closed.length === 0 &&
    comparison.services_changed.length === 0;

  if (unchanged) {
    return (
      <Card>
        <EmptyState
          title="No changes detected"
          description="Both scans observed the same hosts, the same open ports, and the same service versions."
        />
      </Card>
    );
  }

  return (
    <div className="space-y-4">
      <div className="grid gap-4 lg:grid-cols-2">
        <HostDelta
          title="Hosts appeared"
          tone="success"
          icon={Plus}
          addresses={comparison.hosts_added}
          emptyMessage="No new hosts."
        />
        <HostDelta
          title="Hosts no longer responding"
          tone="muted"
          icon={Minus}
          addresses={comparison.hosts_removed}
          emptyMessage="No hosts disappeared."
        />
      </div>

      <PortDelta
        title="Ports opened"
        description="Ports that are open now but were not open in the baseline."
        tone="warning"
        changes={comparison.ports_opened}
      />
      <PortDelta
        title="Ports closed"
        description="Ports that were open in the baseline and are not open now."
        tone="success"
        changes={comparison.ports_closed}
      />
      <PortDelta
        title="Service changed"
        description="Ports that stayed open but now report a different service or version."
        tone="info"
        changes={comparison.services_changed}
        showVersions
      />
    </div>
  );
}

function HostDelta({
  title,
  addresses,
  icon: Icon,
  tone,
  emptyMessage,
}: {
  title: string;
  addresses: string[];
  icon: typeof Plus;
  tone: "success" | "muted";
  emptyMessage: string;
}) {
  return (
    <Card>
      <CardHeader className="flex-row items-center gap-2">
        <Icon
          className={`size-4 ${tone === "success" ? "text-success" : "text-subtle"}`}
          aria-hidden
        />
        <CardTitle>
          {title}
          <span className="ml-1.5 font-normal text-subtle">({addresses.length})</span>
        </CardTitle>
      </CardHeader>
      {addresses.length === 0 ? (
        <p className="px-5 py-4 text-sm text-subtle">{emptyMessage}</p>
      ) : (
        <ul className="flex flex-wrap gap-2 p-4">
          {addresses.map((address) => (
            <li
              key={address}
              className="data rounded-control border border-border px-2 py-1 text-xs text-foreground"
            >
              {address}
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}

function PortDelta({
  title,
  description,
  changes,
  tone,
  showVersions = false,
}: {
  title: string;
  description: string;
  changes: PortChange[];
  tone: "success" | "warning" | "info";
  showVersions?: boolean;
}) {
  if (changes.length === 0) return null;

  const toneClass = {
    success: "text-success",
    warning: "text-warning",
    info: "text-info",
  }[tone];

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <RefreshCw className={`size-4 ${toneClass}`} aria-hidden />
          {title}
          <span className="font-normal text-subtle">({changes.length})</span>
        </CardTitle>
        <p className="text-xs text-muted">{description}</p>
      </CardHeader>
      <ul className="divide-y divide-border">
        {changes.map((change) => (
          <li
            key={`${change.ip_address}-${change.protocol}-${change.number}`}
            className="flex flex-wrap items-baseline gap-x-4 gap-y-1 px-5 py-2.5"
          >
            <span className="data w-32 text-foreground">{change.ip_address}</span>
            <span className="data w-20 text-foreground">
              {change.number}/{change.protocol}
            </span>
            <span className="text-xs text-muted">
              {change.before_state}
              <ArrowRight className="mx-1 inline size-3" aria-hidden />
              <span className={toneClass}>{change.after_state}</span>
            </span>
            {showVersions ? (
              <span className="text-xs text-subtle">
                {change.before_service ?? "—"}
                {change.before_version ? ` ${change.before_version}` : ""}
                <ArrowRight className="mx-1 inline size-3" aria-hidden />
                {change.after_service ?? "—"}
                {change.after_version ? ` ${change.after_version}` : ""}
              </span>
            ) : change.after_service ? (
              <span className="text-xs text-subtle">{change.after_service}</span>
            ) : null}
          </li>
        ))}
      </ul>
    </Card>
  );
}
