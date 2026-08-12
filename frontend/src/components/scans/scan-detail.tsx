"use client";

import { Ban, Trash2 } from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { toast } from "sonner";

import { CommandPreview } from "@/components/command-preview";
import { ConfirmDialog } from "@/components/confirm-dialog";
import { Field } from "@/components/metric";
import { PageHeader, SectionHeading } from "@/components/page-header";
import { ExportMenu } from "@/components/scans/export-menu";
import { ScanProgress } from "@/components/scans/scan-progress";
import { ScanResults } from "@/components/scans/scan-results";
import { ScanStatusBadge } from "@/components/status-badge";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { cancelScan, deleteScan, getScan } from "@/lib/client";
import {
  PROFILE_LABELS,
  formatDateTime,
  formatDuration,
  formatNumber,
  isActive,
} from "@/lib/format";
import type { Scan, ScannerStatus } from "@/types/api";

/** How often to re-poll while a scan is queued or running. */
const POLL_INTERVAL_MS = 2000;

export function ScanDetail({
  initialScan,
  scanner,
}: {
  initialScan: Scan;
  scanner: ScannerStatus | null;
}) {
  const router = useRouter();
  const [scan, setScan] = useState(initialScan);
  const active = isActive(scan.status);

  useEffect(() => {
    if (!active) return;

    let cancelled = false;
    const timer = setInterval(async () => {
      try {
        const next = await getScan(scan.id);
        if (cancelled) return;
        setScan(next);
        if (!isActive(next.status)) {
          // Refresh server data so sibling views (history, dashboard) update too.
          router.refresh();
        }
      } catch {
        // A transient failure while polling is not worth interrupting the user;
        // the next tick retries.
      }
    }, POLL_INTERVAL_MS);

    return () => {
      cancelled = true;
      clearInterval(timer);
    };
  }, [active, scan.id, router]);

  async function handleDelete() {
    try {
      await deleteScan(scan.id);
      toast.success("Scan deleted");
      router.push("/scans");
      router.refresh();
    } catch (error) {
      toast.error("Could not delete scan", {
        description: error instanceof Error ? error.message : undefined,
      });
    }
  }

  async function handleCancel() {
    try {
      await cancelScan(scan.id);
      toast.success("Scan cancelled");
      setScan(await getScan(scan.id));
    } catch (error) {
      toast.error("Could not cancel scan", {
        description: error instanceof Error ? error.message : undefined,
      });
    }
  }

  return (
    <>
      <PageHeader
        eyebrow="Scan results"
        title={<span className="data">{scan.target}</span>}
        description={
          <span className="flex flex-wrap items-center gap-x-3 gap-y-1">
            <ScanStatusBadge status={scan.status} />
            <span>{PROFILE_LABELS[scan.profile]} profile</span>
            <span aria-hidden>·</span>
            <span>{formatDateTime(scan.created_at)}</span>
          </span>
        }
        actions={
          <>
            {active ? (
              <Button variant="secondary" size="sm" onClick={handleCancel}>
                <Ban className="size-4" aria-hidden />
                Cancel
              </Button>
            ) : (
              <ExportMenu scanId={scan.id} />
            )}
            <ConfirmDialog
              trigger={
                <Button variant="danger" size="sm">
                  <Trash2 className="size-4" aria-hidden />
                  Delete
                </Button>
              }
              title="Delete this scan?"
              description={`Deleting the scan of ${scan.target} also removes every host, port and service it recorded. This cannot be undone.`}
              confirmLabel="Delete scan"
              onConfirm={handleDelete}
            />
          </>
        }
      />

      <div className="space-y-6">
        {active ? (
          <ScanProgress scan={scan} timeoutSeconds={scanner?.scan_timeout_seconds} />
        ) : null}

        {scan.error_message ? (
          <Alert
            tone={scan.status === "timeout" ? "warning" : "danger"}
            title={scan.status === "timeout" ? "Scan timed out" : "Scan failed"}
          >
            {scan.error_message}
          </Alert>
        ) : null}

        <Card>
          <CardContent>
            <dl className="grid gap-x-6 gap-y-4 sm:grid-cols-3 lg:grid-cols-6">
              <Field label="Target" mono>
                {scan.normalized_target}
              </Field>
              <Field label="Hosts up">
                {formatNumber(scan.hosts_up)}
                <span className="text-subtle"> / {formatNumber(scan.hosts_total)}</span>
              </Field>
              <Field label="Open ports">{formatNumber(scan.open_ports_total)}</Field>
              <Field label="Duration">{formatDuration(scan.duration_seconds)}</Field>
              <Field label="Finished">{formatDateTime(scan.finished_at)}</Field>
              <Field label="nmap">{scan.nmap_version ?? "—"}</Field>
            </dl>
          </CardContent>
        </Card>

        {scan.command ? <CommandPreview command={scan.command} /> : null}

        <section>
          <SectionHeading>
            Hosts &amp; services
            {scan.hosts.length > 0 ? (
              <span className="ml-1.5 font-normal normal-case tracking-normal text-subtle">
                ({scan.hosts.length})
              </span>
            ) : null}
          </SectionHeading>
          {active && scan.hosts.length === 0 ? (
            <Card>
              <div className="space-y-2 p-5" aria-hidden>
                <div className="skeleton h-4 w-40 rounded-md" />
                <div className="skeleton h-3 w-full rounded-md" />
                <div className="skeleton h-3 w-4/5 rounded-md" />
              </div>
            </Card>
          ) : (
            <ScanResults hosts={scan.hosts} />
          )}
        </section>

        {scan.stderr_excerpt ? (
          <details className="rounded-panel border border-border bg-surface px-5 py-3">
            <summary className="cursor-pointer text-sm text-muted hover:text-foreground">
              nmap diagnostic output
            </summary>
            <pre className="data mt-3 overflow-x-auto whitespace-pre-wrap text-xs text-subtle">
              {scan.stderr_excerpt}
            </pre>
          </details>
        ) : null}
      </div>
    </>
  );
}
