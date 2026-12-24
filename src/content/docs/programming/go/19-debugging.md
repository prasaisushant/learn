---
title: Debugging
description: Find mistakes with a method instead of luck. Stack traces, structured logs, the Delve debugger, a running process, and git bisect.
sidebar:
  label: Debugging
  order: 19
---

*Tested with Go 1.27.5 on Linux (x86-64), Delve 1.28. Time: about 2 hours with the exercises.*

```story
"26 guests," says the board at the entrance of the harbour branch. There are 25 chairs, and nobody is standing.
Lena has changed something in the code. Then something else. Then she took the first change back, or was it the second one? After three hours, the board says 27.
"Stop," you say. "What do we **know**?" She thinks. "That it is wrong." That's not much. But it is the right moment to stop guessing.
```

```guess
? A program with 1000 lines gives a wrong result. How many looks do you need to find the line, if you do it cleverly?
- About 1000
- About 500
+ About 10
! Look into the middle: is the value still right there? If so, the mistake is behind it. If not, before it. Each look cuts the rest in half: 1000, 500, 250 ... 1. After 10 looks, there is only one line left. This is the whole secret.
```

## The basics first

Debugging is not a talent. It is a circle with four steps:

```scene
title The circle of debugging
s eye 0,0.6 "observe" "what exactly?"
h question 50,0 "suspect" "one sentence"
t gear 100,0.6 "check" "one look"
f tool 50,1.2 "repair" "with a test"
step **Observe.** What did you expect, what came out, with which input? Can you make it happen again? | s>h "26 instead of 25" blue | hi s
step **Suspect.** Say one sentence that can be wrong: "The counter is already wrong before the loop." | h>t "is it so?" orange | hi h
step **Check** exactly this, by looking and not by changing. If it was wrong, you have learned something. Go back. | t>h "no" gray | hi t
step Only when you can **explain** the mistake, repair it. And leave a test behind. | t>f "yes!" green | hi f
```

The most important rule: **change nothing before you know what is happening.** Each change without a reason makes a second problem out of the first.

You have four tools to look with:

| Tool | Good for |
| --- | --- |
| The message itself (stack trace) | Crashes. Read it, really |
| `fmt.Println` | Small programs, quick question |
| Logs | Programs that run somewhere else, and things that happened yesterday |
| Debugger (`dlv`) | Many variables, unknown code, a running process |

