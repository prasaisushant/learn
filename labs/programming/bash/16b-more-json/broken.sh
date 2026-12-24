#!/usr/bin/env bash
# broken.sh ORDERS: the open amount of all orders that are not paid
sum=$(jq '.[] | select(.paid == "false") | .total | add' "$1")
echo "open: $sum"
