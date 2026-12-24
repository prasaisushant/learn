---
title: A message queue
description: Orders that wait for the kitchen. At most once, at least once and the truth about exactly once, leases, retries, dead letters, the outbox pattern, and what Kafka does differently.
sidebar:
  label: A message queue
  order: 42
---

*Tested with Go 1.27.5 and SQLite (modernc.org/sqlite) on Linux (x86-64). Time: about 3 hours.*

```story
Saturday, market day. 900 orders in one hour, and the kitchen can manage 200. The web shop waits for the kitchen, the guests wait for the web shop. At 11, everything stands still.
"Put the orders on a list," says Lena, "and the bakers take them from there." Everybody breathes again. The web shop says "thank you" in ten milliseconds.
At 11:40, baker Jón takes an order, puts a cake into the oven, feels sick and goes home. Is the order done? The list says: taken. The guest waits until one o'clock and cries, because it was the cake for her daughter's birthday.
On the following Saturday, you do it differently. A baker crosses the order out only when the cake is ready. This time Jón comes back from the toilet and sees that somebody else is already baking his cake. Now there are two.
```

```guess
? Is there a queue that delivers each message **exactly once**, guaranteed, also if computers and networks fail?
- Yes, with the right setting
+ No, no queue can do that alone
- Yes, but only expensive ones
! If the "I'm done" of the baker gets lost, the queue doesn't know whether the cake is ready. It can only choose: deliver again (perhaps twice) or not (perhaps never). "Exactly once" only arises when the **receiver** notices repetitions. This is the most important sentence in this lesson.
```

## The basics first

A **message queue** stands between two programs. One puts messages in, the other takes them out when it has time.

```scene
title The life of an order
s phone 0,0.6 "web shop" "puts in"
q list 50,0.6 "queue" "keeps"
b person 100,0.6 "baker" "takes out"
step The web shop puts the order in and is finished. It doesn't wait for the kitchen. | s>q "order 17" blue | hi s
step The baker takes it. The queue does not delete it but lends it, for 10 minutes. | q>b "order 17, for 10 min" orange | hi q
step The cake is ready. Only now does the baker confirm, and the queue forgets the order. | b>q "17 done" green | hi b
step If no confirmation comes within 10 minutes, the next baker gets the order. | q>b "order 17, second try" red | hi q
```

- **Decoupling**: the shop works on, even if the kitchen is closed.
- **Smoothing**: 900 in one hour become 200 per hour, for a few hours longer.
- **Acknowledgement** ("ack"): "I'm done with it". Until then, the message only counts as **lent** (in the trade: a *lease*, or *visibility timeout*).

And there are only three possible promises:

| | How | What can happen |
| --- | --- | --- |
| **At most once** | cross out first, then bake | lost cakes |
| **At least once** | bake first, then cross out | double cakes |
| **Effectively once** | at least once, **and** the baker recognises repetitions | nothing |

:::tip[First visit?]
Step 1 and the worked example (outbox and inbox) are what you need daily, whatever the queue is called. Steps 2 to 4 show how it looks inside.
:::

## Why this matters

Payment, sending mail, making pictures, invoices, CI jobs: nearly every larger system has a queue in it. SQS, RabbitMQ, NATS, Kafka, Redis Streams, Pub/Sub have different names, but all have the same questions. And almost all of their incidents are of one of four kinds: messages twice, messages lost, one poisoned message that blocks everything, or a queue that grows and grows.

## Objectives

After this lesson you can:

- choose between "perhaps lost" and "perhaps twice", and justify it
- build a queue with leases, retries, delays and dead letters
- make a receiver so that repetitions do no harm
- pass on a change between two databases safely, without a common transaction
- explain the difference between a queue and a log like Kafka
- say from three numbers whether a queue is healthy

## Prerequisites

- [Databases](/programming/go/32-databases/): transactions
- [Patterns](/programming/go/24-patterns/): retries with pauses
- [A storage engine](/programming/go/41-storage-engine/): the log
- [Concurrency faults](/programming/go/25-concurrency-faults/): `synctest`

## Mental model

```mermaid
stateDiagram-v2
  [*] --> waiting: Publish
  waiting --> lent: Receive
  lent --> [*]: Ack
  lent --> waiting: lease over, or Nack (with a pause)
  lent --> dead: too many tries
```

## Step 1: feel the three promises

A simulation. A baker works through 1000 orders, and with a small probability, the baker drops out **after any step**. Then the next one comes, and looks at the list.

```go title="once/main.go"
package main

import (
	"errors"
	"fmt"
	"math/rand/v2"
)

var errSick = errors.New("the baker is sick")

type world struct {
	rnd   *rand.Rand
	open  []int       // the list of orders
	cakes map[int]int // order: number of cakes
	notes map[int]bool
}

func (w *world) perhapsSick() error {
	if w.rnd.IntN(100) < 5 {
		return errSick
	}
	return nil
}

func (w *world) crossOut()   { w.open = w.open[1:] }
func (w *world) bake(id int) { w.cakes[id]++ }

func atMostOnce(w *world, id int) error {
	w.crossOut()
	if err := w.perhapsSick(); err != nil {
		return err // crossed out, but no cake
	}
	w.bake(id)
	return w.perhapsSick()
}

func atLeastOnce(w *world, id int) error {
	w.bake(id)
	if err := w.perhapsSick(); err != nil {
		return err // cake there, but not crossed out
	}
	w.crossOut()
	return w.perhapsSick()
}

func effectivelyOnce(w *world, id int) error {
	if !w.notes[id] { // baked already?
		w.bake(id)         // cake and note at the same moment,
		w.notes[id] = true // nothing can come in between
	}
	if err := w.perhapsSick(); err != nil {
		return err
	}
	w.crossOut()
	return w.perhapsSick()
}

func main() {
	for _, way := range []struct {
		name string
		work func(*world, int) error
	}{
		{"cross out first", atMostOnce},
		{"bake first", atLeastOnce},
		{"bake first, with notes", effectivelyOnce},
	} {
		w := &world{rnd: rand.New(rand.NewPCG(1, 2)), cakes: map[int]int{}, notes: map[int]bool{}}
		for id := range 1000 {
			w.open = append(w.open, id)
		}
		sick := 0
		for len(w.open) > 0 {
			if err := way.work(w, w.open[0]); err != nil {
				sick++ // the next baker comes and looks at the list
			}
		}
		lost, double := 0, 0
		for id := range 1000 {
			switch {
			case w.cakes[id] == 0:
				lost++
			case w.cakes[id] > 1:
				double++
			}
		}
		fmt.Printf("%-23s %3d times sick, %2d lost, %2d double\n", way.name, sick, lost, double)
	}
}
```

