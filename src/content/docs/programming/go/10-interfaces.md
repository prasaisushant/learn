---
title: Interfaces
description: What a type can do, not what it is. Small interfaces, io.Reader and io.Writer, type switches, fakes for tests, and the nil interface trap.
sidebar:
  label: Interfaces
  order: 10
---

*Tested with Go 1.27.5 on Linux (x86-64). Time: about 2 hours with the exercises.*

```story
The receipt appears on the screen. On Monday, Mira wants it on paper. On Tuesday, by mail. On Wednesday, the harbour branch gets a printer that speaks a different language.
You have `printToScreen`, `printToPaper`, `printToMail` and `printToHarbourPrinter`. Four times the same receipt, and in one of them, the tax is missing.
Lena points at the wall. "This socket," she says, "does not know if I plug in a lamp or a coffee machine. It only wants two round pins." You look at the socket for a long time.
```

```guess
? `fmt.Println` can print a type that you invented five minutes ago. The people who wrote `fmt` have never heard of it. How is it possible?
- `fmt` contains a list of all types
+ `fmt` asks only: "do you have a method `String() string`?"
- The compiler rewrites `fmt` for you
! It does not matter what your type **is**. It matters what it **can do**. A list of required methods is called an interface, and it is the most powerful idea in Go.
```

## The basics first

An **interface** is a list of methods. Every type that has all these methods fits, like every plug with two round pins fits into the socket:

```go title="notify/main.go"
package main

import "fmt"

type Notifier interface {
	Notify(text string)
}

type Mail struct{ Address string }

func (m Mail) Notify(text string) {
	fmt.Println("mail to", m.Address+":", text)
}

type Bell struct{}

func (Bell) Notify(text string) {
	fmt.Println("DING!", text)
}

func orderReady(n Notifier, table int) {
	n.Notify(fmt.Sprintf("order for table %d is ready", table))
}

func main() {
	orderReady(Mail{"lena@example.com"}, 4)
	orderReady(Bell{}, 7)
}
```

```text
mail to lena@example.com: order for table 4 is ready
DING! order for table 7 is ready
```

