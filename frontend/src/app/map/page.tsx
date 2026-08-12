import { ApiUnavailable } from "@/components/api-unavailable";
import { MapView } from "@/components/map/map-view";
import { PageHeader } from "@/components/page-header";
import { getGraph, getScans, tryRequest } from "@/lib/api";

export const dynamic = "force-dynamic";

export const metadata = { title: "Network map" };

export default async function MapPage({
  searchParams,
}: {
  searchParams: Promise<{ scan?: string }>;
}) {
  const { scan } = await searchParams;

  const [graph, scans] = await Promise.all([
    tryRequest(() => getGraph(scan)),
    tryRequest(() => getScans({ limit: 50, status: "completed" })),
  ]);

  if (!graph) {
    return (
      <>
        <PageHeader eyebrow="Visualization" title="Network map" />
        <ApiUnavailable />
      </>
    );
  }

  const completed = scans?.items ?? [];
  const activeScanId = scan ?? graph.scan_id ?? completed[0]?.id ?? "";

  return (
    <>
      <PageHeader
        eyebrow="Visualization"
        title="Network map"
        description="Hosts and the services they expose, drawn from a single scan."
      />
      <MapView graph={graph} scans={completed} activeScanId={activeScanId} />
    </>
  );
}
