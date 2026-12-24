#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken15"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken15

go 1.26.0
END
cat > "$d/main.go" <<'END'
package main

import (
	"fmt"
	"io/fs"
	"os"
	"path/filepath"
)

const root = "/tmp/broken15"

func main() {
	var total int64
	dirs := map[string]int64{}

	err := filepath.WalkDir(root, func(path string, d fs.DirEntry, err error) error {
		if err != nil {
			fmt.Fprintln(os.Stderr, err)
			return nil
		}
		if d.IsDir() {
			return nil
		}
		info, err := d.Info()
		if err != nil {
			return nil
		}
		total += info.Size()
		dirs[filepath.Dir(path)] += info.Size()
		return nil
	})
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}

	fmt.Println("total", total>>20, "MB")
	fmt.Println("a", dirs[root+"/a"]>>20, "MB")
}
END
rm -rf /tmp/broken15
mkdir -p /tmp/broken15/a/deep
head -c 3145728 /dev/zero > /tmp/broken15/a/one
head -c 5242880 /dev/zero > /tmp/broken15/a/deep/two
head -c 2097152 /dev/zero > /tmp/broken15/three
ln /tmp/broken15/a/one /tmp/broken15/link
truncate -s 28M /tmp/broken15/holes
echo "Broken. Go to $d and run: go run ."
