/**
 * Server-side API client.
 *
 * Runs only in Server Components and Route Handlers, so it talks to the
 * backend directly over the Docker network (or localhost in dev). The browser
 * never uses this module — see `lib/client.ts` for that path.
 */

import "server-only";

import type {
  HealthResponse,
  HostAggregate,
  HostListResponse,
  NetworkGraph,
  Note,
  ProfileInfo,
  Scan,
  ScanComparison,
  ScanListResponse,
  ScannerStatus,
  ServiceAggregate,
  Statistics,
} from "@/types/api";

/**
 * Inside Docker this is `http://backend:8000`; running locally it defaults to
 * the port `uvicorn` uses. It is a server-only variable — deliberately not
 * `NEXT_PUBLIC_`, so the backend address is never baked into client bundles.
 */
export const API_BASE_URL =
  process.env.NETSCOPE_API_URL?.replace(/\/$/, "") ?? "http://127.0.0.1:8000";

/** Requests that hang shouldn't hold a page render open indefinitely. */
const DEFAULT_TIMEOUT_MS = 15_000;

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
    readonly detail?: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

/** Raised when the backend cannot be reached at all (not started, wrong port). */
export class ApiUnreachableError extends Error {
  constructor(readonly cause: unknown) {
    super(
      `Could not reach the NetScope API at ${API_BASE_URL}. ` +
        `Is the backend running?`,
    );
    this.name = "ApiUnreachableError";
  }
}

interface RequestOptions extends RequestInit {
  timeoutMs?: number;
}

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { timeoutMs = DEFAULT_TIMEOUT_MS, ...init } = options;
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), timeoutMs);

  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      signal: controller.signal,
      headers: { "Content-Type": "application/json", ...init.headers },
      // Scan data changes whenever a scan finishes, so nothing here is cacheable.
      cache: "no-store",
    });
  } catch (error) {
    throw new ApiUnreachableError(error);
  } finally {
    clearTimeout(timeout);
  }

  if (!response.ok) {
    const detail = await readErrorDetail(response);
    throw new ApiError(detail, response.status, detail);
  }

  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

async function readErrorDetail(response: Response): Promise<string> {
  try {
    const body = await response.json();
    if (typeof body?.detail === "string") return body.detail;
    return JSON.stringify(body);
  } catch {
    return `Request failed with status ${response.status}.`;
  }
}

/** Swallow "backend not up yet" into a null so pages can render an empty state. */
export async function tryRequest<T>(loader: () => Promise<T>): Promise<T | null> {
  try {
    return await loader();
  } catch (error) {
    if (error instanceof ApiUnreachableError || error instanceof ApiError) {
      return null;
    }
    throw error;
  }
}

// --- Reads -----------------------------------------------------------------

export const getHealth = () => request<HealthResponse>("/api/health");

export const getScannerStatus = () => request<ScannerStatus>("/api/scanner/status");

export const getProfiles = () => request<ProfileInfo[]>("/api/profiles");

export const getStatistics = () => request<Statistics>("/api/statistics");

export function getScans(params: {
  limit?: number;
  offset?: number;
  status?: string;
  profile?: string;
  search?: string;
} = {}) {
  const query = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== "") {
      query.set(key, String(value));
    }
  }
  const suffix = query.toString();
  return request<ScanListResponse>(`/api/scans${suffix ? `?${suffix}` : ""}`);
}

export const getScan = (id: string) => request<Scan>(`/api/scans/${encodeURIComponent(id)}`);

export function getHosts(params: { limit?: number; search?: string; scan_id?: string } = {}) {
  const query = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== "") {
      query.set(key, String(value));
    }
  }
  const suffix = query.toString();
  return request<HostListResponse>(`/api/hosts${suffix ? `?${suffix}` : ""}`);
}

export const getHost = (ip: string) =>
  request<HostAggregate>(`/api/hosts/${encodeURIComponent(ip)}`);

export const getHostNotes = (ip: string) =>
  request<Note[]>(`/api/hosts/${encodeURIComponent(ip)}/notes`);

export const getServices = (scanId?: string) =>
  request<ServiceAggregate[]>(
    `/api/services${scanId ? `?scan_id=${encodeURIComponent(scanId)}` : ""}`,
  );

export const getGraph = (scanId?: string) =>
  request<NetworkGraph>(
    `/api/graph${scanId ? `?scan_id=${encodeURIComponent(scanId)}` : ""}`,
  );

export const getComparison = (baselineId: string, currentId: string) =>
  request<ScanComparison>(
    `/api/scans/${encodeURIComponent(baselineId)}/compare/${encodeURIComponent(currentId)}`,
  );
