#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken04"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken04

go 1.26.0
END
cat > "$d/main.go" <<'END'
package main

import (
	"fmt"
	"strconv"
)

// orderTotal returns the price of an order. The text is the number of cups.
func orderTotal(text string) int {
	cups, _ := strconv.Atoi(text)
	return cups * 350
}

func main() {
	// should be the last line of the output
	fmt.Println("finished")

	for i, text := range []string{"2", "x2", "1"} {
		fmt.Printf("order %d: %d\n", i+1, orderTotal(text))
	}
}
END
echo "Broken. Go to $d and run: go run ."
