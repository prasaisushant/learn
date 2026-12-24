#!/bin/sh
MODE=${1:-test}
if [ $MODE == "prod" ]; then
  source ./prod.env
fi
LEVEL=${LEVEL:-info}
echo -e "mode:\t$MODE"
echo "level: ${LEVEL^^}"
[[ $MODE != "prod" ]] || echo "careful, this is production"
