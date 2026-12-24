#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken42"
rm -rf "$d"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken42

go 1.26.0
END
cat > "$d/bakery.go" <<'END'
// Package bakery takes orders from a list and bakes them.
package bakery

import (
	"errors"
	"sync"
	"time"
)

// MaxTries is how often an order may fail before it goes to Dead.
const MaxTries = 3

var ErrStale = errors.New("bakery: the lease is over")

type Order struct {
	ID  string
	Try int
}

type entry struct {
	Order
	visible time.Time
}

// A List lends orders for some time. All methods take the time as a
// parameter, so that the tests don't have to wait.
type List struct {
	Lease time.Duration

	mu     sync.Mutex
	orders []*entry
	dead   []Order
}

func (l *List) Add(id string) {
	l.mu.Lock()
	defer l.mu.Unlock()
	l.orders = append(l.orders, &entry{Order: Order{ID: id}})
}

// Take lends the first visible order.
func (l *List) Take(now time.Time) (Order, bool) {
	l.mu.Lock()
	defer l.mu.Unlock()
	for _, e := range l.orders {
		if e.visible.After(now) {
			continue
		}
		e.Try++
		e.visible = now.Add(l.Lease)
		return e.Order, true
	}
	return Order{}, false
}

// Ack crosses the order out.
func (l *List) Ack(o Order) error {
	l.mu.Lock()
	defer l.mu.Unlock()
	for i, e := range l.orders {
		if e.ID == o.ID {
			l.orders = append(l.orders[:i], l.orders[i+1:]...)
			return nil
		}
	}
	return ErrStale
}

// Nack makes the order visible again at once.
func (l *List) Nack(o Order) {
	l.mu.Lock()
	defer l.mu.Unlock()
	for _, e := range l.orders {
		if e.ID == o.ID && e.Try == o.Try {
			e.visible = time.Time{}
		}
	}
}

// Dead returns the orders that failed too often.
func (l *List) Dead() []Order {
	l.mu.Lock()
	defer l.mu.Unlock()
	return append([]Order(nil), l.dead...)
}

func (l *List) Len() int {
	l.mu.Lock()
	defer l.mu.Unlock()
	return len(l.orders)
}

// Work takes one order and bakes it. It returns false if there is none.
func Work(l *List, now time.Time, bake func(id string) error) bool {
	o, ok := l.Take(now)
	if !ok {
		return false
	}
	l.Ack(o)
	if err := bake(o.ID); err != nil {
		l.Nack(o)
	}
	return true
}

// A Kitchen counts its cakes. The same order may arrive twice.
type Kitchen struct {
	mu    sync.Mutex
	cakes map[string]int
}

func (k *Kitchen) Bake(id string) error {
	k.mu.Lock()
	defer k.mu.Unlock()
	if k.cakes == nil {
		k.cakes = map[string]int{}
	}
	k.cakes[id]++
	return nil
}

func (k *Kitchen) Cakes(id string) int {
	k.mu.Lock()
	defer k.mu.Unlock()
	return k.cakes[id]
}
END
cat > "$d/bakery_test.go" <<'END'
package bakery

import (
	"errors"
	"testing"
	"time"
)

var noon = time.Date(2026, 7, 4, 12, 0, 0, 0, time.UTC)

func TestNothingGetsLost(t *testing.T) {
	l := &List{Lease: time.Minute}
	l.Add("birthday cake")
	calls := 0
	bake := func(string) error {
		calls++
		if calls == 1 {
			return errors.New("the oven is cold")
		}
		return nil
	}
	for range 5 {
		Work(l, noon, bake)
	}
	if calls != 2 || l.Len() != 0 {
		t.Errorf("baked %d times, want 2; %d orders left, want 0", calls, l.Len())
	}
}

func TestLateBaker(t *testing.T) {
	l := &List{Lease: time.Minute}
	l.Add("cake")
	jon, _ := l.Take(noon)
	other, ok := l.Take(noon.Add(2 * time.Minute))
	if !ok || other.Try != 2 {
		t.Fatalf("got %+v, %v", other, ok)
	}
	if err := l.Ack(jon); !errors.Is(err, ErrStale) {
		t.Errorf("the late baker crosses out foreign work: %v, want ErrStale", err)
	}
	if err := l.Ack(other); err != nil {
		t.Error(err)
	}
}

func TestStrangeName(t *testing.T) {
	l := &List{Lease: time.Minute}
	l.Add("';DROP CAKE")
	l.Add("latte")
	var baked []string
	for range 10 {
		Work(l, noon, func(id string) error {
			if id == "';DROP CAKE" {
				return errors.New("what is that?")
			}
			baked = append(baked, id)
			return nil
		})
	}
	if len(baked) != 1 || len(l.Dead()) != 1 || l.Len() != 0 {
		t.Errorf("baked %q, dead %v, %d left; want one latte, one dead, none left", baked, l.Dead(), l.Len())
	}
}

func TestSameOrderTwice(t *testing.T) {
	k := new(Kitchen)
	for range 2 {
		if err := k.Bake("17"); err != nil {
			t.Error("a repetition is no error:", err)
		}
	}
	if n := k.Cakes("17"); n != 1 {
		t.Errorf("%d cakes for one order", n)
	}
}
END
echo "Broken. Go to $d and run: go test"