```text
cross out first         100 times sick, 51 lost,  0 double
bake first              103 times sick,  0 lost, 48 double
bake first, with notes  103 times sick,  0 lost,  0 double
```

The third way delivers messages twice as well. But the baker looks at their notes: "17? I have already baked that." The decisive point is the line where cake and note happen **at the same moment**. In a database, that's **one transaction**. If a crash could come between the two, everything would start again from the beginning.

A thing that may be done twice without harm is called **idempotent**. You know the word from [HTTP clients](/programming/go/29-http-clients/).

## Step 2: the queue

Each message has a time from which it's **visible**. That's the whole trick:

- fresh message: visible at once
- lent: visible again when the lease ends
- to be tried again later: visible in 10 seconds

So the queue needs only one question: "which message is visible first?" For this, there is the **heap**: a list which always keeps its smallest element in front. Adding and removing costs only a few steps, even with a million elements. The standard library has it ready in `container/heap`. You say how to compare, and it does the rest. (This heap has nothing to do with the [heap of the memory](/programming/go/36-memory/), only the name.)

How can a list keep its smallest in front without being sorted? Think of it as a tree in which only one rule holds: **nobody is larger than those below them.** Then the smallest must be at the top.

```scene
title A new message climbs up
a clock 50,0 "8:01" "the first"
b clock 20,1 "8:05" ""
c clock 80,1 "8:03" ""
d clock 5,2 "8:09" ""
e clock 38,2 "8:02" "new"
step The new one, 8:02, is put at the free place at the end. | | hi e
step It's earlier than the one above it, 8:05. So they change places. | e>b "change" orange | hi e,b
step Now it stands below 8:01. That one is earlier, so the climbing ends. | b>a "stop" green | hi b
```

With each step, half of the tree is out of the question. A million messages are only 20 floors, so at most 20 swaps. In memory, it's a simple slice: those below place `i` stand at `2i+1` and `2i+2`.

```bash
mkdir -p ~/code/mq && cd ~/code/mq
go mod init example.com/mq
```

```go title="mq/heap.go"
package mq

import "time"

type item struct {
	msg     Message
	visible time.Time // from now on, somebody may take it
	seq     int       // order of arrival, if visible is equal
	pos     int       // place in the heap
}

// byTime fulfils heap.Interface. The first element is visible first.
type byTime []*item

func (h byTime) Len() int { return len(h) }
func (h byTime) Less(i, j int) bool {
	if !h[i].visible.Equal(h[j].visible) {
		return h[i].visible.Before(h[j].visible)
	}
	return h[i].seq < h[j].seq
}
func (h byTime) Swap(i, j int) {
	h[i], h[j] = h[j], h[i]
	h[i].pos, h[j].pos = i, j
}
func (h *byTime) Push(x any) {
	it := x.(*item)
	it.pos = len(*h)
	*h = append(*h, it)
}
func (h *byTime) Pop() any {
	old := *h
	it := old[len(old)-1]
	*h = old[:len(old)-1]
	return it
}
```

You write these five methods, but **never call them yourself**. The package does: `heap.Push(&q.heap, it)` puts one in and lets it climb, `heap.Fix` moves one whose time has changed, `heap.Remove` takes one out. And why does `Pop` take the **last** element and not the first? Because the package has already swapped the smallest one to the end before it calls it.

