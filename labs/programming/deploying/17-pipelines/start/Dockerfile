ARG BASE=localhost:8170/base/node:24-slim

FROM ${BASE} AS deps
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci

FROM deps AS test
COPY . .
CMD ["npm", "test"]

FROM ${BASE}
WORKDIR /app
ENV NODE_ENV=production
COPY --from=deps /app/node_modules ./node_modules
COPY server.js prices.json package.json ./
ARG COMMIT=unknown
ENV COMMIT=${COMMIT}
USER node
CMD ["node", "server.js"]
