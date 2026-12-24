---
title: Traits and generics
description: Shared abilities with traits, functions and types for many types, bounds, associated types, blanket implementations and the orphan rule.
sidebar:
  label: Traits and generics
  order: 17
---

*Tested with Rust 1.100.1 (edition 2024). Time: about 80 minutes with the lab.*

```story
The station has Bruna. The market has a machine from another maker, the harbour a third one. Each talks differently. For the display in the office, Lena writes `show_bruna`, then `show_market`, then `show_harbour`. Three times almost the same.
On Friday, Mira buys a fourth machine. Lena stares at her code.
"Do you know what a socket is?" asks Ada. "The wall does not ask whether a lamp or a mixer is plugged in. It only asks: *do you have two pins at the right distance?*"
```

```guess
? `Vec<T>` works for every type. How is one code used for all of them, and still as quick as code for one type?
- A table at run time finds the right code
+ The compiler writes a separate version for each type that you use
- All types are turned into text first
! For `Vec<u32>` and `Vec<String>`, two versions exist in the finished program. Each knows its type exactly. The price is paid in compile time and in the size of the program, not in speed.
```

## The basics first

### An ability with a name

```bash
cargo new traits -q
cd traits
```

```rust
trait Machine {
    fn name(&self) -> String;
    fn degrees(&self) -> u32;
}

struct Bruna {
    branch: String,
    boiler: u32,
}

struct Pocket {
    tenths: u32,
}

impl Machine for Bruna {
    fn name(&self) -> String {
        format!("Bruna ({})", self.branch)
    }

    fn degrees(&self) -> u32 {
        self.boiler
    }
}

impl Machine for Pocket {
    fn name(&self) -> String {
        String::from("Pocket")
    }

    fn degrees(&self) -> u32 {
        self.tenths / 10
    }
}

fn show(machine: &impl Machine) {
    println!("{:<18} {} °C", machine.name(), machine.degrees());
}

fn main() {
    show(&Bruna { branch: String::from("station"), boiler: 92 });
    show(&Pocket { tenths: 885 });
}
```

```text
Bruna (station)    92 °C
Pocket             88 °C
```

1. `trait Machine { ... }` describes an **ability**: whoever is a `Machine` can say its name and its temperature. There is no code in it, only the form of the methods. It is the socket on the wall.
2. `impl Machine for Bruna { ... }` is the plug: this is how **Bruna** does it. The small machine measures in tenths, so it divides.
3. `machine: &impl Machine` means: "give me a reference to **anything** that is a `Machine`". `show` exists only once in your code.

For the fourth machine, one `impl` block is enough. `show` stays as it is.

You have already used traits without calling them so: `Display`, `Debug`, `Clone`, `PartialEq`, `Error`. `derive` simply writes the `impl` block for you.

```scene
title One socket, many plugs
s gear 50,0.7 "trait Machine" "name(), degrees()"
f chart 100,0.7 "show()" "needs a Machine"
a gear 0,0 "Bruna" "measures in degrees"
b gear 0,1.4 "Pocket" "measures in tenths"
a -- s
b -- s
s -- f
step `show` only knows the trait. It has never heard of Bruna. | f>s "name()? degrees()?" blue | hi s
step Bruna answers in her way. | a>s "92" green | hi a
step The small machine calculates first. For `show`, there is no difference. | b>s "885 / 10 = 88" green | hi b
```

### One function for many types

The second half of the idea are the **generics**: placeholders for types. Take a function that finds the largest number. For `i32`, `f64` and `char`, you would have to write it three times. Instead:

```rust
fn largest<T: PartialOrd + Copy>(list: &[T]) -> Option<T> {
    let mut best = *list.first()?;
    for item in list {
        if *item > best {
            best = *item;
        }
    }
    Some(best)
}

fn main() {
    println!("{:?}", largest(&[3, 9, 4]));
    println!("{:?}", largest(&[2.5, 0.5]));
    println!("{:?}", largest(&['b', 'z', 'a']));
    println!("{:?}", largest::<u8>(&[]));
}
```

```text
Some(9)
Some(2.5)
Some('z')
None
```

- `<T: ...>` behind the name declares a placeholder `T`. It means "some type, but the same one everywhere".
- `T: PartialOrd + Copy` is the condition: `T` must be comparable **and** copyable. This is a **bound**. Without it, the compiler refuses `>`, because not every type can be compared.
- `largest::<u8>` sets `T` by hand. It is necessary only if the compiler cannot find out by itself, as with an empty list.

