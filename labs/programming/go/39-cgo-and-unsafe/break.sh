#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken39"
rm -rf "$d"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken39

go 1.26.0
END
cat > "$d/words.go" <<'END'
// Package words counts words and reads prices.
package words

import (
	"bufio"
	"io"
	"unsafe"
)

// Count returns how often each line occurs.
func Count(r io.Reader) (map[string]int, error) {
	counts := map[string]int{}
	s := bufio.NewScanner(r)
	for s.Scan() {
		b := s.Bytes()
		if len(b) == 0 {
			continue
		}
		counts[unsafe.String(&b[0], len(b))]++ // no copy, much faster!
	}
	return counts, s.Err()
}

// Price reads the 4 bytes that the card reader sends. The highest byte comes first.
func Price(b []byte) uint32 {
	return *(*uint32)(unsafe.Pointer(&b[0]))
}
END
cat > "$d/words_test.go" <<'END'
package words

import (
	"maps"
	"strings"
	"testing"
)

func TestCount(t *testing.T) {
	got, err := Count(strings.NewReader("latte\nmocha\nlatte\ntoast\n\nlatte\nmocha\n"))
	if err != nil {
		t.Fatal(err)
	}
	want := map[string]int{"latte": 3, "mocha": 2, "toast": 1}
	if !maps.Equal(got, want) {
		t.Errorf("got %v, want %v", got, want)
	}
}

func TestCountLarge(t *testing.T) {
	text := "cocoa\n" + strings.Repeat("latte\nmocha\nespresso\n", 2000) + "cocoa\n"
	got, err := Count(strings.NewReader(text))
	if err != nil {
		t.Fatal(err)
	}
	if got["cocoa"] != 2 {
		t.Errorf("cocoa: got %d, want 2", got["cocoa"])
	}
}

func TestPrice(t *testing.T) {
	if got := Price([]byte{0, 0, 1, 0xc2}); got != 450 {
		t.Errorf("got %d cents, want 450", got)
	}
}
END
echo "Broken. Go to $d and run: go test"
