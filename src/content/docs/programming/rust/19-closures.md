---
title: Closures
description: Functions without a name that remember their surroundings. Fn, FnMut, FnOnce, move, storing and returning closures.
sidebar:
  label: Closures
  order: 19
---

*Tested with Rust 1.100.1 (edition 2024). Time: about 60 minutes with the lab.*

```story
Mira goes on holiday and leaves notes for Lena. "If somebody orders more than ten cups, call me." "If the milk is below two litres, buy some."
On each note stands **what is to be done**. But one of them says: "...call me on **this** number", and a card is stuck to it with a paper clip.
Lena can put this note into a drawer. In three weeks, when it is needed, it will still work. It has brought along everything it needs.
```

```guess
? A closure takes along one single `u32` from its surroundings. How much memory does it need?
+ 4 bytes, exactly the number
- About 100 bytes, for the function and its environment
- It lies in the heap, 24 bytes
! A closure in Rust is a small struct with the remembered values as its fields. The code itself is somewhere else, as with any function. One that remembers nothing needs 0 bytes.
```

## The basics first

### A function as a value

```bash
cargo new closures -q
cd closures
```

```rust
fn double(n: i32) -> i32 {
    n * 2
}

fn main() {
    let triple = |n| n * 3;
    println!("{} {}", double(5), triple(5));

    let list = [1, 2, 3];
    println!("{:?}", list.map(double));
    println!("{:?}", list.map(triple));
    println!("{:?}", list.map(|n| n + 100));
}
```

```text
10 15
[2, 4, 6]
[3, 6, 9]
[101, 102, 103]
```

- `|n| n * 3` is a **closure**: a function without a name. Between the lines stand the parameters, behind them the result.
- You can put it into a variable (`triple`), or give it directly to another function.
- `list.map(f)` calls `f` for each element. Whether `f` is a named function or a closure makes no difference.

The parts in comparison:

```rust norun
fn add(a: i32, b: i32) -> i32 { a + b }
let add =  |a: i32, b: i32| -> i32 { a + b };
let add =  |a, b| a + b;
```

The types may be left out: the compiler sees them at the first use. A block with `{ }` is needed only for several lines.

### The special thing: it remembers

```rust
fn main() {
    let limit = 10;
    let too_many = |cups| cups > limit;
    println!("{} {}", too_many(3), too_many(12));
}
```

```text
false true
```

`limit` is not a parameter. The closure uses a variable from its **surroundings**. A normal `fn` cannot do that. One says: it **captures** `limit`. That is Mira's note with the paper clip.

```boxes
title What the closure is in truth: a small struct
row
seg the value too_many | the address of limit | blue | 3
row
seg code of the closure | compares cups with the limit | gray | 3
```

### Why one wants this

You hand over **what** is to be done, and another function decides **when** and **how often**:

```rust
fn repeat(times: u32, action: impl Fn(u32)) {
    for round in 1..=times {
        action(round);
    }
}

fn main() {
    let name = String::from("Ada");
    repeat(2, |round| println!("{round}: coffee for {name}!"));
    repeat(1, |_| println!("bye, {name}"));
}
```

```text
1: coffee for Ada!
2: coffee for Ada!
bye, Ada
```

- `action: impl Fn(u32)` means: "something that can be called with a `u32`". `Fn` is a trait, like `Display`.
- `|_|` says: "there is a parameter, but I don't need it".

You already know such functions: `map`, `filter`, `sort_by_key`, `unwrap_or_else`, `retain`.

:::tip[First visit?]
`|x| ...`, capturing, and `impl Fn(...)` as a parameter: this is enough for the lab and for the next page. The three traits and `move` become important with threads.
:::

## Why this matters

"Try it three times, with a pause in between." "Measure how long it takes." "Do it in a transaction, and undo everything if something fails." Such **frames** around arbitrary work exist in each program. Without closures, one copies the frame again and again, and one day forgets the undo in one of the copies. With closures, you write it once.

And every program with threads or async consists of closures: "do **this**, over there, with **these** values". The compiler checks what they take along. In other languages, this very place is the source of the nastiest bugs: a closure changes a variable that somebody else is just reading.

