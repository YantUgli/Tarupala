import type { NextConfig } from "next";

// NEXT_PUBLIC_API_MOCKING is read at build time: without it, the one mock entry module is
// swapped for an empty stub so no contract example or demo password ships (W03 langkah 7).
const MOCKING = process.env.NEXT_PUBLIC_API_MOCKING === "enabled";
// Optional local dev proxy (e.g. DEV_API_PROXY=http://localhost) so `next dev` hot-reloads
// against the running Docker API without rebuilding the web image. Unused in production builds.
const DEV_API_PROXY = process.env.DEV_API_PROXY?.replace(/\/$/, "");

const nextConfig: NextConfig = {
  output: "standalone",
  ...(DEV_API_PROXY
    ? {
        async rewrites() {
          return [{ source: "/api/:path*", destination: `${DEV_API_PROXY}/api/:path*` }];
        },
      }
    : {}),
  turbopack: {
    // "msw/browser" exports null for node; the SSR pass of providers.tsx gets a stub.
    resolveAlias: {
      "msw/browser": { browser: "msw/browser", default: "./src/mocks/browser-ssr-stub.ts" },
      ...(MOCKING ? {} : { "@/mocks/load": "./src/mocks/load-off.ts" }),
    },
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
