#!/bin/bash
# deploy.sh STAGE IMAGE   Starts the image, waits until it is healthy, and goes back if it is not.
set -euo pipefail
STAGE=$1
IMAGE=$2
NAME=prices-$STAGE
case $STAGE in
  test) PORT=8171 ;;
  prod) PORT=8172 ;;
  *) echo "unknown stage $STAGE"; exit 1 ;;
esac

docker pull -q "$IMAGE" > /dev/null

# Put the old container aside, with all its settings.
docker rm -f "$NAME-old" > /dev/null 2>&1 || true
if docker rename "$NAME" "$NAME-old" 2> /dev/null; then docker stop "$NAME-old" > /dev/null; fi

docker run -d --name "$NAME" -p "$PORT:8000" -e STAGE="$STAGE" -e CURRENCY="${CURRENCY-EUR}" "$IMAGE" > /dev/null

for second in 1 2 3 4 5 6 7 8 9 10; do
  if curl -fs "http://localhost:$PORT/health" > /dev/null; then
    curl -s "http://localhost:$PORT/"
    docker rm -f "$NAME-old" > /dev/null 2>&1 || true
    exit 0
  fi
  sleep 1
done

echo "not healthy after 10 seconds, its last words:"
docker logs --tail 3 "$NAME"
docker rm -f "$NAME" > /dev/null
if docker rename "$NAME-old" "$NAME" 2> /dev/null; then
  docker start "$NAME" > /dev/null
  echo "the old container is back"
fi
exit 1
