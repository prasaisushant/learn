---
title: A load balancer
description: Spread requests over servers of which one is just dying. Round robin and better ideas, health checks, ejecting, retries with a budget, limits, and the surprising mathematics of waiting.
sidebar:
  label: A load balancer
  order: 43
---

*Tested with Go 1.27.5 on Linux (x86-64), 4 cores. Time: about 3 hours.*

```story
Three servers for the web shop, one address. At the entrance, you put a program that gives each guest to the next server in turn: first, second, third, first, second, third. Fair and simple.
For two weeks, it runs wonderfully. Then calls come in: "Your shop hangs. No, now it's working. No, it's hanging again." Exactly every third click.
Server 2 has a dying disk. It still answers "I'm fine!" when it's asked. Only the orders take 30 seconds. And your program at the door goes on sending every third guest there. Fair and simple.
```

```guess
? Ten servers, one of them is five times as slow as the others. You distribute strictly in turn. What do the guests notice?
- Every tenth one waits a little longer
+ Every tenth one waits longer and longer, without end
- Nothing, the others make up for it
! The slow one gets more than it can manage. Its queue grows as long as the rush lasts. Fair distribution of the work is not the same as good distribution. You'll soon see it in numbers.
```

## The basics first

A **load balancer** has four jobs:

1. **Distribute**: to whom does this request go?
2. **Notice**: who is ill?
3. **Bridge**: if one attempt fails, try another one, so that the guest notices nothing.
4. **Refuse**: if it's too much for everybody, say so quickly.

```scene
title Who notices the sick server first?
g person 0,0.75 "guests"
l balancer 50,0.75 "balancer"
a server 100,0 "server 1"
b server 100,0.75 "server 2" "dying"
c server 100,1.5 "server 3"
step Active: every second, the balancer asks "are you all right?" | l>a "health?" blue; l>b "health?" blue; l>c "health?" blue | hi l
step Passive: it watches the real requests. Three errors in a row from server 2. | l>b "GET /cake" red | hi b
step Server 2 is ejected for ten seconds. The guest gets the answer from server 3. | l>c "GET /cake" green; c>l "cake" green; l>g "cake" green | hi l,c
step After ten seconds, one single request may test server 2. | l>b "one try" orange | hi b
```

The passive way is faster, as each guest is a test. But it needs victims. The active way finds a server again when it's healthy, without risking guests. Good balancers do both.

:::note[Layer 4 or layer 7?]
A **layer 4** balancer distributes **connections**. It sees only addresses and ports: very fast, and it knows nothing about requests. A **layer 7** balancer understands HTTP, distributes single **requests**, can retry and look at paths. We build one for layer 7. More about both in the [networking course](/networking/29-load-balancing/).
:::

:::tip[First visit?]
Step 1 (the numbers) and step 5 (trying it out) are the fun part. Steps 2 to 4 are the program, about 250 lines.
:::

## Why this matters

You'll seldom write your own balancer: HAProxy, nginx, Envoy and the one of your cloud are excellent. But you will configure them, and the options are called `least_conn`, `max_fails`, `outlier_detection`, `retry_budget`, `panic_threshold`. Whoever hasn't understood them builds outages: a retry on each of three levels turns one sick server into a dead system. And inside every gRPC client, every service mesh and every Kubernetes node, the same questions come up again.

## Objectives

After this lesson you can:

- explain with numbers why round robin fails with unequal servers
- combine active and passive checks, and say what each one can't see
- repeat failed requests without creating an avalanche
- limit load, in total and per guest
- take out a server without a guest noticing

## Prerequisites

- [HTTP servers](/programming/go/30-http-servers/) and [HTTP clients](/programming/go/29-http-clients/): transport, timeouts, idempotent
- [Patterns](/programming/go/24-patterns/): circuit breaker, rate limit
- [Metrics](/programming/go/33-metrics-and-traces/): p50 and p99

## Mental model

```mermaid
flowchart LR
  R["request"] --> L{"too much? 429, 503"} --> P["pick: the less busy one of two"] --> T["send"]
  T -->|good| A["answer"]
  T -->|error, may be repeated, budget left| P
  T -->|report good or bad| H["state of the server"]
  C["check every second"] --> H --> P
```

## Step 1: which way of distributing is good?

Before we build, we calculate. A simulation: 10 servers, each request takes 10 ms on average, server 0 is five times as slow. 60 percent load. Four ways of choosing:

