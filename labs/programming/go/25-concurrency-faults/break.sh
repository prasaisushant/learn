#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken25"
rm -rf "$d"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken25

go 1.26.0
END
cat > "$d/board.go" <<'END'
// Package board shows news on many screens.
package board

import (
	"sync"
	"time"
)

type Board struct {
	news chan string

	mu   sync.Mutex
	last string
}

func NewBoard() *Board {
	b := &Board{news: make(chan string)}
	go func() {
		for n := range b.news {
			b.mu.Lock()
			b.last = n
			b.mu.Unlock()
		}
	}()
	return b
}

func (b *Board) Publish(n string) { b.news <- n }

func (b *Board) Last() string {
	b.mu.Lock()
	defer b.mu.Unlock()
	return b.last
}

// Close stops the board. Nobody may call Publish after it.
func (b *Board) Close() {}

// Ask asks a screen for its state and waits at most a second.
func Ask(screen func() string) string {
	answer := make(chan string)
	go func() { answer <- screen() }()
	select {
	case a := <-answer:
		return a
	case <-time.After(time.Second):
		return "no answer"
	}
}
END
cat > "$d/board_test.go" <<'END'
package board

import (
	"testing"
	"testing/synctest"
	"time"
)

func TestClose(t *testing.T) {
	synctest.Test(t, func(t *testing.T) {
		b := NewBoard()
		b.Publish("cake is ready")
		synctest.Wait()
		if got := b.Last(); got != "cake is ready" {
			t.Errorf("Last = %q", got)
		}
		b.Close()
	})
}

func TestSlowScreen(t *testing.T) {
	synctest.Test(t, func(t *testing.T) {
		got := Ask(func() string {
			time.Sleep(5 * time.Second)
			return "ok"
		})
		if got != "no answer" {
			t.Errorf("Ask = %q", got)
		}
		time.Sleep(time.Minute) // time enough for everybody to go home
	})
}
END
echo "Broken. Go to $d and run: go test"
