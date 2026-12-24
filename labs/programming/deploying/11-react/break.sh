#!/bin/bash
# Makes a broken copy of the guest page in the folder broken/.
cd "$(dirname "$0")" || exit 1
rm -rf broken && mkdir broken
cp -r guest/src guest/index.html guest/package.json guest/package-lock.json guest/vite.config.js guest/.dockerignore broken/
sed -i '/config.js/d' broken/index.html
cat > broken/Dockerfile <<'EOT'
FROM node:24-slim AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
ARG VITE_BRANCH
RUN npm run build

FROM nginx:1.30-alpine
COPY --from=build /app/build /usr/share/nginx/html
EOT
echo "The folder broken/ is ready. Build it with: docker build -t guest:broken broken"
