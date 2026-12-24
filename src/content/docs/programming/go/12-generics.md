---
title: Generics
description: One function for many types, still checked by the compiler. Type parameters, constraints, generic types and methods, and when plain code is better.
sidebar:
  label: Generics
  order: 12
---

*Tested with Go 1.27.5 on Linux (x86-64). Time: about 90 minutes with the exercises.*

```story
You need the most expensive cake of the day. You write `maxPrice`. Lena needs the hottest hour of the coffee machine. You copy it, and call it `maxTemperature`. Tom needs the longest night backup. You copy it again.
On Friday, you find a mistake: for an empty list, the function crashes. You repair it. In one of them.
On Sunday, the other two crash. "It is the same function three times," says Mira. "Why isn't it **one** function?"
```

```guess
? One function `max` for `int`, `float64` and `string`. How could it work without giving up the checks of the compiler?
- Use `any` for everything, and hope
+ Leave a gap for the type, and let the compiler fill it in at each call
- It is impossible, one has to copy
! It works like a form: "Dear ____, your order for ____ is ready." The form is written once. Each time it is used, the gaps are filled in, and the result is a normal letter. In Go, such a gap is called a type parameter.
```

## The basics first

Three functions with the same lines (`/* ... */` is a comment too, and may stand inside a line):

```go norun
func maxInt(list []int) int             { /* ... */ }
func maxFloat(list []float64) float64   { /* ... */ }
func maxText(list []string) string      { /* ... */ }
```

And one form with a gap called `T`:

```go title="biggest/main.go"
package main

import (
	"cmp"
	"fmt"
)

func biggest[T cmp.Ordered](list []T) (T, bool) {
	var best T
	if len(list) == 0 {
		return best, false
	}
	best = list[0]
	for _, v := range list[1:] {
		if v > best {
			best = v
		}
	}
	return best, true
}

func main() {
	fmt.Println(biggest([]int{380, 420, 280}))
	fmt.Println(biggest([]float64{91.5, 93.2, 90.1}))
	fmt.Println(biggest([]string{"tea", "cake", "latte"}))
	fmt.Println(biggest([]int{}))
}
```

```text
420 true
93.2 true
tea true
0 false
```

New is only the part in square brackets, `[T cmp.Ordered]`. Read it as: "for any type `T` that can be ordered". After that, `T` is a type like every other one: `[]T` is a list of it, `var best T` is its zero value.

```boxes
title One form, filled in by the compiler
row You write
seg func biggest | the name | gray
seg [T cmp.Ordered] | the gap, and what may be in it | orange
seg (list []T) T | used like a normal type | blue
row biggest([]int{...})
seg T = int | the compiler sees it from the argument | green
row biggest([]string{...})
seg T = string | | green
```

- **`T`** is a **type parameter**: a gap for a type.
- **`cmp.Ordered`** is the **constraint**: which types are allowed. Here, all those that know `<` and `>`: numbers and texts.
- At the call, you don't write the type. The compiler sees it from the argument. This is called **type inference**.

