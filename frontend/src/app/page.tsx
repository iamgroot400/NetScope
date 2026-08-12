import { Radar } from "lucide-react";
import Link from "next/link";

import { ApiUnavailable } from "@/components/api-unavailable";
import { BarList } from "@/components/bar-list";
import { LatestScanStrip } from "@/components/dashboard/latest-scan-strip";
import { RiskObservations } from "@/components/dashboard/risk-observations";
import { Metric, MetricRow } from "@/components/metric";
import { PageHeader, SectionHeading } from "@/components/page-header";
import { ScanStatusBadge } from "@/components/status-badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { getStatistics, tryRequest } from "@/lib/api";
import { PROFILE_LABELS, formatDuration, formatNumber, formatRelative } from "@/lib/format";

export const dynamic = "force-dynamic";

export const metadata = { title: "Overview" };

export default async function DashboardPage() {
  const statistics = await tryRequest(getStatistics);

  if (!statistics) {
    return (
      <>
        <PageHeader eyebrow="NetScope" title="Network overview" />
        <ApiUnavailable />
      </>
    );
  }

  const hasScans = statistics.total_scans > 0;
  const [latest] = statistics.recent_scans;

  return (
    <>
      <PageHeader
        eyebrow="NetScope"
        title="Network overview"
        description={
          hasScans
            ? `Aggregated across ${formatNumber(statistics.total_scans)} scan${
                statistics.total_scans === 1 ? "" : "s"
              }. Everything shown here was observed on your own network and stored locally.`
            : undefined
        }
      />

      {!hasScans ? (
        <Card>
          <EmptyState
            icon={Radar}
            title="No scans yet"
            description="NetScope has not performed a scan yet. Run an authorized scan to begin analyzing your network."
            action={
              <Button asChild>
                <Link href="/scans/new">Create your first scan</Link>
              </Button>
            }
          />
        </Card>
      ) : (
        <div className="space-y-6">
          {latest ? <LatestScanStrip scan={latest} /> : null}

          <MetricRow columns={4}>
            <Metric
              label="Hosts discovered"
              value={formatNumber(statistics.unique_hosts)}
              hint={`${formatNumber(statistics.hosts_up)} responding`}
            />
            <Metric
              label="Open ports"
              value={formatNumber(statistics.open_ports)}
              tone={statistics.open_ports > 0 ? "success" : "default"}
            />
            <Metric
              label="Services identified"
              value={formatNumber(statistics.unique_services)}
            />
            <Metric
              label="OS fingerprints"
              value={formatNumber(statistics.os_guesses)}
              hint={
                statistics.average_scan_duration
                  ? `avg scan ${formatDuration(statistics.average_scan_duration)}`
                  : undefined
              }
            />
          </MetricRow>

          <div className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_minmax(0,1.15fr)]">
            <Card>
              <CardHeader>
                <CardTitle>Port distribution</CardTitle>
              </CardHeader>
              <BarList
                items={statistics.top_ports.map((item) => ({
                  label: item.port,
                  meta: item.service ?? item.protocol,
                  value: item.count,
                }))}
                emptyMessage="No open ports observed yet."
              />
            </Card>

            <Card>
              <CardHeader className="flex-row items-center justify-between">
                <CardTitle>Recent activity</CardTitle>
                <Link
                  href="/scans"
                  className="text-xs text-primary transition-colors hover:underline"
                >
                  All scans
                </Link>
              </CardHeader>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Target</TableHead>
                    <TableHead>Profile</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead className="text-right">Duration</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {statistics.recent_scans.map((scan) => (
                    <TableRow key={scan.id}>
                      <TableCell className="max-w-0">
                        <Link
                          href={`/scans/${scan.id}`}
                          className="data block truncate text-foreground hover:text-primary hover:underline"
                        >
                          {scan.target}
                        </Link>
                        <span className="text-xs text-subtle">
                          {formatRelative(scan.created_at)}
                        </span>
                      </TableCell>
                      <TableCell className="text-xs text-muted">
                        {PROFILE_LABELS[scan.profile]}
                      </TableCell>
                      <TableCell>
                        <ScanStatusBadge status={scan.status} />
                      </TableCell>
                      <TableCell className="text-right text-xs tabular text-muted">
                        {formatDuration(scan.duration_seconds)}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </Card>
          </div>

          {statistics.risk_indicators.length > 0 ? (
            <section>
              <SectionHeading>Exposure observations</SectionHeading>
              <Card>
                <RiskObservations indicators={statistics.risk_indicators} />
                <p className="border-t border-border px-5 py-2.5 text-xs text-subtle">
                  Derived from observed ports and service banners. NetScope does not
                  test for vulnerabilities and makes no claim about exploitability.
                </p>
              </Card>
            </section>
          ) : null}

          <div className="grid gap-6 lg:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle>Services</CardTitle>
              </CardHeader>
              <BarList
                items={statistics.top_services.map((item) => ({
                  label: item.label,
                  value: item.count,
                }))}
                emptyMessage="No services identified yet. Run a Service or Full TCP scan to fingerprint them."
              />
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Operating systems</CardTitle>
              </CardHeader>
              <BarList
                items={statistics.os_distribution.map((item) => ({
                  label: item.label,
                  value: item.count,
                }))}
                emptyMessage="No OS fingerprints. OS detection needs privileged mode — see Settings."
              />
            </Card>
          </div>
        </div>
      )}
    </>
  );
}
