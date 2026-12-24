import type { NextConfig } from "next";

const isDev = process.env.NODE_ENV !== "production";

// React escapes all document text, and this policy is the second line of defence:
// no third-party scripts, no framing, no plugins. Next needs inline scripts to boot,
// and dev mode additionally needs eval for fast refresh.
const csp = [
  "default-src 'self'",
  `script-src 'self' 'unsafe-inline'${isDev ? " 'unsafe-eval'" : ""}`,
  "style-src 'self' 'unsafe-inline'",
  "img-src 'self' data: blob:",
  "worker-src 'self' blob:",
  "connect-src 'self'",
  "object-src 'none'",
  "base-uri 'self'",
  "form-action 'self'",
  "frame-ancestors 'none'",
].join("; ");

const nextConfig: NextConfig = {
  // A self-contained server for the Docker image; Vercel ignores it.
  output: "standalone",
  experimental: {
    // The rewrite proxy hangs up after 30 s by default; a local model on a laptop CPU
    // can take longer than that to summarise five passages.
    proxyTimeout: 300_000,
  },
  // The browser only ever talks to this origin; /api is forwarded to the backend,
  // which keeps the SameSite=Strict session cookie first-party.
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${process.env.API_URL ?? "http://localhost:8000"}/api/:path*` }];
  },
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "Content-Security-Policy", value: csp },
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "no-referrer" },
          { key: "Strict-Transport-Security", value: "max-age=63072000; includeSubDomains" },
          { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
        ],
      },
    ];
  },
};

export default nextConfig;
