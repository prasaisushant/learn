---
title: Interview questions
description: Go interview questions from basic to advanced, each with a short answer, the details, and the question that often comes next.
sidebar:
  label: Interview questions
  order: 95
---

*For Go 1.27. Everything here is taught in the lessons, and each answer has a link to its lesson.*

These are 103 questions that people ask in interviews for work with Go: for developers, and for DevOps and platform engineers who write tools, services and controllers. The answers are closed, so that you can try first.

```cards
person | 1. Say it aloud | Read the question, and answer as if somebody sat in front of you. Knowing it and saying it are two different things
eye | 2. Compare | Open the block. "Short answer" is what you can say in 30 seconds
book | 3. Go deeper | Read the details, and open the lesson if something is new
clock | 4. Come back | Mark the questions that you missed, and try them again after some days
```

**What does a good answer look like?** First one clear sentence that answers the question. Then the reason, or how you would check it. Then one trap or one experience. And then stop talking, and let the other person ask.

```story
"Your service gets slower and slower. After a restart, all is well for a day," says the woman from the next table. She has ordered a tea and taken out a notebook.
Tom would say: "Then I restart it every night."
You say: "Then I'd first look whether the number of goroutines grows. If yes, the profile shows me where they stand. Usually somebody is waiting for an answer that never comes."
She writes something down. "And how do you know that?" You think of the evening with the price service, and smile.
```

