---
title: Iterators
description: Lazy chains, the important adapters, collect in all forms, your own iterators, and why a chain is as quick as a loop.
sidebar:
  label: Iterators
  order: 20
---

*Tested with Rust 1.100.1 (edition 2024). Time: about 75 minutes with the lab.*

```story
On Saturday, there are 80 guests in the queue. Ben collects all 80 orders first, then he sorts out all with milk, then he calculates all prices. The first guest waits for half an hour.
Zoë does it differently. She takes **one** order, looks at it, makes it, hands it over. Then the next.
"It is the same work", says Ben. "Yes", says Zoë. "But with me, nobody has to store 80 orders. And if the milk is empty after number three, I haven't asked the other 77 for nothing."
```

```guess
? `(1..).map(|n| n * n).filter(|n| n % 7 == 0).take(3)`: the numbers begin at 1 and never end. What happens?
- The program runs for ever
- The memory becomes full
+ Nothing at all, until somebody asks for a result. Then it calculates just as much as necessary
! The chain is only a plan. Each step hands over one element at a time, and only if the step behind it asks. After three hits, nobody asks any more.
```

## The basics first

### One question: next?

```bash
cargo new iterators -q
cd iterators
```

An **iterator** is a thing that can answer exactly one question: "the next one, please?"

```rust
fn main() {
    let drinks = ["Latte", "Tea"];
    let mut belt = drinks.iter();
    println!("{:?}", belt.next());
    println!("{:?}", belt.next());
    println!("{:?}", belt.next());
}
```

```text
Some("Latte")
Some("Tea")
None
```

`Some(...)` as long as something comes, `None` at the end. That is all. A `for` loop is just a convenient way of writing this:

```rust norun
for drink in drinks { ... }

// means:
let mut belt = drinks.into_iter();
while let Some(drink) = belt.next() { ... }
```

### A chain of stations

On the way, elements can be changed, sorted out, or added up:

```rust
fn main() {
    let orders = [("Latte", 420), ("Tea", 280), ("Mocha", 450), ("Water", 0)];

    let expensive: Vec<&str> = orders
        .iter()
        .filter(|(_, cents)| *cents > 300)
        .map(|(name, _)| *name)
        .collect();
    println!("{expensive:?}");

    let total: u32 = orders.iter().map(|(_, cents)| cents).sum();
    println!("{total}");
}
```

```text
["Latte", "Mocha"]
1150
```

Read it from top to bottom, like a recipe:

1. `.iter()`: the belt starts, element by element.
2. `.filter(...)`: only those for which the closure says `true` may pass.
3. `.map(...)`: make something else out of each one.
4. `.collect()`: catch everything at the end, here in a `Vec`.

```scene
title A chain works on one element at a time
s box 0,1 "orders" "Latte, Tea, Mocha"
f router 36,1 "filter" "> 300?"
m gear 68,1 "map" "only the name"
c file 100,1 "collect" "Vec"
s -- f
f -- m
m -- c
step `collect` wants something. So it asks `map`, `map` asks `filter`, and `filter` asks the list: "next?" | c>m "next?" blue ; m>f "next?" blue ; f>s "next?" blue | hi c
step Latte comes. 420 is more than 300, so it may pass, and it becomes the name. | s>f "Latte 420" green ; f>m "Latte 420" green ; m>c "Latte" green | hi f
step "Next?" Tea comes, 280. `filter` sorts it out, and immediately asks for the next one. | s>f "Tea 280" red | hi f
step Mocha comes through. There was never a list of the filtered elements. | s>f "Mocha 450" green ; f>m "" green ; m>c "Mocha" green | hi c
```

:::tip[First visit?]
`iter`, `map`, `filter`, `sum`, `collect`: with these five, you write most chains, and the lab. The table of adapters is a collection of tools for looking up. "Your own iterator" is worth the time later.
:::

## Why this matters

A log file of 200 gigabytes, a machine with 4 gigabytes of memory. Whoever loads the file first cannot even begin. With an iterator over the lines, the program needs a few kilobytes, no matter how large the file is. The project of the next stage does exactly this.

