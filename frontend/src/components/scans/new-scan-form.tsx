"use client";

import { Loader2, ShieldCheck } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { toast } from "sonner";

import {
  CustomOptions,
  DEFAULT_CUSTOM_OPTIONS,
} from "@/components/scans/custom-options";
import { ProfilePicker } from "@/components/scans/profile-picker";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Checkbox, Label } from "@/components/ui/checkbox";
import { Input } from "@/components/ui/input";
import { createScan } from "@/lib/client";
import { AUTHORIZATION_NOTICE } from "@/lib/constants";
import type {
  CustomScanOptions,
  ProfileInfo,
  ScanProfileKey,
  ScannerStatus,
} from "@/types/api";

const TARGET_EXAMPLES = [
  { value: "127.0.0.1", label: "This machine" },
  { value: "192.168.1.0/24", label: "Typical home LAN" },
  { value: "10.10.10.5", label: "Lab host" },
];

export function NewScanForm({
  profiles,
  scanner,
}: {
  profiles: ProfileInfo[];
  scanner: ScannerStatus | null;
}) {
  const router = useRouter();

  const [target, setTarget] = useState("");
  const [profile, setProfile] = useState<ScanProfileKey>("quick");
  const [options, setOptions] = useState<CustomScanOptions>(DEFAULT_CUSTOM_OPTIONS);
  const [authorized, setAuthorized] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const nmapMissing = scanner ? !scanner.nmap_available : false;
  const canSubmit = target.trim().length > 0 && authorized && !submitting && !nmapMissing;

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    setError(null);
    setSubmitting(true);

    try {
      const scan = await createScan({
        target: target.trim(),
        profile,
        options: profile === "custom" ? options : null,
        authorized,
      });
      toast.success("Scan queued", { description: scan.target });
      router.push(`/scans/${scan.id}`);
    } catch (caught) {
      const message =
        caught instanceof Error ? caught.message : "Could not start the scan.";
      setError(message);
      toast.error("Scan not started", { description: message });
      setSubmitting(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_20rem]">
      <div className="space-y-6">
        {nmapMissing ? (
          <Alert tone="warning" title="nmap is not available on the server">
            NetScope cannot run scans until nmap is installed and on PATH. It is
            included in the backend container when you start NetScope with
            Docker Compose.
          </Alert>
        ) : null}

        <Card>
          <CardHeader>
            <CardTitle>Target</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="space-y-1.5">
              <Label htmlFor="target" className="sr-only">
                Target address, range, or hostname
              </Label>
              <Input
                id="target"
                value={target}
                onChange={(event) => setTarget(event.target.value)}
                placeholder="192.168.1.0/24"
                autoComplete="off"
                spellCheck={false}
                autoFocus
                aria-invalid={Boolean(error)}
                aria-describedby="target-hint"
                className="data h-10 text-base"
              />
              <p id="target-hint" className="text-xs text-subtle">
                A single IPv4/IPv6 address, a CIDR range, or a hostname.
                {scanner ? (
                  <>
                    {" "}
                    Ranges are capped at {scanner.max_cidr_hosts.toLocaleString()}{" "}
                    addresses on this instance.
                  </>
                ) : null}
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <span className="text-xs text-subtle">Examples:</span>
              {TARGET_EXAMPLES.map((example) => (
                <button
                  key={example.value}
                  type="button"
                  onClick={() => setTarget(example.value)}
                  className="data rounded-control border border-border px-2 py-0.5 text-[12px] text-muted transition-colors hover:border-border-strong hover:text-foreground"
                  title={example.label}
                >
                  {example.value}
                </button>
              ))}
            </div>

            {scanner && scanner.allowed_target_networks.length > 0 ? (
              <Alert tone="info" title="This instance restricts scan targets">
                Targets must fall inside{" "}
                <span className="data">
                  {scanner.allowed_target_networks.join(", ")}
                </span>
                .
              </Alert>
            ) : null}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Scan profile</CardTitle>
          </CardHeader>
          <CardContent>
            <ProfilePicker profiles={profiles} value={profile} onChange={setProfile} />
          </CardContent>
        </Card>

        {profile === "custom" ? (
          <Card>
            <CardHeader>
              <CardTitle>Custom options</CardTitle>
            </CardHeader>
            <CardContent>
              <CustomOptions
                value={options}
                onChange={setOptions}
                privileged={scanner?.privileged_scans_enabled ?? false}
              />
            </CardContent>
          </Card>
        ) : null}

        {error ? (
          <Alert tone="danger" title="Scan could not be started">
            {error}
          </Alert>
        ) : null}
      </div>

      <aside className="space-y-4 xl:sticky xl:top-20 xl:self-start">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <ShieldCheck className="size-4 text-primary" aria-hidden />
              Authorization
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <p className="text-[13px] leading-relaxed text-muted">
              {AUTHORIZATION_NOTICE} Scanning systems without permission is
              illegal in most jurisdictions.
            </p>

            <div className="flex items-start gap-2.5 rounded-panel border border-border bg-surface-inset p-3">
              <Checkbox
                id="authorized"
                checked={authorized}
                onCheckedChange={(value) => setAuthorized(value === true)}
                className="mt-0.5"
              />
              <Label htmlFor="authorized" className="cursor-pointer leading-relaxed">
                I own this target or have explicit permission to scan it.
              </Label>
            </div>

            <Button type="submit" disabled={!canSubmit} className="w-full" size="lg">
              {submitting ? (
                <>
                  <Loader2 className="size-4 animate-spin" aria-hidden />
                  Starting scan…
                </>
              ) : (
                "Start scan"
              )}
            </Button>

            <p className="text-xs leading-relaxed text-subtle">
              Results are written to the local SQLite database and never leave
              this machine.
            </p>
          </CardContent>
        </Card>
      </aside>
    </form>
  );
}
