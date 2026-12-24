#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken01"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken01

go 1.26.0
END
cat > "$d/main.go" <<'END'
package main

import (
	"fmt"
	"os"
)

func main() {
	fmt.Println("Welcome to the Blue Cup)
	fmt.Printline("Seats:", "20+4")
}
END
echo "Broken. Go to $d and make 'go run .' work."