:::tip[First visit?]
`trait`, `impl Trait for Type`, `<T: Bound>`: with these three, you can do the lab. "Associated types" and "The orphan rule" can wait until you meet them.
:::

## Why this matters

Until 2022, Go had no generics. For each type of number, there was a separate function to find the larger one, or one gave up the types and used `interface{}`. It was the most wanted change of the language for ten years. C++ has generics since 1990, and is known for error messages of several pages, because the conditions were not written down anywhere.

Rust connects both: placeholders, **and** written conditions. The function says what it needs. If something is missing, the message stands at the place of the call and names the missing ability.

## Objectives

After this page you can:

- define a trait and implement it for several types
- write methods with a default
- write generic functions, structs and methods with bounds
- choose between `impl Trait`, `<T: Trait>` and `where`
- read and write associated types and constants
- use supertraits, blanket implementations and extension traits
- explain the orphan rule and the way around it
- say what monomorphisation costs

## Prerequisites

- [Structs and methods](/programming/rust/11-structs/)
- [Collections](/programming/rust/16-collections/)

## Mental model

```mermaid
flowchart LR
  subgraph D["Types: what it is"]
    B[Bruna]
    P[Pocket]
    S[Simulated]
  end
  subgraph T["Traits: what it can do"]
    M[Machine]
    DI[Display]
  end
  subgraph F["Functions: what they need"]
    F1["show(impl Machine)"]
    F2["log(T: Machine + Display)"]
  end
  B --> M
  P --> M
  S --> M
  B --> DI
  M --> F1
  M --> F2
  DI --> F2
```

A trait is a **job advertisement**: "wanted: somebody who can say `name()` and `degrees()`". It does not matter where the person comes from. Types apply with an `impl` block. Functions hire whoever has the necessary papers.

## In depth

### Methods with a default

A trait may already bring code along. Then an implementation need not write it:

```rust
trait Machine {
    fn name(&self) -> String;
    fn degrees(&self) -> u32;

    fn is_ready(&self) -> bool {
        (88..=96).contains(&self.degrees())
    }

    fn status(&self) -> String {
        let word = if self.is_ready() { "ready" } else { "please wait" };
        format!("{}: {word}", self.name())
    }
}

struct Bruna;
struct Boiler(u32);

impl Machine for Bruna {
    fn name(&self) -> String {
        String::from("Bruna")
    }
    fn degrees(&self) -> u32 {
        92
    }
}

impl Machine for Boiler {
    fn name(&self) -> String {
        String::from("Boiler")
    }
    fn degrees(&self) -> u32 {
        self.0
    }
    fn is_ready(&self) -> bool {
        self.0 >= 100
    }
}

fn main() {
    println!("{}", Bruna.status());
    println!("{}", Boiler(98).status());
    println!("{}", Boiler(100).status());
}
```

```text
Bruna: ready
Boiler: please wait
Boiler: ready
```

Two methods are the duty, and two come for free. `Boiler` replaces one of them. The trait `Iterator` of the standard library works exactly like this: you write **one** method, `next`, and get more than 70 for it.

### Three ways to write the same condition

```rust
use std::fmt::{Debug, Display};

fn a(x: impl Display) -> String {
    format!("<{x}>")
}

fn b<T: Display>(x: T) -> String {
    format!("<{x}>")
}

fn c<T, U>(x: T, y: U) -> String
where
    T: Display + Clone,
    U: Debug,
{
    format!("<{} {y:?}>", x.clone())
}

fn main() {
    println!("{} {} {}", a(1), b("two"), c('3', [4]));
}
```

```text
<1> <two> <3 [4]>
```

| Form | When |
| --- | --- |
| `x: impl Trait` | Short and simple. The standard for one parameter |
| `<T: Trait>(x: T, y: T)` | If you need the **name**: both of the same type, or `Vec<T>`, or in the result |
| `where` | If there are many conditions. Same meaning, easier to read |

As a **result**, `impl Trait` has another meaning: "I give you one certain type, but I only tell you what it can do":

```rust
fn even_numbers(limit: u32) -> impl Iterator<Item = u32> {
    (0..limit).filter(|n| n % 2 == 0)
}

fn main() {
    println!("{:?}", even_numbers(9).collect::<Vec<_>>());
}
```

```text
[0, 2, 4, 6, 8]
```

The true type here is a long, unspeakable `Filter<Range<u32>, ...>`. The caller does not need to know it, and you may change it later.

### Generic structs

