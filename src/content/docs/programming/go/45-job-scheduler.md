---
title: "Project: distributed scheduler"
description: Every night at 3, exactly one report, although three machines are running and one of them is asleep. Leases, fencing, leader election, the trap with summer time, and a design for the whole system.
sidebar:
  label: "Project: scheduler"
  order: 45
---

*Tested with Go 1.27.5 and SQLite (modernc.org/sqlite) on Linux (x86-64). Time: about 4 hours.*

```story
Every night at 3, the report must be written for the tax office. It used to be a line in the crontab of one machine. On 4 July, this machine was off. No report.
"Then we put it on all three machines," says Tom. On 5 July, there were three reports. The tax office called.
"Then we make an agreement: machine 1 does it, and only if it's dead does machine 2." On 6 July, machine 1 wasn't dead. It had only been **frozen** for 40 seconds, because the host moved it to another place. Machine 2 took over. Then machine 1 woke up, didn't notice that anything had happened, and went on writing exactly where it had stopped. Into the same file.
You look at the half-and-half report and understand: this isn't about cron. This is about who may do something, and how one stops somebody who doesn't know that they may no longer.
```

```guess
? A machine holds a lock for 30 seconds. It checks: "20 seconds left, fine", and then writes. Can it happen that somebody else has the lock at the moment of writing?
- No, it has just checked
+ Yes, the machine may be frozen between checking and writing
- Only if the clock is wrong
! A garbage collector, an overloaded host, a moved virtual machine, a laptop that is closed: between any two lines of your program, a minute may pass. No check in your own program helps against this. The one who **receives** the writing must check.
```

## What you build

A scheduler that runs on several equal machines. Each planned run is done once in effect, also if machines die, sleep or arrive too late.

```mermaid
flowchart LR
  subgraph machines [three equal machines]
    A["worker a"]
    B["worker b"]
    C["worker c"]
  end
  A & B & C --> P["1. plan: 'report, 4 July' (only the first one counts)"] --> DB[("database")]
  A & B & C --> CL["2. claim: lease and token"] --> DB
  A --> R["3. work, renew the lease"] --> DB
  A --> S["4. save the result, with the token"] --> DB
```

In this project, the parts of the whole stage come together:

| From | Here |
| --- | --- |
| [Storage engine](/programming/go/41-storage-engine/) | what is confirmed is there |
| [Message queue](/programming/go/42-message-queue/) | leases, tries, repeating without harm |
| [Load balancer](/programming/go/43-load-balancer/) | equal machines, failure is normal |
| [Consensus](/programming/go/44-consensus/) | a term number stops those from the past |

## Prerequisites

- The five lessons of this stage, and [Databases](/programming/go/32-databases/)
- [Context](/programming/go/23-context/): causes, `WithoutCancel`

## Step 0: decide what you promise

Before the first line, answer these questions with Mira. Each one is a decision about the shop and not about technology:

| Question | Our answer |
| --- | --- |
| All machines were off at 3. Make up for it at 8? | yes, once |
| They were off for a week. Seven reports? | no, only the newest |
| A run takes longer than a day. Does the next one start beside it? | yes, they are different runs |
| The job fails. How often do we repeat? | three times, then a human |
| Whose clock counts? | that of the database, there is only one |

And the promise, in one sentence: **each planned run is executed at least once, and its result is accepted only once.** You know from the queue that more isn't possible.

## Step 1: the database as a referee

All machines see the same database. It decides everything, with three simple means:

```bash
mkdir -p ~/code/sched/cmd/sched && cd ~/code/sched
go mod init example.com/sched
```