| Topic | Questions | Basic | Intermediate | Advanced |
| --- | --- | --- | --- | --- |
| [The language](#the-language) | 19 | 9 | 9 | 1 |
| [Packages, tests and tools](#packages-tests-and-tools) | 11 | 4 | 7 | 0 |
| [Concurrency](#concurrency) | 13 | 4 | 6 | 3 |
| [Services and data](#services-and-data) | 12 | 4 | 8 | 0 |
| [Inside Go: scheduler, memory, garbage collector](#inside-go-scheduler-memory-garbage-collector) | 10 | 1 | 5 | 4 |
| [Complex systems](#complex-systems) | 11 | 0 | 5 | 6 |
| [Cloud native Go](#cloud-native-go) | 9 | 0 | 7 | 2 |
| [What is wrong here?](#what-is-wrong-here) | 6 | 1 | 4 | 1 |
| [Scenarios: what do you do?](#scenarios-what-do-you-do) | 8 | 0 | 5 | 3 |
| [How you work](#how-you-work) | 4 | 0 | 4 | 0 |

After the questions, go on with the [interview tasks](/programming/go/96-interview-tasks/). There, you write and repair code yourself.

## The language

<details>
<summary><strong>Basic</strong> · What kind of language is Go, and what is it good for?</summary>

**Short answer.** Go is compiled, has static types and a garbage collector, and concurrency is built in. It's good for network services, tools for operations, and everything that should be one small file which starts at once.

**Go deeper.** One command makes one program file without dependencies, for each system. The language is small on purpose, so that foreign code is quick to read. It's a weaker choice for user interfaces, for calculations with data (Python has the libraries), and where every microsecond of the garbage collector counts. See [Compared with other languages](/programming/go/01-first-program/#compared-with-other-languages).

**They may ask next.** *Name three programs written in Go.* Docker, Kubernetes and Terraform. That's also why it's so important for operations.

</details>

<details>
<summary><strong>Basic</strong> · What is a zero value?</summary>

**Short answer.** Each variable has a defined value from the beginning, even if you give none: `0`, `""`, `false`, and `nil` for pointers, slices, maps, channels, functions and interfaces.

**Go deeper.** That's why there is no "uninitialised memory" in Go. Good types are built so that their zero value can be used at once: `sync.Mutex`, `bytes.Buffer`, `strings.Builder`. An exception to remember: you can read from a nil map, but not write into it. See [Zero values: no box is ever empty](/programming/go/02-values-and-types/#zero-values-no-box-is-ever-empty).

**They may ask next.** *How do you tell "not given" from "zero"?* With a pointer, with a second value `ok`, or with a type such as `sql.Null[T]`.

</details>

<details>
<summary><strong>Basic</strong> · What is the difference between <code>:=</code> and <code>=</code>?</summary>

**Short answer.** `:=` creates at least one new variable and gives it a value. `=` only gives a value to a variable that exists.

**Go deeper.** The trap is called shadowing: in an inner block, `:=` creates a **new** variable with the same name, and the outer one stays as it was. This happens most often with `err` in an `if` or a loop. See [Where a name is valid: blocks and shadows](/programming/go/03-decisions-and-loops/#where-a-name-is-valid-blocks-and-shadows).

**They may ask next.** *When is `:=` not possible?* Outside of functions. There you need `var`.

</details>

<details>
<summary><strong>Basic</strong> · What is an array, what is a slice?</summary>

**Short answer.** An array has a fixed length, which is part of its type, and it's copied as a whole. A slice is a small note with three things: a pointer to an array, a length and a capacity.

**Go deeper.** A copy of a slice shows the same array. So a function can change the elements that the caller sees, but its `append` isn't seen by the caller. See [What a slice really is](/programming/go/05-slices/#what-a-slice-really-is).

**They may ask next.** *What does `cap` tell you?* How many elements fit until `append` must make a new, larger array.

</details>

<details>
<summary><strong>Intermediate</strong> · What does this print, and why?</summary>

```go
a := []int{1, 2, 3, 4}
b := a[:2]
b = append(b, 99)
fmt.Println(a, b)
```

**Short answer.** `[1 2 99 4] [1 2 99]`. `b` still has room in the array of `a`, so `append` writes over the third element.

**Go deeper.** Only if the capacity is used up does `append` make a new array. So whether two slices share something depends on numbers that you don't see. Protect yourself with `a[:2:2]` (capacity limited too) or `slices.Clone`. See [The trap: append on a shared shelf](/programming/go/05-slices/#the-trap-append-on-a-shared-shelf).

**They may ask next.** *Why must one write `b = append(b, ...)`?* Because `append` returns a new note: at least the length is different, and perhaps the pointer.

</details>

<details>
<summary><strong>Basic</strong> · What can you say about the order of a map?</summary>

**Short answer.** It's random, and different for each loop, on purpose. If you need an order, sort the keys: `slices.Sorted(maps.Keys(m))`.

**Go deeper.** Go mixes the start so that nobody relies on it by mistake. It's a frequent reason for unreliable tests. (`fmt.Println` of a map and `encoding/json` do sort the keys.) See [The order is random. On purpose](/programming/go/06-maps/#the-order-is-random-on-purpose).

**They may ask next.** *What can be a key?* Everything that can be compared with `==`: numbers, strings, structs of those. Not slices, maps or functions.

</details>

<details>
<summary><strong>Intermediate</strong> · What happens if two goroutines use the same map?</summary>

**Short answer.** Only reading is fine. As soon as one writes, it's a data race, and Go often ends the whole program with `fatal error: concurrent map writes`. `recover` doesn't help against that.

**Go deeper.** Protect it with a `sync.Mutex`, let one goroutine own it, or take `sync.Map` for the special case "written once, read often". See [Two at the same time: fatal error](/programming/go/06-maps/#two-at-the-same-time-fatal-error).

**They may ask next.** *Why did it work in the test?* The check is only done now and then. `go test -race` finds it much more reliably.

</details>

<details>
<summary><strong>Basic</strong> · What is a string in Go?</summary>

**Short answer.** A pointer and a length, showing bytes that can't be changed. Usually, the bytes are text in UTF-8.

**Go deeper.** `len(s)` counts bytes, not letters. `s[i]` is a byte. `for _, r := range s` gives runes, that is, characters of Unicode. Cutting at any byte can break a letter apart. See [How many letters?](/programming/go/07-strings/#how-many-letters).

**They may ask next.** *Why is `s += x` in a loop slow?* Each time, a new string is made and everything is copied. `strings.Builder` avoids that.

</details>

<details>
<summary><strong>Basic</strong> · When do you use a pointer?</summary>

**Short answer.** When a function shall change the original, when "nothing" must be possible, or when the value is so large that copying it is a burden.

**Go deeper.** For small structs, the value is often even faster: no allocation, no work for the garbage collector. Go has no arithmetic with pointers. It's allowed to return the address of a local variable, the compiler then puts it on the heap. See [Copy or share?](/programming/go/08-pointers/#copy-or-share).

**They may ask next.** *What happens at `*p` if `p` is nil?* A panic: `invalid memory address or nil pointer dereference`.

</details>

<details>
<summary><strong>Intermediate</strong> · Value receiver or pointer receiver?</summary>

**Short answer.** Pointer, if the method changes something, if the struct holds a lock, or if it's large. Otherwise value. And all methods of a type should be of the same kind.

**Go deeper.** A type `T` has only the methods with a value receiver in its method set, `*T` has all. So sometimes only `&x` fits an interface, not `x`. See [Pointer receivers and interfaces](/programming/go/10-interfaces/#pointer-receivers-and-interfaces).

**They may ask next.** *Why does `x.Change()` work although `x` isn't a pointer?* The compiler writes `(&x).Change()`, as long as `x` has an address.

</details>

<details>
<summary><strong>Intermediate</strong> · How does an interface work, and who writes it?</summary>

**Short answer.** An interface is a list of methods. A type fulfils it by simply having them, without saying so. The one who **uses** it writes it, and keeps it small.

**Go deeper.** So packages stay independent: you can write an interface for a type of a foreign package, and give your tests a false one. A proverb says: accept interfaces, return structs. See [Small interfaces, in the hands of the user](/programming/go/10-interfaces/#small-interfaces-in-the-hands-of-the-user).

**They may ask next.** *What is inside an interface value?* Two words: the type, and a pointer to the value.

</details>

<details>
<summary><strong>Advanced</strong> · Why is <code>err != nil</code> here, although nil was returned?</summary>

```go
func check() error {
	var e *MyError
	return e
}
```

**Short answer.** An interface is nil only if type **and** value are missing. Here the type is `*MyError` and only the value is nil. So the comparison with `nil` gives false.

**Go deeper.** The cure: the function returns the type `error` and says `return nil` explicitly. staticcheck finds some of these cases. See [The nil trap: an interface that is not quite nil](/programming/go/10-interfaces/#the-nil-trap-an-interface-that-is-not-quite-nil).

**They may ask next.** *How would you find it in a log?* `fmt.Printf("%T", err)` shows `*main.MyError` instead of `<nil>`.

</details>

<details>
<summary><strong>Basic</strong> · How does Go handle errors, and why not with exceptions?</summary>

**Short answer.** An error is a normal return value, the last one. The caller sees it in the signature and decides at once: handle it, or add something and pass it on.

**Go deeper.** The advantage: each way out of the function can be seen. The price: more lines. `panic` is for faults in the program itself, not for "file not found". See [Errors are normal values](/programming/go/04-functions/#errors-are-normal-values).

**They may ask next.** *What belongs into an error message?* What was tried, with which value. Small letters, no full stop, no "failed to" chains.

</details>

<details>
<summary><strong>Intermediate</strong> · <code>errors.Is</code>, <code>errors.AsType</code> and <code>%w</code>: what for?</summary>

**Short answer.** `%w` packs an error into a new one without losing it. `errors.Is` looks through the whole chain for a certain error, `errors.AsType` (or the older `errors.As`) for a certain type, whose fields you can then use.

**Go deeper.** `==` only sees the outermost error. With `%v` instead of `%w`, you deliberately hide the inner one, for example so that callers don't depend on your database. See [%w or %v?](/programming/go/11-errors/#w-or-v).

**They may ask next.** *What does `errors.Join` do?* It binds several errors into one, and `Is` finds each of them.

</details>

<details>
<summary><strong>Basic</strong> · What does <code>defer</code> do?</summary>

**Short answer.** It puts off a call until the function ends, no matter by which way, even at a panic. The last `defer` runs first.

**Go deeper.** The arguments are calculated **at once**, the call comes later. In a loop, everything collects until the end of the **function**, a classic for "too many open files". See [defer: clean up later, guaranteed](/programming/go/04-functions/#defer-clean-up-later-guaranteed).

**They may ask next.** *Does it run at `os.Exit`?* No. Not at `log.Fatal` either, which calls `os.Exit`.

</details>

<details>
<summary><strong>Intermediate</strong> · When is a panic right, and what does <code>recover</code> do?</summary>

**Short answer.** A panic says "the program is wrong here", for example an index outside a slice. `recover` in a deferred function catches it. That makes sense at a border: one request must not tear down the server.

**Go deeper.** A panic in a goroutine that isn't caught **there** ends the whole program. Nobody else can catch it. `net/http` catches panics of its handlers. See [recover: catch a panic](/programming/go/11-errors/#recover-catch-a-panic).

**They may ask next.** *Which failures can't be caught?* Running out of memory, stack overflow, and concurrent writes to a map.

</details>

<details>
<summary><strong>Intermediate</strong> · What are generics good for, and when do you leave them alone?</summary>

**Short answer.** The same code for several types, with checking by the compiler: containers, functions for slices, caches. Not when only the behaviour counts: for this, there are interfaces.

**Go deeper.** A constraint says what is allowed: `comparable`, `cmp.Ordered`, or a list of types with `~`. A good test: if you'd write the same body for the third time and only the type is different, take generics. See [When not to use them](/programming/go/12-generics/#when-not-to-use-them).

**They may ask next.** *What does `~int` mean?* All types whose base is `int`, so also `type Cups int`.

</details>

<details>
<summary><strong>Intermediate</strong> · What are iterators (range over func)?</summary>

**Short answer.** A function that gets `yield` and calls it for each element. `for x := range seq` can then walk through anything, without making a slice first.

**Go deeper.** If the loop is left with `break`, `yield` returns false, and the iterator must stop. `iter.Pull` turns it round: you fetch one at a time, and must call `stop`. See [What happens if you ignore the false?](/programming/go/14-iterators/#what-happens-if-you-ignore-the-false).

**They may ask next.** *Where do you meet them?* In `maps.Keys`, `slices.Sorted`, `strings.SplitSeq`, and in lists that come page by page.

</details>

<details>
<summary><strong>Intermediate</strong> · How is embedding different from inheritance?</summary>

**Short answer.** Embedding puts a type into a struct and makes its methods callable from outside. It's a shortcut for "has a", not "is a": the outer type is no subtype of the inner one.

**Go deeper.** The inner method knows nothing of the outer type, so there's no overriding as in Java. You share behaviour through small parts and interfaces. See [Embedding: put one type into another](/programming/go/09-structs-and-methods/#embedding-put-one-type-into-another).

**They may ask next.** *What if both have a method with the same name?* The outer one wins. Two on the same level give an error, but only if you use it.

</details>

## Packages, tests and tools

<details>
<summary><strong>Basic</strong> · What stands in <code>go.mod</code>, what in <code>go.sum</code>?</summary>

**Short answer.** `go.mod` says what the module is called, which version of Go it needs, and which versions of others. `go.sum` holds check sums, so that everybody gets exactly the same content.

**Go deeper.** Both belong into Git. `go mod tidy` puts them in order. The check sums are also compared with a public log, so a version can't be exchanged secretly later. See [go.sum: the seal](/programming/go/13-packages-and-modules/#gosum-the-seal).

**They may ask next.** *How do you see why a module is there?* `go mod why -m NAME`, and `go mod graph` for everything.

</details>

<details>
<summary><strong>Intermediate</strong> · Two dependencies want different versions of the same module. Which one wins?</summary>

**Short answer.** The highest of the **demanded** versions, not the newest that exists. This is called minimal version selection.

**Go deeper.** So a build gives the same tomorrow as today, without a separate lock file. A new major version has a different path (`/v2`), and both can be in one program. See [Which version wins?](/programming/go/13-packages-and-modules/#which-version-wins).

**They may ask next.** *And when do you get a newer one?* When you ask for it: `go get -u`, or one of your dependencies demands it.

</details>

<details>
<summary><strong>Basic</strong> · What does the directory <code>internal</code> do?</summary>

**Short answer.** Packages in it can be imported only from the module (more exactly: from below the parent directory). The compiler enforces it.

**Go deeper.** So you can change everything in there without breaking anybody. Whatever isn't in `internal` is a promise. See [Closed to the outside: internal](/programming/go/13-packages-and-modules/#closed-to-the-outside-internal).

**They may ask next.** *And how is a single function kept private?* With a small first letter.

</details>

<details>
<summary><strong>Basic</strong> · What does a good test in Go look like?</summary>

**Short answer.** A table of cases with name, input and expected result, one loop, and `t.Run` for each. The message says input, got, want.

**Go deeper.** Go has all that built in: `go test`, `t.Helper`, `t.TempDir`, `t.Cleanup`, `t.Parallel`. For the outside world, take `httptest` and small false implementations of interfaces instead of a mock framework. See [Table tests: many cases, one loop](/programming/go/16-testing/#table-tests-many-cases-one-loop).

**They may ask next.** *`Error` or `Fatal`?* `Fatal` when going on makes no sense, for example after an error when opening. Otherwise `Error`, so that you see all faults.

</details>

<details>
<summary><strong>Intermediate</strong> · What does 90% coverage tell you?</summary>

**Short answer.** That 90% of the statements ran in the tests. Not that the results were checked.

**Go deeper.** The missing 10% are interesting: often it's exactly the handling of errors. As a goal, the number leads to tests without a check. A better question: if I break this line on purpose, does a test fail? See [Coverage: what was never touched?](/programming/go/16-testing/#coverage-what-was-never-touched).

**They may ask next.** *How do you see the lines?* `go test -coverprofile=c.out` and `go tool cover -html=c.out`.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you test code with timeouts and tickers without waiting?</summary>

**Short answer.** With `testing/synctest`. Inside its bubble, the clock is artificial, and it jumps forward as soon as all goroutines are waiting.

**Go deeper.** A test for a pause of five minutes then takes milliseconds, and is reliable. The older way is to hand in the clock as an interface or a function. See [Tests in which time flies](/programming/go/25-concurrency-faults/#tests-in-which-time-flies).

**They may ask next.** *What doesn't work inside?* Real network and other things that wait outside of the bubble. Take `net.Pipe` for that.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you write an honest benchmark?</summary>

**Short answer.** `for b.Loop()`, preparation before it, the real sizes, several runs (`-count 10`), and compare with `benchstat`, which also says whether the difference is chance.

**Go deeper.** `b.ReportAllocs()` or `-benchmem` shows allocations, often the better clue than the time. Typical self-deceptions: a too small input, a laptop on battery, and data that's sorted by chance. See [Measure honestly](/programming/go/17-benchmarks-and-fuzzing/#measure-honestly).

**They may ask next.** *Why was the old way with `b.N` dangerous?* The compiler could throw away the work if nobody used the result.

</details>

<details>
<summary><strong>Intermediate</strong> · What is fuzzing, and what for?</summary>

**Short answer.** The computer invents inputs and keeps those that reach new places in the code. It's good for everything that reads foreign bytes: parsers, protocols, decoders.

**Go deeper.** You don't check a result but a property: "never panics", "encoding and decoding gives the same". What it finds, it leaves behind in `testdata/fuzz`, and from then on it's a normal test. See [What must always be true?](/programming/go/17-benchmarks-and-fuzzing/#what-must-always-be-true).

**They may ask next.** *How long should it run?* Seconds in each pipeline, hours at night.

</details>

<details>
<summary><strong>Basic</strong> · Which tools run in your pipeline?</summary>

**Short answer.** `gofmt`, `go vet`, staticcheck or golangci-lint, `go test -race`, `govulncheck`, and `go mod tidy -diff`.

**Go deeper.** `go vet` finds things such as wrong `Printf` patterns and copied locks. `govulncheck` only reports holes in functions that you really call. See [Worked example: a pipeline for every change](/programming/go/18-code-tools/#worked-example-a-pipeline-for-every-change).

**They may ask next.** *What if a linter is wrong?* Switch it off for this line, with a reason next to it. Not for the whole project.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you find out what a running Go program is doing just now?</summary>

**Short answer.** Look at its goroutines: `/debug/pprof/goroutine?debug=2`, or `SIGQUIT`, which prints all stacks and ends the program. Then a CPU profile if it's busy.

**Go deeper.** If a thousand goroutines stand in the same place, that's the story. With Delve, you can attach yourself, but the program stands still in the meantime. See [Look into a running program](/programming/go/19-debugging/#look-into-a-running-program).

**They may ask next.** *And after a crash?* `GOTRACEBACK=crash` and a core file, then `dlv core`.

</details>

<details>
<summary><strong>Intermediate</strong> · What is <code>init()</code> and why do people avoid it?</summary>

**Short answer.** A function that runs by itself before `main`, for each package after its variables. One avoids it because it does something hidden, just by an import, and because it can't return an error.

**Go deeper.** You need it for registering, such as with database drivers (`import _ "..."`). When reading foreign code, it's a frequent hiding place. See [What happens at the start: init](/programming/go/13-packages-and-modules/#what-happens-at-the-start-init).

**They may ask next.** *What is better?* A function `New...`, called by `main`, with an error as the result.

</details>

## Concurrency

<details>
<summary><strong>Basic</strong> · What is a goroutine, and how does it differ from a thread?</summary>

**Short answer.** A function that runs along with others, managed by Go and not by the operating system. It begins with a few kilobytes of stack, so a hundred thousand are possible.

**Go deeper.** The scheduler of Go puts many goroutines onto few threads. If one waits for the network, the thread does something else in the meantime. See [What does a goroutine cost?](/programming/go/20-goroutines/#what-does-a-goroutine-cost).

**They may ask next.** *What happens to them when `main` ends?* They are gone at once, in the middle of their work.

</details>

<details>
<summary><strong>Basic</strong> · What does a channel do?</summary>

**Short answer.** It hands over values from one goroutine to another, and lets both wait for each other. Without a buffer, giver and taker meet. With a buffer, the giver only waits when it's full.

**Go deeper.** `close` says "nothing more will come", and all receivers notice it. Only the sender closes, and only once. See [Who closes?](/programming/go/21-channels/#who-closes).

**They may ask next.** *What do you get from a closed channel?* First the values that are still in the buffer. Then, at once, the zero value, and with `v, ok := <-ch` an `ok` that is false.

</details>

<details>
<summary><strong>Intermediate</strong> · What happens with a nil channel?</summary>

**Short answer.** Sending and receiving wait forever. In a `select`, this is useful: set the variable to nil, and this case is switched off.

**Go deeper.** As a summary: closed → receiving gives what is left in the buffer, then zero values at once, sending is a panic. nil → both wait forever. See [nil channels: switch off a case](/programming/go/21-channels/#nil-channels-switch-off-a-case).

**They may ask next.** *When do you need that?* When you merge two channels and one has already been closed.

</details>

<details>
<summary><strong>Basic</strong> · What is a data race, and how do you find it?</summary>

**Short answer.** Two goroutines use the same memory at the same time, at least one of them writes, and nothing puts them in an order. You find it with `go test -race` or `go run -race`.

**Go deeper.** The result isn't only "an old value". It's undefined: half of a new value is possible. The detector only sees what really runs, so the test must run into it. It makes the program several times slower. See [The race detector](/programming/go/22-shared-memory/#the-race-detector).

**They may ask next.** *Is `counter++` safe?* No. It's reading, adding and writing. Use `atomic.Int64` or a lock.

</details>

<details>
<summary><strong>Intermediate</strong> · Channel or mutex?</summary>

**Short answer.** Mutex for "several use the same state". Channel for "hand over work, a result or a signal".

**Go deeper.** A lock around a map is three lines and quick. The same with channels becomes a small server of its own. If you catch yourself using a channel as a lock, take a lock. See [A channel or a lock?](/programming/go/21-channels/#a-channel-or-a-lock).

**They may ask next.** *And `RWMutex`?* Only if reading is far more frequent than writing and takes a while. Otherwise it's slower than the simple one.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you limit how many run at the same time?</summary>

**Short answer.** With `errgroup` and `SetLimit(n)`, with a fixed number of workers on one channel, or with a semaphore made of a buffered channel.

**Go deeper.** The limit protects the other side: database, neighbour service, open files. For calculating, more than `GOMAXPROCS` brings nothing. See [Semaphore: at most n at once](/programming/go/24-patterns/#semaphore-at-most-n-at-once).

**They may ask next.** *What does errgroup do at an error?* If you made it with `errgroup.WithContext`, it cancels the context. `Wait` waits for all, and returns the first error.

</details>

<details>
<summary><strong>Basic</strong> · What is a <code>context.Context</code> for?</summary>

**Short answer.** It carries along "stop now": a deadline or a cancellation, from the request down to the last database query. In addition, small values such as a trace ID.

**Go deeper.** It's always the first parameter, isn't kept in structs, and `cancel` is always called, usually with `defer`. It forces nobody: the function must look at `ctx.Done()` itself. See [Who listens?](/programming/go/23-context/#who-listens).

**They may ask next.** *What doesn't belong in it?* Settings, database connections, optional parameters. Those are normal arguments.

</details>

<details>
<summary><strong>Intermediate</strong> · What is a goroutine leak?</summary>

**Short answer.** A goroutine that never ends, since it waits for something that never comes. Memory grows slowly, until the program is ended.

**Go deeper.** The classic: a function starts a goroutine that sends its result to a channel without a buffer, and returns early because of a timeout. Nobody ever receives. Cure: a buffer of 1, or `select` with `ctx.Done()`. See [The most common leaks](/programming/go/25-concurrency-faults/#the-most-common-leaks).

**They may ask next.** *How do you notice?* The metric `go_goroutines` only ever rises. The goroutine profile shows where they stand.

</details>

<details>
<summary><strong>Intermediate</strong> · <code>all goroutines are asleep - deadlock!</code> What does Go notice, and what not?</summary>

**Short answer.** It notices only that **all** goroutines wait. If only two block each other and the rest goes on working, nobody says anything.

**Go deeper.** Two locks in a different order is the classic. Always take locks in the same order, hold them briefly, and never call foreign code meanwhile. See [Deadlocks that Go does not notice](/programming/go/25-concurrency-faults/#deadlocks-that-go-does-not-notice).

**They may ask next.** *How do you find such a half deadlock?* In the goroutine profile: many in `sync.Mutex.Lock`, with a waiting time of minutes.

</details>

<details>
<summary><strong>Intermediate</strong> · What does this print?</summary>

```go
for i := range 3 {
	go func() { fmt.Print(i, " ") }()
}
time.Sleep(time.Second)
```

**Short answer.** 0, 1 and 2, in any order. Each round has its own `i` since Go 1.22. Before that, it was usually `3 3 3`.

**Go deeper.** The version in `go.mod` decides which rule applies. An old module with `go 1.21` still behaves in the old way. And the `Sleep` is no way of waiting, take a `sync.WaitGroup`. See [Each round has its own variable](/programming/go/20-goroutines/#each-round-has-its-own-variable).

**They may ask next.** *How do you write it with a WaitGroup?* `wg.Go(func() { ... })` and then `wg.Wait()`.

</details>

<details>
<summary><strong>Advanced</strong> · Explain the memory model in a few sentences.</summary>

**Short answer.** What one goroutine writes, another is only guaranteed to see if there's an order between the two ("happens before"). Channels, locks, `sync.Once`, WaitGroup and atomics make such an order.

**Go deeper.** Without it, compiler and processor may rearrange things. A loop `for !done {}` without an atomic can run forever, although another one has long set `done`. See [The memory model in plain words](/programming/go/22-shared-memory/#the-memory-model-in-plain-words).

**They may ask next.** *Does `time.Sleep` make an order?* No. It only makes the fault rarer.

</details>

<details>
<summary><strong>Advanced</strong> · How do you shut down a service cleanly?</summary>

**Short answer.** Catch `SIGTERM` with `signal.NotifyContext`, first report "not ready", then `server.Shutdown` with a deadline, end the workers through the context, wait for all, and close the database last.

**Go deeper.** In Kubernetes, there are 30 seconds until `SIGKILL`. Since the balancers take a moment to notice, one goes on accepting for some seconds. Work that must be finished gets `context.WithoutCancel` and its own deadline. See [Close without throwing anybody out](/programming/go/30-http-servers/#close-without-throwing-anybody-out).

**They may ask next.** *Does `Shutdown` also end streams and WebSockets?* No. You must tell these yourself, for example through your own context.

</details>

<details>
<summary><strong>Advanced</strong> · What is a circuit breaker, and what is it not?</summary>

**Short answer.** It counts failures of a neighbour. If there are too many, it refuses at once for a while, instead of letting each request wait. Then it lets single ones through to try.

**Go deeper.** It protects **you** from waiting goroutines, and the neighbour from more load. It doesn't replace timeouts, and it needs an answer to: what do we say in the meantime? See [Circuit breaker: leave the sick one alone](/programming/go/24-patterns/#circuit-breaker-leave-the-sick-one-alone).

**They may ask next.** *What belongs to retries, always?* A limit, growing pauses, chance in them, and only for things that may be repeated.

</details>

## Services and data

<details>
<summary><strong>Basic</strong> · What is wrong with <code>http.Get(url)</code> in a service?</summary>

**Short answer.** It uses the `DefaultClient`, which has no timeout. If the other side never answers, the goroutine waits forever.

**Go deeper.** Make one `http.Client` with a timeout, keep it, and use `http.NewRequestWithContext`. Always close the body, and read it to the end: with a large rest, the connection isn't used again. (Since Go 1.27, `Close` reads a small rest for you with HTTP/1.) See [Limits for each part](/programming/go/29-http-clients/#limits-for-each-part).

**They may ask next.** *Is an answer 500 an error in `err`?* No. `err` is only for "no answer". Always look at `resp.StatusCode`.

</details>

<details>
<summary><strong>Intermediate</strong> · Which timeouts does an HTTP server need?</summary>

**Short answer.** At least `ReadHeaderTimeout`, better also `ReadTimeout`, `WriteTimeout` and `IdleTimeout`, plus `MaxBytesReader` for the body.

**Go deeper.** Without them, a few hundred slow connections are enough to exhaust the server. For streams, set the limit per request with `http.ResponseController`. See [A server with limits](/programming/go/30-http-servers/#a-server-with-limits).

**They may ask next.** *Does `WriteTimeout` stop the handler?* No. The handler goes on. For that, there's the context, and `http.TimeoutHandler`.

</details>

<details>
<summary><strong>Basic</strong> · What is middleware?</summary>

**Short answer.** A function that takes a handler and returns a handler, with something around it: logging, rights, metrics, catching panics.

**Go deeper.** The order counts: what stands outside sees everything. The type is always `func(http.Handler) http.Handler`, so parts from different sources fit together. See [Middleware](/programming/go/30-http-servers/#middleware).

**They may ask next.** *How do you hand on the user's name?* In the context, with a key of a private type.

</details>

<details>
<summary><strong>Intermediate</strong> · A payment was sent twice, since the client repeated it. How do you prevent it?</summary>

**Short answer.** With an idempotency key: the client invents a number per intention, the server stores it together with the answer and gives the same answer the second time.

**Go deeper.** Key and booking must be in the **same** transaction, with a unique index. Otherwise there's a gap between the two. See [Worked example: "Buy" pressed twice](/programming/go/30-http-servers/#worked-example-buy-pressed-twice).

**They may ask next.** *Which HTTP methods may be repeated without it?* GET, HEAD, PUT and DELETE, by their definition. POST not.

</details>

<details>
<summary><strong>Intermediate</strong> · <code>json.Unmarshal</code> gives no error, but fields are empty. Why?</summary>

**Short answer.** The fields begin with a small letter, the tag has a different name, or the key is missing in the JSON. All of this is silent.

**Go deeper.** `DisallowUnknownFields` reports foreign keys. A missing one can be told from zero only with a pointer. And numbers in an `any` become `float64`, large IDs lose their last digits. See [What the JSON does not say](/programming/go/28-files-and-json/#what-the-json-does-not-say).

**They may ask next.** *How do you read 50 GB of JSON lines?* With a `json.Decoder` or a `bufio.Reader`, one object at a time.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you write a file so that it's never half?</summary>

**Short answer.** Write into a temporary file in the **same** directory, `Sync`, `Close` with a look at the error, then `Rename`. The renaming is all or nothing.

**Go deeper.** For real safety against a power cut, one also does `fsync` of the directory. Between two file systems, `Rename` doesn't work. See [Write a file that is never half](/programming/go/28-files-and-json/#write-a-file-that-is-never-half).

**They may ask next.** *Why is the error of `Close` important?* With some file systems, only then is it reported that the disk was full.

</details>

<details>
<summary><strong>Intermediate</strong> · gRPC or HTTP with JSON?</summary>

**Short answer.** gRPC between your own services: fixed contract, small, streams, deadlines travel along. JSON to the outside: every browser and every `curl` understands it.

**Go deeper.** The trap with gRPC: one connection for many requests. A balancer on layer 4 sends everything to one server. You need balancing in the client or on layer 7. See [One connection, and the trap behind it](/programming/go/31-grpc/#one-connection-and-the-trap-behind-it).

**They may ask next.** *How do you change a proto file without breaking anything?* New fields with new numbers. Never use a number again, `reserved` helps.

</details>

<details>
<summary><strong>Basic</strong> · How do you prevent SQL injection in Go?</summary>

**Short answer.** Never put values into the SQL text, but hand them over as arguments: `db.Query("... WHERE name = $1", name)`.

**Go deeper.** Then the database never sees the value as a part of the command. Names of tables and columns can't be handed over like that. Check them against a fixed list. See [Never glue values into SQL](/programming/go/32-databases/#never-glue-values-into-sql).

**They may ask next.** *What must one never forget with `Rows`?* `defer rows.Close()`, and after the loop, `rows.Err()`.

</details>

<details>
<summary><strong>Intermediate</strong> · Which settings does the pool of <code>database/sql</code> need?</summary>

**Short answer.** `SetMaxOpenConns` above all, since by default it's unlimited. Then `SetMaxIdleConns` of the same size, and `SetConnMaxLifetime`.

**Go deeper.** The sum over all copies of the service must stay under the limit of the database. `db.Stats()` shows `WaitCount` and `WaitDuration`: if they rise, somebody is waiting for a connection. See [The pool](/programming/go/32-databases/#the-pool).

**They may ask next.** *All connections are taken and nothing works any more. Typical reason?* Somebody holds one and asks for a second in the same function, or `rows.Close()` is missing.

</details>

<details>
<summary><strong>Intermediate</strong> · Two buy the last cake at the same time. How do you solve that?</summary>

**Short answer.** One statement that checks and changes at once: `UPDATE cakes SET pieces = pieces - 1 WHERE id = $1 AND pieces > 0`, then look at the number of changed rows.

**Go deeper.** If more is needed in between: a transaction with `SELECT ... FOR UPDATE`, or a version number and a new try. A lock in the Go program doesn't help as soon as there are two copies. See [Two guests, one cake](/programming/go/32-databases/#two-guests-one-cake).

**They may ask next.** *What do you do at a serialization error (40001)?* Repeat the whole transaction, with a limit.

</details>

<details>
<summary><strong>Basic</strong> · Which four numbers do you measure first in a service?</summary>

**Short answer.** How many requests, how many errors, how long they take, and how full it is. In Go, also goroutines, memory and the pauses of the garbage collector, which the library gives you for free.

**Go deeper.** The duration as a histogram, never as an average. From buckets, you can calculate p99 over all copies. See [Histograms, and where p99 comes from](/programming/go/33-metrics-and-traces/#histograms-and-where-p99-comes-from).

**They may ask next.** *What must not become a label?* Everything without a limit: user, order number, complete path. Each value makes a new series.

</details>

<details>
<summary><strong>Intermediate</strong> · Log, metric, trace: what for?</summary>

**Short answer.** The metric says **that** something is wrong, and how much. The trace says **where** the time went in one request. The log says **what** happened there.

**Go deeper.** They become strong when tied together: the trace ID in each log line, and examples of traces at the histogram. In Go: `slog`, the Prometheus library, OpenTelemetry. See [Bring the three together](/programming/go/33-metrics-and-traces/#bring-the-three-together).

**They may ask next.** *Do you store every trace?* No, a part, but all with errors or that were slow, if the collector can do it.

</details>

## Inside Go: scheduler, memory, garbage collector

<details>
<summary><strong>Intermediate</strong> · How does the scheduler of Go work?</summary>

**Short answer.** Three letters: G is a goroutine, M a thread, P a place to work, with its own queue. An M needs a P to run Go code. If its queue is empty, it takes half of another one's.

**Go deeper.** The number of P is `GOMAXPROCS`. Waiting for the network costs no M, the netpoller does that. At a blocking system call, the P goes on to another M. See [Where does the next goroutine come from?](/programming/go/35-scheduler/#where-does-the-next-goroutine-come-from).

**They may ask next.** *What happens to a loop that never waits?* After about 10 ms, the runtime interrupts it with a signal, so the others get their turn too.

</details>

<details>
<summary><strong>Intermediate</strong> · A container has a limit of 2 CPUs on a machine with 64. What does Go do?</summary>

**Short answer.** Since Go 1.25, `GOMAXPROCS` looks at the limit of the cgroup and takes 2, if the `go` line in `go.mod` says 1.25 or newer. Before that, it took 64, and the kernel braked the program again and again.

**Go deeper.** One saw it as slow single requests although the average load was low. The metric is `container_cpu_cfs_throttled_periods_total`. For old programs: set `GOMAXPROCS` by hand, or the library `automaxprocs`. See [GOMAXPROCS and containers](/programming/go/35-scheduler/#gomaxprocs-and-containers).

**They may ask next.** *Does it look at the request or the limit?* Only at the limit. Without a limit, it takes all CPUs.

</details>

<details>
<summary><strong>Intermediate</strong> · Stack or heap: who decides, and why does it matter?</summary>

**Short answer.** The compiler, with the escape analysis. If it can prove that nobody uses a value after the function ends, it goes on the stack. This costs practically nothing. The heap costs an allocation and later work for the garbage collector.

**Go deeper.** `go build -gcflags=-m` shows its decisions. Typical reasons for the heap: a returned pointer, a value put into an interface, a closure that lives longer, an unknown size. See [Ask the compiler](/programming/go/36-memory/#ask-the-compiler).

**They may ask next.** *Does `new` always mean heap?* No. Neither `new` nor `&T{}` say anything about the place.

</details>

<details>
<summary><strong>Basic</strong> · What does the garbage collector do?</summary>

**Short answer.** It finds memory that nobody can reach any more, and frees it. It starts at the global variables and stacks, marks everything reachable, and frees the rest.

**Go deeper.** It runs alongside the program, and stops everything only for fractions of a millisecond. It costs mainly processor time, and that depends on how much living data there is and how quickly you make new rubbish. See [How can one mark while others are moving things?](/programming/go/37-garbage-collector/#how-can-one-mark-while-others-are-moving-things).

**They may ask next.** *Can there be a memory leak all the same?* Yes: everything that's still reachable stays. Growing maps, forgotten goroutines, a small slice of a large array.

</details>

<details>
<summary><strong>Advanced</strong> · What are GOGC and GOMEMLIMIT?</summary>

**Short answer.** `GOGC=100` means: the next round starts when the heap has grown by 100% since the last one. `GOMEMLIMIT` is a soft upper limit: near it, the collector runs more often.

**Go deeper.** In a container, `GOMEMLIMIT` at about 80 to 90% of the limit is a good protection against being killed. If the living data doesn't fit under it, the program does almost nothing but collect. So watch the living heap. See [When the limit turns into a trap](/programming/go/37-garbage-collector/#when-the-limit-turns-into-a-trap).

**They may ask next.** *What are mark assists?* A goroutine that allocates a lot must help with marking. So the garbage collector can make single requests slow.

</details>

<details>
<summary><strong>Advanced</strong> · A service has a container limit of 512 MB and is killed (OOMKilled), but the heap profile shows only 200 MB. Why?</summary>

**Short answer.** The profile shows the living heap after the last collection. In addition, there are the rubbish that hasn't been collected yet (with GOGC=100 up to as much again), stacks, memory not yet given back, and cgo.

**Go deeper.** Compare `go_memstats_heap_inuse_bytes`, stacks, and the RSS of the process. Then `GOMEMLIMIT=430MiB`, and look for who allocates so much, with `alloc_space`. See [Memory: four views of one profile](/programming/go/38-profiling/#memory-four-views-of-one-profile).

**They may ask next.** *Which of the four views is for leaks?* `inuse_space`, two of them some time apart, compared with `-diff_base`.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you find out why a service needs so much CPU?</summary>

**Short answer.** `net/http/pprof` on an internal address, take 30 seconds under real load, and look at the flame graph: wide is expensive. Then change **one** thing, and measure again.

**Go deeper.** Typical finds: JSON, regular expressions compiled in each call, small allocations, logging. If the CPU is low and it's slow all the same, it's waiting: then the mutex and block profile, or the execution trace. See [From a running service](/programming/go/38-profiling/#from-a-running-service).

**They may ask next.** *May one do that in production?* Yes, it costs a few percent for those seconds. But the address must never be open to the outside.

</details>

<details>
<summary><strong>Advanced</strong> · What is PGO?</summary>

**Short answer.** Profile-guided optimisation: you put a CPU profile from production into the main package as `default.pgo`, and the compiler uses it to insert the hot functions better.

**Go deeper.** It brings a few percent, without changing the code. The profile may be a bit old, but should come from the real load. See [The compiler learns: PGO](/programming/go/38-profiling/#the-compiler-learns-pgo).

**They may ask next.** *What does "inlining" mean?* The compiler puts the body of a small function in the place of the call. This saves the call and allows further improvements.

</details>

<details>
<summary><strong>Intermediate</strong> · What does cgo cost you?</summary>

**Short answer.** Calls into C are many times more expensive than Go calls, the build needs a C compiler, cross compiling becomes hard, and the program usually needs the libc of the system. And the race detector and profiles only see half.

**Go deeper.** Check it: `CGO_ENABLED=0 go build`, and `go list -deps` for packages with C files. For many things there's a version in pure Go, for example for SQLite. See [The price of cgo](/programming/go/39-cgo-and-unsafe/#the-price-of-cgo).

**They may ask next.** *Why does a Go program sometimes not start in an empty container, although it has no C of its own?* `net` or `os/user` were built with cgo and need the libc.

</details>

<details>
<summary><strong>Advanced</strong> · When is <code>unsafe</code> right?</summary>

**Short answer.** Almost never in your own code. It's for the border to the operating system and for a few measured hot places, wrapped into a small package with tests.

**Go deeper.** It switches off the type system: wrong lengths and moved memory lead to broken data, not to an error message. `-d=checkptr` (part of `-race`) finds some of it. Usually, `encoding/binary` or a normal conversion is enough: the compiler already avoids many copies. See [Before you open the door](/programming/go/39-cgo-and-unsafe/#before-you-open-the-door).

**They may ask next.** *Where have you seen it in large projects?* In the generated conversions of Kubernetes: two types with the same layout, without copying.

</details>

## Complex systems

<details>
<summary><strong>Intermediate</strong> · How do you find message borders in a TCP stream?</summary>

**Short answer.** TCP knows no messages, only a stream of bytes. So you need frames: either a length in front, or a separator such as a line end.

**Go deeper.** With the length, one checks an upper limit **before** allocating memory. One `Read` can give half a message or three at once, hence `io.ReadFull`. See [Step 1: frames](/programming/go/40-network-protocols/#step-1-frames).

**They may ask next.** *Why version numbers in a protocol?* Because not all sides are updated at the same moment. Old and new must talk to each other for a while.

</details>

<details>
<summary><strong>Advanced</strong> · How does a database survive a power cut?</summary>

**Short answer.** With a journal (write-ahead log): the change is first written there and secured with `fsync`, and only then confirmed. At the start, the journal is read again. A half last entry is recognised by its check sum and cut off.

**Go deeper.** `fsync` is slow, so many transactions share one: group commit. And one must test it: cut off the file at each byte and look. See [Step 3: pull the plug at every byte](/programming/go/41-storage-engine/#step-3-pull-the-plug-at-every-byte).

**They may ask next.** *What if `fsync` reports an error?* Don't simply repeat it: the kernel may have thrown the data away. Stop and start again from the journal.

</details>

<details>
<summary><strong>Advanced</strong> · LSM tree or B-tree?</summary>

**Short answer.** LSM: write everything in order and sort it later in the background. Quick writing, more work when reading. B-tree: change in place. Quick, even reading, more expensive writing.

**Go deeper.** RocksDB, Cassandra and Prometheus are of the first kind, PostgreSQL and etcd (bbolt) of the second. The hidden costs of the LSM are the compactions: disk load at an unexpected time. See [LSM tree: sorted, and always new files](/programming/go/41-storage-engine/#lsm-tree-sorted-and-always-new-files).

**They may ask next.** *What does a Bloom filter do there?* It says quickly "certainly not in this file", and saves reading it.

</details>

<details>
<summary><strong>Intermediate</strong> · "Exactly once": does this exist with message queues?</summary>

**Short answer.** Not for the delivery. If the confirmation gets lost, nobody knows whether the work was done. So: deliver at least once, and process in such a way that a repetition does no harm.

**Go deeper.** That is, an ID per message, and a table of the finished ones in the same transaction as the work. What Kafka calls "exactly once" holds within Kafka. See [Step 1: feel the three promises](/programming/go/42-message-queue/#step-1-feel-the-three-promises).

**They may ask next.** *What belongs in a dead letter queue?* Messages that failed several times, with the reason. And somebody must look at them.

</details>

<details>
<summary><strong>Advanced</strong> · An order is saved in the database and must also go into the queue. How, without losing one of the two?</summary>

**Short answer.** With an outbox: write the order and the message in the **same** transaction into two tables. A separate worker fetches the messages from the table and sends them.

**Go deeper.** Writing into two systems one after the other always has a gap, no matter in which order. With the outbox, a message may be sent twice, and the receiver can cope with that. See [Worked example: two databases, one truth](/programming/go/42-message-queue/#worked-example-two-databases-one-truth).

**They may ask next.** *And what's the alternative?* Read the journal of the database (change data capture), for example with Debezium.

</details>

<details>
<summary><strong>Intermediate</strong> · Which way of distributing load do you choose?</summary>

**Short answer.** Round robin for equal servers and equal requests. Least connections if requests take different times. "Power of two choices" for many balancers: draw two, take the emptier one.

**Go deeper.** The best way is of no use without limits: at 90% load, the waiting times shoot up. So distribute, but also refuse in good time. See [Step 1: which way of distributing is good?](/programming/go/43-load-balancer/#step-1-which-way-of-distributing-is-good).

**They may ask next.** *What does a health check not see?* A server that answers "ok" and gives errors for real requests. For that, count the real answers (outlier detection).

</details>

<details>
<summary><strong>Advanced</strong> · Explain Raft in one minute.</summary>

**Short answer.** An odd number of servers elects a leader with a majority. All writing goes to the leader. It copies each entry to the others, and as soon as a majority has it, it's settled. If the leader is silent, the others elect a new one with a higher term number.

**Go deeper.** Two majorities always overlap in at least one server, so nothing settled gets lost. With three servers, one may fail, with five, two. See [Step 1: the core, without network and clock](/programming/go/44-consensus/#step-1-the-core-without-network-and-clock).

**They may ask next.** *Why not four servers?* The majority of four is three. So only one may fail, as with three, and each write needs one more.

</details>

<details>
<summary><strong>Advanced</strong> · What does the CAP theorem say, in practice?</summary>

**Short answer.** If the network is cut, you must choose: refuse to answer (consistent), or answer, perhaps with old data (available).

**Go deeper.** etcd refuses: the smaller part doesn't write. A shopping basket would rather answer. The choice is made for each kind of data, not for a whole company. See [What you have to give up: CAP](/programming/go/44-consensus/#what-you-have-to-give-up-cap).

**They may ask next.** *And without a cut?* Then you still choose between quick and certain: who waits for a majority waits for the network.

</details>

<details>
<summary><strong>Advanced</strong> · A worker has a lease of 30 seconds and was frozen for 40. What can go wrong?</summary>

**Short answer.** Meanwhile somebody else has taken over the work. The frozen one wakes up, believes it's still in charge, and writes over the newer result.

**Go deeper.** The cure is a fencing token: a number that rises with each lease. The storage refuses everything with a smaller one. Checking the time before writing isn't enough, since the pause can come right after the check. See [Step 4: freeze a machine](/programming/go/45-job-scheduler/#step-4-freeze-a-machine).

**They may ask next.** *How does a process freeze?* A paused virtual machine, swapping, a stopped container, a very long stop by the disk.

</details>

<details>
<summary><strong>Intermediate</strong> · A job shall run at 02:30 each night. What happens at the change of the clocks?</summary>

**Short answer.** In spring, 02:30 doesn't exist, in autumn it exists twice. So the job is missing once and runs twice once, unless you've decided on it.

**Go deeper.** Best plan in UTC, or outside of the hours 1 to 3. In any case, the key of a run is the planned point in time in UTC, so it can't run twice. See [Step 6: 3 o'clock isn't always 3 o'clock](/programming/go/45-job-scheduler/#step-6-3-oclock-isnt-always-3-oclock).

**They may ask next.** *What if the scheduler was off for two days?* Decide beforehand: catch up all, only the last one, or none.

</details>

<details>
<summary><strong>Intermediate</strong> · What is backpressure?</summary>

**Short answer.** The slow one tells the quick one "not so fast", instead of collecting everything in memory. A channel with a fixed size does that by itself: whoever sends must wait.

**Go deeper.** A queue without a limit only hides the problem, until memory is full. In a service, the limit becomes an honest 429 or 503. See [Pipeline: one hands to the next](/programming/go/24-patterns/#pipeline-one-hands-to-the-next).

**They may ask next.** *And how big should the buffer be?* As large as needed for the variations, not for the average. A buffer doesn't make anything faster.

</details>

## Cloud native Go

<details>
<summary><strong>Intermediate</strong> · How do you build a small, safe container image for a Go program?</summary>

**Short answer.** In two stages: build in the image `golang`, and copy only the finished program into an empty one (`scratch` or `distroless`). `CGO_ENABLED=0`, `-trimpath`, not as root.

**Go deeper.** In `scratch`, certificates and time zones are missing. Either copy them, or take distroless, or embed them (`time/tzdata`). Or `ko`, which needs no Dockerfile. See [A container of a few megabytes](/programming/go/46-releasing/#a-container-of-a-few-megabytes).

**They may ask next.** *How do you debug in an image without a shell?* `kubectl debug` with a second container, and pprof.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you know which version is running?</summary>

**Short answer.** `go version -m PROGRAM` shows the commit and all modules, without any preparation. In the program: `debug.ReadBuildInfo()`. Give it out with `--version`, in the log at the start, and as a metric.

**Go deeper.** The tag can be put in with `-ldflags "-X main.version=..."`. See [Which version is running there?](/programming/go/46-releasing/#which-version-is-running-there).

**They may ask next.** *How does somebody check that the file is really from you?* With a check sum and a signature, for example cosign, tied to the pipeline that built it.

</details>

<details>
<summary><strong>Intermediate</strong> · How does kubectl talk to the cluster, and how does your program?</summary>

**Short answer.** Both send HTTPS requests to the API server. There's no other way in. Your program takes `client-go` and, in the cluster, the token of its ServiceAccount.

**Go deeper.** Each object has `spec` (wanted) and `status` (is). `kubectl get --raw` and `-v=8` show the bare requests. See [Say hello](/programming/go/47-kubernetes-client/#say-hello).

**They may ask next.** *What does it need besides the token?* Rights: a Role with verbs and resources, and a RoleBinding.

</details>

<details>
<summary><strong>Intermediate</strong> · What is an informer?</summary>

**Short answer.** It lists all objects once, then keeps a watch open and holds a copy in memory that's always up to date. Reading from it doesn't cost the API server anything.

**Go deeper.** Rules: wait for the first list, never change objects from the cache (`DeepCopy`), and reckon with it being a bit old. See [Informer: a list that keeps itself up to date](/programming/go/47-kubernetes-client/#informer-a-list-that-keeps-itself-up-to-date).

**They may ask next.** *What does 409 Conflict mean?* Someone changed the object since you read it. Read again and repeat, `retry.RetryOnConflict`.

</details>

<details>
<summary><strong>Intermediate</strong> · Explain the reconcile loop.</summary>

**Short answer.** A function gets only the name of an object, reads what's wanted and what's there, and does what's missing. It may run at any time and any number of times.

**Go deeper.** It reacts to states, not to events. So a lost event does no harm. At an error, it's called again with growing pauses. See [The loop](/programming/go/48-controllers/#the-loop).

**They may ask next.** *Why is `sleep` in it wrong?* It blocks a worker. Return `RequeueAfter`.

</details>

<details>
<summary><strong>Advanced</strong> · A custom resource can't be deleted, <code>kubectl delete</code> hangs. What's going on?</summary>

**Short answer.** There's still a finalizer on it. The object only gets a time stamp for deletion, and the controller that should tidy up and take off the finalizer isn't running, or fails.

**Go deeper.** Look at `metadata.finalizers` and the log of the controller. Taking it off by hand is the last way: then nobody tidies up outside of the cluster. See [Something outside: finalizers](/programming/go/48-controllers/#something-outside-finalizers).

**They may ask next.** *How do you avoid it when uninstalling?* First delete the objects, then the controller, then the CRD.

</details>

<details>
<summary><strong>Intermediate</strong> · What does a Terraform provider do, and what does Terraform itself do?</summary>

**Short answer.** The provider can create, read, update and delete, and describes its fields. Terraform compares files, state and reality, makes the plan, keeps the order and the state.

**Go deeper.** The most important function is `Read`: it makes drift visible. "Not found" there means: take it out of the state. Any other failure is an error, otherwise things are created twice. See [The resource](/programming/go/49-terraform-providers/#the-resource).

**They may ask next.** *What does "forces replacement" mean?* This field can't be changed. The old thing is deleted and a new one is made. For a database: stop.

</details>

<details>
<summary><strong>Intermediate</strong> · Controller or Terraform: when which?</summary>

**Short answer.** A controller for what must stay alive by itself, all the time. Terraform for what a person should decide with a plan before their eyes: networks, databases, contracts.

**Go deeper.** Many use both: Terraform builds the cluster, controllers look after what's in it. Only one must be in charge of each thing. See [Controller or provider?](/programming/go/49-terraform-providers/#controller-or-provider).

**They may ask next.** *What's in the Terraform state that makes it dangerous?* Passwords in plain text. So store it encrypted, with rights and a lock.

</details>

<details>
<summary><strong>Advanced</strong> · You must find out why Kubernetes behaves in a certain way, and the documentation says nothing. How do you go about it?</summary>

**Short answer.** Take the exact version, search the source for the fixed words of the message, go upwards to the callers, ask who can change the value, and confirm it with a small experiment.

**Go deeper.** A test and a breakpoint are quicker than a whole cluster: `dlv test PACKAGE -- -test.run NAME`, then `bt`. See [Upwards: who calls this?](/programming/go/50-reading-large-projects/#upwards-who-calls-this).

**They may ask next.** *What is the most frequent mistake?* Stopping at the first hit. The default value is often overridden somewhere.

</details>

## What is wrong here?

<details>
<summary><strong>Intermediate</strong> · Find the fault.</summary>

```go
func names(rows *sql.Rows) ([]string, error) {
	defer rows.Close()
	var out []string
	for rows.Next() {
		var n string
		if err := rows.Scan(&n); err != nil {
			return nil, err
		}
		out = append(out, n)
	}
	return out, nil
}
```

**Short answer.** After the loop, `rows.Err()` is missing. `Next` also gives false if the connection breaks off. Then half of the list looks like a complete one.

**Go deeper.** So it must end with `return out, rows.Err()`. The same goes for `bufio.Scanner`: `sc.Err()`. See [Never glue values into SQL](/programming/go/32-databases/#never-glue-values-into-sql).

**They may ask next.** *Who should call `rows.Close()`?* Whoever has opened it. Here, better the function with the `Query`.

</details>

<details>
<summary><strong>Intermediate</strong> · Find the fault.</summary>

```go
func (s *Shop) Price(name string) int {
	s.mu.Lock()
	p, ok := s.prices[name]
	if !ok {
		return 0
	}
	s.mu.Unlock()
	return p
}
```

**Short answer.** With an unknown name, the function returns without unlocking. The next call waits forever.

**Go deeper.** `defer s.mu.Unlock()` right after the `Lock`. It costs practically nothing today. See [Hold it briefly](/programming/go/22-shared-memory/#hold-it-briefly).

**They may ask next.** *How would it show in production?* One request after the other hangs, the CPU is at zero, and in the goroutine profile, all stand in `Lock`.

</details>

<details>
<summary><strong>Intermediate</strong> · Find the fault.</summary>

```go
func fetch(ctx context.Context) (string, error) {
	ch := make(chan string)
	go func() { ch <- slowCall() }()
	select {
	case s := <-ch:
		return s, nil
	case <-ctx.Done():
		return "", ctx.Err()
	}
}
```

**Short answer.** At a timeout, nobody receives from `ch` any more. The goroutine stands at the sending forever: a leak, with each timeout one more.

**Go deeper.** `make(chan string, 1)` lets it put down its result and end. Better still, `slowCall` takes the `ctx` and stops. See [The most common leaks](/programming/go/25-concurrency-faults/#the-most-common-leaks).

**They may ask next.** *How do you test for it?* With `synctest`: at the end of the bubble, all goroutines must have ended.

</details>

<details>
<summary><strong>Basic</strong> · Find the fault.</summary>

```go
resp, err := client.Get(url)
defer resp.Body.Close()
if err != nil {
	return err
}
```

**Short answer.** With an error, `resp` is nil, and `resp.Body` causes a panic. First check the error, then the `defer`.

**Go deeper.** `go vet` finds exactly this ("using resp before checking for errors"). See [Limits for each part](/programming/go/29-http-clients/#limits-for-each-part).

**They may ask next.** *What else is missing before using the answer?* `resp.StatusCode`, and a limit for reading.

</details>

<details>
<summary><strong>Advanced</strong> · Find the fault.</summary>

```go
type Counter struct {
	mu sync.Mutex
	n  map[string]int
}

func (c Counter) Add(name string) {
	c.mu.Lock()
	defer c.mu.Unlock()
	c.n[name]++
}
```

**Short answer.** The receiver is a value. Each call copies the lock and locks its own copy. The map, however, is shared by all. So it's a data race, in spite of the lock.

**Go deeper.** `func (c *Counter)`. `go vet` reports it as "passes lock by value". See [Never copy a lock](/programming/go/22-shared-memory/#never-copy-a-lock).

**They may ask next.** *Why does the map change although it's a copy?* A map variable is only a pointer to the real one.

</details>

<details>
<summary><strong>Intermediate</strong> · Find the fault.</summary>

```go
func load(files []string) error {
	for _, name := range files {
		f, err := os.Open(name)
		if err != nil {
			return err
		}
		defer f.Close()
		process(f)
	}
	return nil
}
```

**Short answer.** The `defer` only runs at the end of the function. With 10,000 files, all are open at the same time: `too many open files`.

**Go deeper.** Put the body into a function of its own, then each file is closed after its round. See [defer: clean up later, guaranteed](/programming/go/04-functions/#defer-clean-up-later-guaranteed).

**They may ask next.** *How do you see the limit?* `grep 'open files' /proc/PID/limits`, and `/proc/PID/fd` shows the open ones. `ulimit -n` shows only the soft limit of your shell. Go raises it at the start to the hard one (`ulimit -Hn`).

</details>

## Scenarios: what do you do?

<details>
<summary><strong>Intermediate</strong> · The memory of a service grows by 50 MB per hour, until it's killed. How do you go about it?</summary>

**Short answer.** First tell apart: does the heap grow, or the number of goroutines? Then two profiles an hour apart, and compare: `go tool pprof -diff_base old new`.

**Go deeper.** The usual suspects: a cache without a limit, goroutine leaks, time stamps or users as labels, a small slice that keeps a large array. See [Ask a running service](/programming/go/25-concurrency-faults/#ask-a-running-service).

**They may ask next.** *What do you do right now, at night?* Restart in good time, with `GOMEMLIMIT` and an alarm. But first save a profile, otherwise the clue is gone.

</details>

<details>
<summary><strong>Intermediate</strong> · p50 is 5 ms, p99 is 2 seconds. Where do you look?</summary>

**Short answer.** For something that only hits some: waiting for a connection from the pool, a lock, a retry after a timeout, a slow server among many, one very large customer.

**Go deeper.** A round number such as exactly 1 or 2 seconds points at a timeout or a retry. Traces of the slow ones show it at once, and `db.Stats()` and the mutex profile confirm it. See [Worked example: "it feels slow"](/programming/go/33-metrics-and-traces/#worked-example-it-feels-slow).

**They may ask next.** *And the garbage collector?* Possible through mark assists, but usually milliseconds, not seconds.

</details>

<details>
<summary><strong>Advanced</strong> · After a deployment, the errors of a **neighbour** service rise. What could you have done to it?</summary>

**Short answer.** More load or a different kind: retries without pauses, a missing cache, connections that aren't used again, many workers at once, or all copies asking at the same second.

**Go deeper.** First roll back, then look. For next time: limit, growing pauses with chance, circuit breaker, `singleflight`. See [Try again, but politely](/programming/go/24-patterns/#try-again-but-politely).

**They may ask next.** *How do three layers with three tries each multiply?* 27 requests for one. So repeat on one layer only.

</details>

<details>
<summary><strong>Intermediate</strong> · A test fails in the pipeline once in 50 times. What do you do?</summary>

**Short answer.** Not simply start it again. Repeat it locally: `go test -race -count 200 -run NAME`, if necessary with little CPU (`-cpu 1,2`) and under load.

**Go deeper.** The usual causes: a `Sleep` as a wait, order of a map, shared state between tests, a fixed port, the real clock. See [Make rare things frequent](/programming/go/25-concurrency-faults/#make-rare-things-frequent).

**They may ask next.** *What do you do if there's no time now?* Mark it openly and write a ticket with a name on it. A test that everybody ignores is worse than none.

</details>

<details>
<summary><strong>Advanced</strong> · The program stands still: CPU at zero, no log lines, the port accepts connections. What now?</summary>

**Short answer.** `SIGQUIT` or the goroutine profile. Look for the largest group: do they wait for a lock, for a channel, for the database?

**Go deeper.** Then look for the **one** that holds it. It often stands in a call without a timeout, with the lock in its hand. Since the port still accepts, only a health check that does real work would have noticed. See [Deadlocks that Go does not notice](/programming/go/25-concurrency-faults/#deadlocks-that-go-does-not-notice).

**They may ask next.** *Why does the port accept, although nothing works?* The kernel does that, until the queue is full.

</details>

<details>
<summary><strong>Intermediate</strong> · You take over a Go service of 80,000 lines without documentation. The first three days?</summary>

**Short answer.** Get it built and tested. Read `main` and draw the wiring. Follow one real request with the debugger. Look at what is changed most often in Git. Write it all down.

**Go deeper.** And look at the operation: metrics, alarms, the last incidents. There you see what really matters. Don't rebuild anything in the first week. See [Get it, and look from above](/programming/go/50-reading-large-projects/#get-it-and-look-from-above).

**They may ask next.** *Which first change do you choose?* A small one with a test that goes all the way to production. So you learn the way.

</details>

<details>
<summary><strong>Intermediate</strong> · Management asks: rewrite the Python service in Go, since it's slow?</summary>

**Short answer.** First measure where the time goes. If it waits for the database, Go brings nothing. If it calculates or has to hold very many connections, Go can be worth it.

**Go deeper.** A cheaper way in between: move only the hot part into its own service. A rewrite costs months, and in this time, the old one goes on changing. See [From a running service](/programming/go/38-profiling/#from-a-running-service).

**They may ask next.** *And other reasons for Go?* One small file, little memory, quick start. For tools and sidecars, that often counts more than the speed.

</details>

<details>
<summary><strong>Advanced</strong> · You find the text of a password in a public Go module of your team. What now?</summary>

**Short answer.** Change the password at once. Deleting the version doesn't help: the module proxy keeps it, and others may have it already.

**Go deeper.** Then look at the access logs, and build a search for secrets into the pipeline. Publish a new version whose `go.mod` has the line `retract v1.4.0`: then `go get` no longer chooses the old one by itself, and warns those who use it. It deletes nothing. See [Where does the code come from?](/programming/go/13-packages-and-modules/#where-does-the-code-come-from).

**They may ask next.** *How do you keep private modules away from the public proxy?* `GOPRIVATE=git.example.com/*`.

</details>

## How you work

<details>
<summary><strong>Intermediate</strong> · How do you review Go code of others?</summary>

**Short answer.** In this order: does it do the right thing, what happens at errors and at cancelling, who ends the goroutines, is there a test, is it simple. Style last, that's what tools are for.

**Go deeper.** Good questions are better than orders: "What happens if this call never answers?" And say what's good, too. See [golangci-lint: many readers at once](/programming/go/18-code-tools/#golangci-lint-many-readers-at-once).

**They may ask next.** *What do you reject for sure?* Missing timeouts, swallowed errors, and secrets in the code.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you decide on a new dependency?</summary>

**Short answer.** What does it save me? Who looks after it, when was the last release, how many others does it bring along, which licence, and could I write the 50 lines myself?

**Go deeper.** Go has a large standard library, so the threshold is high. After that: `govulncheck`, and a wrapper of your own around it, so that you can exchange it. See [Worked example: should we take this module?](/programming/go/13-packages-and-modules/#worked-example-should-we-take-this-module).

**They may ask next.** *How do you keep them up to date?* Small steps, automatically as pull requests, with good tests.

</details>

<details>
<summary><strong>Intermediate</strong> · Tell me about a fault that you looked for a long time.</summary>

**Short answer.** Prepare one real story: what one saw, what you assumed first, how you proved it wrong, what the cause was, and what has been different since then.

**Go deeper.** The most valuable part is the wrong turn and how you noticed it. Tell about it without blame for others. If you have none yet: the labs of this course are real faults, for example the lost lease. See [Worked example: the price service](/programming/go/25-concurrency-faults/#worked-example-the-price-service).

**They may ask next.** *What did you change so that it doesn't happen again?* A test, an alarm, or a rule that a tool checks. "Be more careful" is no answer.

</details>

<details>
<summary><strong>Intermediate</strong> · When is something fast enough?</summary>

**Short answer.** When it fulfils the goal that was agreed on beforehand, for example "p99 under 200 ms at 500 requests per second", with some room.

**Go deeper.** After that, each improvement costs readability. Make it work, make it right, then measure, and only then make it fast. See [Count, then save](/programming/go/36-memory/#count-then-save).

**They may ask next.** *And if there's no goal?* Ask who is waiting, and how long is annoying. Then write down a number.

</details>

## The last five minutes

"Do you have any questions for us?" Always say yes. Good ones, for a job with Go:

- How does a change get into production here, and how long does it take?
- What was the last larger failure, and what has been different since then?
- Which Go version do you use, and how do you keep it and the dependencies up to date?
- Who is woken up at night, how often, and what happens on the day after?
- What would you like to be better in the code, if you had a month for it?

The answers tell you more than the job advert. And the way in which somebody answers the second question tells you the most.

```next
The woman closes her notebook. "Good answers," she says. "But I've heard good answers from many people. Come over to my table tomorrow, and bring your laptop. I'll put a few small things in front of you that are broken."
That's the more honest half of an interview: showing it.
/programming/go/96-interview-tasks/ | Interview tasks
```