And there is a second reason. In a loop with an index, you can be wrong in four places: start, end, step, and the access. In a chain, there is no index at all. A study of the most dangerous software weaknesses lists "writing outside of the limits" in the first places year after year. What has no index cannot go outside.

## Objectives

After this page you can:

- explain what `next` does, and what "lazy" means
- choose between `iter`, `iter_mut` and `into_iter`
- use the most important adapters and consumers
- collect into lists, maps, texts and `Result`
- write an iterator for your own type
- give back and accept iterators in functions
- say why a chain is as quick as a loop, and see it in a measurement

## Prerequisites

- [Closures](/programming/rust/19-closures/)
- [Collections](/programming/rust/16-collections/)
- [Traits and generics](/programming/rust/17-traits/)

## Mental model

```mermaid
flowchart LR
  subgraph Q[Source]
    A["list.iter()<br/>0..100<br/>text.lines()"]
  end
  subgraph AD["Adapters: lazy, only a plan"]
    B[filter] --> C[map] --> D[take]
  end
  subgraph CO["Consumer: starts the belt"]
    E["collect, sum, for,<br/>count, find, max"]
  end
  A --> B
  D --> E
  E -. "next?" .-> D
```

A **conveyor belt that is pulled from the end**. The stations stand there and do nothing. Only if the last one pulls does the belt move by one piece.

## In depth

### Lazy: nothing happens by itself

```rust warns
fn main() {
    [1, 2, 3].iter().map(|n| println!("working on {n}"));
    println!("done");
}
```

```text
warning: `Iterator::map` call that discard the iterator's values
 --> src/main.rs:2:22
  |
2 |     [1, 2, 3].iter().map(|n| println!("working on {n}"));
  |                      ^^^^------------------------------^
  |                      |   |
  |                      |   this function returns `()`, which is likely not what you wanted
  |                      |   called `Iterator::map` with callable that returns `()`
  |                      after this call to map, the resulting iterator is `impl Iterator<Item = ()>`, which means the only information carried by the iterator is the number of items
  |
  = note: `Iterator::map`, like many of the methods on `Iterator`, gets executed lazily, meaning that its effects won't be visible until it is iterated
  = note: `#[warn(map_unit_fn)]` (part of `#[warn(unused)]`) on by default
help: you might have meant to use `Iterator::for_each`
  |
2 -     [1, 2, 3].iter().map(|n| println!("working on {n}"));
2 +     [1, 2, 3].iter().for_each(|n| println!("working on {n}"));
  |

warning: unused `Map` that must be used
 --> src/main.rs:2:5
  |
2 |     [1, 2, 3].iter().map(|n| println!("working on {n}"));
  |     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  |
  = note: iterators are lazy and do nothing unless consumed
  = note: `#[warn(unused_must_use)]` (part of `#[warn(unused)]`) on by default
help: use `let _ = ...` to ignore the resulting value
  |
2 |     let _ = [1, 2, 3].iter().map(|n| println!("working on {n}"));
  |     +++++++

done
```

No line with "working on". The plan was made and thrown away, and the compiler even warns about it: *iterators are lazy and do nothing unless consumed*. If you only want the effect, take a `for` loop.

When does what happen? The order often surprises:

```rust
fn main() {
    let first = [5, 12, 20, 31]
        .iter()
        .inspect(|n| println!("look at {n}"))
        .map(|n| n * 10)
        .inspect(|n| println!("  made {n}"))
        .find(|n| *n > 100);
    println!("{first:?}");
}
```

```text
look at 5
  made 50
look at 12
  made 120
