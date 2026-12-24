---
title: Interview tasks
description: Practical Go tasks as in an interview. Write and repair small programs, checked by tests, each with a full solution and what the other person looks for.
sidebar:
  label: Interview tasks
  order: 96
---

*Tested with Go 1.27.5: each check fails at the beginning, and passes with the solution shown here.*

In many interviews for Go, you share your screen and get a small program. Either something is missing, or something is broken. People then watch **how** you work. These 14 tasks are made in the same way. The tests are finished. You only write in `task.go`.

```story
The next day, the woman puts a list on the table. "Fourteen small things," she says. "Nobody does all of them in an hour. Take one that you like, and talk while you're working. I don't want to see whether you know everything. I want to see what you do when you **don't** know."
Tom brings two coffees and quickly goes away again.
```

```cards
clock | Set a clock | 15 minutes for a basic task, 25 for an intermediate one, 40 for an advanced one
person | Speak aloud | "I start with the test. It expects ... So the case with nothing in it is the first one."
list | Cases first | Ask or write down the special cases before you type: empty, one, double, very many, cancelled
eye | Simple first | A clear solution that works beats a clever one that's half finished
shield | No looking | Open the solution only after your own try, also after a failed one
```

Make the tasks once:

```bash norun
bash ~/learn/labs/programming/go/96-interview-tasks/setup.sh
cd ~/code/tasks && go test ./t01
```

You'll see tests that fail. That's right: they're your job description. Tests with a clock turn it by themselves ([synctest](/programming/go/25-concurrency-faults/#tests-in-which-time-flies)), so nothing takes long.