```rust
use std::fmt::Display;

#[derive(Debug, Clone, PartialEq)]
struct Reading<T> {
    sensor: &'static str,
    value: T,
}

impl<T> Reading<T> {
    fn new(sensor: &'static str, value: T) -> Self {
        Self { sensor, value }
    }

    fn map<U>(self, f: impl Fn(T) -> U) -> Reading<U> {
        Reading { sensor: self.sensor, value: f(self.value) }
    }
}

impl<T: Display> Reading<T> {
    fn line(&self) -> String {
        format!("{}={}", self.sensor, self.value)
    }
}

impl Reading<f64> {
    fn rounded(&self) -> i64 {
        self.value.round() as i64
    }
}

fn main() {
    let water = Reading::new("water", 91.7);
    println!("{} {}", water.line(), water.rounded());
    println!("{}", water.map(|c| format!("{:.1} °F", c * 1.8 + 32.0)).line());
    println!("{:?}", Reading::new("list", vec![1, 2]));
}
```

```text
water=91.7 92
water=197.1 °F
Reading { sensor: "list", value: [1, 2] }
```

- `struct Reading<T>`: the type has a hole. `Reading<f64>` and `Reading<String>` are two different types.
- `impl<T> Reading<T>`: methods for **every** `T`. The first `<T>` declares the placeholder, the second uses it.
- `impl<T: Display> Reading<T>`: these methods exist only if `T` can be printed. A `Reading<Vec<i32>>` has no `line`.
- `impl Reading<f64>`: only for this one type.
- `f: impl Fn(T) -> U` takes a function as a parameter. The page about closures explains it.

### What the compiler makes of it

```scene
title Monomorphisation: one text, several programs
s file 0,1 "largest<T>" "your code"
c gear 50,1 "Compiler" ""
a run 100,0 "largest_i32" "machine code"
b run 100,1 "largest_f64" "machine code"
d run 100,2 "largest_char" "machine code"
s -- c
c -- a
c -- b
c -- d
step You wrote the function once. | s>c "largest<T>" blue | hi s
step For each type with which it is called, the compiler writes an own version. | c>a "T = i32" green ; c>b "T = f64" green ; c>d "T = char" green | hi c
step At run time, there is no `T` any more, no table and no question. Each call goes directly to the right code. | | hi a,b,d
```

This is called **monomorphisation** ("making it have one form"). It is as quick as code written by hand. The price: longer compile times and a larger program. If a large generic function is used with fifty types, there are fifty copies. The usual cure: a small generic shell, and inside a normal function. The standard library does this too:

```rust norun
pub fn read(path: impl AsRef<Path>) -> io::Result<Vec<u8>> {
    fn inner(path: &Path) -> io::Result<Vec<u8>> {
        // the real, long work, exists only once
    }
    inner(path.as_ref())
}
```

### When a bound is missing

```rust fails
struct Order {
    cups: u32,
}

fn print_all<T: std::fmt::Display>(items: &[T]) {
    for item in items {
        println!("{item}");
    }
}

fn main() {
    let orders = [Order { cups: 2 }];
    println!("{}", orders[0].cups);
    print_all(&orders);
}
```

```text
error[E0277]: `Order` doesn't implement `std::fmt::Display`
  --> src/main.rs:14:15
   |
14 |     print_all(&orders);
   |     --------- ^^^^^^^ unsatisfied trait bound
   |     |
   |     required by a bound introduced by this call
   |
help: the trait `std::fmt::Display` is not implemented for `Order`
  --> src/main.rs:1:1
   |
 1 | struct Order {
   | ^^^^^^^^^^^^
note: required by a bound in `print_all`
  --> src/main.rs:5:17
   |
 5 | fn print_all<T: std::fmt::Display>(items: &[T]) {
   |                 ^^^^^^^^^^^^^^^^^ required by this bound in `print_all`

For more information about this error, try `rustc --explain E0277`.
error: could not compile `traits` (bin "traits") due to 1 previous error
```

Read such messages in this order: **which type** (`Order`), **which trait** (`Display`), **who demands it** (`print_all`). Then there are two solutions: give the type the ability, or demand less.

### Associated types

Some traits have a type as a part:

