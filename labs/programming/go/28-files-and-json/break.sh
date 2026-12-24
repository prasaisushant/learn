#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken28"
rm -rf "$d"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken28

go 1.26.0
END
cat > "$d/main.go" <<'END'
package main

import (
	"bufio"
	"encoding/json"
	"fmt"
	"os"
)

type Item struct {
	Name  string `json:"name"`
	Cents int    `json:"cents"`
}

func load(name string) ([]Item, error) {
	f, err := os.Open(name)
	if err != nil {
		return nil, err
	}
	defer f.Close()
	var items []Item
	d := json.NewDecoder(f)
	if err := d.Decode(&items); err != nil {
		return nil, fmt.Errorf("%s: %w", name, err)
	}
	return items, nil
}

func save(name string, items []Item) error {
	f, err := os.Create(name)
	if err != nil {
		return err
	}
	w := bufio.NewWriterSize(f, 64)
	for _, it := range items {
		b, err := json.Marshal(it)
		if err != nil {
			return err
		}
		fmt.Fprintf(w, "%s\n", b)
	}
	return f.Close()
}

func main() {
	items, err := load("menu.json")
	if err != nil {
		fmt.Fprintln(os.Stderr, "raise:", err)
		os.Exit(1)
	}
	sum := 0
	for i := range items {
		items[i].Cents += 10
		sum += items[i].Cents
	}
	if err := save("new.json", items); err != nil {
		fmt.Fprintln(os.Stderr, "raise:", err)
		os.Exit(1)
	}
	fmt.Println(len(items), "items,", sum, "cents")
}
END
cat > "$d/menu.json" <<'END'
[
  {"name": "latte", "cents": 450},
  {"name": "tea", "cent": 300},
  {"name": "cake", "cents": 520},
  {"name": "mocha", "cents": 350}
]
END
echo "Broken. Go to $d and run: go run ."
