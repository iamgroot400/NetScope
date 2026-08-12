"use client";

import { ExternalLink, Share2 } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { NetworkGraphView } from "@/components/map/network-graph";
import { Field } from "@/components/metric";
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
import type { GraphNode, NetworkGraph, ScanSummary } from "@/types/api";

export function MapView({
  graph,
  scans,
  activeScanId,
}: {
  graph: NetworkGraph;
  scans: ScanSummary[];
  activeScanId: string;
}) {
  const router = useRouter();
  const [selected, setSelected] = useState<GraphNode | null>(null);

  const hostCount = graph.nodes.filter((node) => node.type === "host").length;
  const portCount = graph.nodes.filter((node) => node.type === "port").length;

  if (hostCount === 0) {
    return (
      <Card>
        <EmptyState
          icon={Share2}
          title="Nothing to map yet"
          description="The network map draws hosts and their open ports. Run a scan that finds at least one live host to populate it."
          action={
            <Button asChild>
              <Link href="/scans/new">New scan</Link>
            </Button>
          }
        />
      </Card>
    );
  }

  const portsForSelected = selected
    ? graph.nodes.filter(
        (node) => node.type === "port" && node.ip_address === selected.ip_address,
      )
    : [];

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <p className="text-sm text-muted">
          <span className="tabular text-foreground">{hostCount}</span> host
          {hostCount === 1 ? "" : "s"} ·{" "}
          <span className="tabular text-foreground">{portCount}</span> open port
          {portCount === 1 ? "" : "s"}
        </p>

        {scans.length > 1 ? (
          <div className="flex items-center gap-2">
            <label htmlFor="scan-select" className="text-xs text-subtle">
              Scan
            </label>
            <Select
              value={activeScanId}
              onValueChange={(value) => {
                setSelected(null);
                router.push(`/map?scan=${encodeURIComponent(value)}`);
              }}
            >
              <SelectTrigger id="scan-select" className="w-64">
                <SelectValue />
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
        ) : null}
      </div>

      <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_19rem]">
        <NetworkGraphView
          graph={graph}
          onSelectHost={setSelected}
          selectedHostIp={selected?.ip_address ?? null}
        />

        <Card className="h-fit">
          <CardHeader>
            <CardTitle>{selected ? "Host detail" : "Selection"}</CardTitle>
          </CardHeader>

          {selected ? (
            <div className="space-y-4 p-5">
              <dl className="space-y-3">
                <Field label="Address" mono>
                  {selected.ip_address}
                </Field>
                {selected.hostname ? (
                  <Field label="Hostname">{selected.hostname}</Field>
                ) : null}
                <Field label="State">{selected.state ?? "unknown"}</Field>
                {selected.os_name ? (
                  <Field label="Operating system">{selected.os_name}</Field>
                ) : null}
                <Field label="Open ports">{selected.open_port_count ?? 0}</Field>
              </dl>

              {portsForSelected.length > 0 ? (
                <div>
                  <p className="eyebrow mb-2">Services</p>
                  <ul className="space-y-1">
                    {portsForSelected
                      .sort((a, b) => (a.port ?? 0) - (b.port ?? 0))
                      .map((port) => (
                        <li
                          key={port.id}
                          className="flex items-baseline justify-between gap-2 border-b border-border pb-1 last:border-0"
                        >
                          <span className="data text-xs text-foreground">
                            {port.port}/{port.protocol}
                          </span>
                          <span className="truncate text-xs text-muted">
                            {port.service ?? "unknown"}
                            {port.product ? ` · ${port.product}` : ""}
                          </span>
                        </li>
                      ))}
                  </ul>
                </div>
              ) : null}

              <Button asChild variant="secondary" size="sm" className="w-full">
                <Link href={`/hosts/${encodeURIComponent(selected.ip_address ?? "")}`}>
                  Open host page
                  <ExternalLink className="size-3.5" aria-hidden />
                </Link>
              </Button>
            </div>
          ) : (
            <p className="px-5 py-6 text-sm text-subtle">
              Select a host in the map to inspect its services.
            </p>
          )}
        </Card>
      </div>
    </div>
  );
}