| Task | Level | Kind | Topic |
| --- | --- | --- | --- |
| [1. The busiest addresses](#1-the-busiest-addresses) | Basic | Write | Files, maps, sorting |
| [2. Who is in the shop?](#2-who-is-in-the-shop) | Basic | Write | Slices, sorting |
| [3. Three faults in forty lines](#3-three-faults-in-forty-lines) | Basic | Repair | Slices, maps, errors |
| [4. Ask many, but not all at once](#4-ask-many-but-not-all-at-once) | Intermediate | Write | Goroutines, context |
| [5. A cache that forgets the oldest](#5-a-cache-that-forgets-the-oldest) | Intermediate | Write | Data structures, generics |
| [6. The service with the leak](#6-the-service-with-the-leak) | Intermediate | Repair | Concurrency faults |
| [7. Take an order](#7-take-an-order) | Intermediate | Write | HTTP, JSON |
| [8. Try again, politely](#8-try-again-politely) | Intermediate | Write | Context, time |
| [9. Not so fast](#9-not-so-fast) | Intermediate | Write | Rate limit |
| [10. Everybody asks for the same](#10-everybody-asks-for-the-same) | Advanced | Write | Cache, locks |
| [11. The last guest gets their coffee](#11-the-last-guest-gets-their-coffee) | Advanced | Repair | HTTP server, shutdown |
| [12. A hundred times faster](#12-a-hundred-times-faster) | Advanced | Repair | Allocations |
| [13. Make it so](#13-make-it-so) | Advanced | Write | Controllers |
| [14. After the power cut](#14-after-the-power-cut) | Advanced | Write | Binary data, durability |

## 1. The busiest addresses

**Basic** · Files, maps, sorting

**Goal.** Count, sort, and don't hide errors.

**Setup.** The file `~/code/tasks/t01/task.go`, shortened here:

```go norun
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
```

**Your task.** Write `Top`. It gets a log and returns the addresses with the most lines.

**How to check.**

```bash norun
cd ~/code/tasks && go test -race ./t01
```

<details>
<summary>Show the solution</summary>

```go norun
package t01

import (
	"bufio"
	"cmp"
	"io"
	"slices"
	"strings"
)

type Count struct {
	Address string
	N       int
}

// Top returns the n addresses with the most lines in the log, the largest first.
// With the same number, the address decides, in the order of the alphabet.
// The address is the first word of a line. Empty lines don't count.
func Top(r io.Reader, n int) ([]Count, error) {
	seen := map[string]int{}
	sc := bufio.NewScanner(r)
	for sc.Scan() {
		if words := strings.Fields(sc.Text()); len(words) > 0 {
			seen[words[0]]++
		}
	}
	if err := sc.Err(); err != nil {
		return nil, err
	}
	var all []Count
	for address, n := range seen {
		all = append(all, Count{address, n})
	}
	slices.SortFunc(all, func(a, b Count) int {
		return cmp.Or(cmp.Compare(b.N, a.N), cmp.Compare(a.Address, b.Address))
	})
	return all[:min(n, len(all))], nil
}
```

- **`bufio.Scanner`** reads line by line, so a log of 50 GB fits too. The memory only grows with the number of different addresses. A line over 64 KB ends it with the error `token too long`; `sc.Buffer` raises this limit.
- **`cmp.Or`** takes the first comparison that isn't 0: first the number, the other way round, then the name. Without the second one, the order would be different each time, because maps have none.
- **`min(n, len(all))`** saves you from a panic when there are fewer.
- **`sc.Err()`** is what most people forget. If the disk fails, the result would otherwise look complete.

**What they look for:** that you ask about ties and about the size of the file **before** you write. More in [Large files: piece by piece](/programming/go/28-files-and-json/#large-files-piece-by-piece).

</details>

## 2. Who is in the shop?

**Basic** · Slices, sorting

**Goal.** Sort first, then walk through once.

**Setup.** The file `~/code/tasks/t02/task.go`, shortened here:

```go norun
// Shift is a time in which somebody is in the shop, in hours. To is not included.
type Shift struct{ From, To int }

// Merge returns the times in which at least one person is there, sorted,
// and as few as possible: 8-12 and 12-15 become 8-15.
// It doesn't change shifts.
func Merge(shifts []Shift) []Shift {
	return nil
}
```

**Your task.** Several people have shifts. Write `Merge`, which says from when to when at least one of them is there.

**How to check.**

```bash norun
cd ~/code/tasks && go test -race ./t02
```

<details>
<summary>Show the solution</summary>

```go norun
package t02

import (
	"cmp"
	"slices"
)

// Shift is a time in which somebody is in the shop, in hours. To is not included.
type Shift struct{ From, To int }

// Merge returns the times in which at least one person is there, sorted,
// and as few as possible: 8-12 and 12-15 become 8-15.
// It doesn't change shifts.
func Merge(shifts []Shift) []Shift {
	sorted := slices.SortedFunc(slices.Values(shifts), func(a, b Shift) int { return cmp.Compare(a.From, b.From) })
	var out []Shift
	for _, s := range sorted {
		if n := len(out); n > 0 && s.From <= out[n-1].To {
			out[n-1].To = max(out[n-1].To, s.To)
			continue
		}
		out = append(out, s)
	}
	return out
}
```

- **Sorted by the beginning**, only the last result can overlap with the next shift. That's the whole idea.
- **`max(out[n-1].To, s.To)`**: without it, `8-20` followed by `9-10` would become `8-10`. This is the case that interviewers wait for.
- **`slices.SortedFunc(slices.Values(...))`** makes a new slice. `slices.SortFunc(shifts, ...)` would change the one of the caller.

**What they look for:** that you find the cases yourself: nothing, one, touching, one inside the other, wrong order. It costs O(n log n) for the sorting.

</details>

## 3. Three faults in forty lines

**Basic** · Slices, maps, errors

**Goal.** Recognise the classics.

**Setup.** The file `~/code/tasks/t03/task.go`:

```go norun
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
```

**Your task.** The code compiles, `go vet` says nothing, and three tests fail. Find out why before you change anything.

**How to check.**

```bash norun
cd ~/code/tasks && go test -race ./t03
```

<details>
<summary>Show the solution</summary>

```go norun
package t03

import (
	"errors"
	"fmt"
	"slices"
	"strconv"
)

type Stock struct {
	items map[string]int
}

// Add adds pieces, written as text, for example "12".
func (s *Stock) Add(name, pieces string) error {
	n := 0
	if pieces != "" {
		var err error
		if n, err = strconv.Atoi(pieces); err != nil {
			return fmt.Errorf("pieces of %s: %w", name, err)
		}
		if n < 0 {
			return fmt.Errorf("pieces of %s: %d is negative", name, n)
		}
	}
	if s.items == nil {
		s.items = map[string]int{}
	}
	s.items[name] += n
	return nil
}

// Split returns the first n names, and all names with "coffee" added at the end.
func Split(names []string, n int) (first, all []string) {
	first = append(slices.Clone(names[:n]), "...")
	return first, append(slices.Clone(names), "coffee")
}

// IsNumberError reports whether err comes from a wrong number.
func IsNumberError(err error) bool {
	return errors.Is(err, strconv.ErrSyntax)
}
```

- **Shadowing:** inside the `if`, `n, err :=` makes two **new** variables. The outer `n` stays 0. So: `n, err = ...`, or `if n, err = ...; err != nil`.
- **nil map:** `Stock{}` has no map yet. Writing into it is a panic. Make it at the first use, then the zero value is usable.
- **`%v` instead of `%w`:** the text is the same, but `errors.Is` can't look inside any more.
- **`append` on a shared array:** `names[:n]` still has room behind it, so `"..."` is written over the second name of the caller. `slices.Clone` makes a separate one.

**What they look for:** that you read the tests and name the fault before you correct it. (Yes, it's four. Two of them hid behind one test.) More in [The trap](/programming/go/05-slices/#the-trap-append-on-a-shared-shelf).

</details>

## 4. Ask many, but not all at once

**Intermediate** · Goroutines, context

**Goal.** Limit, order, and a clean stop.

**Setup.** The file `~/code/tasks/t04/task.go`, shortened here:

```go norun
// FetchAll calls fetch for each name, at most limit at the same time.
// The results have the order of names.
// At the first error, it stops the others through the context, waits for them, and returns the error.
func FetchAll(ctx context.Context, names []string, limit int,
	fetch func(ctx context.Context, name string) (int, error)) ([]int, error) {
	return nil, nil
}
```

**Your task.** Write `FetchAll`: at most `limit` at the same time, the results in the order of the names, and at the first error, everything stops.

**How to check.**

```bash norun
cd ~/code/tasks && go test -race ./t04
```

<details>
<summary>Show the solution</summary>

```go norun
package t04

import (
	"context"
	"sync"
)

// FetchAll calls fetch for each name, at most limit at the same time.
// The results have the order of names.
// At the first error, it stops the others through the context, waits for them, and returns the error.
func FetchAll(ctx context.Context, names []string, limit int,
	fetch func(ctx context.Context, name string) (int, error)) ([]int, error) {
	ctx, cancel := context.WithCancelCause(ctx)
	defer cancel(nil)
	out := make([]int, len(names))
	room := make(chan struct{}, limit)
	var wg sync.WaitGroup
loop:
	for i, name := range names {
		select {
		case room <- struct{}{}:
		case <-ctx.Done():
			break loop
		}
		wg.Go(func() {
			defer func() { <-room }()
			var err error
			if out[i], err = fetch(ctx, name); err != nil {
				cancel(err) // only the first one counts
			}
		})
	}
	wg.Wait()
	if err := context.Cause(ctx); err != nil {
		return nil, err
	}
	return out, nil
}
```

- **`room`** is a semaphore: a channel with `limit` places. Whoever wants to run must put something in first.
- **`out[i]`**: each goroutine writes only into its own place. This needs no lock, and the order is right by itself.
- **`context.WithCancelCause`** keeps the first error. Later calls of `cancel` change nothing, and the others' `context canceled` doesn't cover it.
- **`select` before the start:** if everything has been cancelled, the loop ends soon. One or two more may still be started: if there's room as well, `select` chooses by chance. If that must not happen, ask `ctx.Err() != nil` at the beginning of each round.
- **`wg.Wait()` before the return**, otherwise goroutines would go on working after the function has ended.

**What they look for:** that nobody is left over. In real life, you'd say: "I'd take `errgroup` with `SetLimit`", and that's a good answer. But be able to do it by hand. More in [Semaphore](/programming/go/24-patterns/#semaphore-at-most-n-at-once).

</details>

## 5. A cache that forgets the oldest

**Intermediate** · Data structures, generics

**Goal.** Two structures together give what none can do alone.

**Setup.** The file `~/code/tasks/t05/task.go`, shortened here:

```go norun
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
```

**Your task.** Write an LRU cache ("least recently used"). `Get` and `Put` must take the same time, no matter how many entries there are. The standard library has a doubly linked list, `go doc container/list`: `PushFront`, `MoveToFront`, `Back` and `Remove` take the same time for any length.

**How to check.**

```bash norun
cd ~/code/tasks && go test -race ./t05
```

<details>
<summary>Show the solution</summary>

```go norun
package t05

import "container/list"

// Cache keeps the last used values, at most size of them. Get and Put take the same time
// for 10 and for 10 million entries. It is used by one goroutine only.
type Cache[K comparable, V any] struct {
	size  int
	order *list.List // the front was used last
	at    map[K]*list.Element
}

type entry[K comparable, V any] struct {
	key   K
	value V
}

func New[K comparable, V any](size int) *Cache[K, V] {
	return &Cache[K, V]{size: size, order: list.New(), at: map[K]*list.Element{}}
}

// Get returns the value. The entry now counts as just used.
func (c *Cache[K, V]) Get(key K) (V, bool) {
	e, ok := c.at[key]
	if !ok {
		var zero V
		return zero, false
	}
	c.order.MoveToFront(e)
	return e.Value.(*entry[K, V]).value, true
}

// Put stores a value. If there's no room, the entry that hasn't been used for the longest time goes.
func (c *Cache[K, V]) Put(key K, value V) {
	if e, ok := c.at[key]; ok {
		e.Value.(*entry[K, V]).value = value
		c.order.MoveToFront(e)
		return
	}
	c.at[key] = c.order.PushFront(&entry[K, V]{key, value})
	if c.order.Len() > c.size {
		last := c.order.Back()
		c.order.Remove(last)
		delete(c.at, last.Value.(*entry[K, V]).key)
	}
}
```

- **The map** finds an entry at once, but knows no order. **The list** knows the order, but can't search. Together, each step is O(1).
- **The key is also in the list entry.** Otherwise you couldn't delete it from the map when it falls out at the back.
- **`Put` with an existing key** is a case of its own: change, move to the front, throw nothing out.
- **Several goroutines?** Then a `sync.Mutex`, also for `Get`, because `Get` changes the order. An `RWMutex` would be wrong here. That's a popular next question.

**What they look for:** that you say "map plus list" before you begin to type. More in [A cache that forgets](/programming/go/12-generics/#worked-example-a-cache-that-forgets).

</details>

## 6. The service with the leak

**Intermediate** · Concurrency faults

**Goal.** Find a race, a leak and a blind error.

**Setup.** The file `~/code/tasks/t06/task.go`:

```go norun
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
```

**Your task.** This code has been running for months. Memory rises slowly, and once a week it crashes with `concurrent map read and map write`. Repair it.

**How to check.**

```bash norun
cd ~/code/tasks && go test -race ./t06
```

<details>
<summary>Show the solution</summary>

```go norun
package t06

import (
	"context"
	"fmt"
	"sync"
	"time"
)

// Prices asks a slow supplier and remembers the answers.
type Prices struct {
	Ask   func(name string) int // takes seconds, and can't be cancelled
	mu    sync.Mutex
	known map[string]int // protected by mu
}

func NewPrices(ask func(string) int) *Prices {
	return &Prices{Ask: ask, known: map[string]int{}}
}

// Get returns a price, or an error after one second.
// An answer that comes later is still remembered. Get is called by many goroutines at once.
func (p *Prices) Get(ctx context.Context, name string) (int, error) {
	p.mu.Lock()
	v, ok := p.known[name]
	p.mu.Unlock()
	if ok {
		return v, nil
	}
	ctx, cancel := context.WithTimeout(ctx, time.Second)
	defer cancel()
	answer := make(chan int, 1) // room for one: nobody has to be there to take it
	go func() {
		v := p.Ask(name)
		p.mu.Lock()
		p.known[name] = v
		p.mu.Unlock()
		answer <- v
	}()
	select {
	case v := <-answer:
		return v, nil
	case <-ctx.Done():
		return 0, fmt.Errorf("price of %s: %w", name, ctx.Err())
	}
}
```

- **Race:** the map is read and written by many goroutines. A `sync.Mutex` around each access. The lock isn't held during `Ask`, otherwise all would wait for one slow supplier.
- **Leak:** if the second is over, nobody takes anything from `answer` any more. The goroutine stands at the sending forever, **and never gets to remembering the price**. With room for one, it can put down the answer and go on.
- **`ctx, _ =`**: the `cancel` is thrown away, so the timer lives on until its end. `go vet` reports it.
- **`errors.New("too slow")`** hides the reason. With `%w`, the caller can ask whether it was the deadline.

**What they look for:** that you start with `go vet` and `go test -race` instead of reading. More in [The most common leaks](/programming/go/25-concurrency-faults/#the-most-common-leaks).

</details>

## 7. Take an order

**Intermediate** · HTTP, JSON

**Goal.** Don't trust any input, and don't tell too much.

**Setup.** The file `~/code/tasks/t07/task.go`, shortened here:

```go norun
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
```

**Your task.** Write the handler for `POST /orders`. The comment says which answer belongs to which case.

**How to check.**

```bash norun
cd ~/code/tasks && go test -race ./t07
```

<details>
<summary>Show the solution</summary>

```go norun
package t07

import (
	"encoding/json"
	"errors"
	"io"
	"log/slog"
	"net/http"
)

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
	mux := http.NewServeMux()
	mux.HandleFunc("POST /orders", func(w http.ResponseWriter, r *http.Request) {
		var in struct {
			Item   string `json:"item"`
			Pieces int    `json:"pieces"`
		}
		dec := json.NewDecoder(http.MaxBytesReader(w, r.Body, 1000))
		dec.DisallowUnknownFields()
		err := dec.Decode(&in)
		if err == nil { // nothing may follow, and the limit counts for the whole body
			if _, err = dec.Token(); err == io.EOF {
				err = nil
			} else if err == nil {
				err = errors.New("more than one value")
			}
		}
		if err != nil {
			if _, ok := errors.AsType[*http.MaxBytesError](err); ok {
				http.Error(w, "too long", http.StatusRequestEntityTooLarge)
				return
			}
			http.Error(w, "please send JSON with item and pieces", http.StatusBadRequest)
			return
		}
		if in.Item == "" || in.Pieces < 1 || in.Pieces > 100 {
			http.Error(w, "item is needed, and pieces between 1 and 100", http.StatusBadRequest)
			return
		}
		number, err := save(in.Item, in.Pieces)
		if err != nil {
			slog.ErrorContext(r.Context(), "save order", "err", err)
			http.Error(w, "please try again later", http.StatusInternalServerError)
			return
		}
		w.Header().Set("Content-Type", "application/json")
		w.WriteHeader(http.StatusCreated)
		json.NewEncoder(w).Encode(map[string]int{"number": number})
	})
	return mux
}
```

- **`"POST /orders"`** in the pattern: the mux answers other methods with 405 by itself, with the header `Allow`.
- **`dec.Token()` after `Decode`**: `Decode` reads only one value. Without a second look, rubbish or a second order behind it would be ignored in silence.
- **`MaxBytesReader`** protects the memory. Its error has its own type, which you recognise with `errors.AsType`.
- **`DisallowUnknownFields`**: whoever writes `peices` gets an answer instead of an order with 0 pieces.
- **The inner error** goes into the log, not into the answer. There may be names of servers in it, or worse.
- **The order at the end:** header, `WriteHeader`, body. After the first byte, nothing can be changed any more.

**What they look for:** status codes that fit, and that you say what's missing for real use: login, idempotency key, timeouts of the server. More in [Read input, and don't believe it](/programming/go/30-http-servers/#read-input-and-dont-believe-it).

</details>

## 8. Try again, politely

**Intermediate** · Context, time

**Goal.** Growing pauses with chance, and three ways out.

**Setup.** The file `~/code/tasks/t08/task.go`, shortened here:

```go norun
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
```

**Your task.** Write `Retry`. The tests turn the clock by themselves, so they don't take any time.

**How to check.**

```bash norun
cd ~/code/tasks && go test -race ./t08
```

<details>
<summary>Show the solution</summary>

```go norun
package t08

import (
	"context"
	"errors"
	"fmt"
	"math/rand/v2"
	"time"
)

// ErrForever says that trying again makes no sense.
var ErrForever = errors.New("forever")

// Retry calls f until it gives no error, at most tries times.
// Before the 2nd call, it waits a random time between 0.5 and 1 second, before the 3rd between 1 and 2,
// then between 2 and 4, and so on, but never more than 10 seconds.
// It ends at once if the context ends or f returns ErrForever, wrapped or not.
// The error at the end contains the last error of f.
func Retry(ctx context.Context, tries int, f func(context.Context) error) error {
	wait := time.Second
	for try := 1; ; try++ {
		err := f(ctx)
		switch {
		case err == nil:
			return nil
		case errors.Is(err, ErrForever):
			return err
		case try >= tries:
			return fmt.Errorf("gave up after %d tries: %w", try, err)
		}
		pause := wait/2 + rand.N(wait/2)
		select {
		case <-time.After(pause):
		case <-ctx.Done():
			return fmt.Errorf("%w, last error: %w", ctx.Err(), err)
		}
		wait = min(wait*2, 10*time.Second)
	}
}
```

- **`wait/2 + rand.N(wait/2)`**: a random part ("jitter"). Without it, a thousand clients come back in the same second, and knock the server down again.
- **`select` with `ctx.Done()`** instead of `time.Sleep`. Otherwise the caller, who has long gone, waits for up to 10 seconds.
- **Two `%w` in one `Errorf`:** the caller can ask for the deadline **and** for the last reason.
- **No pause after the last try.** A classic small mistake.

**What they look for:** that you ask "may this call be repeated at all?" For a payment without a key: no. More in [Try again, but politely](/programming/go/24-patterns/#try-again-but-politely).

</details>

## 9. Not so fast

**Intermediate** · Rate limit

**Goal.** A bucket per customer, without a goroutine per customer.

**Setup.** The file `~/code/tasks/t09/task.go`, shortened here:

```go norun
// Limiter allows each customer rate requests per second on average, and up to burst at once.
type Limiter struct {
}

func NewLimiter(rate float64, burst int) *Limiter { return &Limiter{} }

// Allow reports whether the customer may send a request now. Many goroutines call it.
func (l *Limiter) Allow(customer string, now time.Time) bool { return true }

// Forget throws away customers who are as fresh as new ones, and returns how many are left.
// Without it, memory would grow forever.
func (l *Limiter) Forget(now time.Time) int { return 0 }
```

**Your task.** Write a limiter: each customer may send `rate` requests per second, and up to `burst` at once.

**How to check.**

```bash norun
cd ~/code/tasks && go test -race ./t09
```

<details>
<summary>Show the solution</summary>

```go norun
package t09

import (
	"sync"
	"time"
)

// Limiter allows each customer rate requests per second on average, and up to burst at once.
type Limiter struct {
	rate, burst float64
	mu          sync.Mutex
	buckets     map[string]*bucket // protected by mu
}

type bucket struct {
	tokens float64
	at     time.Time // when tokens was right
}

func NewLimiter(rate float64, burst int) *Limiter {
	return &Limiter{rate: rate, burst: float64(burst), buckets: map[string]*bucket{}}
}

// fill adds what has come in since the last time.
func (l *Limiter) fill(b *bucket, now time.Time) {
	b.tokens = min(l.burst, b.tokens+now.Sub(b.at).Seconds()*l.rate)
	b.at = now
}

// Allow reports whether the customer may send a request now. Many goroutines call it.
func (l *Limiter) Allow(customer string, now time.Time) bool {
	l.mu.Lock()
	defer l.mu.Unlock()
	b, ok := l.buckets[customer]
	if !ok {
		b = &bucket{l.burst, now}
		l.buckets[customer] = b
	}
	l.fill(b, now)
	if b.tokens < 1 {
		return false
	}
	b.tokens--
	return true
}

// Forget throws away customers who are as fresh as new ones, and returns how many are left.
// Without it, memory would grow forever.
func (l *Limiter) Forget(now time.Time) int {
	l.mu.Lock()
	defer l.mu.Unlock()
	for name, b := range l.buckets {
		if l.fill(b, now); b.tokens >= l.burst {
			delete(l.buckets, name)
		}
	}
	return len(l.buckets)
}
```

- **Token bucket:** each customer has a bucket with `burst` tokens, and a request takes one. With time, it fills up again.
- **Nobody needs a ticker.** It's enough to calculate at the next request what has come in since then. That's how a million customers cost nothing while they're quiet.
- **`now` as an argument** makes the tests exact and quick.
- **`Forget`**: whoever is full again is no different from a new one. Without this, an attacker with many names would fill the memory.

**What they look for:** the thought of memory, and the next question: "And with three copies of the service?" Then each allows its own share, or the count goes into Redis. More in [Speed limit](/programming/go/24-patterns/#speed-limit-so-many-per-second).

</details>

## 10. Everybody asks for the same

**Advanced** · Cache, locks

**Goal.** One loads, the others wait, and nobody blocks foreign keys.

**Setup.** The file `~/code/tasks/t10/task.go`, shortened here:

```go norun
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
```

**Your task.** A cache entry has expired, and in the same moment, 100 requests want it. Write `Once` so that only one of them loads.

**How to check.**

```bash norun
cd ~/code/tasks && go test -race ./t10
```

<details>
<summary>Show the solution</summary>

```go norun
package t10

import (
	"sync"
	"time"
)

// Once keeps the result of load for a while. If many ask for the same key at the same time and it
// isn't there, load runs only once, and all get its result. Other keys don't have to wait for it.
// Errors are handed to all who are waiting, but not kept.
type Once struct {
	load func(key string) (string, error)
	keep time.Duration

	mu    sync.Mutex
	calls map[string]*call // protected by mu
}

// call is one run of load. value, err and until are written before done is closed, and never after.
type call struct {
	done  chan struct{}
	value string
	err   error
	until time.Time
}

func New(keep time.Duration, load func(string) (string, error)) *Once {
	return &Once{load: load, keep: keep, calls: map[string]*call{}}
}

func (o *Once) Get(key string) (string, error) {
	o.mu.Lock()
	c, ok := o.calls[key]
	if ok {
		select {
		case <-c.done:
			ok = c.err == nil && time.Now().Before(c.until) // finished: still good?
		default: // somebody is on the way
		}
	}
	if ok {
		o.mu.Unlock()
		<-c.done
		return c.value, c.err
	}
	c = &call{done: make(chan struct{})}
	o.calls[key] = c
	o.mu.Unlock() // never load with the lock in the hand

	c.value, c.err = o.load(key)
	c.until = time.Now().Add(o.keep)
	close(c.done)
	return c.value, c.err
}
```

- **The call is put into the map before it's finished.** Whoever comes later finds it and waits at `done`. `close` wakes all at once.
- **The lock is let go before loading.** That's the heart of it. With `defer o.mu.Unlock()`, all other keys would have to wait for the slow one.
- **No lock when reading `c.value`:** it's written before `close(done)` and read after `<-done`. The channel makes the order that the memory model demands.
- **Errors aren't kept:** a finished call with an error counts as "not there".
- **What is missing:** expired entries are only replaced, never deleted. With many different keys, memory grows forever. Say so, and add a `Forget`, as in "Not so fast".

**What they look for:** that you say what happens if `load` panics (all wait forever; the cure is `c.err = errors.New("load has panicked")` before the call and `defer close(c.done)`, because with the `defer` alone, those who wait would get an empty value without an error), and that you know `golang.org/x/sync/singleflight`. More in [Ask once for all](/programming/go/24-patterns/#ask-once-for-all).

</details>

## 11. The last guest gets their coffee

**Advanced** · HTTP server, shutdown

**Goal.** A clean end.

**Setup.** The file `~/code/tasks/t11/task.go`:

```go norun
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
```

**Your task.** At each deployment, some customers get an error. `Serve` is to blame. The code looks almost right. (`BaseContext` gives the context from which the context of each request is made.)

**How to check.**

```bash norun
cd ~/code/tasks && go test -race ./t11
```

<details>
<summary>Show the solution</summary>

```go norun
package t11

import (
	"context"
	"errors"
	"net"
	"net/http"
	"time"
)

// Serve answers requests until ctx ends. Then it takes no new ones, but lets those that are running
// come to their end, for at most 5 seconds. A clean end gives no error.
func Serve(ctx context.Context, l net.Listener, h http.Handler) error {
	srv := &http.Server{Handler: h, ReadHeaderTimeout: 5 * time.Second,
		BaseContext: func(net.Listener) context.Context { return context.WithoutCancel(ctx) }}
	failed := make(chan error, 1)
	go func() { failed <- srv.Serve(l) }()

	select {
	case err := <-failed:
		return err // it couldn't even start
	case <-ctx.Done():
	}
	last, cancel := context.WithTimeout(context.WithoutCancel(ctx), 5*time.Second)
	defer cancel()
	err := srv.Shutdown(last) // returns only when all are finished
	if err != nil {
		srv.Close()
	}
	if e := <-failed; !errors.Is(e, http.ErrServerClosed) {
		err = errors.Join(err, e)
	}
	return err
}
```

- **`Serve` returns at once** when `Shutdown` is called, with `ErrServerClosed`. The real waiting is done by `Shutdown`. Whoever returns after `Serve` ends the program in the middle of the requests.
- **`Shutdown(ctx)` with a context that has ended** doesn't wait at all. It needs one of its own, with 5 seconds.
- **`BaseContext`** hands the ended context to all requests, so they're cancelled at once. `context.WithoutCancel` keeps the values and lets go of the end.
- **`ErrServerClosed`** is the normal end, and no error for the caller.

**What they look for:** what's still missing around it: report "not ready" first, and wait a few seconds, until the balancer has noticed. More in [Close without throwing anybody out](/programming/go/30-http-servers/#close-without-throwing-anybody-out).

</details>

## 12. A hundred times faster

**Advanced** · Allocations

**Goal.** Measure, find, change, measure.

**Setup.** The file `~/code/tasks/t12/task.go`:

```go norun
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
```

**Your task.** `Slug` works, but the profile shows it at the top. Make it need at most 2 allocations. First measure: `go test -bench . ./t12`.

**How to check.**

```bash norun
cd ~/code/tasks && go test -race ./t12
```

<details>
<summary>Show the solution</summary>

```go norun
package t12

import "strings"

// Slug turns a title into a piece of an address: "Crème & Cake, 2 pieces" becomes "cr-me-cake-2-pieces".
// Letters a to z and digits stay, everything else becomes one minus sign, none at the ends.
func Slug(title string) string {
	var out strings.Builder
	out.Grow(len(title))
	gap := false
	for i := range len(title) {
		c := title[i]
		if 'A' <= c && c <= 'Z' {
			c += 'a' - 'A'
		}
		if (c < 'a' || c > 'z') && (c < '0' || c > '9') {
			gap = true
			continue
		}
		if gap && out.Len() > 0 {
			out.WriteByte('-')
		}
		gap = false
		out.WriteByte(c)
	}
	return out.String()
}
```

- **The regular expression is translated anew for each letter.** This alone is most of the time. If you need one, then once, as a package variable.
- **`out = out + ...`** copies everything each time. With `strings.Builder` and `Grow`, there's exactly one allocation.
- **`Sprintf` for one letter** is comfortable and expensive.
- **Bytes instead of runes** are possible here, because only ASCII stays. Each byte of an `è` is "something else", and several in a row give one minus sign. One difference remains: `strings.ToLower` made an `i` of the Turkish `İ`, so `İstanbul` was `istanbul` and is `stanbul` now. Say that aloud, and ask if it matters: old addresses would change.
- **The result here:** from 299 microseconds and 3300 allocations to 0.9 microseconds and one.

**What they look for:** that you measure before and after, and that the tests for the behaviour stay green. And the question back: "How often is it called?" If the answer is ten times a day, the slow one was good enough. More in [Count, then save](/programming/go/36-memory/#count-then-save).

</details>

## 13. Make it so

**Advanced** · Controllers

**Goal.** Compare states, may be repeated, never deletes by mistake.

**Setup.** The file `~/code/tasks/t13/task.go`, shortened here:

```go norun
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
```

**Your task.** Write `Reconcile`, the heart of a controller, without Kubernetes.

**How to check.**

```bash norun
cd ~/code/tasks && go test -race ./t13
```

<details>
<summary>Show the solution</summary>

```go norun
package t13

import (
	"context"
	"errors"
	"fmt"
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
	is, err := c.List(ctx)
	if err != nil {
		return fmt.Errorf("list tills: %w", err) // never go on with an empty list!
	}
	var errs []error
	for name, image := range want {
		old, there := is[name]
		switch {
		case !there:
			err = c.Create(ctx, name, image)
			if errors.Is(err, ErrExists) { // somebody was quicker, but perhaps with another image
				err = c.Update(ctx, name, image)
			}
		case old != image:
			err = c.Update(ctx, name, image)
		default:
			continue
		}
		if err != nil {
			errs = append(errs, fmt.Errorf("till %s: %w", name, err))
		}
	}
	for name := range is {
		if _, wanted := want[name]; wanted {
			continue
		}
		if err := c.Delete(ctx, name); err != nil && !errors.Is(err, ErrNotFound) {
			errs = append(errs, fmt.Errorf("till %s: %w", name, err))
		}
	}
	return errors.Join(errs...)
}
```

- **If the list can't be read, stop at once.** Whoever goes on with an empty list creates everything anew, or, the other way round, deletes everything. The most expensive line of this task.
- **`ErrExists` and `ErrNotFound`** aren't failures but news: somebody was quicker. After `ErrExists`, bring it up to date.
- **`errors.Join`**: one broken till must not hold up the others.
- **Nothing to do? Then no writing.** Otherwise each round triggers the next one.

**What they look for:** the words "idempotent" and "state, not events", and your thought about a mass deletion: many real controllers stop if they'd suddenly have to delete more than, say, half. More in [The loop](/programming/go/48-controllers/#the-loop).

</details>

## 14. After the power cut

**Advanced** · Binary data, durability

**Goal.** Read what's good, and know where it ends.

**Setup.** The file `~/code/tasks/t14/task.go`, shortened here:

```go norun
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
```

**Your task.** Write `Append` and `Read` for a journal. The tests cut it off after each single byte, and break each byte of the last record.

**How to check.**

```bash norun
cd ~/code/tasks && go test -race ./t14
```

<details>
<summary>Show the solution</summary>

```go norun
package t14

import (
	"bufio"
	"encoding/binary"
	"errors"
	"fmt"
	"hash/crc32"
	"io"
)

// A journal consists of records: 4 bytes length (big endian), 4 bytes check sum (CRC-32, IEEE)
// of length and content, then the content. After a power cut, the last record may be half or broken.

// maxLen is the longest content that is allowed.
const maxLen = 1 << 20

// checksum covers the length too. Otherwise eight zeros would be a valid empty record.
func checksum(length, content []byte) uint32 {
	return crc32.Update(crc32.ChecksumIEEE(length), crc32.IEEETable, content)
}

// Append writes one record.
func Append(w io.Writer, content []byte) error {
	if len(content) > maxLen {
		return fmt.Errorf("%d bytes are too long", len(content))
	}
	rec := make([]byte, 0, 8+len(content))
	rec = binary.BigEndian.AppendUint32(rec, uint32(len(content)))
	rec = binary.BigEndian.AppendUint32(rec, checksum(rec, content))
	_, err := w.Write(append(rec, content...)) // everything in one go
	return err
}

// Read returns all good records from the beginning, and the number of bytes that they take up,
// so that the caller can cut the file there. It stops at the first record that is half or broken;
// this is no error. A real error when reading is returned.
func Read(r io.Reader) (records [][]byte, good int64, err error) {
	br := bufio.NewReader(r)
	for {
		var head [8]byte
		if _, err := io.ReadFull(br, head[:]); err != nil {
			return records, good, realError(err)
		}
		n := binary.BigEndian.Uint32(head[:4])
		if n > maxLen { // check before allocating
			return records, good, nil
		}
		content := make([]byte, n)
		if _, err := io.ReadFull(br, content); err != nil {
			return records, good, realError(err)
		}
		if checksum(head[:4], content) != binary.BigEndian.Uint32(head[4:]) {
			return records, good, nil
		}
		records = append(records, content)
		good += int64(len(head)) + int64(n)
	}
}

// realError hides the two errors that only mean "here it ends".
func realError(err error) error {
	if errors.Is(err, io.EOF) || errors.Is(err, io.ErrUnexpectedEOF) {
		return nil
	}
	return err
}
```

- **`io.ReadFull`** instead of `Read`, because a single `Read` may give less than you asked for.
- **Check the length before `make`.** A broken length of 4 GB would otherwise tear down the program.
- **The check sum** tells a half written record from a good one, even if the length happens to be right.
- **Why does it also cover the length?** After a power cut, the end of a file is often full of zeros. With a sum over the content only, eight zeros would be a valid empty record: length 0, and the CRC-32 of nothing is 0.
- **`good`** is the place where the caller cuts the file (`Truncate`) before writing on. Otherwise new records would stand behind the rubbish, and be lost at the next reading.
- **"Here it ends" and "the disk is broken"** are different things. Only the first may stay silent.

**What they look for:** the next question, "is it safe now?" Only with `f.Sync()` after `Append`, and an answer to what a broken record in the **middle** means. More in [Pull the plug at every byte](/programming/go/41-storage-engine/#step-3-pull-the-plug-at-every-byte).

</details>

## After the tasks

Clean up with `bash ~/learn/labs/programming/go/96-interview-tasks/teardown.sh`. It deletes your solutions as well, so copy away what you want to keep.

If you want more, change the rules, as interviewers like to do:

- Task 1: the log doesn't fit into memory, and neither do the addresses.
- Task 5: entries also expire after ten minutes.
- Task 9: the limit counts for all copies of the service together.
- Task 13: want comes from a file in Git, and somebody has emptied it by mistake.
- Task 14: a second program reads the journal while the first one is writing.

```next
An hour later, the woman closes your laptop. You've done four of the fourteen. In one, you got stuck, said so, and wrote a test to find out more. "That one was the best," she says, and holds out her hand.
In the evening, all of them sit in the Blue Cup: Mira, Lena, Tom, Jón with a tray, Pétur with the broom, and Þórdís on the screen from Reykjavík. On the first evening, you wrote a program with a single line. Everything after that was the same thing: small parts that you understand, put together. Go on building.
/programming/go/99-cheat-sheet/ | Cheat sheet: the most useful lines of all pages
```
