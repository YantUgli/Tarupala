# Next.js standalone image for the compose service `web` (docs/01 §5a). Build context: apps/web.
# The API types and MSW examples are generated from contracts/openapi.yaml and committed
# (pnpm gen:api / check:api), so the build does not need files outside apps/web.
FROM node:24-alpine AS base
ENV PNPM_HOME=/pnpm PATH=/pnpm:$PATH NEXT_TELEMETRY_DISABLED=1
RUN corepack enable
WORKDIR /app

FROM base AS deps
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
RUN --mount=type=cache,id=pnpm,target=/pnpm/store pnpm install --frozen-lockfile

FROM base AS build
# Mocks are build-time only (W03 langkah 7, W06): without "enabled" the mock entry module is
# aliased away (next.config.ts) and the MSW worker script is not shipped in public/.
ARG NEXT_PUBLIC_API_MOCKING=""
ENV NEXT_PUBLIC_API_MOCKING=$NEXT_PUBLIC_API_MOCKING
COPY --from=deps /app/node_modules ./node_modules
COPY . .
RUN if [ "$NEXT_PUBLIC_API_MOCKING" != "enabled" ]; then rm -f public/mockServiceWorker.js; fi
RUN pnpm build

FROM node:24-alpine AS runner
WORKDIR /app
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 HOSTNAME=0.0.0.0 PORT=3000
RUN addgroup -S -g 1001 nodejs && adduser -S -u 1001 -G nodejs nextjs
COPY --from=build --chown=nextjs:nodejs /app/.next/standalone ./
COPY --from=build --chown=nextjs:nodejs /app/.next/static ./.next/static
COPY --from=build --chown=nextjs:nodejs /app/public ./public
USER nextjs
EXPOSE 3000
CMD ["node", "server.js"]