## Objectives

After this page you can:

- write closures and hand them to functions
- say what a closure captures, and how: by reading, by changing, by taking
- use `move` and know when it is necessary
- choose between `Fn`, `FnMut` and `FnOnce`
- write functions that take closures or give them back
- store closures in structs and lists
- build frames such as "try again" and "measure"

## Prerequisites

- [Traits and generics](/programming/rust/17-traits/)
- [Trait objects and conversions](/programming/rust/18-trait-objects/)
- [Borrowing](/programming/rust/09-borrowing/)

## Mental model

```cards
eye | Fn | The note only **looks** at something. You can use it as often as you like, also at the same time | green
tool | FnMut | The note **changes** something, for example a tally list. As often as you like, but one after another | orange
parcel | FnOnce | The note **uses something up**, for example a voucher. Exactly once | red
```

You know these three from the first page about borrowing: `&T`, `&mut T`, `T`. A closure is a struct, and its three forms are the three ways to be `self`.

## In depth

### How it captures

The compiler takes the **gentlest** way that is enough for the code in the closure:

```rust
fn main() {
    let name = String::from("Ada");
    let greet = || println!("hello {name}");
    greet();
    greet();
    println!("still there: {name}");

    let mut count = 0;
    let mut tick = || count += 1;
    tick();
    tick();
    println!("{count}");

    let ticket = String::from("seat 7");
    let hand_in = || {
        let used = ticket;
        println!("used {used}");
    };
    hand_in();
}
```

```text
hello Ada
hello Ada
still there: Ada
2
used seat 7
```

1. `greet` only reads `name`: it borrows with `&`. Both can go on being used.
2. `tick` changes `count`: it borrows with `&mut`. The closure itself needs `let mut`, because calling it changes its inside. As long as `tick` is still used, nobody else may touch `count`.
3. `hand_in` moves `ticket` into a variable of its own: it takes ownership. A second `hand_in()` would not compile.

This is the rule from the page about borrowing, and here is the message if you break it:

```rust fails
fn main() {
    let mut count = 0;
    let mut tick = || count += 1;
    tick();
    println!("{count}");
    tick();
}
```

```text
error[E0502]: cannot borrow `count` as immutable because it is also borrowed as mutable
 --> src/main.rs:5:16
  |
3 |     let mut tick = || count += 1;
  |                    -- ----- first borrow occurs due to use of `count` in closure
  |                    |
  |                    mutable borrow occurs here
4 |     tick();
5 |     println!("{count}");
  |                ^^^^^ immutable borrow occurs here
6 |     tick();
  |     ---- mutable borrow later used here

For more information about this error, try `rustc --explain E0502`.
error: could not compile `closures` (bin "closures") due to 1 previous error
```

### move: take everything along

Sometimes a closure lives longer than its surroundings:

```rust fails
fn counter_from(start: u32) -> impl Fn(u32) -> u32 {
    |n| start + n
}

fn main() {
    println!("{}", counter_from(100)(5));
}
```

```text
error[E0373]: closure may outlive the current function, but it borrows `start`, which is owned by the current function
 --> src/main.rs:2:5
  |
2 |     |n| start + n
  |     ^^^ ----- `start` is borrowed here
  |     |
  |     may outlive borrowed value `start`
  |
note: closure is returned here
 --> src/main.rs:2:5
  |
2 |     |n| start + n
  |     ^^^^^^^^^^^^^
help: to force the closure to take ownership of `start` (and any other referenced variables), use the `move` keyword
  |
2 |     move |n| start + n
  |     ++++

For more information about this error, try `rustc --explain E0373`.
error: could not compile `closures` (bin "closures") due to 1 previous error
```

`start` disappears at the end of the function. The closure would hold a reference to nothing. With `move`, it takes the value along:

