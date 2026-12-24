#!/usr/bin/env bash
# Makes the interview tasks in ~/code/tasks. It never overwrites your work.
set -euo pipefail
d="$HOME/code/tasks"
if [ -e "$d" ]; then
  echo "$d is there already. To begin again, run teardown.sh first (your solutions will be gone)."
  exit 1
fi
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/tasks

go 1.26.0
END
mkdir -p "$d/t01"
cat > "$d/t01/task.go" <<'END'
package t01

import "io"

type Count struct {
	Address string
	N       int
}

// Top returns the n addresses with the most lines in the log, the largest first.
// With the same number, the address decides, in the order of the alphabet.
// The address is the first word of a line. Empty lines don't count.
func Top(r io.Reader, n int) ([]Count, error) {
	return nil, nil
}
END
cat > "$d/t01/check_test.go" <<'END'
package t01

import (
	"errors"
	"io"
	"slices"
	"strings"
	"testing"
	"testing/iotest"
)

func TestTop(t *testing.T) {
	log := "10.0.0.2 GET /\n10.0.0.9 GET /tea\n\n10.0.0.2 GET /cake\n10.0.0.1 GET /\n"
	got, err := Top(strings.NewReader(log), 2)
	if want := []Count{{"10.0.0.2", 2}, {"10.0.0.1", 1}}; err != nil || !slices.Equal(got, want) {
		t.Errorf("got %v, %v, want %v", got, err, want)
	}
	if got, err := Top(strings.NewReader("a x\n"), 5); err != nil || len(got) != 1 {
		t.Errorf("fewer addresses than asked for: got %v, %v", got, err)
	}
	broken := io.MultiReader(strings.NewReader("a x\n"), iotest.ErrReader(errors.New("disk gone")))
	if _, err := Top(broken, 1); err == nil {
		t.Error("the reading broke off, but there was no error")
	}
}
END
mkdir -p "$d/t02"
cat > "$d/t02/task.go" <<'END'
package t02

// Shift is a time in which somebody is in the shop, in hours. To is not included.
type Shift struct{ From, To int }

// Merge returns the times in which at least one person is there, sorted,
// and as few as possible: 8-12 and 12-15 become 8-15.
// It doesn't change shifts.
func Merge(shifts []Shift) []Shift {
	return nil
}
END
cat > "$d/t02/check_test.go" <<'END'
package t02

import (
	"slices"
	"testing"
)

func TestMerge(t *testing.T) {
	for _, c := range []struct {
		name     string
		in, want []Shift
	}{
		{"nobody", nil, nil},
		{"one", []Shift{{8, 12}}, []Shift{{8, 12}}},
		{"they touch", []Shift{{8, 12}, {12, 15}}, []Shift{{8, 15}}},
		{"wrong order", []Shift{{14, 18}, {8, 10}, {9, 12}}, []Shift{{8, 12}, {14, 18}}},
		{"one inside the other", []Shift{{8, 20}, {9, 10}, {11, 12}}, []Shift{{8, 20}}},
	} {
		in := slices.Clone(c.in)
		if got := Merge(in); !slices.Equal(got, c.want) {
			t.Errorf("%s: got %v, want %v", c.name, got, c.want)
		}
		if !slices.Equal(in, c.in) {
			t.Errorf("%s: the input was changed to %v", c.name, in)
		}
	}
}
END
mkdir -p "$d/t03"
cat > "$d/t03/task.go" <<'END'
package t03

import (
	"errors"
	"fmt"
	"strconv"
)

type Stock struct {
	items map[string]int
}

// Add adds pieces, written as text, for example "12".
func (s *Stock) Add(name, pieces string) error {
	var n int
	var err error
	if pieces != "" {
		n, err := strconv.Atoi(pieces)
		if err != nil {
			return fmt.Errorf("pieces of %s: %v", name, err)
		}
		if n < 0 {
			return fmt.Errorf("pieces of %s: %d is negative", name, n)
		}
	}
	s.items[name] += n
	return err
}

// Split returns the first n names, and all names with "coffee" added at the end.
func Split(names []string, n int) (first, all []string) {
	first = names[:n]
	first = append(first, "...")
	return first, append(names, "coffee")
}

