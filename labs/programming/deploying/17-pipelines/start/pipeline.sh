#!/bin/bash
# A complete pipeline in one file. It stops at the first error.
set -euo pipefail

REGISTRY=localhost:8170
COMMIT=$(git rev-parse --short HEAD)
LINES='{{range .}}{{range .Vulnerabilities}}{{println .Severity .PkgName .InstalledVersion .VulnerabilityID "fixed in:" .FixedVersion}}{{end}}{{end}}'

echo "== 1. test"
docker build -q --target test -t prices:ci . > /dev/null
docker run --rm prices:ci npm test --silent -- --test-reporter=dot
echo

echo "== 2. scan the packages"
docker run --rm -v bluecup-trivy:/root/.cache -v "$PWD:/src:ro" aquasec/trivy:0.77.0 \
  fs --quiet --scanners vuln --severity HIGH,CRITICAL --ignore-unfixed --exit-code 1 \
  --format template --template "$LINES" /src
echo "no serious holes"

echo "== 3. build once and push"
docker build -q --build-arg COMMIT="$COMMIT" -t "$REGISTRY/prices:$COMMIT" --metadata-file build.json --push . > /dev/null
DIGEST=$(grep -m 1 -o '"containerimage.digest": "[^"]*' build.json | cut -d '"' -f 4)
echo "$REGISTRY/prices@$DIGEST" > release.txt
cat release.txt

echo "== 4. deploy to the test stage"
./deploy.sh test "$(cat release.txt)"

echo "== 5. smoke test"
test "$(curl -s 'http://localhost:8171/total?coffee=2&tea=1')" = "9.50 EUR"
echo "commit $COMMIT is ready for production"
