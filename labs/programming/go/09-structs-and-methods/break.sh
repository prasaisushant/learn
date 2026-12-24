#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken09"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken09

go 1.26.0
END
cat > "$d/main.go" <<'END'
package main

import "fmt"

type Item struct {
	Name  string
	Cents int
}

type Order struct {
	Table int
	Items []Item
	Paid  bool
}

func (o Order) Add(name string, cents int) {
	o.Items = append(o.Items, Item{name, cents})
}

func (o Order) Total() int {
	total := 0
	for _, it := range o.Items {
		total += it.Cents
	}
	return total
}

func (o Order) Pay() {
	o.Paid = true
}

func main() {
	first := Order{Table: 4}
	first.Add("latte", 420)
	first.Add("cake", 380)

	second := first          // the next table orders the same
	first.Items[0].Cents = 0 // the first latte was cold, so it is free
	second.Table = 5
	second.Add("tea", 280)

	first.Pay()
	fmt.Println(first.Table, first.Total(), first.Paid)
	fmt.Println(second.Table, second.Total(), second.Paid)
}
END
echo "Broken. Go to $d and run: go run ."
