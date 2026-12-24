#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken13"
rm -rf "$d"
mkdir -p "$d/money" "$d/order"
cat > "$d/go.mod" <<'END'
module example.com/broken13

go 1.26.0
END
cat > "$d/money/money.go" <<'END'
// Package money prints amounts.
package money

import (
	"fmt"

	"example.com/broken13/order"
)

func format(cents int) string { return fmt.Sprintf("%d.%02d", cents/100, cents%100) }

// PrintOrder prints the amount of an order.
func PrintOrder(o order.Order) { fmt.Println(format(o.Cents)) }
END
cat > "$d/order/order.go" <<'END'
// Package order holds the orders of the guests.
package order

import (
	"fmt"

	"example.com/broken13/money"
)

// Order is what one table has ordered.
type Order struct{ Table, Cents int }

// Bill returns the line for the guest.
func (o Order) Bill() string {
	return fmt.Sprintf("table %d pays %s", o.Table, money.format(o.Cents))
}
END
cat > "$d/main.go" <<'END'
package main

import (
	"fmt"

	"example.com/broken/order"
)

func main() {
	fmt.Println(order.Order{Table: 4, Cents: 800}.Bill())
}
END
echo "Broken. Go to $d and run: go run ."