Some(120)
```

Not first all "look", then all "made", but one element after another through the whole chain. And 20 and 31 were never touched, because `find` was satisfied with 120. `inspect` lets you look into the belt without changing anything. It is ideal for searching errors.

### iter, iter_mut, into_iter

The three ways of borrowing again:

```rust
fn main() {
    let mut names = vec![String::from("Ada"), String::from("Ben")];

    for name in names.iter() {
        print!("{} ", name.len());
    }
    for name in names.iter_mut() {
        name.push('!');
    }
    println!("{names:?}");
    for name in names.into_iter() {
        print!("{name} ");
    }
    println!();
}
```

```text
3 3 ["Ada!", "Ben!"]
Ada! Ben!
```

| Method | In a `for` | Gives | Afterwards, the list is |
| --- | --- | --- | --- |
| `list.iter()` | `for x in &list` | `&T` | Unchanged |
| `list.iter_mut()` | `for x in &mut list` | `&mut T` | Changed |
| `list.into_iter()` | `for x in list` | `T` | Gone |

That is why there are so many `&` and `*` in chains: after `.iter()`, the elements are references. And `filter` gives its closure a reference **to the element** once more, so `&&T`. Patterns help: `|&n|` or `|(_, cents)|`. With `.copied()` (for `Copy` types) or `.cloned()`, you turn `&T` into `T`, and it becomes simpler:

```rust
fn main() {
    let list = [3, 8, 5, 10];
    let a: Vec<i32> = list.iter().filter(|n| **n > 4).map(|n| *n).collect();
    let b: Vec<i32> = list.iter().filter(|&&n| n > 4).copied().collect();
    let c: Vec<i32> = list.iter().copied().filter(|n| *n > 4).collect();
    let d: Vec<i32> = list.into_iter().filter(|n| *n > 4).collect();
    println!("{}", a == b && b == c && c == d);
}
```

```text
true
```

### The most important adapters

```rust
fn show<T: std::fmt::Debug>(name: &str, items: impl Iterator<Item = T>) {
    println!("{name:<12} {:?}", items.collect::<Vec<_>>());
}

fn main() {
    let a = [1, 2, 3, 4, 5, 6];
    let words = ["ab", "c"];
    show("skip, take", a.iter().skip(1).take(3));
    show("step_by", a.iter().step_by(2));
    show("rev", a.iter().rev());
    show("enumerate", words.iter().enumerate());
    show("zip", words.iter().zip(a));
    show("chain", a[..2].iter().chain(&a[4..]));
    show("take_while", a.iter().take_while(|n| **n < 4));
    show("skip_while", a.iter().skip_while(|n| **n < 4));
    show("flat_map", words.iter().flat_map(|w| w.chars()));
    show("flatten", [Some(1), None, Some(3)].into_iter().flatten());
    show("filter_map", ["7", "x", "9"].iter().filter_map(|t| t.parse::<i32>().ok()));
    show("scan", a.iter().scan(0, |sum, n| { *sum += n; Some(*sum) }));
    show("cycle", words.iter().cycle().take(5));
}
```

```text
skip, take   [2, 3, 4]
step_by      [1, 3, 5]
rev          [6, 5, 4, 3, 2, 1]
enumerate    [(0, "ab"), (1, "c")]
zip          [("ab", 1), ("c", 2)]
chain        [1, 2, 5, 6]
take_while   [1, 2, 3]
skip_while   [4, 5, 6]
flat_map     ['a', 'b', 'c']
flatten      [1, 3]
filter_map   [7, 9]
scan         [1, 3, 6, 10, 15, 21]
cycle        ["ab", "c", "ab", "c", "ab"]
```

| Adapter | Does |
| --- | --- |
| `map(f)` | Make something else out of each |
| `filter(f)` | Let through only if `f` is true |
| `filter_map(f)` | Both at once: `None` is sorted out, `Some(x)` becomes `x` |
| `flat_map(f)`, `flatten()` | Each element becomes several, or none. All in **one** row |
| `take(n)`, `skip(n)`, `step_by(n)` | The first n, without the first n, every n-th |
| `take_while(f)`, `skip_while(f)` | Until the condition is false **for the first time** |
| `enumerate()` | With numbers from 0 |
| `zip(other)` | Two belts, in pairs. Ends with the shorter one |
| `chain(other)` | First this one, then the other |
| `rev()` | From behind. Only if the end is known |
| `scan(start, f)` | Like `map`, but with a memory |
| `peekable()` | You may look at the next one without taking it: `peek()` |
| `cycle()` | Again from the beginning, for ever |

### The consumers

```rust
fn main() {
    let cups = [3, 1, 4, 1, 5];
    let i = || cups.iter().copied();

    println!("{} {} {}", i().sum::<i32>(), i().product::<i32>(), i().count());
    println!("{:?} {:?} {:?}", i().max(), i().min(), i().last());
    println!("{} {}", i().any(|n| n > 4), i().all(|n| n > 4));
    println!("{:?} {:?} {:?}", i().find(|n| *n > 3), i().position(|n| n == 4), i().nth(1));
    println!("{:?}", i().max_by_key(|n| (n % 4, *n)));
    println!("{}", i().fold(String::new(), |text, n| format!("{text}{n}")));
    println!("{:?}", i().reduce(|a, b| a * 10 + b));
    println!("{:?}", i().try_fold(0_i8, |sum, n| sum.checked_add(n as i8 * 20)));
    let (small, large): (Vec<_>, Vec<_>) = i().partition(|n| *n < 4);
    println!("{small:?} {large:?} {}", i().is_sorted());
}
```

```text
14 60 5
Some(5) Some(1) Some(5)
true false
Some(4) Some(2) Some(1)
Some(3)
31415
Some(31415)
None
[3, 1, 1] [4, 5] false
```

`fold` is the mother of all consumers: it begins with a start value and works in one element after another. `sum`, `count`, `max` are only special cases. If it becomes complicated, a normal loop is easier to read, and nobody will blame you.

`any`, `all`, `find` and `position` stop as soon as the answer is certain.

### collect can do anything

`collect` builds whatever you tell it to. The type decides:

```rust
use std::collections::{BTreeMap, HashSet};

