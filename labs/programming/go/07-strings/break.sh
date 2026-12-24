#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken07"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken07

go 1.26.0
END
cat > "$d/main.go" <<'END'
package main

import (
	"fmt"
	"strings"
)

const room = 8

func badge(name string) string {
	short := name
	if len(name) != 4 {
		short = name[:room]
	}
	return "[" + short + strings.Repeat(" ", room-len(short)) + "]"
}

func main() {
	for _, name := range []string{"Anna Þórdís", "Zoë", "Tom"} {
		fmt.Println(badge(name))
	}
}
END
echo "Broken. Go to $d and run: go run ."
