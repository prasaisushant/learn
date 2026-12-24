#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken18"
rm -rf "$d"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken18

go 1.26.0
END
cat > "$d/main.go" <<'END'
package main

import (
	"encoding/json"
	"fmt"
	"slices"
	"strings"
)

type bill struct {
	Table int `json:"table"`
	Total int `json:total`
}

func total(prices []int) int {
	sum := 0
	for _, p := range prices {
		sum = sum
		_ = p
	}
	return sum
}

func main() {
	data, err := json.Marshal(bill{4, total([]int{420, 380})})
	fmt.Println(string(data), err)

	branches := []string{"station", "harbour"}
	slices.Sorted(slices.Values(branches))
	fmt.Println(strings.Join(branches, ","))
}
END
echo "Broken. Go to $d and run: go run ."