// IsNumberError reports whether err comes from a wrong number.
func IsNumberError(err error) bool {
	return errors.Is(err, strconv.ErrSyntax)
}
END
cat > "$d/t03/check_test.go" <<'END'
package t03

import (
	"slices"
	"testing"
)

func TestAdd(t *testing.T) {
	defer func() {
		if p := recover(); p != nil {
			t.Error("panic:", p)
		}
	}()
	var s Stock // the zero value should be usable
	if err := s.Add("cake", "12"); err != nil || s.items["cake"] != 12 {
		t.Errorf("12 cakes added, there are %d (%v)", s.items["cake"], err)
	}
}

func TestError(t *testing.T) {
	if err := new(Stock).Add("cake", "twelve"); !IsNumberError(err) {
		t.Errorf("%q isn't recognised as a wrong number", err)
	}
}

func TestSplit(t *testing.T) {
	names := make([]string, 3, 10)
	copy(names, []string{"tea", "cake", "milk"})
	first, all := Split(names, 1)
	if !slices.Equal(first, []string{"tea", "..."}) || !slices.Equal(all, []string{"tea", "cake", "milk", "coffee"}) {
		t.Errorf("got %q and %q", first, all)
	}
	if names[1] != "cake" {
		t.Errorf("the slice of the caller has changed: %q", names)
	}
}
END
mkdir -p "$d/t04"
cat > "$d/t04/task.go" <<'END'
package t04

import "context"

// FetchAll calls fetch for each name, at most limit at the same time.
// The results have the order of names.
// At the first error, it stops the others through the context, waits for them, and returns the error.
func FetchAll(ctx context.Context, names []string, limit int,
	fetch func(ctx context.Context, name string) (int, error)) ([]int, error) {
	return nil, nil
}
END
cat > "$d/t04/check_test.go" <<'END'
package t04

import (
	"context"
	"errors"
	"slices"
	"sync/atomic"
	"testing"
	"testing/synctest"
	"time"
)

func TestOrderAndLimit(t *testing.T) {
	synctest.Test(t, func(t *testing.T) {
		var now, most atomic.Int32
		start := time.Now()
		got, err := FetchAll(t.Context(), []string{"a", "bbb", "cc", "dddd"}, 2, func(_ context.Context, name string) (int, error) {
			most.Store(max(most.Load(), now.Add(1)))
			defer now.Add(-1)
			time.Sleep(time.Second)
			return len(name), nil
		})
		if err != nil || !slices.Equal(got, []int{1, 3, 2, 4}) {
			t.Errorf("got %v, %v", got, err)
		}
		if most.Load() != 2 || time.Since(start) != 2*time.Second {
			t.Errorf("%d at the same time, %v in total, want 2 and 2s", most.Load(), time.Since(start))
		}
	})
}

func TestFirstError(t *testing.T) {
	synctest.Test(t, func(t *testing.T) {
		closed := errors.New("closed")
		var running atomic.Int32
		start := time.Now()
		_, err := FetchAll(t.Context(), []string{"slow", "bad", "never", "never"}, 2, func(ctx context.Context, name string) (int, error) {
			running.Add(1)
			defer running.Add(-1)
			if name == "bad" {
				time.Sleep(time.Second)
				return 0, closed
			}
			select {
			case <-time.After(time.Hour):
				return 1, nil
			case <-ctx.Done():
				return 0, ctx.Err()
			}
		})
		if !errors.Is(err, closed) {
			t.Errorf("got %v, want the first error", err)
		}
		if time.Since(start) != time.Second || running.Load() != 0 {
			t.Errorf("after %v, %d are still running", time.Since(start), running.Load())
		}
	})
}
END
mkdir -p "$d/t05"
cat > "$d/t05/task.go" <<'END'
package t05

// Cache keeps the last used values, at most size of them. Get and Put take the same time
// for 10 and for 10 million entries. It is used by one goroutine only.
type Cache[K comparable, V any] struct {
}

func New[K comparable, V any](size int) *Cache[K, V] { return &Cache[K, V]{} }

// Get returns the value. The entry now counts as just used.
func (c *Cache[K, V]) Get(key K) (V, bool) {
	var zero V
	return zero, false
}

// Put stores a value. If there's no room, the entry that hasn't been used for the longest time goes.
func (c *Cache[K, V]) Put(key K, value V) {}
END
cat > "$d/t05/check_test.go" <<'END'
package t05

