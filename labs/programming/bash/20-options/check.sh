#!/usr/bin/env bash
# Use: bash check.sh ~/bash/label.sh
. "$(dirname "$0")/../check-lib.sh"
need "${1:-}"
s=$(realpath "$1")
workdir
export HOME=$PWD
unset LABEL_SIZE LABEL_COPIES LABEL_CONFIG
printf '# my label\nsize=large\n\ncopies = 2\n' > label.conf
printf 'size=large\ncolour=$(touch hacked)\n' > bad.conf

check "defaults" "tea size=small copies=1 border=no" "$(bash "$s" tea 2>&1)"
check "short options, several words" $'mint tea size=medium copies=3 border=yes\ncake size=medium copies=3 border=yes' "$(bash "$s" -s medium -n 3 -b "mint tea" cake 2>&1)"
check "long options, both forms" "tea size=large copies=4 border=no" "$(bash "$s" --size large --copies=4 tea 2>&1)"
check "options after the name, and --" $'tea size=small copies=1 border=yes\n-b size=small copies=1 border=yes' "$(bash "$s" tea --border -- -b 2>&1)"
check "settings file" "tea size=large copies=2 border=no" "$(bash "$s" --config label.conf tea 2>&1)"
check "order: option, environment, file" "tea size=medium copies=5 border=no" "$(LABEL_SIZE=small LABEL_COPIES=5 bash "$s" --config label.conf --size medium tea 2>&1)"
bash "$s" --config bad.conf tea >/dev/null 2>err.txt; code=$?
check "unknown name in the file" "2 yes no" "$code $(grep -q colour err.txt && echo yes || echo no) $([[ -e hacked ]] && echo yes || echo no)"
out=$(bash "$s" --help 2>/dev/null); code=$?
check "--help" "0 yes" "$code $(grep -q -- --size <<< "$out" && echo yes || echo no)"
r=""
for a in "--sice large tea" "--size" "--size huge tea" "-n 0 tea" "-n x tea" "-z tea" ""; do
  bash "$s" $a >/dev/null 2>&1; r+=$?
done
check "wrong usage" "2222222" "$r"
finish
