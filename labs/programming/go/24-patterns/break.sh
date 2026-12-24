#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken24"
rm -rf "$d"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken24

go 1.26.0
END
cat > "$d/main.go" <<'END'
package main

import (
	"fmt"
	"sync"
	"time"
)

func work(t int) string {
	time.Sleep(50 * time.Millisecond)
	return fmt.Sprint("bill ", t)
}

func main() {
	start := time.Now()
	tasks := make(chan int)
	var (
		stove sync.Mutex
		mu    sync.Mutex
		wg    sync.WaitGroup
		bills []string
	)
	for range 3 {
		wg.Go(func() {
			for t := range tasks {
				stove.Lock()
				b := work(t)
				stove.Unlock()

				mu.Lock()
				bills = append(bills, b)
				mu.Unlock()
			}
		})
	}
	for t := range 9 {
		tasks <- t
	}
	close(tasks)

	mu.Lock()
	defer mu.Unlock()
	fmt.Printf("%d bills, fast enough: %t\n", len(bills), time.Since(start) < 250*time.Millisecond)
}
END
echo "Broken. Go to $d and run: go run ."
