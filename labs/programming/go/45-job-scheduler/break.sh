#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken45"
rm -rf "$d"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken45

go 1.26.0
END
cat > "$d/plan.go" <<'END'
// Package plan lends nightly runs to machines.
// All methods take the time as a parameter, so the tests don't have to wait.
package plan

import (
	"errors"
	"sync"
	"time"
)

var ErrLost = errors.New("plan: somebody else has this run now")

// Due returns the runs that must be done now. last is the newest run already
// planned. Decision by Mira: if several were missed, only the newest counts.
func Due(last, now time.Time, every time.Duration) []time.Time {
	var due []time.Time
	for t := last.Add(every); !t.After(now); t = t.Add(every) {
		due = append(due, t)
	}
	return due
}

// A Lease says who has the run. Token grows with every new owner.
type Lease struct {
	Owner string
	Token int
}

// A Board lends one run and keeps its report.
type Board struct {
	mu     sync.Mutex
	lease  Lease
	until  time.Time
	done   bool
	report string
}

// Claim lends the run to who. ok is false if somebody has it, or if it's done.
func (b *Board) Claim(who string, now time.Time, d time.Duration) (l Lease, ok bool) {
	b.mu.Lock()
	defer b.mu.Unlock()
	if b.done || b.lease.Owner != "" {
		return Lease{}, false
	}
	b.lease.Owner = who
	b.until = now.Add(d)
	return b.lease, true
}

// Save stores the report and closes the run.
func (b *Board) Save(l Lease, report string) error {
	b.mu.Lock()
	defer b.mu.Unlock()
	b.report = report
	b.done = true
	return nil
}

func (b *Board) Report() string {
	b.mu.Lock()
	defer b.mu.Unlock()
	return b.report
}
END
cat > "$d/plan_test.go" <<'END'
package plan

import (
	"errors"
	"testing"
	"time"
)

var (
	night = time.Date(2026, 7, 4, 3, 0, 0, 0, time.UTC)
	day   = 24 * time.Hour
)

func TestOnlyOne(t *testing.T) {
	b := new(Board)
	l, ok := b.Claim("a", night, time.Minute)
	if !ok {
		t.Fatal("nobody gets the run")
	}
	if _, ok := b.Claim("b", night.Add(time.Second), time.Minute); ok {
		t.Error("two have the run")
	}
	if err := b.Save(l, "87 cakes"); err != nil {
		t.Error(err)
	}
	if _, ok := b.Claim("b", night.Add(time.Hour), time.Minute); ok {
		t.Error("a finished run is lent again")
	}
}

func TestDeadMachine(t *testing.T) {
	b := new(Board)
	first, _ := b.Claim("a", night, time.Minute)
	second, ok := b.Claim("b", night.Add(2*time.Minute), time.Minute)
	if !ok {
		t.Fatal("the lease is over, but nobody else gets the run")
	}
	if second.Token <= first.Token {
		t.Errorf("token %d after token %d", second.Token, first.Token)
	}
}

func TestSleeper(t *testing.T) {
	b := new(Board)
	sleeper, _ := b.Claim("a", night, time.Minute)
	other, _ := b.Claim("b", night.Add(2*time.Minute), time.Minute)
	if err := b.Save(other, "good"); err != nil {
		t.Error(err)
	}
	if err := b.Save(sleeper, "old"); !errors.Is(err, ErrLost) {
		t.Errorf("the sleeper gets %v, want ErrLost", err)
	}
	if got := b.Report(); got != "good" {
		t.Errorf("report: %q", got)
	}
}

func TestHolidays(t *testing.T) {
	due := Due(night, night.Add(7*day+5*time.Hour), day)
	if len(due) != 1 || !due[0].Equal(night.Add(7*day)) {
		t.Errorf("%d runs after the holidays, want only the newest: %v", len(due), due)
	}
	if due := Due(night, night.Add(5*time.Hour), day); len(due) != 0 {
		t.Errorf("nothing is due, got %v", due)
	}
}
END
echo "Broken. Go to $d and run: go test"
