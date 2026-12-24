---
title: Context
description: Say "never mind" to a whole tree of work. Cancelling, timeouts, deadlines, causes, values, and a clean stop on Ctrl+C.
sidebar:
  label: Context
  order: 23
---

*Tested with Go 1.27.5 on Linux (x86-64). Time: about 75 minutes with the exercises.*

```story
A guest opens the web shop, waits three seconds, sighs and closes it. On your server, the work goes on: the database searches, the supplier is asked, the bakery calculates. For an answer that nobody will ever read.
On a normal day, this is only a waste. On the day of the big sale, guests press "reload" ten times. Each time, the full work starts again, and the old one goes on. At 10:04, the shop stands still, busy with the past.
"When a guest leaves," says Lena, "I call into the kitchen: never mind table 4!" Yes. And how does your program do that?
```

```guess
? You stop a goroutine from outside. Which command does Go have for it?
- `kill(g)`
- `g.Stop()`
+ None
! A goroutine can only be **asked** to stop, and it must listen. If one could kill it from outside, it might die with the key in its hand or with half a file on the disk. Go has a common way of asking: the context.
```

## The basics first

A **context** is a small object that you hand down through all functions. It carries one question: "is this work still wanted?"

```go title="nevermind/main.go"
package main

import (
	"context"
	"fmt"
	"time"
)

func bake(ctx context.Context, cake string) error {
	for step := 1; step <= 5; step++ {
		select {
		case <-time.After(30 * time.Millisecond):
			fmt.Println(cake, "step", step)
		case <-ctx.Done():
			fmt.Println("putting everything away")
			return ctx.Err()
		}
	}
	return nil
}

func main() {
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()

	go func() {
		time.Sleep(75 * time.Millisecond)
		fmt.Println("the guest has left")
		cancel()
	}()

	fmt.Println("result:", bake(ctx, "carrot cake"))
}
```

```text
carrot cake step 1
carrot cake step 2
the guest has left
putting everything away
result: context canceled
```

- **`context.Background()`** is the root: never cancelled. It is made in `main`.
- **`context.WithCancel(parent)`** makes a child and a function `cancel`. Whoever calls it says: "never mind".
- **`ctx.Done()`** is a [channel](/programming/go/21-channels/) that is closed at this moment. So it works in every `select`.
- **`ctx.Err()`** says why: `context canceled` or `context deadline exceeded`. The first reason stays, even if the time runs out later as well.

By convention, the context is the **first parameter** and is called `ctx`.

```scene
title "Never mind" runs down the tree
g person 0,0.6 "guest" "closes the page"
h server 30,0.6 "request" "ctx"
d db 65,0 "database" "ctx"
s cloud 65,1.2 "supplier" "ctx"
b cafe 100,0 "bakery" "ctx"
step The request has a context. All further work gets it, or a child of it. | h>d "ctx" blue; h>s "ctx" blue; d>b "ctx" blue | hi h
step The guest leaves. The server cancels the context of this request. | g>h "gone" red | hi g
step All children are cancelled at the same moment. Everybody who listens stops. | h>d "cancel" red; h>s "cancel" red; d>b "cancel" red | hi d,s,b
```

