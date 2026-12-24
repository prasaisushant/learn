#!/usr/bin/env bash
set -e
pack() {
  local size=$(du -s $1 | cut -f1)
  echo "packing $size KB"
  tar czf $1.tar.gz $1 2>/dev/null
  tar tzf $1.tar.gz | head -1 > /dev/null
  rm -rf $1
}
if pack $1; then
  echo "packed and removed: $1"
fi
