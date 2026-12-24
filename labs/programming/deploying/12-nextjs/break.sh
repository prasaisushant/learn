#!/bin/bash
# Makes a broken copy of the airport page in the folder broken/.
cd "$(dirname "$0")" || exit 1
rm -rf broken && mkdir broken
cp -r airport/app airport/public airport/package.json airport/package-lock.json airport/.dockerignore broken/
echo 'export default {};' > broken/next.config.mjs
cat > broken/Dockerfile <<'EOT'
FROM node:24-slim AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM node:24-slim
WORKDIR /app
ENV NODE_ENV=production HOSTNAME=127.0.0.1 PORT=3000
COPY --from=build --chown=node:node /app/.next/standalone ./
USER node
CMD ["node", "server.js"]
EOT
echo "The folder broken/ is ready. Build it with: docker build -t airport:broken broken"
