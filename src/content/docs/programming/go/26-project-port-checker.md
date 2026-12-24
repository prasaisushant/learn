---
title: "Project: port checker"
description: Build a fast and polite port checker. Thousands of connections at once, three kinds of answers, limits, progress, a clean stop, and tests without a network.
sidebar:
  label: "Project: port checker"
  order: 26
---

*Tested with Go 1.27.5 on Linux (x86-64). Time: about 3 hours.*

```story
"We have a new firewall," says Tom on the phone. "Everything should be shut, except the web shop. Can you check it?"
A server has 65,535 doors. If you knock at each one and wait a second, it takes 18 hours. Tom wants to know before lunch.
But the port checker is also a tool with which burglars look for open windows. So before the first line, there is a rule, and it is not about Go.
```

:::caution[Only your own doors]
Check only computers that belong to you, or whose owner has allowed it **in writing**. In many countries, scanning foreign systems is punishable or at least a reason to lose your job or your internet connection. All examples here go to your own computer, `127.0.0.1`.
:::

```guess
? You knock at a door, and **nothing** happens. No "come in", no "go away". What does that tell you?
- The door is open
- The door is shut
+ Somebody in between swallows the knocking, probably a firewall
! There are three answers and not two: open, closed (somebody says "no" at once) and silence. Silence is the expensive one, because you must wait until your patience ends. Most of the work of a port checker is waiting for silence.
```

## The basics first

What happens when you knock? A TCP connection begins with three messages. If you know [Networking](/networking/), you have met them:

```scene
title Three possible answers
c laptop 0,0.6 "you" "SYN: may I come in?"
o server 100,0 "port 443" "open"
r server 100,0.75 "port 25" "closed"
f firewall 100,1.5 "port 22" "firewall in front"
step Open: the server answers "yes, please" (SYN-ACK). It takes a few milliseconds. | c>o "SYN" blue; o>c "SYN-ACK" green | hi o
step Closed: the system answers "nobody here" (RST). Just as fast. | c>r "SYN" blue; r>c "RST" red | hi r
step Filtered: the firewall throws the message away. Silence. You wait until your timeout. | c>f "SYN" blue | hi f
```

In Go, one call does all of this: `net.DialTimeout("tcp", "127.0.0.1:443", time.Second)`. No error means open. "Connection refused" means closed. A timeout means silence.

**Never take plain `net.Dial` in a tool.** It has no limit of its own. At a silent firewall, it waits until Linux gives up, and that takes about two minutes.

**A name can hide a dead server.** `shop.example.com` may have four addresses. `net.Dial` tries them one after the other and is happy with the **first** one that answers. So three may be dead, and your check says "open". If you want to know about each one, ask for the list, `addrs, err := net.DefaultResolver.LookupHost(ctx, name)`, and check every address by itself.

For this project, only one package is new: `net`, for connections.

| Part | What it does |
| --- | --- |
| `net.Listen("tcp", address)` | opens a door: from now on, others can connect |
| `l.Addr()` | the address of this door, useful after `127.0.0.1:0` ("give me any free one") |
| `net.Dialer`, `DialContext` | knocks at somebody's door, and stops when the context ends |
| `net.Conn` | the open line. You can write into it, read from it, and must close it |
| `net.Pipe()` | a line inside the program, with two ends, for tests |

Everything else you know. It uses the [worker pool](/programming/go/24-patterns/), the [context](/programming/go/23-context/), [errors](/programming/go/11-errors/) with types, and a [table of tests](/programming/go/16-testing/).

:::tip[How to use this page]
As in the [first project](/programming/go/15-project-disk-report/): read the step, try it yourself, then compare.
:::

## Why this matters

"Which ports are open?" is the first question about every server, for the one who protects it and for the one who attacks it. The professional tool is `nmap`, and you should know it. But a small one of your own can do things that `nmap` can't: compare with what **should** be open, run every night in your pipeline, and answer in your format. And it is the best exercise there is for concurrency with limits.

