---
title: Structs and methods
description: Your own types with fields and methods, value and pointer receivers, constructors, embedding, comparing and copying.
sidebar:
  label: Structs and methods
  order: 9
---

*Tested with Go 1.27.5 on Linux (x86-64). Time: about 90 minutes with the exercises.*

```story
The function in the web shop has grown: `printReceipt(table, names, prices, paid, waiter, discount, tip)`. Seven arguments. On Friday evening, you swap the last two.
A guest gets a discount of 150 percent and is very surprised. The compiler said nothing, because both are numbers.
Lena puts a real order on your desk. One sheet of paper, with everything on it that belongs together. "Why does your program not have this?" she asks.
```

```guess
? Go has no classes. How do people build large programs like Kubernetes with it?
- With an extra tool for classes
+ With structs, and functions that are attached to them
- They use only functions with many arguments
! A struct holds the data, methods work with it, and interfaces (next lesson) connect the parts. There is no inheritance, and very few people miss it.
```

## The basics first

A **struct** is a form with named fields. You design the form once and fill in as many copies as you like:

```go title="form/main.go"
package main

import "fmt"

type Order struct {
	Table int
	Drink string
	Cents int
	Paid  bool
}

func main() {
	o := Order{Table: 4, Drink: "latte", Cents: 420}
	fmt.Println(o.Drink, o.Cents)

	o.Paid = true
	fmt.Println(o)
	fmt.Printf("%+v\n", o)
}
```

```text
latte 420
{4 latte 420 true}
{Table:4 Drink:latte Cents:420 Paid:true}
```

```boxes
title One Order: four fields in one value
row
seg Table | int: 4 | blue
seg Drink | string: latte | green
seg Cents | int: 420 | orange
seg Paid | bool: true | purple
```

- `type Order struct { ... }` designs the form. It makes no order yet.
- `Order{Table: 4, ...}` fills one in. Fields that you leave out have their zero value. So `Paid` begins with `false`.
- The dot reads or changes a field.
- `%+v` prints the names of the fields too. It is the best way to look at a struct.

Now the second half. A **method** is a function that belongs to a type:

```go title="method/main.go"
package main

import "fmt"

type Order struct {
	Table int
	Cents int
	Paid  bool
}

func (o Order) Euros() string {
	return fmt.Sprintf("%d.%02d", o.Cents/100, o.Cents%100)
}

func (o *Order) Pay() {
	o.Paid = true
}

func main() {
	o := Order{Table: 4, Cents: 420}
	o.Pay()
	fmt.Println(o.Euros(), o.Paid)
}
```

```text
4.20 true
```

The part in front of the name is new: `(o Order)`. It is called the **receiver** and says to which type the method belongs. Inside, `o` is the order for which the method was called. You read `o.Pay()` like a sentence: "order, pay yourself".

```scene
title o.Pay() is a function call with one special argument
m person 0,0.6 "main" "has the order o"
o parcel 50,1.3 "o" "Paid: false"
p gear 100,0.6 "Pay" "(o *Order)"
step You write `o.Pay()`. Go looks at the type of `o` and finds the method `Pay`. | m>p "o.Pay()" blue | hi p
step The receiver has a star, so the method gets the **address** of your order. | o>p "&o" green | hi o
step The method sets `Paid` in your order, not in a copy. | p>o "Paid = true" orange | hi o
```