import (
	"testing"
	"time"
)

func TestCache(t *testing.T) {
	c := New[string, int](2)
	c.Put("tea", 1)
	c.Put("cake", 2)
	if v, ok := c.Get("tea"); !ok || v != 1 {
		t.Fatalf("tea: got %d, %t", v, ok)
	}
	c.Put("milk", 3) // cake hasn't been used for the longest time
	if _, ok := c.Get("cake"); ok {
		t.Error("cake is still there")
	}
	c.Put("tea", 10) // no new entry, nothing goes
	if v, _ := c.Get("tea"); v != 10 {
		t.Errorf("tea is %d after the change, want 10", v)
	}
	if _, ok := c.Get("milk"); !ok {
		t.Error("milk is gone, although only tea was changed")
	}
}

func TestLarge(t *testing.T) {
	c := New[int, int](50_000)
	start := time.Now()
	for i := range 500_000 {
		c.Put(i, i)
		c.Get(i - 25_000)
	}
	if d := time.Since(start); d > 5*time.Second {
		t.Errorf("a million steps took %v: does something walk through all entries?", d)
	}
	if _, ok := c.Get(499_999); !ok {
		t.Error("the newest entry is missing")
	}
}
END
mkdir -p "$d/t06"
cat > "$d/t06/task.go" <<'END'
package t06

import (
	"context"
	"errors"
	"time"
)

// Prices asks a slow supplier and remembers the answers.
type Prices struct {
	Ask   func(name string) int // takes seconds, and can't be cancelled
	known map[string]int
}

func NewPrices(ask func(string) int) *Prices {
	return &Prices{Ask: ask, known: map[string]int{}}
}

// Get returns a price, or an error after one second.
// An answer that comes later is still remembered. Get is called by many goroutines at once.
func (p *Prices) Get(ctx context.Context, name string) (int, error) {
	if v, ok := p.known[name]; ok {
		return v, nil
	}
	ctx, _ = context.WithTimeout(ctx, time.Second)
	answer := make(chan int)
	go func() {
		v := p.Ask(name)
		answer <- v
		p.known[name] = v
	}()
	select {
	case v := <-answer:
		return v, nil
	case <-ctx.Done():
		return 0, errors.New("too slow")
	}
}
END
cat > "$d/t06/check_test.go" <<'END'
package t06

import (
	"context"
	"errors"
	"runtime"
	"sync"
	"testing"
	"time"
)

func TestManyAtOnce(t *testing.T) { // needs -race
	p := NewPrices(func(name string) int { return len(name) })
	var wg sync.WaitGroup
	for range 50 {
		wg.Go(func() {
			if v, err := p.Get(t.Context(), "tea"); v != 3 || err != nil {
				t.Errorf("got %d, %v", v, err)
			}
		})
	}
	wg.Wait()
}

func TestTooSlow(t *testing.T) {
	before := runtime.NumGoroutine()
	p := NewPrices(func(string) int { time.Sleep(1200 * time.Millisecond); return 7 })
	if _, err := p.Get(t.Context(), "cake"); !errors.Is(err, context.DeadlineExceeded) {
		t.Errorf("got %v, and one can't tell that it was the deadline", err)
	}
	time.Sleep(500 * time.Millisecond)
	if n := runtime.NumGoroutine(); n > before {
		t.Errorf("%d goroutines more than before: a leak", n-before)
	}
	if v, err := p.Get(t.Context(), "cake"); v != 7 || err != nil {
		t.Errorf("the late answer wasn't remembered: %d, %v", v, err)
	}
}
END
mkdir -p "$d/t07"
cat > "$d/t07/task.go" <<'END'
package t07

import "net/http"

// Save stores an order and returns its number.
type Save func(item string, pieces int) (int, error)

// Handler answers POST /orders with a body such as {"item":"cake","pieces":2}.
//
//	201 and {"number":17}   stored
//	400                     no JSON, an unknown field, no item, or pieces not between 1 and 100
//	413                     more than 1000 bytes
//	500                     save has failed; the reason must not be in the answer
//
// Other methods get 405.
func Handler(save Save) http.Handler {
	return http.NotFoundHandler()
}
END
cat > "$d/t07/check_test.go" <<'END'
package t07