## Objectives

After this project you can:

- tell apart open, closed and filtered by the kind of the error
- run thousands of connections with a limit and stay within the limit for open files
- show progress without disturbing the output
- stop cleanly at any time and show what you have so far
- test network code with real local servers and with a fake dialer

## Prerequisites

- Lessons [20](/programming/go/20-goroutines/) to [25](/programming/go/25-concurrency-faults/)
- Ports and TCP, for example from the [networking course](/networking/)

## Mental model

```mermaid
flowchart LR
  P["ports 1-1024"] --> C["channel"] --> W["200 workers: dial, wait, name the answer"] --> R["results"] --> S["sort, compare with the wish"] --> O["output, exit code"]
  X["Ctrl+C"] -.-> C
```

## Step 1: one door

```go title="knock/main.go"
package main

import (
	"context"
	"errors"
	"fmt"
	"net"
	"syscall"
	"time"
)

func main() {
	l, err := net.Listen("tcp", "127.0.0.1:0") // 0: the system chooses a free port
	if err != nil {
		fmt.Println(err)
		return
	}
	open := l.Addr().String()

	c, err := net.DialTimeout("tcp", open, time.Second)
	fmt.Println("open:  ", err)
	c.Close()

	l.Close() // now nobody listens there any more
	_, err = net.DialTimeout("tcp", open, time.Second)
	fmt.Println("closed:", errors.Is(err, syscall.ECONNREFUSED))

	_, err = net.DialTimeout("tcp", open, time.Nanosecond) // no patience at all
	fmt.Println("silent:", errors.Is(err, context.DeadlineExceeded))
}
```

```text
open:   <nil>
closed: true
silent: true
```