```rust
fn counter_from(start: u32) -> impl Fn(u32) -> u32 {
    move |n| start + n
}

fn main() {
    let a = counter_from(100);
    let b = counter_from(200);
    println!("{} {} {}", a(5), b(5), a(6));

    let name = String::from("Ada");
    let copy = name.clone();
    let greet = move || println!("hello {copy}");
    greet();
    println!("{name}");
    println!("{} {}", size_of_val(&a), size_of_val(&greet));
}
```

```text
105 205 106
hello Ada
Ada
4 24
```

- `move` means: **all** captured variables are taken into the closure as values. For `Copy` types, it is a copy.
- If you still need the original, clone it before. This line with the `clone` before a `move` closure will meet you often.
- `size_of_val` confirms the guess from the beginning: 4 bytes for the `u32`, 24 for the `String`.

You need `move` in two cases: the closure is **given back**, or it goes to **another thread**.

### The three traits

| Trait | Calling needs | May | How often |
| --- | --- | --- | --- |
| `Fn(A) -> B` | `&self` | Read what was captured | As often as you like |
| `FnMut(A) -> B` | `&mut self` | Change it, too | As often as you like, one after another |
| `FnOnce(A) -> B` | `self` | Use it up, too | Once |

They are contained in each other: every `Fn` is also an `FnMut`, and every `FnMut` is also an `FnOnce`. So as the **author of a function**, demand as **little** as possible:

```rust
fn once(f: impl FnOnce() -> String) -> usize {
    f().len()
}

fn many(mut f: impl FnMut()) {
    f();
    f();
}

fn shared(f: &dyn Fn() -> u32) -> u32 {
    f() + f()
}

fn main() {
    let text = String::from("a long text");
    println!("{}", once(|| text));

    let mut list = Vec::new();
    many(|| list.push("x"));
    println!("{list:?}");

    let base = 20;
    println!("{}", shared(&|| base + 1));
}
```

```text
11
["x", "x"]
42
```

1. Do you call it at most once? `FnOnce`. Then the caller may do everything in it.
2. Several times? `FnMut`. (`mut f` is necessary.)
3. Several times, and from several places at the same time? `Fn`.

`move` has nothing to do with it: `move` says how the values get **in**, the trait says what the code **does** with them.

```guess
? `let f = move || println!("{name}");` with a `String` called `name`. Which trait does `f` have?
- Only `FnOnce`, because of `move`
+ `Fn`, it can be called as often as you like
- `FnMut`
! The text was moved in, but the code only reads it. So nothing is used up.
```

### Take and give back

| Want | Write |
| --- | --- |
| Take one | `fn f(g: impl Fn(u32) -> u32)` |
| Take one, without a copy for each | `fn f(g: &dyn Fn(u32) -> u32)` |
| Give one back | `fn f() -> impl Fn(u32) -> u32` |
| Give back one of several | `fn f(...) -> Box<dyn Fn(u32) -> u32>` |
| Only functions without memory | `fn f(g: fn(u32) -> u32)` |

Each closure has its **own** type, even if two look the same. So two different ones do not fit into one list, or into the branches of one `if`. Then you need a `Box`, as on the last page:

```rust
fn discount(kind: &str) -> Box<dyn Fn(u32) -> u32> {
    match kind {
        "half" => Box::new(|cents| cents / 2),
        "coin" => Box::new(|cents: u32| cents.saturating_sub(100)),
        percent => {
            let p: u32 = percent.parse().unwrap_or(0);
            Box::new(move |cents| cents * (100 - p) / 100)
        }
    }
}

fn main() {
    for kind in ["half", "coin", "10"] {
        println!("{kind}: {}", discount(kind)(450));
    }
    let steps: [fn(u32) -> u32; 2] = [|n| n + 1, u32::isqrt];
    println!("{}", steps.iter().fold(99, |n, step| step(n)));
}
```

```text
half: 225
coin: 350
10: 405
10
```

`fn(u32) -> u32` with a small `f` is a **function pointer**: one address, without memory. Named functions and closures that capture nothing fit in. (`isqrt` is the whole-number root.)

### Closures in a struct

