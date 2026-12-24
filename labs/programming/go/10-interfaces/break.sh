#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken10"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken10

go 1.26.0
END
cat > "$d/main.go" <<'END'
package main

import (
	"errors"
	"fmt"
)

type Notifier interface {
	Notify(text string) error
}

type Mail struct{ to string }

func (m *Mail) Notify(text string) error {
	if m.to == "" {
		return errors.New("mail: no address")
	}
	fmt.Println("mail to", m.to+":", text)
	return nil
}

// newMail returns nil if mail is switched off.
func newMail(on bool) *Mail {
	if !on {
		return nil
	}
	return &Mail{to: "mira@example.com"}
}

func alarm(n Notifier, text string) {
	if n == nil {
		fmt.Println("no notifier:", text)
		return
	}
	if err := n.Notify(text); err != nil {
		fmt.Println("failed:", err)
	}
}

func main() {
	alarm(newMail(true), "the harbour branch is down")
	alarm(newMail(false), "the market branch is down")
}
END
echo "Broken. Go to $d and run: go run ."