```rust
trait Sensor {
    type Value: std::fmt::Debug;
    const UNIT: &'static str;

    fn read(&mut self) -> Self::Value;
}

struct Thermometer {
    now: f64,
}

struct WaterLevel;

impl Sensor for Thermometer {
    type Value = f64;
    const UNIT: &'static str = "°C";

    fn read(&mut self) -> f64 {
        self.now += 0.5;
        self.now
    }
}

impl Sensor for WaterLevel {
    type Value = bool;
    const UNIT: &'static str = "tank filled";

    fn read(&mut self) -> bool {
        true
    }
}

fn twice<S: Sensor>(mut sensor: S) -> Vec<S::Value> {
    let result = vec![sensor.read(), sensor.read()];
    println!("{result:?} {}", S::UNIT);
    result
}

fn main() {
    let sum: f64 = twice(Thermometer { now: 90.0 }).iter().sum();
    println!("{sum}");
    twice(WaterLevel);
}
```

```text
[90.5, 91.0] °C
181.5
[true, true] tank filled
```

`type Value;` says: "each sensor decides **once** what kind of value it gives". You read `S::Value` as "the value type of S". The best-known example is `Iterator` with its `type Item`.

**Associated type or generic parameter?** One question decides: can a type implement the trait **several times**? A `String` can be extended by single letters and by pieces of text (`text.extend(['a', 'b'])`, `text.extend(["ab", "cd"])`). So it has `Extend<char>` **and** `Extend<&str>`: a parameter. An iterator over a list gives **one** kind of element: an associated type.

### Traits that build upon each other

```rust
use std::fmt::Display;

trait Item: Display {
    fn cents(&self) -> u32;

    fn receipt(&self) -> String {
        format!("{self:<12}{:>6}", self.cents())
    }
}

struct Drink(&'static str, u32);

impl Display for Drink {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.pad(self.0)
    }
}

impl Item for Drink {
    fn cents(&self) -> u32 {
        self.1
    }
}

fn main() {
    println!("{}", Drink("Latte", 420).receipt());
}
```

```text
Latte          420
```

`trait Item: Display` means: "whoever wants to be an `Item` must be able to do `Display`, too". `Display` is the **supertrait**. This is not inheritance, only a second line in the job advertisement. (`f.pad(text)` prints a text and respects the width, such as `<12`. `write!` would ignore it.)

### Give others a new ability

You may implement **your** trait for foreign types, even for `str` and numbers:

```rust
trait Excited {
    fn excited(&self) -> String;
}

impl<T: std::fmt::Display> Excited for T {
    fn excited(&self) -> String {
        format!("{self}!")
    }
}

fn main() {
    println!("{} {} {}", "coffee".excited(), 3.excited(), 'x'.excited());
}
```

```text
coffee! 3! x!
```

- A trait that adds methods to foreign types is an **extension trait**. Many crates work like this. If a method that stands in the documentation "does not exist", the line `use thecrate::TheTrait;` is usually missing. A trait must be in view, so that its methods work.
- `impl<T: Display> Excited for T` is a **blanket implementation**: for everybody who can do `Display`, at once. That is how everything with `Display` gets its `to_string()`.

### The orphan rule

```rust fails
use std::fmt;

impl fmt::Display for Vec<u32> {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{} numbers", self.len())
    }
}

fn main() {
    println!("{}", vec![1u32, 2]);
}
```

```text
error[E0117]: only traits defined in the current crate can be implemented for types defined outside of the crate
 --> src/main.rs:3:1
  |
3 | impl fmt::Display for Vec<u32> {
  | ^^^^^^^^^^^^^^^^^^^^^^--------
  |                       |
  |                       `Vec` is not defined in the current crate
  |
  = note: impl doesn't have any local type before any uncovered type parameters
  = note: for more information see https://doc.rust-lang.org/reference/items/implementations.html#orphan-rules
  = note: define and implement a trait or new type instead

For more information about this error, try `rustc --explain E0117`.
error: could not compile `traits` (bin "traits") due to 1 previous error
```

The rule: **the trait or the type must be yours.** Here, both come from the standard library. The reason: if two crates both wrote such an implementation, nobody could say which one is valid. A program that uses both could not be built.

The way around it is the newtype: `struct Numbers(Vec<u32>);`. It is yours, and you may do with it what you want.

### Traits you should know

| Trait | Gives | How |
| --- | --- | --- |
| `Debug`, `Display` | Printing | `derive`, by hand |
| `Clone`, `Copy` | Copying | `derive` |
| `PartialEq`, `Eq`, `PartialOrd`, `Ord`, `Hash` | Comparing, sorting, being a key | `derive` |
| `Default` | A start value | `derive` |
| `From`, `Into`, `TryFrom` | Converting | By hand, next page |
| `FromStr` | `"...".parse()` for your type | By hand |
| `Iterator`, `IntoIterator` | `for` loops and chains | By hand |
| `Add`, `Index`, `Deref`, `Drop` | Operators, `[ ]`, `*`, tidying up | By hand |
| `Read`, `Write` | Files, networks, memory in the same way | Already there |
| `Send`, `Sync` | May go to other threads | Automatically |

