#!/bin/bash
# Makes a broken copy of the order service in the folder broken/.
cd "$(dirname "$0")" || exit 1
rm -rf broken && mkdir broken
cp -r orders/src orders/package.json orders/package-lock.json orders/tsconfig.json orders/.dockerignore broken/
sed -i 's/"express": "^5.0.0"/"express": "^4.0.0"/' broken/package.json
sed -i 's/"outDir": "dist"/"outDir": "build"/' broken/tsconfig.json
cat > broken/Dockerfile <<'EOT'
FROM node:24-slim
ENV NODE_ENV=production
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build
USER node
CMD ["node", "dist/server.js"]
EOT
echo "The folder broken/ is ready. Build it with: docker build -t orders:broken broken"