:::tip[First visit?]
Remember: first parameter, always hand it on, always `defer cancel()`. The most frequent form is [the timeout](#timeouts-and-deadlines).
:::

## Why this matters

Work that nobody wants any more is not just useless. It takes memory, connections and time from those who still wait. Many big failures of services go like this: something gets slow, people press "reload", and the server works on more and more old requests. It drowns, although there are not more guests than usual.

With a context in every function, the load disappears together with the guest.

## Objectives

After this page you can:

- pass a context through all functions of a program
- limit time with timeouts and deadlines
- stop a whole tree of goroutines, at the first error too
- give the reason for a stop
- end a program cleanly on Ctrl+C and on `SIGTERM`
- say what belongs into context values, and what does not

## Prerequisites

- [Channels](/programming/go/21-channels/): `select`, closing as a signal
- [Errors](/programming/go/11-errors/)

## Mental model

```mermaid
flowchart TD
  B["Background: the root"] --> S["program: until Ctrl+C"]
  S --> R1["request 1: until the guest leaves"]
  S --> R2["request 2"]
  R1 --> D["database: at most 2 s"]
  R1 --> P["supplier: at most 500 ms"]
```

Cancelling works **downwards**, never upwards. If the supplier takes too long, only this branch is cut. If request 1 is cancelled, its database and its supplier go too. Request 2 notices nothing. If the program stops, everything stops.

## In depth

### Timeouts and deadlines

```go title="deadline/main.go"
package main

import (
	"context"
	"errors"
	"fmt"
	"time"
)

func supplier(ctx context.Context, needs time.Duration) (string, error) {
	select {
	case <-time.After(needs):
		return "1290 cents", nil
	case <-ctx.Done():
		return "", ctx.Err()
	}
}

func price(ctx context.Context, needs time.Duration) (string, error) {
	ctx, cancel := context.WithTimeout(ctx, 50*time.Millisecond)
	defer cancel()
	p, err := supplier(ctx, needs)
	if err != nil {
		return "", fmt.Errorf("ask supplier: %w", err)
	}
	return p, nil
}

func main() {
	ctx := context.Background()
	fmt.Println(price(ctx, 10*time.Millisecond))

	_, err := price(ctx, 10*time.Second)
	fmt.Println(err)
	fmt.Println("too slow:", errors.Is(err, context.DeadlineExceeded))
	fmt.Println("cancelled:", errors.Is(err, context.Canceled))
}
```

```text
1290 cents <nil>
ask supplier: context deadline exceeded
too slow: true
cancelled: false
```

- **`WithTimeout(ctx, d)`**: in `d` from now. **`WithDeadline(ctx, t)`**: at the time `t`.
- **The shorter one wins.** If the parent has only 20 ms left, a child with 50 ms ends after 20 ms too. A child can never get more than its parent has.
- **`defer cancel()` always**, even if all went well. It frees the timer and the entry in the parent at once. If you forget it, `go vet` complains (`lostcancel`).

### Who listens?

A context does nothing by itself. **Each place that waits must look at it.** The library does it for you nearly everywhere:

| Instead of | Take |
| --- | --- |
| `http.Get(url)` | `http.NewRequestWithContext(ctx, ...)` |
| `db.Query(...)` | `db.QueryContext(ctx, ...)` |
| `exec.Command(...)`: [start another program](/programming/go/27-command-line-tools/#start-other-programs) | `exec.CommandContext(ctx, ...)` |
| `slog.Info(...)` | `slog.InfoContext(ctx, ...)` |
| `time.Sleep(d)` | `select` with `time.After(d)` and `ctx.Done()` |

For thinking work, ask in between, for example every thousandth round: `if ctx.Err() != nil { return ctx.Err() }`.

Let's see it with a real server and a real client. As in lesson 20, `r` is the question of the guest, and `w` is where the answer goes. The client first builds the question with `http.NewRequestWithContext`: context, method (`GET`: "give me"), address, content (`nil`: none). `Do` sends it.

```go title="request/main.go"
package main

import (
	"context"
	"fmt"
	"net/http"
	"net/http/httptest"
	"time"
)

func main() {
	left := make(chan string, 1)
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		select {
		case <-time.After(5 * time.Second):
			fmt.Fprintln(w, "your price")
		case <-r.Context().Done():
			left <- "server: the guest has left, " + r.Context().Err().Error()
		}
	}))
	defer srv.Close()

	ctx, cancel := context.WithTimeout(context.Background(), 100*time.Millisecond)
	defer cancel()
	req, err := http.NewRequestWithContext(ctx, http.MethodGet, srv.URL, nil)
	if err != nil {
		fmt.Println(err)
		return
	}
	start := time.Now()
	_, err = http.DefaultClient.Do(req)
	fmt.Println("client:", err != nil, "after", time.Since(start).Round(100*time.Millisecond))
	fmt.Println(<-left)
}
```

```text
client: true after 100ms
server: the guest has left, context canceled
```

The web server of Go gives each request a context, `r.Context()`. It is cancelled when the connection closes. So "never mind" travels **through the network**, from one program to the next.

### The first error stops all

The morning check asks the branches at the same time. If one step fails, the rest is often useless:

```bash
mkdir -p ~/code/firsterr && cd ~/code/firsterr
go mod init example.com/firsterr
cat > main.go <<'END'
package main

import (
	"context"
	"errors"
	"fmt"
	"time"

	"golang.org/x/sync/errgroup"
)

func step(ctx context.Context, name string, d time.Duration, err error) error {
	select {
	case <-time.After(d):
		if err != nil {
			return fmt.Errorf("%s: %w", name, err)
		}
		fmt.Println(name, "done")
		return nil
	case <-ctx.Done():
		fmt.Println(name, "stopped early")
		return ctx.Err()
	}
}

func main() {
	g, ctx := errgroup.WithContext(context.Background())
	g.Go(func() error { return step(ctx, "milk", 10*time.Millisecond, nil) })
	g.Go(func() error { return step(ctx, "beans", 50*time.Millisecond, errors.New("sold out")) })
	g.Go(func() error { return step(ctx, "cake", 10*time.Second, nil) })

	start := time.Now()
	fmt.Println("result:", g.Wait())
	fmt.Println("in less than a second:", time.Since(start) < time.Second)
}
END
go mod tidy 2>/dev/null && go run .
```

```text
go: creating new go.mod: module example.com/firsterr
milk done
cake stopped early
result: beans: sold out
in less than a second: true
```

`errgroup.WithContext` gives you a context that is cancelled at the first error. It is also cancelled as soon as `Wait` returns, **even if all went well**. So use it only inside the group, and the old one for what comes afterwards. The cake is not awaited any more.

### Why was it stopped? Causes

`context canceled` is a poor message at three in the morning. With `Cause`, you give a reason:

```go title="cause/main.go"
package main

import (
	"context"
	"errors"
	"fmt"
)

func main() {
	ctx, cancel := context.WithCancelCause(context.Background())
	child, stop := context.WithCancel(ctx)
	defer stop()

	cancel(errors.New("oven 2 is on fire"))
	<-child.Done()
	fmt.Println(child.Err())
	fmt.Println(context.Cause(child))
}
```

```text
context canceled
oven 2 is on fire
```

The reason runs down with it. `WithTimeoutCause` does the same for timeouts.

### Ctrl+C and `SIGTERM`: stop cleanly

When you press Ctrl+C, the system sends the signal `SIGINT`. Systemd, Docker and Kubernetes send `SIGTERM`, wait for a while and then kill the program hard. Use the time in between:

```bash
mkdir -p ~/code/clean && cd ~/code/clean
cat > main.go <<'END'
package main

import (
	"context"
	"fmt"
	"os/signal"
	"syscall"
	"time"
)

func main() {
	ctx, stop := signal.NotifyContext(context.Background(), syscall.SIGINT, syscall.SIGTERM)
	defer stop()

	fmt.Println("open")
	orders := 0
	tick := time.NewTicker(50 * time.Millisecond)
	defer tick.Stop()
	for {
		select {
		case <-tick.C:
			orders++
		case <-ctx.Done():
			stop()
			fmt.Println("closing:", context.Cause(ctx))
			fmt.Println("some orders saved:", orders > 5)
			return
		}
	}
}
END
go build -o clean main.go
./clean &
sleep 0.5
kill -TERM $!
wait $!; echo "exit code $?"
```

```text
open
closing: terminated signal received
some orders saved: true
exit code 0
```

`signal.NotifyContext` turns the signal into a cancelled context. Since Go 1.26, `context.Cause` even names the signal. After the first signal, call `stop()` (like `cancel`, it may be called several times, only the first call counts): then a **second** Ctrl+C ends the program at once, in case the cleaning up hangs.

If you want to **react** to a signal and go on, for example load the settings anew at `SIGHUP`, use `signal.Notify(ch, syscall.SIGHUP)`. It puts the signal into your channel, and it never waits. If nobody is receiving at that moment, the signal is lost. So the channel needs one place: `make(chan os.Signal, 1)`.

If the context is the root of your whole program, this one line stops everything in an orderly way, down to the last database question. This is called a **graceful shutdown**. You will finish it for a web server in [HTTP servers](/programming/go/30-http-servers/).

### Work that must go on

The guest has paid and closes the page. The payment must be written down **in spite of that**. Its context is cancelled, though. So make one that keeps the values (the next section is about them), but no longer the end:

```go norun
saveCtx, cancel := context.WithTimeout(context.WithoutCancel(ctx), 5*time.Second)
defer cancel()
err := savePayment(saveCtx, payment)
```

`WithoutCancel` cuts the connection upwards. **Give it a time limit of its own at once**, or it could hang forever.

### Values: a small backpack

A context can also carry values. This is for things that belong to the **request** and must go through many layers, although the functions in between do not care: the number of the request, the trace, who is logged in.

Some languages have a secret place for this that belongs to the thread. Go has none, on purpose, and it also has no function that gives you the number of the current goroutine. What belongs to the request is passed on visibly: as a parameter, or in `ctx`. Also into the goroutines that you start in between.

```go title="values/main.go"
package main

import (
	"context"
	"fmt"
)

type requestIDKey struct{}

func withRequestID(ctx context.Context, id string) context.Context {
	return context.WithValue(ctx, requestIDKey{}, id)
}

func requestID(ctx context.Context) string {
	id, _ := ctx.Value(requestIDKey{}).(string)
	return id
}

func save(ctx context.Context) { fmt.Printf("[%s] saving\n", requestID(ctx)) }

func main() {
	ctx := withRequestID(context.Background(), "r-7731")
	save(ctx)
	save(context.Background())
}
```

```text
[r-7731] saving
[] saving
```

- **The key is an own, private type.** So no other package can use the same key by chance.
- **Each `WithValue` is a new link in a chain**, and `ctx.Value` searches it link by link. So never write `ctx = context.WithValue(ctx, ...)` in a loop: the chain gets longer in each round, and the memory too. In the loop, take a new variable: `one := context.WithValue(ctx, ...)`.
- **Two small functions** around it, and nobody has to see the key.
- **No parameters in disguise!** The database, the amount, the options do not belong here. In the signature, one could no longer see what the function needs, and the compiler could not help.

### Rules, short

1. First parameter, `ctx context.Context`. Not in a struct.
2. Hand it on. A `context.Background()` in the middle of the code cuts the wire.
3. `defer cancel()` directly after making it.
4. Never `nil`. If you don't know yet which one: `context.TODO()`. It says so honestly.
5. Return `ctx.Err()`, wrapped. Then the caller can tell "cancelled" from "broken".

## Worked example: a budget of time

The page "today's offers" must answer within 100 ms. It asks two sources. **Step 1: which ones are needed?** Prices: without them, no page. Pictures: nice to have. **Step 2: the budget** belongs to the whole, not to each part. **Step 3: what is not ready in time is left out.**

```go title="budget/main.go"
package main

import (
	"context"
	"fmt"
	"time"
)

func source(ctx context.Context, d time.Duration, v string) (string, error) {
	select {
	case <-time.After(d):
		return v, nil
	case <-ctx.Done():
		return "", ctx.Err()
	}
}

func offers(ctx context.Context) (string, error) {
	ctx, cancel := context.WithTimeout(ctx, 100*time.Millisecond)
	defer cancel()

	pictures := make(chan string, 1)
	go func() {
		p, err := source(ctx, 3*time.Second, "pictures")
		if err != nil {
			p = "(no pictures today)"
		}
		pictures <- p
	}()

	prices, err := source(ctx, 20*time.Millisecond, "prices")
	if err != nil {
		return "", fmt.Errorf("offers: %w", err)
	}
	return prices + " + " + <-pictures, nil
}

func main() {
	start := time.Now()
	fmt.Println(offers(context.Background()))
	fmt.Println(time.Since(start).Round(20 * time.Millisecond))

	impatient, cancel := context.WithTimeout(context.Background(), 5*time.Millisecond)
	defer cancel()
	fmt.Println(offers(impatient))
}
```

```text
prices + (no pictures today) <nil>
100ms
 offers: context deadline exceeded
```

**Step 4: look at the second call.** The caller had only 5 ms. Our own limit of 100 ms did not matter any more. And in both cases, no goroutine stays behind, because the picture source listens and the channel has room for one.

## Demo lab: a stoppable copy

Time: 20 minutes. You copy "a large file" that can be cancelled with Ctrl+C, and nothing half-done stays behind.

1. Write it:

   ```bash
   mkdir -p ~/code/copy && cd ~/code/copy
   cat > main.go <<'END'
   package main

   import (
   	"context"
   	"errors"
   	"fmt"
   	"io"
   	"os"
   	"os/signal"
   	"time"
   )

   // reader returns the error of the context as soon as it is cancelled.
   type reader struct {
   	ctx context.Context
   	r   io.Reader
   }

   func (r reader) Read(p []byte) (int, error) {
   	if err := r.ctx.Err(); err != nil {
   		return 0, err
   	}
   	time.Sleep(10 * time.Millisecond) // a slow disk
   	return r.r.Read(p)
   }

   func save(ctx context.Context, name string, src io.Reader) (err error) {
   	tmp := name + ".part"
   	f, err := os.Create(tmp)
   	if err != nil {
   		return err
   	}
   	defer func() {
   		err = errors.Join(err, f.Close())
   		if err != nil {
   			os.Remove(tmp)
   			return
   		}
   		err = os.Rename(tmp, name)
   	}()
   	_, err = io.Copy(f, reader{ctx, src})
   	return err
   }

   func main() {
   	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt) // another name for SIGINT
   	defer stop()
   	src := io.LimitReader(neverEnding{}, 10<<20) // 10 MiB
   	if err := save(ctx, "big.bin", src); err != nil {
   		fmt.Fprintln(os.Stderr, "copy:", err)
   		os.Exit(1)
   	}
   	fmt.Println("done")
   }

   // neverEnding gives zero bytes without an end.
   type neverEnding struct{}

   func (neverEnding) Read(p []byte) (int, error) { return len(p), nil }
   END
   go build -o copy main.go
   timeout -s INT 0.5 ./copy; ls
   ./copy; ls
   ```

   ```text
   copy: context canceled
   copy
   main.go
   done
   big.bin
   copy
   main.go
   ```

   `timeout -s INT 0.5` presses Ctrl+C for you after half a second.

2. Look at the two tricks: the context is hidden in a [`Reader`](/programming/go/10-interfaces/#ioreader-the-other-side), so `io.Copy` need not know it. And the file gets its real name only at the very end. So there is never a half `big.bin`.

3. (This `reader` is one of the rare cases where a context may stand in a struct: it lives only for one call.)

## Exercises

**Recall**

1. What does `ctx.Done()` return?
2. Why `defer cancel()`, even if everything went well?
3. In which direction does cancelling work?

**Apply**

4. Write `func sleep(ctx context.Context, d time.Duration) error` that can be interrupted.
5. Build a context with 2 seconds into the [morning check](/programming/go/20-goroutines/#worked-example-the-morning-check), for all branches together.
6. Write a loop that tries something every 10 ms, until it works or the context ends.

**Troubleshoot**

7. In the log: `context deadline exceeded`, after 80 ms. But your timeout is 5 seconds. Where do you look?
8. After Ctrl+C, the program needs 30 seconds to end. What is probably missing?
9. All requests fail with `context canceled`, directly after the start. In the code: `ctx, cancel := context.WithTimeout(...)`, `cancel()`, `return ctx`. What is wrong?

**Design**

10. Should a function of a library have its own timeout, or leave it to the caller?
11. A colleague puts the database connection into the context. What do you say?
12. After an order, a mail should be sent. The request is already answered. Which context does the mail get?

<details>
<summary>Solutions</summary>

1. A channel that is closed when the context ends.
2. It frees the timer and the entry in the parent at once.
3. Downwards, to all children.
4. `select { case <-time.After(d): return nil; case <-ctx.Done(): return ctx.Err() }`.
5. `ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)`, `defer cancel()`, and in `check` a `http.NewRequestWithContext(ctx, http.MethodGet, url, nil)`.
6. For example:

    ```go
    package main

    import (
    	"context"
    	"errors"
    	"fmt"
    	"time"
    )

    func until(ctx context.Context, try func() error) error {
    	tick := time.NewTicker(10 * time.Millisecond)
    	defer tick.Stop()
    	for {
    		err := try()
    		if err == nil {
    			return nil
    		}
    		select {
    		case <-tick.C:
    		case <-ctx.Done():
    			return fmt.Errorf("%w, last try: %w", ctx.Err(), err)
    		}
    	}
    }

    func main() {
    	ctx, cancel := context.WithTimeout(context.Background(), 200*time.Millisecond)
    	defer cancel()
    	n := 0
    	fmt.Println(until(ctx, func() error {
    		if n++; n < 3 {
    			return errors.New("not yet")
    		}
    		return nil
    	}), n)
    	fmt.Println(until(ctx, func() error { return errors.New("never") }))
    }
    ```

    ```text
    <nil> 3
    context deadline exceeded, last try: never
    ```

7. The parent has a shorter limit. It was used up by earlier steps, or the client has set it.
8. Something waits without listening: `time.Sleep`, a request without a context, a channel without `ctx.Done()`.
9. `cancel()` is called before the context is used. It belongs to the function that uses the context: return `ctx` **and** `cancel`.
10. The caller knows best how much time there is. A library may have a generous upper limit as a default, which can be changed.
11. No. It is a fixed part of the program and belongs into a struct or into a parameter.
12. Not that of the request: it is cancelled soon. `context.WithoutCancel(ctx)` with a new limit, or better a queue, so that a crash does not lose the mail.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `bash ~/learn/labs/programming/go/23-context/break.sh`. It makes `~/code/broken23`.

**What Lena reports:** "The shop asks three suppliers and has a limit of 400 ms for all of them. But it always takes more than 3 seconds. And the log says that all of them answered, even the slow one."

It should print `fast: 100`, `middle: 200`, `slow: context deadline exceeded`, and `in time: true`.

<details>
<summary>Solution</summary>

1. `ask` makes a new `context.Background()` for itself and throws away the one it got. So the wire is cut. Hand on `ctx`.
2. `query` uses `time.Sleep`. Nobody can interrupt that. Use a `select` with `time.After(d)` and `<-ctx.Done()`, and return `ctx.Err()`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Where does the context stand in a function?
- In a global variable
+ As the first parameter
- As the last result
! Its name is `ctx`.

? Which function makes a context with a time limit of 2 seconds from now? Type its name after `context.`
= WithTimeout
! `WithDeadline` takes a point in time.

? The parent has 20 ms left. The child gets `WithTimeout(ctx, time.Second)`. When does the child end?
+ After 20 ms
- After a second
- After 1020 ms
! A child never gets more time than its parent.

? A child is cancelled. What happens to the parent?
+ Nothing
- It is cancelled too
- It waits for the child
! It works only downwards.

? What belongs after each `WithCancel` or `WithTimeout`? Type the statement.
= defer cancel()
! `go vet` notices it if you forget.

? How does a goroutine learn that it should stop?
- Go ends it from outside
+ It listens to `ctx.Done()`
- It gets a panic
! It must cooperate.

? Which signal do Docker and Kubernetes send first?
- SIGKILL
+ SIGTERM
- SIGHUP
! Then they wait for some seconds, and then SIGKILL comes.

? What may be put into the values of a context?
+ The number of the request
- The database
- The price of the cake
! Only things that belong to the request and go through all layers.

? What does `context.Cause(ctx)` tell you?
+ The reason that was given for the cancelling
- The name of the function
- The time that is left
! Without a reason, it is the same as `ctx.Err()`.

? You find `context.Background()` deep inside a function that has a `ctx` parameter. What does it mean?
- It is faster
+ The wire is cut: cancelling doesn't get through
- It is the same
! Hand on the one you got.
```

## Common mistakes

- **`context.Background()` in the middle.**
- **`cancel` thrown away:** `ctx, _ := context.WithTimeout(...)`.
- **A context in a struct** that lives longer than the request.
- **Timeouts everywhere, invented without a plan.** Give the whole a budget.
- **Treating `context canceled` as a mistake.** If the guest has left, this is no reason for an alarm.

## In production

- **Timeouts get shorter from outside to inside.** The browser waits 30 s, the proxy 10 s, the service 5 s, the database 2 s. The other way round, the outer one gives up while the inner one goes on working.
- **Kubernetes** waits 30 seconds after `SIGTERM` by default. Your clean stop must be ready before that.
- **Count the reasons separately:** guest left, time over, real error. They have three different cures.

## The same idea in other languages

- **[Python](/programming/python/30-asyncio/):** `asyncio.timeout(2)` and `task.cancel()`. There, an exception flies into the task from outside.
- **[Rust](/programming/rust/31-how-async-works/):** whoever drops a `Future` cancels it. `tokio::time::timeout` sets a limit, `CancellationToken` is close to a context.
- **Shell:** `timeout 5 command` sends a signal after 5 seconds.

## Oral questions

1. *What is a context for?* Strong answer: cancelling, deadlines, values of a request, a tree, work that nobody wants. ([Why](#why-this-matters))
2. *How does cancelling get through to a database question?* Strong answer: handed on as the first parameter, library listens, network is closed. ([Who listens](#who-listens))
3. *How do you stop a service cleanly?* Strong answer: `NotifyContext`, take nothing new, finish, limit, second signal. ([Ctrl+C](#ctrlc-and-sigterm-stop-cleanly))
4. *What belongs into context values?* Strong answer: request number, trace, user, private key type, no parameters. ([Values](#values-a-small-backpack))
5. *What must go on even though the request is over?* Strong answer: payment, audit, `WithoutCancel` with own limit, or a queue. ([Work that must go on](#work-that-must-go-on))

## Cheat sheet

| Task | Code |
| --- | --- |
| Root | `context.Background()` in `main` |
| Cancel | `ctx, cancel := context.WithCancel(ctx); defer cancel()` |
| Limit | `context.WithTimeout(ctx, 2*time.Second)` |
| Listen | `select { case <-ctx.Done(): return ctx.Err() ... }` |
| Ask in a loop | `if err := ctx.Err(); err != nil { return err }` |
| Signals | `signal.NotifyContext(ctx, syscall.SIGINT, syscall.SIGTERM)` |
| First error stops all | `g, ctx := errgroup.WithContext(ctx)` |
| Reason | `context.WithCancelCause`, `context.Cause(ctx)` |
| Cut loose | `context.WithoutCancel(ctx)` |
| Was it the time? | `errors.Is(err, context.DeadlineExceeded)` |

## Primary sources

- [Package `context`](https://pkg.go.dev/context)
- [The Go blog: Go Concurrency Patterns: Context](https://go.dev/blog/context)
- [The Go blog: Contexts and structs](https://go.dev/blog/context-and-structs)
- [Package `os/signal`](https://pkg.go.dev/os/signal)

```next
"Never mind table 4!" is heard down to the last corner of the kitchen.
You now have goroutines, channels, locks and contexts: flour, eggs, butter and sugar. But nobody eats flour. Which cakes do experienced people always bake from them?
/programming/go/24-patterns/ | Concurrency patterns
```