The two errors can be asked for with [`errors.Is`](/programming/go/11-errors/#is-it-this-error-errorsis), although they lie several boxes deep: the package `net` wraps the error of the operating system.

There are more kinds of errors. "No route to host" is often the answer of a firewall that says "no" with a message of its own (firewalld does so), so we count it as filtered, as the tool `nmap` does. "Network is unreachable" and "too many open files" are different. They are **our own** problem. If we counted them as "closed", the report would be a lie. So we need a fourth state: `failed`, with the error.

## Step 2: the package

```bash
mkdir -p ~/code/ports/knock && cd ~/code/ports
go mod init example.com/ports
```

```go title="ports/knock/knock.go"
// Package knock finds out which TCP ports of a host are open.
package knock

import (
	"cmp"
	"context"
	"errors"
	"net"
	"os"
	"slices"
	"strconv"
	"sync"
	"syscall"
	"time"
)

// State is the answer of a port.
type State int

const (
	Open     State = iota // somebody listens
	Closed                // the host said no
	Filtered              // no answer, or a firewall that refuses
	Failed                // we could not even ask, see Result.Err
)

// String takes the name by its place: 0 is open. A new state needs an entry here too.
func (s State) String() string {
	return [...]string{"open", "closed", "filtered", "failed"}[s]
}

// Result is the answer of one port.
type Result struct {
	Port  int
	State State
	Err   error
}

// Checker knows how to ask. The zero value is ready to use.
type Checker struct {
	Workers int           // questions at the same time, default 200
	Timeout time.Duration // patience for each port, default 1s
	Done    func(Result)  // if set, called for each result, never at the same time

	// Dial can be replaced in tests.
	Dial func(ctx context.Context, network, addr string) (net.Conn, error)
}

// Check asks all ports of host. If ctx ends early, it returns what it knows
// so far together with the reason.
func (c *Checker) Check(ctx context.Context, host string, ports []int) ([]Result, error) {
	workers := cmp.Or(c.Workers, 200)
	todo := make(chan int)
	found := make(chan Result)

	go func() {
		defer close(todo)
		for _, p := range ports {
			select {
			case todo <- p:
			case <-ctx.Done():
				return
			}
		}
	}()

	var wg sync.WaitGroup
	for range min(max(workers, 1), len(ports)) {
		wg.Go(func() {
			for p := range todo {
				r := c.one(ctx, host, p)
				if ctx.Err() != nil && r.State != Open {
					return // the answer is not true, we were interrupted
				}
				found <- r
			}
		})
	}
	go func() { wg.Wait(); close(found) }()

	results := make([]Result, 0, len(ports))
	for r := range found {
		results = append(results, r)
		if c.Done != nil {
			c.Done(r)
		}
	}
	slices.SortFunc(results, func(a, b Result) int { return cmp.Compare(a.Port, b.Port) })
	return results, context.Cause(ctx)
}

func (c *Checker) one(ctx context.Context, host string, port int) Result {
	dial := c.Dial
	if dial == nil {
		dial = new(net.Dialer).DialContext
	}
	ctx, cancel := context.WithTimeout(ctx, cmp.Or(c.Timeout, time.Second))
	defer cancel()

	conn, err := dial(ctx, "tcp", net.JoinHostPort(host, strconv.Itoa(port)))
	if err == nil {
		conn.Close()
		return Result{Port: port, State: Open}
	}
	return Result{Port: port, State: classify(err), Err: err}
}

func classify(err error) State {
	switch {
	case errors.Is(err, syscall.ECONNREFUSED):
		return Closed
	case errors.Is(err, os.ErrDeadlineExceeded), errors.Is(err, context.DeadlineExceeded):
		return Filtered
	case errors.Is(err, syscall.EHOSTUNREACH): // a firewall that refuses with a message of its own
		return Filtered
	default:
		return Failed
	}
}
```

(If the **name** can't be found, the error is a `*net.DNSError` with a field `IsNotFound`. Here, it counts as `Failed`. If you want to report it separately, ask for it with `errors.AsType[*net.DNSError](err)` **before** the time-out, because a question to the DNS can time out too.)

Read it slowly, part by part:

- **The pool** from lesson 24: a channel distributes, n workers take, one goroutine closes at the end.
- **`cmp.Or(c.Workers, 200)`**: the first value that isn't zero. So the zero value of `Checker` is useful.
- **`context.WithTimeout(ctx, ...)` for each door**, as a child of the big one. Ctrl+C ends all of them.
- **`ctx.Err() != nil && r.State != Open`**: if we were interrupted, "filtered" would be a lie. It was only our own impatience.
- **`Done` is called by the collecting loop**, thus by a single goroutine. The user needs no lock.
- **`net.JoinHostPort`** also builds IPv6 addresses correctly: `[::1]:80`. Never with `host + ":" + port`.
- **`Dial` as a field** is the socket for the tests, a [function in place of an interface](/programming/go/10-interfaces/).

## Step 3: tests without a network

The real network is slow, and nobody has a firewall in his pocket. So the tests plug in their own `Dial`:

```go title="ports/knock/knock_test.go"
package knock

import (
	"context"
	"errors"
	"fmt"
	"net"
	"slices"
	"strings"
	"sync/atomic"
	"syscall"
	"testing"
	"testing/synctest"
	"time"
)

// fakeDial: ports below 10 are open, below 20 closed, below 30 silent, the rest broken.
func fakeDial(ctx context.Context, _, addr string) (net.Conn, error) {
	var port int
	fmt.Sscanf(addr[strings.LastIndex(addr, ":")+1:], "%d", &port) // read the number behind the last colon
	switch {
	case port < 10:
		a, b := net.Pipe()
		b.Close()
		return a, nil
	case port < 20:
		return nil, fmt.Errorf("dial: %w", syscall.ECONNREFUSED)
	case port < 30:
		<-ctx.Done()
		return nil, ctx.Err()
	}
	return nil, errors.New("too many open files")
}

func TestStates(t *testing.T) {
	synctest.Test(t, func(t *testing.T) {
		c := Checker{Dial: fakeDial, Timeout: time.Minute}
		got, err := c.Check(t.Context(), "shop", []int{25, 1, 35, 15})
		if err != nil {
			t.Fatal(err)
		}
		var text []string
		for _, r := range got {
			text = append(text, fmt.Sprint(r.Port, " ", r.State))
		}
		want := []string{"1 open", "15 closed", "25 filtered", "35 failed"}
		if !slices.Equal(text, want) {
			t.Errorf("got %v, want %v", text, want)
		}
	})
}

func TestLimitAndTime(t *testing.T) {
	synctest.Test(t, func(t *testing.T) {
		var now, most atomic.Int64
		c := Checker{Workers: 10, Dial: func(ctx context.Context, _, _ string) (net.Conn, error) {
			n := now.Add(1)
			defer now.Add(-1)
			// Remember the highest number: as long as mine is higher, try to put it in.
			// If somebody was faster, CompareAndSwap says false, and we look again.
			for m := most.Load(); n > m && !most.CompareAndSwap(m, n); m = most.Load() {
			}
			<-ctx.Done()
			return nil, ctx.Err()
		}}
		start := time.Now()
		c.Check(t.Context(), "shop", make([]int, 100))
		if most.Load() != 10 {
			t.Errorf("%d at once, want 10", most.Load())
		}
		if d := time.Since(start); d != 10*time.Second {
			t.Errorf("100 silent ports, 10 workers, 1s each: took %v, want 10s", d)
		}
	})
}

func TestCancel(t *testing.T) {
	synctest.Test(t, func(t *testing.T) {
		ctx, cancel := context.WithTimeout(t.Context(), 1500*time.Millisecond)
		defer cancel()
		c := Checker{Workers: 1, Dial: fakeDial}
		got, err := c.Check(ctx, "shop", []int{1, 21, 22, 23})
		if !errors.Is(err, context.DeadlineExceeded) {
			t.Errorf("err = %v", err)
		}
		if len(got) != 2 {
			t.Errorf("got %v, want only the two ports that were really asked", got)
		}
	})
}

func TestRealServer(t *testing.T) {
	l, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Skip("no network here:", err)
	}
	defer l.Close()
	port := l.Addr().(*net.TCPAddr).Port
	got, err := new(Checker).Check(t.Context(), "127.0.0.1", []int{port})
	if err != nil || len(got) != 1 || got[0].State != Open {
		t.Errorf("got %v, %v; want port %d open", got, err, port)
	}
}
```

```bash
cd ~/code/ports && go vet ./... && go test -race ./...
```

```text title="Example run"
ok  	example.com/ports/knock	(cached)
```

"100 silent ports, 10 workers, 1 second each: exactly 10 seconds." In a [bubble](/programming/go/25-concurrency-faults/#tests-in-which-time-flies), this is checked to the nanosecond, in no time. And each bubble also proves that no goroutine stays behind, even after the stop in `TestCancel`.

## Step 4: the program

What does Tom want to type? `ports -ports 1-1024 -want 80,443 10.0.5.2`. And the answer should be made for him, not for you: **what differs from the wish?**

```go title="ports/main.go"
// Ports checks which TCP ports of a host are open. Use it only on your own systems.
package main

import (
	"context"
	"errors"
	"flag"
	"fmt"
	"io"
	"os"
	"os/signal"
	"slices"
	"strconv"
	"strings"
	"syscall"
	"time"

	"example.com/ports/knock"
)

var errDiffers = errors.New("the open ports are not the wanted ones")

func main() {
	ctx, stop := signal.NotifyContext(context.Background(), syscall.SIGINT, syscall.SIGTERM)
	defer stop()
	err := run(ctx, os.Args[1:], os.Stdout, os.Stderr)
	switch {
	case err == nil, errors.Is(err, flag.ErrHelp):
	case errors.Is(err, errDiffers):
		os.Exit(1)
	default:
		fmt.Fprintln(os.Stderr, "ports:", err)
		os.Exit(2)
	}
}

func run(ctx context.Context, args []string, out, errOut io.Writer) error {
	fl := flag.NewFlagSet("ports", flag.ContinueOnError)
	fl.SetOutput(errOut)
	list := fl.String("ports", "1-1024", "ports to check, such as 22,80,8000-8100")
	want := fl.String("want", "", "ports that should be open, and no others")
	workers := fl.Int("workers", 200, "questions at the same time")
	timeout := fl.Duration("timeout", time.Second, "patience for each port")
	progress := fl.Bool("progress", false, "show how far the check is")
	if err := fl.Parse(args); err != nil {
		return err
	}
	if fl.NArg() != 1 {
		return errors.New("want exactly one host")
	}
	ports, err := parsePorts(*list)
	if err != nil {
		return err
	}
	wanted, err := parsePorts(*want)
	if err != nil {
		return err
	}
	for _, p := range wanted {
		if !slices.Contains(ports, p) {
			return fmt.Errorf("port %d is in -want, but not in -ports", p)
		}
	}
	if *workers < 1 {
		return errors.New("-workers must be 1 or more")
	}

	start := time.Now()
	count := map[knock.State]int{}
	asked := 0
	c := knock.Checker{Workers: *workers, Timeout: *timeout, Done: func(r knock.Result) {
		count[r.State]++
		if asked++; *progress && asked%1000 == 0 {
			fmt.Fprintf(errOut, "\r%d of %d", asked, len(ports))
		}
	}}
	results, err := c.Check(ctx, fl.Arg(0), ports)
	if *progress {
		fmt.Fprint(errOut, "\r                    \r")
	}

	var open []int
	var failed error // one example is enough
	for _, r := range results {
		switch r.State {
		case knock.Open:
			open = append(open, r.Port)
		case knock.Failed:
			failed = r.Err
		}
	}
	fmt.Fprintf(out, "open: %v\n", open)
	fmt.Fprintf(errOut, "%d closed, %d filtered, %d failed, %v\n",
		count[knock.Closed], count[knock.Filtered], count[knock.Failed], time.Since(start).Round(100*time.Millisecond))

	if err != nil {
		return fmt.Errorf("stopped after %d of %d ports: %w", len(results), len(ports), err)
	}
	if count[knock.Failed] > 0 {
		return fmt.Errorf("%d ports could not be asked, try fewer -workers: %w", count[knock.Failed], failed)
	}
	if *want == "" {
		return nil
	}
	return compare(out, wanted, open)
}

func compare(out io.Writer, wanted, open []int) error {
	var err error
	for _, p := range open {
		if !slices.Contains(wanted, p) {
			fmt.Fprintf(out, "%d is OPEN, but should not be\n", p)
			err = errDiffers
		}
	}
	for _, p := range wanted {
		if !slices.Contains(open, p) {
			fmt.Fprintf(out, "%d is NOT open, but should be\n", p)
			err = errDiffers
		}
	}
	return err
}

// parsePorts reads a list such as "22,80,8000-8100".
func parsePorts(s string) ([]int, error) {
	var out []int
	if s == "" {
		return nil, nil
	}
	for part := range strings.SplitSeq(s, ",") {
		first, last, isRange := strings.Cut(part, "-")
		a, err := strconv.ParseUint(first, 10, 16) // decimal, must fit into 16 bits: at most 65535
		if err != nil {
			return nil, fmt.Errorf("ports %q: %w", part, err)
		}
		b := a
		if isRange {
			if b, err = strconv.ParseUint(last, 10, 16); err != nil {
				return nil, fmt.Errorf("ports %q: %w", part, err)
			}
		}
		if a == 0 || b < a {
			return nil, fmt.Errorf("ports %q: want 1 to 65535, small number first", part)
		}
		for p := a; p <= b; p++ {
			out = append(out, int(p))
		}
	}
	return out, nil
}
```

Results go to the output, progress and numbers to the **error output**. So `ports ... > result.txt` contains only the result, and Tom still sees that something is happening. With `-progress`, `\r` moves the cursor back to the beginning of the line, so the next number overwrites the old one.

## Step 5: knock at your own computer

Three small servers play the shop. One of them should not be there:

```bash
cd ~/code/ports && go vet ./... && go build -o ports .
cat > /tmp/doors.go <<'END'
package main

import (
	"fmt"
	"net"
	"time"
)

func main() {
	for _, a := range []string{"127.0.0.1:18080", "127.0.0.1:18443", "127.0.0.1:16379"} {
		l, err := net.Listen("tcp", a)
		if err != nil {
			fmt.Println(err)
			return
		}
		defer l.Close()
	}
	time.Sleep(10 * time.Minute)
}
END
go build -o /tmp/doors /tmp/doors.go && (/tmp/doors > /tmp/doors.log 2>&1 & echo $! > /tmp/doors.pid)
sleep 0.5
./ports -ports 16000-19000 127.0.0.1
echo "exit code $?"
./ports -ports 16000-19000 -want 18080,18443,18081 127.0.0.1 2>/dev/null
echo "exit code $?"
```

```text title="Example run"
open: [16379 18080 18443]
2998 closed, 0 filtered, 0 failed, 100ms
exit code 0
open: [16379 18080 18443]
16379 is OPEN, but should not be
18081 is NOT open, but should be
exit code 1
```

There is an open Redis (16379), and something is missing on 18081. **That** is an answer for Tom. And because the exit code is 1, a timer can run it each night and send a message.

## Step 6: the limits of the world

```bash
time ./ports -ports 1-65535 127.0.0.1
(ulimit -n 50; ./ports -ports 16000-19000 -workers 200 127.0.0.1); echo "exit code $?"
timeout -s INT 0.3 ./ports -ports 1-65535 -workers 5 127.0.0.1 2>&1
kill $(cat /tmp/doors.pid)
```

```text title="Example run"
open: [16379 18080 18443]
65532 closed, 0 filtered, 0 failed, 600ms

real	0m0.595s
user	0m0.893s
sys	0m0.925s
open: [18443]
1995 closed, 0 filtered, 1005 failed, 0s
ports: 1005 ports could not be asked, try fewer -workers: dial tcp 127.0.0.1:19000: socket: too many open files
exit code 2
open: [16379 18080 18443]
23612 closed, 0 filtered, 0 failed, 300ms
ports: stopped after 23615 of 65535 ports: interrupt signal received
```

All 65,535 doors in about a second, on your own computer, where every "no" comes at once.

**With a firewall it is different.** Calculate it: 65,535 silent doors, one second each, 200 at once: 328 seconds. With 1000 workers, 66. So why not 50,000 workers?

- **Open files:** each connection is a file. `ulimit -Hn` says how many you may have. (`ulimit -n`, often 1024, is only the soft limit, a kind of suggestion. A Go program raises it by itself at the start, up to the hard one. For a running program, look into `/proc/PID/limits`.) Above, with a limit of 50, our tool said honestly that it could not ask some ports. A worse one would say "closed".
- **The network in between:** a small router keeps a list of all connections. If it is full, others lose theirs. Then your "check" is an attack.
- **Wrong answers:** if packets are lost because of the load, open doors look filtered.

`ulimit -n 50` in brackets applies only inside the brackets. It is a nice way to try out limits.

## Exercises

**Recall**

1. What is the difference between "closed" and "filtered"?
2. Why does `Check` close `found` in a goroutine of its own?
3. Why is there a state `Failed`?

**Apply**

4. Add an option `-retry 1`: a filtered port is asked a second time before it counts as filtered. Why is this a good idea?
5. Show the name of the service next to the number: `net.LookupPort` works the other way round, so take a small map for 22, 25, 80, 443, 5432, 6379.
6. Read the first line that a server sends by itself (SSH and mail servers do), with a time limit of half a second: `conn.SetReadDeadline`.
7. Write table tests for `parsePorts`, and a fuzz test: whatever comes in, all numbers in the result lie between 1 and 65535.

**Troubleshoot**

8. The tool says "0 open" for a server whose website works. Name three reasons.
9. With `-workers 5000`, there are fewer open ports than with 200. Why?

**Design**

10. How would you check 200 servers with 100 ports each? Where does the limit belong: per server or in total?
11. The security team wants to see your nightly check in advance. What do you tell them, and why?
12. How would UDP change the tool?

<details>
<summary>Solutions</summary>

1. Closed: the host says "no" at once. Filtered: silence until the timeout, or a firewall that says "no route to host".
2. The loop in `Check` must receive while the workers are still sending. If it waited itself, nobody would receive: a deadlock.
3. So that our own problems (such as too many open files) do not count as an answer of the other side.
4. In `one`: if the state is `Filtered` and `ctx.Err() == nil`, ask again. A single lost packet otherwise gives a wrong alarm.
5. `var names = map[int]string{22: "ssh", 25: "smtp", ...}` in `main`, not in the package `knock`.
6. After connecting: `conn.SetReadDeadline(time.Now().Add(500 * time.Millisecond))`, then `bufio.NewReader(conn).ReadString('\n')`. A timeout here is no error, only a silent server.
7. Cases: `80`, `1-3`, `22,80-81`, ``, `0`, `65536`, `9-3`, `a`, `80,`. The fuzz test must allow errors, but check the numbers in good results.
8. Wrong range of ports. A firewall blocks you, but not the others. The name leads to several addresses (IPv6 and IPv4) and you asked another one.
9. Lost packets, a full connection list in a router, or the limit for open files.
10. Both. In total because of your own open files, and per server out of politeness, for example 20 for each one. A mixed order also helps: not all ports of one server one after the other.
11. Time, source address, targets, speed, a contact. Otherwise your check looks like an attack in their alarms, or worse, they switch the alarm off.
12. UDP has no "come in". An open port often says nothing at all, so open and filtered look the same. One must send a question that the service understands.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run `bash ~/learn/labs/programming/go/26-project-port-checker/break.sh`. It makes `~/code/broken26`, a tiny checker with a fake network. Start it with `go run .`.

**What Tom reports:** "It should find the ports 22 and 443, and it says how many are filtered. Sometimes a port is missing. And it needs ten seconds. With 98 silent ports, 0.2 seconds each, 4 at once, I calculate five."

Repair it, then raise the limit to 10. It should print `open [22 443], filtered 98, took 2s` each time.

<details>
<summary>Solution</summary>

1. `open = append(open, p)` and `filtered++` run in several goroutines without protection. Send the results through a channel to one collecting loop, or use a lock.
2. Each goroutine takes a token and must give it back. But the `return` in the open case jumps over `<-tokens`. After two open ports, two of the four places are lost, and everything takes twice as long. Put `defer func() { <-tokens }()` at the beginning. With `limit = 10`, it takes 98/10 × 0.2 s = 2 s.
3. Sort the result, because the order is not certain.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? You get "connection refused". What does it mean?
- A firewall swallows everything
+ The host answers, but nobody listens on this port
- The host is switched off
! The "no" comes at once.

? What does silence mean?
- The port is open
+ Probably a firewall throws the packets away
- The port is closed
! You have to wait for your timeout.

? 1000 silent ports, 100 workers, 1 second timeout. How many seconds does it take? Type the number.
= 10
! 1000 / 100 × 1 s.

? Which function builds `host:port` correctly, also for IPv6? Type it with its package.
= net.JoinHostPort
! IPv6 addresses need square brackets.

? What must you have before you scan a server?
- Its IP address
+ The permission of the owner
- Root rights
! Otherwise it may be an offence.

? `too many open files` appears. How must the tool count this port?
- As closed
- As filtered
+ As "could not be asked"
! It is our problem and not an answer of the other side.

? Why do progress and numbers go to the error output?
- They are errors
+ So that the real output can be saved or passed on alone
- It is faster
! `ports ... > result.txt` stays clean.

? How can a test check "10 seconds" without waiting?
+ With a `synctest` bubble and a fake `Dial`
- With `time.Sleep`
- Not at all
! The clock jumps when all are waiting.

? After Ctrl+C, a running question ends with an error. Why is it not counted as filtered?
+ We gave up, not the port
- Because it is slow
- Because it was open
! The answer would not be true.

? Why not simply 50,000 workers?
- Go can't start so many goroutines
+ Limits for open files, full tables in routers, lost packets and wrong answers
- The computer gets hot
! Goroutines are cheap. The world is not.
```

## Common mistakes

- **Counting every error as "closed".**
- **No limit, or a limit without a thought for the other side.**
- **Only one try**, and then an alarm at night because of one lost packet.
- **Mixing progress into the output.**
- **Scanning before asking.**

## In production

- **Compare from two places:** from outside, only the shop must be open. From inside, more is allowed.
- **Keep the wish in Git**, next to the firewall rules. Then each change is reviewed.
- **Kubernetes:** network policies often show themselves as "filtered". Your tool in a pod shows if a policy really works.

## The same idea in other languages

- **Shell:** `nc -zv -w1 host 80`, or `timeout 1 bash -c '</dev/tcp/host/80'`. One after the other.
- **Python:** `asyncio.open_connection` with a `Semaphore`. The structure is the same.
- **Rust:** `rustscan` is a well-known relative of this program.
- **`nmap`** is the professional tool: `nmap -p- host`. It also knows half-open scans, versions and operating systems.

## Oral questions

1. *What are the possible answers of a TCP port, and how do you recognize them in Go?* Strong answer: open, refused, timeout, own error, `errors.Is`. ([Step 1](#step-1-one-door))
2. *How do you limit thousands of connections, and why?* Strong answer: pool, open files, network, wrong answers. ([Step 6](#step-6-the-limits-of-the-world))
3. *How do you test network code?* Strong answer: replaceable dial, fake, bubble, one real local server. ([Step 3](#step-3-tests-without-a-network))
4. *How does the program stop in the middle and still say something true?* Strong answer: context, throw away interrupted answers, partial result with the reason. ([Step 2](#step-2-the-package))
5. *What do you do before you scan anything?* Strong answer: permission, tell the security team, limits, own systems. ([Only your own doors](#the-basics-first))

## Cheat sheet

| Task | Code |
| --- | --- |
| Connect with a limit | `net.DialTimeout("tcp", addr, time.Second)` |
| With a context | `new(net.Dialer).DialContext(ctx, "tcp", addr)` |
| Address | `net.JoinHostPort(host, "443")` |
| Refused? | `errors.Is(err, syscall.ECONNREFUSED)` |
| Timeout while connecting? | `errors.Is(err, context.DeadlineExceeded)` |
| Timeout while reading? | `errors.Is(err, os.ErrDeadlineExceeded)` |
| Any free port for tests | `net.Listen("tcp", "127.0.0.1:0")` |
| Connection in memory | `a, b := net.Pipe()` |
| Limit for open files | `ulimit -Hn`, for a running program `/proc/PID/limits` |

## Primary sources

- [Package `net`](https://pkg.go.dev/net)
- [RFC 9293: Transmission Control Protocol](https://www.rfc-editor.org/rfc/rfc9293)
- [Nmap: port scanning basics](https://nmap.org/book/man-port-scanning-basics.html)

```next
At 11:40, Tom gets his list: one door open that should be shut. He is silent for a moment. "I closed that one," he says. "On the old firewall."
You can now write programs that do thousands of things at once and still know what they are doing. Up to now, you were their only user. Next week, the tools go to all four branches, to people who don't know you, who type nonsense, and who will press `-h` first.
/programming/go/27-command-line-tools/ | Command line tools
```
