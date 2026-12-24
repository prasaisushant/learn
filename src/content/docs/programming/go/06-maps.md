---
title: Maps
description: Find a value by its key, missing keys, counting and grouping, random order, the nil map, sets, and how a map works inside.
sidebar:
  label: Maps
  order: 6
---

*Tested with Go 1.27.5 on Linux (x86-64). Time: about 90 minutes with the exercises.*

```story
"What did order 7731 cost?" The guest on the phone waits. Your program walks through the list from the beginning, and with 412 orders, this is quick.
Then the web shop grows. 900,000 orders, and for each invoice the program searches the whole list again. The evening report starts at 22:00. At 7:00 in the morning, it is still running.
Lena looks at the cloakroom of the theatre next door. 600 coats, and nobody ever searches. "They have numbers," she says.
```

```guess
? A slice with a million values, and a map with a million values. You search one certain order. How many values does the map look at?
+ About one
- About half a million
- All of them
! A map calculates the right place from the key. It goes there directly, like the woman in the cloakroom who sees your number and walks to the hook.
```

## The basics first

A **map** connects a **key** with a **value**. In a phone book, the key is the name and the value is the number. In the cloakroom, the key is the number and the value is the coat.

```go title="prices/main.go"
package main

import "fmt"

func main() {
	prices := map[string]int{
		"espresso": 250,
		"latte":    420,
		"cake":     380,
	}

	fmt.Println(prices["latte"])

	prices["tea"] = 280
	prices["cake"] = 400
	delete(prices, "espresso")

	fmt.Println(len(prices), prices)
}
```

```text
420
3 map[cake:400 latte:420 tea:280]
```

```boxes
title map[string]int
row
seg map | a map | gray
seg [string] | type of the keys, in the square brackets | blue | 2
seg int | type of the values | green
```

- `prices["latte"]` looks up. It looks like the index of a slice, but the key is a text here.
- `prices["tea"] = 280` puts in a new pair. If the key exists already, the value is replaced. So **each key exists only once**.
- `delete` removes a pair. If the key is not there, nothing happens.
- The comma after the last line is required if the closing `}` stands on its own line.
- The same key twice in one list is refused by the compiler: `duplicate key "tea" in map literal`.

What if a key is not there?

```go title="missingkey/main.go"
package main

import "fmt"

func main() {
	prices := map[string]int{"latte": 420, "water": 0}

	fmt.Println(prices["cola"])

	price, ok := prices["cola"]
	fmt.Println(price, ok)

	price, ok = prices["water"]
	fmt.Println(price, ok)
}
```

```text
0
0 false
0 true
```

There is no error. You get the zero value, here 0. So "cola costs nothing" and "we have no cola" look the same. The second form with **two** results tells you the truth: `ok` is `true` if the key exists. This pair is called "comma ok", and you will meet it again in other places.

```scene
title Look up a key
q question 0,0.6 "prices[...]"
a yes 50,0 "is there" "420, true"
b no 50,1.2 "is not there" "0, false"
e terminal 100,0.6 "your code"
step You ask for `latte`. The key exists, so you get its value, and `ok` is `true`. | q>a "latte" green ; a>e "" green | hi a
step You ask for `cola`. The key does not exist. You get the zero value, and `ok` is `false`. | q>b "cola" red ; b>e "" red | hi b
step If you do not look at `ok`, you see only a 0. Is it a gift, or a typing mistake? | b>e "0 ?" orange | hi e
```

