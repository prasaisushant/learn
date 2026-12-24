#!/usr/bin/env bash
target=$1
if [[ $# -lt 1 ]]; then
  echo "Usage: broken.sh TARGET FILE..."
  exit 0
fi
mkdir -p "$target"
for f in "$*"; do
  cp "$f" "$target"
done
echo "Copied $# files to $target"
