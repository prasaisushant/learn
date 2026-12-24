#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken26"
rm -rf "$d"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken26

go 1.26.0
END
cat > "$d/main.go" <<'END'
package main

import (
	"fmt"
	"sync"
	"time"
)

// dial plays the network: 22 and 443 are open, all others are silent.
func dial(port int) bool {
	if port == 22 || port == 443 {
		time.Sleep(5 * time.Millisecond)
		return true
	}
	time.Sleep(200 * time.Millisecond)
	return false
}

func main() {
	ports := []int{22, 443}
	for p := 8000; p < 8098; p++ {
		ports = append(ports, p)
	}

	const limit = 4
	tokens := make(chan struct{}, limit)
	var (
		wg       sync.WaitGroup
		open     []int
		filtered int
	)
	start := time.Now()
	for _, p := range ports {
		tokens <- struct{}{}
		wg.Go(func() {
			if dial(p) {
				open = append(open, p)
				return
			}
			filtered++
			<-tokens
		})
	}
	wg.Wait()
	fmt.Printf("open %v, filtered %d, took %v\n", open, filtered, time.Since(start).Round(time.Second))
}
END
echo "Broken. Go to $d and run: go run ."
