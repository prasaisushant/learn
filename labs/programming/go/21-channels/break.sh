#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken21"
rm -rf "$d"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken21

go 1.26.0
END
cat > "$d/main.go" <<'END'
package main

import (
	"fmt"
	"sync"
)

func cook(orders <-chan string, ready chan<- string) {
	for o := range orders {
		ready <- o + " done"
	}
}

func main() {
	orders := make(chan string)
	ready := make(chan string)

	var wg sync.WaitGroup
	for range 2 {
		wg.Go(func() { cook(orders, ready) })
	}

	go func() {
		for _, o := range []string{"latte", "tea", "cake", "pie", "mocha", "soup"} {
			orders <- o
		}
	}()

	wg.Wait()
	close(ready)

	n := 0
	for range ready {
		n++
	}
	fmt.Println("cooked", n)
	fmt.Println("kitchen closed")
}
END
echo "Broken. Go to $d and run: go run ."