```go title="mq/mq.go"
// Package mq is a small message queue with leases.
// Each message is delivered at least once.
package mq

import (
	"container/heap"
	"context"
	"errors"
	"sync"
	"time"
)

var (
	ErrFull  = errors.New("mq: queue is full")
	ErrStale = errors.New("mq: lease is over, somebody else has the message")
)

type Message struct {
	ID   string
	Body []byte
	Try  int // 1 at the first delivery
}

type Config struct {
	Lease    time.Duration               // so long may one work on a message
	MaxTries int                         // then it goes to the dead letters
	MaxSize  int                         // more are refused
	Pause    func(try int) time.Duration // before the next try after Nack
}

type Queue struct {
	cfg Config

	mu    sync.Mutex
	heap  byTime
	byID  map[string]*item
	seq   int
	dead  []Message
	event chan struct{} // closed and replaced when something changes
}

func New(cfg Config) *Queue {
	return &Queue{cfg: cfg, byID: map[string]*item{}, event: make(chan struct{})}
}

// Publish puts a message in. An ID that is still in the queue
// is ignored: the sender has only repeated itself.
func (q *Queue) Publish(id string, body []byte) error {
	q.mu.Lock()
	defer q.mu.Unlock()
	if q.byID[id] != nil {
		return nil
	}
	if len(q.heap) >= q.cfg.MaxSize {
		return ErrFull
	}
	q.seq++
	it := &item{msg: Message{ID: id, Body: body}, visible: time.Now(), seq: q.seq}
	q.byID[id] = it
	heap.Push(&q.heap, it)
	q.wakeAll()
	return nil
}

func (q *Queue) wakeAll() {
	close(q.event)
	q.event = make(chan struct{})
}

// Receive waits for a message and lends it to the caller.
func (q *Queue) Receive(ctx context.Context) (Message, error) {
	for {
		q.mu.Lock()
		msg, ok, wait := q.take(time.Now())
		event := q.event
		q.mu.Unlock()
		if ok {
			return msg, nil
		}
		timer := time.NewTimer(wait)
		select {
		case <-event: // something new
		case <-timer.C: // a lease or a pause is over
		case <-ctx.Done():
			timer.Stop()
			return Message{}, ctx.Err()
		}
		timer.Stop()
	}
}

// take lends the next visible message, or says how long to wait.
func (q *Queue) take(now time.Time) (msg Message, ok bool, wait time.Duration) {
	for len(q.heap) > 0 {
		it := q.heap[0]
		if it.visible.After(now) {
			return Message{}, false, it.visible.Sub(now)
		}
		if it.msg.Try >= q.cfg.MaxTries {
			q.remove(it)
			q.dead = append(q.dead, it.msg)
			continue
		}
		it.msg.Try++
		it.visible = now.Add(q.cfg.Lease)
		heap.Fix(&q.heap, it.pos) // it has a new time: move it to its place
		return it.msg, true, 0
	}
	return Message{}, false, time.Hour
}

func (q *Queue) remove(it *item) {
	heap.Remove(&q.heap, it.pos)
	delete(q.byID, it.msg.ID)
}

// lent finds a message that this receiver still holds.
func (q *Queue) lent(m Message) (*item, error) {
	it := q.byID[m.ID]
	if it == nil || it.msg.Try != m.Try || !time.Now().Before(it.visible) {
		return nil, ErrStale
	}
	return it, nil
}

// Ack says: done. The queue forgets the message.
func (q *Queue) Ack(m Message) error {
	q.mu.Lock()
	defer q.mu.Unlock()
	it, err := q.lent(m)
	if err != nil {
		return err
	}
	q.remove(it)
	return nil
}

// Nack says: it didn't work, try again after a pause.
func (q *Queue) Nack(m Message) error {
	q.mu.Lock()
	defer q.mu.Unlock()
	it, err := q.lent(m)
	if err != nil {
		return err
	}
	it.visible = time.Now().Add(q.cfg.Pause(it.msg.Try))
	heap.Fix(&q.heap, it.pos)
	q.wakeAll()
	return nil
}

// Extend renews the lease: "I'm still working on it."
func (q *Queue) Extend(m Message) error {
	q.mu.Lock()
	defer q.mu.Unlock()
	it, err := q.lent(m)
	if err != nil {
		return err
	}
	it.visible = time.Now().Add(q.cfg.Lease)
	heap.Fix(&q.heap, it.pos)
	return nil
}

// Dead returns the messages that nobody could process.
func (q *Queue) Dead() []Message {
	q.mu.Lock()
	defer q.mu.Unlock()
	return append([]Message(nil), q.dead...)
}

// Len counts everything that is not done yet, lent ones as well.
func (q *Queue) Len() int {
	q.mu.Lock()
	defer q.mu.Unlock()
	return len(q.heap)
}
```

Three places are worth a second look.

**`lent` compares the number of the try.** Baker Jón gets order 17 (try 1), sleeps for 11 minutes, and in the meantime, somebody else has it (try 2). If Jón says "17 done" now, he must not cross out the work of the other. Number 1 is not number 2: `ErrStale`. Such a number that grows with each new owner is called a **fencing token**. You'll meet it again in [lesson 45](/programming/go/45-job-scheduler/).

**`event` is a channel that is closed.** Closing wakes up **all** who are waiting. Then a new one is made. Each one takes the current channel **under the same lock** under which they looked and found nothing. So nothing can slip through between looking and waiting.

**`MaxSize`.** A queue without a limit isn't generous. It only moves the crash to the time when the memory is full. `ErrFull` is honest: the shop can say "please try again in 10 minutes".

## Step 3: test time without waiting

Leases of 10 minutes, pauses, waiting: with [`synctest`](/programming/go/25-concurrency-faults/), all this takes no time at all.

```go title="mq/mq_test.go"
package mq

import (
	"context"
	"errors"
	"fmt"
	"sync"
	"testing"
	"testing/synctest"
	"time"
)

func newQueue() *Queue {
	return New(Config{
		Lease:    10 * time.Minute,
		MaxTries: 3,
		MaxSize:  1000,
		Pause:    func(try int) time.Duration { return time.Duration(try) * time.Second },
	})
}

func receive(t *testing.T, q *Queue) Message {
	t.Helper()
	m, err := q.Receive(t.Context())
	if err != nil {
		t.Fatal(err)
	}
	return m
}

func TestSickBaker(t *testing.T) {
	synctest.Test(t, func(t *testing.T) {
		q := newQueue()
		q.Publish("17", []byte("cake"))
		start := time.Now()
		jon := receive(t, q) // Jón takes it and goes to sleep

		other := receive(t, q) // waits until the lease is over
		if d := time.Since(start); d != 10*time.Minute {
			t.Errorf("second delivery after %v", d)
		}
		if other.ID != "17" || other.Try != 2 {
			t.Errorf("got %+v", other)
		}
		if err := q.Ack(jon); !errors.Is(err, ErrStale) {
			t.Errorf("Jón crosses out foreign work: %v", err)
		}
		if err := q.Ack(other); err != nil {
			t.Error(err)
		}
		if q.Len() != 0 {
			t.Error("not empty")
		}
	})
}

func TestSlowWorkIsExtended(t *testing.T) {
	synctest.Test(t, func(t *testing.T) {
		q := newQueue()
		q.Publish("wedding cake", nil)
		m := receive(t, q)
		for range 6 { // an hour of work, with a sign of life every 9 minutes
			time.Sleep(9 * time.Minute)
			if err := q.Extend(m); err != nil {
				t.Fatal(err)
			}
		}
		if err := q.Ack(m); err != nil {
			t.Error(err)
		}
	})
}

func TestPoisonedMessage(t *testing.T) {
	synctest.Test(t, func(t *testing.T) {
		q := newQueue()
		q.Publish("poison", nil)
		q.Publish("good", nil)
		var seen []string
		for len(q.Dead()) == 0 {
			ctx, cancel := context.WithTimeout(t.Context(), time.Minute)
			m, err := q.Receive(ctx)
			cancel()
			if err != nil {
				break
			}
			seen = append(seen, fmt.Sprint(m.ID, m.Try))
			if m.ID == "poison" {
				q.Nack(m)
				continue
			}
			q.Ack(m)
		}
		if got := fmt.Sprint(seen); got != "[poison1 good1 poison2 poison3]" {
			t.Error(got)
		}
		if d := q.Dead(); len(d) != 1 || d[0].ID != "poison" {
			t.Errorf("dead: %v", d)
		}
	})
}

func TestManyWorkers(t *testing.T) {
	synctest.Test(t, func(t *testing.T) {
		q := newQueue()
		ctx, cancel := context.WithCancel(t.Context())
		var mu sync.Mutex
		done := map[string]int{}
		var wg sync.WaitGroup
		for range 20 {
			wg.Go(func() {
				for {
					m, err := q.Receive(ctx)
					if err != nil {
						return
					}
					mu.Lock()
					done[m.ID]++
					mu.Unlock()
					q.Ack(m)
				}
			})
		}
		for i := range 500 {
			if err := q.Publish(fmt.Sprint(i), nil); err != nil {
				t.Error(err)
			}
		}
		synctest.Wait()
		cancel()
		wg.Wait()
		if len(done) != 500 || q.Len() != 0 {
			t.Errorf("%d done, %d left", len(done), q.Len())
		}
	})
}

func TestFullAndRepeated(t *testing.T) {
	q := New(Config{MaxSize: 1, MaxTries: 1})
	if err := errors.Join(q.Publish("a", nil), q.Publish("a", nil)); err != nil {
		t.Error("the same one again must be fine:", err)
	}
	if err := q.Publish("b", nil); !errors.Is(err, ErrFull) {
		t.Error(err)
	}
}
```