:::tip[First visit?]
Learn to make a struct, write methods, and the rule in [Value or pointer receiver?](#value-or-pointer-receiver). Embedding and memory layout can wait.
:::

## Why this matters

The error of the story has a name in real life. In 1999, NASA lost the Mars Climate Orbiter. One program delivered a number in one unit, another one expected a different unit. Both were "just numbers". The spacecraft came too close to the planet and was destroyed.

Types with names are the cheapest protection against this. `Order`, `Cents`, `Seconds`. They cost some lines, and the compiler checks them in each build, forever.

## Objectives

After this page you can:

- design structs, and make values with names of the fields
- write methods, and choose the receiver correctly
- write a constructor that allows only valid values
- explain copying and comparing of structs, and the danger of slices inside
- use embedding, and say why it is not inheritance
- hide fields, so that nobody can break your rules

## Prerequisites

- [Functions](/programming/go/04-functions/)
- [Pointers](/programming/go/08-pointers/)

## Mental model

```mermaid
classDiagram
  class Order {
    Table int
    Items []Item
    paid bool
    Add(item Item)
    Total() int
    Pay() error
  }
  class Item {
    Name string
    Cents int
  }
  Order --> Item : has many
```

A type is a promise in two parts: what it **knows** (fields), and what it **can do** (methods). Good types let you ask for a result (`o.Total()`), so that nobody needs to know how it is calculated.

## In depth

### Make a struct value

```go title="ways/main.go"
package main

import "fmt"

type Item struct {
	Name  string
	Cents int
}

func main() {
	a := Item{Name: "tea", Cents: 280}
	b := Item{"cake", 380}
	var c Item
	d := &Item{Name: "latte"}
	list := []Item{{"tea", 280}, {"cake", 380}}

	fmt.Printf("%+v %+v %+v %+v %d\n", a, b, c, *d, len(list))
}
```

```text
{Name:tea Cents:280} {Name:cake Cents:380} {Name: Cents:0} {Name:latte Cents:0} 2
```

Prefer the form with names (`a`). The form without names (`b`) breaks as soon as somebody adds a field or changes the order. If two fields with the same type swap places, it does not even break, it is silently wrong. In a list of small, stable things, the short form is fine.

In `list`, you may leave out the type name inside, because Go knows it already.

### Value or pointer receiver?

```guess
? A method with the receiver `(o Order)` sets `o.Paid = true`. What does the caller see?
- The order is paid
+ The order is not paid
- A compile error
! The receiver is an argument like any other: without the star, the method gets a copy. This is the most frequent mistake with methods, and it is silent.
```

```go title="receiver/main.go"
package main

import "fmt"

type Counter struct{ n int }

func (c Counter) BrokenAdd() { c.n++ }
func (c *Counter) Add()      { c.n++ }

func main() {
	var c Counter
	c.BrokenAdd()
	c.BrokenAdd()
	fmt.Println(c.n)
	c.Add()
	c.Add()
	fmt.Println(c.n)
}
```

```text
0
2
```

You did not have to write `(&c).Add()`. Go takes the address by itself, if the value has one.

**Which values have an address?** Variables, places in a slice, and fields of a variable. Which don't: a value that was just made, the result of a function, and a value in a map. So `Counter{}.Add()`, `newCounter().Add()` (if it returns no pointer) and `m["latte"].Add()` don't compile: `cannot call pointer method Add on Counter`. Put it into a variable first. For maps, a `map[string]*Counter` helps.

| Take a **pointer** receiver `(o *Order)` | Take a **value** receiver `(o Order)` |
| --- | --- |
| The method changes something | The type is small and never changes, like a date or a price |
| The type contains something that must not be copied (a mutex, a file) | The type is a map, a function or a small basic type |
| The struct is large | |
| **Another method of this type has one already** | |

The last line is important. **Don't mix.** If one method needs a pointer, give all of them one. The reason comes in the lesson about [interfaces](/programming/go/10-interfaces/#pointer-receivers-and-interfaces): otherwise the type fits into some places and not into others.

A short name for the receiver, one or two letters, is usual: `o` for `Order`. Not `this` or `self`. And if a field is private and you want to show it, the method is called `Name()`, not `GetName()`. (A field and a method can't have the same name.)

Take the same receiver name in **all** methods of a type. And as everywhere in Go, names have no underscore: `IsOpen`, not `Is_open`.


### A method without its brackets

`o.Total()` calls the method. What is `o.Total`, without the brackets? A **function**, in which `o` is already fixed. It is called a **method value**, and you can hand it on like every other function:

```go title="methodvalue/main.go"
package main

import "fmt"

type Till struct {
	Branch string
	Cents  int
}

func (t Till) Name() string { return t.Branch }
func (t *Till) Sum() int    { return t.Cents }

func main() {
	t := Till{"harbour", 100}
	name, sum := t.Name, t.Sum // no brackets: nothing is called yet
	t.Branch, t.Cents = "airport", 250
	fmt.Println(name(), sum())

	f := (*Till).Sum // and with the type in front, the receiver becomes a parameter
	fmt.Println(f(&t))
}
```

```text
harbour 250
250
```

`name` still says `harbour`, but `sum` knows the new amount. The receiver is taken **at the moment when you write `t.Name`**. With a value receiver, this is a copy of the whole struct. With a pointer receiver, it is only the address. The same happens with `defer t.Name()`.

You will need this soon: a web server gets its functions in this way, `mux.HandleFunc("/orders", s.orders)`. There, `s` is the struct with all that the function needs.

### Methods on any type of your own

Not only structs can have methods:

```go title="cents/main.go"
package main

import "fmt"

type Cents int

func (c Cents) String() string {
	return fmt.Sprintf("%d.%02d", int(c)/100, int(c)%100)
}

func main() {
	price := Cents(420)
	fmt.Println(price)
	fmt.Println(price * 3)
	fmt.Printf("%v %s %d\n", price, price, price)
}
```

```text
4.20
12.60
4.20 4.20 420
```

`String() string` is a special method. If a type has it, `fmt` uses it for printing. So the point is set in **one** place, for the whole program. This is what we wanted since lesson 2.

Note the `int(c)` inside. With `%d`, it would also work without, because `%d` never calls `String`. But with `%v` or `%s`, `Sprintf` would call `String` again, which would call `Sprintf` again, without end. So converting always is a safe habit.

If your output suddenly contains `%!v(PANIC=String method: ...)`, then your `String` method has crashed, for example because a pointer in one of the fields was `nil`. (If the value itself is a `nil` pointer, you only see `<nil>`.) `fmt` catches this, so the program goes on. The bug is in `String`, not in the `Printf`.

You can only add methods to types of your own package. You cannot give `int` a new method, but you can make your own type from it.

### A constructor: only valid values

Go has no special constructors. By convention, you write a function `New...`:

```go title="construct/main.go"
package main

import (
	"errors"
	"fmt"
)

type Table struct {
	number int
	seats  int
	guests int
}

func NewTable(number, seats int) (*Table, error) {
	if seats < 1 {
		return nil, fmt.Errorf("table %d: needs at least one seat, got %d", number, seats)
	}
	return &Table{number: number, seats: seats}, nil
}

func (t *Table) Seat(n int) error {
	if n < 1 {
		return errors.New("nobody to seat")
	}
	if t.guests+n > t.seats {
		return fmt.Errorf("table %d: %d guests, but only %d free seats", t.number, n, t.seats-t.guests)
	}
	t.guests += n
	return nil
}

func main() {
	t, err := NewTable(4, 6)
	if err != nil {
		fmt.Println("error:", err)
		return
	}
	fmt.Println(t.Seat(4))
	fmt.Println(t.Seat(3))

	_, err = NewTable(5, 0)
	fmt.Println(err)
}
```

```text
<nil>
table 4: 3 guests, but only 2 free seats
table 5: needs at least one seat, got 0
```

The fields begin with **small letters**, so code in other packages cannot reach them. They must use `NewTable` and `Seat`, and these check the rules. So a table with 7 guests on 6 seats is impossible, not only forbidden. The word for this is an **invariant**: something that is always true.

Even better: design types whose zero value works without a constructor. `var b strings.Builder` needs no `New`. If this is possible, do it.

**One type for each state.** With the same idea, you can make a wrong **order** impossible. Say a connection must be opened, then logged in, then it may send. Give each state its own type: `Dial()` returns a `*Conn`, which only has `Login`. `Login()` returns a `*Session`, and only this one has `Send`. Whoever wants to send without logging in finds no such method, and it doesn't compile. Only "it was closed already" can't be said this way in Go. `Send` must check that while running and return an error.

**Many optional settings.** A client has an address, that's a must. And then a timeout, a number of tries, a logger, all of them optional. Go has no default values for parameters. The simple solution is a struct with settings, as a second parameter: `Dial(addr, Options{Timeout: time.Second})`. In public libraries, you will also meet this pattern:

```go title="options/main.go"
package main

import (
	"errors"
	"fmt"
	"time"
)

type Client struct {
	addr    string
	timeout time.Duration
	tries   int
}

// An Option changes one setting.
type Option func(*Client) error

func WithTimeout(d time.Duration) Option {
	return func(c *Client) error {
		if d <= 0 {
			return errors.New("the timeout must be positive")
		}
		c.timeout = d
		return nil
	}
}

func WithTries(n int) Option {
	return func(c *Client) error { c.tries = n; return nil }
}

func NewClient(addr string, opts ...Option) (*Client, error) {
	c := &Client{addr: addr, timeout: 10 * time.Second, tries: 3} // the defaults
	for _, opt := range opts {
		if err := opt(c); err != nil {
			return nil, err
		}
	}
	return c, nil
}

func main() {
	c, err := NewClient("beans:80", WithTries(1), WithTimeout(2*time.Second))
	fmt.Printf("%+v %v\n", *c, err)
	_, err = NewClient("beans:80", WithTimeout(0))
	fmt.Println(err)
}
```

```text
{addr:beans:80 timeout:2000000000 tries:1} <nil>
the timeout must be positive
```

These are the **functional options**. `WithTries(1)` returns a small function which remembers the 1 and writes it into the client later. `NewClient` first sets the defaults and then calls all these functions. The advantages: the call reads well, a new option breaks nobody, and "not given" is different from "0". The price: more code, and you can't fill it from a settings file. So for your own services take a struct, and options for a library with many settings.

### Copying copies one level

```go title="copystruct/main.go"
package main

import (
	"fmt"
	"slices"
)

type Order struct {
	Table int
	Items []string
}

func (o Order) Clone() Order {
	o.Items = slices.Clone(o.Items)
	return o
}

func main() {
	a := Order{4, []string{"latte", "cake"}}

	b := a
	b.Table = 5
	b.Items[0] = "tea"
	fmt.Println(a, b)

	c := a.Clone()
	c.Items[0] = "water"
	fmt.Println(a, c)
}
```

```text
{4 [tea cake]} {5 [tea cake]}
{4 [tea cake]} {4 [water cake]}
```

`b := a` copies all fields. But the field `Items` is a slice, so a note, and the copy of a note leads to the same shelf. `Table` is independent, `Items` is shared. This half-and-half is called a **shallow copy**, and it is a rich source of strange bugs.

If you need real independence, write a `Clone` method. In `Clone`, `o` is already a copy because of the value receiver. So it is enough to replace the slice.

### Compare structs

Two structs are equal with `==` if all fields are equal:

```go title="equal/main.go"
package main

import (
	"fmt"
	"reflect"
)

type Item struct {
	Name  string
	Cents int
}

type Order struct {
	Items []Item
}

func main() {
	fmt.Println(Item{"tea", 280} == Item{"tea", 280})

	a := Order{[]Item{{"tea", 280}}}
	b := Order{[]Item{{"tea", 280}}}
	fmt.Println(reflect.DeepEqual(a, b))
}
```

```text
true
true
```

If a field is a slice or a map, `==` does not even compile: `invalid operation: a == b (struct containing []Item cannot be compared)`. `reflect.DeepEqual` goes into all levels, but it is slow. For tests it is fine. In normal code, write an `Equal` method.

One surprise with it: a `nil` slice and an empty one print the same, `[]`, but for `DeepEqual` they are **different**. `slices.Equal` treats them as the same.

Structs that can be compared can be **keys of a map**, as you saw in lesson 6.

### Embedding: put one type into another

If you write a type into a struct without a field name, its fields and methods are lifted up:

```go title="embed/main.go"
package main

import "fmt"

type Address struct {
	Street string
	City   string
}

func (a Address) Label() string { return a.Street + ", " + a.City }

type Branch struct {
	Address
	Name string
}

type Kiosk struct {
	Address
	Wheels int
}

func (k Kiosk) Label() string { return "somewhere near " + k.Address.Label() }

func main() {
	b := Branch{Address{"Pier 3", "Harbour City"}, "harbour"}
	fmt.Println(b.City, "-", b.Label())

	k := Kiosk{Address{"Main St", "Harbour City"}, 4}
	fmt.Println(k.Label())
}
```

```text
Harbour City - Pier 3, Harbour City
somewhere near Main St, Harbour City
```

- `b.City` is short for `b.Address.City`.
- `b.Label()` calls the method of `Address`.
- `Kiosk` has a method `Label` of its own. It hides the inner one, which you still reach through `k.Address.Label()`.
- If several have a `Name`, the one that lies **less deep** wins: `x.Name` of a directly embedded type beats one that is embedded two levels down. Only if two lie on the same level, the short form is ambiguous, and the compiler refuses it: `ambiguous selector`. Write `x.Address.Name`, or give the outer type its own `Name`.
- Since Go 1.27, you can also use the lifted fields when you create it: `Branch{City: "Reykjavik"}`. In older code, you see the long form, `Branch{Address: Address{City: ...}}`.

**This is not inheritance.** In some languages, a type can be a special kind of another one and takes over everything from it: "a branch **is** an address". That's inheritance, and such types are called **classes**. Go doesn't have it. A `Branch` is not an `Address`. You cannot hand it to a function that wants an `Address`. And the method `Address.Label` never knows that it sits inside of something. It is only a shorter way to write: "a branch **has** an address". People call it composition: you build large things from small ones.

One warning: with embedding, **all** public methods of the inner type become public on the outer one. If you embed a `sync.Mutex`, everybody can lock your struct from outside. Use a normal field with a name then.

### Tags: notes for other programs

```go title="tags/main.go"
package main

import (
	"encoding/json"
	"fmt"
)

type Item struct {
	Name  string `json:"name"`
	Cents int    `json:"price_cents"`
	Note  string `json:"note,omitempty"`
	stock int
}

func main() {
	data, err := json.Marshal(Item{Name: "tea", Cents: 280, stock: 5})
	fmt.Println(string(data), err)
}
```

```text
{"name":"tea","price_cents":280} <nil>
```

**JSON** is a text format made of names and values. Programs use it to exchange data. `json.Marshal` turns a value into this text. It gives it back as `[]byte`, so `string(data)` is needed for printing.

The text in backquotes behind a field is a **tag**. Go itself ignores it. The package `encoding/json` reads it and learns how the field is called in JSON. `omitempty` leaves the field out if it is empty.

**Two structs, one content.** Often the type that you store and the type that you send are nearly the same, only with other tags. If both have the same fields (same names, same types, same order), you can convert one into the other: `answer := OrderJSON(order)`. The tags don't matter for this. And if somebody later adds a field in one of them only, the program no longer compiles. That's good: you are forced to think about whether it should be sent.

`stock` is missing in the output. The JSON package is a different package, so it sees only fields with a **capital letter**. "Why is my JSON empty?" has this answer in nine of ten cases. More in [Files, JSON and YAML](/programming/go/28-files-and-json/).

### A struct without a name, and an empty one

For a one-time use, you need no `type`:

```go title="anon/main.go"
package main

import (
	"fmt"
	"unsafe"
)

func main() {
	tests := []struct {
		in   int
		want string
	}{
		{5, "0.05"},
		{420, "4.20"},
	}
	for _, t := range tests {
		got := fmt.Sprintf("%d.%02d", t.in/100, t.in%100)
		fmt.Println(got == t.want)
	}

	fmt.Println(unsafe.Sizeof(struct{}{}))
}
```

```text
true
true
0
```

You will write this pattern in nearly every test. `struct{}` is a struct without fields. It needs 0 bytes and is used where only "something is there" matters. And why two pairs of brackets in `struct{}{}`? `struct{}` is the type, and the second `{}` makes a value of it, as in `Item{}`.

### How a struct lies in memory

The fields lie one after the other. But the processor likes an 8-byte number to begin at an address that can be divided by 8. So Go leaves gaps:

```go title="layout/main.go"
package main

import (
	"fmt"
	"unsafe"
)

type Wide struct {
	paid  bool
	cents int64
	open  bool
}

type Tight struct {
	cents int64
	paid  bool
	open  bool
}

func main() {
	fmt.Println(unsafe.Sizeof(Wide{}), unsafe.Sizeof(Tight{}))
}
```

```text
24 16
```

```boxes
title The same three fields in two orders
row Wide: 24 bytes
seg paid | 1 | blue | 1
seg gap | 7 | gray | 3
seg cents | 8 | green | 4
seg open | 1 | blue | 1
seg gap | 7 | gray | 3
row Tight: 16 bytes
seg cents | 8 | green | 4
seg paid | 1 | blue | 1
seg open | 1 | blue | 1
seg gap | 6 | gray | 2
```

Large fields first saves memory. For a single struct, this does not matter. Order the fields so that people understand them. For ten million of them in memory, it saves 80 megabytes. (`unsafe.Sizeof` only asks for the size. It is harmless, in spite of its name.)

And the gap at the **end** of Wide? The whole struct is also rounded up to a multiple of 8. So in a slice, the next struct begins at a good address again.

### When a type has grown too large

A type `Shop` with 25 fields and 60 methods can't be tested any more, because you always need all of it. How do you take it apart without a big bang?

1. **Look which methods use the same fields.** `addPoints`, `pointsOf` and `redeem` only touch `points` and `rules`. They belong together: a new type `Loyalty` with these two fields.
2. **A method that uses no field** needs no receiver. Make it a normal function.
3. **Move one group at a time.** `Shop` gets a field `loyalty Loyalty`. The old method stays for now and only passes the call on: `func (s *Shop) AddPoints(n int) { s.loyalty.Add(n) }`. Nothing outside has to change.
4. Let the callers move over, then remove the old method.

After each step, all tests run. And the new small type can be tested with three lines.

## Worked example: a real order

**Step 1: what does an order know, and what can it do?** It knows its table and its items. It can add an item, tell the total, and be paid. A paid order must not change any more. An empty one cannot be paid.

**Step 2: write the type. The fields are private, because there are rules:**

```go title="shop/main.go"
package main

import (
	"errors"
	"fmt"
	"strings"
)

type Cents int

func (c Cents) String() string { return fmt.Sprintf("%d.%02d", int(c)/100, int(c)%100) }

type Item struct {
	Name  string
	Price Cents
}

type Order struct {
	table int
	items []Item
	paid  bool
}

func NewOrder(table int) *Order { return &Order{table: table} }

func (o *Order) Add(items ...Item) error {
	if o.paid {
		return errors.New("the order is paid already")
	}
	o.items = append(o.items, items...)
	return nil
}

func (o *Order) Total() Cents {
	var sum Cents
	for _, it := range o.items {
		sum += it.Price
	}
	return sum
}

func (o *Order) Pay() error {
	if len(o.items) == 0 {
		return errors.New("the order is empty")
	}
	o.paid = true
	return nil
}

func (o *Order) String() string {
	var b strings.Builder
	fmt.Fprintf(&b, "Table %d\n", o.table)
	for _, it := range o.items {
		fmt.Fprintf(&b, "  %-8s %6s\n", it.Name, it.Price)
	}
	fmt.Fprintf(&b, "  %-8s %6s", "Total", o.Total())
	return b.String()
}

func main() {
	o := NewOrder(4)
	fmt.Println(o.Pay())

	o.Add(Item{"latte", 420}, Item{"cake", 380})
	fmt.Println(o)

	fmt.Println(o.Pay())
	fmt.Println(o.Add(Item{"tea", 280}))
}
```

```text
the order is empty
Table 4
  latte      4.20
  cake       3.80
  Total      8.00
<nil>
the order is paid already
```

**Step 3: look at the decisions.**

- `Total` is calculated each time and not stored. A stored total can get out of step with the items. Store such a value only if measuring shows that you must.
- All methods have a pointer receiver, also `Total`, which changes nothing. One type, one kind.
- `Add` returns an error, and in `main`, I ignored it once. `go vet` does not complain, but tools such as `errcheck` do. In real code, check it.
- `String` on `*Order` works, because `o` is a pointer. With a plain `Order` value, `Println` would show the raw fields.

## Demo lab: a stock with rules

Time: 25 minutes. You write a type `Stock` for the storage room, step by step.

1. Start:

   ```bash
   mkdir -p ~/code/stock && cd ~/code/stock
   go mod init example.com/stock
   ```

2. Write `main.go`. Before you look at the methods here, try to write `Take` yourself. Its rules: unknown names and too large amounts are errors, and then nothing changes.

   ```go title="stock/main.go"
   package main

   import (
   	"fmt"
   	"maps"
   	"slices"
   )

   type Stock struct {
   	items map[string]int
   }

   func (s *Stock) Put(name string, n int) {
   	if s.items == nil {
   		s.items = map[string]int{}
   	}
   	s.items[name] += n
   }

   func (s *Stock) Take(name string, n int) error {
   	have, ok := s.items[name]
   	if !ok {
   		return fmt.Errorf("take %q: unknown item", name)
   	}
   	if have < n {
   		return fmt.Errorf("take %q: want %d, have %d", name, n, have)
   	}
   	s.items[name] = have - n
   	return nil
   }

   func (s *Stock) Low(limit int) []string {
   	var low []string
   	for _, name := range slices.Sorted(maps.Keys(s.items)) {
   		if s.items[name] < limit {
   			low = append(low, name)
   		}
   	}
   	return low
   }

   func main() {
   	var s Stock
   	s.Put("milk", 10)
   	s.Put("beans", 3)
   	s.Put("milk", 5)

   	fmt.Println(s.Take("milk", 12))
   	fmt.Println(s.Take("beans", 4))
   	fmt.Println(s.Take("mlik", 1))
   	fmt.Println("buy:", s.Low(5))
   	fmt.Printf("%+v\n", s)
   }
   ```

3. Run it:

   ```bash
   go vet . && go run .
   ```

   ```text
   <nil>
   take "beans": want 4, have 3
   take "mlik": unknown item
   buy: [beans milk]
   {items:map[beans:3 milk:3]}
   ```

4. Look at `Put`. It makes the map when it is first needed. So `var s Stock` works without a constructor. Remove these three lines and run it again: you get the well-known `assignment to entry in nil map`.

5. Change the receiver of `Put` into `(s Stock)` and run it. What happens to the map, and why? (The first `Put` makes a map in the **copy**. The real one stays `nil`.)

## Exercises

**Recall**

1. What does a field contain that you leave out in `Order{Table: 4}`?
2. What is a receiver?
3. Which fields does `encoding/json` see?

**Apply**

4. Write a type `Temperature` (a float) with a method `Fahrenheit() float64` and a `String` method that prints `21.5 °C`.
5. Write a type `Queue` for guests with `Join(name string)`, `Next() (string, bool)` and `Len() int`. The zero value must work.
6. Give the type `Order` of the worked example a method `Split(n int) (Cents, error)`: the price for each of n people, rounded up.

**Troubleshoot**

7. `func (c Counter) Add() { c.n++ }` counts nothing. Why, and what do you change?
8. A program hangs and then ends with `stack overflow`. The code: `func (c Cents) String() string { return fmt.Sprintf("%v", c) }`. Explain it.
9. Two orders are made with `b := a`. Later, a change of `b.Items[0]` appears in `a`. What is this called, and what helps?

**Design**

10. A struct has the fields `Items` and `Total`. What is the danger? What do you suggest?
11. Should `Employee` embed `Person`? And should a `Server` embed a `Logger`?
12. A function has the parameters `(host string, port int, timeout int, retries int, tls bool)`. How do you make it better?

<details>
<summary>Solutions</summary>

1. The zero value of its type.
2. The value or pointer for which the method is called. It stands in brackets in front of the method's name.
3. Only those with a capital letter at the beginning.
4. For example:

    ```go
    package main

    import "fmt"

    type Temperature float64

    func (t Temperature) Fahrenheit() float64 { return float64(t)*9/5 + 32 }
    func (t Temperature) String() string      { return fmt.Sprintf("%.1f °C", float64(t)) }

    func main() {
    	t := Temperature(21.5)
    	fmt.Println(t, t.Fahrenheit())
    }
    ```

    ```text
    21.5 °C 70.7
    ```

5. A struct with a slice. `Join` appends. `Next`: `if len(q.names) == 0 { return "", false }`, then `first := q.names[0]; q.names = q.names[1:]; return first, true`. All with a pointer receiver.
6. `if n < 1 { return 0, errors.New("...") }`, then `return (o.Total() + Cents(n) - 1) / Cents(n), nil`. Adding n-1 before the division rounds up.
7. The receiver is a copy. Use `(c *Counter)`.
8. `%v` calls `String` again, and so on without end. Convert first: `int(c)`.
9. A shallow copy: the slice inside is shared. Write a `Clone` method that also clones the slice.
10. `Total` can get out of step with `Items`. Calculate it with a method. If it must be stored, make both fields private and change them only together, in one method.
11. `Person`: a normal field or embedding are both possible. Ask whether each public method of `Person` makes sense for an employee. `Logger`: better a normal field. Otherwise `server.Println(...)` becomes a part of your public type.
12. A struct for the settings, `type Options struct { Timeout time.Duration; Retries int; TLS bool }`, and `func Dial(addr string, opt Options)`. The names stand at the call, new fields break nothing, and `time.Duration` has a unit.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `bash ~/learn/labs/programming/go/09-structs-and-methods/break.sh`. It makes `~/code/broken09`.

**What Lena reports:** "It crashes at once: `index out of range [0] with length 0`. But I did add two items! And when my colleague repaired the first part, the free latte of table 4 was also free at table 5."

It should print `4 380 true` and `5 1080 false`.

<details>
<summary>Solution</summary>

1. `Add` and `Pay` have a value receiver, so they change only copies. That's why `first.Items` is still empty, and `first.Items[0]` panics. Make them `(o *Order)`, and `Total` too.
2. `second := first` is a shallow copy. Both share the items, so `first.Items[0].Cents = 0` changes both. Clone the slice directly after the copy: `second.Items = slices.Clone(first.Items)`.

If you repaired only the first part, you see `4 380 true` and `5 660 false`: the second latte is free.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which verb in `Printf` shows a struct with the names of its fields? Type it.
= %+v
! `%v` shows only the values.

? `func (o Order) Pay() { o.Paid = true }`. What happens to the caller's order?
+ Nothing
- It is paid
- A panic
! The receiver is a copy. Write `(o *Order)`.

? What does the method `String() string` do for a type?
- It converts every field into text
+ `fmt` uses it for printing
- Nothing special
! So the format stands in one place.

? Why is `Item{Name: "tea", Cents: 280}` better than `Item{"tea", 280}`?
+ It stays correct if fields are added or moved
- It is faster
- The other form is forbidden
! And the reader sees what the 280 means.

? `b := a`, both are structs with a slice inside. What is shared?
- Nothing
- Everything
+ The values in the slice
! A shallow copy.

? Embedding `Address` in `Branch` means:
- A Branch is an Address
+ A Branch has an Address, with shorter access to it
- Address inherits from Branch
! It is composition, not inheritance.

? A field `price int` does not appear in the JSON. Why?
+ It begins with a small letter
- JSON has no numbers
- The tag is wrong
! Other packages see only names with a capital letter.

? When does `a == b` compile for two structs?
- Always
+ If all their fields can be compared
- Only for empty structs
! A slice or a map inside prevents it.

? One method of a type needs a pointer receiver. What about the others?
- Always value receivers
+ Give all of them a pointer receiver
- It does not matter
! Mixing leads to surprises with interfaces.

? What is a constructor in Go?
- A special keyword
+ A normal function, by convention called `New...`
- The function `init`
! It can check the values and return an error.
```

## Common mistakes

- **A value receiver on a method that changes something.**
- **Struct values without field names** for types of other packages. `go vet` warns about it.
- **Expecting a deep copy** from `b := a`.
- **All fields public "to be safe".** Then everybody can break the rules.
- **Copying a struct with a `sync.Mutex`.** `go vet` finds it: `passes lock by value`.
- **`String` that calls itself.**

## In production

- **Kubernetes** is built from embedded structs: each object embeds `metav1.TypeMeta` and `metav1.ObjectMeta`. That is why you can write `pod.Name` in place of `pod.ObjectMeta.Name`.
- **Secrets:** give a type for passwords a `String` method that returns `***`. This catches the most frequent accident, `Println(password)`. But **it is not enough alone.** A log in JSON form ignores `String` and asks for `MarshalText`:

```go title="secret/main.go"
package main

import (
	"fmt"
	"log/slog"
	"os"
)

type Half string // only String

func (Half) String() string { return "***" }

type Secret string // both

func (Secret) String() string               { return "***" }
func (Secret) MarshalText() ([]byte, error) { return []byte("***"), nil }

func main() {
	log := slog.New(slog.NewJSONHandler(os.Stdout, &slog.HandlerOptions{
		ReplaceAttr: func(_ []string, a slog.Attr) slog.Attr {
			if a.Key == slog.TimeKey {
				return slog.Attr{} // leave out the time
			}
			return a
		},
	}))
	fmt.Println(Half("latte123"), Secret("latte123"))
	log.Info("login", "half", Half("latte123"), "secret", Secret("latte123"))
	fmt.Printf("%#v\n", Secret("latte123"))
}
```

```text
*** ***
{"level":"INFO","msg":"login","half":"latte123","secret":"***"}
"latte123"
```

The first type looks safe on the screen, and stands readable in the log. (`%#v` ignores both methods. If you want to close this door too, add `GoString() string`. And in a printed struct, a private field shows its real text all the same. So never log whole settings.)

More for real use:

- **Settings:** a struct `Config` with a method `Validate() error`, called once at the start. Better to stop at once than at the first request.
- **New fields** in a struct that is stored or sent somewhere need a sensible zero value, because old data does not have them.

## The same idea in other languages

- **[Python](/programming/python/13-classes/):** a class with `__init__` and `self`. A `@dataclass` comes closest to a struct. There, everything is a reference, so methods can always change the object.
- **[Rust](/programming/rust/11-structs/):** `struct` and `impl`. The receiver shows what may happen: `&self` reads, `&mut self` changes, `self` uses it up.
- **Java:** classes with inheritance. Go left inheritance out on purpose. Small types that are put together are easier to change than a deep family tree.
- `String()` in Go is `__str__` in Python, `Display` in Rust, and `toString()` in Java.

## Oral questions

1. *Value or pointer receiver: how do you decide?* Strong answer: change, must not be copied, size, the same for all methods of a type. ([Receiver](#value-or-pointer-receiver))
2. *Go has no inheritance. What do you do?* Strong answer: embedding for composition, interfaces for shared behaviour, an example. ([Embedding](#embedding-put-one-type-into-another))
3. *How do you make sure that an object is always valid?* Strong answer: private fields, constructor with checks, methods that keep the rules, useful zero value. ([Constructor](#a-constructor-only-valid-values))
4. *What is a shallow copy? Where does it hurt?* Strong answer: slices, maps, pointers inside are shared, `Clone`. ([Copying](#copying-copies-one-level))
5. *Why can the order of fields change the size?* Strong answer: alignment and gaps, large first, matters only for many values. ([Memory](#how-a-struct-lies-in-memory))

## Cheat sheet

| Task | Code |
| --- | --- |
| Define | `type Item struct { Name string; Cents int }` |
| Make | `Item{Name: "tea"}`, `&Item{Name: "tea"}` |
| Method that reads | `func (i Item) Label() string { }` |
| Method that changes | `func (i *Item) Raise(n int) { }` |
| Constructor | `func NewItem(...) (*Item, error)` |
| Print nicely | `func (c Cents) String() string` |
| Embed | `type Branch struct { Address; Name string }` |
| JSON name | `` Name string `json:"name"` `` |
| Look at one | `fmt.Printf("%+v\n", x)` |

## Primary sources

- [Language specification: struct types](https://go.dev/ref/spec#Struct_types), [method declarations](https://go.dev/ref/spec#Method_declarations)
- [Effective Go: embedding](https://go.dev/doc/effective_go#embedding), [constructors](https://go.dev/doc/effective_go#composite_literals)
- [Go FAQ: methods on values or pointers?](https://go.dev/doc/faq#methods_on_values_or_pointers)

```next
An order is one thing now. It knows its price, protects its rules, and prints itself.
Mira wants the receipt on the screen. And on paper. And by mail. And later perhaps in the app. Do you write the method four times? In Kubernetes, one line of code works with forty kinds of storage that did not exist when the line was written.
/programming/go/10-interfaces/ | Interfaces
```
