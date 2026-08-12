"use client";

import { useMemo, useState } from "react";

import { PortStateBadge } from "@/components/status-badge";
import {
  SortableHead,
  Table,
  TableBody,
  TableCell,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { formatVersion } from "@/lib/format";
import type { Port } from "@/types/api";

type SortKey = "number" | "state" | "service" | "product";
type Direction = "asc" | "desc";

/**
 * The port table — the densest, most-read surface in NetScope.
 *
 * Column order follows how an analyst reads a result: identity (port,
 * protocol), then verdict (state), then what is behind it (service, version).
 * Sorting is client-side because a single host's port list is small enough that
 * a round trip would be slower than the interaction it replaces.
 */
export function PortTable({
  ports,
  query,
  stateFilter,
}: {
  ports: Port[];
  query: string;
  stateFilter: string;
}) {
  const [sortKey, setSortKey] = useState<SortKey>("number");
  const [direction, setDirection] = useState<Direction>("asc");

  function toggleSort(key: SortKey) {
    if (key === sortKey) {
      setDirection((current) => (current === "asc" ? "desc" : "asc"));
    } else {
      setSortKey(key);
      setDirection("asc");
    }
  }

  const rows = useMemo(() => {
    const needle = query.trim().toLowerCase();

    const filtered = ports.filter((port) => {
      if (stateFilter !== "all" && port.state !== stateFilter) return false;
      if (!needle) return true;
      const haystack = [
        String(port.number),
        port.protocol,
        port.state,
        port.service?.name,
        port.service?.product,
        port.service?.version,
        port.service?.extra_info,
      ]
        .filter(Boolean)
        .join(" ")
        .toLowerCase();
      return haystack.includes(needle);
    });

    const factor = direction === "asc" ? 1 : -1;
    return [...filtered].sort((a, b) => {
      switch (sortKey) {
        case "number":
          return (a.number - b.number) * factor;
        case "state":
          return a.state.localeCompare(b.state) * factor || a.number - b.number;
        case "service":
          return (
            (a.service?.name ?? "~").localeCompare(b.service?.name ?? "~") * factor ||
            a.number - b.number
          );
        case "product":
          return (
            (a.service?.product ?? "~").localeCompare(b.service?.product ?? "~") * factor ||
            a.number - b.number
          );
      }
    });
  }, [ports, query, stateFilter, sortKey, direction]);

  if (rows.length === 0) {
    return (
      <p className="px-5 py-6 text-sm text-subtle">
        {ports.length === 0
          ? "No ports were reported for this host."
          : "No ports match the current filters."}
      </p>
    );
  }

  return (
    <Table>
      <caption className="sr-only">
        Ports discovered on this host, with service and version detail
      </caption>
      <TableHeader>
        <TableRow>
          <SortableHead
            label="Port"
            active={sortKey === "number"}
            direction={direction}
            onClick={() => toggleSort("number")}
            className="w-20"
          />
          <SortableHead
            label="State"
            active={sortKey === "state"}
            direction={direction}
            onClick={() => toggleSort("state")}
            className="w-28"
          />
          <SortableHead
            label="Service"
            active={sortKey === "service"}
            direction={direction}
            onClick={() => toggleSort("service")}
            className="w-40"
          />
          <SortableHead
            label="Version"
            active={sortKey === "product"}
            direction={direction}
            onClick={() => toggleSort("product")}
          />
          <SortableHead
            label="Extra info"
            active={false}
            direction={direction}
            onClick={() => toggleSort("product")}
            className="hidden lg:table-cell"
          />
        </TableRow>
      </TableHeader>
      <TableBody>
        {rows.map((port) => (
          <TableRow key={port.id}>
            <TableCell>
              <span className="data font-medium text-foreground">{port.number}</span>
              <span className="data ml-1 text-subtle">/{port.protocol}</span>
            </TableCell>
            <TableCell>
              <PortStateBadge state={port.state} />
            </TableCell>
            <TableCell className="data text-foreground">
              {port.service?.name ?? "—"}
            </TableCell>
            <TableCell className="text-muted">
              {formatVersion(port.service?.product, port.service?.version)}
              {port.service?.tunnel ? (
                <span className="ml-1.5 text-xs text-info">({port.service.tunnel})</span>
              ) : null}
            </TableCell>
            <TableCell className="hidden text-xs text-subtle lg:table-cell">
              {port.service?.extra_info ?? "—"}
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