```bash
cd ~/code/mq
go vet . && go test -race -v . | grep -E '^(---|ok|FAIL)'
```

```text title="Example run"
--- PASS: TestSickBaker (0.00s)
--- PASS: TestSlowWorkIsExtended (0.00s)
--- PASS: TestPoisonedMessage (0.00s)
--- PASS: TestManyWorkers (0.01s)
--- PASS: TestFullAndRepeated (0.00s)
ok  	example.com/mq	1.025s
```

An hour of baking and several leases, in some milliseconds.

**The poisoned message** deserves its test. One order contains a character that makes the baker's program crash. Without `MaxTries`, it comes back for ever, blocks one worker after the other, and in the worst case the whole queue. After three tries, it goes to the **dead letters** (dead letter queue, DLQ), where a human looks at it. And while it's pausing, `good` overtakes it: with retries, there is **no fixed order** any more.

## Step 4: do not forget at a restart

Our queue lives in memory. In the [last lesson](/programming/go/41-storage-engine/), you built what is missing: a log. Only two kinds of entries are necessary, "came in" and "done":

```go title="mq/log.go"
package mq

import (
	"bufio"
	"encoding/json"
	"fmt"
	"io"
	"os"
	"sync"
)

type entry struct {
	Op   string `json:"op"` // "in" or "done"
	ID   string `json:"id"`
	Body []byte `json:"body,omitempty"`
}

// A Log remembers which messages are not done yet.
type Log struct {
	mu  sync.Mutex
	f   *os.File
	end int64
	err error // set after a failed write: from then on, nothing is accepted
}

// OpenLog reads the file and calls open for every message that is not done.
func OpenLog(path string, open func(id string, body []byte) error) (*Log, error) {
	f, err := os.OpenFile(path, os.O_CREATE|os.O_RDWR, 0o644)
	if err != nil {
		return nil, err
	}
	l := &Log{f: f}
	var order []string
	bodies := map[string][]byte{}
	r := bufio.NewReader(f)
	for {
		line, err := r.ReadBytes('\n')
		if err == io.EOF {
			break // a line without an end is torn: it was never confirmed
		}
		var e entry
		if err == nil {
			err = json.Unmarshal(line, &e)
		}
		if err != nil {
			f.Close()
			return nil, err
		}
		if e.Op == "in" {
			order = append(order, e.ID)
			bodies[e.ID] = e.Body
		} else {
			delete(bodies, e.ID)
		}
		l.end += int64(len(line))
	}
	for _, id := range order {
		if body, ok := bodies[id]; ok {
			delete(bodies, id) // the same ID may have come twice
			if err := open(id, body); err != nil {
				f.Close()
				return nil, err
			}
		}
	}
	return l, f.Truncate(l.end)
}

func (l *Log) In(id string, body []byte) error { return l.write(entry{"in", id, body}) }
func (l *Log) Done(id string) error            { return l.write(entry{Op: "done", ID: id}) }

func (l *Log) write(e entry) error {
	b, err := json.Marshal(e)
	if err != nil {
		return err
	}
	l.mu.Lock()
	defer l.mu.Unlock()
	if l.err != nil {
		return l.err
	}
	n, err := l.f.WriteAt(append(b, '\n'), l.end)
	if err == nil {
		err = l.f.Sync()
	}
	if err != nil {
		l.err = fmt.Errorf("log can't be used since a failed write: %w", err)
		return l.err
	}
	l.end += int64(n)
	return nil
}
```

After a failed write or `Sync`, nobody knows what is on the disk. So the log takes nothing more, until a restart has read it again. You know this rule from the last lesson. Three other things from there are left out here to keep it short: the check sum, the lock against a second program, and `syncDir` for a new file. For real use, take the log from lesson 41.

And in front of it a service that others can reach. Three commands over HTTP (`Nack`, `Extend` and `Dead` are left for you), everything else you know:

