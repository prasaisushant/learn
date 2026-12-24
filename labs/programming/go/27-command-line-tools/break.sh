#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken27"
rm -rf "$d"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken27

go 1.26.0
END
cat > "$d/main.go" <<'END'
package main

import (
	"flag"
	"fmt"
)

func main() {
	currency := flag.String("currency", "EUR", "currency behind the price")
	flag.Parse()

	fmt.Println("reading...")
	prices := map[string]int{"latte": 450, "tea": 300, "cake": 0}
	for _, name := range []string{"latte", "tea", "cake"} {
		cents := prices[name]
		if cents == 0 {
			fmt.Println("error: no price for", name)
			return
		}
		fmt.Printf("%s;%d.%02d;%s\n", name, cents/100, cents%100, *currency)
	}
}
END
cat > "$d/nightly.sh" <<'END'
#!/usr/bin/env bash
# Runs every night: makes the price list and publishes it.
cd "$(dirname "$0")" || exit 1
go build -o prices . || exit 1
if ./prices all -currency ISK > prices.csv; then
  echo "published"
else
  echo "not published"
fi
END
echo "Broken. Go to $d and run: bash nightly.sh"