```go title="sim/main.go"
package main

import (
	"fmt"
	"math/rand/v2"
	"slices"
)

const servers = 10

// busy[i] says at what time (in ms) server i has worked off its queue.
type choose func(now float64, busy []float64, n int, rnd *rand.Rand) int

func roundRobin(_ float64, _ []float64, n int, _ *rand.Rand) int { return n % servers }

func random(_ float64, _ []float64, _ int, rnd *rand.Rand) int { return rnd.IntN(servers) }

// twoChoices looks at two random servers and takes the less busy one.
func twoChoices(_ float64, busy []float64, _ int, rnd *rand.Rand) int {
	a, b := rnd.IntN(servers), rnd.IntN(servers)
	if busy[b] < busy[a] {
		return b
	}
	return a
}

func least(_ float64, busy []float64, _ int, _ *rand.Rand) int {
	best := 0
	for i := range busy {
		if busy[i] < busy[best] {
			best = i
		}
	}
	return best
}

func simulate(pick choose, slow float64) (p50, p99 float64) {
	rnd := rand.New(rand.NewPCG(1, 1))
	busy := make([]float64, servers)
	var waits []float64
	now := 0.0
	for n := range 60_000 {
		now += rnd.ExpFloat64() * 10 / servers / 0.6 // guests come at random
		i := pick(now, busy, n, rnd)
		work := rnd.ExpFloat64() * 10
		if i == 0 {
			work *= slow
		}
		busy[i] = max(busy[i], now) + work // wait for those in front, then work
		waits = append(waits, busy[i]-now)
	}
	slices.Sort(waits)
	return waits[len(waits)/2], waits[len(waits)*99/100]
}

func main() {
	fmt.Printf("%-14s %20s %24s\n", "", "all equal", "one is 5 times slower")
	for _, w := range []struct {
		name string
		pick choose
	}{{"random", random}, {"round robin", roundRobin}, {"two choices", twoChoices}, {"least busy", least}} {
		a50, a99 := simulate(w.pick, 1)
		b50, b99 := simulate(w.pick, 5)
		fmt.Printf("%-14s p50 %4.0f  p99 %4.0f ms    p50 %4.0f  p99 %6.0f ms\n", w.name, a50, a99, b50, b99)
	}
}
```

```text
                          all equal    one is 5 times slower
random         p50   17  p99  116 ms    p50   20  p99 174071 ms
round robin    p50   11  p99   73 ms    p50   13  p99 179419 ms
two choices    p50   10  p99   56 ms    p50   12  p99    101 ms
least busy     p50    7  p99   47 ms    p50    8  p99     64 ms
```

How `simulate` works: `rnd.ExpFloat64()` gives random numbers whose average is 1, many small ones and a few large ones, just like real work. Times 10, a guest needs 10 ms on average. With 10 servers, one guest per millisecond would be a load of 100 percent. Divided by 0.6, they come a little less often: 60 percent. `busy[i]` is the moment at which server `i` has finished everything. So a new guest waits until then, and after that comes their own work.

Read the right-hand column. With `random` and `round robin`, every tenth guest ends up in a queue that grows as long as the simulation runs. At the end, it's almost three minutes long. **p50 looks good.** Whoever only looks at the middle sees nothing at all.

And now the surprise: **"two choices"**, that is: roll the dice for two servers and take the less busy one, is almost as good as looking at all of them. The step from one choice to two brings nearly everything (the *power of two choices*). And it has an advantage: with many balancers side by side, "take the least busy" means that all of them rush at the same server at the same moment. Dice prevent this herd.

## Step 2: a server and its state

```bash
mkdir -p ~/code/lb/cmd/lb ~/code/lb/cmd/shop && cd ~/code/lb
go mod init example.com/lb
```

```go title="lb/backend.go"
// Package lb spreads HTTP requests over several servers.
package lb

import (
	"net/url"
	"sync"
	"sync/atomic"
	"time"
)

// A Backend is one server behind the balancer.
type Backend struct {
	URL *url.URL

	busy    atomic.Int64 // requests in work
	healthy atomic.Bool  // result of the active checks

	mu    sync.Mutex
	fails int       // errors in a row
	until time.Time // ejected until then
}

const (
	maxFails = 3
	ejectFor = 10 * time.Second
)

// usable says whether new requests may go there.
func (b *Backend) usable(now time.Time) bool {
	if !b.healthy.Load() {
		return false
	}
	b.mu.Lock()
	defer b.mu.Unlock()
	return !now.Before(b.until)
}

// report notes how a real request went.
func (b *Backend) report(ok bool, now time.Time) {
	b.mu.Lock()
	defer b.mu.Unlock()
	if ok {
		b.fails = 0
		return
	}
	b.fails++
	if b.fails >= maxFails {
		b.until = now.Add(ejectFor)
		b.fails = maxFails - 1 // after the pause, one more error is enough
	}
}

// forgive ends an ejection, because the active check finds the server well again.
func (b *Backend) forgive() {
	b.mu.Lock()
	defer b.mu.Unlock()
	b.fails, b.until = 0, time.Time{}
}
```

