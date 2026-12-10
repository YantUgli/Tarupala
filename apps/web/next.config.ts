import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  output: "standalone",
  cacheComponents: true,
  partialPrefetching: true,
  turbopack: {
    // "msw/browser" exports null for node; the SSR pass of providers.tsx gets a stub.
    resolveAlias: {
      "msw/browser": { browser: "msw/browser", default: "./src/mocks/browser-ssr-stub.ts" },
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
