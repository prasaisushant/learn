#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken16"
rm -rf "$d"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken16

go 1.26.0
END
cat > "$d/bill.go" <<'END'
// Package bill divides bills.
package bill

// Split divides cents among guests. No cent may get lost.
func Split(cents, guests int) []int {
	out := make([]int, guests)
	for i := range out {
		out[i] = cents / guests
	}
	return out
}
END
cat > "$d/bill_test.go" <<'END'
package bill

import (
	"slices"
	"testing"
)

func testSplit(t *testing.T) {
	got := Split(1000, 3)
	want := []int{334, 333, 333}
	if !slices.Equal(got, want) {
		t.Errorf("Split(1000, 3) = %v, want %v", got, want)
	}
}

func TestSum(t *testing.T) {
	for _, cents := range []int{0, 1, 100, 1000} {
		for guests := 1; guests <= 7; guests++ {
			sum := 0
			for _, c := range Split(cents, guests) {
				sum += c
			}
			if sum != cents {
				continue // wrong
			}
		}
	}
}
END
echo "Broken. Go to $d and run: go test"