```rust
struct Watcher<'a> {
    rules: Vec<(String, Box<dyn Fn(f64) -> bool + 'a>)>,
}

impl<'a> Watcher<'a> {
    fn new() -> Self {
        Self { rules: Vec::new() }
    }

    fn on(mut self, name: &str, rule: impl Fn(f64) -> bool + 'a) -> Self {
        self.rules.push((name.to_string(), Box::new(rule)));
        self
    }

    fn check(&self, value: f64) -> Vec<&str> {
        self.rules
            .iter()
            .filter(|(_, rule)| rule(value))
            .map(|(name, _)| name.as_str())
            .collect()
    }
}

fn main() {
    let limit = 96.0;
    let watcher = Watcher::new()
        .on("too hot", |v| v > limit)
        .on("too cold", |v| v < 80.0)
        .on("broken sensor", f64::is_nan);
    for value in [92.0, 97.5, 20.0, f64::NAN] {
        println!("{value}: {:?}", watcher.check(value));
    }
}
```

```text
92: []
97.5: ["too hot"]
20: ["too cold"]
NaN: ["broken sensor"]
```

- The `'a` says: "the closures may borrow something, but then the `Watcher` must not live longer than this". Without `+ 'a`, only closures without borrowed values would be allowed (`'static`).
- `on` takes `self` and gives it back. So the calls can be put in a row.
- To call a closure in a field, write `(self.rule)(value)`, with brackets. Otherwise Rust looks for a method called `rule`.

### Frames: try again and measure

Here is the use that you will need most often in the world of servers:

```rust
use std::fmt::Display;
use std::time::Duration;

/// Tries `work` up to `times` times. The pause doubles each time.
fn retry<T, E: Display>(times: u32, mut work: impl FnMut(u32) -> Result<T, E>) -> Result<T, E> {
    let mut pause = Duration::from_millis(1);
    let mut attempt = 1;
    loop {
        match work(attempt) {
            Ok(value) => return Ok(value),
            Err(problem) if attempt >= times => return Err(problem),
            Err(problem) => println!("attempt {attempt}: {problem}, next in {pause:?}"),
        }
        std::thread::sleep(pause);
        pause *= 2;
        attempt += 1;
    }
}

fn main() {
    let mut calls = 0;
    let result = retry(5, |attempt| {
        calls += 1;
        if attempt < 3 { Err("no answer") } else { Ok(92) }
    });
    println!("{result:?} after {calls} calls");
    let result: Result<(), _> = retry(2, |_| Err("cable cut"));
    println!("{result:?}");
}
```

```text
attempt 1: no answer, next in 1ms
attempt 2: no answer, next in 2ms
Ok(92) after 3 calls
attempt 1: cable cut, next in 1ms
Err("cable cut")
```

`FnMut`, because the closure counts, and because it is called several times. `T` and `E` are open, so `retry` fits files, networks and databases.

The second kind of frame **guarantees** that something happens at the end. This is how `Mutex`, transactions and `thread::scope` are built:

```rust
struct Account {
    cents: i64,
}

fn transaction<T>(
    account: &mut Account,
    work: impl FnOnce(&mut Account) -> Result<T, String>,
) -> Result<T, String> {
    let before = account.cents;
    let result = work(account);
    if result.is_err() {
        account.cents = before;
    }
    result
}

fn main() {
    let mut account = Account { cents: 1000 };
    let first = transaction(&mut account, |a| {
        a.cents -= 300;
        Ok(a.cents)
    });
    println!("{first:?} {}", account.cents);
    let second: Result<(), _> = transaction(&mut account, |a| {
        a.cents -= 5000;
        if a.cents < 0 { Err(String::from("not enough money")) } else { Ok(()) }
    });
    println!("{second:?} {}", account.cents);
}
```

```text
Ok(700) 700
Err("not enough money") 700
```

Nobody can forget the undoing. It is in the frame, not in the work.

### What it costs

Nothing, usually. A closure given as `impl Fn` is compiled as if its code stood directly in the function. For `Box<dyn Fn>`, there is one place in the heap and the jump through the table. That is why `map(|n| n * 2)` in Rust is as quick as a loop. The next page measures it.

## Worked example

