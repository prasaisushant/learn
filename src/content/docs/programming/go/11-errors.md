---
title: Errors
description: Wrapping, errors.Is and errors.AsType, own error types, joining, when to panic and recover, and messages that help at 3 in the morning.
sidebar:
  label: Errors
  order: 11
---

*Tested with Go 1.27.5 on Linux (x86-64). Time: about 90 minutes with the exercises.*

```story
03:12. Your phone. The airport branch cannot sell anything. You open the log and find one line:
`error: not found`
Not found? What? The file, the server, the coffee? You search until 05:40. A certificate had moved to another directory.
"Would it have been so hard," you ask the empty kitchen, "to say **what** was not found?" Then you look into the code. You wrote it.
```

```guess
? Which message would have saved the night?
- `ERROR!!! FATAL not found`
- `an unexpected error occurred, please contact support`
+ `start shop: load certificate: open /etc/shop/tls.pem: no such file or directory`
! It is a chain. Each part of the program adds what **it** wanted to do. Read from left to right, it tells the story from the goal down to the cause. This page shows how to build such chains, and how a program can still read them.
```

## The basics first

You know the pattern since lesson 4:

```go norun
value, err := doSomething()
if err != nil {
	return fmt.Errorf("doing something: %w", err)
}
```

The `if` is not only habit. `fmt.Errorf` **never** returns `nil`. If you write `return fmt.Errorf("saving: %w", save())` to be short, a success becomes an error with the text `saving: %!w(<nil>)`.

`error` is an [interface](/programming/go/10-interfaces/) with one method:

```go norun
type error interface {
	Error() string
}
```

So every type with a method `Error() string` is an error. There is no magic.

What does a good chain look like, and how does it grow?

```go title="chain/main.go"
package main

import (
	"fmt"
	"os"
)

func readFile(name string) ([]byte, error) {
	return os.ReadFile(name)
}

func loadCertificate() error {
	_, err := readFile("/etc/shop/tls.pem")
	if err != nil {
		return fmt.Errorf("load certificate: %w", err)
	}
	return nil
}

func startShop() error {
	if err := loadCertificate(); err != nil {
		return fmt.Errorf("start shop: %w", err)
	}
	return nil
}

func main() {
	if err := startShop(); err != nil {
		fmt.Fprintln(os.Stderr, "error:", err)
		os.Exit(1)
	}
}
```

```text
error: start shop: load certificate: open /etc/shop/tls.pem: no such file or directory
exit status 1
```

```scene
title The error travels up, and everybody adds one line
o file 0,1.2 "os" "no such file"
c lock 45,1.2 "loadCertificate"
s cafe 45,0 "startShop"
m terminal 100,0 "main" "prints it"
step The system reports: `no such file or directory`. The package `os` adds the name of the file. | o>c "open ...: no such file" red | hi c
step `loadCertificate` adds what it wanted: "load certificate". | c>s "load certificate: ..." orange | hi s
step `startShop` adds its goal. `main` prints the whole chain, **once**. | s>m "start shop: ..." blue | hi m
```

