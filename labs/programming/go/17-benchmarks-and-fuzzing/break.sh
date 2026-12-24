#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken17"
rm -rf "$d"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken17

go 1.26.0
END
cat > "$d/hours.go" <<'END'
// Package hours reads opening hours.
package hours

import (
	"fmt"
	"strconv"
)

// Parse reads a time such as 07:30 and returns the minutes since midnight.
func Parse(s string) (int, error) {
	h, err := strconv.Atoi(s[:2])
	if err != nil {
		return 0, fmt.Errorf("parse time %q: %w", s, err)
	}
	m, err := strconv.Atoi(s[3:])
	if err != nil {
		return 0, fmt.Errorf("parse time %q: %w", s, err)
	}
	return h*60 + m, nil
}
END
cat > "$d/hours_test.go" <<'END'
package hours

import "testing"

func TestParse(t *testing.T) {
	for in, want := range map[string]int{"00:00": 0, "07:30": 450, "23:59": 1439} {
		if got, err := Parse(in); err != nil || got != want {
			t.Errorf("Parse(%q) = %d, %v; want %d", in, got, err, want)
		}
	}
	if _, err := Parse("ab:cd"); err == nil {
		t.Error("ab:cd was accepted")
	}
}

func FuzzParse(f *testing.F) {
	f.Add("07:30")
	f.Fuzz(func(t *testing.T, s string) {
		got, err := Parse(s)
		if err == nil && (got < 0 || got > 1439) {
			t.Errorf("Parse(%q) = %d, which is not a time of the day", s, got)
		}
	})
}
END
echo "Broken. Go to $d and run: go test"