Some questions are expensive: the exchange rate comes from the network, the picture of the menu must be calculated. If the same question comes again, the program should remember the answer. This is called a **cache** (or, for functions, *memoization*).

**1. What must be stored?** The expensive function, and the answers so far. The function is a closure of any type: a generic parameter `F`.

**2. Which trait?** It is called several times, and perhaps it counts something: `FnMut`.

**3. What must the question be able to do?** Being a key: `Eq + Hash`. And `Clone`, because we need it twice: once for the function, once as the key.

```rust
use std::collections::HashMap;
use std::hash::Hash;

struct Cache<Q, A, F> {
    ask: F,
    known: HashMap<Q, A>,
}

impl<Q, A, F> Cache<Q, A, F>
where
    Q: Eq + Hash + Clone,
    F: FnMut(Q) -> A,
{
    fn new(ask: F) -> Self {
        Self { ask, known: HashMap::new() }
    }

    fn get(&mut self, question: Q) -> &A {
        self.known.entry(question.clone()).or_insert_with(|| (self.ask)(question))
    }
}

fn main() {
    let mut calls = 0;
    let mut rates = Cache::new(|currency: &str| {
        calls += 1;
        println!("  asking the bank for {currency}");
        currency.len() as f64 / 2.0
    });
    for currency in ["USD", "YEN", "USD", "USD"] {
        println!("{currency}: {}", rates.get(currency));
    }
    println!("{calls} calls");
}
```

```text
  asking the bank for USD
USD: 1.5
  asking the bank for YEN
YEN: 1.5
USD: 1.5
USD: 1.5
2 calls
```

**4. `or_insert_with(|| ...)`** gets a closure, and calls it only if the place is empty. That is the whole trick of the cache. With `or_insert((self.ask)(question))`, the bank would be asked every time, because arguments are calculated **before** the call.

**5. `println!("{calls} calls")` comes at the end** because `rates` holds `&mut calls` as long as it is used.

**What you should remember:** a closure as an argument means "maybe later, maybe never, maybe often". A value as an argument means "now, once".

## Demo lab

1. `./19-closures/setup.sh`, then `cd ~/rust-labs/19-closures`.
2. You build a small event system for the café: `bus.on("sold", ...)` registers a closure, and `bus.emit("sold", 420)` calls all that belong to it.
3. Start with `Fn(u32)`. Then the first closure wants to count, and the compiler complains. Which trait do you need instead, and what does this mean for `emit`?
4. `once("closed", ...)` registers a closure that is called at most one time. Which trait is the right one? How do you call something that is used up by it? (Hint: `Option::take`, from the page about enums.)
5. `TASK.md` has the details. `cargo run -q | diff - expected.txt && echo "Same!"`
6. `./19-closures/teardown.sh`

## Exercises

**Recall**

1. What can a closure do that a `fn` cannot?
2. When does a closure need `move`?
3. Put in order, from the strictest to the most generous for the caller: `FnOnce`, `Fn`, `FnMut`.

**Apply**

4. Write `fn compose(f: impl Fn(i32) -> i32, g: impl Fn(i32) -> i32) -> impl Fn(i32) -> i32`, which first applies `f`, then `g`.
5. Write `fn make_counter() -> impl FnMut() -> u32`, which gives 1, 2, 3, ...
6. Write `fn timed<T>(name: &str, work: impl FnOnce() -> T) -> T`, which prints that it began and ended, and gives the result back.

**Troubleshoot**

7. `error[E0596]: cannot borrow tick as mutable, as it is not declared as mutable`, at `tick()`. Why does a call need this?
8. `error[E0525]: expected a closure that implements the Fn trait, but this closure only implements FnOnce`. The closure contains `drop(name)`. What are the ways out?
9. `if x { |n| n + 1 } else { |n| n + offset }` does not compile: "no two closures, even if identical, have the same type". What do you do?

**Design**

10. `value.unwrap_or(load_default())` or `value.unwrap_or_else(load_default)`: what is the difference, and when does it matter?
11. You write a library with `fn for_each_line(path, action)`. Which trait do you demand for `action`? What if it should be able to say "stop"?
12. When is a trait with one method better than a closure as a parameter?