```go title="mq/cmd/mqd/main.go"
// Command mqd offers a durable queue over HTTP, only on this computer.
package main

import (
	"context"
	"encoding/json"
	"errors"
	"io"
	"log"
	"net/http"
	"os"
	"sync"
	"time"

	"example.com/mq"
)

func main() {
	q := mq.New(mq.Config{
		Lease: 2 * time.Second, MaxTries: 5, MaxSize: 100_000,
		Pause: func(try int) time.Duration { return time.Duration(try) * time.Second },
	})
	journal, err := mq.OpenLog(os.Args[1], q.Publish)
	if err != nil {
		log.Fatal(err)
	}
	log.Println("open messages:", q.Len())

	var taking sync.Mutex // log and queue must agree, also with the same ID twice at once
	mux := http.NewServeMux()
	mux.HandleFunc("PUT /messages/{id}", func(w http.ResponseWriter, r *http.Request) {
		body, err := io.ReadAll(http.MaxBytesReader(w, r.Body, 256<<10))
		if err != nil {
			http.Error(w, "message too large", http.StatusRequestEntityTooLarge)
			return
		}
		id := r.PathValue("id")
		taking.Lock()
		defer taking.Unlock()
		if err = journal.In(id, body); err == nil { // first the disk, then the queue
			err = q.Publish(id, body)
		}
		if errors.Is(err, mq.ErrFull) {
			journal.Done(id) // refused, so it must not come back after a restart
			w.Header().Set("Retry-After", "10")
			http.Error(w, "full", http.StatusTooManyRequests)
			return
		}
		if err != nil {
			log.Println("publish:", err)
			http.Error(w, "not stored", http.StatusInternalServerError)
			return
		}
		w.WriteHeader(http.StatusCreated)
	})
	mux.HandleFunc("POST /lease", func(w http.ResponseWriter, r *http.Request) {
		ctx, cancel := context.WithTimeout(r.Context(), 5*time.Second)
		defer cancel()
		m, err := q.Receive(ctx)
		if err != nil {
			w.WriteHeader(http.StatusNoContent) // nothing there, ask again
			return
		}
		json.NewEncoder(w).Encode(m)
	})
	mux.HandleFunc("POST /ack", func(w http.ResponseWriter, r *http.Request) {
		var m mq.Message
		if err := json.NewDecoder(http.MaxBytesReader(w, r.Body, 1<<20)).Decode(&m); err != nil {
			http.Error(w, "not readable", http.StatusBadRequest)
			return
		}
		if err := q.Ack(m); err != nil {
			http.Error(w, err.Error(), http.StatusConflict)
			return
		}
		if err := journal.Done(m.ID); err != nil {
			log.Println("done:", err) // it will be delivered again after a restart
		}
		w.WriteHeader(http.StatusNoContent)
	})
	s := &http.Server{Addr: "127.0.0.1:18042", Handler: mux, ReadHeaderTimeout: 5 * time.Second}
	log.Fatal(s.ListenAndServe())
}
```

Try it: two orders come in, one is done, one is only lent. Then we shoot the queue.

```bash
cd ~/code/mq
go build -o mqd ./cmd/mqd
U=http://127.0.0.1:18042
./mqd orders.log 2> log1.txt & p=$!
sleep 0.5
curl -s -X PUT $U/messages/17 -d 'birthday cake'
curl -s -X PUT $U/messages/18 -d '2 latte'
m=$(curl -s -X POST $U/lease); echo "lent: $m"
curl -s -X POST $U/ack -d "$m" -w 'ack: %{http_code}\n'
echo "lent: $(curl -s -X POST $U/lease)"
echo "--- kill -9, and start again"
kill -9 $p; wait $p 2>/dev/null
./mqd orders.log 2> log2.txt & p=$!
sleep 0.5
cut -d' ' -f3- log2.txt
echo "lent: $(curl -s -X POST $U/lease)"
kill $p
```

```text title="Example run"
lent: {"ID":"17","Body":"YmlydGhkYXkgY2FrZQ==","Try":1}
ack: 204
lent: {"ID":"18","Body":"MiBsYXR0ZQ==","Try":1}
--- kill -9, and start again
open messages: 1
lent: {"ID":"18","Body":"MiBsYXR0ZQ==","Try":1}
```

One gap remains: the **dead letters** are not in the log either. After a restart, they are tried again from the beginning. And if more than `MaxSize` have collected in the file, the service doesn't start any more. For real use, write a third kind of entry, `dead`, and read it back into `q.dead`. This is a good exercise.

Order 17 is not in the list any more, although nobody stopped the queue politely. Order 18 is delivered a second time, and again as try 1, because we don't log the lending. That is allowed: we promise "at least once". (The body is there in Base64, because JSON knows no bytes.)

The handler for `/lease` waits for up to five seconds until a message comes. This is **long polling**: the receiver doesn't have to ask ten times per second.

## Worked example: two databases, one truth

Now the most important part for your daily work, whichever queue you use. The web shop has its database, the kitchen has another one. An order must arrive in both. The naive way:

```go norun
db.Exec("INSERT INTO orders ...") // 1
queue.Publish(order)              // 2
```

If the program dies between 1 and 2, the order is in the shop, but the kitchen never hears of it. The other way round: the kitchen bakes, but the shop knows nothing. **Two systems can't be changed at the same moment.** This is called the **dual write problem**, and it's in more programs than you'd like to believe.

The answer has two halves:

```mermaid
flowchart LR
  subgraph shop [one transaction in the shop]
    O["orders"] --- OB["outbox"]
  end
  OB --> R["relay: reads the outbox, sends, marks as sent"] --> Q["queue"] --> K
  subgraph K [one transaction in the kitchen]
    I["inbox: have I had this number?"] --- B["cakes"]
  end
```

1. **Outbox**: the shop writes the order **and** the message in the same transaction into its own database. Both or neither.
2. A **relay** sends what is in the outbox, until it has worked. So perhaps twice.
3. **Inbox**: the kitchen notes the number and bakes in the same transaction. If the number is already there: do nothing, and confirm.

The program below drops dead at random at each dangerous place, again and again, and at the end we count:

