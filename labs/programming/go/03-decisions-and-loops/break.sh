#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken03"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken03

go 1.26.0
END
cat > "$d/main.go" <<'END'
package main

import (
	"fmt"
	"os"
	"strconv"
)

// Finds the first free table. In this test, the tables 3 and 6 are free.
func main() {
	if len(os.Args) != 2 {
		fmt.Fprintln(os.Stderr, "usage: broken03 TABLES")
		os.Exit(2)
	}
	tables, err := strconv.Atoi(os.Args[1])
	if err != nil {
		fmt.Fprintln(os.Stderr, "not a number:", os.Args[1])
		os.Exit(1)
	}

	table := -1
	for t := 0; t != tables; t += 3 {
		if t > 1000000 {
			t = 0 // start again from the first table
		}
		switch t {
		case 3, 6:
			table := t
			_ = table
			break
		}
	}

	if table == -1 {
		fmt.Println("nothing is free")
		return
	}
	fmt.Println("free table:", table)
}
END
echo "Broken. Go to $d and run: go run . 9     then: go run . 10"