import (
	"errors"
	"net/http/httptest"
	"strings"
	"testing"
)

func TestHandler(t *testing.T) {
	h := Handler(func(item string, _ int) (int, error) {
		if item == "volcano" {
			return 0, errors.New("password of the database is wrong")
		}
		return 17, nil
	})
	for _, c := range []struct {
		name, method, body string
		code               int
	}{
		{"stored", "POST", `{"item":"cake","pieces":2}`, 201},
		{"no JSON", "POST", `cake`, 400},
		{"unknown field", "POST", `{"item":"cake","pieces":2,"price":0}`, 400},
		{"no item", "POST", `{"pieces":2}`, 400},
		{"too many", "POST", `{"item":"cake","pieces":101}`, 400},
		{"too long", "POST", `{"item":"` + strings.Repeat("x", 2000) + `"}`, 413},
		{"rubbish behind it", "POST", `{"item":"cake","pieces":2} x`, 400},
		{"save fails", "POST", `{"item":"volcano","pieces":1}`, 500},
		{"wrong method", "GET", ``, 405},
	} {
		w := httptest.NewRecorder()
		h.ServeHTTP(w, httptest.NewRequest(c.method, "/orders", strings.NewReader(c.body)))
		if w.Code != c.code {
			t.Errorf("%s: got %d, want %d", c.name, w.Code, c.code)
		}
		if c.code == 201 && strings.TrimSpace(w.Body.String()) != `{"number":17}` {
			t.Errorf("%s: answer %q", c.name, w.Body)
		}
		if strings.Contains(w.Body.String(), "password") {
			t.Errorf("%s: the answer tells too much: %q", c.name, w.Body)
		}
	}
}
END
mkdir -p "$d/t08"
cat > "$d/t08/task.go" <<'END'
package t08

import (
	"context"
	"errors"
)

// ErrForever says that trying again makes no sense.
var ErrForever = errors.New("forever")

// Retry calls f until it gives no error, at most tries times.
// Before the 2nd call, it waits a random time between 0.5 and 1 second, before the 3rd between 1 and 2,
// then between 2 and 4, and so on, but never more than 10 seconds.
// It ends at once if the context ends or f returns ErrForever, wrapped or not.
// The error at the end contains the last error of f.
func Retry(ctx context.Context, tries int, f func(context.Context) error) error {
	return nil
}
END
cat > "$d/t08/check_test.go" <<'END'
package t08

import (
	"context"
	"errors"
	"fmt"
	"testing"
	"testing/synctest"
	"time"
)

var errBusy = errors.New("busy")

func TestPauses(t *testing.T) {
	synctest.Test(t, func(t *testing.T) {
		var calls []time.Time
		err := Retry(t.Context(), 7, func(context.Context) error {
			calls = append(calls, time.Now())
			return errBusy
		})
		if !errors.Is(err, errBusy) || len(calls) != 7 {
			t.Fatalf("%d calls, error %v, want 7 and busy", len(calls), err)
		}
		round := 0
		for i, limit := range []time.Duration{1, 2, 4, 8, 10, 10} {
			limit *= time.Second
			d := calls[i+1].Sub(calls[i])
			if d < limit/2 || d > limit {
				t.Errorf("pause %d was %v, want between %v and %v", i+1, d, limit/2, limit)
			}
			if d%(100*time.Millisecond) == 0 {
				round++
			}
		}
		if round == 6 {
			t.Error("all pauses are round numbers: where is the chance?")
		}
	})
}

func TestEndsAtOnce(t *testing.T) {
	synctest.Test(t, func(t *testing.T) {
		n := 0
		err := Retry(t.Context(), 5, func(context.Context) error { n++; return fmt.Errorf("no such cake: %w", ErrForever) })
		if n != 1 || !errors.Is(err, ErrForever) {
			t.Errorf("%d calls after ErrForever, error %v", n, err)
		}
		ctx, cancel := context.WithTimeout(t.Context(), 100*time.Millisecond)
		defer cancel()
		start := time.Now()
		err = Retry(ctx, 5, func(context.Context) error { return errBusy })
		if d := time.Since(start); d != 100*time.Millisecond || !errors.Is(err, context.DeadlineExceeded) || !errors.Is(err, errBusy) {
			t.Errorf("after the end of the context: %v, error %v", d, err)
		}
	})
}