```bash
mkdir -p ~/code/outbox && cd ~/code/outbox
go mod init example.com/outbox
cat > main.go <<'END'
package main

import (
	"database/sql"
	"errors"
	"fmt"
	"log"
	"math/rand/v2"
	"os"

	_ "modernc.org/sqlite"
)

var (
	errPlug = errors.New("plug pulled")
	rnd     = rand.New(rand.NewPCG(7, 7))
)

// plug fails in one of five cases, as if the program died here.
func plug() error {
	if rnd.IntN(5) == 0 {
		return errPlug
	}
	return nil
}

func inTx(db *sql.DB, work func(*sql.Tx) error) error {
	tx, err := db.Begin()
	if err != nil {
		return err
	}
	defer tx.Rollback() // does nothing after Commit
	if err := work(tx); err != nil {
		return err
	}
	return tx.Commit()
}

func order(shop *sql.DB, cake string) error {
	return inTx(shop, func(tx *sql.Tx) error {
		r, err := tx.Exec(`INSERT INTO orders(cake) VALUES (?)`, cake)
		if err != nil {
			return err
		}
		if err := plug(); err != nil {
			return err
		}
		id, err := r.LastInsertId() // the number that the database has just given to the order
		if err != nil {
			return err
		}
		_, err = tx.Exec(`INSERT INTO outbox(id, cake, sent) VALUES (?, ?, 0)`, id, cake)
		return err
	})
}

var deliveries int

// relay sends everything that has not been marked as sent.
func relay(shop, kitchen *sql.DB) error {
	for {
		var id int
		var cake string
		err := shop.QueryRow(`SELECT id, cake FROM outbox WHERE sent = 0 ORDER BY id LIMIT 1`).Scan(&id, &cake)
		if errors.Is(err, sql.ErrNoRows) {
			return nil
		}
		if err != nil {
			return err
		}
		deliveries++
		if err := receive(kitchen, id, cake); err != nil {
			return err
		}
		if err := plug(); err != nil { // sent, but not marked
			return err
		}
		if _, err := shop.Exec(`UPDATE outbox SET sent = 1 WHERE id = ?`, id); err != nil {
			return err
		}
	}
}

func receive(kitchen *sql.DB, id int, cake string) error {
	return inTx(kitchen, func(tx *sql.Tx) error {
		r, err := tx.Exec(`INSERT INTO inbox(id) VALUES (?) ON CONFLICT DO NOTHING`, id)
		if err != nil {
			return err
		}
		if n, err := r.RowsAffected(); err != nil || n == 0 {
			return err // known already: nothing to do, but it's a success
		}
		if err := plug(); err != nil {
			return err // the note disappears again, together with the transaction
		}
		_, err = tx.Exec(`INSERT INTO baked(order_id, cake) VALUES (?, ?)`, id, cake)
		return err
	})
}

func open(path, schema string) *sql.DB {
	os.Remove(path)
	db, err := sql.Open("sqlite", path)
	if err != nil {
		log.Fatal(err)
	}
	if _, err := db.Exec(schema); err != nil {
		log.Fatal(err)
	}
	return db
}

func count(db *sql.DB, query string) (n int) {
	if err := db.QueryRow(query).Scan(&n); err != nil {
		log.Fatal(err)
	}
	return n
}

func main() {
	shop := open("shop.db", `CREATE TABLE orders(id INTEGER PRIMARY KEY, cake TEXT);
		CREATE TABLE outbox(id INTEGER PRIMARY KEY, cake TEXT, sent INTEGER)`)
	kitchen := open("kitchen.db", `CREATE TABLE inbox(id INTEGER PRIMARY KEY);
		CREATE TABLE baked(order_id INTEGER, cake TEXT)`)

	deaths := 0
	for i := range 200 {
		if err := order(shop, fmt.Sprint("cake ", i)); err != nil {
			deaths++
		}
		if err := relay(shop, kitchen); err != nil {
			deaths++
		}
	}
	for relay(shop, kitchen) != nil { // until everything has arrived
		deaths++
	}
	fmt.Println("plugs pulled:  ", deaths)
	fmt.Println("orders:        ", count(shop, `SELECT count(*) FROM orders`))
	fmt.Println("deliveries:    ", deliveries)
	fmt.Println("cakes:         ", count(kitchen, `SELECT count(*) FROM baked`))
	fmt.Println("cakes, unique: ", count(kitchen, `SELECT count(DISTINCT order_id) FROM baked`))
}
END
go mod tidy 2>/dev/null
go run .
```

```text title="Example run"
go: creating new go.mod: module example.com/outbox
plugs pulled:   114
orders:         167
deliveries:     248
cakes:          167
cakes, unique:  167
```

As many cakes as orders, and none twice, although the plug was pulled over a hundred times and many messages came more than once. **No special software makes this possible, only two small transactions in the right place.**

In real life, `receive` runs in another program, with a queue in between. Nothing changes. As a relay, there is also finished software that reads the log of the database directly (Debezium: "change data capture").

A money transfer between two banks works in the same way: "taken here", "on the way", "arrived there". Each step is a small transaction, each can be repeated. If a later step fails for good, an opposite booking makes up for the earlier one. That's a **saga**.

You may ask: isn't there a transaction across several databases? There is, it's called **two-phase commit**, and it shows why people prefer sagas:

1. The coordinator asks everybody: "Can you?" Each one does the work, stores it, **keeps the rows locked** and promises: "I can, whatever happens."
2. If all have said yes, it writes down the decision and tells everybody: "Do it."

Now pull the plug of the coordinator between 1 and 2. The others have promised. They may not commit, because perhaps somebody said no. They may not go back, because perhaps the decision was yes. So they wait, with locked rows, until the coordinator is alive again. With [Raft](/programming/go/44-consensus/), a majority is enough. Here, **everybody** must be there.

## In depth: queue or log?

Kafka looks like a queue, but is something else: a **log** that nobody crosses anything out of. Each reader has a bookmark (**offset**).

```boxes
title Kafka: one topic, two partitions, two groups of readers
row partition 0 (orders of the harbour)
seg 0 | done by all | gray | 3
seg 1 | done by all | gray | 3
seg 2 | kitchen is here | orange | 3
seg 3 | | blue | 3
seg 4 | statistics are here | green | 3
row partition 1 (orders of the station)
seg 0 | done by all | gray | 3
seg 1 | statistics are here | green | 3
seg 2 | kitchen is here | orange | 3
seg 3 | | blue | 3
```

