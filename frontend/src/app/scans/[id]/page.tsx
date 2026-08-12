import { notFound } from "next/navigation";

import { ScanDetail } from "@/components/scans/scan-detail";
import { ApiError, getScan, getScannerStatus, tryRequest } from "@/lib/api";
import { ApiUnavailable } from "@/components/api-unavailable";
import { PageHeader } from "@/components/page-header";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  try {
    const scan = await getScan(id);
    return { title: `Scan of ${scan.target}` };
  } catch {
    return { title: "Scan" };
  }
}

export default async function ScanDetailPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;

  let scan;
  try {
    scan = await getScan(id);
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) {
      notFound();
    }
    return (
      <>
        <PageHeader eyebrow="Scan results" title="Scan" />
        <ApiUnavailable />
      </>
    );
  }

  const scanner = await tryRequest(getScannerStatus);
  return <ScanDetail initialScan={scan} scanner={scanner} />;
}
