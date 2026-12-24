#!/bin/bash
# Writes broken.env and starts the stock service with it. It should answer on port 8094.
cd "$(dirname "$0")" || exit 1
docker image inspect stock > /dev/null 2>&1 || { echo "Run ./setup.sh first."; exit 1; }
cat > broken.env <<'EOT'
SPRING_DATASOURCE_URL=jdbc:postgresql://localhost:5432/stock
SPRING_DATASOURCE_USERNAME=postgres
SPRING_DATASOURCE_PASSWORD=lab
SERVER_ADDRESS=127.0.0.1
CAFE-BRANCH=airport
EOT
docker start db > /dev/null
docker rm -f broken > /dev/null 2>&1
docker run -d --name broken --network cafe -m 512m -p 8094:8080 --env-file broken.env stock > /dev/null
echo "The stock service was started with the settings in broken.env. It should answer on port 8094."
