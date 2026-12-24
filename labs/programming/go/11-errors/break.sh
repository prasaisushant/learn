#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken11"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken11

go 1.26.0
END
cat > "$d/main.go" <<'END'
package main

import (
	"errors"
	"fmt"
	"os"
)

var ErrSoldOut = errors.New("sold out")

func take(stock map[string]int, name string) error {
	n, ok := stock[name]
	if !ok {
		return fmt.Errorf("take %s: unknown item", name)
	}
	if n == 0 {
		return fmt.Errorf("take %s: %v", name, ErrSoldOut)
	}
	stock[name]--
	return nil
}

func run() error {
	stock := map[string]int{"cake": 1, "tea": 5}
	for _, name := range []string{"cake", "cake", "tee"} {
		err := take(stock, name)
		if err == ErrSoldOut {
			fmt.Println("sorry, no", name, "left")
			continue
		}
		if err != nil {
			fmt.Println("error:", err)
			return nil
		}
		fmt.Println("here is your", name)
	}
	return nil
}

func main() {
	if err := run(); err != nil {
		fmt.Fprintln(os.Stderr, "error:", err)
		os.Exit(1)
	}
}
END
echo "Broken. Go to $d and run: go run ."