| | Queue (SQS, RabbitMQ, ours) | Log (Kafka with consumer groups, Redpanda) |
| --- | --- | --- |
| After processing | the message is gone | stays, for example 7 days |
| Several kinds of readers | one copy of the queue for each | each has its own bookmark |
| Reading again from yesterday | no | yes, move the bookmark back |
| Order | hardly, because of retries | fixed **within a partition** |
| One message fails | it alone is tried again | it holds up its whole partition |
| More workers | simply start more | at most as many as partitions |

**How is old data thrown away?** Each partition consists of many files, one after the other. If the newest message in a file is older than the limit (say 7 days), the **whole file** is deleted. Nobody asks whether all groups have read it. So a group that has been standing still for eight days loses messages without an error. Therefore: an alarm for each group on how far it is behind (**lag**).

**When is a message really safe?** Kafka keeps copies on several brokers, and the sender chooses what "OK" means:

| Setting | OK comes when | Lost if |
| --- | --- | --- |
| `acks=0` | at once, nobody has confirmed anything | anything goes wrong |
| `acks=1` | the leader has it | the leader dies before the others have copied it |
| `acks=all` | all copies that are **in sync** have it | see below |

The trap is "in sync": if two of three brokers are slow, the leader alone is "all". So with three copies, always add `min.insync.replicas=2`. Then the broker refuses to accept anything if fewer than two are in sync. You get an error in place of a lie. (And `unclean.leader.election.enable=false`, the default, so that no broker with gaps becomes the leader.)

The border is moving: since version 4.2 (2026), Kafka also has **share groups**. There, several workers share a partition, and each message is confirmed on its own, without a fixed order. NATS JetStream keeps a log too, but has no partitions: any number of workers share one reader.

**Order** costs something: whoever needs it can't work in parallel. The compromise is the **key**: all orders of one branch go into the same partition and stay in order there. Between the branches, it doesn't matter.

If a worker joins or dies, the partitions are dealt out anew (**rebalance**). The old owner must finish and confirm first. What it remembers in its memory doesn't move along. And if you add partitions later, the keys fall into other ones: the order breaks at this moment. So plan a few more from the beginning.

And "exactly once" in Kafka? It exists, **within** Kafka: reading, calculating and writing back, with the bookmark in one transaction. As soon as you send an email or call a bank, you're back at "at least once and take notes".

### Is my queue healthy?

Not the length counts, but whether it's growing. Three numbers:

1. **Age of the oldest message.** The best alarm of all: "the oldest order is waiting for 20 minutes". The length 5000 says nothing, if 10,000 are done per second.
2. **In and out per second.** If more comes in than goes out for a longer time, no queue in the world helps. It only delays.
3. **Number of dead letters.** Must be 0. Every other number is work for a human.

Do the sum for Saturday: 900 in, 200 out, for one hour. 700 are left, and take three and a half more hours. The last guest waits until 3:30 p.m. A queue isn't a faster kitchen.

## Exercises

**Recall**

1. What is a lease, and what happens when it ends?
2. Why is "exactly once" not possible for a queue alone?
3. What are dead letters?

**Apply**

4. Write a worker for `mqd` in Go: get, "bake" for one second, `ack`. Kill it in the middle and watch.
5. Add a random part to `Pause`, and a maximum of one minute.
6. Write `OldestAge() time.Duration`. What do you have to store for it?

**Troubleshoot**

7. Guests get some emails twice, always the ones with large attachments. The sending takes 35 seconds, the lease is 30. Explain it, and name two cures.
8. A queue has 1 million messages, and the workers are at 2 percent CPU. What do you check?
9. After a deployment, the same 12 messages are in the dead letters every hour. What do you do?

**Design**

10. "Charge the card" and "send the receipt": at most once or at least once?
11. The stock must be changed in the order of the bookings, 10 branches, 2000 per second. How do you distribute the work?
12. Do you need a queue product for 5 jobs per minute, if you already have PostgreSQL?

<details>
<summary>Solutions</summary>

1. The time for which a message belongs to one receiver. After it, the message is visible again, and somebody else gets it.
2. The confirmation can get lost. Then the queue doesn't know whether the work was done and must decide between repeating and forgetting.
3. Messages that failed too often. They are put aside so that they don't hold up the others.
4. `POST /lease`, `time.Sleep`, `POST /ack` in a loop. After killing it, the message comes again after 2 seconds, with `Try: 2`.
5. `d := min(time.Second<<try, time.Minute)`, `return d/2 + rand.N(d/2)`.
6. The time of arrival in each `item`. For the oldest, go through all, or remember `seq` in a second heap. Lent ones count too.
7. The lease ends before the sending does. A second worker gets the message. Cures: `Extend` every 10 seconds, or a longer lease. And the note "sent" with the message number, at the mail service or in your own database.
8. They are waiting for something: the database, another service, a lock, or each takes only one message at a time and waits for the network. Goroutine profile, traces.
9. Look at one message and at the error. Repair the program, then put them back in (`redrive`). Never put them back without a repair, that's what somebody does here every hour.
10. Both at least once, with a note. With the card, the key for this is part of the API (`Idempotency-Key`), otherwise nobody would dare to do it. For a receipt, one twice is better than none.
11. By branch: 10 partitions, one worker for each, in order within a branch. If one branch is too much for one worker, divide further by article.
12. No. A table with `SELECT ... FOR UPDATE SKIP LOCKED` is a good queue, and messages and data are in **one** transaction. (`FOR UPDATE` locks the row that I take, `SKIP LOCKED` jumps over those that others have locked. So ten workers take ten different rows.) River is such a library for Go. A product of its own when there are thousands per second, or several systems.

</details>

## Break-fix scenario

Time limit: 40 minutes. Run `bash ~/learn/labs/programming/go/42-message-queue/break.sh`. It makes `~/code/broken42`. Run the tests as it says.

**What Lena reports:** "On Saturday, cakes were baked twice, and one not at all. And since 11 a.m., the kitchen has been working only on one single order with a strange name, again and again."

