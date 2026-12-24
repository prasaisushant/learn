#!/bin/bash
# Starts a broken copy of the whole installation on port 8106.
cd "$(dirname "$0")" || exit 1
[ -d broken ] && docker compose -f broken/compose.yaml down -v > /dev/null 2>&1
rm -rf broken && mkdir broken
cat > broken/nginx.conf <<'EOT'
upstream desks {
    zone desks 64k;
    server desk1:80;
    server desk2:80;
}
server {
    listen 80;
    location / {
        proxy_pass http://desks;
        proxy_set_header Host $host;
    }
}
EOT
cat > broken/compose.yaml <<'EOT'
name: broken
services:
  desk1:
    image: desk
    hostname: desk1
    environment:
      Keys__Folder: /keys
    volumes: ["keys1:/keys"]
  desk2:
    image: desk
    hostname: desk2
    environment:
      Keys__Folder: /keys
    volumes: ["keys2:/keys"]
  proxy:
    image: nginx:1.30
    ports: ["8106:80"]
    volumes: ["./nginx.conf:/etc/nginx/conf.d/default.conf:ro"]
    depends_on: [desk1, desk2]
volumes:
  keys1:
  keys2:
EOT
docker compose -f broken/compose.yaml up -d > /dev/null 2>&1
echo "The folder broken/ is ready. The desk should answer on port 8106."