:::tip[First visit?]
Read [the stack trace](#read-the-stack-trace) and do the first [session with Delve](#the-debugger-delve). The part about [running programs](#look-into-a-running-program) is for your first night shift.
:::

## Why this matters

Studies that watch programmers show: a third to half of the time goes into finding mistakes. Beginners change things until it works. Then they don't know **why** it works, and it comes back. People with experience change nothing for a long time, and then one line.

In production, this counts double. There, you often can't try things out. You must ask the running program, without disturbing it.

## Objectives

After this page you can:

- read a stack trace, and know the usual panics
- put logs into a program that can still be used in a year
- stop a program, look into it and go on, with Delve
- look into a running process without ending it
- find the commit that broke something, with `git bisect`

## Prerequisites

- [Errors](/programming/go/11-errors/)
- [Testing](/programming/go/16-testing/)

## Mental model

```boxes
title 1000 lines, 10 looks
row look 1
seg fine up to here | | green | 5
seg the mistake is here | | orange | 5
row look 2
seg fine | | green | 7
seg here | | orange | 3
row look 3
seg fine | | green | 7
seg here | | orange | 1
seg not needed | | gray | 2
```

Cut in half. Not only code: also the input (does half of the file still show it?), the time (since which commit?) and the parts (is it the server or the client?).

## In depth

### Read the stack trace

```go title="crash/main.go" fails
package main

import "fmt"

type table struct{ guests []string }

func (t *table) first() string { return t.guests[0] }

func greet(tables map[int]*table, n int) {
	fmt.Println("hello", tables[n].first())
}

func main() {
	tables := map[int]*table{4: {[]string{"Þórdís"}}, 5: {}}
	greet(tables, 4)
	greet(tables, 5)
}
```

```text title="Example run"
hello Þórdís
panic: runtime error: index out of range [0] with length 0

goroutine 1 [running]:
main.(*table).first(...)
	/home/mira/code/crash/main.go:7
main.greet(0x552de0?, 0x3aee77784e70?)
	/home/mira/code/crash/main.go:10 +0xa5
main.main()
	/home/mira/code/crash/main.go:16 +0x1ce
exit status 2
```

1. **The first line** says what happened, with numbers: index 0, length 0. The slice is empty.
2. **`goroutine 1 [running]`**: which strand of the program.
3. **Then the calls**, the newest one on top. Two lines for each: the function with its arguments as raw numbers, and the place in the file.
4. **Go down to the first line of your own code.** Often the top ones belong to the library. Here it is `main.go:7`.
5. **And further down:** *who* called it, and why with an empty table? `main.go:16` gives the answer: table 5. The mistake is often not where it crashes, but where the bad value comes from.

**One case where step 4 misleads.** If the first line ends with `[recovered, repanicked]`, somebody has caught the panic with `recover`, looked at it, and called `panic` again. Your topmost line is then only this second place. The real one stands **below** the next line that begins with `panic(`. (Whoever writes `log.Fatal(r)` there instead of `panic(r)` throws the whole trace away.)

The usual ones:

| Message | Nearly always |
| --- | --- |
| `invalid memory address or nil pointer dereference` | a pointer, map entry or interface that is `nil`, often after an ignored error |
| `index out of range [5] with length 5` | `<=` in place of `<`, or an empty list |
| `assignment to entry in nil map` | `make` was forgotten |
| `interface conversion: ... is string, not int` | assertion without `ok` |
| `close of closed channel`, `send on closed channel` | who closes? see [Channels](/programming/go/21-channels/) |
| `all goroutines are asleep - deadlock!` | everybody is waiting for everybody |
| `concurrent map writes` | a missing lock, see [Shared memory](/programming/go/22-shared-memory/) |

### Printing, but well

There is nothing wrong with `fmt.Println`. Three tricks make it better:

```go title="printing/main.go"
package main

import (
	"fmt"
	"os"
)

type guest struct {
	Name  string
	Table int
}

func main() {
	g := guest{"Tom ", 0}
	p := &g

	fmt.Println(g)
	fmt.Printf("%+v\n", g)
	fmt.Printf("%#v\n", g)
	fmt.Printf("name=%q type=%T pointer?=%t\n", g.Name, p, p != nil)
	fmt.Fprintf(os.Stderr, "DEBUG guest=%+v\n", *p)
}
```

```text
{Tom  0}
{Name:Tom  Table:0}
main.guest{Name:"Tom ", Table:0}
name="Tom " type=*main.guest pointer?=true
DEBUG guest={Name:Tom  Table:0}
```

- **`%+v`** shows the names of the fields, **`%#v`** the whole form as in the code. It also shows a difference that `%v` hides: `[]int(nil)` or `[]int{}`, both print `[]` otherwise.
- **`%q`** shows what you can't see: `"Tom "` has a space at the end.
- **Write to the error output**, with a word such as `DEBUG`. Then it does not mix with the real output, and you find all of them again before the commit: `grep -rn DEBUG .`

### Logs: messages to your future self

For small tools, there is the old package `log`: `log.Println` writes a line with the time to stderr, and `log.Fatal` then also ends the program with code 1. For a service, that's too little: nobody sits in front of the screen. The package `log/slog` writes lines that people **and** machines can read:

```go title="logs/main.go"
package main

import (
	"errors"
	"log/slog"
	"os"
	"time"
)

func main() {
	opts := &slog.HandlerOptions{
		Level: slog.LevelInfo,
		ReplaceAttr: func(groups []string, a slog.Attr) slog.Attr {
			if a.Key == slog.TimeKey {
				return slog.Time(a.Key, time.Date(2030, 5, 6, 7, 30, 0, 0, time.UTC)) // only for this page
			}
			return a
		},
	}

	log := slog.New(slog.NewTextHandler(os.Stdout, opts))
	log.Info("shop open", "branch", "harbour", "tables", 25)
	log.Debug("nobody sees this")
	log.Error("order lost", "order", 7731, "err", errors.New("disk full"))

	js := slog.New(slog.NewJSONHandler(os.Stdout, opts)).With("service", "orders", "version", "1.4.2")
	js.Warn("slow answer", "ms", 812, slog.Group("guest", "table", 4, "name", "Þórdís"))
}
```

```text
time=2030-05-06T07:30:00.000Z level=INFO msg="shop open" branch=harbour tables=25
time=2030-05-06T07:30:00.000Z level=ERROR msg="order lost" order=7731 err="disk full"
{"time":"2030-05-06T07:30:00Z","level":"WARN","msg":"slow answer","service":"orders","version":"1.4.2","ms":812,"guest":{"table":4,"name":"Þórdís"}}
```

- After the text come **pairs**: name, value, name, value. So you can later search for `order=7731`, and not for a sentence that somebody has reworded.
- **Levels.** `Debug`: details, only for searching a mistake. `Info`: something important and normal ("shop open"). `Warn`: strange, but the work goes on ("second attempt needed"). `Error`: something failed, and somebody should look. The handler decides from which level on something is written, in production usually from `Info`. If everything is an `Error`, soon nobody looks any more.
- **`TextHandler`** for people, **`JSONHandler`** for a log system such as Loki or Elasticsearch.
- **What becomes of the values in JSON?** An error becomes its text. A struct loses its private fields, without a word. And a `time.Duration` becomes a bare number of nanoseconds: `1500000000` (in the `TextHandler`, it's `1.5s`). So write the unit into the name, `"took_ms", d.Milliseconds()`.
- **`slog.SetDefault(logger)`** makes this one the logger for `slog.Info` and all its sisters. It also catches the old package `log`: each `log.Printf` in some library now comes out here, as `INFO`. If you only let lines from `Warn` on through, they are gone. `slog.SetLogLoggerLevel` gives them another level.
- **`With`** gives all further lines these pairs. (It returns a **new** logger, the old one stays as it was.) `WithGroup("db")` puts all later pairs into a drawer: `db.rows=3`, or `"db":{"rows":3}` in JSON.
- **`slog.Group("guest", ...)`** puts several pairs under one name. In JSON, this becomes the nested part `"guest":{...}`.
- (`ReplaceAttr` is only here because this page needs a fixed time. It is also the place to hide secrets. Another option, `AddSource: true`, writes the file and line of the log call into each line. If you call `slog` through a small helper of your own, it always shows the line in the **helper**. So better call the logger directly.)

What belongs into a log? **What happened, to which thing, with which result**, and the number of the request. What does not: passwords, tokens, whole addresses of guests. And no log line in a loop with a million rounds.

**A line that isn't written can still cost something.** In `log.Debug("order", "all", describe(order))`, `describe` is called even if `Debug` is switched off, because arguments are always calculated first. If it's expensive, ask before: `if log.Enabled(ctx, slog.LevelDebug) { ... }`. Or give the type a method `LogValue() slog.Value`: `slog` only calls it when the line is really written.

**`LogValue` can also hide a secret, but only at the outermost place.** Look closely at the second line:

```go title="hidden/main.go"
package main

import (
	"log/slog"
	"os"
)

type Token string

func (Token) LogValue() slog.Value { return slog.StringValue("***") }

type User struct {
	Name  string
	Token Token
}

type SafeUser User

func (u SafeUser) LogValue() slog.Value {
	return slog.GroupValue(slog.String("name", u.Name)) // only what may be seen
}

func main() {
	opts := &slog.HandlerOptions{ReplaceAttr: func(g []string, a slog.Attr) slog.Attr {
		if a.Key == slog.TimeKey {
			return slog.Attr{} // no time, so that the page stays the same
		}
		return a
	}}
	log := slog.New(slog.NewTextHandler(os.Stdout, opts))
	u := User{"Lena", "pw1"}
	log.Info("login", "token", u.Token)
	log.Info("login", "user", u)
	log.Info("login", "user", SafeUser(u))
}
```

```text
level=INFO msg=login token=***
level=INFO msg=login user="{Name:Lena Token:pw1}"
level=INFO msg=login user.name=Lena
```

`slog` asks only the value that you hand over, not the fields inside it. So the password is in the log. Either the **outer** type gets a `LogValue` that names the harmless fields. Or the secret also gets `String` and `MarshalText`, as in [lesson 9](/programming/go/09-structs-and-methods/), which work inside too.

A very practical trick: a level that can be changed while the program runs. `var level slog.LevelVar`, `opts.Level = &level`, and later `level.Set(slog.LevelDebug)`, for example when a signal arrives.

### The debugger: Delve

A debugger stops the program at a line. Then you look around. For Go, it is called Delve:

```bash norun
go install github.com/go-delve/delve/cmd/dlv@latest
```

The patient is the board from the story:

```go title="board/main.go"
package main

import "fmt"

type visit struct {
	name string
	in   bool
}

func count(visits []visit) int {
	guests := map[string]bool{}
	n := 0
	for _, v := range visits {
		if v.in && !guests[v.name] {
			n++
		}
		if !v.in && guests[v.name] {
			n--
		}
		guests[v.name] = v.in
	}
	return n
}

func main() {
	visits := []visit{
		{"Mira", true}, {"Tom", true}, {"Tom", false},
		{"Þórdís", true}, {"Þordis", false},
	}
	fmt.Println("guests:", count(visits))
}
```

```text
guests: 2
```

Mira is there, Tom has gone, Þórdís came and went. It should be 1. Suspicion: "Somebody goes, and nothing is taken off." So we stop at line 17, where guests are taken off, but only when somebody goes:

```bash norun
cd ~/code && dlv debug board/main.go
```

You now have a prompt, `(dlv)`. After it, type the commands that you see here:

```text norun
(dlv) break main.go:17
Breakpoint 1 set at 0x4b6590 for main.count() ./board/main.go:17
(dlv) condition 1 !v.in
(dlv) continue
> [Breakpoint 1] main.count() ./board/main.go:17 (hits goroutine(1):1 total:1) (PC: 0x4b6590)
    12:		n := 0
    13:		for _, v := range visits {
    14:			if v.in && !guests[v.name] {
    15:				n++
    16:			}
=>  17:			if !v.in && guests[v.name] {
    18:				n--
    19:			}
    20:			guests[v.name] = v.in
    21:		}
    22:		return n
(dlv) print v.name
"Tom"
(dlv) print guests
map[string]bool [
	"Mira": true, 
	"Tom": true, 
]
(dlv) continue
> [Breakpoint 1] main.count() ./board/main.go:17 (hits goroutine(1):2 total:2) (PC: 0x4b6590)
    12:		n := 0
    13:		for _, v := range visits {
    14:			if v.in && !guests[v.name] {
    15:				n++
    16:			}
=>  17:			if !v.in && guests[v.name] {
    18:				n--
    19:			}
    20:			guests[v.name] = v.in
    21:		}
    22:		return n
(dlv) print v.name
"Þordis"
(dlv) print guests
map[string]bool [
	"Mira": true, 
	"Tom": false, 
	"Þórdís": true, 
]
(dlv) exit
```

How to read it: `=>` marks the line that comes **next**. It has not run yet. So `print guests` shows the state before it. `hits goroutine(1):2 total:2` counts how often this point was reached, and `PC` is the address in the program.

There it is, in the last line: she came as `Þórdís` and left as `Þordis`. The program is right, and the **data** is wrong: two doors write the name in two ways. You would never have found this by reading the code.

| Command | Short | Effect |
| --- | --- | --- |
| `break main.go:17` | `b` | stop at this line, `break main.count` stops at a function |
| `condition 1 !v.in` | `cond` | stop at point 1 only if this is true |
| `continue` | `c` | run on to the next stop |
| `next` | `n` | one line further, do not go into functions |
| `step`, `stepout` | `s`, `so` | go into a function, go out again |
| `print x.y[2]` | `p` | show a value |
| `locals`, `args` | | all variables here |
| `stack` | `bt` | who has called whom |
| `goroutines` | `grs` | all goroutines, then `goroutine 7` changes to one |
| `restart` | `r` | from the beginning, the stops remain |
| `exit` | `q` | leave |

- **A test:** `dlv test . -- -test.run TestCount`. Everything after `--` goes to the test program, and there the options have `test.` in front. This is the best way: a small test that shows the mistake, and the debugger in it.
- **In the editor** (VS Code, GoLand), all this is one click at the left side of the line. It is Delve too.
- **Strange jumps, variables "optimized out"?** The compiler has rearranged the code. `dlv debug` turns this off. For a finished program, build it with `go build -gcflags='all=-N -l'`.

### Look into a running program

The board service hangs. It does not crash, it says nothing, it simply does nothing. The first question is always: *where is it standing?*

(In this program, `go waitForOven(done)` starts a function that runs beside `main`. `<-done` waits for a message, and nobody ever sends one. The next two lessons explain both. Today you only need: it waits forever.)

```bash
mkdir -p ~/code/hang && cd ~/code/hang
go mod init example.com/hang
cat > main.go <<'END'
package main

import (
	"fmt"
	"time"
)

func waitForOven(done chan bool) {
	<-done
	fmt.Println("the cake is ready")
}

func main() {
	done := make(chan bool)
	go waitForOven(done)
	fmt.Println("board is running")
	time.Sleep(time.Hour)
}
END
go build -o hang . && (./hang & echo $! > pid; sleep 1; kill -QUIT $(cat pid); wait) 2>&1 | grep -E '^(board|SIGQUIT|main\.|goroutine .*(sleep|chan receive))|hang/main.go'
```

```text title="Example run"
go: creating new go.mod: module example.com/hang
board is running
SIGQUIT: quit
goroutine 1 gp=0x4452ea781e0 m=nil [sleep]:
main.main()
	/home/mira/code/hang/main.go:17 +0xbc fp=0x4452eadaeb8 sp=0x4452eadae68 pc=0x49a23c
goroutine 7 gp=0x4452ea79860 m=nil [chan receive]:
main.waitForOven(...)
	/home/mira/code/hang/main.go:9
main.main.gowrap1()
	/home/mira/code/hang/main.go:15 +0x19 fp=0x4452eab4fe0 sp=0x4452eab4f98 pc=0x49a279
	/home/mira/code/hang/main.go:15 +0x76
```

**The signal `SIGQUIT`** (in the terminal: Ctrl+\\) makes every Go program print all its goroutines and then end. (The `grep` leaves out the goroutines of Go itself, and `gp`, `m`, `fp`, `sp`, `pc` are addresses for the people who build Go. `+0xbc` is the place inside the compiled function. `gowrap1` is a small function that Go has made out of your `go` line.) In square brackets stands the reason why each one waits:

- **`sleep`**: in `time.Sleep`.
- **`chan receive`**: waits for a value from a channel. With `, 40 minutes` behind it, you have found your problem.
- **`IO wait`**: waits for the network. **`select`**: for one of several things. **`sync.Mutex.Lock`**: for a lock.

For services, there is a way that ends nothing: the package `net/http/pprof` shows the same list at an address. It comes in [Concurrency faults](/programming/go/25-concurrency-faults/).

Delve can also enter a running process: `dlv attach PID`. Attention: **it stops the whole program** while you look. Never do this to a service with guests in it. (On many systems, you need `sudo`, because of the setting `kernel.yama.ptrace_scope`.) If the process runs in a pod, start Delve there without a screen, `dlv attach 1 --headless --listen=127.0.0.1:4000 --api-version=2`, open a way with `kubectl port-forward pod/shop 4000`, and connect from your laptop: `dlv connect 127.0.0.1:4000`.

In there, `bt` shows the stack, `frame 2` goes to the third of its lines, and `locals` shows the variables **of this place**. At `exit`, Delve asks whether it should kill the process. Answer `n`, and it goes on running.

### After the crash: core files

A program that crashes once a week at night cannot be watched. It can leave a picture of its memory:

```bash norun
ulimit -c unlimited
GOTRACEBACK=crash ./board
dlv core ./board core.12345
```

`GOTRACEBACK=crash` means: print everything and then let the system write a **core file**. Where it lands is decided by `/proc/sys/kernel/core_pattern`. On Ubuntu, `coredumpctl` often manages it. In Delve, you can look at all variables as they were at this moment. Such a file contains the whole memory, **with all secrets**. Handle it like a password.

There is a smaller step before it. Normally, a panic shows only the goroutine that crashed. **`GOTRACEBACK=all`** in the environment of the process shows the stacks of all of them, without a core file. That costs nothing, so you can set it in every container.

### Since when is it broken? `git bisect`

"It worked last month." There are 200 commits in between. That's 8 looks:

```bash
mkdir -p ~/code/bisect && cd ~/code/bisect
git init -q . && git config user.name Lena && git config user.email lena@example.com
go mod init example.com/bisect 2>/dev/null
printf 'package tax\n\nimport "testing"\n\nfunc TestTax(t *testing.T) {\n\tif Tax(1000) != 130 {\n\t\tt.Fatal(Tax(1000))\n\t}\n}\n' > /tmp/tax_test.go
for i in $(seq 1 100); do
  rate=13; [ $i -ge 58 ] && rate=12
  printf 'package tax\n\n// Tax was edited %d times.\nfunc Tax(cents int) int { return cents * %d / 100 }\n' $i $rate > tax.go
  git add . && git commit -q -m "change number $i"
done
git bisect start HEAD $(git rev-list --max-parents=0 HEAD) >/dev/null
git bisect run sh -c 'cp /tmp/tax_test.go . && go test ./... >/dev/null 2>&1; r=$?; rm -f tax_test.go; exit $r' | grep -c Bisecting
git bisect log | tail -1
git bisect reset 2>/dev/null
```

```text title="Example run"
6
# first bad commit: [9131ee11dd293c0ca17562b663bcfc99374ec87a] change number 58
```

You give Git one good and one bad commit, and a command. It takes the middle, runs the command, takes the next middle. Exit code 0 means "good", 1 to 127 "bad" (125: "can't be tested, skip"). A hundred commits, a few seconds, and you know who, when and with which words. It is a strong reason for **small commits**: "change number 58" with five lines tells you everything. A commit with 3000 lines tells you nothing.

## Worked example: the total that is sometimes wrong

Tom reports: "Every day, about one bill in a thousand is one cent too low."

**Observe.** "Sometimes" is no information. Which bills? He sends three: 16.40, 32.80, 2.30. Do they have something in common? We can make it happen again, that's already half the way:

```go title="cent/main.go"
package main

import "fmt"

func cents(euro float64) int { return int(euro * 100) }

func main() {
	for _, e := range []float64{16.40, 32.80, 2.30, 4.20, 3.80} {
		fmt.Println(e, cents(e))
	}
}
```

```text
16.4 1639
32.8 3279
2.3 229
4.2 420
3.8 380
```

**Suspect.** "In `cents`, something is lost." The inputs are right, the outputs are not. So it must be in this one line, and there are two steps in it: `* 100` and `int(...)`.

**Check** exactly between them:

```go title="cent2/main.go"
package main

import (
	"fmt"
	"math"
)

func main() {
	e := 2.30
	fmt.Println(e * 100)
	fmt.Println(int(e * 100))
	fmt.Println(int(math.Round(e * 100)))
}
```

```text
229.99999999999997
229
230
```

**Explain.** 2.30 does not exist exactly as a binary number. Times 100 is a tiny bit less than 230, and `int` cuts everything behind the point off. Not "sometimes", but always for certain prices.

**Repair, at the root.** `math.Round` heals the symptom. The real repair is the rule from [lesson 2](/programming/go/02-values-and-types/): money is never a `float64`. The prices must come in as whole cents, or be read from text. And the three numbers of Tom become a table test.

## Demo lab: three patients

Time: 40 minutes. For each one, write down first: what do I observe, what do I suspect? Only then look.

1. Make the patients:

   ```bash
   mkdir -p ~/code/patients && cd ~/code/patients
   go mod init example.com/patients
   cat > sick.go <<'END'
   // Package sick contains three functions with one mistake each.
   package sick

   import "strings"

   // Average returns the average of the values.
   func Average(v []int) int {
   	sum := 0
   	for i := 1; i < len(v); i++ {
   		sum += v[i]
   	}
   	return sum / len(v)
   }

   // Without returns list without all entries that are equal to x.
   func Without(list []string, x string) []string {
   	for i, v := range list {
   		if v == x {
   			list = append(list[:i], list[i+1:]...)
   		}
   	}
   	return list
   }

   // Initials returns the first letters of a name: "Lena Berg" gives "LB".
   func Initials(name string) string {
   	out := ""
   	for _, w := range strings.Split(name, " ") {
   		out += string(w[0])
   	}
   	return out
   }
   END
   cat > sick_test.go <<'END'
   package sick

   import (
   	"slices"
   	"testing"
   )

   func TestAverage(t *testing.T) {
   	if got := Average([]int{4, 4, 4, 4}); got != 4 {
   		t.Errorf("got %d, want 4", got)
   	}
   }

   func TestWithout(t *testing.T) {
   	got := Without([]string{"tea", "tea", "cake", "pie"}, "tea")
   	if want := []string{"cake", "pie"}; !slices.Equal(got, want) {
   		t.Errorf("got %v, want %v", got, want)
   	}
   }

   func TestInitials(t *testing.T) {
   	for in, want := range map[string]string{"Lena Berg": "LB", "Þórdís  Jónsdóttir": "ÞJ"} {
   		if got := Initials(in); got != want {
   			t.Errorf("Initials(%q) = %q, want %q", in, got, want)
   		}
   	}
   }
   END
   go test 2>&1 | grep -E '^ *(--- FAIL|sick_test.go|panic: )'
   ```

   ```text title="Example run"
   go: creating new go.mod: module example.com/patients
   --- FAIL: TestAverage (0.00s)
       sick_test.go:10: got 3, want 4
   --- FAIL: TestWithout (0.00s)
       sick_test.go:17: got [tea cake pie], want [cake pie]
   --- FAIL: TestInitials (0.00s)
   panic: runtime error: index out of range [0] with length 0 [recovered, repanicked]
   ```

2. Debug the first one: `dlv test . -- -test.run TestAverage`, then `break sick.Average`, `continue`, and `next` a few times. Watch `i` and `sum` with `print`. Which value of `i` do you see first?

3. For `Without`, draw the slice on paper, with arrows. What happens to `list` while `range` still walks over the old one? (Compare with [Slices](/programming/go/05-slices/).)

4. For `Initials`, there are **two** mistakes. The test name with two spaces shows the first one: the word between them is empty, so `w[0]` does not exist. After the repair, the test shows the second one.

<details>
<summary>The three repairs</summary>

- `Average`: the loop begins at 1. Use `for _, x := range v`. And an empty list divides by zero: return early.
- `Without`: deleting while walking jumps over the next one. Use `slices.DeleteFunc(list, func(v string) bool { return v == x })`.
- `Initials`: `strings.Fields` in place of `Split`, and the first **letter**, not the first byte: `r, _ := utf8.DecodeRuneInString(w)`, `out += string(r)`.

</details>

## Exercises

**Recall**

1. What are the four steps of the circle?
2. In a stack trace, where do you find the last call: at the top or at the bottom?
3. What does `SIGQUIT` do to a Go program?

**Apply**

4. Write a stop in Delve that stops only when `i == 500`.
5. Build `slog` into the disk report: `Debug` for each directory, and an option `-v` that turns it on.
6. Put `defer func() { if r := recover(); r != nil { fmt.Println(r); debug.PrintStack() } }()` into a program with a panic. What is the difference to a normal crash?

**Troubleshoot**

7. The program works in the debugger, but not without it. What do you think of?
8. The log says `!BADKEY=7731`. What is wrong in the code?
9. `could not attach to pid 4711: this could be caused by a kernel security setting`. What are the options?

**Design**

10. A mistake happens about once a week, only in production. What do you prepare, so that you know more next time?
11. Your service writes 200 GB of logs per day. What do you change?
12. You have searched for two hours and are going in circles. What now?

<details>
<summary>Solutions</summary>

1. Observe, suspect, check, repair (with a test).
2. At the top.
3. It prints all goroutines with their stacks, and ends.
4. `break main.go:12`, then `condition 1 i == 500`.
5. `level := slog.LevelInfo`, `if *verbose { level = slog.LevelDebug }`, a `TextHandler` to `os.Stderr`, and `log.Debug("enter", "dir", path)`.
6. The program does not end with exit code 2, but goes on after the function. The stack is printed by you.
7. Something that depends on time: two goroutines at once, a missing wait. The debugger slows everything down. Try `go run -race`. Also: other optimization, other environment.
8. A value without a name: `log.Info("lost", 7731)` in place of `log.Info("lost", "order", 7731)`. `go vet` finds it.
9. Run with `sudo`, start the program from Delve itself, or set `kernel.yama.ptrace_scope` to 0 for a test machine. Not in production.
10. Log the input and the number of the request at the place of the crash, count how often it happens, keep the stack trace, perhaps a core file. Compare: which version, which server, which time?
11. No `Debug` in production, one line per request in place of ten, keep only a sample of the successes but all errors, shorter storage.
12. Take a break, or explain it to somebody, line by line. A rubber duck is enough: while speaking, you notice what you have only assumed.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run `bash ~/learn/labs/programming/go/19-debugging/break.sh`. It makes `~/code/broken19`.

**What Lena reports:** "The daily report should print `best table: 3 with 1200`, and `average 700`. It says table 0, and the average is much too low. No crash, no error, nothing."

Do not read the code from top to bottom. Say one suspicion for each wrong number, and check it with Delve or with one print.

<details>
<summary>Solution</summary>

1. `best table: 0 with 0`: look at `best` after the loop. Inside `if`, there is `best := s`, a **new** variable that lives only between the brackets. Write `best = s`.
2. Average: look at `n` and `sum`. The sum is right, but `n` is 6 and not 4. `len(sales)` also counts the two empty tables without sales. Count only those with `s.Cents > 0`.

`dlv debug`, `break main.go:22`, `continue`. `locals` shows `sum` and `n`, `args` shows `best` (Delve counts named results as arguments).

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What do you do first?
- Change the line that looks strange
+ Find out exactly what happens, and make it happen again
- Restart the program
! Without this, you can't know if your repair helped.

? 1000 lines, and you always look into the middle. About how many looks? Type the number.
= 10
! 2 times 2, ten times, is 1024.

? Which line of a stack trace is most interesting at first?
- The last one
+ The topmost one that belongs to your own code
- The one with `runtime`
! Then look one further down: who called it?

? Which verb shows invisible spaces in a text? Type it.
= %q
! It puts the text into quotes.

? What is wrong with `log.Info("lost", 7731)`?
- The number must be a text
+ The name for the value is missing
- `Info` is the wrong level
! `slog` wants pairs: name, value.

? Which command of Delve goes one line further without entering functions? Type it.
= next
= n
! `step` goes into the function.

? A service hangs. How do you see where all goroutines stand, without a debugger?
+ `kill -QUIT` to its PID
- `kill -9` to its PID
- `ls /proc`
! It prints all stacks and ends the program.

? What does `git bisect` do?
- It cuts a file into two halves
+ It finds the commit since which something is broken
- It repairs a bad commit
! It takes the middle each time.

? Why is `dlv attach` dangerous in production?
- It changes the program
+ The whole program stands still while you look
- It deletes the logs
! No guest gets an answer during this time.

? When is a mistake really repaired?
- When it doesn't appear any more
+ When you can explain it, and a test guards it
- When the log is empty
! What you can't explain comes back.
```

## Common mistakes

- **Several changes at once.** Then you don't know which one helped.
- **Not reading the message.** It often says the answer in the first line.
- **Suspecting the compiler or the library.** It is your code. In 999 of 1000 cases.
- **Repairing the symptom:** `if x == 26 { x = 25 }`.
- **Leaving debug lines behind.**
- **Searching in the wrong version.** Is what runs really what you have built? `go version -m` shows the commit.

## In production

- **First heal, then explain.** Go back to the last good version, then look for the reason in peace. But save logs and stacks **before** the restart.
- **The number of the request** in each log line, across all services. Then one search shows the whole way of one order.
- **Write down what happened**, without blaming anybody: what did we see, what did we believe, how could we have noticed it earlier?

## The same idea in other languages

- **[Python](/programming/python/19-debugging/):** `breakpoint()` opens `pdb`. The stack trace there is printed the other way round, with the newest call at the **bottom**.
- **Rust:** `RUST_BACKTRACE=1` shows the stack, `dbg!(x)` prints a value with file and line. `lldb` and `gdb` are the debuggers.
- **Linux:** `strace -p PID` shows what a process asks from the kernel. It works for programs in every language.

## Oral questions

1. *How do you go about finding a bug?* Strong answer: reproduce, one suspicion, check by looking, cut in half, explain, test. ([The basics](#the-basics-first))
2. *A Go service hangs in production. What do you do?* Strong answer: collect goroutine stacks (pprof or SIGQUIT), waiting reasons, logs, then restart. ([Running program](#look-into-a-running-program))
3. *What makes a good log line?* Strong answer: pairs, level, request number, no secrets, no sentence to parse. ([Logs](#logs-messages-to-your-future-self))
4. *Debugger or print?* Strong answer: size of the question, number of variables, time problems, production. ([The debugger](#the-debugger-delve))
5. *"It worked last month." How do you find the change?* Strong answer: `git bisect run` with a test, small commits. ([Bisect](#since-when-is-it-broken-git-bisect))

## Cheat sheet

| Task | Command or code |
| --- | --- |
| Show a value completely | `fmt.Printf("%+v\n", x)`, `%#v`, `%q`, `%T` |
| Log with pairs | `slog.Info("saved", "order", 7731)` |
| Debug a program | `dlv debug ./cmd/shop -- -port 8080` |
| Debug a test | `dlv test ./price -- -test.run TestTax` |
| Stop, with a condition | `break main.go:17`, `condition 1 i == 500` |
| Print the own stack | `debug.PrintStack()` from `runtime/debug` |
| All goroutines | `kill -QUIT PID` |
| Core file | `GOTRACEBACK=crash`, `dlv core PROGRAM CORE` |
| Search the commit | `git bisect start BAD GOOD`, `git bisect run COMMAND` |

## Primary sources

- [Delve: documentation](https://github.com/go-delve/delve/tree/master/Documentation)
- [Package `log/slog`](https://pkg.go.dev/log/slog)
- [Diagnostics in Go](https://go.dev/doc/diagnostics)
- [git-bisect](https://git-scm.com/docs/git-bisect)

```next
The board at the harbour says 1 now, and both doors write names in the same way. You have not guessed a single time.
Your code is tested, measured, checked, and you can look inside it. Now it may become dangerous. Four branches want to know if everything is fine, and each question takes two seconds. One after the other, that's eight. But why one after the other?
/programming/go/20-goroutines/ | Goroutines
```
