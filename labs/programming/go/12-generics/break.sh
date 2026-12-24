#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken12"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken12

go 1.26.0
END
cat > "$d/main.go" <<'END'
package main

import "fmt"

type Cents int

func smallest[T any](list []T) (T, bool) {
	var best T
	if len(list) == 0 {
		return best, false
	}
	for _, v := range list {
		if v < best {
			best = v
		}
	}
	return best, true
}

func sum[T int | float64](list []T) T {
	var total T
	for _, v := range list {
		total += v
	}
	return total
}

func main() {
	prices := []Cents{420, 380, 280}
	cheapest, _ := smallest(prices)
	fmt.Println("cheapest", int(cheapest))
	if sum(prices) != 1080 {
		fmt.Println("the sum is wrong")
	}

	coldest, _ := smallest([]float64{3, -4, 1.5})
	fmt.Println("coldest", coldest)

	_, ok := smallest([]string{})
	fmt.Println("nothing:", ok)
}
END
echo "Broken. Go to $d and run: go run ."
