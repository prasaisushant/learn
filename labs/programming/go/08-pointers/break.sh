#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken08"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken08

go 1.26.0
END
cat > "$d/main.go" <<'END'
package main

import "fmt"

type table struct {
	number int
	guests int
}

func seat(t table, guests int) {
	t.guests += guests
}

func find(tables []table, number int) *table {
	for _, t := range tables {
		if t.number == number {
			return &t
		}
	}
	return nil
}

func main() {
	tables := []table{{1, 0}, {2, 0}, {3, 0}}

	seat(tables[0], 2)
	find(tables, 2).guests = 4
	fmt.Println(tables)

	find(tables, 9).guests = 1
	fmt.Println("done")
}
END
echo "Broken. Go to $d and run: go run ."
