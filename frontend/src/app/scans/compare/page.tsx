import { ApiUnavailable } from "@/components/api-unavailable";
import { PageHeader } from "@/components/page-header";
import { CompareView } from "@/components/scans/compare-view";
import { getComparison, getScans, tryRequest } from "@/lib/api";

export const dynamic = "force-dynamic";

export const metadata = { title: "Compare scans" };

export default async function ComparePage({
  searchParams,
}: {
  searchParams: Promise<{ baseline?: string; current?: string }>;
}) {
  const { baseline, current } = await searchParams;
  const scans = await tryRequest(() => getScans({ limit: 100, status: "completed" }));

  if (!scans) {
    return (
      <>
        <PageHeader eyebrow="Analysis" title="Compare scans" />
        <ApiUnavailable />
      </>
    );
  }

  const comparison =
    baseline && current && baseline !== current
      ? await tryRequest(() => getComparison(baseline, current))
      : null;

  return (
    <>
      <PageHeader
        eyebrow="Analysis"
        title="Compare scans"
        description="Diff two completed scans to see which hosts appeared or vanished and which ports changed state."
      />
      <CompareView
        scans={scans.items}
        comparison={comparison}
        baselineId={baseline ?? ""}
        currentId={current ?? ""}
      />
    </>
  );
}
