import type { NextConfig } from "next";

const isDevelopment = process.env.NODE_ENV === "development";

/**
 * React's development build uses `eval()` to reconstruct stack traces across
 * the server/client boundary. Production never does, so the allowance is
 * scoped to dev rather than weakening the shipped policy.
 */
const scriptSrc = isDevelopment
  ? "script-src 'self' 'unsafe-inline' 'unsafe-eval'"
  : "script-src 'self' 'unsafe-inline'";

const nextConfig: NextConfig = {
  // Emits a minimal self-contained server bundle, which keeps the production
  // Docker image small enough to build comfortably on a laptop.
  output: "standalone",
  reactStrictMode: true,
  poweredByHeader: false,

  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "X-Frame-Options", value: "DENY" },
          { key: "Referrer-Policy", value: "no-referrer" },
          // NetScope is local-first: it makes no third-party requests, so the
          // policy can deny every external origin outright. 'unsafe-inline'
          // covers Next's hydration bootstrap and inlined critical CSS.
          {
            key: "Content-Security-Policy",
            value: [
              "default-src 'self'",
              scriptSrc,
              "style-src 'self' 'unsafe-inline'",
              "img-src 'self' data:",
              "font-src 'self' data:",
              "connect-src 'self'",
              "form-action 'self'",
              "frame-ancestors 'none'",
              "base-uri 'self'",
              "object-src 'none'",
            ].join("; "),
          },
        ],
      },
    ];
  },
};

export default nextConfig;