func TestWorks(t *testing.T) {
	synctest.Test(t, func(t *testing.T) {
		n := 0
		err := Retry(t.Context(), 5, func(context.Context) error {
			if n++; n < 3 {
				return errBusy
			}
			return nil
		})
		if err != nil || n != 3 {
			t.Errorf("%d calls, error %v", n, err)
		}
	})
}
END
mkdir -p "$d/t09"
cat > "$d/t09/task.go" <<'END'
package t09

import "time"

// Limiter allows each customer rate requests per second on average, and up to burst at once.
type Limiter struct {
}

func NewLimiter(rate float64, burst int) *Limiter { return &Limiter{} }

// Allow reports whether the customer may send a request now. Many goroutines call it.
func (l *Limiter) Allow(customer string, now time.Time) bool { return true }

// Forget throws away customers who are as fresh as new ones, and returns how many are left.
// Without it, memory would grow forever.
func (l *Limiter) Forget(now time.Time) int { return 0 }
END
cat > "$d/t09/check_test.go" <<'END'
package t09

import (
	"sync"
	"sync/atomic"
	"testing"
	"time"
)

var noon = time.Date(2026, 5, 4, 12, 0, 0, 0, time.UTC)

func count(l *Limiter, name string, n int, now time.Time) (allowed int) {
	for range n {
		if l.Allow(name, now) {
			allowed++
		}
	}
	return allowed
}

func TestLimiter(t *testing.T) {
	l := NewLimiter(2, 5)
	if n := count(l, "tom", 20, noon); n != 5 {
		t.Errorf("%d at once, want 5", n)
	}
	if n := count(l, "lena", 1, noon); n != 1 {
		t.Error("Lena must wait because of Tom")
	}
	if n := count(l, "tom", 20, noon.Add(time.Second)); n != 2 {
		t.Errorf("%d after one second, want 2", n)
	}
	if n := count(l, "tom", 20, noon.Add(1500*time.Millisecond)); n != 1 {
		t.Errorf("%d after another half second, want 1", n)
	}
	if n := count(l, "tom", 20, noon.Add(time.Hour)); n != 5 {
		t.Errorf("%d after an hour, want 5 and not more", n)
	}
}

func TestForget(t *testing.T) {
	l := NewLimiter(1, 5)
	count(l, "tom", 5, noon)
	count(l, "lena", 1, noon)
	if n := l.Forget(noon.Add(2 * time.Second)); n != 1 {
		t.Errorf("%d left, want only Tom", n)
	}
	if n := count(l, "tom", 20, noon.Add(2*time.Second)); n != 2 {
		t.Errorf("Tom may %d times, want 2: he was forgotten too early", n)
	}
}

func TestManyAtOnce(t *testing.T) { // needs -race
	l := NewLimiter(1, 100)
	var ok atomic.Int32
	var wg sync.WaitGroup
	for range 50 {
		wg.Go(func() { ok.Add(int32(count(l, "tom", 10, noon))) })
	}
	wg.Wait()
	if ok.Load() != 100 {
		t.Errorf("%d allowed, want 100", ok.Load())
	}
}
END
mkdir -p "$d/t10"
cat > "$d/t10/task.go" <<'END'
package t10

import "time"

// Once keeps the result of load for a while. If many ask for the same key at the same time and it
// isn't there, load runs only once, and all get its result. Other keys don't have to wait for it.
// Errors are handed to all who are waiting, but not kept.
type Once struct {
	load func(key string) (string, error)
	keep time.Duration
}

func New(keep time.Duration, load func(string) (string, error)) *Once {
	return &Once{load: load, keep: keep}
}

func (o *Once) Get(key string) (string, error) { return o.load(key) }
END
cat > "$d/t10/check_test.go" <<'END'
package t10

import (
	"errors"
	"sync"
	"sync/atomic"
	"testing"
	"testing/synctest"
	"time"
)

