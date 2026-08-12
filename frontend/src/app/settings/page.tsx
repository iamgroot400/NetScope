import { ApiUnavailable } from "@/components/api-unavailable";
import { Field } from "@/components/metric";
import { PageHeader, SectionHeading } from "@/components/page-header";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { getHealth, getScannerStatus, tryRequest } from "@/lib/api";

export const dynamic = "force-dynamic";

export const metadata = { title: "Settings" };

/**
 * Read-only configuration view.
 *
 * NetScope has no in-app settings to change: every knob is an environment
 * variable, so the deployment is reproducible and there is no hidden state in
 * the database. This page shows what the running instance is actually using
 * and names the variable that controls each value.
 */
export default async function SettingsPage() {
  const [scanner, health] = await Promise.all([
    tryRequest(getScannerStatus),
    tryRequest(getHealth),
  ]);

  if (!scanner) {
    return (
      <>
        <PageHeader eyebrow="Configuration" title="Settings" />
        <ApiUnavailable />
      </>
    );
  }

  return (
    <>
      <PageHeader
        eyebrow="Configuration"
        title="Settings"
        description="NetScope is configured entirely through environment variables. This page shows the values the running instance is using."
      />

      <div className="space-y-6">
        <section>
          <SectionHeading>Status</SectionHeading>
          <Card>
            <CardContent>
              <dl className="grid gap-x-6 gap-y-4 sm:grid-cols-2 lg:grid-cols-4">
                <Field label="Scanner">
                  {scanner.nmap_available ? (
                    <Badge tone="success">nmap {scanner.nmap_version ?? "detected"}</Badge>
                  ) : (
                    <Badge tone="warning">not installed</Badge>
                  )}
                </Field>
                <Field label="Database">
                  {health?.database ? (
                    <Badge tone="success">connected</Badge>
                  ) : (
                    <Badge tone="danger">unavailable</Badge>
                  )}
                </Field>
                <Field label="Active scans">
                  {scanner.active_scans} / {scanner.max_concurrent_scans}
                </Field>
                <Field label="API version">{health?.version ?? "—"}</Field>
              </dl>
            </CardContent>
          </Card>
        </section>

        <section>
          <SectionHeading>Scanner</SectionHeading>
          <Card>
            <dl className="divide-y divide-border">
              <SettingRow
                name="NETSCOPE_NMAP_PATH"
                label="nmap executable"
                value={scanner.nmap_path ?? "not found on PATH"}
                mono
              />
              <SettingRow
                name="NETSCOPE_ENABLE_PRIVILEGED_SCANS"
                label="Privileged scans"
                value={scanner.privileged_scans_enabled ? "enabled" : "disabled"}
                description={
                  scanner.privileged_scans_enabled
                    ? "SYN scans, UDP scans and OS detection are available."
                    : "SYN, UDP and OS-detection scans need raw sockets. NetScope uses TCP connect scans instead and downgrades those options rather than failing."
                }
              />
              <SettingRow
                name="NETSCOPE_MAX_CONCURRENT_SCANS"
                label="Concurrent scans"
                value={String(scanner.max_concurrent_scans)}
                description="Scans beyond this queue rather than spawning more nmap processes."
              />
              <SettingRow
                name="NETSCOPE_SCAN_TIMEOUT_SECONDS"
                label="Scan timeout"
                value={`${scanner.scan_timeout_seconds}s`}
                description="A scan exceeding this is terminated and recorded as timed out."
              />
            </dl>
          </Card>
        </section>

        <section>
          <SectionHeading>Target policy</SectionHeading>
          <Card>
            <dl className="divide-y divide-border">
              <SettingRow
                name="NETSCOPE_MAX_CIDR_HOSTS"
                label="Largest range"
                value={`${scanner.max_cidr_hosts.toLocaleString()} addresses`}
                description="Ranges covering more addresses than this are rejected."
              />
              <SettingRow
                name="NETSCOPE_ALLOWED_TARGET_NETWORKS"
                label="Network allowlist"
                value={
                  scanner.allowed_target_networks.length > 0
                    ? scanner.allowed_target_networks.join(", ")
                    : "not set — any valid target is accepted"
                }
                mono={scanner.allowed_target_networks.length > 0}
                description="When set, every target must fall inside one of these networks, and hostnames are refused because resolution cannot be checked against the list."
              />
            </dl>
          </Card>
        </section>

        <p className="text-xs leading-relaxed text-subtle">
          Change these in <span className="data">docker-compose.yml</span> (or a{" "}
          <span className="data">.env</span> file when running locally), then restart
          NetScope. Scan results are stored in a SQLite file on this machine and are
          never transmitted anywhere.
        </p>
      </div>
    </>
  );
}

function SettingRow({
  name,
  label,
  value,
  description,
  mono = false,
}: {
  name: string;
  label: string;
  value: string;
  description?: string;
  mono?: boolean;
}) {
  return (
    <div className="flex flex-col gap-1 px-5 py-3.5 sm:flex-row sm:items-baseline sm:gap-6">
      <div className="sm:w-64 sm:shrink-0">
        <dt className="text-sm font-medium text-foreground">{label}</dt>
        <p className="data mt-0.5 text-[11px] text-subtle">{name}</p>
      </div>
      <dd className="min-w-0 flex-1">
        <p className={mono ? "data text-foreground" : "text-sm text-foreground"}>{value}</p>
        {description ? (
          <p className="mt-1 text-xs leading-relaxed text-muted">{description}</p>
        ) : null}
      </dd>
    </div>
  );
}
