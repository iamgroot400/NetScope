"use client";

import { Search } from "lucide-react";
import Link from "next/link";
import { useMemo, useState } from "react";

import { HostStateBadge } from "@/components/status-badge";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import {
  SortableHead,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { compareIpAddresses, formatRelative } from "@/lib/format";
import type { HostListItem } from "@/types/api";

type SortKey = "ip_address" | "open_port_count" | "scan_count" | "last_seen";
type Direction = "asc" | "desc";

export function HostList({ hosts }: { hosts: HostListItem[] }) {
  const [query, setQuery] = useState("");
  const [sortKey, setSortKey] = useState<SortKey>("ip_address");
  const [direction, setDirection] = useState<Direction>("asc");

  function toggleSort(key: SortKey) {
    if (key === sortKey) {
      setDirection((current) => (current === "asc" ? "desc" : "asc"));
    } else {
      setSortKey(key);
      setDirection(key === "ip_address" ? "asc" : "desc");
    }
  }

  const rows = useMemo(() => {
    const needle = query.trim().toLowerCase();
    const filtered = hosts.filter((host) => {
      if (!needle) return true;
      return [host.ip_address, host.hostname, host.os_name]
        .filter(Boolean)
        .join(" ")
        .toLowerCase()
        .includes(needle);
    });

    const factor = direction === "asc" ? 1 : -1;
    return [...filtered].sort((a, b) => {
      switch (sortKey) {
        case "ip_address":
          return compareIpAddresses(a.ip_address, b.ip_address) * factor;
        case "last_seen":
          return (
            (new Date(a.last_seen ?? 0).getTime() - new Date(b.last_seen ?? 0).getTime()) *
            factor
          );
        default:
          return ((a[sortKey] ?? 0) - (b[sortKey] ?? 0)) * factor;
      }
    });
  }, [hosts, query, sortKey, direction]);

  return (
    <div className="space-y-4">
      <div className="relative max-w-md">
        <Search
          className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-subtle"
          aria-hidden
        />
        <Input
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="Search by address, hostname, or OS…"
          className="pl-9"
          aria-label="Search hosts"
        />
      </div>

      <Card>
        {rows.length === 0 ? (
          <p className="px-5 py-8 text-center text-sm text-subtle">
            No hosts match that search.
          </p>
        ) : (
          <Table>
            <caption className="sr-only">Discovered hosts across all scans</caption>
            <TableHeader>
              <TableRow>
                <SortableHead
                  label="Address"
                  active={sortKey === "ip_address"}
                  direction={direction}
                  onClick={() => toggleSort("ip_address")}
                />
                <TableHead>Hostname</TableHead>
                <TableHead className="hidden md:table-cell">Operating system</TableHead>
                <TableHead className="w-24">State</TableHead>
                <SortableHead
                  label="Open"
                  active={sortKey === "open_port_count"}
                  direction={direction}
                  onClick={() => toggleSort("open_port_count")}
                  className="w-20"
                />
                <SortableHead
                  label="Scans"
                  active={sortKey === "scan_count"}
                  direction={direction}
                  onClick={() => toggleSort("scan_count")}
                  className="w-20"
                />
                <SortableHead
                  label="Last seen"
                  active={sortKey === "last_seen"}
                  direction={direction}
                  onClick={() => toggleSort("last_seen")}
                  className="hidden w-36 lg:table-cell"
                />
              </TableRow>
            </TableHeader>
            <TableBody>
              {rows.map((host) => (
                <TableRow key={host.ip_address}>
                  <TableCell>
                    <Link
                      href={`/hosts/${encodeURIComponent(host.ip_address)}`}
                      className="data font-medium text-foreground hover:text-primary hover:underline"
                    >
                      {host.ip_address}
                    </Link>
                  </TableCell>
                  <TableCell className="max-w-0 truncate text-muted">
                    {host.hostname ?? "—"}
                  </TableCell>
                  <TableCell className="hidden max-w-0 truncate text-muted md:table-cell">
                    {host.os_name ?? "—"}
                  </TableCell>
                  <TableCell>
                    <HostStateBadge state={host.state} />
                  </TableCell>
                  <TableCell className="tabular text-muted">
                    {host.open_port_count}
                  </TableCell>
                  <TableCell className="tabular text-muted">{host.scan_count}</TableCell>
                  <TableCell className="hidden text-xs text-subtle lg:table-cell">
                    {formatRelative(host.last_seen)}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </Card>
    </div>
  );
}
