/**
 * TypeScript mirror of the FastAPI schemas in `backend/app/schemas.py`.
 *
 * Kept hand-written rather than generated so the frontend has no build-time
 * dependency on a running backend. The API contract is covered by tests on
 * both sides; if you change a schema, change it here too.
 */

export type ScanStatus =
  | "queued"
  | "running"
  | "completed"
  | "failed"
  | "timeout"
  | "cancelled";

export type ScanProfileKey = "quick" | "service" | "full_tcp" | "custom";

export type HostState = "up" | "down" | "unknown";

export interface Service {
  name: string | null;
  product: string | null;
  version: string | null;
  extra_info: string | null;
  tunnel: string | null;
  confidence: number | null;
  cpe: string | null;
}

export interface Port {
  id: string;
  number: number;
  protocol: string;
  state: string;
  reason: string | null;
  service: Service | null;
}

export interface Host {
  id: string;
  scan_id: string;
  ip_address: string;
  ip_version: number;
  hostname: string | null;
  state: HostState;
  state_reason: string | null;
  mac_address: string | null;
  mac_vendor: string | null;
  os_name: string | null;
  os_family: string | null;
  os_accuracy: number | null;
  latency_seconds: number | null;
  observed_at: string | null;
  ports: Port[];
}

export interface ScanSummary {
  id: string;
  target: string;
  profile: ScanProfileKey;
  status: ScanStatus;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
  duration_seconds: number | null;
  hosts_total: number;
  hosts_up: number;
  open_ports_total: number;
  error_message: string | null;
}

export interface Scan extends ScanSummary {
  normalized_target: string;
  custom_options: CustomScanOptions | null;
  command: string | null;
  nmap_version: string | null;
  stderr_excerpt: string | null;
  hosts: Host[];
}

export interface ScanListResponse {
  items: ScanSummary[];
  total: number;
  limit: number;
  offset: number;
}

export type PortSelection = "top_100" | "top_1000" | "all" | "custom";
export type TimingTemplate = "T2" | "T3" | "T4";
export type ScanTechnique = "tcp_connect" | "tcp_syn" | "udp";

export interface CustomScanOptions {
  port_selection: PortSelection;
  port_spec: string | null;
  timing: TimingTemplate;
  technique: ScanTechnique;
  service_detection: boolean;
  version_intensity: number;
  os_detection: boolean;
  safe_scripts: boolean;
  skip_host_discovery: boolean;
  traceroute: boolean;
}

export interface ScanCreateRequest {
  target: string;
  profile: ScanProfileKey;
  options?: Partial<CustomScanOptions> | null;
  authorized: boolean;
}

export interface HostPortDetail {
  number: number;
  protocol: string;
  state: string;
  service_name: string | null;
  product: string | null;
  version: string | null;
  extra_info: string | null;
  scan_id: string;
  observed_at: string | null;
}

export interface HostAggregate {
  ip_address: string;
  hostname: string | null;
  state: HostState;
  mac_address: string | null;
  mac_vendor: string | null;
  os_name: string | null;
  os_family: string | null;
  os_accuracy: number | null;
  first_seen: string | null;
  last_seen: string | null;
  scan_count: number;
  open_port_count: number;
  ports: HostPortDetail[];
  scans: ScanSummary[];
}

export interface HostListItem {
  ip_address: string;
  hostname: string | null;
  os_name: string | null;
  state: HostState;
  open_port_count: number;
  scan_count: number;
  last_seen: string | null;
}

export interface HostListResponse {
  items: HostListItem[];
  total: number;
  limit: number;
  offset: number;
}

export interface ServiceAggregate {
  name: string;
  count: number;
  host_count: number;
  ports: number[];
  products: string[];
}

export interface Note {
  id: string;
  ip_address: string;
  body: string;
  created_at: string;
  updated_at: string;
}

export interface CountItem {
  label: string;
  count: number;
}

export interface PortCountItem {
  port: number;
  protocol: string;
  service: string | null;
  count: number;
}

export type RiskSeverity = "info" | "low" | "medium" | "high";

export interface RiskIndicator {
  severity: RiskSeverity;
  title: string;
  description: string;
  count: number;
  hosts: string[];
}

export interface Statistics {
  total_scans: number;
  completed_scans: number;
  running_scans: number;
  failed_scans: number;
  unique_hosts: number;
  hosts_up: number;
  open_ports: number;
  unique_services: number;
  os_guesses: number;
  average_scan_duration: number | null;
  last_scan_at: string | null;
  top_ports: PortCountItem[];
  top_services: CountItem[];
  os_distribution: CountItem[];
  port_state_distribution: CountItem[];
  hosts_by_open_ports: CountItem[];
  recent_scans: ScanSummary[];
  risk_indicators: RiskIndicator[];
}

export interface GraphNode {
  id: string;
  label: string;
  type: "network" | "host" | "port";
  ip_address: string | null;
  hostname: string | null;
  os_name: string | null;
  state: string | null;
  open_port_count: number | null;
  port: number | null;
  protocol: string | null;
  service: string | null;
  product: string | null;
  version: string | null;
}

export interface GraphEdge {
  source: string;
  target: string;
}

export interface NetworkGraph {
  scan_id: string | null;
  nodes: GraphNode[];
  edges: GraphEdge[];
}

export interface PortChange {
  ip_address: string;
  number: number;
  protocol: string;
  before_state: string;
  after_state: string;
  before_service: string | null;
  after_service: string | null;
  before_version: string | null;
  after_version: string | null;
}

export interface ScanComparison {
  baseline: ScanSummary;
  current: ScanSummary;
  hosts_added: string[];
  hosts_removed: string[];
  hosts_unchanged: string[];
  ports_opened: PortChange[];
  ports_closed: PortChange[];
  services_changed: PortChange[];
}

export interface ProfileInfo {
  key: ScanProfileKey;
  label: string;
  description: string;
  estimated_duration: string;
  arguments: string[];
}

export interface ScannerStatus {
  nmap_available: boolean;
  nmap_version: string | null;
  nmap_path: string | null;
  privileged_scans_enabled: boolean;
  max_concurrent_scans: number;
  active_scans: number;
  scan_timeout_seconds: number;
  max_cidr_hosts: number;
  allowed_target_networks: string[];
}

export interface HealthResponse {
  status: "ok" | "degraded";
  version: string;
  database: boolean;
  nmap_available: boolean;
}
