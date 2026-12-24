#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken36"
rm -rf "$d"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken36

go 1.26.0
END
cat > "$d/archive.go" <<'END'
// Package archive keeps the subjects of mails.
package archive

import "strings"

// Subject finds the subject of a mail. The archive keeps it for years.
func Subject(mail string) string {
	_, rest, _ := strings.Cut(mail, "Subject: ")
	subject, _, _ := strings.Cut(rest, "\n")
	return subject
}

// Index joins all subjects, one per line.
func Index(subjects []string) string {
	s := ""
	for _, x := range subjects {
		s += x + "\n"
	}
	return s
}
END
cat > "$d/archive_test.go" <<'END'
package archive

import (
	"fmt"
	"runtime"
	"strings"
	"testing"
)

func heapMB() int {
	runtime.GC()
	var m runtime.MemStats
	runtime.ReadMemStats(&m)
	return int(m.HeapAlloc >> 20)
}

func TestSmall(t *testing.T) {
	var subjects []string
	for i := range 200 {
		mail := fmt.Sprintf("From: lena\nSubject: order %d\n\n", i) + strings.Repeat("x", 1<<20)
		subjects = append(subjects, Subject(mail))
	}
	if mb := heapMB(); mb > 10 {
		t.Errorf("200 subjects need %d MB", mb)
	}
	if subjects[7] != "order 7" {
		t.Errorf("subject %q", subjects[7])
	}
}

func TestIndex(t *testing.T) {
	subjects := make([]string, 1000)
	for i := range subjects {
		subjects[i] = "order"
	}
	if got := Index(subjects); got != strings.Repeat("order\n", 1000) {
		t.Error("wrong index")
	}
	if n := testing.AllocsPerRun(10, func() { Index(subjects) }); n > 20 {
		t.Errorf("%.0f allocations for 1000 subjects", n)
	}
}
END
echo "Broken. Go to $d and run: go test"