func TestOnlyOnce(t *testing.T) {
	synctest.Test(t, func(t *testing.T) {
		var loads atomic.Int32
		o := New(time.Minute, func(key string) (string, error) {
			loads.Add(1)
			time.Sleep(time.Second)
			return key + "!", nil
		})
		start := time.Now()
		var wg sync.WaitGroup
		for range 100 {
			for _, key := range []string{"tea", "cake"} {
				wg.Go(func() {
					if v, err := o.Get(key); v != key+"!" || err != nil {
						t.Errorf("got %q, %v", v, err)
					}
				})
			}
		}
		wg.Wait()
		if loads.Load() != 2 || time.Since(start) != time.Second {
			t.Errorf("%d loads in %v, want 2 in 1s", loads.Load(), time.Since(start))
		}
		o.Get("tea")
		if loads.Load() != 2 {
			t.Error("the value wasn't kept")
		}
		time.Sleep(time.Minute)
		o.Get("tea")
		if loads.Load() != 3 {
			t.Errorf("%d loads, the old value was kept for too long", loads.Load())
		}
	})
}

func TestErrors(t *testing.T) {
	synctest.Test(t, func(t *testing.T) {
		broken := errors.New("broken")
		var loads atomic.Int32
		o := New(time.Minute, func(string) (string, error) {
			time.Sleep(time.Second)
			if loads.Add(1) == 1 {
				return "", broken
			}
			return "tea", nil
		})
		var wg sync.WaitGroup
		for range 10 {
			wg.Go(func() {
				if _, err := o.Get("x"); !errors.Is(err, broken) {
					t.Errorf("one of those who waited got %v", err)
				}
			})
		}
		wg.Wait()
		if v, err := o.Get("x"); v != "tea" || err != nil || loads.Load() != 2 {
			t.Errorf("after an error: %q, %v, %d loads", v, err, loads.Load())
		}
	})
}
END
mkdir -p "$d/t11"
cat > "$d/t11/task.go" <<'END'
package t11

import (
	"context"
	"net"
	"net/http"
)

// Serve answers requests until ctx ends. Then it takes no new ones, but lets those that are running
// come to their end, for at most 5 seconds. A clean end gives no error.
func Serve(ctx context.Context, l net.Listener, h http.Handler) error {
	srv := &http.Server{Handler: h, BaseContext: func(net.Listener) context.Context { return ctx }}
	go func() {
		<-ctx.Done()
		srv.Shutdown(ctx)
	}()
	return srv.Serve(l)
}
END
cat > "$d/t11/check_test.go" <<'END'
package t11

import (
	"context"
	"io"
	"net"
	"net/http"
	"testing"
	"time"
)

func TestServe(t *testing.T) {
	l, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	inside := make(chan bool)
	h := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		inside <- true
		select {
		case <-time.After(300 * time.Millisecond):
			io.WriteString(w, "your coffee")
		case <-r.Context().Done():
			http.Error(w, "thrown out", http.StatusServiceUnavailable)
		}
	})
	ctx, cancel := context.WithCancel(t.Context())
	ended := make(chan error, 1)
	go func() { ended <- Serve(ctx, l, h) }()

	answer := make(chan string, 1)
	go func() {
		resp, err := http.Get("http://" + l.Addr().String())
		if err != nil {
			answer <- err.Error()
			return
		}
		defer resp.Body.Close()
		b, _ := io.ReadAll(resp.Body)
		answer <- string(b)
	}()
	<-inside
	cancel()
	select {
	case err := <-ended:
		if len(answer) == 0 {
			t.Errorf("Serve has returned (%v), but a request is still running", err)
		}
		if err != nil {
			t.Errorf("a clean end gives the error %v", err)
		}
	case <-time.After(3 * time.Second):
		t.Error("Serve doesn't end")
	}
	if a := <-answer; a != "your coffee" {
		t.Errorf("the last guest got: %s", a)
	}
}
END
mkdir -p "$d/t12"
cat > "$d/t12/task.go" <<'END'
package t12

import (
	"fmt"
	"regexp"
	"strings"
)

// Slug turns a title into a piece of an address: "Crème & Cake, 2 pieces" becomes "cr-me-cake-2-pieces".
// Letters a to z and digits stay, everything else becomes one minus sign, none at the ends.
func Slug(title string) string {
	out := ""
	for _, r := range strings.ToLower(title) {
		if ok, _ := regexp.MatchString("[a-z0-9]", string(r)); ok {
			out = out + fmt.Sprintf("%c", r)
		} else if !strings.HasSuffix(out, "-") {
			out = out + "-"
		}
	}
	return strings.Trim(out, "-")
}
END
cat > "$d/t12/check_test.go" <<'END'
package t12