<details>
<summary>Solutions</summary>

1. Use variables from its surroundings.
2. If it lives longer than the captured variables: when it is given back, stored for longer, or sent to another thread.
3. `Fn` demands the most of the caller, then `FnMut`, and `FnOnce` accepts everything.
4. and 5. and 6.

   ```rust
   fn compose(f: impl Fn(i32) -> i32, g: impl Fn(i32) -> i32) -> impl Fn(i32) -> i32 {
       move |n| g(f(n))
   }

   fn make_counter() -> impl FnMut() -> u32 {
       let mut n = 0;
       move || {
           n += 1;
           n
       }
   }

   fn timed<T>(name: &str, work: impl FnOnce() -> T) -> T {
       println!("{name} begins");
       let start = std::time::Instant::now();
       let result = work();
       println!("{name} ends, less than a second: {}", start.elapsed().as_secs() == 0);
       result
   }

   fn main() {
       println!("{}", compose(|n| n + 1, |n| n * 10)(4));
       let mut next = make_counter();
       println!("{} {} {}", next(), next(), next());
       println!("{}", timed("sum", || (1..=100).sum::<u32>()));
   }
   ```

   ```text
   50
   1 2 3
   sum begins
   sum ends, less than a second: true
   5050
   ```

7. The closure changes something that it has captured. The call is an `&mut` on the closure itself.
8. Do not use the value up (only read it), or clone it inside, or let the receiver demand only `FnOnce`.
9. `Box<dyn Fn(i32) -> i32>` for both branches. Or one closure that decides inside.
10. With `unwrap_or`, `load_default()` always runs, even if the value is there. It matters if it is slow or has an effect, such as reading a file.
11. `FnMut(&str)`, because it is called several times and wants to collect. For "stop": let it give back a `bool`, a `Result`, or `std::ops::ControlFlow`.
12. If there are several methods that belong together, if the type should have a name, or if it should be found and documented as a concept.

</details>

## Break-fix scenario

Time limit: 15 minutes. `./19-closures/break.sh`, then `~/rust-labs/19-closures-broken`.

**The message:** "I have put a cache in front of the price service. It is as slow as before! The service still gets every single request. And the counter of the calls always shows 0."

<details>
<summary>Solution</summary>

1. `known.entry(name).or_insert(fetch(name))`: the argument is calculated before `or_insert` is called. So `fetch` runs every time, and the result is thrown away. Repair: `or_insert_with(|| fetch(name))`.
2. The counter: `let mut count = move || { calls += 1; }`. With `move`, the closure got a **copy** of `calls`, because `u32` is `Copy`. It counts the copy. Without `move`, it borrows the original.
3. The compiler had given a hint: a warning that `calls` is captured by copy, or that its value is never read. Look at warnings before you search for hours.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What stands between the two lines in `|n| n * 3`?
+ The parameters
- The result
- The captured variables
! Behind the lines comes the result.

? What does it mean that a closure captures a variable?
- It deletes it
+ It uses a variable from its surroundings without getting it as a parameter
- It makes it global
! That is what a `fn` cannot do.

? Which word makes a closure take all captured values into itself? Type it.
= move
! Necessary if it lives longer than its surroundings.

? A closure executes `count += 1` on a captured variable. Which trait does it have at best?
- `Fn`
+ `FnMut`
- `FnOnce`
! It changes something, so calling it needs `&mut`.

? Your function calls the closure exactly once. What do you demand, to be as friendly as possible?
- `Fn`
- `FnMut`
+ `FnOnce`
! Every closure fulfils it.

? How large is a closure that captures nothing?
+ 0 bytes
- 8 bytes
- 24 bytes
! It is a struct without fields.

? Two different closures should lie in one `Vec`. What is the type of the elements?
- `impl Fn(u32)`
+ `Box<dyn Fn(u32)>`
- `closure`
! Each closure has its own type, so you need `dyn`.

? What is the difference between `unwrap_or(f())` and `unwrap_or_else(f)`?
- None
+ With the first, `f` always runs, with the second only if necessary
- The second one panics
! Arguments are calculated before the call.