```go title="sched/store.go"
// Package sched runs jobs on several machines, each planned run once.
package sched

import (
	"context"
	"database/sql"
	"errors"
	"time"

	_ "modernc.org/sqlite"
)

// ErrLost means: the lease is over, and somebody else has the run now.
var ErrLost = errors.New("sched: lease lost")

const schema = `
CREATE TABLE IF NOT EXISTS runs (
	id          INTEGER PRIMARY KEY,
	job         TEXT NOT NULL,
	planned     INTEGER NOT NULL,           -- seconds since 1970
	state       TEXT NOT NULL DEFAULT 'open', -- open, done, failed
	owner       TEXT NOT NULL DEFAULT '',
	token       INTEGER NOT NULL DEFAULT 0, -- grows with every new owner
	lease_until REAL NOT NULL DEFAULT 0,
	result      TEXT NOT NULL DEFAULT '',
	UNIQUE (job, planned)
);
CREATE TABLE IF NOT EXISTS reports (
	job     TEXT NOT NULL,
	planned INTEGER NOT NULL,
	token   INTEGER NOT NULL,
	text    TEXT NOT NULL,
	PRIMARY KEY (job, planned)
);`

type Store struct {
	db    *sql.DB
	shift float64 // the tests turn the clock with this
}

// A Run is one planned execution, lent to one worker.
type Run struct {
	ID      int64
	Job     string
	Planned time.Time
	Token   int
}

func Open(path string) (*Store, error) {
	db, err := sql.Open("sqlite", path+"?_pragma=busy_timeout(5000)&_pragma=journal_mode(WAL)")
	if err != nil {
		return nil, err
	}
	if _, err := db.Exec(schema); err != nil {
		db.Close()
		return nil, err
	}
	return &Store{db: db}, nil
}

func (s *Store) Close() error { return s.db.Close() }

// Now asks the database. There is only one clock for all machines.
func (s *Store) Now(ctx context.Context) (time.Time, error) {
	var sec float64
	err := s.db.QueryRowContext(ctx, `SELECT unixepoch('subsec') + ?`, s.shift).Scan(&sec)
	return time.UnixMilli(int64(sec * 1000)), err
}

// Plan enters a run. If another machine was faster, nothing happens.
func (s *Store) Plan(ctx context.Context, job string, planned time.Time) error {
	_, err := s.db.ExecContext(ctx,
		`INSERT INTO runs (job, planned) VALUES (?, ?) ON CONFLICT DO NOTHING`, job, planned.Unix())
	return err
}

// Claim lends the oldest open run that nobody holds. ok is false if there is none.
func (s *Store) Claim(ctx context.Context, owner string, lease time.Duration) (r Run, ok bool, err error) {
	// Whoever dies can't call Fail. So close what was tried too often and has no owner any more.
	_, err = s.db.ExecContext(ctx, `
		UPDATE runs SET state = 'failed', result = 'the worker died'
		WHERE state = 'open' AND token >= ? AND lease_until <= unixepoch('subsec') + ?`, maxTries, s.shift)
	if err != nil {
		return Run{}, false, err
	}
	var planned int64
	err = s.db.QueryRowContext(ctx, `
		UPDATE runs
		SET owner = ?1, token = token + 1, lease_until = unixepoch('subsec') + ?3 + ?2
		WHERE id = (SELECT id FROM runs
		            WHERE state = 'open' AND lease_until <= unixepoch('subsec') + ?3
		            ORDER BY planned, id LIMIT 1)
		RETURNING id, job, planned, token`,
		owner, lease.Seconds(), s.shift).Scan(&r.ID, &r.Job, &planned, &r.Token)
	if errors.Is(err, sql.ErrNoRows) {
		return Run{}, false, nil
	}
	r.Planned = time.Unix(planned, 0)
	return r, err == nil, err
}

// change runs an UPDATE that only succeeds for the current owner.
func (s *Store) change(ctx context.Context, query string, args ...any) error {
	res, err := s.db.ExecContext(ctx, query, args...)
	if err != nil {
		return err
	}
	if n, err := res.RowsAffected(); err != nil || n == 0 {
		return errors.Join(ErrLost, err)
	}
	return nil
}

// Renew extends the lease.
func (s *Store) Renew(ctx context.Context, r Run, lease time.Duration) error {
	return s.change(ctx, `UPDATE runs SET lease_until = unixepoch('subsec') + ? + ?
		WHERE id = ? AND token = ? AND state = 'open'`, s.shift, lease.Seconds(), r.ID, r.Token)
}

// Finish closes the run for ever.
func (s *Store) Finish(ctx context.Context, r Run, result string) error {
	return s.change(ctx, `UPDATE runs SET state = 'done', result = ?
		WHERE id = ? AND token = ? AND state = 'open'`, result, r.ID, r.Token)
}

// Fail gives the run back. After maxTries, it's closed as failed.
func (s *Store) Fail(ctx context.Context, r Run, reason string, pause time.Duration, maxTries int) error {
	return s.change(ctx, `UPDATE runs SET result = ?, lease_until = unixepoch('subsec') + ? + ?,
			state = CASE WHEN token >= ? THEN 'failed' ELSE 'open' END
		WHERE id = ? AND token = ? AND state = 'open'`,
		reason, s.shift, pause.Seconds(), maxTries, r.ID, r.Token)
}

// SaveReport is the protected resource: only the newest token of a run may write.
func (s *Store) SaveReport(ctx context.Context, r Run, text string) error {
	return s.change(ctx, `INSERT INTO reports (job, planned, token, text)
		SELECT job, planned, token, ? FROM runs
		WHERE id = ? AND token = ? AND state = 'open'
		ON CONFLICT (job, planned) DO UPDATE SET token = excluded.token, text = excluded.text`,
		text, r.ID, r.Token)
}
```

Three sentences of SQL carry the whole project.

**1. `UNIQUE (job, planned)`, and `ON CONFLICT DO NOTHING`.** All three machines think at the same moment: "4 July is due". All three enter it. The database keeps one. So you need no leader for planning! Whenever you can let a unique key decide, do so. It's the simplest consensus there is.