import (
	"strings"
	"testing"
)

func TestSlug(t *testing.T) {
	for in, want := range map[string]string{
		"Crème & Cake, 2 pieces": "cr-me-cake-2-pieces",
		"  Tea  ":                "tea",
		"---":                    "",
		"":                       "",
		"HOT":                    "hot",
	} {
		if got := Slug(in); got != want {
			t.Errorf("Slug(%q) = %q, want %q", in, got, want)
		}
	}
}

func TestAllocs(t *testing.T) {
	title := strings.Repeat("Crème & Cake, ", 20)
	if n := testing.AllocsPerRun(100, func() { Slug(title) }); n > 2 {
		t.Errorf("%.0f allocations, want at most 2", n)
	}
}

func BenchmarkSlug(b *testing.B) {
	title := strings.Repeat("Crème & Cake, ", 20)
	b.ReportAllocs()
	for b.Loop() {
		Slug(title)
	}
}
END
mkdir -p "$d/t13"
cat > "$d/t13/task.go" <<'END'
package t13

import (
	"context"
	"errors"
)

// ErrNotFound and ErrExists are given by the Cluster.
var (
	ErrNotFound = errors.New("not found")
	ErrExists   = errors.New("already exists")
)

// Cluster knows the tills that are running, by name, with their image.
type Cluster interface {
	List(ctx context.Context) (map[string]string, error)
	Create(ctx context.Context, name, image string) error
	Update(ctx context.Context, name, image string) error
	Delete(ctx context.Context, name string) error
}

// Reconcile makes the cluster have exactly the tills in want (name to image).
// It may be called at any time and any number of times. Somebody else may be doing the same just now.
// If one till makes trouble, it takes care of the others all the same, and returns all errors.
func Reconcile(ctx context.Context, c Cluster, want map[string]string) error {
	return nil
}
END
cat > "$d/t13/check_test.go" <<'END'
package t13

import (
	"context"
	"errors"
	"maps"
	"strings"
	"testing"
)

type fake struct {
	tills  map[string]string
	hidden map[string]bool // there, but not in the list: made by somebody else a moment ago
	broken map[string]bool
	list   error
	writes int
}

func (f *fake) List(context.Context) (map[string]string, error) {
	out := maps.Clone(f.tills)
	maps.DeleteFunc(out, func(name, _ string) bool { return f.hidden[name] })
	return out, f.list
}

func (f *fake) write(name string, mustExist bool, do func()) error {
	f.writes++
	_, there := f.tills[name]
	switch {
	case f.broken[name]:
		return errors.New("broken")
	case there && !mustExist:
		return ErrExists
	case !there && mustExist:
		return ErrNotFound
	}
	do()
	return nil
}

func (f *fake) Create(_ context.Context, name, image string) error {
	return f.write(name, false, func() { f.tills[name] = image })
}
func (f *fake) Update(_ context.Context, name, image string) error {
	return f.write(name, true, func() { f.tills[name] = image })
}
func (f *fake) Delete(_ context.Context, name string) error {
	return f.write(name, true, func() { delete(f.tills, name) })
}

func TestReconcile(t *testing.T) {
	want := map[string]string{"a": "till:2", "b": "till:2", "c": "till:2"}
	f := &fake{tills: map[string]string{"a": "till:1", "b": "till:2", "old": "till:1"}}
	if err := Reconcile(t.Context(), f, want); err != nil || !maps.Equal(f.tills, want) {
		t.Errorf("there is %v, want %v (%v)", f.tills, want, err)
	}
	if f.writes != 3 {
		t.Errorf("%d writes, want 3: one new, one changed, one deleted", f.writes)
	}
	f.writes = 0
	if Reconcile(t.Context(), f, want); f.writes != 0 {
		t.Errorf("%d writes the second time, although all was well", f.writes)
	}
}

func TestSomebodyWasQuicker(t *testing.T) {
	want := map[string]string{"a": "till:2"}
	f := &fake{tills: map[string]string{"a": "till:1"}, hidden: map[string]bool{"a": true}}
	if err := Reconcile(t.Context(), f, want); err != nil || f.tills["a"] != "till:2" {
		t.Errorf("there is %v (%v)", f.tills, err)
	}
}

