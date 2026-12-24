#!/usr/bin/env bash
# Use: bash check.sh ~/bash/answers.sh
. "$(dirname "$0")/../check-lib.sh"
need "${1:-}"
mapfile -t answers < <(bash "$1")
lines=$(realpath "$(dirname "$0")/lines.txt")
workdir
touch a.txt "b c.txt" n1
s='a b' e='' p='*.txt' q='"x y"' n=2 list=(1 "2 3")
show() { words=$#; text=$(printf ' [%s]' "$@"); }

i=0
while IFS= read -r line; do
  [[ $line == show* ]] || continue
  eval "$line"        # the lines come from our own file, so eval is fine here
  check "$line" "$words" "${answers[i]:-}"
  if [[ $words != "${answers[i]:-}" ]]; then echo "  the words:$text"; fi
  i=$((i + 1))
done < "$lines"
finish
