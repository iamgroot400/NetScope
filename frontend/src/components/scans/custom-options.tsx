"use client";

import { Label } from "@/components/ui/checkbox";
import { CheckboxField } from "@/components/ui/checkbox";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import type { CustomScanOptions } from "@/types/api";

/**
 * Controls for the custom profile.
 *
 * Every control is a closed set — there is no free-text nmap argument field
 * anywhere in NetScope, and the backend rejects anything outside these values.
 * Options whose only purpose is evading detection are not offered at all.
 */
export function CustomOptions({
  value,
  onChange,
  privileged,
}: {
  value: CustomScanOptions;
  onChange: (next: CustomScanOptions) => void;
  privileged: boolean;
}) {
  function set<K extends keyof CustomScanOptions>(key: K, next: CustomScanOptions[K]) {
    onChange({ ...value, [key]: next });
  }

  return (
    <div className="space-y-5">
      <div className="grid gap-4 sm:grid-cols-2">
        <div className="space-y-1.5">
          <Label htmlFor="port-selection">Ports</Label>
          <Select
            value={value.port_selection}
            onValueChange={(next) =>
              set("port_selection", next as CustomScanOptions["port_selection"])
            }
          >
            <SelectTrigger id="port-selection">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="top_100">Top 100 (fastest)</SelectItem>
              <SelectItem value="top_1000">Top 1000 (default)</SelectItem>
              <SelectItem value="all">All 65,535 (slow)</SelectItem>
              <SelectItem value="custom">Specific ports…</SelectItem>
            </SelectContent>
          </Select>
        </div>

        <div className="space-y-1.5">
          <Label htmlFor="timing">Timing</Label>
          <Select
            value={value.timing}
            onValueChange={(next) => set("timing", next as CustomScanOptions["timing"])}
          >
            <SelectTrigger id="timing">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="T2">Polite — lighter on the network</SelectItem>
              <SelectItem value="T3">Normal</SelectItem>
              <SelectItem value="T4">Aggressive — faster</SelectItem>
            </SelectContent>
          </Select>
        </div>
      </div>

      {value.port_selection === "custom" ? (
        <div className="space-y-1.5">
          <Label htmlFor="port-spec">Port list</Label>
          <Input
            id="port-spec"
            value={value.port_spec ?? ""}
            onChange={(event) => set("port_spec", event.target.value)}
            placeholder="22,80,443,8000-8100"
            className="data"
            aria-describedby="port-spec-hint"
          />
          <p id="port-spec-hint" className="text-xs text-subtle">
            Comma-separated ports and ranges, up to 64 entries.
          </p>
        </div>
      ) : null}

      <div className="grid gap-4 sm:grid-cols-2">
        <div className="space-y-1.5">
          <Label htmlFor="technique">Technique</Label>
          <Select
            value={value.technique}
            onValueChange={(next) => set("technique", next as CustomScanOptions["technique"])}
          >
            <SelectTrigger id="technique">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="tcp_connect">TCP connect — works unprivileged</SelectItem>
              <SelectItem value="tcp_syn">TCP SYN — needs privileged mode</SelectItem>
              <SelectItem value="udp">UDP top 50 — needs privileged mode</SelectItem>
            </SelectContent>
          </Select>
          {!privileged && value.technique !== "tcp_connect" ? (
            <p className="text-xs text-warning">
              This instance runs unprivileged, so the scan will fall back to TCP
              connect. See Settings to enable raw sockets.
            </p>
          ) : null}
        </div>

        <div className="space-y-1.5">
          <Label htmlFor="intensity">Version detection intensity</Label>
          <Select
            value={String(value.version_intensity)}
            onValueChange={(next) => set("version_intensity", Number(next))}
            disabled={!value.service_detection}
          >
            <SelectTrigger id="intensity">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="0">0 — lightest</SelectItem>
              <SelectItem value="2">2 — light</SelectItem>
              <SelectItem value="5">5 — default</SelectItem>
              <SelectItem value="7">7 — thorough</SelectItem>
              <SelectItem value="9">9 — try every probe</SelectItem>
            </SelectContent>
          </Select>
        </div>
      </div>

      <fieldset className="grid gap-3 sm:grid-cols-2">
        <legend className="eyebrow mb-2">Detection</legend>
        <CheckboxField
          id="service-detection"
          label="Service and version detection"
          description="Identify what is listening, not just that a port is open."
          checked={value.service_detection}
          onCheckedChange={(next) => set("service_detection", next)}
        />
        <CheckboxField
          id="os-detection"
          label="OS detection"
          description={
            privileged
              ? "Fingerprint the operating system from TCP/IP behaviour."
              : "Requires privileged mode; ignored on this instance."
          }
          checked={value.os_detection}
          onCheckedChange={(next) => set("os_detection", next)}
          disabled={!privileged}
        />
        <CheckboxField
          id="safe-scripts"
          label="Safe NSE scripts"
          description="Runs only nmap's 'safe' script category. Attack categories are never available."
          checked={value.safe_scripts}
          onCheckedChange={(next) => set("safe_scripts", next)}
        />
        <CheckboxField
          id="skip-discovery"
          label="Skip host discovery"
          description="Treat the host as up even if it ignores pings. Needed on many lab networks."
          checked={value.skip_host_discovery}
          onCheckedChange={(next) => set("skip_host_discovery", next)}
        />
      </fieldset>
    </div>
  );
}

export const DEFAULT_CUSTOM_OPTIONS: CustomScanOptions = {
  port_selection: "top_1000",
  port_spec: null,
  timing: "T3",
  technique: "tcp_connect",
  service_detection: true,
  version_intensity: 5,
  os_detection: false,
  safe_scripts: false,
  skip_host_discovery: false,
  traceroute: false,
};