(`func (Bell) Notify` has no name before the type. If the method doesn't need the value, you may leave the name out.)

Read `orderReady` again. It does not know mails and it does not know bells. It says: "give me anything that can `Notify`". Tomorrow, you write a type for the app, with a method `Notify`, and `orderReady` works with it **without a change**.

```scene
title The function sees only the socket
f gear 5,0.6 "orderReady" "wants a Notifier"
s pipe 45,0.6 "Notifier" "the socket"
m letter 95,0 "Mail" "can Notify"
b bell 95,1.2 "Bell" "can Notify"
step The function calls `n.Notify(...)`. It does not know who is behind it. | f>s "Notify" blue | hi s
step Today a `Mail` is plugged in. So its method runs. | s>m "table 4" green | hi m
step Tomorrow a `Bell`. The function has not changed. | s>b "table 7" orange | hi b
```

Note what is **missing**: nowhere does `Mail` say "I am a `Notifier`". In Java, you would write `implements`. In Go, a type fits if it has the methods. That's all. So a type can even fit to an interface that was written years later, by somebody else.

If a method is missing, the compiler says so:

```go title="misfit/main.go" fails
package main

type Notifier interface {
	Notify(text string)
}

type Cup struct{}

func main() {
	var n Notifier = Cup{}
	n.Notify("hello")
}
```

```text
# command-line-arguments
misfit/main.go:10:19: cannot use Cup{} (value of struct type Cup) as Notifier value in variable declaration: Cup does not implement Notifier (missing method Notify)
```

:::tip[First visit?]
Understand the example above, then read [Writer and Reader](#iowriter-the-most-useful-interface-of-all). The [nil trap](#the-nil-trap-an-interface-that-is-not-quite-nil) is for the day when `err != nil` is true and you see `<nil>`. That day will come.
:::

## Why this matters

A team wanted to test the ordering of coffee. But each test sent a real order to a real supplier. After the third run, 40 kilograms of beans stood in the hallway.

The code called the supplier directly. If it had asked for "something that can order", the test could have plugged in a fake that only writes down what was ordered. Interfaces are the places where you can take a program apart. Without them, you can only test everything together, or nothing.

## Objectives

After this page you can:

- write an interface, and types that fit
- use `io.Writer` and `io.Reader` to connect programs with files, texts and networks
- replace a real service with a fake in a test
- look into an interface with a type assertion and a type switch
- explain what an interface value contains, and find the nil trap
- decide where an interface helps, and where it only makes reading harder

## Prerequisites

- [Structs and methods](/programming/go/09-structs-and-methods/)
- [Pointers](/programming/go/08-pointers/)

## Mental model

```mermaid
flowchart LR
  subgraph "interface value"
    T["type: Mail"]
    V["value: lena@example.com"]
  end
  C["n.Notify(...)"] --> T
  T -->|"has the method"| M["Mail.Notify"]
  V -->|"becomes the receiver"| M
```

A variable of an interface type is a box with two compartments: **which type** is inside, and **the value**. When you call a method, Go looks at the type, finds its method, and gives it the value.

## In depth

### `io.Writer`: the most useful interface of all

```go norun
type Writer interface {
	Write(p []byte) (n int, err error)
}
```

One method: "take these bytes". The result `n` says how many were really written. If it's fewer than `len(p)`, `err` must say why. Everything to which one can write has it: files, the screen, network connections, a text in memory, a program that compresses. `fmt.Fprintf` wants such a `Writer` as its first argument. So one function for the receipt is enough:

```go title="writer/main.go"
package main

import (
	"fmt"
	"io"
	"os"
	"strings"
)

func receipt(w io.Writer, table int, cents int) error {
	_, err := fmt.Fprintf(w, "Table %d: %d.%02d\n", table, cents/100, cents%100)
	return err
}

func main() {
	receipt(os.Stdout, 4, 800)

	f, err := os.Create("/tmp/receipt.txt")
	if err != nil {
		fmt.Println("error:", err)
		return
	}
	receipt(f, 5, 1080)
	f.Close()

	var b strings.Builder
	receipt(&b, 6, 420)
	fmt.Printf("%q\n", b.String())

	receipt(io.MultiWriter(os.Stdout, &b), 7, 100)
	fmt.Println(len(b.String()), "bytes in memory")
}
```

```text
Table 4: 8.00
"Table 6: 4.20\n"
Table 7: 1.00
28 bytes in memory
```

```bash
cat /tmp/receipt.txt
```

```text
Table 5: 10.80
```

The four functions of the story are gone. `receipt` works with a screen, a file, a text, and with two targets at once. `io.MultiWriter` takes several writers and **is** a writer itself. In this way, small parts can be plugged together like toy bricks. (Its counterpart is `io.TeeReader(r, w)`: a reader that also writes everything that is read through it to `w`.)

One `Fprintf` makes its text ready first and calls `Write` exactly **once**. So if several goroutines write lines, one call per line and a lock in `Write` keep each line in one piece. With two calls per line, somebody can get in between.

In a test, you use the `strings.Builder` and look at the text. No printer needed.

A check sum is a writer too. With `h := sha256.New()`, one walk through the data is enough to copy a file **and** to calculate its sum, even if it has 50 GB:

```go norun
h := sha256.New()                              // from crypto/sha256
size, err := io.Copy(io.MultiWriter(dst, h), src) // everything goes to both
if err != nil {
	return err
}
fmt.Printf("%d bytes, %x\n", size, h.Sum(nil)) // Sum(nil) gives the result, %x shows it as usual
```

### `io.Reader`: the other side

```go norun
type Reader interface {
	Read(p []byte) (n int, err error)
}
```

"Fill this slice with bytes, and tell me how many." When there is nothing more, it returns the error `io.EOF` ("end of file"). It is not a real error, only a message.

**The trap when you call `Read` yourself:** it may return bytes **and** an error in the same call, for example the last 40 bytes together with `io.EOF`. So first use `buf[:n]`, and only then look at the error. Otherwise the end of the file is missing, without any message. `io.Copy` and `bufio.Scanner` do it right.

**And when you write a `Write` yourself:** return `len(p), nil` if all went well, even if you have made something shorter or longer out of it. If the number is smaller, `io.Copy` stops with `short write`.

And the most important rule: **don't keep `p`.** It belongs to the caller, who fills the same slice with the next line as soon as your `Write` returns. `slog`, `log` and `bufio` all do that. Look what happens to somebody who collects them:

```go title="keeper/main.go"
package main

import (
	"bytes"
	"fmt"
)

type keeper struct{ lines [][]byte }

func (k *keeper) Write(p []byte) (int, error) {
	k.lines = append(k.lines, p) // wrong: keeps the caller's slice
	return len(p), nil
}

type copier struct{ lines [][]byte }

func (c *copier) Write(p []byte) (int, error) {
	c.lines = append(c.lines, bytes.Clone(p)) // right: a copy of its own
	return len(p), nil
}

func main() {
	var k keeper
	var c copier
	buf := make([]byte, 5) // one buffer, used again and again
	for _, s := range []string{"latte", "mocha"} {
		copy(buf, s)
		k.Write(buf)
		c.Write(buf)
	}
	fmt.Printf("%s\n%s\n", k.lines, c.lines)
}
```

```text
[mocha mocha]
[latte mocha]
```

The latte is gone. So whoever stores `p` or sends it to another goroutine takes `bytes.Clone(p)`.

(For a `Read` of your own: never return `0, nil`. "Nothing there, but no error" makes the caller ask again and again. `bufio` gives up after 100 times with `io.ErrNoProgress`.)

You rarely call `Read` yourself. You hand the reader to somebody who can work with it:

```go title="reader/main.go"
package main

import (
	"bufio"
	"bytes"
	"compress/gzip"
	"fmt"
	"io"
	"os"
	"strings"
)

func countLines(r io.Reader) (int, error) {
	n := 0
	sc := bufio.NewScanner(r)
	for sc.Scan() {
		n++
	}
	return n, sc.Err()
}

func main() {
	fmt.Println(countLines(strings.NewReader("one\ntwo\nthree\n")))

	f, err := os.Open("/etc/passwd")
	if err != nil {
		fmt.Println(err)
		return
	}
	defer f.Close()
	n, err := countLines(io.LimitReader(f, 100))
	fmt.Println(n > 0, err)

	var parcel bytes.Buffer // a piece of memory: a Writer and a Reader
	w := gzip.NewWriter(&parcel)
	fmt.Fprint(w, "packed\nand\nunpacked\nagain\n")
	w.Close() // writes the rest
	z, err := gzip.NewReader(&parcel)
	if err != nil {
		fmt.Println(err)
		return
	}
	fmt.Println(countLines(z))
}
```

```text
3 <nil>
true <nil>
4 <nil>
```

`countLines` works with a text, a file, the first 100 bytes of a file, and a packed stream. It was written once. For the packed stream, `parcel` is a `bytes.Buffer`: what you write into it, you can read out again.

If the reading should begin while the writing still goes on, there is `io.Pipe`. `pr, pw := io.Pipe()` connects two goroutines ([lesson 20](/programming/go/20-goroutines/)): what one writes to `pw`, the other reads from `pr`. Two rules for real use. If the writing side fails, call `pw.CloseWithError(err)`. A simple `Close` would look like a normal end, and half a file like a whole one. And if the reading side stops early, call `pr.Close()`, or the writer waits for ever.

(You will also meet `fmt.Scan(&a, &b)` in small examples. It reads **words** from the keyboard into the variables, not lines. It returns two values, how many it could read and an error: `if _, err := fmt.Scan(&a, &b); err != nil { ... }`. If `a` is an `int` and somebody types "three", you get an error, and `a` stays 0. `fmt.Scanln` stops at the end of the line and complains if there are too many words. What was not read stays in the input and surprises the next call. For everything serious, take the scanner.)

`bufio.Scanner` is the usual way to read line by line. You will write it often, always in this form:

| Part | What it does |
| --- | --- |
| `sc := bufio.NewScanner(r)` | makes a scanner that reads from `r` |
| `for sc.Scan() {` | goes to the next line and says `true`; at the end, or on an error, `false` |
| `sc.Text()` | the current line, without its line end |
| `sc.Err()` | after the loop: did it end because of an error? `nil` means that everything was read |

```boxes
title Bricks that are plugged together: each one is a Reader for the next one
row
seg network or file | Read | gray
seg gzip | unpacks | orange
seg io.LimitReader | stops after n bytes | purple
seg bufio.Scanner | cuts into lines | green
seg your code | | blue
```

The data flows through in small pieces. So a file with 50 gigabytes needs only some kilobytes of memory. The [pipe of the shell](/linux/01-shell/) works in the same way.

### Small interfaces, in the hands of the user

The bigger an interface, the fewer types fit. The most successful ones in Go have **one** method. Bigger ones are put together:

```go norun
type ReadWriter interface {
	Reader
	Writer
}
```

And there is a rule that surprises people from other languages: **the one who uses it defines the interface**, not the one who offers the type. The supplier's package offers a type `SupplierClient` with 20 methods. Your package needs only one of them:

```go title="consumer/main.go"
package main

import "fmt"

// In a real program, this type comes from another package.
type SupplierClient struct{}

func (SupplierClient) Login(user string) {}

func (SupplierClient) Order(what string, kg int) error {
	return fmt.Errorf("network not available")
}

func (SupplierClient) Invoices() []string { return nil }

// orderer is everything that restock needs.
type orderer interface {
	Order(what string, kg int) error
}

func restock(o orderer, stockKg int) error {
	if stockKg >= 10 {
		return nil
	}
	return o.Order("beans", 20-stockKg)
}

func main() {
	fmt.Println(restock(SupplierClient{}, 15))
	fmt.Println(restock(SupplierClient{}, 5))
}
```

```text
<nil>
network not available
```

`orderer` says honestly: "I need only this one ability." The Go people have a sentence for the two sides: **accept interfaces, return structs.** Take as a parameter what you need, and return the real type, so that the caller can use everything it has.

### A fake for tests

Now the 40 kilograms of beans disappear:

```go title="fake/main.go"
package main

import "fmt"

type orderer interface {
	Order(what string, kg int) error
}

func restock(o orderer, stockKg int) error {
	if stockKg >= 10 {
		return nil
	}
	return o.Order("beans", 20-stockKg)
}

type fakeSupplier struct {
	calls []string
	err   error
}

func (f *fakeSupplier) Order(what string, kg int) error {
	f.calls = append(f.calls, fmt.Sprintf("%s:%d", what, kg))
	return f.err
}

func main() {
	f := &fakeSupplier{}
	fmt.Println(restock(f, 5), f.calls)

	f = &fakeSupplier{}
	fmt.Println(restock(f, 10), f.calls)

	f = &fakeSupplier{err: fmt.Errorf("no beans today")}
	fmt.Println(restock(f, 0), f.calls)
}
```

```text
<nil> [beans:15]
<nil> []
no beans today [beans:20]
```

The fake writes down what was ordered, and it can produce errors on command. How else would you test what happens when the supplier has no beans? The lesson [Testing](/programming/go/16-testing/) builds on this.

### What is inside? Type assertion

Sometimes you have an interface value and need to know what is in it:

```go title="assertion/main.go" fails
package main

import (
	"fmt"
	"io"
	"os"
	"strings"
)

func main() {
	var w io.Writer = os.Stdout

	f, ok := w.(*os.File)
	fmt.Println(ok, f.Name())

	_, ok = w.(*strings.Builder)
	fmt.Println(ok)

	b := w.(*strings.Builder)
	fmt.Println(b)
}
```

```text title="Example run"
true /dev/stdout
false
panic: interface conversion: io.Writer is *os.File, not *strings.Builder

goroutine 1 [running]:
main.main()
	/home/mira/code/assertion/main.go:19 +0xd0
exit status 2
```

`w.(*os.File)` means: "I think there is an `*os.File` in it. Give it to me." With two results, `ok` tells you if you were right. If not, the first one is the zero value (`nil`, 0, `""`), and the program goes on. With only one result, a wrong guess is a **panic**. So always take the form with `ok`, unless a wrong type would be a bug in your own program.

You can also ask for another **interface**: `if s, ok := w.(io.StringWriter); ok`. This means: "can you do this too?" That is how `fmt` asks for your `String` method. And `io.Copy` asks whether one side can do the copying itself (`io.ReaderFrom`). A network connection can: then the kernel sends the file, and it never passes through your program. If you wrap the connection in a type of your own, this ability gets lost.

The web server does this too. It asks its connection "are you a `*tls.Conn`?". If you count bytes with a wrapper around the encrypted connection, the server no longer notices the encryption: `r.TLS` is `nil`, and HTTP/2 is gone. So the wrapper goes **inside**, around the TCP connection, and TLS on the outside.

The opposite trap: **an ability that you didn't want.** You embed a `*strings.Reader` in your own type and write a `Read` that counts the bytes. But the embedded one also has `WriteTo`, and `io.Copy` prefers that. It goes past your `Read`, and the counter stays 0:

```go title="goesaround/main.go"
package main

import (
	"fmt"
	"io"
	"strings"
)

type counting struct {
	*strings.Reader // lifts up ALL methods, WriteTo too
	n               int
}

func (c *counting) Read(p []byte) (int, error) {
	n, err := c.Reader.Read(p)
	c.n += n
	return n, err
}

type better struct {
	r io.Reader // a field with a name: nothing is lifted up
	n int
}

func (b *better) Read(p []byte) (int, error) {
	n, err := b.r.Read(p)
	b.n += n
	return n, err
}

func main() {
	c := &counting{Reader: strings.NewReader("two lattes")}
	io.Copy(io.Discard, c)
	b := &better{r: strings.NewReader("two lattes")}
	io.Copy(io.Discard, b)
	fmt.Println(c.n, b.n)
}
```

```text
0 10
```

So embed only if you really want everything of the other type.

### Several possibilities: type switch

```go title="typeswitch/main.go"
package main

import (
	"fmt"
	"time"
)

func describe(v any) string {
	switch x := v.(type) {
	case nil:
		return "nothing"
	case int, int64:
		return fmt.Sprintf("a whole number: %d", x)
	case string:
		return fmt.Sprintf("a text with %d bytes", len(x))
	case fmt.Stringer:
		return "something that can print itself: " + x.String()
	case error:
		return "an error: " + x.Error()
	default:
		return fmt.Sprintf("no idea, a %T", x)
	}
}

func main() {
	fmt.Println(describe(42))
	fmt.Println(describe("tea"))
	fmt.Println(describe(90 * time.Second))
	fmt.Println(describe(fmt.Errorf("cold")))
	fmt.Println(describe([]int{1}))
	fmt.Println(describe(nil))
}
```

```text
a whole number: 42
a text with 3 bytes
something that can print itself: 1m30s
an error: cold
no idea, a []int
nothing
```

`v.(type)` works only in a `switch`. In each case, `x` has the type of this case. With several types in one case, it keeps the type of the interface.

`fmt.Stringer` is the interface with `String() string`. And **`error` is an interface too**. Its one method is `Error() string`, so every type with this method is an error. ([Lesson 11](/programming/go/11-errors/) says more.)

### `any`: the socket for everything

`any` is an interface **without** methods. So every type fits. It is another name for `interface{}`, which you see in older code.

`Println(a ...any)` uses it, because it really takes everything. But the price is high: the compiler cannot help you any more. From an `any`, you must unpack the value with an assertion, and a mistake shows up only while running. Use it only if the type really cannot be known. For "the same function for several types", there are [generics](/programming/go/12-generics/).

**A `[]string` is not a `[]any`.** Each single text fits into an `any`, but the whole list doesn't: in memory, a list of `any` looks different, two addresses for each value. Go never converts a whole list secretly. You copy it:

```go title="anylist/main.go"
package main

import "fmt"

func main() {
	names := []string{"Tom", "Lena"}
	args := make([]any, len(names))
	for i, n := range names {
		args[i] = n
	}
	fmt.Printf("%s and %s\n", args...) // names... would not compile here
}
```

```text
Tom and Lena
```

### Pointer receivers and interfaces

```go title="ptriface/main.go" fails
package main

import "fmt"

type Counter struct{ n int }

func (c *Counter) Write(p []byte) (int, error) {
	c.n += len(p)
	return len(p), nil
}

func main() {
	var c Counter
	fmt.Fprint(c, "hello")
	fmt.Println(c.n)
}
```

```text
# command-line-arguments
ptriface/main.go:14:13: cannot use c (variable of struct type Counter) as io.Writer value in argument to fmt.Fprint: Counter does not implement io.Writer (method Write has pointer receiver)
```

`Write` belongs to `*Counter`, the pointer. A plain `Counter` does not have it. If you call `c.Write(...)` directly, Go helps and takes the address. But in an interface, there would be only a copy, and the counter would count in a copy. So Go refuses. The cure is one sign: `fmt.Fprint(&c, "hello")`.

By the way: this `Counter` is useful. It is a writer that counts bytes.

| Methods with | Fits as value `T` | Fits as pointer `*T` |
| --- | --- | --- |
| Value receiver | yes | yes |
| Pointer receiver | **no** | yes |

This is the reason for the rule "don't mix the receivers".

With [embedding](/programming/go/09-structs-and-methods/), it is the same: if you embed `*T`, all methods of `T` count for the outer type. If you embed `T`, those with a pointer receiver only count for the **pointer** to the outer type.

### The nil trap: an interface that is not quite nil

```guess
? A function returns an `error` that contains a `nil` pointer of your own error type. What is `err != nil`?
- false, there is no error
+ true
- A panic
! The box has two compartments, type and value. The value is `nil`, but the type is filled in. So the **box** is not empty. This trap has cost people whole days.
```

```go title="niltrap/main.go"
package main

import "fmt"

type StockError struct{ Item string }

func (e *StockError) Error() string { return "sold out: " + e.Item }

func check(n int) error {
	var e *StockError
	if n == 0 {
		e = &StockError{"cake"}
	}
	return e // wrong
}

func checkRight(n int) error {
	if n == 0 {
		return &StockError{"cake"}
	}
	return nil
}

func main() {
	err := check(5)
	fmt.Println(err != nil)
	fmt.Printf("type %T, is it a nil pointer? %v\n", err, err == (*StockError)(nil))

	fmt.Println(checkRight(5) != nil)
}
```

```text
true
type *main.StockError, is it a nil pointer? true
false
```

```boxes
title Two boxes: only one of them is empty
row return nil
seg type: none | | gray
seg value: none | the box == nil is true | gray
row return e, with e a nil pointer
seg type: *StockError | filled in! | red
seg value: nil | the box == nil is false | gray
```

Think of an envelope. `nil` means "no envelope". But here, you get an envelope with the label "StockError", and there is no letter in it. Still, an envelope has arrived.

**The rule:** in a function that returns an interface (above all `error`), write `return nil` literally. Never return a variable with a concrete pointer type.

(`(*StockError)(nil)` in the program is a `nil` with the type `*StockError`, a conversion like `float64(3)`.)

### Comparing, and a small price

Two interface values are equal if type **and** value are equal. If the value inside cannot be compared (a slice), `==` causes a panic while running.

A call through an interface costs about a nanosecond or two more than a direct call, and values often move to the heap (the second compartment has room for one address only, so a struct must be stored somewhere else). In a loop with a billion rounds, you notice it. Everywhere else, you don't.

### When you do not need an interface

- **There is only one implementation, and no fake.** Then take the struct. You can add an interface at any time later, without changing the type.
- **"Because it is cleaner."** The reader jumps to the definition and finds only a list of methods. Where is the real code? Each interface costs a jump.
- **An interface with 15 methods.** Nobody can write a fake for it. Cut it into the parts that are really used together.

The rule of the Go team: *don't design with interfaces, discover them.*

**A closed circle.** Sometimes you want that nobody else can fulfil your interface, for example with exactly three kinds of payment that a `switch` handles. Then give it a method with a small letter, such as `isPayment()`. A type in another package can't write such a method. (It's a strong hint, not a lock: if somebody embeds your interface or one of your types, the method is lifted up with it. So keep a `default` in the `switch`.)

### Does my type fit? Check it on purpose

```go norun
var _ io.Writer = (*Counter)(nil)
```

Read it from left to right: `_` says "I don't need the variable". `io.Writer` is the type that it must fit. `(*Counter)(nil)` turns `nil` into an empty pointer of the type `*Counter`, a conversion like `float64(3)`.

This line makes nothing. It only says to the compiler: "check that `*Counter` is an `io.Writer`". If somebody changes a method later, the build fails **here**, with a clear message, and not far away. You find such lines in Kubernetes hundreds of times.

## Worked example: one price rule for each day

Mira has ideas: 20 percent off for students, every tenth coffee free, half price after 17:00. And next week, there will be new ones.

**Step 1: what do all rules have in common?** They get the price of an order and say how much is taken off. That is one method. Discounts are **not added**: the guest gets the largest one. (`max` is built in, like `min`.)

**Step 2:**

```go title="rules/main.go"
package main

import "fmt"

type Order struct {
	Cents   int
	Cups    int
	Hour    int
	Student bool
}

type Discount interface {
	Off(o Order) int
}

type percentStudent int

func (p percentStudent) Off(o Order) int {
	if !o.Student {
		return 0
	}
	return o.Cents * int(p) / 100
}

type everyNth struct{ n, cupCents int }

func (e everyNth) Off(o Order) int { return o.Cups / e.n * e.cupCents }

// discountFunc turns a plain function into a Discount.
type discountFunc func(Order) int

func (f discountFunc) Off(o Order) int { return f(o) }

func best(o Order, rules ...Discount) int {
	off := 0
	for _, r := range rules {
		off = max(off, r.Off(o))
	}
	return off
}

func main() {
	rules := []Discount{
		percentStudent(20),
		everyNth{n: 10, cupCents: 350},
		discountFunc(func(o Order) int {
			if o.Hour >= 17 {
				return o.Cents / 2
			}
			return 0
		}),
	}

	fmt.Println(best(Order{Cents: 700, Cups: 2, Hour: 9}, rules...))
	fmt.Println(best(Order{Cents: 700, Cups: 2, Hour: 9, Student: true}, rules...))
	fmt.Println(best(Order{Cents: 4200, Cups: 12, Hour: 9}, rules...))
	fmt.Println(best(Order{Cents: 700, Cups: 2, Hour: 18, Student: true}, rules...))
}
```

```text
0
140
350
350
```

**Step 3: what is good about it?** `best` never changes again. A new rule is a new type or a new function in the list. And each rule can be tested alone.

**Step 4: the trick with `discountFunc`.** A function type can have methods. So a plain function fits into the socket without a struct. The standard library does the same with `http.HandlerFunc`, and you will use it in every web server.

## Demo lab: a writer of your own

You write a `Writer` that puts the time in front of each line, and plug it together with others. Time: 25 minutes.

1. Write the program:

   ```bash
   mkdir -p ~/code/stamp && cd ~/code/stamp
   cat > main.go <<'END'
   package main

   import (
   	"bytes"
   	"fmt"
   	"io"
   	"os"
   )

   // prefixWriter writes a prefix at the beginning of each line.
   type prefixWriter struct {
   	w      io.Writer
   	prefix func() string
   	inLine bool
   }

   func (p *prefixWriter) Write(data []byte) (int, error) {
   	for len(data) > 0 {
   		if !p.inLine {
   			if _, err := io.WriteString(p.w, p.prefix()); err != nil {
   				return 0, err
   			}
   		}
   	}
   	return 0, nil
   }

   func main() {
   	n := 0
   	p := &prefixWriter{w: os.Stdout, prefix: func() string { n++; return fmt.Sprintf("[%d] ", n) }}
   	fmt.Fprint(p, "first line\nsecond ")
   	fmt.Fprint(p, "line\n")
   	_ = bytes.IndexByte // only so that the import counts as used: remove it later
   }
   END
   ```

   **Do not run it yet.** It has an endless loop: nothing makes `data` shorter. This is your part.

2. Finish `Write`. In each round: find the end of the line with `bytes.IndexByte(data, '\n')`. Write everything up to and including it. Note in `inLine` if you stopped in the middle of a line. Cut the written part off. (In the solution, `total - len(data)` is what was done before an error came.) At the end, return the **original** length, because the rules of `io.Writer` want it.

3. Compare with this version:

   ```bash
   cat > main.go <<'END'
   package main

   import (
   	"bytes"
   	"fmt"
   	"io"
   	"os"
   )

   type prefixWriter struct {
   	w      io.Writer
   	prefix func() string
   	inLine bool
   }

   var _ io.Writer = (*prefixWriter)(nil)

   func (p *prefixWriter) Write(data []byte) (int, error) {
   	total := len(data)
   	for len(data) > 0 {
   		if !p.inLine {
   			if _, err := io.WriteString(p.w, p.prefix()); err != nil {
   				return total - len(data), err
   			}
   			p.inLine = true
   		}
   		end := len(data)
   		if i := bytes.IndexByte(data, '\n'); i >= 0 {
   			end = i + 1
   			p.inLine = false
   		}
   		n, err := p.w.Write(data[:end])
   		data = data[n:]
   		if err != nil {
   			return total - len(data), err
   		}
   	}
   	return total, nil
   }

   func main() {
   	n := 0
   	p := &prefixWriter{w: os.Stdout, prefix: func() string { n++; return fmt.Sprintf("[%d] ", n) }}
   	fmt.Fprint(p, "first line\nsecond ")
   	fmt.Fprint(p, "line\n")

   	if _, err := io.Copy(p, os.Stdin); err != nil {
   		fmt.Fprintln(os.Stderr, err)
   		os.Exit(1)
   	}
   }
   END
   go build -o stamp main.go
   printf 'from\nthe shell\n' | ./stamp
   ```

   ```text
   [1] first line
   [2] second line
   [3] from
   [4] the shell
   ```

   "second line" was written in two parts, and still it has only one number. That is what `inLine` is for.

4. `io.Copy(to, from)` moves everything from a reader to a writer. Now your program is a real filter. Try `ls / | ./stamp | head -4`.

## Exercises

**Recall**

1. When does a type fit to an interface?
2. What are the two parts of an interface value?
3. Which method does `io.Writer` have?

**Apply**

4. Write an interface `Shape` with `Area() float64`, and the types `Circle` and `Rect`. Write a function that returns the sum of all areas.
5. Write a `Writer` that turns all text into capital letters and passes it on.
6. Write `func double(v any) (any, error)`: a number is doubled, a text is written twice, everything else is an error.

**Troubleshoot**

7. `cannot use c (variable of struct type Counter) as io.Writer value in argument to fmt.Fprint: Counter does not implement io.Writer (method Write has pointer receiver)`. What do you do?
8. A program prints `error: <nil>`, although it checks `if err != nil`. Where do you look?
9. `panic: interface conversion: interface {} is string, not int`. What happened, and how do you prevent it?

**Design**

10. A function reads a configuration: `func Load(path string) (*Config, error)`. A test needs a file. What would be a better signature?
11. Your service sends mails with a big library. How do you make it testable without a mail server?
12. A colleague defines an interface for each struct, with the same methods. What do you say?

<details>
<summary>Solutions</summary>

1. If it has all methods of the interface, with exactly these signatures.
2. The type and the value.
3. `Write(p []byte) (n int, err error)`.
4. For example:

    ```go
    package main

    import (
    	"fmt"
    	"math"
    )

    type Shape interface{ Area() float64 }

    type Circle struct{ R float64 }
    type Rect struct{ W, H float64 }

    func (c Circle) Area() float64 { return math.Pi * c.R * c.R }
    func (r Rect) Area() float64   { return r.W * r.H }

    func total(shapes ...Shape) float64 {
    	sum := 0.0
    	for _, s := range shapes {
    		sum += s.Area()
    	}
    	return sum
    }

    func main() {
    	fmt.Printf("%.2f\n", total(Circle{1}, Rect{2, 3}))
    }
    ```

    ```text
    9.14
    ```

5. A struct with a field `w io.Writer`. In `Write(p)`: `if _, err := u.w.Write(bytes.ToUpper(p)); err != nil { return 0, err }`, then `return len(p), nil`. Return the length of the input, not of the output, because a letter can change its number of bytes.
6. A type switch: `case int: return x * 2, nil`, `case string: return x + x, nil`, `default: return nil, fmt.Errorf("cannot double a %T", v)`.
7. Hand over the address: `fmt.Fprint(&c, ...)`.
8. For a function that returns a variable of a concrete pointer type as `error`. The type is filled in, the value is `nil`. Return `nil` literally.
9. An assertion with one result, `v.(int)`, on a value that contains a text. Use `n, ok := v.(int)`, or a type switch.
10. `func Parse(r io.Reader) (*Config, error)`. A test uses `strings.NewReader`. A small `Load` opens the file and calls `Parse`.
11. Define a small interface in your own package, such as `type mailer interface { Send(to, subject, body string) error }`. A small type wraps the library, and a fake is used in tests.
12. If there is only one implementation and no fake, the interface only makes reading harder. Define interfaces where they are used, when a second implementation or a test needs them.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `bash ~/learn/labs/programming/go/10-interfaces/break.sh`. It makes `~/code/broken10`.

**What Lena reports:** "Mail is switched off for the market branch. The function checks for `nil` and should print a line. Instead, it crashes, although the check is there."

It should print `no notifier: the market branch is down` as the second line.

<details>
<summary>Solution</summary>

`newMail` returns a `*Mail`. For `false`, this is a `nil` pointer. At the call `alarm(newMail(false), ...)`, it is packed into the interface `Notifier`: type `*Mail`, value `nil`. So `n == nil` is false, `Notify` is called, and `m.to` follows a `nil` pointer.

The repair: `newMail` returns the interface type, and `nil` literally:

```go norun
func newMail(on bool) Notifier {
	if !on {
		return nil
	}
	return &Mail{to: "mira@example.com"}
}
```

Another way without any `nil`: a type `Silent struct{}` whose `Notify` only prints the line. Then `alarm` needs no check at all. This is called a **null object**.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? How does a type say that it fits to an interface?
- With the word `implements`
+ Not at all, having the methods is enough
- With a comment
! The compiler checks it at the place of use.

? Which interface do files, screens and network connections share for writing? Type its full name.
= io.Writer
! One method: `Write(p []byte) (n int, err error)`.

? `v, ok := x.(string)`. What is `ok` if `x` contains a number?
+ false
- true
- There is a panic
! With only one result, it would panic.

? What does `any` mean?
- Any number
+ An interface without methods, so every type fits
- A type that is chosen while compiling
! It is another name for `interface{}`.

? `Write` has the receiver `*Counter`. What fits as an `io.Writer`?
- `Counter`
+ `*Counter`
- Both
! Methods with a pointer receiver belong only to the pointer.

? A function returns `var e *MyErr` (which is nil) as `error`. What is `err == nil`?
- true
+ false
! The type is filled in, so the box is not empty.

? Who should define an interface, as a rule?
- The package that offers the type
+ The package that uses it
- The standard library
! The user knows which methods are really needed.

? Why are small interfaces better?
+ More types fit, and fakes are easy to write
- They are faster
- The compiler allows at most three methods
! The most useful ones have a single method.

? What does `io.EOF` mean?
- The file is broken
+ There is nothing more to read
- The disk is full
! It is a normal message at the end.

? What is a fake?
- A wrong error message
+ A simple type with the same methods, for tests
- An interface without methods
! It writes down the calls and can produce errors on command.
```

## Common mistakes

- **Returning a concrete `nil` pointer as an `error`.**
- **Assertions without `ok`** on data from outside.
- **Interfaces "in advance"**, for a future that never comes.
- **`any` as a parameter** because it is comfortable today.
- **Large interfaces.** If a fake needs 15 empty methods, something is wrong.
- **A pointer to an interface**, `*io.Writer`. You nearly never need it.

## In production

- **Kubernetes** talks to storage, networks and container runtimes through interfaces (CSI, CNI, CRI). The idea is the same as in this lesson, over process boundaries.
- **Terraform** has one interface for all providers. This is why thousands of them exist.
- **Observability:** a type that wraps an interface can count and measure each call and pass it on. No other code changes.
- **Closing:** many readers must be closed. `io.ReadCloser` is `Reader` plus `Close`. A forgotten `Close` on an HTTP answer is a classic leak. The rule: **whoever opens it, closes it.** A function that gets an `io.Reader` only reads, and never closes. If it takes or returns an `io.ReadCloser`, this says "the duty to close goes along".

## The same idea in other languages

- **[Python](/programming/python/16-type-hints/):** "if it walks like a duck": the method is only searched while running. `typing.Protocol` is close to a Go interface, and is checked by a tool.
- **[Rust](/programming/rust/18-trait-objects/):** a `trait` is an interface, but a type must say `impl Notifier for Mail`. There is no nil trap, because there is no nil.
- **Java:** `class Mail implements Notifier`. A foreign class can never be made to fit later.
- **Linux:** "everything is a file" is the same idea. `read` and `write` work on files, pipes and network connections.

## Oral questions

1. *What is an interface in Go, and what is special compared with Java?* Strong answer: set of methods, no `implements`, fits later too, small, defined by the user. ([The basics](#the-basics-first))
2. *Explain the nil interface trap.* Strong answer: type and value, typed nil, `return nil` literally. ([The nil trap](#the-nil-trap-an-interface-that-is-not-quite-nil))
3. *How do you test code that calls an external service?* Strong answer: small interface at the user's side, fake with recorded calls and errors. ([A fake](#a-fake-for-tests))
4. *What is so good about `io.Reader` and `io.Writer`?* Strong answer: one method, everything can be plugged together, streams with little memory, examples. ([Writer](#iowriter-the-most-useful-interface-of-all))
5. *When would you not use an interface?* Strong answer: one implementation, harder to read, add it later when it is needed. ([When not](#when-you-do-not-need-an-interface))

## Cheat sheet

| Task | Code |
| --- | --- |
| Define | `type Notifier interface { Notify(string) error }` |
| Use | `func alarm(n Notifier) { n.Notify("...") }` |
| Look inside | `m, ok := n.(Mail)` |
| Several types | `switch x := v.(type) { case int: }` |
| Everything fits | `any` |
| Check on purpose | `var _ io.Writer = (*T)(nil)` |
| Function as an interface | `type F func(int); func (f F) Do(n int) { f(n) }` |
| Copy a stream | `io.Copy(dst, src)` |
| Text as a reader, as a writer | `strings.NewReader(s)`, `&strings.Builder{}` |

## Primary sources

- [Language specification: interface types](https://go.dev/ref/spec#Interface_types)
- [Effective Go: interfaces](https://go.dev/doc/effective_go#interfaces)
- [Go FAQ: why is my nil error value not equal to nil?](https://go.dev/doc/faq#nil_error)
- [Package `io`](https://pkg.go.dev/io)

```next
One function writes to screens, files, mails, and to printers that do not exist yet. And no test orders real beans any more.
One interface you have used since lesson 4, without looking at it: `error`. It has only one method. In the night log stands: "error: not found". What was not found? Where? By whom? Somebody has thrown the story away.
/programming/go/11-errors/ | Errors
```