fn main() {
    let words = ["tea", "latte", "tea"];

    let set: HashSet<&str> = words.iter().copied().collect();
    let lengths: BTreeMap<&str, usize> = words.iter().map(|w| (*w, w.len())).collect();
    let text: String = words.iter().map(|w| w.to_uppercase()).collect();
    println!("{} {lengths:?} {text}", set.len());

    let good: Result<Vec<u8>, _> = "1,2,3".split(',').map(|t| t.parse::<u8>()).collect();
    let bad: Result<Vec<u8>, _> = "1,x,999".split(',').map(|t| t.parse::<u8>()).collect();
    let all: Option<Vec<char>> = words.iter().map(|w| w.chars().nth(3)).collect();
    println!("{good:?} {bad:?} {all:?}");

    println!("{}", words.iter().map(|w| w.len()).collect::<Vec<_>>().len());
}
```

```text
2 {"latte": 5, "tea": 3} TEALATTETEA
Ok([1, 2, 3]) Err(ParseIntError { kind: InvalidDigit }) None
3
```

- `Vec<_>`: "a `Vec`, find out yourself of what".
- `::<Vec<_>>()` gives the type directly at the call. Because of its form, `::<>` is nicknamed the **turbofish**.
- A `Result<Vec<_>, _>` stops at the first error, an `Option<Vec<_>>` at the first `None`.

Everything that has the trait `FromIterator` can be collected. So `collect` works for your types, too.

### Your own iterator

One method is enough, and you get all the others for free:

```rust
struct Countdown {
    now: u32,
}

impl Iterator for Countdown {
    type Item = u32;

    fn next(&mut self) -> Option<u32> {
        if self.now == 0 {
            return None;
        }
        self.now -= 1;
        Some(self.now + 1)
    }
}

fn main() {
    for n in (Countdown { now: 3 }) {
        print!("{n} ");
    }
    println!("{}", Countdown { now: 10 }.filter(|n| n % 3 == 0).map(|n| n * n).sum::<u32>());
}
```

```text
3 2 1 126
```

For a simple case, you need no struct at all. `std::iter` has ready-made ones:

```rust
fn main() {
    let mut pause = 1;
    let pauses = std::iter::from_fn(|| {
        pause *= 2;
        (pause <= 32).then_some(pause)
    });
    println!("{:?}", pauses.collect::<Vec<_>>());

    let halves = std::iter::successors(Some(100), |n| (*n > 1).then(|| n / 2));
    println!("{:?}", halves.collect::<Vec<_>>());
    println!("{}", std::iter::repeat_n("=", 12).collect::<String>());
}
```

```text
[2, 4, 8, 16, 32]
[100, 50, 25, 12, 6, 3, 1]
============
```

`from_fn` calls the closure until it gives `None`. `successors` makes the next out of the last: ideal for chains such as "the parent directory of the parent directory" or "the cause of the cause" of an error.

### A for loop over your type

So that `for order in &menu` works, there is `IntoIterator`:

```rust
struct Menu {
    drinks: Vec<String>,
}

