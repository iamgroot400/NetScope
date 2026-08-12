import { Activity } from "lucide-react";
import Link from "next/link";

import { ApiUnavailable } from "@/components/api-unavailable";
import { PageHeader } from "@/components/page-header";
import { ScanHistoryTable } from "@/components/scans/scan-history-table";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { getScans, tryRequest } from "@/lib/api";

export const dynamic = "force-dynamic";

export const metadata = { title: "Scans" };

export default async function ScansPage() {
  const scans = await tryRequest(() => getScans({ limit: 200 }));

  if (!scans) {
    return (
      <>
        <PageHeader eyebrow="History" title="Scans" />
        <ApiUnavailable />
      </>
    );
  }

  return (
    <>
      <PageHeader
        eyebrow="History"
        title="Scans"
        description={
          scans.total > 0
            ? `${scans.total} scan${scans.total === 1 ? "" : "s"} stored locally.`
            : undefined
        }
        actions={
          scans.total > 1 ? (
            <Button asChild variant="secondary" size="sm">
              <Link href="/scans/compare">Compare scans</Link>
            </Button>
          ) : null
        }
      />

      {scans.items.length === 0 ? (
        <Card>
          <EmptyState
            icon={Activity}
            title="No scans yet"
            description="NetScope has not performed a scan yet. Run an authorized scan to begin analyzing your network."
            action={
              <Button asChild>
                <Link href="/scans/new">New scan</Link>
              </Button>
            }
          />
        </Card>
      ) : (
        <ScanHistoryTable scans={scans.items} />
      )}
    </>
  );
}
