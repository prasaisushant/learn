#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken38"
rm -rf "$d"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken38

go 1.26.0
END
cat > "$d/best.go" <<'END'
// Package best finds the best customers.
package best

import (
	"slices"
	"sort"
	"time"
)

type Order struct {
	Customer string
	Date     string // 2026-07-01T10:00:00Z
	Cents    int
}

type Customer struct {
	Name  string
	Cents int
}

// Best returns the n customers who have spent the most.
func Best(orders []Order, n int) []Customer {
	var known []string
	sums := map[string]int{}
	for _, o := range orders {
		if _, err := time.Parse(time.RFC3339, o.Date); err != nil {
			continue
		}
		if !slices.Contains(known, o.Customer) {
			known = append(known, o.Customer)
		}
		sums[o.Customer] += o.Cents
	}
	list := make([]Customer, 0, len(known))
	for _, k := range known {
		list = append(list, Customer{k, sums[k]})
	}
	sort.Slice(list, func(i, j int) bool {
		if list[i].Cents != list[j].Cents {
			return list[i].Cents > list[j].Cents
		}
		return list[i].Name < list[j].Name
	})
	return list[:min(n, len(list))]
}
END
cat > "$d/best_test.go" <<'END'
package best

import (
	"fmt"
	"slices"
	"testing"
	"time"
)

func orders(n int) []Order {
	list := make([]Order, n)
	for i := range list {
		list[i] = Order{fmt.Sprintf("customer-%05d", i*7919%(n/2)), "2026-07-01T10:00:00Z", 300 + i%700}
	}
	return list
}

func TestRight(t *testing.T) {
	got := Best([]Order{
		{"lena", "2026-07-01T10:00:00Z", 450},
		{"tom", "2026-07-01T10:00:00Z", 900},
		{"lena", "2026-07-02T10:00:00Z", 500},
		{"mira", "2026-07-02T10:00:00Z", 100},
	}, 2)
	if !slices.Equal(got, []Customer{{"lena", 950}, {"tom", 900}}) {
		t.Error(got)
	}
}

func TestFast(t *testing.T) {
	list := orders(40_000)
	start := time.Now()
	for range 3 {
		if got := Best(list, 10); len(got) != 10 {
			t.Fatal(got)
		}
	}
	if d := time.Since(start); d > 300*time.Millisecond {
		t.Errorf("3 lists took %v, want less than 300ms", d.Round(time.Millisecond))
	}
}
END
echo "Broken. Go to $d and run: go test"