impl Menu {
    fn iter(&self) -> std::slice::Iter<'_, String> {
        self.drinks.iter()
    }

    fn short(&self) -> impl Iterator<Item = &str> {
        self.drinks.iter().map(|d| d.as_str()).filter(|d| d.len() < 5)
    }
}

impl<'a> IntoIterator for &'a Menu {
    type Item = &'a String;
    type IntoIter = std::slice::Iter<'a, String>;

    fn into_iter(self) -> Self::IntoIter {
        self.iter()
    }
}

fn main() {
    let menu = Menu { drinks: ["Latte", "Tea", "Chai"].map(String::from).to_vec() };
    for drink in &menu {
        print!("{drink} ");
    }
    println!("{:?}", menu.short().collect::<Vec<_>>());
}
```

```text
Latte Tea Chai ["Tea", "Chai"]
```

`short` shows the most useful pattern: a method that gives back an iterator, and not a new list. The caller decides whether to collect, count, or stop after the first one.

### Is it quick?

Sum of the squares of all even numbers, in a list with ten million, once as a loop with an index, once as a loop without, once as a chain:

```rust
use std::hint::black_box;
use std::time::Instant;

fn by_index(list: &[u64]) -> u64 {
    let mut sum = 0;
    for i in 0..list.len() {
        if list[i] % 2 == 0 {
            sum += list[i] * list[i];
        }
    }
    sum
}

fn by_loop(list: &[u64]) -> u64 {
    let mut sum = 0;
    for n in list {
        if n % 2 == 0 {
            sum += n * n;
        }
    }
    sum
}

fn by_chain(list: &[u64]) -> u64 {
    list.iter().filter(|n| *n % 2 == 0).map(|n| n * n).sum()
}

fn main() {
    let list: Vec<u64> = (0..10_000_000).map(|n| n % 1000).collect();
    for (name, f) in [
        ("index", by_index as fn(&[u64]) -> u64),
        ("loop", by_loop),
        ("chain", by_chain),
    ] {
        let mut best = u128::MAX;
        let mut sum = 0;
        for _ in 0..20 {
            let start = Instant::now();
            sum = black_box(f(black_box(&list)));
            best = best.min(start.elapsed().as_micros());
        }
        println!("{name:<6} {sum} best {best} µs");
    }
}
```

```bash
cargo run -q --release
```

```text title="Example run"
index  1661670000000 best 14341 µs
loop   1661670000000 best 14138 µs
chain  1661670000000 best 14060 µs
```

All three are practically equal. The compiler dissolves the chain completely: no list in between, no calls. This is called a **zero-cost abstraction**: what you do not use costs nothing, and what you use, you could not write better by hand. In the debug build (without `--release`), a chain is clearly slower, because nothing is dissolved there.

`black_box` tells the compiler: "you do not know anything about this value". Otherwise it might calculate the result before, or leave the work out. (The rest about measuring comes in stage 7.)

### Traps

```rust
fn main() {
    let list = [1, 2, 3, 4];
    let mut belt = list.iter();
    let first: Vec<_> = belt.by_ref().take(2).collect();
    println!("{first:?} {:?}", belt.collect::<Vec<_>>());

    let mut lines = "name=Bruna\n\nbody 1\nbody 2".lines().peekable();
    while let Some(line) = lines.next_if(|l| !l.is_empty()) {
        println!("head: {line}");
    }
    lines.next();
    println!("body: {:?}", lines.collect::<Vec<_>>());
}
```

```text
[1, 2] [3, 4]
head: name=Bruna
body: ["body 1", "body 2"]
```

- An iterator is **used up**. `belt.by_ref()` borrows it, so that you can go on with the rest afterwards.
- `take_while` swallows the first element that does not fit. If you still need it, take `peekable()` with `next_if`.
- An iterator over a list borrows the list. As long as it lives, you cannot change the list.
- `(1..).map(...).collect()` without a `take` never ends. For `max()` and `count()`, the same is true.

## Worked example

Bruna writes a line for each cup: time, drink, seconds. Wanted: for each drink the average time, sorted by slowness. Broken lines are to be counted, not swallowed.

**1. The way of one line:** text, words, checked record. One function that gives an `Option`.

**2. Separate good and bad** without going through it twice.

**3. Group, calculate, sort.**

```rust
use std::collections::BTreeMap;

