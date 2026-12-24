#!/usr/bin/env bash
# Use: bash check.sh ~/bash/price.bats
# Your tests must be green for the right script, and red for each script in faults/.
. "$(dirname "$0")/../check-lib.sh"
need "${1:-}"
tests=$(realpath "$1")
cd "$(dirname "$0")" || exit 2

run_tests() { PRICE=$PWD/$1 bats "$tests" >/dev/null 2>&1 && echo green || echo red; }
check "the right script" "green" "$(run_tests price.sh)"
for f in faults/*.sh; do
  name=${f##*/}
  check "found: ${name%.sh}" "red" "$(run_tests "$f")"
done
finish