`FromStr` is a nice example of how you join in with the world of others:

```rust
use std::str::FromStr;

#[derive(Debug, PartialEq)]
struct Time {
    hour: u32,
    minute: u32,
}

impl FromStr for Time {
    type Err = String;

    fn from_str(text: &str) -> Result<Self, Self::Err> {
        let problem = || format!("{text:?} is not a time such as 09:30");
        let (h, m) = text.split_once(':').ok_or_else(problem)?;
        let hour = h.parse().map_err(|_| problem())?;
        let minute = m.parse().map_err(|_| problem())?;
        if hour > 23 || minute > 59 {
            return Err(problem());
        }
        Ok(Self { hour, minute })
    }
}

fn main() {
    let open: Result<Time, String> = "09:30".parse();
    println!("{open:?}");
    println!("{:?}", "25:00".parse::<Time>());
}
```

```text
Ok(Time { hour: 9, minute: 30 })
Err("\"25:00\" is not a time such as 09:30")
```

(`problem` is a closure in a variable. It only looks at `text`, so it is `Copy`, like every `&`. That's why it can be given to `ok_or_else` and still be called afterwards.)

The trait `Into` is useful as a condition. `T: Into<f64>` means "everything that can be turned into an `f64` without a loss", and `into()` does it:

```rust
fn half<T: Into<f64>>(number: T) -> f64 {
    let number: f64 = number.into();
    number / 2.0
}

fn main() {
    println!("{} {} {}", half(7_u32), half(7_u8), half(1.5_f32));
}
```

```text
3.5 3.5 0.75
```

### A trait as a gap for tests

This is what traits are used for most often in real programs: put a wall between your logic and the outside world.

```rust
trait Clock {
    fn hour(&self) -> u32;
}

struct SystemClock;

impl Clock for SystemClock {
    fn hour(&self) -> u32 {
        let seconds = std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .map_or(0, |d| d.as_secs());
        (seconds / 3600 % 24) as u32
    }
}

struct FixedClock(u32);

impl Clock for FixedClock {
    fn hour(&self) -> u32 {
        self.0
    }
}

fn greeting(clock: &impl Clock) -> &'static str {
    match clock.hour() {
        5..=10 => "Good morning",
        11..=17 => "Hello",
        _ => "We are closed",
    }
}

fn main() {
    println!("{} {}", greeting(&FixedClock(9)), greeting(&FixedClock(23)));
    println!("{}", !greeting(&SystemClock).is_empty());
}
```

```text
Good morning We are closed
true
```

`greeting` can be tested for every hour, without waiting. The real clock is used only in the finished program. The same works for networks, databases and random numbers.

And how do you write such a test? In the same file, at the end:

```rust
fn greeting(hour: u32) -> &'static str {
    match hour {
        5..=10 => "Good morning",
        11..=17 => "Hello",
        _ => "We are closed",
    }
}

fn main() {
    println!("{}", greeting(9));
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn at_night_we_are_closed() {
        assert_eq!(greeting(23), "We are closed");
        assert_eq!(greeting(0), "We are closed");
    }
}
```

```bash
cargo test -q
```

```text

running 1 test
.
test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
```

- `#[test]` marks a function that `cargo test` runs. If it panics, the test has failed.
- `assert_eq!(a, b)` panics if both are not equal, and prints them. `assert!(condition)` does it for a condition.
- `mod tests` is a room of its own, and `use super::*;` fetches everything from the room around it.
- `#[cfg(test)]` means: "compile this only for tests". It is not part of the finished program.

This is enough for the labs. Testing has its own page in stage 4.

But do not build a trait for everything. A trait with **one** implementation and no test double is only a detour.

## Worked example

The office wants a warning if a value stays out of its limits for several measurements in a row. It should work for temperatures (`f64`), for the water level (`u32`), and for times.

**1. What do I need from the type?** Compare it with the limits: `PartialOrd`. Print it in the warning: `Display`. Keep the limits: ownership, so no more conditions.

**2. Demand not more than that.** No `Copy`, no `Default`. The fewer conditions, the more types fit.

```rust
use std::fmt::Display;
use std::ops::RangeInclusive;

struct Alarm<T> {
    good: RangeInclusive<T>,
    allowed: u32,
    bad_in_a_row: u32,
}

impl<T: PartialOrd + Display> Alarm<T> {
    fn new(good: RangeInclusive<T>, allowed: u32) -> Self {
        Self { good, allowed, bad_in_a_row: 0 }
    }

    /// Takes one measurement. Gives a warning exactly once for each series.
    fn check(&mut self, value: T) -> Option<String> {
        if self.good.contains(&value) {
            self.bad_in_a_row = 0;
            return None;
        }
        self.bad_in_a_row += 1;
        (self.bad_in_a_row == self.allowed).then(|| {
            let (low, high) = (self.good.start(), self.good.end());
            format!("{value} is out of {low} to {high}, {} times in a row", self.allowed)
        })
    }
}

fn run<T: PartialOrd + Display>(mut alarm: Alarm<T>, values: impl IntoIterator<Item = T>) {
    for value in values {
        if let Some(text) = alarm.check(value) {
            println!("{text}");
        }
    }
}

fn main() {
    run(Alarm::new(88.0..=96.0, 2), [92.0, 97.1, 91.0, 98.2, 99.5, 99.9, 92.0]);
    run(Alarm::new(20..=100, 3), [15, 14, 30, 12, 11, 9]);
    run(Alarm::new("08:00"..="20:00", 1), ["09:15", "07:59", "12:00"]);
}
```

```text
99.5 is out of 88 to 96, 2 times in a row
9 is out of 20 to 100, 3 times in a row
07:59 is out of 08:00 to 20:00, 1 times in a row
```

In `check` stands `(condition).then(|| ...)`. This `then` belongs to `bool`: if the condition is true, it calls the closure and gives `Some(result)`, otherwise `None`. (It is not the `then` of sorting.)

**3. `values: impl IntoIterator<Item = T>`** takes everything over which a `for` can walk: an array, a `Vec`, a range, a file. Such a parameter costs nothing and makes the function friendly.

**What you should remember:** write the function first for one concrete type. When it works, ask: what do I really need from this type? These are the bounds.

## Demo lab

1. `./17-traits/setup.sh`, then `cd ~/rust-labs/17-traits`.
2. The cash desk knows three ways of discount: a fixed amount, a percentage, and "the third one is free". `TASK.md` has the rules.
3. Write a trait `Discount` with the method `apply(&self, cents: &[u32]) -> u32`. Implement it for three types.
4. Write one function `receipt(items: &[u32], discount: &impl Discount) -> String`.
5. Then a fourth one: `Both<A, B>`, which tries two discounts and takes the better one for the guest. It works for **any** two discounts, also for a `Both` in a `Both`. Which bounds do you need?
6. Run the tests with `cargo test`. They stand at the end of `src/main.rs`.
7. `cargo run -q | diff - expected.txt && echo "Same!"`
8. `./17-traits/teardown.sh`

## Exercises

**Recall**

1. What is the difference between a trait and a struct?
2. What does the bound in `<T: Display + Clone>` say?
3. What is a blanket implementation? Name one of the standard library.

**Apply**

4. Write a trait `Area` with `area(&self) -> f64`, for a circle and a rectangle, and a function `total(shapes: &[impl Area]) -> f64`.
5. Write a generic function `fn swap_pair<A, B>(pair: (A, B)) -> (B, A)`.
6. Write a struct `Stack<T>` with `push`, `pop` and `len`. Give it a method `print` only for printable `T`.

**Troubleshoot**

7. `error[E0369]: binary operation == cannot be applied to type T`. What is missing?
8. `error[E0599]: no method named write_all found`. The documentation shows it for `File`. What is missing?
9. `error[E0282]: type annotations needed` at `let x = "5".parse().unwrap();`. Give two solutions.

**Design**

10. You store orders in a database, later perhaps in a file. Which trait do you write, and which methods does it have? What is the test version?
11. A colleague writes `fn send<T: Display + Debug + Clone + Default + Send + Sync>(x: T)` "to be on the safe side". What do you say?
12. `fn parse<T: AsRef<str>>(x: T)` is large and is called with `&str`, `String` and `&String`. The program becomes large. What do you do?

<details>
<summary>Solutions</summary>

1. A struct says what something **is**, its data. A trait says what something **can do**.
2. The type must be printable and clonable.
3. An implementation for all types that fulfil a condition. `ToString` for everything with `Display`; `Into` for everything with `From`.
4. and 5. and 6.

   ```rust
   use std::fmt::Display;

   trait Area {
       fn area(&self) -> f64;
   }

   struct Rect(f64, f64);

   impl Area for Rect {
       fn area(&self) -> f64 {
           self.0 * self.1
       }
   }

   struct Circle(f64);

   impl Area for Circle {
       fn area(&self) -> f64 {
           std::f64::consts::PI * self.0 * self.0
       }
   }

   fn total(shapes: &[impl Area]) -> f64 {
       shapes.iter().map(|s| s.area()).sum()
   }

   fn swap_pair<A, B>(pair: (A, B)) -> (B, A) {
       (pair.1, pair.0)
   }

   struct Stack<T> {
       items: Vec<T>,
   }

   impl<T> Stack<T> {
       fn new() -> Self {
           Self { items: Vec::new() }
       }
       fn push(&mut self, item: T) {
           self.items.push(item);
       }
       fn pop(&mut self) -> Option<T> {
           self.items.pop()
       }
       fn len(&self) -> usize {
           self.items.len()
       }
   }

   impl<T: Display> Stack<T> {
       fn print(&self) {
           for item in &self.items {
               print!("[{item}] ");
           }
           println!();
       }
   }

   fn main() {
       println!("{} {:.3}", total(&[Rect(2.0, 3.0), Rect(1.0, 1.0)]), total(&[Circle(1.0)]));
       println!("{:?}", swap_pair((1, "one")));
       let mut stack = Stack::new();
       stack.push("a");
       stack.push("b");
       stack.print();
       println!("{:?} {}", stack.pop(), stack.len());
   }
   ```

   ```text
   7 3.142
   ("one", 1)
   [a] [b] 
   Some("b") 1
   ```

   (`&[impl Area]` takes a list of **one** type. Circles and rectangles mixed need the next page.)
7. The bound `T: PartialEq`.
8. `use std::io::Write;`. The method belongs to a trait, and the trait must be in view.
9. `let x: u32 = ...` or `.parse::<u32>()`.
10. `trait OrderStore { fn save(&mut self, order: &Order) -> Result<(), StoreError>; fn find(&self, id: OrderId) -> Result<Option<Order>, StoreError>; }`. The methods speak of orders, not of tables or files. Test version: a struct with a `HashMap`.
11. Only demand what the function uses. Each additional bound excludes types without need, and every caller must pass it on.
12. A small generic shell that calls `x.as_ref()` and then a normal function with `&str`.

</details>

## Break-fix scenario

Time limit: 20 minutes. `./17-traits/break.sh`, then `~/rust-labs/17-traits-broken`.

**The message:** "I wanted to make our statistics generic. It worked for `f64`. Now nothing compiles any more, and I have only made it more general!"

<details>
<summary>Solution</summary>

1. Take the messages one after another, always the first one. It is `Display for Vec<T>`: the orphan rule. The solution is a newtype, `struct Row<T>(Vec<T>);`, with `impl<T: Display> Display for Row<T>`.
2. Only then do the next messages appear. `binary operation > cannot be applied to type T`: the bound `PartialOrd` is missing.
3. `cannot move out of *item`: it was a copy before, because `f64` is `Copy`. Either demand `Copy`, or work with references. For a statistic with numbers, `Copy` is right.
4. `mean` needs a sum and a division. For it, `T: Into<f64>` is the simplest condition: whatever can be turned into an `f64` can have a mean value. The line then is: `let sum: f64 = items.iter().map(|item| (*item).into()).sum();`
5. Do it one function at a time, and run `cargo check` in between. "Everything generic at once" is the real mistake in this scenario.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which keyword describes an ability that several types can have? Type it.
= trait
! `trait Machine { fn degrees(&self) -> u32; }`

? How does the block begin in which `Bruna` gets the ability `Machine`? Type the line without the bracket.
~ impl Machine for Bruna
! First the trait, then the type.

? What is `T: PartialOrd` in `fn largest<T: PartialOrd>(...)`?
- The name of a variable
+ A condition for the type
- A conversion
! It is called a bound.

? What does the compiler do with a generic function that is called with `i32` and with `f64`?
+ It makes two versions
- It makes one version that asks for the type at run time
- It turns both into `f64`
! Monomorphisation.

? What is the price of this?
- Slower calls
+ Longer compile times and a larger program
- More memory for each value
! At run time, nothing is lost.

? You want to implement `Display` for `Vec<u32>`. Why is it forbidden?
- `Vec` cannot be printed
+ Neither the trait nor the type is yours
- `Display` is private
! The orphan rule. A newtype helps.

? A method that stands in the documentation is not found. What is missing most often?
+ The `use` for the trait
- The `pub`
- A `clone()`
! Methods of a trait work only if the trait is in view.

? Which trait makes `"09:30".parse::<Time>()` possible? Type its name.
= FromStr
! It has the associated type `Err`.

? What does `fn f() -> impl Iterator<Item = u32>` promise?
- Any type that the caller wants
+ One certain type that is an iterator over `u32`
- A list
! The function chooses, not the caller.

? When is an associated type right, and not a generic parameter?
- Always
+ When each type has only one sensible answer
- When the type is a number
! An iterator has exactly one `Item`.
```

## Common mistakes

- **Generic from the beginning.** First concrete, and generic when the second case comes.
- **Bounds on the struct:** `struct Alarm<T: Display>`. Then every line that mentions the struct needs the bound. Put it on the `impl` block.
- **A trait for each struct,** as in Java with its `IOrderService`. A trait needs a second implementation, or a test that needs one.
- **Forgotten `use`** for a trait.
- **`impl Trait` in two parameters** and expecting the same type: `fn f(a: impl Display, b: impl Display)` allows two different ones.
- **`T: Clone` only to silence the compiler.** Try `&T` first.

## In production

- **The error messages of large crates** (axum, sqlx, diesel) are long, because many bounds hang together. Search for the lines `required by a bound in` and `the trait ... is not implemented for`, the rest is the way there.
- **`#[diagnostic::on_unimplemented(message = "...")]`** above your own trait gives a message in your words, if somebody forgets to implement it.
- **Compile time:** `cargo llvm-lines` shows which generic functions were copied most often.
- **Sealed traits:** a public trait that nobody else may implement gets a private supertrait. Then you can add methods later without breaking others.

## The same idea in other languages

| | Rust | [Python](/programming/python/16-type-hints/) | [Go](/programming/go/10-interfaces/) |
| --- | --- | --- | --- |
| Shared ability | `trait` | `Protocol`, or an abstract class | `interface` |
| Declared explicitly? | Yes, `impl T for X` | No, for `Protocol` | No, the methods are enough |
| Default methods | Yes | In abstract classes | No |
| For foreign types | Yes, with your own trait | Hardly | No |
| Placeholders for types | `<T: Bound>` | `[T: Bound]`, only for the type checker | `[T Constraint]` |
| At run time | One version for each type | No difference, types are not checked | Partly shared versions |

In Python, one says "if it walks like a duck": a missing method is noticed when it is called. In Go, a type fits by itself if its methods fit. In Rust, you say it on purpose. It is one line more, but nobody becomes a duck by accident.

## Oral questions

1. *What is a trait? Explain it with the socket.* ([An ability with a name](#an-ability-with-a-name))
2. *How does Rust make generic code quick, and what does it cost?* ([What the compiler makes of it](#what-the-compiler-makes-of-it))
3. *What does `impl Trait` mean as a parameter, and what as a result?* ([Three ways](#three-ways-to-write-the-same-condition))
4. *Why does the orphan rule exist?* ([The orphan rule](#the-orphan-rule))
5. *How does a trait make code testable?* ([A trait as a gap for tests](#a-trait-as-a-gap-for-tests))

## Cheat sheet

| Want | Write |
| --- | --- |
| Ability | `trait Named { fn name(&self) -> String; }` |
| Plug | `impl Named for Drink { ... }` |
| Parameter | `fn show(x: &impl Named)` |
| Same type twice | `fn larger<T: PartialOrd>(a: T, b: T) -> T` |
| Many conditions | `where T: Display + Clone, U: Debug` |
| Generic type | `struct Reading<T> { value: T }` |
| Its methods | `impl<T> Reading<T> { ... }` |
| Own part type | `type Item;`, used as `S::Item` |
| Needs another trait | `trait Item: Display { ... }` |
| For all | `impl<T: Display> Excited for T { ... }` |
| Everything a `for` accepts | `x: impl IntoIterator<Item = T>` |

## Primary sources

- [The Rust Programming Language, chapter 10: generic types, traits, lifetimes](https://doc.rust-lang.org/book/ch10-00-generics.html)
- [The Rust Reference: traits](https://doc.rust-lang.org/reference/items/traits.html) and [implementations, with the orphan rules](https://doc.rust-lang.org/reference/items/implementations.html)
- [Rust API Guidelines](https://rust-lang.github.io/api-guidelines/interoperability.html): which traits a good type should have

```next
win One function for every machine, also for those that Mira has not even bought yet.
hook But now Lena wants **one list** with all machines of all branches: Bruna, Pocket and Boiler mixed. `Vec<T>` can only hold one `T`. The solution needs three letters, and a small hidden table.
/programming/rust/18-trait-objects/ | Trait objects and conversions
```