struct Cup<'a> {
    drink: &'a str,
    seconds: f64,
}

fn parse(line: &str) -> Option<Cup<'_>> {
    let mut words = line.split_whitespace();
    let (_time, drink, seconds) = (words.next()?, words.next()?, words.next()?);
    let seconds = seconds.strip_suffix('s')?.parse().ok()?;
    words.next().is_none().then_some(Cup { drink, seconds })
}

fn main() {
    let log = "\
09:01 latte 31.5s
09:02 espresso 25.0s
09:04 latte 34.5s
09:05 latte ??
09:07 tea 12.0s
09:09 espresso 27.0s extra";

    let mut bad = 0;
    let mut times: BTreeMap<&str, Vec<f64>> = BTreeMap::new();
    for cup in log.lines().map(parse).inspect(|c| bad += u32::from(c.is_none())).flatten() {
        times.entry(cup.drink).or_default().push(cup.seconds);
    }

    let mut rows: Vec<(f64, &str, usize)> = times
        .iter()
        .map(|(drink, t)| (t.iter().sum::<f64>() / t.len() as f64, *drink, t.len()))
        .collect();
    rows.sort_by(|a, b| b.0.total_cmp(&a.0));

    for (average, drink, count) in &rows {
        println!("{drink:<9}{average:>5.1}s  {}  {count}", "#".repeat(*average as usize / 5));
    }
    println!("{bad} bad lines");
}
```

```text
latte     33.0s  ######  2
espresso  25.0s  #####  1
tea       12.0s  ##  1
2 bad lines
```

**4. `flatten()` on `Option`s** throws the `None`s away. Because we want to count them, `inspect` stands before it.

**5. Why not one single giant chain?** It would be possible. But three clear steps with names can be read and tested. A chain is good as long as you can read it aloud in one sentence.

**What you should remember:** turn each raw line into a checked value as early as possible. Then the rest of the chain is short.

## Demo lab

1. `./20-iterators/setup.sh`, then `cd ~/rust-labs/20-iterators`.
2. You get `cups.txt` with the measurements of a day, and five questions in `TASK.md`. Answer each with **one** chain.
3. Start with the loop that stands there for question 1, and rebuild it: which line is the `filter`, which the `map`, which the consumer?
4. For the last question, you write an own iterator `Pairs` that gives neighbours: (1st, 2nd), (2nd, 3rd), and so on. Test it with a list of 0, 1 and 2 elements.
5. `cargo test`, then `cargo run -q | diff - expected.txt && echo "Same!"`
6. `./20-iterators/teardown.sh`

## Exercises

**Recall**

1. What does an iterator give when nothing more comes?
2. Which of these are consumers: `map`, `sum`, `filter`, `collect`, `take`, `any`?
3. What do the elements look like after `.iter()`, what after `.into_iter()` on a `Vec<String>`?

**Apply**

4. With one chain: the sum of all numbers in `"3 cups, 12 beans, 7 spoons"`.
5. With one chain: the longest word of a text. With a tie, the first one.
6. Write an iterator `Fibonacci`: 1, 1, 2, 3, 5, 8, ... Print the sum of all even ones below 1000.

**Troubleshoot**

7. `warning: unused Map that must be used`. What happened, or better: what did not happen?
8. `error[E0282]: type annotations needed` at `.collect()`. Two solutions?
9. `error[E0382]: use of moved value: belt`, after `belt.take(3).collect()`. You still want the rest. What do you write?

**Design**

10. A function gives back all lines with "ERROR". `Vec<String>`, `Vec<&str>` or `impl Iterator<Item = &str>`? What speaks for which?
11. When is a `for` loop better than a chain?
12. A colleague writes `.collect::<Vec<_>>().iter().map(...)` in the middle of a chain. What does it cost, and when is it still necessary?

<details>
<summary>Solutions</summary>

1. `None`.
2. `sum`, `collect`, `any`. The others are lazy adapters.
3. `&String` and `String`.
4. and 5. and 6.

   ```rust
   struct Fibonacci {
       a: u32,
       b: u32,
   }

   impl Iterator for Fibonacci {
       type Item = u32;

       fn next(&mut self) -> Option<u32> {
           let now = self.a;
           self.a = self.b;
           self.b += now;
           Some(now)
       }
   }

   fn main() {
       let text = "3 cups, 12 beans, 7 spoons";
       println!("{}", text.split(' ').filter_map(|w| w.parse::<u32>().ok()).sum::<u32>());

       let words = "we like very strong coffee";
       println!("{:?}", words.split(' ').rev().max_by_key(|w| w.len()));

       let fib = Fibonacci { a: 1, b: 1 };
       println!("{}", fib.take_while(|n| *n < 1000).filter(|n| n % 2 == 0).sum::<u32>());
   }
   ```

   ```text
   22
   Some("strong")
   798
   ```

   (With a tie, `max_by_key` gives the **last** one. Because of `rev()`, that is the first in the text.)
7. The chain has no consumer. Nothing was executed.
8. `let x: Vec<_> = ...` or `.collect::<Vec<_>>()`.
9. `belt.by_ref().take(3)`, with `let mut belt`.
10. `impl Iterator<Item = &str>`: no memory, the caller can stop. `Vec<&str>` if the caller needs the length or walks through it several times. `Vec<String>` if the result must live longer than the text.
11. If there are effects (printing, writing), several results at once, `break` with special cases, or `await` inside.
12. A place in the heap for all elements. It is necessary if you have to sort in between, need the length, or if the borrowing of the source must end.

</details>

## Break-fix scenario

Time limit: 20 minutes. `./20-iterators/break.sh`, then `~/rust-labs/20-iterators-broken`.

**The message:** "The evaluation of the log has three faults. The clean-up never deletes anything, the header line eats the first record, and with a damaged file the sum is simply too small, without any message."

<details>
<summary>Solution</summary>

1. `old.iter().map(|name| delete(name));` is lazy, and nobody consumes it. The compiler warns. Repair: a `for` loop, because it is about an effect.
2. `lines.by_ref().take_while(|l| l.starts_with('#'))` swallows the first line that does **not** begin with `#`. That is the first record. Repair: `peekable()` and `next_if`.
3. `.filter_map(|l| l.parse().ok())` throws broken lines away silently. Repair: `.map(|l| l.parse::<u32>()).collect::<Result<Vec<_>, _>>()`, or directly `.sum::<Result<u32, _>>()`. `sum` can also add up `Result`s, and gives the first error.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which single method must an own iterator have? Type its name.
~ next
~ next()
! It gives `Some(x)`, or `None` at the end.

