import type { NextConfig } from "next";

// NEXT_PUBLIC_API_MOCKING is read at build time: without it, the one mock entry module is
// swapped for an empty stub so no contract example or demo password ships (W03 langkah 7).
const MOCKING = process.env.NEXT_PUBLIC_API_MOCKING === "enabled";

const nextConfig: NextConfig = {
  output: "standalone",
  cacheComponents: true,
  partialPrefetching: true,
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
