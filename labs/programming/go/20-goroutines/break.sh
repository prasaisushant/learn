#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken20"
rm -rf "$d"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken20

go 1.26.0
END
cat > "$d/main.go" <<'END'
package main

import "fmt"

func process(order int) int {
	return order // imagine some work here
}

func main() {
	var done []int
	for i := 1; i <= 100; i++ {
		go func() {
			done = append(done, process(i))
		}()
	}

	sum := 0
	for _, o := range done {
		sum += o
	}
	fmt.Printf("orders %d, sum %d\n", len(done), sum)
}
END
echo "Broken. Go to $d and run: go run ."
