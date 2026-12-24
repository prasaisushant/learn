#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken05"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken05

go 1.26.0
END
cat > "$d/main.go" <<'END'
package main

import "fmt"

func main() {
	orders := []int{350, 420, 280, 500, 350}
	tip := 100

	morning := orders[:2]
	afternoon := orders[2:]
	morning = append(morning, tip)

	var all []int
	all = append(all, morning...)
	all = append(all, afternoon...)
	total := 0
	for i := 0; i < len(all)-1; i++ {
		total += all[i]
	}

	fmt.Println("morning:  ", morning)
	fmt.Println("afternoon:", afternoon)
	fmt.Println("total:    ", total)
}
END
echo "Broken. Go to $d and run: go run ."
