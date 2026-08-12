/**
 * Browser-side API client.
 *
 * Every call goes through the Next.js proxy at `/api/backend/*`, so the origin
 * is always the page's own. No CORS, no configurable backend URL in the client
 * bundle, and no way for a stale env var to point the UI somewhere unexpected.
 */

import type {
  HostListResponse,
  Note,
  Scan,
  ScanCreateRequest,
  ScanListResponse,
  ScannerStatus,
  Statistics,
} from "@/types/api";

export const PROXY_PREFIX = "/api/backend";

export class ClientApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
    this.name = "ClientApiError";
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${PROXY_PREFIX}${path}`, {
      ...init,
      headers: { "Content-Type": "application/json", ...init.headers },
    });
  } catch {
    throw new ClientApiError(
      "Could not reach NetScope. Check that the application is still running.",
      0,
    );
  }

  if (!response.ok) {
    throw new ClientApiError(await readDetail(response), response.status);
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

async function readDetail(response: Response): Promise<string> {
  try {
    const body = await response.json();
    if (typeof body?.detail === "string") return body.detail;
  } catch {
    /* fall through to the generic message */
  }
  return `Request failed (HTTP ${response.status}).`;
}

export const createScan = (payload: ScanCreateRequest) =>
  request<Scan>("/scans", { method: "POST", body: JSON.stringify(payload) });

export const getScan = (id: string) => request<Scan>(`/scans/${encodeURIComponent(id)}`);

export const deleteScan = (id: string) =>
  request<void>(`/scans/${encodeURIComponent(id)}`, { method: "DELETE" });

export const cancelScan = (id: string) =>
  request<Scan>(`/scans/${encodeURIComponent(id)}/cancel`, { method: "POST" });

export const listScans = (query = "") => request<ScanListResponse>(`/scans${query}`);

export const listHosts = (query = "") => request<HostListResponse>(`/hosts${query}`);

export const getStatistics = () => request<Statistics>("/statistics");

export const getScannerStatus = () => request<ScannerStatus>("/scanner/status");

export const listNotes = (ip: string) =>
  request<Note[]>(`/hosts/${encodeURIComponent(ip)}/notes`);

export const createNote = (ip: string, body: string) =>
  request<Note>(`/hosts/${encodeURIComponent(ip)}/notes`, {
    method: "POST",
    body: JSON.stringify({ body }),
  });

export const updateNote = (ip: string, noteId: string, body: string) =>
  request<Note>(`/hosts/${encodeURIComponent(ip)}/notes/${encodeURIComponent(noteId)}`, {
    method: "PUT",
    body: JSON.stringify({ body }),
  });

export const deleteNote = (ip: string, noteId: string) =>
  request<void>(`/hosts/${encodeURIComponent(ip)}/notes/${encodeURIComponent(noteId)}`, {
    method: "DELETE",
  });

/** Download URLs are plain links so the browser handles the save dialog. */
export const exportUrl = (scanId: string, format: "json" | "csv" | "html" | "pdf") => {
  const id = encodeURIComponent(scanId);
  switch (format) {
    case "json":
      return `${PROXY_PREFIX}/scans/${id}/export/json`;
    case "csv":
      return `${PROXY_PREFIX}/scans/${id}/export/csv`;
    case "html":
      return `${PROXY_PREFIX}/scans/${id}/report?download=true`;
    case "pdf":
      return `${PROXY_PREFIX}/scans/${id}/report/pdf`;
  }
};