:::tip[First visit?]
Read about [`%w` and `errors.Is`](#is-it-this-error-errorsis), [writing messages](#how-to-write-a-good-message) and [handle or return](#handle-it-or-return-it-never-both). Own types and `recover` can wait.
:::

## Why this matters

A shop wrote its orders to a disk. The disk was full, and writing failed. The code had `f.Close()` at the end and ignored the result. For six hours, the shop said "Thank you for your order", and saved nothing.

An error that you ignore is not gone. It only comes back later, in another place, without its story. Error handling is not decoration around the "real" code. In software that runs all day, it is half of the real code.

## Objectives

After this page you can:

- wrap errors so that the chain tells the story
- ask for a certain error with `errors.Is`, and get details with `errors.AsType`
- design sentinel errors and own error types, and choose between them
- report several errors at once
- clean up correctly if closing fails
- say when `panic` is right, and what `recover` can do

## Prerequisites

- [Functions](/programming/go/04-functions/): errors as results, `defer`
- [Interfaces](/programming/go/10-interfaces/): type assertion, the nil trap

## Mental model

```mermaid
flowchart LR
  A["start shop: ..."] -->|"%w"| B["load certificate: ..."] -->|"%w"| C["open /etc/shop/tls.pem"] -->|wraps| D["ErrNotExist"]
  Q["errors.Is(err, fs.ErrNotExist)"] -.->|"walks along the chain"| D
```

A wrapped error is a chain of boxes, each one with the next one inside. People read the text. Programs walk along the chain and ask: "is this one somewhere in there?"

## In depth

### Is it this error? `errors.Is`

The errors of all file systems are in the package `io/fs`: `fs.ErrNotExist` (it isn't there), `fs.ErrPermission` (not allowed), `fs.ErrExist` (it is already there).

A program often wants to react to **one certain** error: if the file does not exist, make a new one. All other errors are real problems.

```go title="is/main.go"
package main

import (
	"errors"
	"fmt"
	"io/fs"
	"os"
)

func load(name string) (string, error) {
	data, err := os.ReadFile(name)
	if err != nil {
		return "", fmt.Errorf("load settings: %w", err)
	}
	return string(data), nil
}

func main() {
	_, err := load("/tmp/no-such-file")

	fmt.Println(err == fs.ErrNotExist)
	fmt.Println(errors.Is(err, fs.ErrNotExist))

	if errors.Is(err, fs.ErrNotExist) {
		fmt.Println("no settings yet, using the defaults")
	}

	_, err = load("/etc/passwd/x") // a file is no directory
	fmt.Println(errors.Is(err, fs.ErrNotExist), err != nil)
}
```

```text
false
true
no settings yet, using the defaults
false true
```

The last line is the counter-example: `/etc/passwd` is a file, so nothing can lie "in" it. That is an error too (the `true` at the end), but not "it does not exist" (the `false`).

`err == fs.ErrNotExist` is false, because `err` is the outer box. `errors.Is` opens one box after the other and compares. **Since errors can be wrapped, `==` is wrong for them.** The only exception you see in old code is `err == io.EOF` directly after a `Read`.

Never compare the text: `strings.Contains(err.Error(), "not found")`. Somebody improves the wording, and your program breaks.

### `%w` or `%v`?

Both put the text of the inner error into the message. But only `%w` keeps the inner error reachable:

```go title="wv/main.go"
package main

import (
	"errors"
	"fmt"
)

var ErrSoldOut = errors.New("sold out")

func main() {
	a := fmt.Errorf("order cake: %w", ErrSoldOut)
	b := fmt.Errorf("order cake: %v", ErrSoldOut)

	fmt.Println(a)
	fmt.Println(b)
	fmt.Println(errors.Is(a, ErrSoldOut), errors.Is(b, ErrSoldOut))
	fmt.Println(errors.Unwrap(a) == ErrSoldOut)
}
```

```text
order cake: sold out
order cake: sold out
true false
true
```

One sentence may also contain several `%w`, and `errors.Is` finds each of them. `errors.Unwrap` can only follow a single one and gives `nil` then. So use `errors.Is`, and leave `Unwrap` alone.

`errors.Unwrap` opens exactly one box. You rarely need it: `errors.Is` opens them all for you.

The texts look the same. The behaviour does not. Take `%w` as the default. Take `%v` at the border of a package, if others should not depend on what is inside. For example, if you say `%w` for an error of your database, users of your package may check for it. Then you can never change the database without breaking them.

### Sentinel errors: a known sign

`ErrSoldOut` is a **sentinel error**: a variable with a fixed error, made once, for comparing. By convention, the name begins with `Err`, or `err` if it is private.

```go title="sentinel/main.go"
package main

import (
	"errors"
	"fmt"
)

var (
	ErrSoldOut     = errors.New("sold out")
	ErrUnknownItem = errors.New("unknown item")
)

func take(stock map[string]int, name string) error {
	n, ok := stock[name]
	switch {
	case !ok:
		return fmt.Errorf("take %q: %w", name, ErrUnknownItem)
	case n == 0:
		return fmt.Errorf("take %q: %w", name, ErrSoldOut)
	}
	stock[name]--
	return nil
}

func main() {
	stock := map[string]int{"cake": 1}
	for _, name := range []string{"cake", "cake", "cale"} {
		err := take(stock, name)
		switch {
		case err == nil:
			fmt.Println("here you are:", name)
		case errors.Is(err, ErrSoldOut):
			fmt.Println("sorry, come back tomorrow")
		default:
			fmt.Println("error:", err)
		}
	}
}
```

```text
here you are: cake
sorry, come back tomorrow
error: take "cale": unknown item
```

Two errors with the same text are **not** equal: `errors.New("x") == errors.New("x")` is false. Each call makes a new one. So make it once, as a package variable.

### Own error types: when details matter

A sentinel says only "this happened". If the caller needs details, such as how many are left, or after how many seconds to try again, use a type:

```go title="astype/main.go"
package main

import (
	"errors"
	"fmt"
)

type StockError struct {
	Item       string
	Want, Have int
}

func (e *StockError) Error() string {
	return fmt.Sprintf("not enough %s: want %d, have %d", e.Item, e.Want, e.Have)
}

func order(want int) error {
	if want > 3 {
		return fmt.Errorf("order 7731: %w", &StockError{"cake", want, 3})
	}
	return nil
}

func main() {
	err := order(5)
	fmt.Println(err)

	if se, ok := errors.AsType[*StockError](err); ok {
		fmt.Println("I can offer you", se.Have)
	}

	var se *StockError
	if errors.As(err, &se) {
		fmt.Println("the older way:", se.Have)
	}
}
```

```text
order 7731: not enough cake: want 5, have 3
I can offer you 3
the older way: 3
```

- `errors.AsType[*StockError](err)` walks along the chain and searches for an error of this **type**. It gives you the error itself, so you can use its fields. The square brackets name the type. You will see why in the lesson on [generics](/programming/go/12-generics/).
- `errors.As(err, &se)` is the same in the form before Go 1.26. You will find it in all existing code. The variable must be made first, and you hand over its address.

| You want to know | Use |
| --- | --- |
| Did it fail? | `err != nil` |
| Is it this one known error? | `errors.Is(err, ErrSoldOut)` |
| Is it this kind of error, and which details? | `errors.AsType[*StockError](err)` |

Begin with plain `fmt.Errorf`. Add a sentinel when a caller must react to it. Add a type when details are needed. Each public error is a promise that you must keep.

### Handle it, or return it. Never both

```go title="twice/main.go"
package main

import (
	"errors"
	"fmt"
)

func save() error { return errors.New("disk full") }

func order() error {
	if err := save(); err != nil {
		fmt.Println("LOG error in order:", err)
		return fmt.Errorf("order: %w", err)
	}
	return nil
}

func main() {
	if err := order(); err != nil {
		fmt.Println("LOG error in main:", err)
	}
}
```

```text
LOG error in order: disk full
LOG error in main: order: disk full
```

One problem, two lines in the log. With five levels, it is five lines, mixed with those of other requests. Nobody can count the real errors any more.

**The rule:** each error is handled exactly **once**. To handle means: log it, or try again, or use a default, or tell the user. If you do not handle it, wrap it and return it, and say nothing.

### How to write a good message

| Good | Bad | Why |
| --- | --- | --- |
| `open config: ...` | `Error while trying to open config!` | The word "error" in every part of the chain is noise |
| `parse port "80a": ...` | `invalid port` | Which value was it? |
| small letter, no period | `Could not connect.` | It becomes the middle of a chain |
| `connect to 10.0.5.2:5432: ...` | `database problem` | Where to? |

- Say what **you** wanted to do, not what failed below. The inner error says this already.
- Put values from outside into `%q`. Then you see spaces and empty texts.
- **Do not add what the inner error says anyway.** `os.Open` puts the file name into its error. `open /etc/x: open /etc/x: no such file` is a typical double.
- No passwords and no tokens. Errors end up in logs, and logs are read by many.

### Several errors at once

A form has three mistakes. Telling them one by one is unfriendly. `errors.Join` collects them:

```go title="join/main.go"
package main

import (
	"errors"
	"fmt"
)

type Config struct {
	Port int
	Name string
}

var ErrNoName = errors.New("name is missing")

func (c Config) Validate() error {
	var errs []error
	if c.Port < 1 || c.Port > 65535 {
		errs = append(errs, fmt.Errorf("port %d is not between 1 and 65535", c.Port))
	}
	if c.Name == "" {
		errs = append(errs, ErrNoName)
	}
	return errors.Join(errs...)
}

func main() {
	err := Config{Port: 99999}.Validate()
	fmt.Println(err)
	fmt.Println(errors.Is(err, ErrNoName))

	fmt.Println(Config{Port: 80, Name: "shop"}.Validate())
}
```

```text
port 99999 is not between 1 and 65535
name is missing
true
<nil>
```

`errors.Join` with nothing (or only `nil`) returns `nil`. So no extra question is needed. `errors.Is` finds each one of the joined errors. But `errors.AsType` and `errors.As` give you only the **first** one that fits. If one server said 404 and the other one 503, and both errors have the same type, you only see the 404. If all of them count, decide while collecting.

### `Close` can fail too

When you **read** a file, `defer f.Close()` is fine. When you **write**, the error of `Close` can be the only sign that the data did not reach the disk:

```go title="closeerr/main.go"
package main

import (
	"errors"
	"fmt"
	"os"
)

func save(name, text string) (err error) {
	f, err := os.Create(name)
	if err != nil {
		return fmt.Errorf("save order: %w", err)
	}
	defer func() {
		err = errors.Join(err, f.Close())
	}()

	_, err = f.WriteString(text)
	return err
}

func main() {
	fmt.Println(save("/tmp/order.txt", "latte\n"))
	fmt.Println(save("/dev/full", "latte\n"))
}
```

```text
<nil>
write /dev/full: no space left on device
```

In this example, already the writing reports the error, not `Close`. With a local disk this is normal. `Close` is the first to complain when the data is sent later: network drives do this. The form above catches both.

`/dev/full` is a special file of Linux. Every write to it fails, as if the disk were full. It is perfect for testing.

(And what if the power fails? After `Close`, Linux may keep the data in memory for some seconds. `f.Sync()` waits until the disk has them. Lesson 28 shows it.)

Here you see the one good use of a **named result**. `return err` first puts the value into the result `err`. Then the deferred function runs, and it can still change this result. Without a name, the error of `Close` would be lost. The `()` behind the last bracket calls the function: `defer` wants a call, not only a function.

And `f, err := os.Create(name)`, doesn't it make a new `err` that hides the result? No: `:=` makes only the names new that do not exist yet **in the same block**, and the results belong to the block of the function. So only `f` is new. Inside an `if` block, it would be a shadow.

### Panic: when the program itself is wrong

A `panic` stops the normal way. All `defer` calls run, function by function, and then the program ends with a stack trace and exit code 2. The trace goes to **standard error**. So after `./app > out.txt`, it isn't in the file. A cron job or a service must catch the second channel too: `./app > out.txt 2>&1`.

```go title="panic/main.go" fails
package main

import "fmt"

func seat(table int) {
	defer fmt.Println("clean up seat")
	if table < 0 {
		panic(fmt.Sprintf("seat: impossible table %d", table))
	}
}

func main() {
	defer fmt.Println("clean up main")
	seat(-1)
	fmt.Println("never printed")
}
```

```text title="Example run"
clean up seat
clean up main
panic: seat: impossible table -1

goroutine 1 [running]:
main.seat(0x9786f2caea8?)
	/home/mira/code/panic/main.go:8 +0xb9
main.main()
	/home/mira/code/panic/main.go:14 +0x5d
exit status 2
```

| Return an **error** | Use a **panic** |
| --- | --- |
| Something in the world went wrong: file, network, input | The program itself contains a mistake |
| It will happen, and it is nobody's fault | It can never happen if the code is right |
| The caller can do something | Going on would make it worse |

A library must not panic because of bad input. The usual exception: functions whose name begins with `Must`, such as `regexp.MustCompile`. They are for fixed values at the start of the program, where a mistake should stop everything at once.

### `recover`: catch a panic

```go title="recover/main.go"
package main

import (
	"errors"
	"fmt"
)

func handle(id int, orders []string) (err error) {
	defer func() {
		if r := recover(); r != nil {
			err = fmt.Errorf("request %d: panic: %v", id, r)
		}
	}()
	fmt.Println("order:", orders[id])
	return nil
}

func main() {
	orders := []string{"latte", "tea"}
	for id := range 3 {
		if err := handle(id, orders); err != nil {
			fmt.Println("error:", err)
		}
	}
	fmt.Println("the server is still running")

	func() {
		defer func() { fmt.Println("recovered:", recover()) }()
		panic(errors.New("oven on fire"))
	}()
}
```

```text
order: latte
order: tea
error: request 2: panic: runtime error: index out of range [2] with length 2
the server is still running
recovered: oven on fire
```

`recover()` works only **directly inside a deferred function**. It stops the panic and gives you its value. `nil` means that there was no panic.

The value is what somebody gave to `panic`. For the faults of Go itself (index out of range, `nil` pointer, division by zero), it is a real `error`. So `if err, ok := v.(error); ok` lets you wrap it with `%w`.

**A panic while tidying up:** if a deferred function crashes too, the trace shows both, the oldest first. `recover` only gives you the **newest**, and that hides the true cause. So read the trace from the top.

**Where does it go on?** Not after the line that panicked. The function with the `defer` is over, and returns to its caller. What does it return? What stands in its results at that moment, so usually the zero values: `0` and `nil`. For the caller, this looks like success! So give the error result a name, and set it in the deferred function, as here.

Use it at one place: at the border where independent work begins. A web server answers one request with "500" and goes on with the others. Do not use it as a replacement for error handling. A crash is often the **safer** end: after a panic, shared data may be half changed, and a fresh start by systemd or Kubernetes has clean data. And everybody sees it.

Three things that `recover` cannot catch: a panic in **another goroutine**, `fatal error` (such as two writers in one map, or no more memory), and `os.Exit`.

## Worked example: try again, but only if it makes sense

The shop asks the supplier for prices. Sometimes the network has a hiccup, and a second try helps. Sometimes the item does not exist, and a hundred tries do not help.

**Step 1: the question that the caller has:** "Is it worth trying again?" It is a yes or no, so we use a type that can say it:

```go title="retry/main.go"
package main

import (
	"errors"
	"fmt"
	"time"
)

var ErrUnknownItem = errors.New("unknown item")

// TemporaryError marks errors for which another try makes sense.
type TemporaryError struct {
	After time.Duration
	Err   error
}

func (e *TemporaryError) Error() string { return e.Err.Error() }
func (e *TemporaryError) Unwrap() error { return e.Err }

// fetch plays the supplier: the first two calls fail.
func fetch(item string, call int) (int, error) {
	if item != "beans" {
		return 0, fmt.Errorf("fetch %q: %w", item, ErrUnknownItem)
	}
	if call < 3 {
		return 0, &TemporaryError{10 * time.Millisecond, errors.New("connection reset")}
	}
	return 1290, nil
}

func price(item string) (int, error) {
	const attempts = 5
	var last error
	for call := 1; call <= attempts; call++ {
		cents, err := fetch(item, call)
		if err == nil {
			return cents, nil
		}
		tmp, ok := errors.AsType[*TemporaryError](err)
		if !ok {
			return 0, fmt.Errorf("price: %w", err)
		}
		fmt.Println("  attempt", call, "failed:", err)
		last = err
		time.Sleep(tmp.After)
	}
	return 0, fmt.Errorf("price of %q: gave up after %d attempts: %w", item, attempts, last)
}

func main() {
	fmt.Println(price("beans"))
	_, err := price("unicorn")
	fmt.Println(err, errors.Is(err, ErrUnknownItem))
}
```

```text
  attempt 1 failed: connection reset
  attempt 2 failed: connection reset
1290 <nil>
price: fetch "unicorn": unknown item true
```

**Step 2: the new part is `Unwrap`.** Your own type wraps another error. With the method `Unwrap() error`, `errors.Is` and `errors.AsType` can go on into it. Without it, the chain would end here.

**Step 3: read the function `price`.** Success: return at once. Not temporary: return at once, wrapped. Temporary: wait and try again. At the end: say how often, and give the last cause. Each way out tells the truth.

## Demo lab: a tool with honest errors

Time: 25 minutes. The tool reads a file with settings, `name = value`, and reports **all** mistakes with line numbers.

1. Write the program:

   ```bash
   mkdir -p ~/code/settings && cd ~/code/settings
   cat > main.go <<'END'
   package main

   import (
   	"bufio"
   	"errors"
   	"fmt"
   	"io"
   	"io/fs"
   	"os"
   	"strings"
   )

   type LineError struct {
   	Line int
   	Err  error
   }

   func (e *LineError) Error() string { return fmt.Sprintf("line %d: %v", e.Line, e.Err) }
   func (e *LineError) Unwrap() error { return e.Err }

   var ErrDuplicate = errors.New("given twice")

   func parse(r io.Reader) (map[string]string, error) {
   	out := map[string]string{}
   	var errs []error
   	sc := bufio.NewScanner(r)
   	for n := 1; sc.Scan(); n++ {
   		text, _, _ := strings.Cut(sc.Text(), "#")
   		if strings.TrimSpace(text) == "" {
   			continue
   		}
   		key, value, ok := strings.Cut(text, "=")
   		key = strings.TrimSpace(key)
   		if !ok || key == "" {
   			errs = append(errs, &LineError{n, fmt.Errorf("want name = value, got %q", text)})
   			continue
   		}
   		if _, exists := out[key]; exists {
   			errs = append(errs, &LineError{n, fmt.Errorf("%q: %w", key, ErrDuplicate)})
   			continue
   		}
   		out[key] = strings.TrimSpace(value)
   	}
   	if err := sc.Err(); err != nil {
   		return nil, err
   	}
   	return out, errors.Join(errs...)
   }

   func run(name string) error {
   	f, err := os.Open(name)
   	if errors.Is(err, fs.ErrNotExist) {
   		fmt.Println("no settings file, using defaults")
   		return nil
   	}
   	if err != nil {
   		return err
   	}
   	defer f.Close()

   	settings, err := parse(f)
   	if err != nil {
   		return fmt.Errorf("%s:\n%w", name, err)
   	}
   	fmt.Println(len(settings), "settings are fine")
   	return nil
   }

   func main() {
   	if len(os.Args) != 2 {
   		fmt.Fprintln(os.Stderr, "usage: settings FILE")
   		os.Exit(2)
   	}
   	if err := run(os.Args[1]); err != nil {
   		fmt.Fprintln(os.Stderr, "settings:", err)
   		os.Exit(1)
   	}
   }
   END
   go build -o settings main.go
   ```

2. Try the four situations:

   ```bash
   printf 'port = 8080 # web\nname = shop\n' > good.conf
   printf 'port = 8080\nname shop\n\nport = 9090\n' > bad.conf
   ./settings good.conf
   ./settings bad.conf; echo "exit code $?"
   ./settings missing.conf
   ./settings /tmp; echo "exit code $?"
   ```

   ```text
   2 settings are fine
   settings: bad.conf:
   line 2: want name = value, got "name shop"
   line 4: "port": given twice
   exit code 1
   no settings file, using defaults
   settings: /tmp:
   read /tmp: is a directory
   exit code 1
   ```

3. Look at the last one. `/tmp` is a directory. Opening works, reading does not. Only because we ask `sc.Err()` after the loop do we notice it. **Delete these three lines and try again:** the tool then says `0 settings are fine`. That is exactly the kind of lie that costs a night.

## Exercises

**Recall**

1. Which method makes a type an error?
2. What is the difference between `%w` and `%v` in `fmt.Errorf`?
3. Where does `recover` work?

**Apply**

4. Write `func parsePort(s string) (int, error)` with a sentinel `ErrPortRange`, and wrap the error of `strconv.Atoi`.
5. Write a type `TimeoutError` with the field `After time.Duration`. Make an error that wraps it twice, and get the duration out again.
6. Write a function that runs a list of `func() error`, all of them, and returns all errors together.

**Troubleshoot**

7. `if err == ErrSoldOut` was right for a year. Since yesterday, it is never true. What did somebody change, and what is the right check?
8. The log shows each error four times. What is the reason?
9. `recover()` stands in `main`, but the program still ends when a goroutine panics. Why?

**Design**

10. You write a package for others. Which errors do you make public?
11. An error should be shown to a guest in the web shop. What do you show, and what do you log?
12. Error or panic: a missing template at the start of the program, a missing file that the user named, an index that your own code calculated wrongly?

<details>
<summary>Solutions</summary>

1. `Error() string`.
2. `%w` keeps the inner error in the chain, so that `errors.Is` finds it. `%v` copies only the text.
3. Directly in a deferred function, in the same goroutine as the panic.
4. For example:

    ```go
    package main

    import (
    	"errors"
    	"fmt"
    	"strconv"
    )

    var ErrPortRange = errors.New("port must be between 1 and 65535")

    func parsePort(s string) (int, error) {
    	n, err := strconv.Atoi(s)
    	if err != nil {
    		return 0, fmt.Errorf("parse port: %w", err)
    	}
    	if n < 1 || n > 65535 {
    		return 0, fmt.Errorf("parse port %d: %w", n, ErrPortRange)
    	}
    	return n, nil
    }

    func main() {
    	for _, s := range []string{"80", "80a", "70000"} {
    		n, err := parsePort(s)
    		fmt.Println(n, err, errors.Is(err, ErrPortRange))
    	}
    }
    ```

    ```text
    80 <nil> false
    0 parse port: strconv.Atoi: parsing "80a": invalid syntax false
    0 parse port 70000: port must be between 1 and 65535 true
    ```

5. `err := fmt.Errorf("a: %w", fmt.Errorf("b: %w", &TimeoutError{3 * time.Second}))`, then `if te, ok := errors.AsType[*TimeoutError](err); ok { fmt.Println(te.After) }`.
6. `var errs []error`, `for _, f := range tasks { errs = append(errs, f()) }`, `return errors.Join(errs...)`. `Join` ignores every `nil`.
7. Somebody wrapped the error with `%w` to add details, which is good. The check must be `errors.Is(err, ErrSoldOut)`.
8. Each level logs the error **and** returns it. Only the outermost one should log.
9. A panic can only be caught in the goroutine in which it happens. Each goroutine needs its own deferred `recover` at its beginning, if it may panic.
10. Only those to which callers must react, for example `ErrNotFound`. Everything else is text. Public errors are hard to change later.
11. The guest sees a friendly sentence and a short number of the request. The log gets the whole chain with the same number. Details such as paths and addresses help attackers. At a login, even the **choice** of the answer gives something away: "unknown user" and "wrong password" must look the same, with the same status 401, and take about the same time.
12. Missing template: stop at the start, a `Must` function is fine. File of the user: an error with a clear message. Own wrong index: a panic, it is a bug.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `bash ~/learn/labs/programming/go/11-errors/break.sh`. It makes `~/code/broken11`.

**What Mira reports:** "When the cake is sold out, the program should say sorry and go on. Instead, it stops with an error. And our monitoring says that everything is fine: the exit code is 0. When my colleague repaired the first part, the error with 'tee' also ended with 0."

It should print `here is your cake`, `sorry, no cake left`, then the error about the unknown item on the error output, and end with exit code 1.

<details>
<summary>Solution</summary>

1. `take` uses `%v`, so `ErrSoldOut` is lost in the text. Write `%w`.
2. `err == ErrSoldOut` compares only the outer box. Write `errors.Is(err, ErrSoldOut)`. You need both repairs.
3. In `run`, the real error is printed, and then `return nil` says "all is well". So the exit code is 0, and the monitoring is satisfied. Write `return err`, and do not print it there. `main` does it.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which verb in `fmt.Errorf` keeps the inner error reachable? Type it.
= %w
! `%v` copies only the text.

? How do you check for a known error that may be wrapped?
- `err == ErrX`
+ `errors.Is(err, ErrX)`
- `err.Error() == "x"`
! It walks along the whole chain.

? You need the field `RetryAfter` of an own error type. What do you use?
- `errors.Is`
+ `errors.AsType`
- `errors.Join`
! In older code, it is `errors.As`.

? An error is logged and also returned. What is wrong with it?
+ It appears several times in the log
- It is lost
- Nothing, this is good style
! Handle it once, or return it.

? Which message fits best into a chain?
- `Error: Failed to open file!`
+ `open settings: `
- `Something went wrong.`
! Small letter, no period, what you wanted to do.

? What does `errors.Join(nil, nil)` return? Type it.
= nil
! So you need no check before it.

? When is a `panic` right?
- When a file is missing
- When the network is down
+ When the program itself contains a mistake
! For the rest, return an error.

? Where must `recover()` be called?
- At the beginning of `main`
+ In a deferred function
- After the line that panics
! And in the same goroutine.

? Why check the error of `Close` after writing?
+ The data may not have reached the disk
- Otherwise the file stays open
- The compiler wants it
! For reading, it does not matter.

? `errors.New("a") == errors.New("a")` is ...
- true
+ false
! Each call makes a new error. Make sentinels once.
```

## Common mistakes

- **`_ = f()` and "it never fails".**
- **`%v` by habit**, and then `errors.Is` finds nothing.
- **Comparing the text of an error.**
- **"failed to ... failed to ... failed to ..."** Say only what you wanted.
- **Printing the error and returning `nil`.** The caller believes that all is well.
- **`panic` for wrong input.**
- **`recover` that hides everything.** At least log it, with `debug.Stack()` from the package `runtime/debug`, and count it in a metric. It gives you the call stack as text. (In the deferred function, it still shows the line that panicked.)

## In production

- **One log line for each failed request**, with the whole chain and the number of the request.
- **Metrics:** count errors by kind and not by text. Texts contain names and numbers, and would make millions of different series.
- **Kubernetes:** the last lines of a crashed container are in `kubectl logs --previous`. A clear chain there saves the search.
- **Exit codes** matter for jobs: a job that prints an error and ends with 0 is "successful" for cron, systemd and Kubernetes.

## The same idea in other languages

- **[Python](/programming/python/10-errors/):** exceptions fly up by themselves, and `raise ... from err` makes a chain. The danger is the opposite one: you don't see in the code which lines can fail.
- **[Rust](/programming/rust/15-errors/):** `Result<T, E>` and the `?` sign. An ignored error is a warning of the compiler. `anyhow` adds context as `%w` does.
- **Java:** some exceptions must be declared (`throws`). Many people catch them and do nothing, which is the same as `_` in Go.
- **Shell:** `set -euo pipefail` is the attempt to notice errors at all.

## Oral questions

1. *How do you design error handling in a service?* Strong answer: wrap with context, handle once at the border, sentinel or type only if callers react, user message and log separated. ([Handle or return](#handle-it-or-return-it-never-both))
2. *`errors.Is` and `errors.As`/`AsType`: what is the difference?* Strong answer: a certain value, or a type with details, both walk the chain. ([Own types](#own-error-types-when-details-matter))
3. *When would you use `%v` in place of `%w`?* Strong answer: at the border of a package, so that nobody depends on the inside. ([%w or %v](#w-or-v))
4. *Panic or error?* Strong answer: bug or world, `Must` at the start, `recover` at the border of a request. ([Panic](#panic-when-the-program-itself-is-wrong))
5. *How can data be lost although every write returned no error?* Strong answer: `Close` was not checked, data still in buffers, for real safety `Sync`. ([Close](#close-can-fail-too))

## Cheat sheet

| Task | Code |
| --- | --- |
| New error | `errors.New("sold out")` |
| Add context | `fmt.Errorf("open shop: %w", err)` |
| Known error | `var ErrSoldOut = errors.New("sold out")` |
| Check it | `errors.Is(err, ErrSoldOut)` |
| Get the details | `if e, ok := errors.AsType[*StockError](err); ok { }` |
| Before Go 1.26 | `var e *StockError; errors.As(err, &e)` |
| Several | `errors.Join(errs...)` |
| Own type | `Error() string`, and `Unwrap() error` if it wraps |
| Catch a panic | `defer func() { if r := recover(); r != nil { } }()` |

## Primary sources

- [Package `errors`](https://pkg.go.dev/errors)
- [The Go blog: Working with errors in Go 1.13](https://go.dev/blog/go1.13-errors)
- [The Go blog: Errors are values](https://go.dev/blog/errors-are-values)
- [Go Code Review Comments: error strings](https://go.dev/wiki/CodeReviewComments#error-strings)

```next
One line in the log tells you what, where and why. The next night call takes four minutes.
You have written `max` for prices. Then for temperatures. Then for times. Three functions with the same lines and different types. In `errors.AsType[...]`, you have already seen square brackets that nobody explained to you.
/programming/go/12-generics/ | Generics
```
