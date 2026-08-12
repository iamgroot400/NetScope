import { ApiUnavailable } from "@/components/api-unavailable";
import { PageHeader } from "@/components/page-header";
import { NewScanForm } from "@/components/scans/new-scan-form";
import { getProfiles, getScannerStatus, tryRequest } from "@/lib/api";

export const dynamic = "force-dynamic";

export const metadata = { title: "New scan" };

export default async function NewScanPage() {
  const [profiles, scanner] = await Promise.all([
    tryRequest(getProfiles),
    tryRequest(getScannerStatus),
  ]);

  return (
    <>
      <PageHeader
        eyebrow="Scans"
        title="New scan"
        description="NetScope runs nmap locally against the target you specify and stores the parsed results on this machine."
      />
      {profiles ? (
        <NewScanForm profiles={profiles} scanner={scanner} />
      ) : (
        <ApiUnavailable />
      )}
    </>
  );
}
