import { Network } from "lucide-react";
import Link from "next/link";

import { ApiUnavailable } from "@/components/api-unavailable";
import { PageHeader } from "@/components/page-header";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { getServices, tryRequest } from "@/lib/api";

export const dynamic = "force-dynamic";

export const metadata = { title: "Services" };

export default async function ServicesPage() {
  const services = await tryRequest(() => getServices());

  if (!services) {
    return (
      <>
        <PageHeader eyebrow="Inventory" title="Services" />
        <ApiUnavailable />
      </>
    );
  }

  return (
    <>
      <PageHeader
        eyebrow="Inventory"
        title="Services"
        description={
          services.length > 0
            ? "Every service nmap fingerprinted on an open port, grouped by name."
            : undefined
        }
      />

      {services.length === 0 ? (
        <Card>
          <EmptyState
            icon={Network}
            title="No services identified"
            description="Services appear once a scan fingerprints them. The Quick profile only reports which ports are open — run a Service or Full TCP scan to identify what is listening."
            action={
              <Button asChild>
                <Link href="/scans/new">New scan</Link>
              </Button>
            }
          />
        </Card>
      ) : (
        <Card>
          <Table>
            <caption className="sr-only">Detected services across all scans</caption>
            <TableHeader>
              <TableRow>
                <TableHead className="w-48">Service</TableHead>
                <TableHead className="w-24">Instances</TableHead>
                <TableHead className="w-24">Hosts</TableHead>
                <TableHead className="w-48">Ports</TableHead>
                <TableHead>Products observed</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {services.map((service) => (
                <TableRow key={service.name}>
                  <TableCell className="data font-medium text-foreground">
                    {service.name}
                  </TableCell>
                  <TableCell className="tabular text-muted">{service.count}</TableCell>
                  <TableCell className="tabular text-muted">
                    {service.host_count}
                  </TableCell>
                  <TableCell className="data text-muted">
                    {service.ports.join(", ")}
                  </TableCell>
                  <TableCell className="text-muted">
                    {service.products.length > 0 ? service.products.join(", ") : "—"}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </Card>
      )}
    </>
  );
}
