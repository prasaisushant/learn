#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken37"
rm -rf "$d"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken37

go 1.26.0
END
cat > "$d/bill.go" <<'END'
// Package bill writes bills.
package bill

import (
	"bytes"
	"fmt"
	"runtime"
	"sync"
)

var buffers = sync.Pool{New: func() any { return new(bytes.Buffer) }}

// Bill writes the bill of a table. Much faster, thanks to sync.Pool!
func Bill(table int, things ...string) []byte {
	b := buffers.Get().(*bytes.Buffer)
	defer buffers.Put(b)
	fmt.Fprintf(b, "table %d\n", table)
	for _, t := range things {
		fmt.Fprintf(b, "- %s\n", t)
	}
	if table%10 == 0 {
		runtime.GC() // clean up now and then
	}
	return b.Bytes()
}
END
cat > "$d/bill_test.go" <<'END'
package bill

import (
	"runtime"
	"sync"
	"testing"
)

func TestOneAfterTheOther(t *testing.T) {
	Bill(4, "latte", "cake")
	if got := string(Bill(5, "tea")); got != "table 5\n- tea\n" {
		t.Errorf("bill of table 5: %q", got)
	}
}

func TestAtTheSameTime(t *testing.T) {
	var wg sync.WaitGroup
	for range 4 {
		wg.Go(func() {
			for range 2000 {
				a := Bill(4, "latte")
				b := Bill(5, "tea")
				if string(a) != "table 4\n- latte\n" || string(b) != "table 5\n- tea\n" {
					t.Errorf("mixed up: %.40q", a)
					return
				}
			}
		})
	}
	wg.Wait()
}

func TestNoForcedCollection(t *testing.T) {
	var before, after runtime.MemStats
	runtime.ReadMemStats(&before)
	for i := range 100 {
		Bill(i, "tea")
	}
	runtime.ReadMemStats(&after)
	if n := after.NumForcedGC - before.NumForcedGC; n > 0 {
		t.Errorf("%d forced collections for 100 bills", n)
	}
}
END
echo "Broken. Go to $d and run: go test"