:::tip[First visit?]
With `func name[T any](...)` and `func name[T cmp.Ordered](...)` you can read 90 percent of generic code. Read on until [When not to use them](#when-not-to-use-them). It is the most important part.
:::

## Why this matters

Before Go had generics (until 2022), there were two ways. One was copying, and you have seen in the story how it ends. The other was `any`: one function for everything, but each value had to be unpacked with an assertion, and a mistake showed up while running, in production.

Generics are the third way: **write once, and the compiler still checks every type.** You have already used them for a long time: `slices.Sort`, `maps.Keys`, `min`, `errors.AsType`.

## Objectives

After this page you can:

- write functions with type parameters
- choose the right constraint: `any`, `comparable`, `cmp.Ordered`, or your own
- build generic types such as a set or a cache
- write generic methods
- say when an interface or plain code is better

## Prerequisites

- [Slices](/programming/go/05-slices/) and [maps](/programming/go/06-maps/)
- [Interfaces](/programming/go/10-interfaces/)

## Mental model

```mermaid
flowchart LR
  F["func biggest[T cmp.Ordered]"] --> C{"Is the type allowed?"}
  I["call with []int"] --> C
  P["call with []Order"] --> C
  C -->|"int: yes"| OK["normal, checked code for int"]
  C -->|"Order has no less-than"| NO["error while compiling"]
```

An interface asks **while running**: "what can this value do?" A type parameter is filled in **while compiling**. When the program runs, all types are known.

## In depth

### The other way: `reflect`

Before you learn more about generics, you should know their rival. The package **`reflect`** looks at a value **while the program runs**: which type is it, which fields does it have? That's how `encoding/json` can write a struct that it has never seen:

```go title="mirror/main.go"
package main

import (
	"fmt"
	"reflect"
)

type Order struct {
	Item  string
	Cents int
}

func main() {
	v := reflect.ValueOf(Order{"latte", 420})
	t := v.Type()
	fmt.Println(t, "has", t.NumField(), "fields")
	for i := range t.NumField() {
		fmt.Println(t.Field(i).Name, "=", v.Field(i))
	}
}
```

```text
main.Order has 2 fields
Item = latte
Cents = 420
```

New fields come along by themselves. But it is slow, mistakes only show while running, and private fields can be seen, but not changed. So: generics if the compiler can know the types, `reflect` only for tools that must take everything.

### Which types are allowed? Constraints

The function may do only what **every** allowed type can do. With `any`, that is nearly nothing:

```go title="toofree/main.go" fails
package main

import "fmt"

func biggest[T any](a, b T) T {
	if a > b {
		return a
	}
	return b
}

func main() {
	fmt.Println(biggest(1, 2))
}
```

```text
# command-line-arguments
toofree/main.go:6:5: invalid operation: a > b (type parameter T cannot use operator >)
```

The compiler does not look at the call, `biggest(1, 2)`. It looks at the promise: "`T` can be anything". A map can't be compared with `>`. So it refuses.

| Constraint | Allowed | You may use |
| --- | --- | --- |
| `any` | everything | pass on, store, return |
| `comparable` | everything that knows `==` | `==`, `!=`, key of a map |
| `cmp.Ordered` | whole numbers, decimal numbers, texts | `<`, `>`, `==`, `+` |
| an interface with methods | types with these methods | call the methods |
| a list of types | these types | what all of them can do |

Choose the **weakest** one that is enough. `contains` needs only `==`, so `comparable`:

```go title="contains/main.go"
package main

import "fmt"

type Table struct {
	Branch string
	Number int
}

func contains[T comparable](list []T, want T) bool {
	for _, v := range list {
		if v == want {
			return true
		}
	}
	return false
}

func main() {
	fmt.Println(contains([]string{"tea", "cake"}, "cake"))

	reserved := []Table{{"harbour", 4}, {"market", 1}}
	fmt.Println(contains(reserved, Table{"harbour", 4}))
	fmt.Println(contains(reserved, Table{"harbour", 5}))
}
```

```text
true
true
false
```

### A constraint of your own, and the sign `~`

```go title="sum/main.go"
package main

import "fmt"

type Number interface {
	~int | ~int64 | ~float64
}

func sum[T Number](values ...T) T {
	var total T
	for _, v := range values {
		total += v
	}
	return total
}

type Cents int

func (c Cents) String() string { return fmt.Sprintf("%d.%02d", int(c)/100, int(c)%100) }

func main() {
	fmt.Println(sum(1, 2, 3))
	fmt.Println(sum(0.5, 0.25))
	fmt.Println(sum(Cents(420), Cents(380)))
}
```

```text
6
0.75
8.00
```

- `|` means "or".
- `~int` means: "`int`, **and all types that are built on `int`**", such as `Cents`. Without the wave, `Cents` would be refused.
- The result has the type `Cents`, not `int`. So `Println` finds its `String` method. Such a constraint is an interface, but it can only be used for type parameters, not for variables.

### Two gaps

```go title="convert/main.go"
package main

import (
	"fmt"
	"strings"
)

func convert[From, To any](list []From, f func(From) To) []To {
	out := make([]To, 0, len(list))
	for _, v := range list {
		out = append(out, f(v))
	}
	return out
}

func groupBy[K comparable, V any](list []V, key func(V) K) map[K][]V {
	out := map[K][]V{}
	for _, v := range list {
		k := key(v)
		out[k] = append(out[k], v)
	}
	return out
}

func main() {
	words := []string{"tea", "cake", "latte", "pie"}

	fmt.Println(convert(words, strings.ToUpper))
	fmt.Println(convert(words, func(s string) int { return len(s) }))
	fmt.Println(groupBy(words, func(s string) int { return len(s) }))
}
```

```text
[TEA CAKE LATTE PIE]
[3 4 5 3]
map[3:[tea pie] 4:[cake] 5:[latte]]
```

`groupBy` puts everything with the same key into one list. In daily work, it is worth gold: errors by server, orders by table, pods by node.

If the compiler cannot see a type from the arguments, write it down. In `func parse[T any](text string) (T, error)`, `T` appears only in the result. So the call is `parse[int]("42")`. You did the same with `errors.AsType[*StockError](err)`: the wanted type appears nowhere in the arguments.

### Generic types

A type can have gaps too. Go has no set, that is, a collection in which each thing occurs only once. Let's build one:

```go title="set/main.go"
package main

import (
	"cmp"
	"fmt"
	"maps"
	"slices"
)

type Set[T comparable] struct {
	m map[T]struct{}
}

func NewSet[T comparable](values ...T) *Set[T] {
	s := &Set[T]{m: map[T]struct{}{}}
	for _, v := range values {
		s.Add(v)
	}
	return s
}

func (s *Set[T]) Add(v T)      { s.m[v] = struct{}{} }
func (s *Set[T]) Has(v T) bool { _, ok := s.m[v]; return ok }
func (s *Set[T]) Len() int     { return len(s.m) }

// Missing returns everything that is in s but not in other.
func (s *Set[T]) Missing(other *Set[T]) *Set[T] {
	out := NewSet[T]()
	for v := range s.m {
		if !other.Has(v) {
			out.Add(v)
		}
	}
	return out
}

func Sorted[T cmp.Ordered](s *Set[T]) []T {
	return slices.Sorted(maps.Keys(s.m))
}

func main() {
	planned := NewSet("station", "harbour", "market", "airport")
	running := NewSet("station", "market")
	fmt.Println(running.Has("harbour"), planned.Len())
	fmt.Println(Sorted(planned.Missing(running)))
}
```

```text
false 4
[airport harbour]
```

The brackets, read slowly: `map[T]struct{}` is the type, a map without real values. The last `{}` makes it empty. And `struct{}{}` is the empty value that we store. You could take `bool`, as in lesson 6. This form only says more clearly that there is no value.

- `Set[T comparable]`: a `Set[string]` and a `Set[int]` are two different types. You can't mix them up.
- `%T` prints the filled gaps too: `main.Set[string]`, or for two types `main.Pair[string,int]`.
- In the methods, you repeat the gap: `(s *Set[T])`.
- `NewSet[T]()` needs the type, because there is no argument from which it could be seen.
- `Sorted` is a function and not a method. It wants `cmp.Ordered`, which is more than the type promises. A method cannot ask for more than its type does.

"What is planned but not running?" This is the question that Terraform and Kubernetes ask the whole day.

### Generic methods

Since Go 1.27, a method can have **its own** gaps in addition:

```go title="gmethod/main.go"
package main

import (
	"fmt"
	"strconv"
)

type List[T any] struct{ items []T }

func (l List[T]) Map[U any](f func(T) U) List[U] {
	out := List[U]{items: make([]U, 0, len(l.items))}
	for _, v := range l.items {
		out.items = append(out.items, f(v))
	}
	return out
}

func (l List[T]) Keep(f func(T) bool) List[T] {
	var out List[T]
	for _, v := range l.items {
		if f(v) {
			out.items = append(out.items, v)
		}
	}
	return out
}

func main() {
	prices := List[int]{[]int{380, 420, 1280}}
	labels := prices.
		Keep(func(c int) bool { return c < 1000 }).
		Map(func(c int) string { return strconv.Itoa(c) + " cents" })
	fmt.Printf("%q\n", labels.items)
}
```

```text
["380 cents" "420 cents"]
```

`Map` turns a `List[int]` into a `List[string]`, so it needs a second type `U`. Before 1.27, this was possible only as a function. In older code you therefore find `Map(list, f)`.

One limit remains: methods in an **interface** cannot have type parameters. And a generic method does not count for fitting to an interface.

Sometimes you need: "`T` is any type, and the **pointer** to it has this method". You write it with two type parameters: `type decoder[T any] interface { *T; UnmarshalBinary([]byte) error }`, and then `func All[T any, PT decoder[T]](frames [][]byte) ([]T, error)`. Inside, you call `PT(&out[i]).UnmarshalBinary(f)`. Whoever calls it only writes `All[Ping](frames)`, the compiler finds the second one by itself.

### When not to use them

```cards
box | An interface | The types do something **different** under the same name. Mail and bell. You use `Notify`, and each one does it in its own way.
gear | A type parameter | The code is the **same** for all types. Set, cache, sort, max. Only the type changes.
file | Plain code | You need it for one type. Or it is three lines long. This is the most common case.
```

- **Write it for one type first.** When the second one appears, copy it. When the third one appears, make it generic. By then you know what they really share.
- **If you use `T` only to call a method**, take an interface: `func alarm[T Notifier](n T)` is only a more difficult way of writing `func alarm(n Notifier)`.
- **Look into `slices`, `maps` and `cmp` first.** What you want is often there.

### What does it cost?

The compiler makes one version of the code for each **shape** of the type. `int` and `Cents` have the same shape, and all pointers share one. Inside a shared version, a small table tells what belongs to the exact type. So calls of methods on `T` can be a little slower than in hand-written code, while calculating with numbers is as fast. That's why `slices.Sort` beats `slices.SortFunc`: with numbers, the comparison is a single `<`, with your own function it is a call each time.

The program gets a bit bigger, and compiling takes a bit longer. In practice, you notice neither.

## Worked example: a cache that forgets

The shop asks for the price of beans 200 times a minute. The supplier changes it once a day. We remember answers for some time. And tomorrow, we want the same for the weather.

**Step 1: what differs?** The type of the key (text) and of the value (price, weather). Everything else is the same. So: two gaps.

**Step 2: what must they be able to do?** The key goes into a map, so `comparable`. With the value we do nothing at all, so `any`.

```go title="cache/main.go"
package main

import (
	"errors"
	"fmt"
	"time"
)

type entry[V any] struct {
	value   V
	expires time.Time
}

// Cache remembers the results of load for the time ttl.
type Cache[K comparable, V any] struct {
	ttl  time.Duration
	load func(K) (V, error)
	now  func() time.Time
	m    map[K]entry[V]
}

func New[K comparable, V any](ttl time.Duration, load func(K) (V, error)) *Cache[K, V] {
	return &Cache[K, V]{ttl: ttl, load: load, now: time.Now, m: map[K]entry[V]{}}
}

func (c *Cache[K, V]) Get(key K) (V, error) {
	if e, ok := c.m[key]; ok && c.now().Before(e.expires) {
		return e.value, nil
	}
	v, err := c.load(key)
	if err != nil {
		var zero V
		return zero, fmt.Errorf("cache: load %v: %w", key, err)
	}
	c.m[key] = entry[V]{v, c.now().Add(c.ttl)}
	return v, nil
}

func main() {
	calls := 0
	prices := New(time.Hour, func(item string) (int, error) {
		calls++
		if item != "beans" {
			return 0, errors.New("unknown item")
		}
		return 1290, nil
	})

	clock := time.Date(2030, 1, 1, 8, 0, 0, 0, time.UTC)
	prices.now = func() time.Time { return clock }

	for range 3 {
		fmt.Println(prices.Get("beans"))
	}
	fmt.Println("calls:", calls)

	clock = clock.Add(2 * time.Hour)
	prices.Get("beans")
	fmt.Println("calls after two hours:", calls)

	_, err := prices.Get("unicorn")
	fmt.Println(err)
}
```

```text
1290 <nil>
1290 <nil>
1290 <nil>
calls: 1
calls after two hours: 2
cache: load unicorn: unknown item
```

The arguments of `time.Date` are year, month, day, hour, minute, second, nanosecond and time zone. A `time.Time` is a moment, a `time.Duration` a length: `t.Add(d)` gives a later moment, `a.Before(b)` compares two.

**Step 3: three things to steal.**

- `New(time.Hour, func(item string) (int, error) {...})`: nobody wrote `[string, int]`. The compiler read it from the function.
- `var zero V`: the way to say "nothing" if you do not know the type.
- `now` is a field with a function. So we can move the clock, and need not wait for two hours. You will do this in tests all the time.

**Step 4: what is missing?** Old entries are never deleted, so the memory grows with each new key. And if two goroutines use the cache at the same time, the map breaks. The second problem is repaired in [Shared memory](/programming/go/22-shared-memory/).

## Demo lab: compare the wish with the truth

You write a small library of generic functions, and use it for a real question: which packages does the server need, which are too much? Time: 20 minutes.

1. Start:

   ```bash
   mkdir -p ~/code/diff && cd ~/code/diff
   printf 'curl\ngit\nhtop\nnginx\n' > want.txt
   printf 'curl\ngit\nnginx\ntelnet\n' > have.txt
   ```

2. Write the program. Try `Diff` yourself first: it gets two slices and returns two: what is only in the first one, and what is only in the second one.

   ```bash
   cat > main.go <<'END'
   package main

   import (
   	"fmt"
   	"os"
   	"strings"
   )

   // Diff returns what is only in want and what is only in have.
   func Diff[T comparable](want, have []T) (add, remove []T) {
   	inWant := index(want)
   	inHave := index(have)
   	for _, v := range want {
   		if !inHave[v] {
   			add = append(add, v)
   		}
   	}
   	for _, v := range have {
   		if !inWant[v] {
   			remove = append(remove, v)
   		}
   	}
   	return add, remove
   }

   func index[T comparable](list []T) map[T]bool {
   	m := make(map[T]bool, len(list))
   	for _, v := range list {
   		m[v] = true
   	}
   	return m
   }

   func lines(name string) ([]string, error) {
   	data, err := os.ReadFile(name)
   	if err != nil {
   		return nil, err
   	}
   	return strings.Fields(string(data)), nil
   }

   func main() {
   	want, err := lines("want.txt")
   	if err != nil {
   		fmt.Fprintln(os.Stderr, "diff:", err)
   		os.Exit(1)
   	}
   	have, err := lines("have.txt")
   	if err != nil {
   		fmt.Fprintln(os.Stderr, "diff:", err)
   		os.Exit(1)
   	}
   	add, remove := Diff(want, have)
   	fmt.Println("install:", add)
   	fmt.Println("remove: ", remove)

   	open, shut := Diff([]int{80, 443}, []int{22, 80})
   	fmt.Println("ports to open:", open, "ports to close:", shut)
   }
   END
   go run main.go
   ```

   ```text
   install: [htop]
   remove:  [telnet]
   ports to open: [443] ports to close: [22]
   ```

3. `Diff` was written for packages and works for ports. Now change `comparable` into `any` and run it again. Read the error: which line needs `comparable`, and why?

## Exercises

**Recall**

1. What is a type parameter, and what is a constraint?
2. What does the wave in `~int` mean?
3. When must you write the type at the call, such as `f[int](x)`?

**Apply**

4. Write `func keys[K comparable, V any](m map[K]V) []K`.
5. Write `func filter[T any](list []T, keep func(T) bool) []T`, and use it for prices under 400.
6. Write a type `Stack[T any]` with `Push` and `Pop() (T, bool)`.

**Troubleshoot**

7. `invalid operation: a > b (type parameter T cannot use operator >: ...)`. What is the reason, and what is the cure?
8. `Cents does not satisfy int | float64 (possibly missing ~ for int in int | float64)`. What do you change?
9. `in call to parse, cannot infer T`. What does the compiler need?

**Design**

10. A colleague writes `func save[T Saver](x T) error { return x.Save() }`. What do you suggest?
11. You need the average of prices, once, in one program. Generic or not?
12. Would you use a `Set[T]` with a struct as key? What must be true for the struct?

<details>
<summary>Solutions</summary>

1. A gap for a type that is filled in while compiling, and the rule which types are allowed.
2. `int` and all types that are built on it, such as `type Cents int`.
3. If it does not appear in the arguments, for example if it is only the type of the result.
4. `out := make([]K, 0, len(m))`, `for k := range m { out = append(out, k) }`, `return out`. The library has `slices.Collect(maps.Keys(m))`.
5. `var out []T`, `for _, v := range list { if keep(v) { out = append(out, v) } }`, `return out`. The call is `filter(prices, func(c int) bool { return c < 400 })`.
6. For example:

    ```go
    package main

    import "fmt"

    type Stack[T any] struct{ items []T }

    func (s *Stack[T]) Push(v T) { s.items = append(s.items, v) }

    func (s *Stack[T]) Pop() (T, bool) {
    	var zero T
    	if len(s.items) == 0 {
    		return zero, false
    	}
    	last := len(s.items) - 1
    	v := s.items[last]
    	s.items[last] = zero
    	s.items = s.items[:last]
    	return v, true
    }

    func main() {
    	var s Stack[string]
    	s.Push("plate 1")
    	s.Push("plate 2")
    	fmt.Println(s.Pop())
    	fmt.Println(s.Pop())
    	fmt.Println(s.Pop())
    }
    ```

    ```text
    plate 2 true
    plate 1 true
     false
    ```

    `s.items[last] = zero` lets go of the value, so that the garbage collector can clean it up.

7. The constraint is too weak, for example `any`. Take `cmp.Ordered`.
8. The constraint: `~int | ~float64`.
9. The type at the call: `parse[int]("42")`.
10. `func save(x Saver) error`. The type parameter gives nothing here.
11. Not generic. A loop with four lines is enough.
12. Yes, if all its fields can be compared. A struct with a slice, a map or a function inside is refused by the compiler.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `bash ~/learn/labs/programming/go/12-generics/break.sh`. It makes `~/code/broken12`.

**What Lena reports:** "It does not even compile. My colleague wrote one function for all lists. The cheapest thing on the menu costs 280 cents, but an earlier version of it said `0`."

It should print `cheapest 280`, `coldest -4`, and `nothing: false`.

<details>
<summary>Solution</summary>

1. The constraint of `smallest` is `any`, and `<` is not allowed for it. Use `cmp.Ordered`, and import `cmp`.
2. `Cents` is refused by the constraint of `sum`: write `~int`.
3. Then it says `cheapest 0` and `coldest -4`, because `best` begins with the zero value and no price is smaller than 0. Begin with the first element, `best := list[0]`, after the check for an empty list.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What is `T` in `func f[T any](x T)`?
- A variable
+ A type parameter
- A package
! It stands for a type that is filled in at the call.

? When is `T` filled in?
+ While compiling
- When the program starts
- At each call, while running
! So the compiler can check everything.

? Which constraint do you need for a key of a map? Type it.
= comparable
! Keys are compared with `==`.

? Which constraint allows `<`? Type it with its package.
= cmp.Ordered
! Numbers and texts belong to it.

? `type Cents int`. Which constraint allows it?
- `int`
+ `~int`
- `int | string`
! The wave means "and everything built on it".

? How do you return "nothing" of an unknown type `T`?
- `return nil`
+ `var zero T; return zero`
- `return 0`
! `nil` and `0` do not fit every type.

? What is a `Set[string]` compared with a `Set[int]`?
+ Two different types
- The same type
- An interface
! You can't mix them up.

? The function only calls `x.Save()`. What is best?
- A type parameter
+ A normal interface as a parameter
- `any` with an assertion
! The type parameter would give nothing.

? What can a method do since Go 1.27?
+ Have type parameters of its own
- Be part of an interface with type parameters
- Have several receivers
! In interfaces, it is still not allowed.

? You need the function for only one type. What do you write?
+ Plain code
- A generic function, for later
- A function with `any`
! Generalize when the third case appears.
```

## Common mistakes

- **Generic from the beginning.** First write it for one type.
- **`any` as the constraint, and then an assertion inside.** Then you have both disadvantages.
- **`return nil` for a `T`.** Use `var zero T`.
- **The forgotten wave**, so that own types are refused.
- **Building again what is in `slices` and `maps`.**
- **Too many gaps.** A function with four type parameters is read by nobody.

## In production

- **The Kubernetes libraries** use generics for lists, caches and queues. `workqueue.TypedRateLimitingInterface[reconcile.Request]` is a queue for tasks of one type. You will meet it in [Controllers](/programming/go/48-controllers/).
- **Atomic values:** `atomic.Pointer[Config]` holds a configuration that can be exchanged while the program is running.
- **In libraries**, a public generic function is a promise. A constraint can be made weaker later, but not stronger.

## The same idea in other languages

- **[Python](/programming/python/16-type-hints/):** `def biggest[T](items: list[T]) -> T` exists, but it is only a hint for tools. While running, everything is allowed.
- **[Rust](/programming/rust/17-traits/):** `fn biggest<T: PartialOrd>(list: &[T])` is very close. Constraints are traits, and there is one version of the code for each type.
- **Java:** `<T extends Comparable<T>>`. The types are removed while compiling, so `List<int>` is not possible.
- **C++:** templates check only when they are used. So the error messages can be pages long.

## Oral questions

1. *What do generics solve that `any` does not?* Strong answer: checked while compiling, no assertion, result has the right type. ([Why](#why-this-matters))
2. *Interface or type parameter?* Strong answer: different behaviour or same code for many types, `T` only for a method is a bad sign. ([When not](#when-not-to-use-them))
3. *What is a constraint? Name three.* Strong answer: allowed types and operations, `any`, `comparable`, `cmp.Ordered`, own with `~`. ([Constraints](#which-types-are-allowed-constraints))
4. *Why is `Sorted` for a set a function and not a method?* Strong answer: the type promises only `comparable`, a method cannot ask for more. ([Generic types](#generic-types))
5. *What do generics cost?* Strong answer: one version per shape, table for shared shapes, bigger program, rarely noticeable. ([What does it cost](#what-does-it-cost))

## Cheat sheet

| Task | Code |
| --- | --- |
| Function | `func f[T any](x T) T` |
| With order | `func biggest[T cmp.Ordered](list []T) T` |
| Two types | `func convert[A, B any](list []A, f func(A) B) []B` |
| Own constraint | `type Number interface { ~int \| ~float64 }` |
| Type | `type Set[T comparable] struct { m map[T]struct{} }` |
| Method | `func (s *Set[T]) Add(v T)` |
| Method with its own type | `func (l List[T]) Map[U any](f func(T) U) List[U]` |
| Zero value | `var zero T` |
| Name the type | `errors.AsType[*StockError](err)` |

## Primary sources

- [Go tutorial: getting started with generics](https://go.dev/doc/tutorial/generics)
- [Language specification: type parameters](https://go.dev/ref/spec#Type_parameter_declarations)
- [The Go blog: when to use generics](https://go.dev/blog/when-generics)
- [Package `cmp`](https://pkg.go.dev/cmp)

```next
One function for prices, temperatures and backups. One repair, and all three are healthy.
But your programs are still one single file each. The shop has 900 lines by now, and Lena wants to use your `Cache` in her own program. She copies it. You already know how that ends. How does code travel from one program to another?
/programming/go/13-packages-and-modules/ | Packages and modules
```
