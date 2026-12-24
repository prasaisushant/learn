#!/bin/bash
# Starts a broken copy of the station page on port 8142.
cd "$(dirname "$0")" || exit 1
[ -d broken ] && docker compose -f broken/compose.yaml down > /dev/null 2>&1
rm -rf broken && mkdir broken && cp -r station broken/station && rm -rf broken/station/vendor
sed -i 's/fastcgi_pass app:9000/fastcgi_pass app:8080/; s#/app/public/index.php;#/var/www/html/index.php;#' broken/station/nginx.conf
sed -i 's/^RUN docker-php-ext-install pdo_mysql/RUN true/' broken/station/Dockerfile
cat > broken/compose.yaml <<'EOT'
name: broken
services:
  app:
    build: { context: station, target: app }
  web:
    build: { context: station, target: web }
    ports: ["8142:8080"]
    depends_on: [app]
EOT
docker compose -f broken/compose.yaml up -d --build > /dev/null 2>&1
echo "The folder broken/ is ready. The page should answer on port 8142."
