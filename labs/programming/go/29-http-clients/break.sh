#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken29"
rm -rf "$d"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken29

go 1.26.0
END
cat > "$d/main.go" <<'END'
package main

import (
	"encoding/json"
	"fmt"
	"net/http"
)

func price(address string) (int, error) {
	resp, err := http.Get(address)
	if err != nil {
		return 0, err
	}
	var answer struct{ Cents int }
	if err := json.NewDecoder(resp.Body).Decode(&answer); err != nil {
		return 0, err
	}
	return answer.Cents, nil
}

func main() {
	address := startSuppliers()
	for _, thing := range []string{"latte", "tea", "cake", "mocha"} {
		cents, err := price(address + "/" + thing)
		if err != nil {
			fmt.Printf("%s: no answer in time\n", thing)
			continue
		}
		fmt.Printf("%s: %d\n", thing, cents)
	}
}
END
cat > "$d/suppliers.go" <<'END'
package main

import (
	"fmt"
	"net/http"
	"net/http/httptest"
)

// startSuppliers plays the four suppliers. Leave it as it is.
func startSuppliers() (address string) {
	mux := http.NewServeMux()
	mux.HandleFunc("/latte", func(w http.ResponseWriter, r *http.Request) { fmt.Fprint(w, `{"cents":450}`) })
	mux.HandleFunc("/cake", func(w http.ResponseWriter, r *http.Request) { fmt.Fprint(w, `{"cents":520}`) })
	mux.HandleFunc("/tea", func(w http.ResponseWriter, r *http.Request) {
		w.WriteHeader(http.StatusInternalServerError)
		fmt.Fprint(w, `{"error":"the kettle is broken"}`)
	})
	mux.HandleFunc("/mocha", func(w http.ResponseWriter, r *http.Request) {
		<-r.Context().Done() // says nothing until you hang up
	})
	return httptest.NewServer(mux).URL
}
END
echo "Broken. Go to $d and run: go run ."
