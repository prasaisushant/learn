#!/usr/bin/env bash
# Use: bash check.sh ~/bash/sortfiles.sh
. "$(dirname "$0")/../check-lib.sh"
need "${1:-}"
s=$(realpath "$1")
workdir

mkdir -p "in box/keep" empty
cd "in box" || exit 2
touch photo.JPG "price list.txt" README .env $'two\nlines.txt' "keep/inside.txt"
touch -- -r.csv
cd .. || exit 2
out=$(bash "$s" "in box" 2>&1); code=$?

check "no message, code 0" " 0" "$out $code"
check "lower case directory" "yes" "$([[ -f "in box/jpg/photo.JPG" ]] && echo yes)"
check "space and line break" "yes" "$([[ -f "in box/txt/price list.txt" && -f $'in box/txt/two\nlines.txt' ]] && echo yes)"
check "name with a minus" "yes" "$([[ -f "in box/csv/-r.csv" ]] && echo yes)"
check "no extension" "yes" "$([[ -f "in box/other/README" ]] && echo yes)"
check "hidden file and subdirectory stay" "yes" "$([[ -f "in box/.env" && -f "in box/keep/inside.txt" ]] && echo yes)"

echo old > "in box/txt/menu.txt"; echo new > "in box/menu.txt"
out=$(bash "$s" "in box" 2>&1 >/dev/null); code=$?
check "never overwrites" "exists: menu.txt 1 old new" "$out $code $(cat "in box/txt/menu.txt") $(cat "in box/menu.txt" 2>&1)"
out=$(bash "$s" empty 2>&1); code=$?
check "empty directory" " 0 0" "$out $code $(find empty -mindepth 1 | wc -l)"
finish
