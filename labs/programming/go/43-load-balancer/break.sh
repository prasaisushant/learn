#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken43"
rm -rf "$d"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken43

go 1.26.0
END
cat > "$d/balance.go" <<'END'
// Package balance passes requests on to several servers.
package balance

import (
	"errors"
	"sync"
	"time"
)

const (
	maxFails = 3
	ejectFor = 10 * time.Second
)

var ErrNoServer = errors.New("balance: no server left")

// A Server answers requests. Send returns an error if that failed.
type Server struct {
	Name string
	Send func(method string) error

	fails int
	down  bool
}

type Balancer struct {
	mu      sync.Mutex
	servers []*Server
	next    int
}

func New(servers ...*Server) *Balancer { return &Balancer{servers: servers} }

// pick returns the next usable server.
func (b *Balancer) pick(now time.Time) *Server {
	b.mu.Lock()
	defer b.mu.Unlock()
	for range b.servers {
		s := b.servers[b.next%len(b.servers)]
		b.next++
		if !s.down {
			return s
		}
	}
	return b.servers[b.next%len(b.servers)] // all are down: try one all the same
}

func (b *Balancer) report(s *Server, err error, now time.Time) {
	b.mu.Lock()
	defer b.mu.Unlock()
	if err != nil {
		s.fails++
	}
	if s.fails >= maxFails {
		s.down = true
	}
}

// Do sends a request to a server. It asks each server at most once.
// The time is a parameter, so that the tests don't have to wait.
func (b *Balancer) Do(method string, now time.Time) error {
	for {
		s := b.pick(now)
		err := s.Send(method)
		b.report(s, err, now)
		if err == nil {
			return nil
		}
	}
}
END
cat > "$d/balance_test.go" <<'END'
package balance

import (
	"errors"
	"testing"
	"time"
)

var (
	noon    = time.Date(2026, 7, 4, 12, 0, 0, 0, time.UTC)
	errSick = errors.New("sick")
)

type fake struct {
	calls int
	sick  bool
}

func (f *fake) send(string) error {
	f.calls++
	if f.calls > 1000 {
		panic("a server was asked more than 1000 times")
	}
	if f.sick {
		return errSick
	}
	return nil
}

func setup(n int) (*Balancer, []*fake) {
	var servers []*Server
	var fakes []*fake
	for range n {
		f := new(fake)
		fakes = append(fakes, f)
		servers = append(servers, &Server{Send: f.send})
	}
	return New(servers...), fakes
}

func TestGuestNoticesNothing(t *testing.T) {
	b, f := setup(3)
	f[1].sick = true
	for range 30 {
		if err := b.Do("GET", noon); err != nil {
			t.Fatal(err)
		}
	}
	if f[1].calls != maxFails {
		t.Errorf("the sick server was asked %d times, want %d", f[1].calls, maxFails)
	}
}

func TestChargedThreeTimes(t *testing.T) {
	b, f := setup(3)
	f[0].sick, f[1].sick, f[2].sick = true, true, false
	if err := b.Do("POST", noon); !errors.Is(err, errSick) {
		t.Errorf("got %v, want the error", err)
	}
	if n := f[0].calls + f[1].calls + f[2].calls; n != 1 {
		t.Errorf("the order was sent %d times", n)
	}
}

func TestServerComesBack(t *testing.T) {
	b, f := setup(2)
	f[1].sick = true
	for range 10 {
		b.Do("GET", noon)
	}
	f[1].sick = false
	before := f[1].calls
	for range 10 {
		b.Do("GET", noon.Add(time.Minute))
	}
	if f[1].calls == before {
		t.Error("a minute later, the server still gets no work")
	}
}

func TestThreeErrorsInAYear(t *testing.T) {
	b, f := setup(2)
	for month := range 12 {
		now := noon.AddDate(0, month, 0)
		f[1].sick = month%3 == 0
		b.Do("GET", now)
		b.Do("GET", now)
		f[1].sick = false
		before := f[1].calls
		b.Do("GET", now)
		b.Do("GET", now)
		if f[1].calls == before {
			t.Fatalf("ejected in month %d after single errors", month)
		}
	}
}

func TestAllDown(t *testing.T) {
	b, f := setup(3)
	for _, x := range f {
		x.sick = true
	}
	if err := b.Do("GET", noon); err == nil {
		t.Error("no error although all are down")
	}
	if n := f[0].calls + f[1].calls + f[2].calls; n > 3 {
		t.Errorf("one request became %d", n)
	}
}
END
echo "Broken. Go to $d and run: go test"
