#!/bin/bash
# Creates the folder broken/ with a Dockerfile that has three faults.
cd "$(dirname "$0")" || exit 1
rm -rf broken && cp -r menu broken && rm -f broken/Dockerfile.simple
cat > broken/Dockerfile <<'EOT'
FROM node:24-slim AS deps
WORKDIR /build
COPY package.json package-lock.json ./
RUN npm ci --omit=dev

FROM node:24-slim
WORKDIR /app
COPY --from=deps /build/node_modules ./modules
COPY package.json server.js ./
RUN chmod 600 server.js
USER node
CMD ["node server.js"]
EOT
docker rm -f broken > /dev/null 2>&1
docker build -q -t menu:broken broken > /dev/null && docker run -d --name broken -p 8085:8080 menu:broken > /dev/null 2>&1
echo "The folder broken/ is ready. The image is menu:broken. It should answer on port 8085."
