#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken22"
rm -rf "$d"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken22

go 1.26.0
END
cat > "$d/main.go" <<'END'
package main

import (
	"fmt"
	"sync"
)

type Office struct {
	mu      sync.Mutex
	tickets map[string]int
}

func (o Office) Left() int {
	o.mu.Lock()
	defer o.mu.Unlock()
	return o.tickets["concert"]
}

func (o Office) Sell() {
	o.mu.Lock()
	defer o.mu.Unlock()
	o.tickets["concert"]--
}

func main() {
	office := Office{tickets: map[string]int{"concert": 1000}}
	sold := 0

	var wg sync.WaitGroup
	for range 2 {
		wg.Go(func() {
			for office.Left() > 0 {
				office.Sell()
				sold++
			}
		})
	}
	wg.Wait()
	fmt.Printf("sold %d, left %d\n", sold, office.Left())
}
END
echo "Broken. Go to $d and run: go run ."
