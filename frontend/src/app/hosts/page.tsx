import { Server } from "lucide-react";
import Link from "next/link";

import { ApiUnavailable } from "@/components/api-unavailable";
import { HostList } from "@/components/hosts/host-list";
import { PageHeader } from "@/components/page-header";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { getHosts, tryRequest } from "@/lib/api";

export const dynamic = "force-dynamic";

export const metadata = { title: "Hosts" };

export default async function HostsPage() {
  const hosts = await tryRequest(() => getHosts({ limit: 200 }));

  if (!hosts) {
    return (
      <>
        <PageHeader eyebrow="Inventory" title="Hosts" />
        <ApiUnavailable />
      </>
    );
  }

  return (
    <>
      <PageHeader
        eyebrow="Inventory"
        title="Hosts"
        description={
          hosts.total > 0
            ? "Every address NetScope has observed, aggregated across all scans."
            : undefined
        }
      />

      {hosts.items.length === 0 ? (
        <Card>
          <EmptyState
            icon={Server}
            title="No hosts discovered"
            description="Hosts appear here once a scan finds something responding. Run an authorized scan to populate this view."
            action={
              <Button asChild>
                <Link href="/scans/new">New scan</Link>
              </Button>
            }
          />
        </Card>
      ) : (
        <HostList hosts={hosts.items} />
      )}
    </>
  );
}