This is the [circuit breaker](/programming/go/24-patterns/#circuit-breaker-leave-the-sick-one-alone) from lesson 24, one for each server. The last line of `report` replaces the state "half open" in a simple way: after the pause, a single error is enough, and the server is out again. But unlike in lesson 24, all requests that arrive before this first error go there too. For exactly one test request, `usable` would have to move `until` forward when it lets one through.

## Step 3: choose, send, and try again

In Go, everything that sends a request and returns an answer is an `http.RoundTripper`. If our pool fulfils this interface, we can plug it in under the ready-made `ReverseProxy`:

```go title="lb/pool.go"
package lb

import (
	"context"
	"errors"
	"io"
	"math/rand/v2"
	"net/http"
	"net/url"
	"sync"
	"time"
)

var ErrNoBackend = errors.New("lb: no server left")

// A Pool chooses a server for each request. It is an http.RoundTripper.
type Pool struct {
	Backends  []*Backend
	Transport http.RoundTripper

	mu     sync.Mutex
	budget float64 // retries that we may afford
}

func NewPool(t http.RoundTripper, urls ...*url.URL) *Pool {
	p := &Pool{Transport: t, budget: 10}
	for _, u := range urls {
		b := &Backend{URL: u}
		b.healthy.Store(true) // innocent until proven guilty
		p.Backends = append(p.Backends, b)
	}
	return p
}

// pick takes two usable servers at random and returns the less busy one.
func (p *Pool) pick(tried map[*Backend]bool) *Backend {
	now := time.Now()
	var good, rest []*Backend
	for _, b := range p.Backends {
		switch {
		case tried[b]:
		case b.usable(now):
			good = append(good, b)
		default:
			rest = append(rest, b)
		}
	}
	if len(good) == 0 {
		good = rest // all are ill: perhaps the checks are wrong. Better try than give up
	}
	if len(good) == 0 {
		return nil
	}
	a, b := good[rand.IntN(len(good))], good[rand.IntN(len(good))]
	if b.busy.Load() < a.busy.Load() {
		return b
	}
	return a
}

// RoundTrip sends the request to a server. If that fails, it may try another.
func (p *Pool) RoundTrip(r *http.Request) (*http.Response, error) {
	p.earn()
	tried := map[*Backend]bool{}
	for {
		b := p.pick(tried)
		if b == nil {
			return nil, ErrNoBackend
		}
		tried[b] = true

		out := r.Clone(r.Context()) // a RoundTripper must not change the request that it gets
		out.URL.Scheme, out.URL.Host = b.URL.Scheme, b.URL.Host
		b.busy.Add(1)
		resp, err := p.Transport.RoundTrip(out)

		bad := err != nil || resp.StatusCode == http.StatusBadGateway ||
			resp.StatusCode == http.StatusServiceUnavailable || resp.StatusCode == http.StatusGatewayTimeout
		if !errors.Is(r.Context().Err(), context.Canceled) { // the guest has left: nobody's fault
			b.report(!bad, time.Now())
		}
		again := bad && len(tried) < len(p.Backends) && repeatable(r) && r.Context().Err() == nil && p.spend()

		switch {
		case again:
			b.busy.Add(-1)
			if err == nil {
				resp.Body.Close()
			}
		case err != nil:
			b.busy.Add(-1)
			return nil, err
		case resp.StatusCode == http.StatusSwitchingProtocols:
			// A WebSocket: from now on, the body is the raw connection, in both directions.
			// Our wrapper can only read, so we pass it on as it is.
			b.busy.Add(-1)
			return resp, nil
		default:
			resp.Body = &body{ReadCloser: resp.Body, done: sync.OnceFunc(func() { b.busy.Add(-1) })}
			return resp, nil
		}
	}
}

// body counts a request as finished only when the last byte has been passed on, not at the
// head. Close may be called twice, so OnceFunc makes sure that done counts only once.
type body struct {
	io.ReadCloser
	done func()
}

func (b *body) Close() error {
	b.done()
	return b.ReadCloser.Close()
}

// repeatable: only what may happen twice, and has no body that is used up.
func repeatable(r *http.Request) bool {
	switch r.Method {
	case http.MethodGet, http.MethodHead, http.MethodOptions:
		return r.Body == nil || r.Body == http.NoBody
	}
	return false
}

// Each request earns a tenth of a retry, at most ten are saved.
func (p *Pool) earn() {
	p.mu.Lock()
	defer p.mu.Unlock()
	p.budget = min(p.budget+0.1, 10)
}

func (p *Pool) spend() bool {
	p.mu.Lock()
	defer p.mu.Unlock()
	if p.budget < 1 {
		return false
	}
	p.budget--
	return true
}
```

Every condition in `again` has a story of an outage behind it:

- **`repeatable`**: a `POST` that broke off may have been carried out. "Buy" twice is worse than an error message.
- **`tried`**: not to the same server again. It has just failed.
- **`r.Context().Err() == nil`**: the guest has closed the browser. For whom would we try again?
- **`spend`**, the **retry budget**: if one server fails, a few percent of repetitions rescue everything. If **all** fail, each request would become three, and the servers would never get up again. With the budget, at most 10 percent are added.

**"All are ill"** is a case of its own. If the checks declare all servers dead, it's more likely that the check is broken than that all died at the same moment. So then we ignore the checks. In Envoy, this is called *panic threshold*.

**The guest who leaves** must not harm the server. Otherwise three impatient guests could eject a healthy server.

## Step 4: checks, limits, and the door

```go title="lb/proxy.go"
package lb

import (
	"context"
	"io"
	"log/slog"
	"net"
	"net/http"
	"net/http/httputil"
	"sync"
	"time"
)

// Watch asks every server regularly whether it's ready. It returns when ctx ends.
func (p *Pool) Watch(ctx context.Context, path string, every time.Duration, log *slog.Logger) {
	var wg sync.WaitGroup
	for _, b := range p.Backends {
		wg.Go(func() {
			tick := time.NewTicker(every)
			defer tick.Stop()
			for {
				ok := p.check(ctx, b, path, every)
				if ctx.Err() != nil {
					return
				}
				if b.healthy.Swap(ok) != ok {
					log.Info("health changed", "server", b.URL.Host, "healthy", ok)
					if ok {
						b.forgive()
					}
				}
				select {
				case <-tick.C:
				case <-ctx.Done():
					return
				}
			}
		})
	}
	wg.Wait()
}

func (p *Pool) check(ctx context.Context, b *Backend, path string, patience time.Duration) bool {
	ctx, cancel := context.WithTimeout(ctx, patience)
	defer cancel()
	r, err := http.NewRequestWithContext(ctx, http.MethodGet, b.URL.JoinPath(path).String(), nil)
	if err != nil {
		return false
	}
	resp, err := p.Transport.RoundTrip(r)
	if err != nil {
		return false
	}
	defer resp.Body.Close()
	io.Copy(io.Discard, io.LimitReader(resp.Body, 64<<10))
	return resp.StatusCode == http.StatusOK
}

// Proxy passes requests on through the pool.
func Proxy(p *Pool, log *slog.Logger) http.Handler {
	return &httputil.ReverseProxy{
		Transport: p,
		Rewrite: func(r *httputil.ProxyRequest) {
			r.SetXForwarded()      // who really asked? And: forged headers are thrown away
			r.Out.Host = r.In.Host // the shop shall see its own name
		},
		ErrorHandler: func(w http.ResponseWriter, r *http.Request, err error) {
			if r.Context().Err() != nil {
				return // the guest has gone (nginx writes 499 for this, we count nothing)
			}
			log.Warn("no answer", "path", r.URL.Path, "err", err)
			http.Error(w, "please try again in a moment", http.StatusBadGateway)
		},
	}
}

// LimitTotal refuses requests when n are already in work.
func LimitTotal(n int, next http.Handler) http.Handler {
	seats := make(chan struct{}, n)
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		select {
		case seats <- struct{}{}:
			defer func() { <-seats }()
			next.ServeHTTP(w, r)
		default:
			w.Header().Set("Retry-After", "1")
			http.Error(w, "too busy", http.StatusServiceUnavailable)
		}
	})
}

// LimitGuest allows each address n requests per window.
func LimitGuest(n int, window time.Duration, next http.Handler) http.Handler {
	var mu sync.Mutex
	count := map[string]int{}
	start := time.Now()
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		host, _, err := net.SplitHostPort(r.RemoteAddr)
		if err != nil {
			host = r.RemoteAddr
		}
		mu.Lock()
		if now := time.Now(); now.Sub(start) >= window {
			clear(count) // a new window, and the map can't grow for ever
			start = now
		}
		count[host]++
		tooMany := count[host] > n
		mu.Unlock()
		if tooMany {
			w.Header().Set("Retry-After", "1")
			http.Error(w, "slowly, please", http.StatusTooManyRequests)
			return
		}
		next.ServeHTTP(w, r)
	})
}
```

- **`httputil.ReverseProxy`** does the hard details: it removes headers that only apply to one connection, passes streams on, and handles WebSockets. Don't write this yourself.
- **`X-Forwarded-For`**: the shop otherwise sees only the address of the balancer. With `Rewrite`, a header sent by the guest is thrown away first. Otherwise anybody could claim to be somebody else.

- **Set your own headers in `Rewrite`, never in the older `Director`.** Suppose the balancer checks the login and passes `X-User: mira` on. A guest may write `Connection: X-User`, which means "remove this header on the way". With `Director`, it is removed **after** your function: your own entry is gone. With `Rewrite`, the removing comes first, and what you set on `r.Out.Header` stays. And the shop should refuse a request without this header, instead of taking it for a guest without a name.
- **`LimitTotal`** answers in microseconds, instead of letting everybody wait for 30 seconds. Such refusing is called **load shedding**, and it's no failure: 1000 satisfied guests and 200 with "too busy" are better than 1200 with a hanging page.
- **`LimitGuest`** counts in fixed windows. That's simple and has a known weakness: at the border between two windows, twice as many get through. The token bucket from [Patterns](/programming/go/24-patterns/) is smoother.

The tests use real servers, which we switch off in the middle:

```go title="lb/lb_test.go"
package lb

import (
	"context"
	"fmt"
	"io"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"net/url"
	"strings"
	"sync/atomic"
	"testing"
	"time"
)

var quiet = slog.New(slog.DiscardHandler)

type shop struct {
	*httptest.Server
	hits atomic.Int64
	mode atomic.Value // "ok", "sick", "slow"
}

// setup starts n shops and a balancer in front of them.
func setup(t *testing.T, n int) (pool *Pool, front string, shops []*shop) {
	var urls []*url.URL
	for i := range n {
		s := new(shop)
		s.mode.Store("ok")
		s.Server = httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			s.hits.Add(1)
			switch s.mode.Load() {
			case "sick":
				w.WriteHeader(http.StatusServiceUnavailable)
			case "slow":
				time.Sleep(50 * time.Millisecond)
			}
			fmt.Fprintf(w, "shop %d for %s", i, r.Header.Get("X-Forwarded-For"))
		}))
		t.Cleanup(s.Close)
		u, err := url.Parse(s.URL)
		if err != nil {
			t.Fatal(err)
		}
		shops, urls = append(shops, s), append(urls, u)
	}
	pool = NewPool(&http.Transport{}, urls...)
	f := httptest.NewServer(Proxy(pool, quiet))
	t.Cleanup(f.Close)
	return pool, f.URL, shops
}

func get(t *testing.T, url string) (int, string) {
	t.Helper()
	resp, err := http.Get(url)
	if err != nil {
		t.Fatal(err)
	}
	defer resp.Body.Close()
	b, _ := io.ReadAll(resp.Body)
	return resp.StatusCode, string(b)
}

func TestNobodyNoticesASickServer(t *testing.T) {
	_, front, shops := setup(t, 3)
	shops[1].mode.Store("sick")
	for range 200 {
		if code, body := get(t, front); code != 200 || !strings.HasSuffix(body, "for 127.0.0.1") {
			t.Fatal(code, body)
		}
	}
	if n := shops[1].hits.Load(); n != maxFails {
		t.Errorf("the sick one got %d requests, want %d", n, maxFails)
	}
}

func TestDeadServer(t *testing.T) {
	_, front, shops := setup(t, 3)
	shops[0].Close()
	for range 100 {
		if code, body := get(t, front); code != 200 {
			t.Fatal(code, body)
		}
	}
}

func TestPostIsNotRepeated(t *testing.T) {
	_, front, shops := setup(t, 3)
	for _, s := range shops {
		s.mode.Store("sick")
	}
	resp, err := http.Post(front, "text/plain", strings.NewReader("one cake"))
	if err != nil {
		t.Fatal(err)
	}
	resp.Body.Close()
	var hits int64
	for _, s := range shops {
		hits += s.hits.Load()
	}
	if hits != 1 {
		t.Errorf("the order was sent %d times", hits)
	}
}

func TestBudgetStopsTheAvalanche(t *testing.T) {
	_, front, shops := setup(t, 3)
	for _, s := range shops {
		s.mode.Store("sick")
	}
	for range 200 {
		get(t, front)
	}
	var hits int64
	for _, s := range shops {
		hits += s.hits.Load()
	}
	t.Logf("200 requests became %d", hits)
	if hits > 200+10+20 { // saved ones, and a tenth of 200
		t.Error("too many repetitions")
	}
}

func TestSlowOneGetsLess(t *testing.T) {
	_, front, shops := setup(t, 3)
	shops[2].mode.Store("slow")
	done := make(chan bool)
	for range 12 {
		go func() {
			for range 50 {
				get(t, front)
			}
			done <- true
		}()
	}
	for range 12 {
		<-done
	}
	t.Log("requests per shop:", shops[0].hits.Load(), shops[1].hits.Load(), shops[2].hits.Load())
	if shops[2].hits.Load() > 150 {
		t.Error("the slow one got as many as the others")
	}
}

func TestImpatientGuestsHarmNobody(t *testing.T) {
	pool, front, shops := setup(t, 1)
	shops[0].mode.Store("slow")
	for range 5 {
		ctx, cancel := context.WithTimeout(t.Context(), 10*time.Millisecond)
		r, _ := http.NewRequestWithContext(ctx, "GET", front, nil)
		if resp, err := http.DefaultClient.Do(r); err == nil {
			resp.Body.Close()
		}
		cancel()
	}
	time.Sleep(100 * time.Millisecond)
	if !pool.Backends[0].usable(time.Now()) {
		t.Error("a healthy server was ejected")
	}
	if n := pool.Backends[0].busy.Load(); n != 0 {
		t.Errorf("%d requests are still counted as in work", n)
	}
}

func TestLimits(t *testing.T) {
	ok := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {})
	h := LimitGuest(2, time.Hour, ok)
	var codes []int
	for _, addr := range []string{"1.1.1.1:1", "1.1.1.1:2", "1.1.1.1:3", "2.2.2.2:1"} {
		r := httptest.NewRequest("GET", "/", nil)
		r.RemoteAddr = addr
		w := httptest.NewRecorder()
		h.ServeHTTP(w, r)
		codes = append(codes, w.Code)
	}
	if fmt.Sprint(codes) != "[200 200 429 200]" {
		t.Error(codes)
	}
}
```

```bash
cd ~/code/lb
go vet . && go test -race -v . | grep -E '^(---|ok|FAIL)|_test.go'
```

```text title="Example run"
--- PASS: TestNobodyNoticesASickServer (0.21s)
--- PASS: TestDeadServer (0.11s)
--- PASS: TestPostIsNotRepeated (0.00s)
    lb_test.go:119: 200 requests became 229
--- PASS: TestBudgetStopsTheAvalanche (0.22s)
    lb_test.go:140: requests per shop: 250 258 92
--- PASS: TestSlowOneGetsLess (0.87s)
--- PASS: TestImpatientGuestsHarmNobody (0.15s)
--- PASS: TestLimits (0.00s)
ok  	example.com/lb	2.575s
```

## Step 5: pull out a plug, live

Two small programs: a shop that you can make ill, and the balancer.

```go title="lb/cmd/shop/main.go"
// Command shop is a server that can become ill: /sick, /well.
package main

import (
	"fmt"
	"log"
	"net/http"
	"os"
	"sync/atomic"
)

func main() {
	addr := os.Args[1]
	var sick atomic.Bool
	http.HandleFunc("/sick", func(w http.ResponseWriter, r *http.Request) { sick.Store(true) })
	http.HandleFunc("/well", func(w http.ResponseWriter, r *http.Request) { sick.Store(false) })
	http.HandleFunc("/ready", func(w http.ResponseWriter, r *http.Request) {
		if sick.Load() {
			w.WriteHeader(http.StatusServiceUnavailable)
		}
	})
	http.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
		if sick.Load() {
			http.Error(w, "I feel sick", http.StatusServiceUnavailable)
			return
		}
		fmt.Fprintln(w, addr)
	})
	log.Fatal(http.ListenAndServe(addr, nil))
}
```

```go title="lb/cmd/lb/main.go"
// Command lb is a small load balancer: lb LISTEN SERVER...
package main

import (
	"context"
	"log/slog"
	"net"
	"net/http"
	"net/url"
	"os"
	"os/signal"
	"syscall"
	"time"

	"example.com/lb"
)

func main() {
	if err := run(os.Args[1:]); err != nil {
		slog.Error("stopped", "err", err)
		os.Exit(1)
	}
}

func run(args []string) error {
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	var urls []*url.URL
	for _, a := range args[1:] {
		urls = append(urls, &url.URL{Scheme: "http", Host: a})
	}
	pool := lb.NewPool(&http.Transport{
		DialContext:           (&net.Dialer{Timeout: time.Second}).DialContext,
		ResponseHeaderTimeout: 5 * time.Second,
		MaxIdleConnsPerHost:   100, // the default of 2 would be far too small here
	}, urls...)
	go pool.Watch(ctx, "/ready", time.Second, slog.Default())

	s := &http.Server{
		Addr:              args[0],
		Handler:           lb.LimitTotal(1000, lb.Proxy(pool, slog.Default())),
		ReadHeaderTimeout: 5 * time.Second,
		IdleTimeout:       time.Minute,
	}
	done := make(chan error, 1)
	go func() {
		<-ctx.Done()
		last, cancel := context.WithTimeout(context.Background(), 10*time.Second)
		defer cancel()
		done <- s.Shutdown(last)
	}()
	if err := s.ListenAndServe(); err != http.ErrServerClosed {
		return err
	}
	return <-done
}
```

```bash
cd ~/code/lb
go build -o shop ./cmd/shop && go build -o balancer ./cmd/lb
./shop 127.0.0.1:18431 2> /dev/null & s1=$!
./shop 127.0.0.1:18432 2> /dev/null & s2=$!
./shop 127.0.0.1:18433 2> /dev/null & s3=$!
./balancer 127.0.0.1:18430 127.0.0.1:18431 127.0.0.1:18432 127.0.0.1:18433 2> lb.log & p=$!
sleep 1.5
ask() { for i in $(seq 60); do curl -s http://127.0.0.1:18430/cake || echo ERROR; done | sort | uniq -c; }
echo "all well:"; ask
curl -s http://127.0.0.1:18432/sick
echo "server 2 is sick:"; ask
kill -9 $s3; wait $s3 2>/dev/null
echo "server 3 is dead as well:"; ask
curl -s http://127.0.0.1:18432/well; sleep 1.2
echo "server 2 is well again:"; ask
kill $s1 $s2 $p; wait $p
echo "--- log"; sed 's/^[^ ]* [^ ]* //' lb.log
```

```text title="Example run"
all well:
     18 127.0.0.1:18431
     18 127.0.0.1:18432
     24 127.0.0.1:18433
server 2 is sick:
     31 127.0.0.1:18431
     29 127.0.0.1:18433
server 3 is dead as well:
     60 127.0.0.1:18431
server 2 is well again:
     32 127.0.0.1:18431
     28 127.0.0.1:18432
--- log
INFO health changed server=127.0.0.1:18432 healthy=false
INFO health changed server=127.0.0.1:18433 healthy=false
INFO health changed server=127.0.0.1:18432 healthy=true
```

Two of three servers fail, one with `kill -9`, and not one single guest gets an error. That's the whole point of the thing at the door.

## In depth

### What a health check doesn't see

- **Too shallow**: `/ready` answers "ok" although the disk is dying (our story). Active checks alone don't help here, only watching the real requests: errors **and time**.
- **Too deep**: `/ready` checks the database as well. If the database stumbles for a second, **all** servers report "ill" at the same time, and the shop is gone, although it could still have shown the cakes. Rule: check only what is the fault of **this one** server.

### Take out a server without anybody noticing

For a new version, a server must go. The order:

1. The server reports `/ready` as "no", but goes on working.
2. Wait until the balancer has noticed it (interval of the check, plus reserve).
3. Accept no more connections, finish what's running (`Shutdown`).
4. End.

If you skip step 2, requests arrive at a closed door in between. In Kubernetes, this is exactly the reason for the well-known `preStop: sleep 5`.

### Slow start

A fresh server has an empty cache and no open connections to the database. And it has the least to do! "Least busy" throws everything at it. That's why Envoy and others have *slow start*: increase the share slowly over 30 seconds.

### Always to the same server

Sometimes the same guest should always go to the same server, because a cache is there. With `hash(key) % number of servers`, nearly all are moved when a server is added. **Rendezvous hashing** is cleverer: calculate a number from key **and** server for each server, and the highest wins.

```go title="rendezvous/main.go"
package main

import (
	"fmt"
	"hash/crc64"
)

var table = crc64.MakeTable(crc64.ECMA)

func byHash(key string, servers []string) string {
	return servers[crc64.Checksum([]byte(key), table)%uint64(len(servers))]
}

func rendezvous(key string, servers []string) (best string) {
	var top uint64
	for _, s := range servers {
		// crc64 turns a text into a number. The multiplication with a large odd number
		// mixes the bits, so that similar texts get very different numbers.
		if h := crc64.Checksum([]byte(key+"|"+s), table) * 0x9E3779B97F4A7C15; h >= top {
			top, best = h, s
		}
	}
	return best
}

func main() {
	four := []string{"s1", "s2", "s3", "s4"}
	five := append(four[:4:4], "s5")
	for _, w := range []struct {
		name string
		pick func(string, []string) string
	}{{"hash % n", byHash}, {"rendezvous", rendezvous}} {
		moved := 0
		for i := range 10_000 {
			key := fmt.Sprint("guest", i)
			if w.pick(key, four) != w.pick(key, five) {
				moved++
			}
		}
		fmt.Printf("%-10s from 4 to 5 servers: %d of 10000 guests are moved\n", w.name, moved)
	}
}
```

```text
hash % n   from 4 to 5 servers: 7994 of 10000 guests are moved
rendezvous from 4 to 5 servers: 1967 of 10000 guests are moved
```

One fifth is the best possible: the new one must get its share, after all. The same idea (or *consistent hashing*) distributes data in Cassandra, Memcached and many CDNs.

### Why everything tips over at 90 percent

A server that is 50 percent busy lets you wait for about one working time. At 90 percent, it's nine, at 99 percent ninety-nine: `busy / (1 - busy)`.

```bars
title Average waiting time, in working times
50 % busy | 5 | 1 | green
70 % busy | 12 | 2.3 | green
80 % busy | 21 | 4 | orange
90 % busy | 47 | 9 | red
95 % busy | 100 | 19 | red
```

So "we still have 10 percent in reserve" is wrong: there, one hiccup is enough. And: with three servers, each at 70 percent, one may **not** fail, because the other two would be at 105.

### Who balances the balancer?

It's a single point itself. The answers: two of them with one common address (VRRP, keepalived), several addresses in DNS, anycast. Or none at all: the **client** itself knows all servers and chooses (gRPC can do this, and a service mesh puts a small balancer beside each program).

## Exercises

**Recall**

1. What does an active check find that a passive one doesn't, and the other way round?
2. Why isn't `POST` repeated?
3. What is a retry budget?

**Apply**

4. Give each server a weight: a large machine shall get twice as much.
5. A `POST` at which the connection was **refused** may be repeated: nothing was sent. Build it in. (`errors.Is(err, syscall.ECONNREFUSED)`)
6. Eject servers that are slow too: more than 2 seconds until the headers counts as an error.

**Troubleshoot**

7. Since you have a balancer, all guests have the same IP address in the log of the shop. Why?
8. Three levels (CDN, balancer, service) each repeat twice. The database is overloaded. How many attempts arrive for one click in the worst case?
9. You have added a fourth server, a gRPC service. It gets no requests. Why?

**Design**

10. The check asks every second, a server is out after 3 failures. How long do guests get errors in the worst case without passive checks and retries?
11. Would you check the database in `/ready`?
12. 5 servers at 60 percent. How many may fail?

<details>
<summary>Solutions</summary>

1. The active one finds out that a server is well again, and that one is dead that gets no traffic at the moment. The passive one sees what really goes wrong with real requests, at once.
2. It could have been carried out although the answer was lost. With an idempotency key, it would be allowed.
3. Repetitions may only make up a small share of the normal requests, for example 10 percent. This prevents an avalanche when everything fails.
4. A field `Weight`, and compare `busy / Weight`. When rolling the dice, put a server in the list as often as its weight.
5. In `RoundTrip`: `mayRepeat := repeatable(r) || errors.Is(err, syscall.ECONNREFUSED) && r.Body == nil`. With a body, it isn't that simple: the transport may already have closed it. You must buffer the body first (with a limit).
6. Measure the time around `p.Transport.RoundTrip(out)`: `bad := ... || time.Since(start) > 2*time.Second` only for `report`, not for repeating, because the answer is there.
7. The shop sees the connection of the balancer. Read `X-Forwarded-For`, but only if the connection really comes from the balancer.
8. 3 × 3 × 3 = 27. Repeat on one level only, with a budget.
9. gRPC keeps one connection open for hours. A layer 4 balancer distributes only new connections. Either layer 7, or distribution in the client, or `MaxConnectionAge` on the server.
10. Up to 1 second until the first check, 3 checks, plus the patience for the last one: 3 to 4 seconds. In this time, its share of the guests gets errors.
11. No. If the database is gone, all are ill at the same time. Report it in the metrics instead, and show the guest a sensible page.
12. One: 5 × 60 / 4 = 75 percent. With two, it's 100 percent, and the queues grow for ever.

</details>

## Break-fix scenario

Time limit: 40 minutes. Run `bash ~/learn/labs/programming/go/43-load-balancer/break.sh`. It makes `~/code/broken43`. Run the tests as it says.

**What Mira reports:** "One guest was charged three times for the same cake. And since server 2 was down for a minute, it has never got any work again. And last night, when everything was down, our own balancer made it even worse, says the database man."

<details>
<summary>Solution</summary>

1. `Do` repeats everything, `POST` as well. Only repeat `GET` and `HEAD`.
2. An ejected server is never used again: `down` stays `true`. Store a time instead (`until`), and compare it with `now`.
3. Success doesn't reset the error counter. So three errors in a whole year are enough to eject. `fails = 0` on success.
4. If all are ejected, `Do` runs round and round. Try each server at most once, then return the error.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? One of ten servers is five times slower. Which way copes worst?
+ Round robin
- Two choices
- Least busy
! It gives the slow one as much as the others.

? What is "roll the dice for two, take the less busy one" called?
- Round robin
+ Power of two choices
- Panic mode
! Nearly as good as looking at all, without a herd.

? Which check learns from real requests?
- The active one
+ The passive one
- The daily one
! It's also called outlier detection.

? A `POST` breaks off with "connection reset". What does the balancer do?
- Try it with the next server
+ Pass on the error
- Wait
! It may have been carried out already.

? What limits repetitions when everything fails? Type the two words.
= retry budget
! At most a small share of the normal requests.

? All checks report "ill" at the same moment. What do good balancers do?
- Return an error to everybody
+ Ignore the checks and distribute to all
- Restart
! Probably the check is wrong.

? Which header tells the shop who really asked? Type it.
= X-Forwarded-For
! Trust it only if it comes from your own balancer.

? What do you answer when all seats are taken?
- Nothing, let them wait
+ 503 with `Retry-After`, at once
- 200 with an empty page
! Load shedding protects those who are already inside.

? How long does one wait on average at 90 percent load, in working times? Type the number.
= 9
! 0.9 / 0.1. At 50 percent, it's one.

? Which hashing moves only a fifth of the keys from 4 to 5 servers?
- `hash % n`
+ Rendezvous hashing
- SHA-256
! Consistent hashing can do it too.
```

## Common mistakes

- **Only looking at p50.** One sick server of ten isn't visible there.
- **Repeating on every level.**
- **`MaxIdleConnsPerHost` left at 2.** Then the balancer opens a new connection for nearly every request.
- **Checks that ask other systems too.**
- **No upper limit.** Then the balancer dies first, with all requests in its memory.

## In production

- **Metrics per server**: requests, errors, p99, state, ejections. And the number of repetitions: if it rises, something is going on, even if the guests don't notice anything yet.
- **Practise the failure.** Switch off a server on purpose on a Tuesday morning. If you don't dare to, you know what's to be done. A good exercise (a **game day**) goes like this:

  1. Measure the normal state: errors, p99, age of the queue.
  2. Write down **beforehand** what you expect: "p99 rises to 300 ms for ten seconds, no errors".
  3. First in the test environment, then on a small part of production. One fault at a time.
  4. Agree when you stop: "at 1% errors". One person watches only this, and the way back has been tried.
  5. Compare. Each surprise becomes a task with a name and a date, and afterwards you do it again.
- **Take the finished ones.** HAProxy, nginx, Envoy, Traefik (written in Go), Caddy (also Go). Your own is worthwhile for special decisions, for example by customer or by the contents.

## The same idea in other languages

- **Python:** usually nginx or HAProxy in front of several processes, since one Python process normally uses one core.
- **Rust:** Cloudflare has published its proxy as a library: Pingora. The building blocks have the same names as here.
- **Everywhere:** in Kubernetes, `kube-proxy` distributes connections at random, without looking at the load. So for gRPC, you need more.

## Oral questions

1. *Which ways of distributing do you know, and when is which one good?* Strong answer: round robin, least connections, two choices, weights, hash, unequal servers. ([Step 1](#step-1-which-way-of-distributing-is-good))
2. *How does a balancer notice that a server is ill?* Strong answer: active, passive, both, too shallow, too deep, all ill. ([What a check doesn't see](#what-a-health-check-doesnt-see))
3. *When may a proxy repeat a request?* Strong answer: idempotent, no body, another server, budget, one level. ([Step 3](#step-3-choose-send-and-try-again))
4. *How do you take a server out of operation without errors?* Strong answer: ready no, wait, shutdown, connections, long requests. ([Take out](#take-out-a-server-without-anybody-noticing))
5. *Everything slows down at 85 percent load. Why?* Strong answer: queue, `busy / (1 - busy)`, chance, reserve for failures. ([Tips over](#why-everything-tips-over-at-90-percent))

## Cheat sheet

| Task | How |
| --- | --- |
| Finished proxy | `httputil.ReverseProxy{Rewrite: ..., Transport: ...}` |
| To one target | `Rewrite: func(r *httputil.ProxyRequest) { r.SetURL(target); r.SetXForwarded() }`. The paths are joined: target `http://b/v2` and request `/users?id=7` give `/v2/users?id=7` |
| Decide yourself where to | type with `RoundTrip(*http.Request) (*http.Response, error)` |
| Copy a request | `r.Clone(ctx)` |
| Choose | two at random, the less busy one |
| Eject | 3 errors in a row, 10 seconds, then one try |
| Repeat | `GET` without a body, another server, 10 percent budget |
| Too much | 503 or 429 with `Retry-After` |
| Stay with the same one | rendezvous or consistent hashing |

## Primary sources

- [Package `net/http/httputil`](https://pkg.go.dev/net/http/httputil#ReverseProxy)
- [Envoy: load balancing](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/upstream/load_balancing/load_balancing), with outlier detection and panic threshold
- [Google SRE book: Handling overload](https://sre.google/sre-book/handling-overload/)
- [Amazon: Timeouts, retries and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/)

```next
Server 2 has died, on a Sunday, during breakfast. You read about it on Monday, in the log. Nobody had called.
Now the shop has three servers. But there is still only one stock of cakes, on one single machine, in your storage engine. If it dies, the shop is alive and knows nothing. So copy the stock to three machines! But if one says "11 cakes" and the other "12", who is right? And if the cable between them breaks, and both think that the other is dead? This is the hardest problem in our trade. And there is an answer that fits on a few pages.
/programming/go/44-consensus/ | Consensus
```
