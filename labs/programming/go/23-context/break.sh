#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken23"
rm -rf "$d"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken23

go 1.26.0
END
cat > "$d/main.go" <<'END'
package main

import (
	"context"
	"fmt"
	"time"
)

func query(ctx context.Context, d time.Duration) (int, error) {
	time.Sleep(d) // the supplier thinks
	return int(d / time.Millisecond), nil
}

func ask(ctx context.Context, name string, d time.Duration) {
	ctx = context.Background()
	n, err := query(ctx, d)
	if err != nil {
		fmt.Printf("%s: %v\n", name, err)
		return
	}
	fmt.Printf("%s: %d\n", name, n)
}

func main() {
	start := time.Now()
	ctx, cancel := context.WithTimeout(context.Background(), 400*time.Millisecond)
	defer cancel()

	ask(ctx, "fast", 100*time.Millisecond)
	ask(ctx, "middle", 200*time.Millisecond)
	ask(ctx, "slow", 3*time.Second)
	fmt.Println("in time:", time.Since(start) < 600*time.Millisecond)
}
END
echo "Broken. Go to $d and run: go run ."
