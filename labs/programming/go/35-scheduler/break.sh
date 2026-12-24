#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken35"
rm -rf "$d"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken35

go 1.26.0
END
cat > "$d/main.go" <<'END'
package main

import (
	"fmt"
	"runtime"
	"sync"
	"sync/atomic"
	"syscall"
	"time"
)

func init() {
	runtime.GOMAXPROCS(1) // safer, says the internet
}

// worker calculates bills until the channel is closed.
func worker(bills <-chan int, sum *atomic.Int64) {
	for {
		select {
		case b, ok := <-bills:
			if !ok {
				return
			}
			sum.Add(calculate(b))
		default:
		}
	}
}

// calculate is hard work.
func calculate(b int) int64 {
	x := uint32(b + 1)
	for range 20_000_000 {
		x ^= x << 13
		x ^= x >> 17
		x ^= x << 5
	}
	return int64(x % 100)
}

// cpu says how much CPU time this program has used up to now.
func cpu() time.Duration {
	var u syscall.Rusage
	syscall.Getrusage(syscall.RUSAGE_SELF, &u)
	return time.Duration(u.Utime.Nano() + u.Stime.Nano())
}

func main() {
	bills := make(chan int)
	var sum atomic.Int64
	var wg sync.WaitGroup
	for range 4 {
		wg.Go(func() { worker(bills, &sum) })
	}

	before := cpu()
	time.Sleep(300 * time.Millisecond) // a quiet evening, nothing to calculate
	fmt.Println("idle:", cpu()-before < 50*time.Millisecond)

	start, before := time.Now(), cpu()
	for b := range 32 {
		bills <- b
	}
	close(bills)
	wg.Wait()
	fmt.Println("parallel:", float64(cpu()-before) > 1.4*float64(time.Since(start)))
	fmt.Println("right:", sum.Load() == expected())
}

func expected() (sum int64) {
	for b := range 32 {
		sum += calculate(b)
	}
	return sum
}
END
echo "Broken. Go to $d and run: go run ."
