/**
 * Reverse proxy from the browser to the NetScope API.
 *
 * The browser only ever talks to the Next.js origin. That means:
 *
 * * no CORS configuration to get wrong,
 * * the backend address stays server-side, so it works identically whether the
 *   API is a Docker service (`http://backend:8000`) or a local process,
 * * `docker compose up` exposes exactly one port the user has to think about.
 *
 * Only the path is forwarded — the upstream origin is fixed by server config
 * and can never be influenced by the request.
 */

import { API_BASE_URL } from "@/lib/api";

export const dynamic = "force-dynamic";

type Context = { params: Promise<{ path: string[] }> };

/** Headers worth passing back to the browser; everything else is dropped. */
const FORWARDED_RESPONSE_HEADERS = [
  "content-type",
  "content-disposition",
  "content-length",
  "retry-after",
];

function buildUpstreamUrl(segments: string[], search: string): string | null {
  // Router segments cannot contain "/", but "." and ".." would still let a
  // request climb outside /api. Reject rather than normalise.
  if (segments.some((segment) => segment === "." || segment === "..")) {
    return null;
  }
  const path = segments.map(encodeURIComponent).join("/");
  return `${API_BASE_URL}/api/${path}${search}`;
}

async function proxy(request: Request, context: Context): Promise<Response> {
  const { path } = await context.params;
  const { search } = new URL(request.url);
  const upstream = buildUpstreamUrl(path ?? [], search);

  if (upstream === null) {
    return Response.json({ detail: "Invalid API path." }, { status: 400 });
  }

  const hasBody = request.method !== "GET" && request.method !== "HEAD";

  let response: Response;
  try {
    response = await fetch(upstream, {
      method: request.method,
      headers: {
        "Content-Type": request.headers.get("content-type") ?? "application/json",
      },
      body: hasBody ? await request.arrayBuffer() : undefined,
      cache: "no-store",
    });
  } catch {
    return Response.json(
      {
        detail:
          "Could not reach the NetScope API. If you started NetScope with " +
          "Docker, check that the backend container is running.",
      },
      { status: 502 },
    );
  }

  const headers = new Headers();
  for (const name of FORWARDED_RESPONSE_HEADERS) {
    const value = response.headers.get(name);
    if (value) headers.set(name, value);
  }

  // 204 and 304 must not carry a body.
  if (response.status === 204 || response.status === 304) {
    return new Response(null, { status: response.status, headers });
  }

  return new Response(response.body, { status: response.status, headers });
}

export const GET = proxy;
export const POST = proxy;
export const PUT = proxy;
export const PATCH = proxy;
export const DELETE = proxy;
