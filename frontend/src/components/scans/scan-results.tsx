"use client";

import { Search, ServerOff } from "lucide-react";
import Link from "next/link";
import { useMemo, useState } from "react";

import { PortTable } from "@/components/scans/port-table";
import { HostStateBadge } from "@/components/status-badge";
import { Card } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { formatLatency } from "@/lib/format";
import type { Host } from "@/types/api";

/**
 * Results for one scan, grouped by host.
 *
 * Grouping beats one flat table here: an analyst reasons per machine ("what is
 * 10.0.0.5 running?"), and the host header carries the OS/MAC context that
 * would otherwise repeat on every row.
 */
export function ScanResults({ hosts }: { hosts: Host[] }) {
  const [query, setQuery] = useState("");
  const [stateFilter, setStateFilter] = useState("open");
  const [serviceFilter, setServiceFilter] = useState("all");

  const services = useMemo(() => {
    const names = new Set<string>();
    for (const host of hosts) {
      for (const port of host.ports) {
        if (port.service?.name) names.add(port.service.name);
      }
    }
    return [...names].sort();
  }, [hosts]);

  const visibleHosts = useMemo(() => {
    const needle = query.trim().toLowerCase();

    return hosts.filter((host) => {
      if (serviceFilter !== "all") {
        const hasService = host.ports.some(
          (port) => port.service?.name === serviceFilter,
        );
        if (!hasService) return false;
      }

      if (!needle) return true;

      // Match the host itself, or any of its ports — searching "nginx" should
      // surface the machines running it, not hide them.
      const hostMatch = [host.ip_address, host.hostname, host.os_name]
        .filter(Boolean)
        .join(" ")
        .toLowerCase()
        .includes(needle);
      if (hostMatch) return true;

      return host.ports.some((port) =>
        [String(port.number), port.service?.name, port.service?.product]
          .filter(Boolean)
          .join(" ")
          .toLowerCase()
          .includes(needle),
      );
    });
  }, [hosts, query, serviceFilter]);

  if (hosts.length === 0) {
    return (
      <Card>
        <EmptyState
          icon={ServerOff}
          title="No hosts responded"
          description="The scan completed without finding a live host at this target. If the network blocks ping, try a custom scan with host discovery skipped."
        />
      </Card>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
        <div className="relative flex-1">
          <Search
            className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-subtle"
            aria-hidden
          />
          <Input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Search hosts, ports, services…"
            className="pl-9"
            aria-label="Search results"
          />
        </div>

        <Select value={stateFilter} onValueChange={setStateFilter}>
          <SelectTrigger className="sm:w-44" aria-label="Filter by port state">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="open">Open ports</SelectItem>
            <SelectItem value="filtered">Filtered ports</SelectItem>
            <SelectItem value="closed">Closed ports</SelectItem>
            <SelectItem value="all">All states</SelectItem>
          </SelectContent>
        </Select>

        {services.length > 0 ? (
          <Select value={serviceFilter} onValueChange={setServiceFilter}>
            <SelectTrigger className="sm:w-44" aria-label="Filter by service">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All services</SelectItem>
              {services.map((service) => (
                <SelectItem key={service} value={service}>
                  {service}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        ) : null}
      </div>

      {visibleHosts.length === 0 ? (
        <Card>
          <EmptyState
            title="No hosts match those filters"
            description="Try a different search term, or widen the port state filter."
          />
        </Card>
      ) : (
        visibleHosts.map((host) => (
          <Card key={host.id}>
            <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2 border-b border-border px-5 py-3.5">
              <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
                <Link
                  href={`/hosts/${encodeURIComponent(host.ip_address)}`}
                  className="data text-base font-medium text-foreground hover:text-primary hover:underline"
                >
                  {host.ip_address}
                </Link>
                {host.hostname ? (
                  <span className="text-sm text-muted">{host.hostname}</span>
                ) : null}
                <HostStateBadge state={host.state} />
              </div>

              <dl className="flex flex-wrap items-center gap-x-5 gap-y-1 text-xs text-subtle">
                {host.os_name ? (
                  <div className="flex gap-1.5">
                    <dt>OS</dt>
                    <dd className="text-muted">
                      {host.os_name}
                      {host.os_accuracy ? ` (${host.os_accuracy}%)` : ""}
                    </dd>
                  </div>
                ) : null}
                {host.mac_address ? (
                  <div className="flex gap-1.5">
                    <dt>MAC</dt>
                    <dd className="data text-muted">
                      {host.mac_address}
                      {host.mac_vendor ? ` · ${host.mac_vendor}` : ""}
                    </dd>
                  </div>
                ) : null}
                {host.latency_seconds !== null ? (
                  <div className="flex gap-1.5">
                    <dt>Latency</dt>
                    <dd className="tabular text-muted">
                      {formatLatency(host.latency_seconds)}
                    </dd>
                  </div>
                ) : null}
              </dl>
            </div>

            <PortTable ports={host.ports} query={query} stateFilter={stateFilter} />
          </Card>
        ))
      )}
    </div>
  );
}