? What does `list.iter().map(|n| n * 2);` do, without anything behind it?
- It doubles the list
+ Nothing
- It gives an error at run time
! Iterators are lazy. The compiler warns.

? Which adapter lets only certain elements pass? Type its name.
= filter
! `filter(|n| *n > 3)`.

? You want to change the elements in the list itself. How do you walk?
- `list.iter()`
+ `list.iter_mut()`
- `list.into_iter()`
! Or `for x in &mut list`.

? What does `["1", "x"].iter().map(|t| t.parse::<u8>()).collect::<Result<Vec<_>, _>>()` give?
- `Ok([1])`
+ An `Err`
- A panic
! The first error wins.

? What is `::<Vec<_>>` in `.collect::<Vec<_>>()` for?
+ It says into what is to be collected
- It makes it quicker
- It copies the elements
! The "turbofish".

? `a.iter().zip(b.iter())` with 5 and 3 elements. How many pairs? Type the number.
= 3
! It ends with the shorter one.

? How quick is a chain compared with a loop, in a release build?
- About half as quick
+ Practically the same
- Ten times slower
! The compiler dissolves it. In the debug build, it is slower.

? Which method gives numbers to the elements, beginning with 0? Type its name.
~ enumerate
~ enumerate()
! `for (i, x) in list.iter().enumerate()`.