<details>
<summary>Solution</summary>

1. `Work` calls `Ack` **before** baking. If the baker fails, the order is gone. First bake, then confirm, at an error `Nack`.
2. `Ack` only compares the ID, not the number of the try. The late baker crosses out what somebody else is just working on. Compare `Try`, otherwise `ErrStale`.
3. Nobody counts the tries. In `Take`: if `Try >= MaxTries`, to `Dead`, and continue with the next.
4. `Bake` in the kitchen bakes at every delivery. Note the ID, together with the cake under the same lock, and answer a repetition with success.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? You confirm first and then work. What can happen?
+ Work gets lost
- Work is done twice
- Nothing
! "At most once".

? You work first and then confirm. What can happen?
- Work gets lost
+ Work is done twice
- Nothing
! "At least once", the usual choice.

? What do you call it when doing something twice has the same effect as once? Type the word.
= idempotent
= idempotency
! It makes "at least once" harmless.

? Where must the note "done" be stored?
- In memory
+ In the same transaction as the work
- In the queue
! Otherwise a crash can come in between.

? What is the place for messages that fail again and again called? Type it.
= dead letter queue
= dead letters
= dlq
= dead-letter queue
! A human must look at them.

? Which pattern stores order and message in one transaction? Type it.
= outbox
= transactional outbox
! A relay sends them afterwards.

? A late worker confirms, but somebody else already has the message. How does the queue notice?
+ The number of the try is different
- By the time of day
- It doesn't have to
! A fencing token.

? Which number is the best alarm?
- The length of the queue
+ The age of the oldest message
- The size of the messages
! It says how long somebody is waiting.

? In Kafka, where is the order fixed?
- In the whole topic
+ Within a partition
- Never
! That's why the key is so important.

? 100 per second come in, 80 go out, all day. What helps?
- A larger queue
+ More or faster workers, or refusing
- Shorter messages
! A queue smooths peaks. It doesn't create capacity.
```

## Common mistakes

- **Believing "exactly once" in advertising.** Read what exactly is meant.
- **Lease shorter than the work.** Double work under load, that is, just when it hurts.
- **Database and queue in two steps.** Outbox.
- **Retry without a pause and without an end.** A poisoned message becomes a denial of service by your own hand.
- **Large contents in the message.** Put the picture into an object store, and only the address into the message.
- **Dead letters that nobody looks at.**

## In production

- **Alarm at the age of the oldest message**, for each queue, with a limit that fits to the promise to the guests.
- **Trace across the queue:** put the trace context into the message (`traceparent`). Otherwise your [traces](/programming/go/33-metrics-and-traces/) end there. In Go: `otel.GetTextMapPropagator().Inject(ctx, propagation.MapCarrier(headers))` when sending, and in the worker `ctx = otel.GetTextMapPropagator().Extract(ctx, propagation.MapCarrier(headers))` before `tracer.Start`. If a worker processes 100 messages at once, the new span can't have 100 parents. Then it begins a new trace and only **links** to the others (`trace.WithLinks`).
- **Versions:** messages written by the old version are still in there when the new one starts. Only add fields, never rename.
- **Scaling:** KEDA in Kubernetes starts workers according to the length of the queue, down to zero.

## The same idea in other languages

- **[Python](/programming/python/41-failure/):** Celery, and its settings `acks_late` and `visibility_timeout`. Now you know what they mean, and why the defaults surprise many.
- **[Rust](/programming/rust/41-grpc-and-queues/):** the same questions, with `rdkafka` or `lapin`. A compiler that proves your memory does not prove your delivery.
- **Everywhere:** queue and language are independent. A Python shop and a Go kitchen get along fine if the format is agreed.

## Oral questions

1. *At most once or at least once?* Strong answer: order of confirming and working, examples for both, idempotency. ([Step 1](#step-1-feel-the-three-promises))
2. *How do you update a database and send a message, safely?* Strong answer: dual write problem, outbox, relay, inbox. ([Worked example](#worked-example-two-databases-one-truth))
3. *What happens if a worker dies in the middle?* Strong answer: lease, visible again, number of tries, late confirmation, dead letters. ([Step 2](#step-2-the-queue))
4. *Kafka or RabbitMQ?* Strong answer: log against queue, order, several readers, reading again, one failing message. ([Queue or log](#in-depth-queue-or-log))
5. *A queue grows. What do you do?* Strong answer: in and out, age, waiting for what, poisoned, more workers, refuse, limits behind it. ([Healthy](#is-my-queue-healthy))

## Cheat sheet

| Term | Meaning |
| --- | --- |
| Ack, Nack | done; failed, please again |
| Lease, visibility timeout | time for which a message is lent |
| Dead letter queue | failed too often |
| Idempotent | twice is like once |
| Outbox, inbox | message in the transaction of the sender, note in that of the receiver |
| Partition, offset, group | piece of a log with an order; bookmark; readers who share the work |
| Backpressure | saying "full" instead of breaking down |
| Long polling | the question waits until there is something |
| `heap.Push`, `Fix`, `Remove` | keep the smallest in front |

## Primary sources

- [Package `container/heap`](https://pkg.go.dev/container/heap)
- [Amazon SQS: visibility timeout](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-visibility-timeout.html)
- [Transactional outbox](https://microservices.io/patterns/data/transactional-outbox.html)
- [The Log: What every software engineer should know](https://engineering.linkedin.com/distributed-systems/log-what-every-software-engineer-should-know-about-real-time-datas-unifying) by Jay Kreps
- [River](https://riverqueue.com/docs): a queue in PostgreSQL, for Go

```next
Saturday, 3:20 p.m. The last cake goes out. No order is lost, none was baked twice. Jón was sick again, and nobody noticed.
"So many visitors!" Mira is delighted and buys two more servers for the web shop. Now there are three. But the guests only know one address. Somebody must stand at the door and say: "You go there, you go here." And if one of the three only smiles but no longer answers?
/programming/go/43-load-balancer/ | A load balancer
```