:::tip[First visit?]
Learn the lookup with `ok`, counting, and the loop over sorted keys. [How it works inside](#how-a-map-works-inside) is worth reading as soon as you like maps.
:::

## Why this matters

A tool compared two lists of servers: 20,000 from the inventory, 20,000 from the monitoring. For each server of the first list, it searched the whole second one. That makes up to 400 million comparisons of text. It took minutes, and people ran it only once a week.

With a map, it is one lookup for each server: 20,000. It takes some milliseconds, and people run it before each change. A map is the most frequent answer to "why is this so slow?"

## Objectives

After this page you can:

- make, fill, read and change maps
- tell a missing key from a zero value
- count and group things
- print a map in a fixed order
- use a map as a set
- explain the nil map, and why two goroutines must not write to one map
- say in simple words how a hash table works

## Prerequisites

- [Slices](/programming/go/05-slices/)

## Mental model

```mermaid
flowchart LR
  K["key: latte"] --> H["hash function<br/>makes a number"]
  H --> B["drawer 5 of 8"]
  B --> V["latte: 420"]
```

A map is a cupboard with drawers. A small calculation turns the key into the number of a drawer. The same key always leads to the same drawer. So it is not necessary to search, neither when you put something in nor when you take it out.

## In depth

### Make a map, and the nil trap

```go title="makemap/main.go" fails
package main

import "fmt"

func main() {
	a := map[string]int{}
	b := make(map[string]int)
	c := make(map[string]int, 1000)
	a["x"], b["x"], c["x"] = 1, 2, 3
	fmt.Println(a, b, c)

	var d map[string]int
	fmt.Println(d["x"], len(d), d == nil)
	d["x"] = 4
}
```

```text title="Example run"
map[x:1] map[x:2] map[x:3]
0 0 true
panic: assignment to entry in nil map

goroutine 1 [running]:
main.main()
	/home/mira/code/makemap/main.go:14 +0x1c7
exit status 2
```

- `a` and `b` are the same: an empty map. `make` with a number reserves space for about so many pairs.
- `d` was only declared. It is `nil`: there is no cupboard at all. You may **read** from it (nothing is found), but **writing causes a panic**: `assignment to entry in nil map`. `len`, `delete` and `range` work too, and do nothing.

This is different from slices, where `append` to a `nil` slice works. Remember: `var m map[...]...` is nearly always a mistake. Take `m := map[...]...{}`.

### Count things

This is the classic. The zero value makes it short:

```go title="count/main.go"
package main

import "fmt"

func main() {
	orders := []string{"latte", "tea", "latte", "cake", "latte", "tea"}

	counts := map[string]int{}
	for _, drink := range orders {
		counts[drink]++
	}
	fmt.Println(counts)
}
```

```text
map[cake:1 latte:3 tea:2]
```

At the first `latte`, the key is missing, so Go reads 0. `++` makes it 1 and stores it. No question "is it there already?" is needed.

### Group things

The value of a map can be a slice:

```go title="group/main.go"
package main

import "fmt"

func main() {
	guests := [][2]string{
		{"harbour", "Ana"}, {"market", "Ben"}, {"harbour", "Cleo"},
	}

	byBranch := map[string][]string{}
	for _, g := range guests {
		branch, name := g[0], g[1]
		byBranch[branch] = append(byBranch[branch], name)
	}
	fmt.Println(byBranch["harbour"])
	fmt.Println(byBranch)
}
```

```text
[Ana Cleo]
map[harbour:[Ana Cleo] market:[Ben]]
```

It works for a new branch too: the missing key gives a `nil` slice, and `append` to a `nil` slice makes a new one. The two zero values work together very nicely.

(`[2]string` is an array of two texts, a small pair. In lesson 9, you will use a struct for this.)

### The order is random. On purpose

```go title="order/main.go"
package main

import "fmt"

func main() {
	prices := map[string]int{"tea": 280, "latte": 420, "cake": 400, "water": 0, "cola": 300, "juice": 350}
	for range 3 {
		for name := range prices {
			fmt.Print(name, " ")
		}
		fmt.Println()
	}
}
```

```text title="Example run"
tea latte cake water cola juice 
tea latte cake water cola juice 
cake water cola juice tea latte
```

Three walks through the same map, and the order differs. (With `Println`, a map is printed sorted, but only there.) Go mixes the order on purpose. If it looked stable by chance, people would build on it, and years later a new version of Go would break their programs.

If you need an order, sort the keys:

```go title="sorted/main.go"
package main

import (
	"fmt"
	"maps"
	"slices"
)

func main() {
	prices := map[string]int{"tea": 280, "latte": 420, "cake": 400}

	for _, name := range slices.Sorted(maps.Keys(prices)) {
		fmt.Printf("%-6s %4d\n", name, prices[name])
	}
}
```

```text
cake    400
latte   420
tea     280
```

`maps.Keys` gives all keys, one after the other. `slices.Sorted` collects them in a new, sorted slice. Then you walk through this slice.

**This matters more than it seems.** A program that writes a configuration file from a map writes the lines in a new order each time. The file changes, although nothing has changed, and some tool restarts a service. Always sort before you write something down.

To sort by the **value** ("most sold first"), sort the keys with your own rule:

```go title="top/main.go"
package main

import (
	"cmp"
	"fmt"
	"maps"
	"slices"
)

func main() {
	counts := map[string]int{"latte": 3, "tea": 2, "cake": 1, "cola": 2}

	names := slices.Collect(maps.Keys(counts))
	slices.SortFunc(names, func(a, b string) int {
		return cmp.Or(cmp.Compare(counts[b], counts[a]), cmp.Compare(a, b))
	})
	for _, n := range names[:3] {
		fmt.Println(counts[n], n)
	}
}
```

```text
3 latte
2 cola
2 tea
```

`slices.Collect` puts all keys into a slice, as `slices.Sorted` does, but without sorting. We sort in our own way in the next line.

`counts[b]` before `counts[a]` turns the direction around: large numbers first. The second rule makes the result stable if two have the same number.

### What can be a key?

Everything that can be compared with `==`: numbers, texts, `bool`, pointers, channels, arrays, and structs of such parts. (Pointers and channels come later.) Slices, maps and functions cannot:

```go title="badkey/main.go" fails
package main

func main() {
	m := map[[]string]int{}
	_ = m
}
```

```text
# command-line-arguments
badkey/main.go:4:11: invalid map key type []string
```

There is a back door, and it is dangerous. With `map[any]string` ([`any`](/programming/go/10-interfaces/) takes every type), the compiler can't look inside. If a slice arrives as a key, the program crashes while running, even if you only look something up: `panic: runtime error: hash of unhashable type []string`. This happens with data from outside, for example from JSON. So make a text or a number out of it first.

If you need two things as a key, for example branch **and** day, use an array or a struct:

```go title="twokeys/main.go"
package main

import "fmt"

type cell struct {
	branch string
	day    int
}

func main() {
	sales := map[cell]int{}
	sales[cell{"harbour", 24}] = 910
	sales[cell{"market", 24}] = 1240
	fmt.Println(sales[cell{"harbour", 24}])
}
```

```text
910
```

A `struct` puts several values together in one. Lesson 9 is about it. People sometimes build a text as a key, such as `branch + "-" + day`. It works until a branch has a `-` in its name.

Floats are allowed as keys, but a bad idea. `0.1 + 0.2` and `0.3` would be two different keys.

### A map as a set

Sometimes you only want to know **whether** something is in a collection. This is a **set**:

```go title="set/main.go"
package main

import "fmt"

func main() {
	inventory := []string{"beans", "cafe2", "till1"}
	monitored := []string{"beans", "till1", "old-nas"}

	seen := map[string]bool{}
	for _, host := range monitored {
		seen[host] = true
	}
	for _, host := range inventory {
		if !seen[host] {
			fmt.Println("not monitored:", host)
		}
	}
}
```

```text
not monitored: cafe2
```

`map[string]bool` reads nicely: `if seen[host]`. A missing key is `false`, and this is exactly right. In other code, you see `map[string]struct{}`. `struct{}` is a value without content, so it says clearly: only the keys count. With text or `int` as keys, it saves practically no memory in today's Go. The questions then look like `if _, ok := seen[host]; ok`.

### Change a map while you walk through it

- Deleting during a loop is allowed and safe. A pair that is deleted before the loop has reached it will certainly not come any more.
- Adding is allowed too, but it is not defined whether the loop will still visit the new pair. Better collect the new ones in a slice, and add them afterwards.

```go title="cleanup/main.go"
package main

import (
	"fmt"
	"maps"
)

func main() {
	stock := map[string]int{"milk": 0, "beans": 12, "sugar": 0}
	for name, n := range stock {
		if n == 0 {
			delete(stock, name)
		}
	}
	fmt.Println(stock)

	maps.DeleteFunc(stock, func(name string, n int) bool { return n < 20 })
	fmt.Println(stock, len(stock))
}
```

```text
map[beans:12]
map[] 0
```

`clear(stock)` removes everything at once.

### Maps and functions, copies

Like a slice, a map variable is only a reference. A function that gets a map can change the **same** map:

```go title="mapfunc/main.go"
package main

import (
	"fmt"
	"maps"
)

func raise(prices map[string]int) {
	for name := range prices {
		prices[name] += 10
	}
	prices["new"] = 1
}

func main() {
	prices := map[string]int{"tea": 280}
	before := maps.Clone(prices)
	raise(prices)
	fmt.Println(prices)
	fmt.Println(before)
}
```

```text
map[new:1 tea:290]
map[tea:280]
```

Here, even new pairs are visible outside, other than with a slice. `maps.Clone` makes a real copy. It copies one level only: if the values are slices, both maps share them.

`maps.Equal(a, b)` compares two maps. `a == b` is only allowed with `nil`.

### You cannot change a part of a value

```go title="part/main.go" fails
package main

import "fmt"

type item struct {
	price int
	stock int
}

func main() {
	shop := map[string]item{"tea": {280, 5}}
	shop["tea"].stock = 4
	fmt.Println(shop)
}
```

```text
# command-line-arguments
part/main.go:12:2: cannot assign to struct field shop["tea"].stock in map
```

`item` is a value with two named parts, a **struct** (lesson 9 is about it). `{280, 5}` fills them in this order: `price` 280, `stock` 5. The dot takes one part: `shop["tea"].stock` is the stock of the tea.

The map gives you a **copy** of the value. Changing the copy would be useless, so the compiler forbids it. Take it out, change it, put it back:

```go title="part/main.go"
package main

import "fmt"

type item struct {
	price int
	stock int
}

func main() {
	shop := map[string]item{"tea": {280, 5}}
	tea := shop["tea"]
	tea.stock = 4
	shop["tea"] = tea
	fmt.Println(shop)
}
```

```text
map[tea:{280 4}]
```

The other way is a map of pointers, `map[string]*item`. You will know enough for it after lesson 8.

### How a map works inside

A map is a **hash table**. Three steps:

1. A **hash function** turns the key into a large number. The same key always gives the same number, and similar keys give completely different numbers.
2. From this number, Go calculates the group where the pair belongs. Think of a cupboard with many drawers, with eight compartments in each.
3. It looks only into this one drawer and compares the keys there.

```scene
title Where is latte?
k letter 0,0.6 "latte"
h gear 33,0.6 "Hash" "0x9e37..."
g folder 67,0.6 "Drawer 5" "8 places"
v box 100,0.6 "420"
step The hash function turns the text into a number. | k>h "" blue | hi h
step The number leads to one of the drawers. All others are not touched. | h>g "" orange | hi g
step In the drawer, Go compares some bits of the number first, eight places at once. Then it compares the key itself. | | hi g
step Found. It does not matter if the map has 100 pairs or 100 million. | g>v "" green | hi v
```

If the drawers get full, the map gets more of them and spreads the pairs again. That is why the place of a pair can change, why the order is not fixed, and why Go does not let you take the address of a value in a map.

Since Go 1.24, maps are built after a design called **Swiss table**. The "eight places at once" is its trick. You don't need to do anything for it.

**How much quicker is it?** Measure it:

```go title="race/main.go"
package main

import (
	"fmt"
	"slices"
	"time"
)

func main() {
	const n = 200_000
	list := make([]int, n)
	index := make(map[int]bool, n)
	for i := range n {
		list[i] = i
		index[i] = true
	}

	start := time.Now()
	for i := 0; i < n; i += 100 {
		slices.Contains(list, i)
	}
	slow := time.Since(start)

	start = time.Now()
	for i := 0; i < n; i += 100 {
		_ = index[i]
	}
	fast := time.Since(start)

	fmt.Println("2,000 searches in the list:", slow.Round(time.Millisecond))
	fmt.Println("2,000 searches in the map: ", fast.Round(time.Microsecond))
}
```

```text title="Example run"
2,000 searches in the list: 58ms
2,000 searches in the map:  217µs
```

The clock in this program: `time.Now()` is the current time, `time.Since(start)` the time that has passed since then, and `Round` cuts it to whole milliseconds or microseconds.

For **small** collections, up to a few dozen values, the list is often just as fast, because the values lie side by side in memory. Take a map when you search by a key, and a slice when the order matters.

| | Slice | Map |
| --- | --- | --- |
| Find by position | At once | Not possible |
| Find by key | Look at everything | At once |
| Order | As you put it in | None |
| The same thing twice | Possible | A key exists once |
| Memory | Little | More. Ten million `int` need 80 MB in a slice, and several times that as a map |

### Two at the same time: `fatal error`

A program can have several parts that run side by side. In Go, such a part is called a **goroutine**, and [lesson 20](/programming/go/20-goroutines/) is about it. If two goroutines use the same map at the same moment, and at least one of them writes, the program can end with `fatal error: concurrent map writes`. This is no normal panic. Nothing can catch it. Go checks this on purpose, because the map would be damaged otherwise.

So far, your programs do one thing at a time, so you are safe. In a web server, it is the most frequent beginner's mistake. The cure is a **mutex**, in the lesson [Shared memory](/programming/go/22-shared-memory/).

### A cache that forgets the oldest

A **cache** keeps results that were expensive to get. If it's a plain map, it grows until the memory is full. The usual answer: at most 1,000 entries, and if a new one comes, the one goes that was **not used for the longest time**. This is called **LRU**, *least recently used*.

Think of a pile of recipe cards. The one you have just used goes on top. If the pile is too high, take away the lowest. The map finds a card quickly, and the list knows the order. `container/list` from the standard library is such a list, in which a card can be moved to the front without touching the others:

```go title="lru/main.go"
package main

import (
	"container/list"
	"fmt"
)

type card struct{ key, value string }

type cache struct {
	limit int
	order *list.List               // front: just used. Back: the oldest
	cards map[string]*list.Element // key: where in the list?
}

func (c *cache) Get(key string) (string, bool) {
	e, ok := c.cards[key]
	if !ok {
		return "", false
	}
	c.order.MoveToFront(e)
	return e.Value.(card).value, true
}

func (c *cache) Put(key, value string) {
	if e, ok := c.cards[key]; ok {
		e.Value = card{key, value}
		c.order.MoveToFront(e)
		return
	}
	c.cards[key] = c.order.PushFront(card{key, value})
	if c.order.Len() > c.limit {
		oldest := c.order.Back()
		c.order.Remove(oldest)
		delete(c.cards, oldest.Value.(card).key)
	}
}

func main() {
	c := &cache{limit: 2, order: list.New(), cards: map[string]*list.Element{}}
	c.Put("latte", "420")
	c.Put("tea", "280")
	c.Get("latte") // used again: goes to the top
	c.Put("cake", "380")
	_, ok := c.Get("tea")
	fmt.Println("tea still there:", ok)
	v, ok := c.Get("latte")
	fmt.Println("latte:", v, ok)
}
```

```text
tea still there: false
latte: 420 true
```

Three signs in here come from the next lessons, so don't worry if you read them only half: `func (c *cache) Get` is a function that belongs to the type ([lesson 9](/programming/go/09-structs-and-methods/)), `*` is an [address](/programming/go/08-pointers/), and `e.Value.(card)` takes a value out of an [`any`](/programming/go/10-interfaces/). The idea is what counts:

- Why does the card contain the **key** too? Because when the lowest card goes, it must also go out of the map. And from the list, you only get the card.
- `PushFront` gives back the place (`*list.Element`). The map remembers it, so nobody has to search in the list.
- If several goroutines use it, it needs a [lock](/programming/go/22-shared-memory/), also for `Get`, because `Get` moves cards.

## Worked example: who uses the web shop?

You have lines of an access log: address, path, status. Mira asks: Which pages are popular? And who causes the errors?

**Step 1: what do we need?** Two counters. One with the path as the key, one with the address, only for errors. And a function that shows the largest ones, because we need it twice.

**Step 2:**

```go title="access/main.go"
package main

import (
	"cmp"
	"fmt"
	"maps"
	"slices"
	"strings"
)

const log = `10.0.5.1 /menu 200
10.0.5.2 /menu 200
203.0.113.9 /login 500
10.0.5.1 /cart 200
203.0.113.9 /login 500
broken line
203.0.113.9 /menu 200
10.0.5.7 /login 500`

// top returns the n keys with the largest counts, the largest first.
func top(counts map[string]int, n int) []string {
	keys := slices.Collect(maps.Keys(counts))
	slices.SortFunc(keys, func(a, b string) int {
		return cmp.Or(cmp.Compare(counts[b], counts[a]), cmp.Compare(a, b))
	})
	return keys[:min(n, len(keys))]
}

func main() {
	pages := map[string]int{}
	errors := map[string]int{}
	skipped := 0

	for _, line := range strings.Split(log, "\n") {
		fields := strings.Fields(line)
		if len(fields) != 3 {
			skipped++
			continue
		}
		addr, path, status := fields[0], fields[1], fields[2]
		pages[path]++
		if status >= "500" {
			errors[addr]++
		}
	}

	fmt.Println("Pages:")
	for _, p := range top(pages, 2) {
		fmt.Println(" ", pages[p], p)
	}
	fmt.Println("Errors:")
	for _, a := range top(errors, 2) {
		fmt.Println(" ", errors[a], a)
	}
	fmt.Println("Skipped lines:", skipped)
}
```

```text
Pages:
  3 /login
  3 /menu
Errors:
  2 203.0.113.9
  1 10.0.5.7
Skipped lines: 1
```

**Step 3: the new parts.**

- `strings.Split(log, "\n")` cuts the text into lines. `strings.Fields(line)` cuts a line at the spaces.
- `min(n, len(keys))` prevents a cut that is too long. If there is only one address with errors, `keys[:2]` would panic.
- The broken line is counted and **reported**. A program that silently ignores data makes people believe wrong numbers.
- `status >= "500"` compares two texts. This works here, because all codes have three digits. Texts are compared sign by sign from the left. So `"1000"` is smaller than `"500"`: translate into a number if the length can differ.

## Demo lab: what is monitored, and what is not?

You compare two lists, as in the introduction, but with 20,000 names. Time: 20 minutes.

1. Make the lists. The second one lacks some servers and has some that are unknown:

   ```bash
   mkdir -p ~/code/compare && cd ~/code/compare
   seq -f 'host%05.0f' 1 20000 | shuf --random-source=<(yes) > inventory.txt
   seq -f 'host%05.0f' 4 20002 | shuf --random-source=<(yes) > monitored.txt
   wc -l *.txt
   ```

   `seq` counts, and `-f` is the pattern for each number: five digits, filled with zeros. `shuf` mixes the lines. It takes its chance from the file behind `--random-source`. We give it a stream that is always the same, `<(yes)`, so the mix is the same for everybody.

   ```text
    20000 inventory.txt
    19999 monitored.txt
    39999 total
   ```

2. Write the program. `os.ReadFile` reads a whole file and gives you bytes, `string(data)` turns them into text:

   ```go title="compare/main.go"
   package main

   import (
   	"fmt"
   	"maps"
   	"os"
   	"slices"
   	"strings"
   )

   func load(name string) (map[string]bool, error) {
   	data, err := os.ReadFile(name)
   	if err != nil {
   		return nil, err
   	}
   	set := map[string]bool{}
   	for _, word := range strings.Fields(string(data)) {
   		set[word] = true
   	}
   	return set, nil
   }

   // missing returns the sorted names that are in a but not in b.
   func missing(a, b map[string]bool) []string {
   	var out []string
   	for name := range a {
   		if !b[name] {
   			out = append(out, name)
   		}
   	}
   	slices.Sort(out)
   	return out
   }

   func run() error {
   	inventory, err := load("inventory.txt")
   	if err != nil {
   		return err
   	}
   	monitored, err := load("monitored.txt")
   	if err != nil {
   		return err
   	}
   	fmt.Println("not monitored:", missing(inventory, monitored))
   	fmt.Println("unknown:      ", missing(monitored, inventory))
   	fmt.Println("same:", maps.Equal(inventory, monitored))
   	return nil
   }

   func main() {
   	if err := run(); err != nil {
   		fmt.Fprintln(os.Stderr, "compare:", err)
   		os.Exit(1)
   	}
   }
   ```

3. Run it, and check it with a tool of the shell. `comm` needs sorted files. `-23` shows only the lines of the first file:

   ```bash
   go run main.go
   comm -23 <(sort inventory.txt) <(sort monitored.txt)
   ```

   ```text
   not monitored: [host00001 host00002 host00003]
   unknown:       [host20001 host20002]
   same: false
   host00001
   host00002
   host00003
   ```

4. Remove the line `slices.Sort(out)` and run it several times. The order changes. Put it back.

5. Rename a file and run it again. You should see a clear message and the exit code 1, not a panic.

## Exercises

**Recall**

1. What do you get for a key that does not exist?
2. What is the difference between `m[k]` with one and with two results?
3. In which order does `range` walk through a map?

**Apply**

4. Count how often each letter occurs in `"espresso"`, and print them sorted by letter. (`for _, r := range text` gives you the letters, and `string(r)` makes a text of one.)
5. Write `func invert(m map[string]int) map[int][]string`: from "drink: price" to "price: all drinks with this price".
6. Write `func unique(words []string) []string` that removes duplicates and keeps the order of the first appearance.

**Troubleshoot**

7. `panic: assignment to entry in nil map`. What is the cause, and what is the repair?
8. A program writes a configuration from a map. Git shows a change after every run, although nothing was changed. Why?
9. A report shows 0 for a branch. The branch had sales. The code is `sales["Harbor"]`. What went wrong, and how could the program have noticed?

**Design**

10. Slice or map: the queue of guests, the price list, the tables with their numbers 1 to 20, the last 100 log lines?
11. A cache is a map that remembers answers. What happens after three weeks, if nothing is ever removed? Name two remedies.
12. You need the sales for each branch and each month. Which type for the key?

<details>
<summary>Solutions</summary>

1. The zero value of the value type, for example 0 or `""`.
2. The second result says whether the key exists.
3. In a random one, which changes from loop to loop.
4. For example:

    ```go
    package main

    import (
    	"fmt"
    	"maps"
    	"slices"
    )

    func main() {
    	counts := map[string]int{}
    	for _, r := range "espresso" {
    		counts[string(r)]++
    	}
    	for _, k := range slices.Sorted(maps.Keys(counts)) {
    		fmt.Print(k, counts[k], " ")
    	}
    	fmt.Println()
    }
    ```

    ```text
    e2 o1 p1 r1 s3
    ```

5. `out := map[int][]string{}`, then `for name, price := range m { out[price] = append(out[price], name) }`. Sort each slice afterwards, because the order is random.
6. Keep a set of the words that you have seen, and a slice for the result: `if !seen[w] { seen[w] = true; out = append(out, w) }`.
7. The map was declared with `var m map[...]...` but never made. Use `m := map[...]...{}` or `make`.
8. The order of a map is random. Sort the keys before writing.
9. The key is written differently (`harbour`). A missing key gives 0. With `v, ok := sales[name]`, the program could report "unknown branch".
10. Queue: slice. Price list: map. Tables: slice, because the number is the position (or a map if the numbers have gaps). Log lines: slice.
11. It grows until the memory is full. Limit the number and remove the oldest ones (such a cache is called LRU. It is built from a map and the list from the package `container/list`), or give each entry a time after which it is thrown away.
12. A struct, such as `type key struct { branch string; month time.Month }`.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `bash ~/learn/labs/programming/go/06-maps/break.sh`. It makes `~/code/broken06`.

**What Lena reports:** "The program counts the drinks. It crashes at once. My colleague had a version that ran, but it counted an 'esspresso' that we don't sell, added 0 for it, and didn't complain. And each time I run it, the lines are in another order."

It should print the sold drinks sorted by name, and at the end `unknown: [esspresso]`.

<details>
<summary>Solution</summary>

1. `var counts map[string]int` is a `nil` map. Use `counts := map[string]int{}`.
2. The lookup `prices[drink]` ignores whether the drink exists. Use `_, ok := prices[drink]`, and collect the unknown ones: `if !ok { unknown = append(unknown, drink); continue }`.
3. `range counts` has a random order. Walk through `slices.Sorted(maps.Keys(counts))`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does `m["x"]` give for a `map[string]int` if "x" is missing?
- An error
- `nil`
+ 0
! The zero value of the value type.

? How do you find out if the key `k` exists?
- `if m[k] != nil`
+ `_, ok := m[k]`
- `m.has(k)`
! `ok` is true if it exists.

? Which built-in function removes a key? Type its name.
= delete
~ delete(m, k)
! `delete(m, k)`. A missing key is no problem.

? In which order does `for k := range m` visit the keys?
- Sorted
- As they were put in
+ Random
! Sort the keys if the order matters.

? `var m map[string]int`, then `m["a"] = 1`. What happens?
- It works
+ A panic
- The compiler refuses
! The map is `nil`. Reading would work, writing does not.

? Which type can NOT be a key?
- `string`
- `[2]int`
+ `[]int`
! Slices cannot be compared with `==`.

? A function gets a map and adds a key. Does the caller see it?
+ Yes
- No, it has a copy
! A map variable is a reference to the same table.

? You search 10,000 names in a list of 10,000 names. What makes it much faster?
- A larger slice
+ Put one list into a map first
- `for i := range` in place of `for _, x := range`
! Then each search is one lookup.

? What does `counts[word]++` do for a new word?
- It panics
- Nothing
+ It sets the value to 1
! Read 0, add 1, store.

? Two goroutines write to one map at the same time. What can happen?
- Go waits automatically
+ The whole program ends with a fatal error
- The last one always wins, without danger
! Maps are not made for this. Use a mutex.
```

## Common mistakes

- **`var m map[string]int` and then writing.** Make it with `{}`.
- **Trusting a zero.** Is it "zero" or "missing"? Use `ok`.
- **Expecting an order**, because it looked sorted in a small test.
- **Building keys by joining texts** that may contain the separator.
- **A cache without a limit.**
- **Keys that differ only in capital letters or spaces.** Clean them before you store them: `strings.ToLower(strings.TrimSpace(k))`.

## In production

- **Memory:** a map does not give its memory back when you delete pairs. After a peak with ten million entries, make a new map and copy what is left.
- **Metrics:** in Prometheus, each combination of labels is an entry in a map. A label with the user number makes millions of entries. This is called high cardinality, and it is a frequent reason for a full memory.
- **Stable output:** `encoding/json` sorts the keys of a map, so JSON files stay stable. Your own `range` loops do not.
- **Attacks:** if attackers know the hash function, they can choose keys that all land in one drawer. Go uses a random start value for each map, so this does not work.

## The same idea in other languages

- **[Python](/programming/python/07-dictionaries-and-sets/):** a `dict` keeps the order in which you put things in. A missing key raises a `KeyError`, and `d.get(k, 0)` gives a default. So Python is loud where Go is silent.
- **Rust:** `HashMap::get` returns `Some(value)` or `None`. You cannot forget the question whether it exists. The order is random too. For a sorted one, there is `BTreeMap`.
- **Bash:** `declare -A m` makes one, with texts only.

## Oral questions

1. *How does a map find a value so quickly?* Strong answer: hash of the key, one group, comparison, independent of the size, grows by spreading again. ([Inside](#how-a-map-works-inside))
2. *Why is the order random, and what follows from it?* Strong answer: on purpose, nobody should rely on it, sort for output and files. ([The order](#the-order-is-random-on-purpose))
3. *Zero or missing: how do you tell?* Strong answer: comma ok, an example with damage. ([The basics](#the-basics-first))
4. *When is a slice better than a map?* Strong answer: order, position, few values, memory. ([Inside](#how-a-map-works-inside))
5. *What can go wrong with a map in a server?* Strong answer: concurrent writes end the process, unlimited growth, high cardinality. ([Two at the same time](#two-at-the-same-time-fatal-error))

## Cheat sheet

| Task | Code |
| --- | --- |
| Empty, with values | `m := map[string]int{}`, `map[string]int{"a": 1}` |
| Set, read, remove | `m[k] = v`, `v := m[k]`, `delete(m, k)` |
| Does it exist? | `v, ok := m[k]` |
| Count, group | `m[k]++`, `m[k] = append(m[k], v)` |
| Walk | `for k, v := range m { }` |
| Sorted keys | `slices.Sorted(maps.Keys(m))` |
| Set | `seen := map[string]bool{}` |
| Copy, compare, empty | `maps.Clone(m)`, `maps.Equal(a, b)`, `clear(m)` |

## Primary sources

- [The Go blog: Go maps in action](https://go.dev/blog/maps)
- [The Go blog: Faster Go maps with Swiss Tables](https://go.dev/blog/swisstable)
- [Package `maps`](https://pkg.go.dev/maps)
- [Language specification: map types](https://go.dev/ref/spec#Map_types)

```next
You go directly to the right hook, and the report is ready before the kettle boils.
A guest from Reykjavík orders at the web shop. Her name is Þórdís. On the paper cup, it says "ÃžÃ³rdÃ­s". She takes a picture. Your program has counted, stored and sorted her name, but it has never understood what a letter is.
/programming/go/07-strings/ | Strings, bytes and runes
```