func TestTrouble(t *testing.T) {
	want := map[string]string{"a": "till:1", "b": "till:1", "c": "till:1"}
	f := &fake{tills: map[string]string{}, broken: map[string]bool{"b": true}}
	err := Reconcile(t.Context(), f, want)
	if len(f.tills) != 2 || err == nil || !strings.Contains(err.Error(), "b") {
		t.Errorf("one is broken: there is %v, error %v", f.tills, err)
	}
	f = &fake{tills: map[string]string{"a": "till:1"}, list: errors.New("no answer")}
	if err := Reconcile(t.Context(), f, want); err == nil || f.writes != 0 {
		t.Errorf("the list was not readable: %d writes, error %v", f.writes, err)
	}
}
END
mkdir -p "$d/t14"
cat > "$d/t14/task.go" <<'END'
package t14

import "io"

// A journal consists of records: 4 bytes length (big endian), 4 bytes check sum (CRC-32, IEEE)
// of length and content, then the content. After a power cut, the last record may be half or broken.

// maxLen is the longest content that is allowed.
const maxLen = 1 << 20

// Append writes one record.
func Append(w io.Writer, content []byte) error { return nil }

// Read returns all good records from the beginning, and the number of bytes that they take up,
// so that the caller can cut the file there. It stops at the first record that is half or broken;
// this is no error. A real error when reading is returned.
func Read(r io.Reader) (records [][]byte, good int64, err error) { return nil, 0, nil }
END
cat > "$d/t14/check_test.go" <<'END'
package t14

import (
	"bytes"
	"errors"
	"io"
	"testing"
	"testing/iotest"
)

var contents = []string{"2 cakes", "", "1 tea"}

func journal(t *testing.T) (data []byte, ends []int) {
	t.Helper()
	var b bytes.Buffer
	for _, c := range contents {
		if err := Append(&b, []byte(c)); err != nil {
			t.Fatal(err)
		}
		ends = append(ends, b.Len())
	}
	if b.Len() != 3*8+12 {
		t.Fatalf("the journal has %d bytes, want 36", b.Len())
	}
	return b.Bytes(), ends
}

func TestCutAnywhere(t *testing.T) {
	data, ends := journal(t)
	for cut := range len(data) + 1 {
		want, end := 0, 0
		for i, e := range ends {
			if cut >= e {
				want, end = i+1, e
			}
		}
		recs, good, err := Read(bytes.NewReader(data[:cut]))
		if err != nil || len(recs) != want || good != int64(end) {
			t.Fatalf("cut after %d bytes: %d records, %d good bytes, %v, want %d and %d", cut, len(recs), good, err, want, end)
		}
		for i, r := range recs {
			if string(r) != contents[i] {
				t.Fatalf("record %d is %q, want %q", i, r, contents[i])
			}
		}
	}
}

func TestBrokenBytes(t *testing.T) {
	data, ends := journal(t)
	for i := ends[1]; i < len(data); i++ {
		bad := bytes.Clone(data)
		bad[i] ^= 0xff
		if recs, good, err := Read(bytes.NewReader(bad)); err != nil || len(recs) != 2 || good != int64(ends[1]) {
			t.Errorf("byte %d is broken: %d records, %d good bytes, %v, want 2 and %d", i, len(recs), good, err, ends[1])
		}
	}
}

func TestRealError(t *testing.T) {
	data, _ := journal(t)
	r := io.MultiReader(bytes.NewReader(data), iotest.ErrReader(errors.New("disk gone")))
	if recs, _, err := Read(r); err == nil || len(recs) != 3 {
		t.Errorf("the disk is gone: %d records, error %v", len(recs), err)
	}
}

func TestZerosAtTheEnd(t *testing.T) { // as after many a power cut
	data, _ := journal(t)
	recs, good, err := Read(bytes.NewReader(append(bytes.Clone(data), make([]byte, 100)...)))
	if err != nil || len(recs) != 3 || good != int64(len(data)) {
		t.Errorf("zeros at the end: %d records, %d good bytes, %v, want 3 and %d", len(recs), good, err, len(data))
	}
}
END
echo "14 tasks are in $d. Begin with: cd $d && go test -race ./t01"
