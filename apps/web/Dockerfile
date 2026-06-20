FROM node:22-alpine AS deps

WORKDIR /app
COPY apps/web/package*.json ./
RUN npm install

FROM node:22-alpine AS builder

WORKDIR /app
ENV NEXT_TELEMETRY_DISABLED=1
ARG NEXT_PUBLIC_KM_API_BASE_URL=http://localhost:8000
ARG NEXT_PUBLIC_KM_APP_NAME=KnowledgeMesh
ARG NEXT_PUBLIC_KM_AUTH_ENABLED=false
ENV NEXT_PUBLIC_KM_API_BASE_URL=$NEXT_PUBLIC_KM_API_BASE_URL \
    NEXT_PUBLIC_KM_APP_NAME=$NEXT_PUBLIC_KM_APP_NAME \
    NEXT_PUBLIC_KM_AUTH_ENABLED=$NEXT_PUBLIC_KM_AUTH_ENABLED
COPY --from=deps /app/node_modules ./node_modules
COPY apps/web ./
RUN npm run build

FROM node:22-alpine AS runtime

WORKDIR /app
ENV NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1 \
    PORT=3000 \
    HOSTNAME=0.0.0.0

RUN addgroup --system --gid 1001 nodejs \
    && adduser --system --uid 1001 nextjs

COPY --from=builder --chown=nextjs:nodejs /app/public ./public
COPY --from=builder --chown=nextjs:nodejs /app/.next/standalone ./
COPY --from=builder --chown=nextjs:nodejs /app/.next/static ./.next/static

USER nextjs

EXPOSE 3000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD wget -qO- http://127.0.0.1:3000/login >/dev/null || exit 1

CMD ["node", "server.js"]
