import Link from "next/link";
import { notFound } from "next/navigation";

import { HostNotes } from "@/components/hosts/host-notes";
import { Field } from "@/components/metric";
import { PageHeader, SectionHeading } from "@/components/page-header";
import { HostStateBadge, PortStateBadge, ScanStatusBadge } from "@/components/status-badge";
import { Card, CardContent } from "@/components/ui/card";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { ApiError, getHost, getHostNotes, tryRequest } from "@/lib/api";
import {
  PROFILE_LABELS,
  formatDateTime,
  formatRelative,
  formatVersion,
} from "@/lib/format";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ ip: string }> }) {
  const { ip } = await params;
  return { title: decodeURIComponent(ip) };
}

export default async function HostDetailPage({
  params,
}: {
  params: Promise<{ ip: string }>;
}) {
  const { ip } = await params;
  const address = decodeURIComponent(ip);

  let host;
  try {
    host = await getHost(address);
  } catch (error) {
    if (error instanceof ApiError && (error.status === 404 || error.status === 400)) {
      notFound();
    }
    throw error;
  }

  const notes = (await tryRequest(() => getHostNotes(address))) ?? [];
  const openPorts = host.ports.filter((port) => port.state === "open");
  const otherPorts = host.ports.filter((port) => port.state !== "open");
  const services = openPorts.filter((port) => port.service_name);

  return (
    <>
      <PageHeader
        eyebrow="Host"
        title={<span className="data">{host.ip_address}</span>}
        description={
          <span className="flex flex-wrap items-center gap-x-3 gap-y-1">
            <HostStateBadge state={host.state} />
            {host.hostname ? <span>{host.hostname}</span> : null}
            <span aria-hidden>·</span>
            <span>last seen {formatRelative(host.last_seen)}</span>
          </span>
        }
      />

      <div className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_22rem]">
        <div className="space-y-6">
          <Card>
            <CardContent>
              <dl className="grid gap-x-6 gap-y-4 sm:grid-cols-3">
                <Field label="Hostname">{host.hostname ?? "Not resolved"}</Field>
                <Field label="Operating system">
                  {host.os_name ?? "Not detected"}
                  {host.os_accuracy ? (
                    <span className="text-subtle"> ({host.os_accuracy}% confidence)</span>
                  ) : null}
                </Field>
                <Field label="MAC address" mono>
                  {host.mac_address ?? "—"}
                  {host.mac_vendor ? (
                    <span className="font-sans text-subtle"> · {host.mac_vendor}</span>
                  ) : null}
                </Field>
                <Field label="Open ports">{host.open_port_count}</Field>
                <Field label="Times scanned">{host.scan_count}</Field>
                <Field label="First seen">{formatDateTime(host.first_seen)}</Field>
              </dl>
            </CardContent>
          </Card>

          <section>
            <SectionHeading>Open ports</SectionHeading>
            <Card>
              {openPorts.length === 0 ? (
                <p className="px-5 py-6 text-sm text-subtle">
                  No open ports were observed on this host.
                </p>
              ) : (
                <Table>
                  <caption className="sr-only">Open ports on {host.ip_address}</caption>
                  <TableHeader>
                    <TableRow>
                      <TableHead className="w-24">Port</TableHead>
                      <TableHead className="w-20">Protocol</TableHead>
                      <TableHead className="w-36">Service</TableHead>
                      <TableHead>Version</TableHead>
                      <TableHead className="hidden lg:table-cell">Extra info</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {openPorts.map((port) => (
                      <TableRow key={`${port.protocol}-${port.number}`}>
                        <TableCell className="data font-medium text-foreground">
                          {port.number}
                        </TableCell>
                        <TableCell className="data uppercase text-muted">
                          {port.protocol}
                        </TableCell>
                        <TableCell className="data text-foreground">
                          {port.service_name ?? "—"}
                        </TableCell>
                        <TableCell className="text-muted">
                          {formatVersion(port.product, port.version)}
                        </TableCell>
                        <TableCell className="hidden text-xs text-subtle lg:table-cell">
                          {port.extra_info ?? "—"}
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              )}
            </Card>
          </section>

          {services.length > 0 ? (
            <section>
              <SectionHeading>Services</SectionHeading>
              <Card>
                <ul className="divide-y divide-border">
                  {services.map((port) => (
                    <li
                      key={`${port.protocol}-${port.number}`}
                      className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1 px-5 py-3"
                    >
                      <div className="min-w-0">
                        <p className="data text-sm font-medium text-foreground">
                          {port.service_name}
                        </p>
                        <p className="mt-0.5 text-xs text-muted">
                          {formatVersion(port.product, port.version)}
                          {port.extra_info ? ` — ${port.extra_info}` : ""}
                        </p>
                      </div>
                      <span className="data text-xs text-subtle">
                        {port.number}/{port.protocol}
                      </span>
                    </li>
                  ))}
                </ul>
              </Card>
            </section>
          ) : null}

          {otherPorts.length > 0 ? (
            <section>
              <SectionHeading>Other observed ports ({otherPorts.length})</SectionHeading>
              <Card>
                <ul className="flex flex-wrap gap-2 p-4">
                  {otherPorts.map((port) => (
                    <li
                      key={`${port.protocol}-${port.number}`}
                      className="flex items-center gap-1.5 rounded-control border border-border px-2 py-1"
                    >
                      <span className="data text-xs text-muted">
                        {port.number}/{port.protocol}
                      </span>
                      <PortStateBadge state={port.state} />
                    </li>
                  ))}
                </ul>
              </Card>
            </section>
          ) : null}
        </div>

        <aside className="space-y-6">
          <section>
            <SectionHeading>Notes</SectionHeading>
            <Card>
              <HostNotes ipAddress={host.ip_address} initialNotes={notes} />
            </Card>
          </section>

          <section>
            <SectionHeading>Scan history</SectionHeading>
            <Card>
              <ul className="divide-y divide-border">
                {host.scans.map((scan) => (
                  <li key={scan.id}>
                    <Link
                      href={`/scans/${scan.id}`}
                      className="block px-5 py-3 transition-colors hover:bg-surface-raised"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="data truncate text-sm text-foreground">
                          {scan.target}
                        </span>
                        <ScanStatusBadge status={scan.status} />
                      </div>
                      <p className="mt-1 text-xs text-subtle">
                        {PROFILE_LABELS[scan.profile]} · {formatRelative(scan.created_at)}
                      </p>
                    </Link>
                  </li>
                ))}
              </ul>
            </Card>
          </section>
        </aside>
      </div>
    </>
  );
}
