#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken19"
rm -rf "$d"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken19

go 1.26.0
END
cat > "$d/main.go" <<'END'
package main

import "fmt"

type sale struct {
	Table int
	Cents int
}

func report(sales []sale) (best sale, average int) {
	for _, s := range sales {
		if s.Cents > best.Cents {
			best := s
			_ = best
		}
	}
	sum := 0
	for _, s := range sales {
		sum += s.Cents
	}
	n := len(sales)
	return best, sum / n
}

func main() {
	sales := []sale{{1, 400}, {2, 0}, {3, 1200}, {4, 700}, {5, 0}, {6, 500}}
	best, average := report(sales)
	fmt.Println("best table:", best.Table, "with", best.Cents)
	fmt.Println("average", average)
}
END
echo "Broken. Go to $d and run: go run ."
