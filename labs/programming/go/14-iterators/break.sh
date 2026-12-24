#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken14"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken14

go 1.26.0
END
cat > "$d/main.go" <<'END'
package main

import (
	"bufio"
	"fmt"
	"io"
	"iter"
	"strings"
)

const log = "INFO open\nERROR oven\nINFO sale\nERROR milk\nINFO sale\nERROR door\n"

// file plays a file that wants to be closed.
type file struct{ io.Reader }

func (file) Close() error { fmt.Println("closed"); return nil }

func open() file { return file{strings.NewReader(log)} }

func lines() iter.Seq[string] {
	return func(yield func(string) bool) {
		f := open()
		sc := bufio.NewScanner(f)
		for sc.Scan() {
			if !yield(sc.Text()) {
				return
			}
		}
		f.Close()
	}
}

func errorsOnly(seq iter.Seq[string]) iter.Seq[string] {
	return func(yield func(string) bool) {
		for l := range seq {
			if strings.HasPrefix(l, "ERROR") {
				yield(l)
			}
		}
	}
}

func main() {
	n := 0
	for l := range errorsOnly(lines()) {
		fmt.Println(l)
		if n++; n == 2 {
			break
		}
	}
	fmt.Println("done")
}
END
echo "Broken. Go to $d and run: go run ."
