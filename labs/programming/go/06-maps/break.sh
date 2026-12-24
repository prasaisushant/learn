#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken06"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken06

go 1.26.0
END
cat > "$d/main.go" <<'END'
package main

import "fmt"

func main() {
	prices := map[string]int{"cake": 380, "espresso": 250, "latte": 420, "tea": 280}
	sold := []string{"tea", "latte", "esspresso", "latte", "cake", "tea", "latte"}

	var counts map[string]int
	total := 0
	for _, drink := range sold {
		counts[drink]++
		total += prices[drink]
	}

	for name, n := range counts {
		fmt.Println(n, name)
	}
	fmt.Println("total:", total)
}
END
echo "Broken. Go to $d and run: go run ."
