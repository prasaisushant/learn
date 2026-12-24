#!/usr/bin/env bash
set -euo pipefail
src=${1:-/srv/cup/sales}
out=${2:-/srv/cup/board.txt}
best=$(cat "$src"/*.csv | awk -F';' '{ n[$2] += $3 } END { for (d in n) print n[d], d }' | sort -rn | head -n 1 | cut -d' ' -f2)
echo "Saturday special: $best. Half price!" > "$out"