? `find` has found something in the third of a million elements. How many were looked at?
+ 3
- All
- None
! It stops asking.
```

## Common mistakes

- **Chain without a consumer.** Read the warning.
- **`.collect()` in the middle,** only to go on with `.iter()`.
- **`.len()` after `.collect()`.** `count()` does it without a list.
- **`filter(...).next()`** is `find(...)`, `filter(...).count() > 0` is `any(...)`, `map(...).flatten()` is `flat_map(...)`. Clippy knows these and tells you.
- **Effects in `map`.** For effects, there is `for`.
- **`for i in 0..list.len()`.** Take `for x in &list`, or `.enumerate()` if you need the number.

## In production

- **Parallel:** with the crate `rayon`, `.iter()` becomes `.par_iter()`, and the chain runs on all cores. You see it in stage 5.
- **More adapters:** the crate `itertools` has `join`, `chunk_by`, `sorted`, `tuple_windows`, `counts` and many others.
- **Large files:** `BufReader::new(file).lines()` is an iterator over lines that holds only one of them in memory at a time.
- **Pages of an interface:** "fetch page 1, page 2, ... until nothing more comes" is an iterator with `from_fn`. The caller does not notice the pages. In async code, this is called a *stream*.

## The same idea in other languages

| | Rust | [Python](/programming/python/12-generators/) | [Go](/programming/go/14-iterators/) |
| --- | --- | --- | --- |
| The question | `next()` gives `Option` | `next(it)`, at the end `StopIteration` | `iter.Seq`, a function that calls `yield` |
| Lazy chain | `.map().filter()` | `(f(x) for x in xs if ...)` | Hardly usual, loops |
| Write your own | `impl Iterator` | A function with `yield` | A function with `yield` as a parameter |
| Speed | Like a loop | About like a loop, both slower than machine code | Like a loop, if inlined |
| Used up after one walk | Yes | Yes, for generators | Depends |

## Oral questions

1. *What does "lazy" mean, and what is it good for?* ([Lazy](#lazy-nothing-happens-by-itself))
2. *What is the difference between `iter`, `iter_mut` and `into_iter`?* ([The three ways](#iter-iter_mut-into_iter))
3. *How can `collect` build so many different things?* ([collect can do anything](#collect-can-do-anything))
4. *Why is a chain not slower than a loop?* ([Is it quick?](#is-it-quick))
5. *Why can a program with iterators work through a file that does not fit into the memory?* ([Why this matters](#why-this-matters))

## Cheat sheet

| Want | Write |
| --- | --- |
| Change each | `.map(\|x\| ...)` |
| Sort out | `.filter(\|x\| ...)`, `.filter_map(\|x\| ...ok())` |
| Collect | `.collect::<Vec<_>>()`, `::<String>()`, `::<Result<Vec<_>, _>>()` |
| Add up, count | `.sum::<u32>()`, `.count()` |
| Is there one? | `.any(\|x\| ...)`, `.all(...)`, `.find(...)`, `.position(...)` |
| Best | `.max_by_key(\|x\| x.count)`, `.min_by(\|a, b\| a.total_cmp(b))` |
| Two in parallel | `.zip(other)` |
| With number | `.enumerate()` |
| Use the rest later | `.by_ref().take(n)` |
| Look ahead | `.peekable()`, `.next_if(...)` |
| Own source | `std::iter::from_fn(\|\| ...)`, `successors(...)`, `impl Iterator` |
| From a function | `-> impl Iterator<Item = &str>` |

## Primary sources

- [The Rust Programming Language, chapter 13.2: iterators](https://doc.rust-lang.org/book/ch13-02-iterators.html)
- [Standard library: `Iterator`](https://doc.rust-lang.org/std/iter/trait.Iterator.html), all adapters with examples, and [`std::iter`](https://doc.rust-lang.org/std/iter/)
- [CWE Top 25 Most Dangerous Software Weaknesses](https://cwe.mitre.org/top25/)

```next
win You describe **what** you want, and the compiler builds a loop out of it that is as good as one by hand.
hook The family tree of Mira's café: each branch knows its head office, and the head office knows its branches. Two arrows that point at each other. Who is the owner? On page 13, we had to avoid this question. Now you get the tools to answer it.
/programming/rust/21-smart-pointers/ | Smart pointers
```