? How do you call a closure that stands in the field `rule` of `self`?
- `self.rule(5)`
+ `(self.rule)(5)`
- `self::rule(5)`
! Without the brackets, Rust looks for a method.

? `let f = move || println!("{name}");` How often can you call `f`?
- Once
+ As often as you like
- Never
! It owns `name`, but only reads it. So it is an `Fn`.
```

## Common mistakes

- **`Fn` demanded although `FnMut` or `FnOnce` would be enough.** It forces the callers into strange constructions.
- **`move` everywhere.** For `Copy` types, you then change a copy and wonder about the original.
- **`or_insert(expensive())`.** Take the form with `_with` or `_else`.
- **Very long closures.** From about ten lines on, a named function is easier to read and to test.
- **A `clone()` of everything before each closure.** Try first whether borrowing is enough.

## In production

- **Threads:** `std::thread::spawn` demands `FnOnce() + Send + 'static`. Now you can read two of three parts; the third comes in stage 5.
- **Web servers:** a handler in axum is a function or closure, and the state is given to it by `clone`.
- **Backtraces** show closures as `{{closure}}`, with the name of the surrounding function in front. One more reason to keep them short.
- **Attention with "try again":** only repeat what may happen twice. A payment needs a protection against doubles. More in stage 6 and 8.

## The same idea in other languages

| | Rust | [Python](/programming/python/08-functions/) | [Go](/programming/go/04-functions/) |
| --- | --- | --- | --- |
| Written | `\|x\| x + 1` | `lambda x: x + 1`, only one expression | `func(x int) int { return x + 1 }` |
| Captures | `&`, `&mut` or by value, the compiler checks | The variable itself, the value at the time of the **call** | The variable itself |
| Changing the captured variable | `FnMut` | Needs `nonlocal` | Simply works |
| Classic trap | The borrow checker complains | All closures of a loop see the last value | A data race between goroutines |
| Cost | None, or one `Box` | An object in the heap | Often a place in the heap |

## Oral questions

1. *What is a closure in memory?* ([It remembers](#the-special-thing-it-remembers))
2. *Explain `Fn`, `FnMut` and `FnOnce` with the three ways to be `self`.* ([The three traits](#the-three-traits))
3. *What does `move` do, and what does it have to do with `FnOnce`?* ([move](#move-take-everything-along))
4. *Why is `or_insert_with` better than `or_insert` in a cache?* ([Worked example](#worked-example))
5. *How does a frame with a closure prevent that somebody forgets the tidying up?* ([Frames](#frames-try-again-and-measure))

## Cheat sheet

| Want | Write |
| --- | --- |
| Short function | `\|a, b\| a + b` |
| Several lines | `\|a\| { ...; result }` |
| No parameters | `\|\| 42` |
| Take values along | `move \|\| ...` |
| As a parameter | `f: impl FnMut(u32) -> bool` |
| As a result | `-> impl Fn(u32) -> u32` |
| In a list or field | `Box<dyn Fn(u32) -> u32>` |
| Call from a field | `(self.f)(x)` |
| Only if necessary | `unwrap_or_else(\|\| ...)`, `or_insert_with(\|\| ...)` |
| Function pointer | `fn(u32) -> u32` |

## Primary sources

- [The Rust Programming Language, chapter 13.1: closures](https://doc.rust-lang.org/book/ch13-01-closures.html)
- [The Rust Reference: closure types](https://doc.rust-lang.org/reference/types/closure.html), with the exact rules for capturing
- [Standard library: `Fn`](https://doc.rust-lang.org/std/ops/trait.Fn.html), [`FnMut`](https://doc.rust-lang.org/std/ops/trait.FnMut.html), [`FnOnce`](https://doc.rust-lang.org/std/ops/trait.FnOnce.html)

```next
win Your functions can take work with them, together with everything they need.
hook Now comes the partner of the closure. A chain of ten steps over a million numbers, and not one single list is made in between. The chain does nothing at all, until somebody asks.
/programming/rust/20-iterators/ | Iterators
```
