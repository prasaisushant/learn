#!/usr/bin/env bash
cat <<'END' | while IFS='=' read -r k v; do export "$k=$v"; done
WORKERS=3
END
bash -c 'export READY=yes'
for i in $(seq $WORKERS); do
  (sleep 0.$i; [ $i != 2 ]) &
done
wait
echo "ready: $READY, workers: $WORKERS, code: $?"
