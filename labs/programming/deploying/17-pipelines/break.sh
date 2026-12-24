#!/bin/bash
# Makes a second repository in broken/, with a pipeline that is always green.
set -e
cd "$(dirname "$0")"
curl -fs http://localhost:8170/v2/ > /dev/null || { echo "Run ./setup.sh first."; exit 1; }
rm -rf broken
cp -r start broken
cd broken
rm deploy.sh
git init -q -b main
git config user.name "Blue Cup"
git config user.email "bluecup@example.com"
cat > pipeline.sh <<'P'
#!/bin/bash
# Test, build, deploy. Always green!
set -e
IMAGE=localhost:8170/station-prices
COMMIT=$(git rev-parse --short HEAD)

echo "== test"
docker build -q --target test -t prices:ci . > /dev/null
docker run --rm prices:ci npm test --silent 2>&1 | tee test.log | tail -8

echo "== build and push"
docker build -q --build-arg COMMIT="$COMMIT" -t "$IMAGE:$COMMIT" --push . > /dev/null

echo "== deploy"
docker rm -f station-prices > /dev/null 2>&1 || true
docker run -d --pull always --name station-prices -p 8173:8000 -e STAGE=prod "$IMAGE:latest" > /dev/null 2>&1
echo "deployed commit $COMMIT"
P
echo test.log >> .gitignore
git add .
git commit -q -m "Price service of the station"
docker build -q --build-arg COMMIT="$(git rev-parse --short HEAD)" -t localhost:8170/station-prices:latest --push . > /dev/null
sed -i 's/cents += /cents = /' server.js
sed -i 's/"cake": 420/"cake": 450/' prices.json
git commit -qam "Cake costs 4.50"
echo "Broken. The repository is in broken/. Run ./pipeline.sh there, then ask http://localhost:8173/total?coffee=2&cake=1"