**2. `Claim` is one single `UPDATE`.** Not "first look, then take": in between, somebody else could look as well (you remember [two guests, one cake](/programming/go/32-databases/#two-guests-one-cake)). Looking and taking happen in one breath, and `RETURNING` says what you got.

**3. `WHERE id = ? AND token = ?`.** The **fencing token** grows with each new owner. Whoever comes with an old number changes 0 rows and learns: `ErrLost`. It's the same idea as the term in Raft, and the number of the try in the queue.

```scene
title The sleeper and the token
a server 0,0 "machine a" "token 1"
b server 0,1.3 "machine b" "token 2"
d db 100,0.65 "database"
step Machine a gets the run, with token 1. | d>a "report, token 1" blue | hi a
step It's frozen. The lease ends. Machine b gets the run, with token 2. | d>b "report, token 2" green | hi b
step Machine b writes the report. For the database, the newest token is 2. | b>d "87 cakes, token 2" green | hi d
step Machine a wakes up, and knows nothing. It writes. The database compares 1 with 2, and refuses. | a>d "86 cakes, token 1" red | hi d
```

**`SaveReport` is the most important function.** A lock alone never protects a resource. The resource must check the token **itself**. A file on a disk can't do this. A database can, and object stores too (*conditional writes*: `If-Match` in S3, `x-goog-if-generation-match` in Google Cloud Storage).

Look at how it does that. `INSERT ... SELECT` writes the row only if the `SELECT` finds one, so only if this run is still open **and** still has our token. Checking and writing are one breath again. This also catches the sleeper who wakes up **before** the new owner has written anything.

**The SQL here, piece by piece:**

| Piece | Meaning |
| --- | --- |
| `?1`, `?2` | the first and the second argument. So one can be used several times |
| `unixepoch('subsec')` | seconds since 1970, with a fraction. This is the clock of the database |
| `ON CONFLICT (...) DO UPDATE SET` | if the row exists already, change it instead |
| `excluded.text` | the value that I wanted to insert |
| `CASE WHEN a THEN b ELSE c END` | an `if` inside SQL |
| `RETURNING` | gives the changed row back, as with `SELECT` |

## Step 2: the worker

```go title="sched/worker.go"
package sched

import (
	"context"
	"errors"
	"fmt"
	"log/slog"
	"math/rand/v2"
	"time"
)

type Job struct {
	Every time.Duration
	At    time.Duration // how long after midnight UTC, for example 3 * time.Hour
	Do    func(context.Context, Run) (result string, err error)
}

// A Worker plans and executes. Any number of them may run at the same time.
type Worker struct {
	Name  string
	Store *Store
	Jobs  map[string]Job
	Lease time.Duration
	Poll  time.Duration // how often to look for work
	Log   *slog.Logger
}

const maxTries = 3

// Run works until ctx ends. A job that has begun is still finished.
func (w *Worker) Run(ctx context.Context) error {
	for ctx.Err() == nil {
		worked, err := w.once(ctx)
		if err != nil && ctx.Err() == nil {
			w.Log.Warn("store", "err", err) // the database hiccups: try again later
		}
		if worked {
			continue // perhaps there is more
		}
		select {
		case <-time.After(w.Poll/2 + rand.N(w.Poll)): // not all at the same moment
		case <-ctx.Done():
		}
	}
	return nil
}

func (w *Worker) once(ctx context.Context) (worked bool, err error) {
	now, err := w.Store.Now(ctx)
	if err != nil {
		return false, err
	}
	for name, j := range w.Jobs {
		// The newest time that has passed. If all were off for a week,
		// one run is made up for, not a week of them.
		if err := w.Store.Plan(ctx, name, now.Add(-j.At).Truncate(j.Every).Add(j.At)); err != nil {
			return false, err
		}
	}
	claimed := time.Now()
	r, ok, err := w.Store.Claim(ctx, w.Name, w.Lease)
	if err != nil || !ok {
		return false, err
	}
	w.execute(context.WithoutCancel(ctx), r, claimed)
	return true, nil
}

func (w *Worker) execute(ctx context.Context, r Run, claimed time.Time) {
	log := w.Log.With("job", r.Job, "run", r.ID, "token", r.Token)
	log.Info("begin")
	ctx, cancel := context.WithCancelCause(ctx)
	defer cancel(nil)
	go w.keep(ctx, cancel, r, claimed)

	result, err := w.do(ctx, r)
	if cause := context.Cause(ctx); cause != nil {
		err = cause
	}
	switch {
	case errors.Is(err, ErrLost):
		log.Warn("somebody else has this run now, I stop")
		return
	case err != nil:
		log.Warn("failed", "err", err)
		err = w.Store.Fail(ctx, r, err.Error(), w.Lease, maxTries)
	default:
		err = w.Store.Finish(ctx, r, result)
		if err == nil {
			log.Info("done", "result", result)
		}
	}
	if err != nil {
		log.Warn("result not accepted", "err", err)
	}
}

func (w *Worker) do(ctx context.Context, r Run) (result string, err error) {
	defer func() {
		if p := recover(); p != nil { // one bad job must not kill the worker
			err = fmt.Errorf("panic: %v", p)
		}
	}()
	j, ok := w.Jobs[r.Job]
	if !ok {
		return "", fmt.Errorf("unknown job %q", r.Job)
	}
	return j.Do(ctx, r)
}

// keep renews the lease until the job is finished.
// If that doesn't work for a whole lease, it stops the job.
func (w *Worker) keep(ctx context.Context, cancel context.CancelCauseFunc, r Run, claimed time.Time) {
	// The alarm rings even while Renew hangs, because the database doesn't answer.
	alarm := time.AfterFunc(time.Until(claimed.Add(w.Lease)), func() { cancel(ErrLost) })
	defer alarm.Stop()
	tick := time.NewTicker(w.Lease / 3)
	defer tick.Stop()
	for {
		select {
		case <-ctx.Done():
			return
		case <-tick.C:
		}
		begin := time.Now()
		err := w.Store.Renew(ctx, r, w.Lease)
		switch {
		case err == nil:
			alarm.Reset(time.Until(begin.Add(w.Lease)))
		case errors.Is(err, ErrLost):
			cancel(ErrLost)
			return
		}
	}
}
```

What's worth a second look:

- **`keep` renews at a third of the lease.** So two attempts may fail before it gets tight. If renewing hasn't worked for a whole lease, the worker must assume that somebody else is at it. The **alarm** (`time.AfterFunc`) then stops the job. It's a separate clock on purpose: `Renew` itself may hang for minutes if the database doesn't answer, and a check after it would come too late.
- **The alarm counts from `begin`**, not from the time after the answer. The database counts from its own moment, which lies in between. We take the more cautious one.
- **`context.WithCancelCause`** carries the reason along. The job stops with `ErrLost`, and the worker knows that it needn't report anything any more.
- **`context.WithoutCancel(ctx)`**: at `SIGTERM`, the running job is finished and only then does the program end. Otherwise, each deployment would break off half a report. (Kubernetes gives you 30 seconds for this by default. If your jobs last longer: raise `terminationGracePeriodSeconds`, or let go of the run, and another one starts again.)
- **`recover`** in `do`: a job of the colleague with a `nil` map must not take down the worker with all the other jobs. One of the few places where it's right.
- **`rand.N(w.Poll)`**: otherwise ten machines that were started together ask at the same moment for ever.

## Step 3: turn the clock

Tests with "wait 60 seconds until the lease is over" would be a pain. But here the clock is in the database, and `synctest` doesn't reach there. So the store has a field `shift`: the tests turn the clock forward.

```go title="sched/sched_test.go"
package sched

import (
	"context"
	"errors"
	"fmt"
	"log/slog"
	"path/filepath"
	"sync"
	"sync/atomic"
	"testing"
	"time"
)

var night = time.Date(2026, 7, 4, 3, 0, 0, 0, time.UTC)

func newStore(t *testing.T) *Store {
	s, err := Open(filepath.Join(t.TempDir(), "sched.db"))
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { s.Close() })
	return s
}

func claim(t *testing.T, s *Store, who string) Run {
	t.Helper()
	r, ok, err := s.Claim(t.Context(), who, time.Minute)
	if err != nil || !ok {
		t.Fatalf("%s gets nothing: %v, %v", who, ok, err)
	}
	return r
}

func TestPlannedOnce(t *testing.T) {
	s := newStore(t)
	for range 3 { // three machines, the same thought
		if err := s.Plan(t.Context(), "report", night); err != nil {
			t.Fatal(err)
		}
	}
	r := claim(t, s, "a")
	if _, ok, err := s.Claim(t.Context(), "b", time.Minute); ok || err != nil {
		t.Errorf("b gets the run as well: %v, %v", ok, err)
	}
	if err := s.Finish(t.Context(), r, "fine"); err != nil {
		t.Error(err)
	}
	s.shift += 3600
	if _, ok, _ := s.Claim(t.Context(), "b", time.Minute); ok {
		t.Error("a finished run is done again")
	}
}

func TestSleeperIsFencedOff(t *testing.T) {
	s := newStore(t)
	ctx := t.Context()
	s.Plan(ctx, "report", night)
	sleeper := claim(t, s, "a")
	s.shift += 61 // a sleeps longer than its lease
	other := claim(t, s, "b")
	// a wakes up first and is faster than b: still nothing.
	if err := s.SaveReport(ctx, sleeper, "too early, from a"); !errors.Is(err, ErrLost) {
		t.Errorf("the sleeper gets %v", err)
	}
	if err := s.SaveReport(ctx, other, "from b"); err != nil {
		t.Fatal(err)
	}
	// Now a wakes up and knows nothing about all this.
	for name, err := range map[string]error{
		"SaveReport": s.SaveReport(ctx, sleeper, "old, from a"),
		"Renew":      s.Renew(ctx, sleeper, time.Minute),
		"Finish":     s.Finish(ctx, sleeper, "old"),
	} {
		if !errors.Is(err, ErrLost) {
			t.Errorf("%s: the sleeper gets %v", name, err)
		}
	}
	if err := s.Finish(ctx, other, "fine"); err != nil {
		t.Error(err)
	}
}

func TestFailedAfterThreeTries(t *testing.T) {
	s := newStore(t)
	s.Plan(t.Context(), "report", night)
	for i := range maxTries {
		r := claim(t, s, "a")
		if r.Token != i+1 {
			t.Errorf("token %d", r.Token)
		}
		if err := s.Fail(t.Context(), r, "no paper", time.Minute, maxTries); err != nil {
			t.Fatal(err)
		}
		s.shift += 61
	}
	if _, ok, _ := s.Claim(t.Context(), "a", time.Minute); ok {
		t.Error("tried for ever")
	}
}

func TestTenWorkers(t *testing.T) {
	s := newStore(t)
	var count [30]atomic.Int64
	ctx, cancel := context.WithCancel(t.Context())
	defer cancel()
	var left atomic.Int64
	left.Store(int64(len(count)))
	jobs := map[string]Job{}
	for i := range count {
		jobs[fmt.Sprint("job", i)] = Job{Every: 24 * time.Hour, Do: func(context.Context, Run) (string, error) {
			if count[i].Add(1) == 1 && i%3 == 0 {
				panic("the first try goes wrong")
			}
			if left.Add(-1) == 0 {
				cancel()
			}
			return "fine", nil
		}}
	}
	var wg sync.WaitGroup
	for i := range 10 {
		w := &Worker{Name: fmt.Sprint("w", i), Store: s, Jobs: jobs, Lease: 300 * time.Millisecond,
			Poll: 20 * time.Millisecond, Log: slog.New(slog.DiscardHandler)}
		wg.Go(func() { w.Run(ctx) })
	}
	wg.Wait()
	for i := range count {
		want := int64(1)
		if i%3 == 0 {
			want = 2
		}
		if n := count[i].Load(); n != want {
			t.Errorf("job %d ran %d times, want %d", i, n, want)
		}
	}
}
```

```bash
cd ~/code/sched
go mod tidy 2> /dev/null
go vet ./... && go test -race -v . | grep -v RUN
```

```text title="Example run"
--- PASS: TestPlannedOnce (0.02s)
--- PASS: TestSleeperIsFencedOff (0.02s)
--- PASS: TestFailedAfterThreeTries (0.03s)
--- PASS: TestTenWorkers (0.72s)
PASS
ok  	example.com/sched	1.804s
```

`TestTenWorkers` is the promise as a test: 30 jobs, 10 workers, every third job breaks down at the first try. At the end, each ran exactly as often as it should.

## Step 4: freeze a machine

```go title="sched/cmd/sched/main.go"
// Command sched is one of several equal schedulers: sched NAME DATABASE
package main

import (
	"context"
	"fmt"
	"log"
	"log/slog"
	"os"
	"os/signal"
	"syscall"
	"time"

	"example.com/sched"
)

func main() {
	name, path := os.Args[1], os.Args[2]
	store, err := sched.Open(path)
	if err != nil {
		log.Fatal(err)
	}
	defer store.Close()
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()

	report := func(ctx context.Context, r sched.Run) (string, error) {
		for range 10 { // much work: two seconds
			select {
			case <-time.After(200 * time.Millisecond):
			case <-ctx.Done():
				return "", context.Cause(ctx)
			}
		}
		return "report written by " + name, store.SaveReport(ctx, r, "87 cakes, by "+name)
	}
	short := slog.New(slog.NewTextHandler(os.Stdout, &slog.HandlerOptions{
		ReplaceAttr: func(_ []string, a slog.Attr) slog.Attr {
			if a.Key == slog.TimeKey {
				return slog.String("t", a.Value.Time().Format("05.0"))
			}
			return a
		},
	}))
	w := &sched.Worker{
		Name: name, Store: store, Lease: time.Second, Poll: 200 * time.Millisecond,
		Log:  short.With("on", name),
		Jobs: map[string]sched.Job{"report": {Every: 24 * time.Hour, At: 3 * time.Hour, Do: report}},
	}
	if err := w.Run(ctx); err != nil {
		fmt.Fprintln(os.Stderr, err)
	}
}
```

Now 6 July again, on your computer. `kill -STOP` freezes a process at exactly the place where it is. `kill -CONT` lets it go on. The process itself **doesn't notice anything**: exactly the case from the guess.

```bash
cd ~/code/sched
go build -o scheduler ./cmd/sched
rm -f shop.db* log.txt
./scheduler a shop.db >> log.txt & a=$!
./scheduler b shop.db >> log.txt & b=$!
./scheduler c shop.db >> log.txt & c=$!
sleep 1
who=$(grep -m1 begin log.txt | sed 's/.*on=\(.\).*/\1/') # the letter behind on= in the first line with begin
case $who in a) sleeper=$a ;; b) sleeper=$b ;; c) sleeper=$c ;; esac
echo "$who is working. We freeze it for four seconds."
kill -STOP $sleeper; sleep 4; kill -CONT $sleeper
sleep 1
kill $a $b $c; wait
cat log.txt
```

```text title="Example run"
a is working. We freeze it for four seconds.
t=21.6 level=INFO msg=begin on=a job=report run=1 token=1
t=23.7 level=INFO msg=begin on=b job=report run=1 token=2
t=25.7 level=INFO msg=done on=b job=report run=1 token=2 result="report written by b"
t=26.6 level=WARN msg="somebody else has this run now, I stop" on=a job=report run=1 token=1
```

(`t` shows the seconds.) One begins with token 1 and is frozen. After its lease, another one takes over with token 2 and finishes. The first one wakes up, wants to renew, hears "lost" and stops. **One** report.

And if it wakes up just at the moment when it's about to write, before `keep` has noticed anything? Then `SaveReport` refuses, as `TestSleeperIsFencedOff` shows. Two nets, one below the other: the first saves work, only the second one is safe.

## Step 5: do you need a leader?

Our machines are equal, and the unique key prevents doubles. Sometimes that's not enough: if something must **run constantly**, but only in one place. A controller in Kubernetes, for example, which watches everything. Then the machines choose a **leader**, and nothing more than a lease is needed for this:

```bash
mkdir -p ~/code/leader && cd ~/code/leader
go mod init example.com/leader
cat > main.go <<'END'
package main

import (
	"database/sql"
	"errors"
	"fmt"
	"log"

	_ "modernc.org/sqlite"
)

// lead tries to become the leader, or to stay it. now is in seconds.
func lead(db *sql.DB, who string, now, lease int) (token int, ok bool) {
	err := db.QueryRow(`
		INSERT INTO leader (id, holder, until, token) VALUES (1, ?1, ?2 + ?3, 1)
		ON CONFLICT (id) DO UPDATE SET
			token  = token + (holder <> ?1),
			holder = ?1,
			until  = ?2 + ?3
		WHERE until < ?2 OR holder = ?1
		RETURNING token`, who, now, lease).Scan(&token)
	if errors.Is(err, sql.ErrNoRows) {
		return 0, false // somebody else leads
	}
	if err != nil {
		log.Fatal(err)
	}
	return token, true
}

func main() {
	db, err := sql.Open("sqlite", ":memory:")
	if err != nil {
		log.Fatal(err)
	}
	db.SetMaxOpenConns(1) // each connection would have its own memory
	if _, err := db.Exec(`CREATE TABLE leader (id INTEGER PRIMARY KEY, holder TEXT, until INTEGER, token INTEGER)`); err != nil {
		log.Fatal(err)
	}
	for _, try := range []struct {
		now int
		who string
	}{{0, "a"}, {1, "b"}, {10, "a"}, {20, "b"}, {26, "b"}, {27, "a"}} {
		token, ok := lead(db, try.who, try.now, 15)
		fmt.Printf("second %2d: %s leads: %-5v token %d\n", try.now, try.who, ok, token)
	}
}
END
go mod tidy 2> /dev/null
go run .
```

```text
go: creating new go.mod: module example.com/leader
second  0: a leads: true  token 1
second  1: b leads: false token 0
second 10: a leads: true  token 1
second 20: b leads: false token 0
second 26: b leads: true  token 2
second 27: a leads: false token 0
```

At second 10, `a` renews, so `b` gets nothing at 20. Then `a` falls silent, and at 26, `b` takes over with a new token. **Kubernetes does exactly this**: there is an object called `Lease`, and `client-go` has the package `leaderelection`. You'll use it in [Controllers](/programming/go/48-controllers/).

In our SQL, `holder <> ?1` is 1 if the holder changes, otherwise 0. So the token only grows with a **new** leader. And the `WHERE` behind `DO UPDATE` says: only if the lease is over, or it's my own. Otherwise nothing is changed, `RETURNING` gives no row, and somebody else leads.

Note the gap: after the death of a leader, nobody leads for up to 15 seconds. A short lease means a quick change but more false alarms. 15 seconds lease, 10 for renewing is the usual setting.

And: **a leader election does not guarantee that there is only one leader at each moment.** The sleeper still thinks it's one. That's why there is the token here too.

## Step 6: 3 o'clock isn't always 3 o'clock

Our program calculates with `Truncate(24 * time.Hour)`, that's midnight in UTC, and `At` puts three hours on top. (First it takes them away: at 2 o'clock, the newest time that has passed is yesterday's 3 o'clock.) "Every night at half past two" in Berlin is more difficult than you think:

```go title="summer/main.go"
package main

import (
	"fmt"
	"time"
	_ "time/tzdata" // the time zones, in case the container has none
)

func main() {
	berlin, err := time.LoadLocation("Europe/Berlin")
	if err != nil {
		fmt.Println(err)
		return
	}
	fmt.Println("2:30, planned for:")
	for _, d := range []time.Time{
		time.Date(2026, 3, 28, 2, 30, 0, 0, berlin),
		time.Date(2026, 3, 29, 2, 30, 0, 0, berlin),  // this time doesn't exist
		time.Date(2026, 10, 25, 2, 30, 0, 0, berlin), // this one exists twice
	} {
		fmt.Println(d.Format("2 January 15:04 MST"), "=", d.UTC().Format("15:04 MST"))
	}
	day := time.Date(2026, 3, 29, 0, 0, 0, 0, berlin)
	fmt.Println("this day has", day.AddDate(0, 0, 1).Sub(day))
}
```

```text
2:30, planned for:
28 March 02:30 CET = 01:30 UTC
29 March 03:30 CEST = 01:30 UTC
25 October 02:30 CET = 01:30 UTC
this day has 23h0m0s
```

On 29 March, the clock jumps from 2 to 3: the whole hour between them doesn't exist, and Go picks a time beside it. In October, 2:30 comes twice. Many a cron job has run twice there, or not at all. The rules:

- **Plan in UTC**, unless a human insists on local time.
- If local time: not between 1 and 3 o'clock.
- **Next day** is `AddDate(0, 0, 1)`, never `+ 24 * time.Hour`.
- Store the planned time in UTC. It's the identity of the run.

**And "every month"?** Adding a month to the 31st goes wrong in a surprising way:

```go title="months/main.go"
package main

import (
	"fmt"
	"time"
)

// monthly gives the run number n after the first one, at most the last day of the month.
func monthly(first time.Time, n int) time.Time {
	y, m, d := first.Date()
	last := time.Date(y, m+time.Month(n)+1, 0, 0, 0, 0, 0, time.UTC).Day() // day 0 is the day before the 1st
	return time.Date(y, m+time.Month(n), min(d, last), first.Hour(), first.Minute(), 0, 0, time.UTC)
}

func main() {
	first := time.Date(2027, 1, 31, 9, 0, 0, 0, time.UTC)
	wrong := first
	for n := 1; n <= 3; n++ {
		wrong = wrong.AddDate(0, 1, 0)
		fmt.Println(wrong.Format(time.DateOnly), monthly(first, n).Format(time.DateOnly))
	}
}
```

```text
2027-03-03 2027-02-28
2027-04-03 2027-03-31
2027-05-03 2027-04-30
```

`AddDate` makes "31 February" and calculates on: that's 3 March. February gets no run at all, and from then on, it's always the 3rd. So always calculate **from the first date**, not from the last run, and limit the day to the end of the month. `time.Date` with day 0 gives the last day of the month before, leap years included.

- **An appointment of a human** is different: "4 July 2027, 9 o'clock in Berlin". Store the local time **and** the name of the zone, and calculate the moment late. Governments change these rules, sometimes with a few weeks' notice.

**Reading a time from text** has the worst trap of all:

```go title="parse/main.go"
package main

import (
	"fmt"
	"time"
	_ "time/tzdata"
)

func main() {
	berlin, err := time.LoadLocation("Europe/Berlin")
	if err != nil {
		fmt.Println(err)
		return
	}
	const text = "2026-07-04 09:00:00"
	a, err := time.Parse(time.DateTime, text)
	fmt.Println(a, err)
	b, err := time.ParseInLocation(time.DateTime, text, berlin)
	fmt.Println(b, err)
	fmt.Println("difference:", a.Sub(b))

	c, err := time.Parse(time.RFC3339, "2026-07-04T09:00:00+02:00")
	fmt.Println(c.Equal(b), c == b, err)
	fmt.Println(b.Format("02.01.2006 15:04"), "but", b.Format("DD.MM.YYYY HH:mm"))
}
```

```text
2026-07-04 09:00:00 +0000 UTC <nil>
2026-07-04 09:00:00 +0200 CEST <nil>
difference: 2h0m0s
true false <nil>
04.07.2026 09:00 but DD.MM.YYYY HH:mm
```

1. **`time.Parse` takes UTC if the text has no zone.** No error, only two hours wrong. If you know the zone, `ParseInLocation`. Better still: demand times **with** an offset, as in the third text (RFC 3339).
2. **Compare with `Equal`, not with `==`.** Both are the same moment, but `==` also compares the zone. For a key in a map, make them equal first: `t.UTC().Round(0)`.
3. **The pattern is an example.** Go doesn't want `DD.MM.YYYY`, but one certain moment, written as you would like it: 2 January 2006, 15:04:05. In American order, it's 1, 2, 3, 4, 5, 6: month 01, day 02, hour 03 (or 15), minute 04, second 05, year 06. If you write something else, it isn't an error, it simply stands there. For the usual ones, there are names: `time.RFC3339`, `time.DateTime`, `time.DateOnly`.

(All the small tools for times, from `Sub` to `Truncate`, and what `In` does, are in [Files, JSON and YAML](/programming/go/28-files-and-json/#times-the-small-box-of-tools).)

## Step 7: the whole building

You now have all the parts. This is the shop as it could stand, and each arrow is a lesson:

```mermaid
flowchart TB
  G["guests"] --> LB["load balancer: limits, checks, retries"]
  LB --> W1["shop 1"] & W2["shop 2"] & W3["shop 3"]
  W1 & W2 & W3 --> DB[("PostgreSQL: orders, outbox")]
  DB -. copy .-> DB2[("standby")]
  E["etcd or Raft: who is the main database?"] -.-> DB & DB2
  DB --> R["relay"] --> Q["queue"]
  Q --> K1["kitchen 1"] & K2["kitchen 2"]
  S["scheduler, three times"] --> DB
  W1 & K1 & S --> O["metrics, logs, traces"]
```

Practise a design interview with it. Take a sheet of paper, 40 minutes, and the task: **"Design the ordering system for 500 cafés."** A good order:

1. **Ask** (5 min): how many orders per second at the peak? What may be lost? What must never happen? How fast must it be?
2. **Calculate** (3 min): 500 cafés × 60 orders in the busiest hour = 30,000 per hour, about 8 per second, with peaks perhaps 50. **One** PostgreSQL can do that in its sleep. Whoever begins with Kafka and 40 services here has failed.
3. **Draw** (10 min): the way of **one** order from the guest to the cake.
4. **Break it** (15 min): go along the drawing and pull each plug. What does the guest notice? What gets lost? What happens twice?
5. **Operate it** (5 min): which three numbers do you look at in the morning? How does a new version get in?

The fourth point is what makes the difference between people who have drawn boxes and people who have built systems.

## What you have learned

- **A lock with an end** (lease), so that a dead one doesn't block everything.
- **A number that grows** (fencing token), so that a sleeper can't break anything.
- **A unique key** instead of a leader, where possible.
- **One clock**, and local time only for humans.
- **Promises first**, then code, then plugs pulled on purpose.

## Extend it

- PostgreSQL instead of SQLite, on really different machines. `FOR UPDATE SKIP LOCKED` in `Claim`, and `now()` as the clock.
- Read cron expressions (`30 2 * * 1-5`), with a time zone for each job.
- **Jobs with a size.** Each job says how much memory it needs, and each machine how much it has left. A job only goes where enough is free. Then you meet the famous puzzle: three machines with 4 GB free each, and a job that needs 10. There's enough memory, but nowhere in one piece. And small jobs fill each gap, so the large one waits for ever (it **starves**). Ways out: pack tightly (first the fullest machine that still fits), keep one machine free for it, let the priority grow with the waiting time, or stop small jobs. The scheduler of Kubernetes solves exactly this.
- A page that shows all runs: planned, duration, tries, by whom.
- Metrics: seconds since the last **successful** run per job. That is the only alarm that also notices when nothing runs at all.
- Workers with abilities: "this job needs a graphics card".
- Your own store from lesson 41, copied with Raft from lesson 44, behind the protocol from lesson 40. Then you have built a small etcd, from the wire upwards.

## Break-fix scenario

Time limit: 40 minutes. Run `bash ~/learn/labs/programming/go/45-job-scheduler/break.sh`. It makes `~/code/broken45`. Run the tests as it says.

**What Tom reports:** "Machine 2 was dead for an hour, and the report stayed 'in work' until I deleted the row by hand. On another day, the sleeper has overwritten the good report. And after our week of holidays, the scheduler sent the tax office seven reports."

<details>
<summary>Solution</summary>

1. `Claim` only takes runs that have no owner. The end of the lease is stored but never looked at. Also take those with `until <= now`.
2. `Claim` doesn't increase the token when a run changes hands, so old and new owner can't be told apart. `Token++` at each claim.
3. `Save` doesn't compare the token at all. Older than the newest known one: `ErrLost`.
4. `Due` returns all missed times. According to Mira's decision, only the newest counts: replace the list in each round instead of appending to it (`due = []time.Time{t}`).

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What is a lease?
- A lock for ever
+ A lock with an end that one must renew
- A contract with the cloud
! If the owner dies, it ends by itself.

? What is the number called that grows with every new owner? Type the two words.
= fencing token
! The resource refuses older ones.

? Who must check the token in the end?
- The one who writes
+ The one who receives the writing
- The scheduler
! The writer may be asleep between checking and writing.

? Three machines plan the same run. What makes sure that there is only one?
+ A unique key in the database
- They wait for different times
- Luck
! No leader is needed for this.

? Which signal freezes a process? Type it, without `-`.
= STOP
= SIGSTOP
! `CONT` lets it go on.

? How often should a lease be renewed?
- Just before the end
+ After about a third
- Once a minute, always
! So that two failures aren't a problem.

? Whose clock decides about the end of the lease?
- That of the worker
+ That of the database
- That of the user
! One clock for all.

? The leader election is over, somebody leads. Can there still be two who believe they lead?
+ Yes, for a while
- No
! A sleeper doesn't know that it was replaced.

? How do you get "tomorrow at the same time" in Go?
- `t.Add(24 * time.Hour)`
+ `t.AddDate(0, 0, 1)`
- `t + 1`
! Some days have 23 or 25 hours.

? Which alarm also notices that a job doesn't run at all any more?
- Number of errors
+ Time since the last success
- Duration of the job
! A job that doesn't start makes no errors.
```

## Oral questions

1. *How do you make sure that a nightly job runs once on three machines?* Strong answer: unique key, claim, lease, token, promise "at least once, accepted once". ([Step 1](#step-1-the-database-as-a-referee))
2. *What is wrong with a lock with a time limit?* Strong answer: pause between check and writing, clocks, fencing at the resource. ([Step 1](#step-1-the-database-as-a-referee), [Step 4](#step-4-freeze-a-machine))
3. *How does leader election with a lease work, and what does it not guarantee?* Strong answer: one row, renew, take over, gap, two believers, token. ([Step 5](#step-5-do-you-need-a-leader))
4. *What goes wrong with cron at the change to summer time?* Strong answer: missing and double hours, UTC, `AddDate`, identity of the run. ([Step 6](#step-6-3-oclock-isnt-always-3-oclock))
5. *Design an ordering system for 500 cafés.* Strong answer: ask, calculate, one order from end to end, pull plugs, operate. ([Step 7](#step-7-the-whole-building))

## Cheat sheet

| Task | How |
| --- | --- |
| Plan once | `UNIQUE (job, planned)`, `ON CONFLICT DO NOTHING` |
| Take one, atomically | `UPDATE ... WHERE id = (SELECT ... LIMIT 1) RETURNING ...` |
| In PostgreSQL | the same, with `FOR UPDATE SKIP LOCKED` in the `SELECT` |
| Recognise the owner | `AND token = ?`, 0 rows: lost |
| Finish at `SIGTERM` | `context.WithoutCancel(ctx)` |
| Stop with a reason | `context.WithCancelCause`, `context.Cause(ctx)` |
| Freeze, wake up | `kill -STOP PID`, `kill -CONT PID` |
| Time zones in the container | `import _ "time/tzdata"` |
| Kubernetes: the last run is still busy | CronJob, `concurrencyPolicy`: `Allow` starts the next one beside it (default, only if they don't disturb each other), `Forbid` leaves the new one out (a backup), `Replace` stops the old one (only the newest result counts) |
| Kubernetes: too late | CronJob: `startingDeadlineSeconds` |

## Primary sources

- [How to do distributed locking](https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html) by Martin Kleppmann: the article about fencing tokens
- [Kubernetes: Leases](https://kubernetes.io/docs/concepts/architecture/leases/) and [CronJob](https://kubernetes.io/docs/concepts/workloads/controllers/cron-jobs/)
- [Google SRE book: Distributed periodic scheduling with cron](https://sre.google/sre-book/distributed-periodic-scheduling/)
- [PostgreSQL: SKIP LOCKED](https://www.postgresql.org/docs/current/sql-select.html#SQL-FOR-UPDATE-SHARE)

```next
7 July, 3 a.m. One machine is off, one is asleep, one works. In the morning, there is a report. One. The tax office doesn't call.
You have built a protocol, a store, a queue, a door, a truth and a clock. All of it lies in `~/code`, on your laptop. "And how does it get to the customer?" asks Mira. "Does everyone have to install Go?" Now the last stage begins: your program goes out into the world. First, it gets as small as possible, and gets a signature.
/programming/go/46-releasing/ | Building and releasing
```
