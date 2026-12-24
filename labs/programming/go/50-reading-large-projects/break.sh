#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken50"
rm -rf "$d"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken50

go 1.26.0
END
cat > "$d/README.md" <<'END'
# courier

Tells the branches about orders. Left behind by somebody who no longer works here.

- After a failure, it waits 1 minute, then 2, then 4, and so on, **at most 10 minutes**.
- It gives up after **6 tries**.
- An order that has been sent is not sent a second time.

`go run ./cmd/courier` runs a morning in which the airport can't be reached until 08:20.
END
mkdir -p "$d/cmd/courier"
cat > "$d/cmd/courier/main.go" <<'END'
// Command courier runs one morning.
package main

import (
	"os"

	"example.com/broken50/internal/app"
)

func main() {
	app.Morning(os.Stdout)
}
END
cat > "$d/go.mod" <<'END'
module example.com/broken50

go 1.26.0
END
mkdir -p "$d/internal/app"
cat > "$d/internal/app/app.go" <<'END'
// Package app puts all parts together.
package app

import (
	"fmt"
	"io"
	"time"

	"example.com/broken50/internal/branch"
	"example.com/broken50/internal/pause"
	"example.com/broken50/internal/seen"
	"example.com/broken50/internal/send"
)

// Order is one order for a branch.
type Order struct{ Number, Branch, Text string }

var orders = []Order{
	{"1001", "harbour", "2 cakes"},
	{"1001", "harbour", "2 cakes"}, // comes twice, on purpose
	{"10012", "harbour", "1 tea"},
	{"1002", "airport", "4 coffees"},
}

// Morning sends all orders and writes what happens to w.
func Morning(w io.Writer) {
	start := time.Date(2026, 5, 4, 8, 0, 0, 0, time.UTC)
	done := seen.New()
	for _, o := range orders {
		s := branch.For(o.Branch)
		var link send.Sender = send.Closed{Until: start.Add(s.ClosedFor)}
		link = send.Logged{Next: link, W: w}
		if done.Has(o.Number) {
			fmt.Fprintf(w, "order %s: already sent, skipped\n", o.Number)
			continue
		}
		if deliver(w, link, s, start, o) {
			done.Add(o.Number)
		}
	}
}

func deliver(w io.Writer, link send.Sender, s branch.Settings, now time.Time, o Order) bool {
	p := pause.New(time.Minute, 10*time.Minute)
	p.Next = s.Next
	for try := 1; ; try++ {
		err := link.Send(now, o.Number+" "+o.Text)
		if err == nil {
			return true
		}
		if try >= s.Tries {
			fmt.Fprintf(w, "order %s: gave up after %d tries\n", o.Number, try)
			return false
		}
		d := p.After(try)
		fmt.Fprintf(w, "order %s: %v, next try in %v\n", o.Number, err, d)
		now = now.Add(d)
	}
}
END
mkdir -p "$d/internal/app"
cat > "$d/internal/app/app_test.go" <<'END'
package app

import (
	"strings"
	"testing"
)

const want = `08:00 sent: 1001 2 cakes
order 1001: already sent, skipped
08:00 sent: 10012 1 tea
order 1002: nobody answers, next try in 1m0s
order 1002: nobody answers, next try in 2m0s
order 1002: nobody answers, next try in 4m0s
order 1002: nobody answers, next try in 8m0s
order 1002: nobody answers, next try in 10m0s
08:25 sent: 1002 4 coffees
`

func TestMorning(t *testing.T) {
	var b strings.Builder
	Morning(&b)
	if b.String() != want {
		t.Errorf("got:\n%s\nwant:\n%s", b.String(), want)
	}
}
END
mkdir -p "$d/internal/branch"
cat > "$d/internal/branch/airport.go" <<'END'
package branch

import "time"

func init() {
	Register("airport", func(s *Settings) {
		s.ClosedFor = 20 * time.Minute
		// Only for the test on Friday, remove afterwards!
		s.Next = func(int) time.Duration { return 45 * time.Second }
	})
}
END
mkdir -p "$d/internal/branch"
cat > "$d/internal/branch/branch.go" <<'END'
// Package branch knows the settings of each branch.
package branch

import "time"

// Settings of a branch.
type Settings struct {
	Tries     int                         // give up after so many
	ClosedFor time.Duration               // can't be reached for so long
	Next      func(try int) time.Duration // own pauses, nil for the usual ones
}

var defaults = Settings{Tries: 6}

var special = map[string]func(*Settings){}

// Register lets a branch change its settings.
func Register(name string, change func(*Settings)) { special[name] = change }

// For returns the settings of a branch.
func For(name string) Settings {
	s := defaults
	if change, ok := special[name]; ok {
		change(&s)
	}
	return s
}
END
mkdir -p "$d/internal/pause"
cat > "$d/internal/pause/pause.go" <<'END'
// Package pause says how long to wait after a failure.
package pause

import "time"

// Pause doubles from First up to Max.
type Pause struct {
	First, Max time.Duration
	// Next replaces the calculation, if it is set.
	Next func(try int) time.Duration
}

// New returns a pause that begins with first and is never longer than max.
func New(first, max time.Duration) *Pause {
	return &Pause{First: first, Max: max}
}

// After returns the pause after the given try, the first try is 1.
func (p *Pause) After(try int) time.Duration {
	if p.Next != nil {
		return p.Next(try)
	}
	d := p.First << (try - 1)
	return max(d, p.Max)
}
END
mkdir -p "$d/internal/seen"
cat > "$d/internal/seen/seen.go" <<'END'
// Package seen remembers numbers.
package seen

type shelf map[string]bool

// Seen keeps the numbers on small shelves, so that each map stays small.
type Seen struct{ shelves map[string]shelf }

func New() *Seen { return &Seen{map[string]shelf{}} }

func split(number string) (shelfName, rest string) {
	if len(number) < 4 {
		return "", number
	}
	return number[:2], number[2:4]
}

// Add remembers a number.
func (s *Seen) Add(number string) {
	name, rest := split(number)
	if s.shelves[name] == nil {
		s.shelves[name] = shelf{}
	}
	s.shelves[name][rest] = true
}

// Has reports whether the number was added.
func (s *Seen) Has(number string) bool {
	name, rest := split(number)
	return s.shelves[name][rest]
}
END
mkdir -p "$d/internal/send"
cat > "$d/internal/send/send.go" <<'END'
// Package send brings a text to a branch.
package send

import (
	"errors"
	"fmt"
	"io"
	"time"
)

// Sender sends a text at the given time.
type Sender interface {
	Send(at time.Time, text string) error
}

// Closed can't be reached before Until.
type Closed struct{ Until time.Time }

func (c Closed) Send(at time.Time, _ string) error {
	if at.Before(c.Until) {
		return errors.New("nobody answers")
	}
	return nil
}

// Logged writes down what was sent.
type Logged struct {
	Next Sender
	W    io.Writer
}

func (l Logged) Send(at time.Time, text string) error {
	err := l.Next.Send(at, text)
	if err == nil {
		fmt.Fprintf(l.W, "%s sent: %s\n", at.Format("15:04"), text)
	}
	return err
}
END
echo "Broken. Go to $d and run: go run ./cmd/courier"
