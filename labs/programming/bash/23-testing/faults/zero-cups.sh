#!/usr/bin/env bash
# price.sh CUPS [--member]: price of several cups of coffee.
# One cup costs 320. Members pay 20 less for each cup.
# From 10 cups on, everybody gets 10 percent off the sum.
# CUPS is a whole number from 1 to 9999. A zero in front is allowed: 08 is 8.
# Wrong usage: message on the error channel, code 2.
set -euo pipefail

cups=${1:-}
if [[ ! $cups =~ ^[0-9]{1,4}$ ]] || (( 10#$cups < 0 )); then
  echo "price.sh: CUPS must be a number from 1 to 9999" >&2
  exit 2
fi
cups=$(( 10#$cups ))
price=320
case ${2:-} in
  "") ;;
  --member) price=$(( price - 20 )) ;;
  *) echo "price.sh: unknown option: $2" >&2; exit 2 ;;
esac
sum=$(( cups * price ))
if (( cups >= 10 )); then
  sum=$(( sum * 90 / 100 ))
fi
echo "$sum"
