"use client";

import { Search, Trash2 } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useMemo, useState } from "react";
import { toast } from "sonner";

import { ConfirmDialog } from "@/components/confirm-dialog";
import { ScanStatusBadge } from "@/components/status-badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  SortableHead,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { deleteScan } from "@/lib/client";
import {
  PROFILE_LABELS,
  formatDateTime,
  formatDuration,
  formatNumber,
} from "@/lib/format";
import type { ScanStatus, ScanSummary } from "@/types/api";

type SortKey = "created_at" | "target" | "duration_seconds" | "hosts_up" | "open_ports_total";
type Direction = "asc" | "desc";

export function ScanHistoryTable({ scans }: { scans: ScanSummary[] }) {
  const router = useRouter();
  const [query, setQuery] = useState("");
  const [status, setStatus] = useState<ScanStatus | "all">("all");
  const [sortKey, setSortKey] = useState<SortKey>("created_at");
  const [direction, setDirection] = useState<Direction>("desc");

  function toggleSort(key: SortKey) {
    if (key === sortKey) {
      setDirection((current) => (current === "asc" ? "desc" : "asc"));
    } else {
      setSortKey(key);
      setDirection(key === "created_at" ? "desc" : "asc");
    }
  }

  const rows = useMemo(() => {
    const needle = query.trim().toLowerCase();
    const filtered = scans.filter((scan) => {
      if (status !== "all" && scan.status !== status) return false;
      if (!needle) return true;
      return (
        scan.target.toLowerCase().includes(needle) ||
        scan.id.toLowerCase().includes(needle) ||
        PROFILE_LABELS[scan.profile].toLowerCase().includes(needle)
      );
    });

    const factor = direction === "asc" ? 1 : -1;
    return [...filtered].sort((a, b) => {
      switch (sortKey) {
        case "target":
          return a.target.localeCompare(b.target) * factor;
        case "created_at":
          return (
            (new Date(a.created_at).getTime() - new Date(b.created_at).getTime()) * factor
          );
        default:
          return ((a[sortKey] ?? 0) - (b[sortKey] ?? 0)) * factor;
      }
    });
  }, [scans, query, status, sortKey, direction]);

  async function handleDelete(scan: ScanSummary) {
    try {
      await deleteScan(scan.id);
      toast.success("Scan deleted", { description: scan.target });
      router.refresh();
    } catch (error) {
      toast.error("Could not delete scan", {
        description: error instanceof Error ? error.message : undefined,
      });
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-col gap-2 sm:flex-row">
        <div className="relative flex-1">
          <Search
            className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-subtle"
            aria-hidden
          />
          <Input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Search by target, profile, or scan ID…"
            className="pl-9"
            aria-label="Search scans"
          />
        </div>
        <Select value={status} onValueChange={(value) => setStatus(value as typeof status)}>
          <SelectTrigger className="sm:w-44" aria-label="Filter by status">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All statuses</SelectItem>
            <SelectItem value="completed">Completed</SelectItem>
            <SelectItem value="running">Running</SelectItem>
            <SelectItem value="queued">Queued</SelectItem>
            <SelectItem value="failed">Failed</SelectItem>
            <SelectItem value="timeout">Timed out</SelectItem>
            <SelectItem value="cancelled">Cancelled</SelectItem>
          </SelectContent>
        </Select>
      </div>

      <Card>
        {rows.length === 0 ? (
          <p className="px-5 py-8 text-center text-sm text-subtle">
            No scans match those filters.
          </p>
        ) : (
          <Table>
            <caption className="sr-only">Scan history</caption>
            <TableHeader>
              <TableRow>
                <SortableHead
                  label="Target"
                  active={sortKey === "target"}
                  direction={direction}
                  onClick={() => toggleSort("target")}
                />
                <TableHead className="w-28">Profile</TableHead>
                <TableHead className="w-32">Status</TableHead>
                <SortableHead
                  label="Hosts"
                  active={sortKey === "hosts_up"}
                  direction={direction}
                  onClick={() => toggleSort("hosts_up")}
                  className="w-20"
                />
                <SortableHead
                  label="Ports"
                  active={sortKey === "open_ports_total"}
                  direction={direction}
                  onClick={() => toggleSort("open_ports_total")}
                  className="w-20"
                />
                <SortableHead
                  label="Duration"
                  active={sortKey === "duration_seconds"}
                  direction={direction}
                  onClick={() => toggleSort("duration_seconds")}
                  className="w-24"
                />
                <SortableHead
                  label="Started"
                  active={sortKey === "created_at"}
                  direction={direction}
                  onClick={() => toggleSort("created_at")}
                  className="hidden w-44 lg:table-cell"
                />
                <TableHead className="w-12">
                  <span className="sr-only">Actions</span>
                </TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {rows.map((scan) => (
                <TableRow key={scan.id}>
                  <TableCell className="max-w-0">
                    <Link
                      href={`/scans/${scan.id}`}
                      className="data block truncate font-medium text-foreground hover:text-primary hover:underline"
                    >
                      {scan.target}
                    </Link>
                    {scan.error_message ? (
                      <span className="block truncate text-xs text-danger">
                        {scan.error_message}
                      </span>
                    ) : null}
                  </TableCell>
                  <TableCell className="text-xs text-muted">
                    {PROFILE_LABELS[scan.profile]}
                  </TableCell>
                  <TableCell>
                    <ScanStatusBadge status={scan.status} />
                  </TableCell>
                  <TableCell className="tabular text-muted">
                    {formatNumber(scan.hosts_up)}
                  </TableCell>
                  <TableCell className="tabular text-muted">
                    {formatNumber(scan.open_ports_total)}
                  </TableCell>
                  <TableCell className="tabular text-muted">
                    {formatDuration(scan.duration_seconds)}
                  </TableCell>
                  <TableCell className="hidden text-xs text-subtle lg:table-cell">
                    {formatDateTime(scan.created_at)}
                  </TableCell>
                  <TableCell>
                    <ConfirmDialog
                      trigger={
                        <Button
                          variant="ghost"
                          size="icon"
                          className="size-7 text-subtle hover:text-danger"
                          aria-label={`Delete scan of ${scan.target}`}
                        >
                          <Trash2 className="size-3.5" aria-hidden />
                        </Button>
                      }
                      title="Delete this scan?"
                      description={`Deleting the scan of ${scan.target} also removes every host, port and service it recorded. This cannot be undone.`}
                      confirmLabel="Delete scan"
                      onConfirm={() => handleDelete(scan)}
                    />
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
