/** Shared test fixtures mirroring real API response shapes. */

import type {
  Host,
  HostListItem,
  Port,
  ProfileInfo,
  Scan,
  ScannerStatus,
  ScanSummary,
  Statistics,
} from "@/types/api";

export function makePort(overrides: Partial<Port> = {}): Port {
  return {
    id: `port-${overrides.number ?? 22}`,
    number: 22,
    protocol: "tcp",
    state: "open",
    reason: "syn-ack",
    service: {
      name: "ssh",
      product: "OpenSSH",
      version: "8.9p1",
      extra_info: "Ubuntu Linux",
      tunnel: null,
      confidence: 10,
      cpe: "cpe:/a:openbsd:openssh:8.9p1",
    },
    ...overrides,
  };
}

export function makeHost(overrides: Partial<Host> = {}): Host {
  return {
    id: "host-1",
    scan_id: "scan-1",
    ip_address: "10.0.0.5",
    ip_version: 4,
    hostname: "web01.lab.local",
    state: "up",
    state_reason: "syn-ack",
    mac_address: "00:0C:29:AB:CD:EF",
    mac_vendor: "VMware",
    os_name: "Linux 4.15 - 5.8",
    os_family: "Linux",
    os_accuracy: 92,
    latency_seconds: 0.00042,
    observed_at: "2026-08-12T10:40:30Z",
    ports: [
      makePort({ id: "p22", number: 22 }),
      makePort({
        id: "p80",
        number: 80,
        service: {
          name: "http",
          product: "nginx",
          version: "1.18.0",
          extra_info: null,
          tunnel: null,
          confidence: 10,
          cpe: null,
        },
      }),
      makePort({
        id: "p3306",
        number: 3306,
        state: "filtered",
        service: {
          name: "mysql",
          product: null,
          version: null,
          extra_info: null,
          tunnel: null,
          confidence: 3,
          cpe: null,
        },
      }),
    ],
    ...overrides,
  };
}

export function makeScanSummary(overrides: Partial<ScanSummary> = {}): ScanSummary {
  return {
    id: "scan-1",
    target: "10.0.0.0/29",
    profile: "service",
    status: "completed",
    created_at: "2026-08-12T10:40:00Z",
    started_at: "2026-08-12T10:40:01Z",
    finished_at: "2026-08-12T10:40:35Z",
    duration_seconds: 34.72,
    hosts_total: 8,
    hosts_up: 2,
    open_ports_total: 4,
    error_message: null,
    ...overrides,
  };
}

export function makeScan(overrides: Partial<Scan> = {}): Scan {
  return {
    ...makeScanSummary(),
    normalized_target: "10.0.0.0/29",
    custom_options: null,
    command: "/usr/bin/nmap -oX - -T4 -sV 10.0.0.0/29",
    nmap_version: "7.94",
    stderr_excerpt: null,
    hosts: [makeHost()],
    ...overrides,
  };
}

export function makeStatistics(overrides: Partial<Statistics> = {}): Statistics {
  return {
    total_scans: 3,
    completed_scans: 2,
    running_scans: 0,
    failed_scans: 1,
    unique_hosts: 3,
    hosts_up: 2,
    open_ports: 7,
    unique_services: 4,
    os_guesses: 2,
    average_scan_duration: 34.72,
    last_scan_at: "2026-08-12T10:40:00Z",
    top_ports: [
      { port: 22, protocol: "tcp", service: "ssh", count: 2 },
      { port: 80, protocol: "tcp", service: "http", count: 2 },
    ],
    top_services: [
      { label: "http", count: 3 },
      { label: "ssh", count: 2 },
    ],
    os_distribution: [
      { label: "Linux", count: 1 },
      { label: "Windows", count: 1 },
    ],
    port_state_distribution: [{ label: "open", count: 7 }],
    hosts_by_open_ports: [{ label: "1–2", count: 2 }],
    recent_scans: [makeScanSummary()],
    risk_indicators: [
      {
        severity: "medium",
        title: "Remote Desktop reachable on the scanned network",
        description: "Remote Desktop is exposed on 1 host(s).",
        count: 1,
        hosts: ["10.0.0.8"],
      },
    ],
    ...overrides,
  };
}

export function makeHostListItem(overrides: Partial<HostListItem> = {}): HostListItem {
  return {
    ip_address: "10.0.0.5",
    hostname: "web01.lab.local",
    os_name: "Linux 4.15 - 5.8",
    state: "up",
    open_port_count: 3,
    scan_count: 2,
    last_seen: "2026-08-12T10:40:30Z",
    ...overrides,
  };
}

export const PROFILES: ProfileInfo[] = [
  {
    key: "quick",
    label: "Quick Scan",
    description: "Fast sweep of the 100 most common TCP ports.",
    estimated_duration: "Seconds to ~1 minute",
    arguments: ["-T4", "-F"],
  },
  {
    key: "service",
    label: "Service Scan",
    description: "Top 1000 TCP ports with service and version detection.",
    estimated_duration: "1–5 minutes",
    arguments: ["-T4", "--top-ports", "1000", "-sV"],
  },
  {
    key: "full_tcp",
    label: "Full TCP Scan",
    description: "All 65,535 TCP ports with version detection.",
    estimated_duration: "10–60 minutes per host",
    arguments: ["-T4", "-p-", "-sV"],
  },
  {
    key: "custom",
    label: "Custom",
    description: "Choose port range, timing, technique and detection options.",
    estimated_duration: "Varies with the options chosen",
    arguments: [],
  },
];

export function makeScannerStatus(
  overrides: Partial<ScannerStatus> = {},
): ScannerStatus {
  return {
    nmap_available: true,
    nmap_version: "7.94",
    nmap_path: "/usr/bin/nmap",
    privileged_scans_enabled: false,
    max_concurrent_scans: 2,
    active_scans: 0,
    scan_timeout_seconds: 900,
    max_cidr_hosts: 1024,
    allowed_target_networks: [],
    ...overrides,
  };
}
