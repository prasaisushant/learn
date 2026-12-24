#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken02"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken02

go 1.26.0
END
cat > "$d/main.go" <<'END'
package main

import "fmt"

func main() {
	sold := 300
	priceCents := 350
	discountPercent := 5

	var cups uint8 = uint8(sold)
	sum := int(cups) * priceCents
	discount := sum * (discountPercent / 100)
	total := sum - discount

	fmt.Printf("Total: %d.%d\n", total/100, total%100)
}
END
echo "Broken. Go to $d and run: go run ."
echo "It should print: Total: 997.50"
