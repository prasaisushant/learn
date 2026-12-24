---
title: Designing an interface
description: Newtypes, enums instead of bool, checked construction, builders, states as types, sealed traits, and versions that do not break other people's programs.
sidebar:
  label: Designing an interface
  order: 26
---

*Tested with Rust 1.100.1 (edition 2024). Time: about 80 minutes with the lab.*

```story
"Forty guests have paid for tea and got a Mocha", says Ben. He has not slept much.
Lena looks at the line that he changed yesterday: `order(4, 12, true, false)`. "What does the 4 mean? The table, or the number of cups?"
"The table. No, wait..."
Zoë takes a plug out of her bag, and tries to push it the wrong way round into the socket. It does not fit. "Nobody reads a manual for a plug", she says. "It is built so that it only goes in the right way. Build your function like that."
```

```guess
? A function takes the table and the number of cups, both as `u32`. Somebody swaps them. Who notices it?
- The compiler
- Clippy
- The tests, for sure
+ The guest
! For the compiler, both are numbers. You must tell it that they are **different things**. This costs one line per thing, and nothing at all while the program runs.
```

## The basics first

### Two numbers are not the same thing

Here is Ben's mistake:

```bash
cargo new design -q
cd design
```

```rust title="src/main.rs"
fn order(table: u32, cups: u32) {
    println!("{cups} cups for table {table}");
}

fn main() {
    let table = 4;
    let cups = 12;
    order(cups, table);
}
```

```bash
cargo run -q
```

```text
4 cups for table 12
```

No error, no warning, wrong order. Now we give each thing a type of its own. A struct with only one field is enough. It is called a **newtype**:

```rust fails title="src/main.rs"
struct Table(u32);
struct Cups(u32);

fn order(table: Table, cups: Cups) {
    println!("{} cups for table {}", cups.0, table.0);
}

fn main() {
    let table = Table(4);
    let cups = Cups(12);
    order(cups, table);
}
```

```bash
cargo check 2>&1 | head -n 22
```

```text title="Example run"
    Checking design v0.1.0 (/home/mira/rust/design)
error[E0308]: arguments to this function are incorrect
  --> src/main.rs:11:5
   |
11 |     order(cups, table);
   |     ^^^^^ ----  ----- expected `Cups`, found `Table`
   |           |
   |           expected `Table`, found `Cups`
   |
note: function defined here
  --> src/main.rs:4:4
   |
 4 | fn order(table: Table, cups: Cups) {
   |    ^^^^^
help: swap these arguments
   |
11 -     order(cups, table);
11 +     order(table, cups);
   |

For more information about this error, try `rustc --explain E0308`.
error: could not compile `design` (bin "design") due to 1 previous error
```

The compiler even says what to do: `help: swap these arguments`. In the finished program, `Table(4)` is exactly as large and as quick as `4`. The name exists only while compiling.

### true, false, and what?

What does this line order?

```rust norun
coffee("Latte", true, false);
```

Nobody can tell without looking it up. An enum with two variants says it by itself:

```rust title="src/main.rs"
#[derive(Clone, Copy, PartialEq)]
enum Milk {
    Cow,
    Oat,
}

#[derive(Clone, Copy, PartialEq)]
enum Place {
    Here,
    ToGo,
}

fn coffee(name: &str, milk: Milk, place: Place) {
    let milk = if milk == Milk::Oat { " with oat milk" } else { "" };
    let place = if place == Place::ToGo { ", to go" } else { "" };
    println!("{name}{milk}{place}");
}

fn main() {
    coffee("Latte", Milk::Oat, Place::Here);
    coffee("Tea", Milk::Cow, Place::ToGo);
}
```

```bash
cargo run -q
```

```text
Latte with oat milk
Tea, to go
```

And when soy milk comes, you add a variant, and the compiler shows you all places with a `match` that must think about it. A `bool` has no room for a third one.

:::tip[First visit?]
Newtypes for things that must not be swapped, and enums instead of `bool`: these two alone prevent most mistakes. Then read "Check once, at the door". Builders and states as types you will first meet in libraries, and later build yourself.
:::

## Why this matters

In September 1999, the space probe *Mars Climate Orbiter* arrived at Mars after nine months, came far too low, and was lost. One program gave a value in pound-force seconds, the other one expected newton seconds. Both were simply numbers. Cost of the mission: several hundred million dollars.

A type `Newtons` and a type `PoundForce` would not have been compiled together. You can buy this protection for one line.

## Objectives

After this page you can:

- make things that must not be mixed different types
- build types whose values are always valid
- write a builder for things with many settings
- put the state of a thing into its type
- choose arguments and results so that callers have it easy
- judge whether a change breaks other people's programs, and which version number it needs

## Prerequisites

- [Traits and generics](/programming/rust/17-traits/), [Errors](/programming/rust/15-errors/)
- [Modules, crates and workspaces](/programming/rust/23-modules/): visibility and versions

## Mental model

```scene
title When is a mistake noticed?
a laptop 0,0 "Typing" "seconds"
b bell 25,0 "Test" "minutes"
c gear 50,0 "Start" "hours"
d server 75,0 "Running" "at night"
e person 100,0 "Customer" "too late"
x bad 0,2 "Mistake" ""
a -- b
b -- c
c -- d
d -- e
x -- a
step Each mistake is found at some time. The further to the right, the more it costs. |  | e
step Two `u32` swapped: nothing stops it. It goes through to the customer. | x>a; a>b; b>c; c>d; d>e "wrong coffee" red | e
step With a newtype, it does not get past the first station. | x>a "expected Table, found Cups" green | a
step A value that comes from outside cannot be known by the compiler. But it can be checked at the door, once. | x>a; a>b; b>c "0 cups are not allowed" orange | c
step Good design moves mistakes to the left. |  | a,b
```

The rule for this whole page: **make wrong things impossible to write.** What cannot be made impossible should be checked at one single place.

## In depth

### Check once, at the door

An order has 1 to 50 cups. Where do you check it? In each function that gets the number? Then you forget it in one. Better: a type that can **only** be created with a valid value.

```rust title="src/main.rs"
mod cups {
    /// Number of cups in an order, always from 1 to 50.
    #[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
    pub struct Cups(u8);

    #[derive(Debug, PartialEq)]
    pub struct OutOfRange(pub u32);

    impl TryFrom<u32> for Cups {
        type Error = OutOfRange;

        fn try_from(number: u32) -> Result<Self, OutOfRange> {
            match u8::try_from(number) {
                Ok(n @ 1..=50) => Ok(Self(n)),
                _ => Err(OutOfRange(number)),
            }
        }
    }

    impl Cups {
        pub fn get(self) -> u32 {
            self.0.into()
        }
    }
}

use cups::Cups;

fn water(cups: Cups) -> u32 {
    cups.get() * 200
}

fn main() {
    for number in [0, 12, 300] {
        match Cups::try_from(number) {
            Ok(cups) => println!("{number}: {} ml of water", water(cups)),
            Err(problem) => println!("{number}: {problem:?}"),
        }
    }
}
```

```bash
cargo run -q
```

```text
0: OutOfRange(0)
12: 2400 ml of water
300: OutOfRange(300)
```

- The field in `Cups(u8)` has no `pub`. Outside of the module, nobody can write `Cups(0)`. The only way is `try_from`, and it checks.
- So `water` need not check anything. Whoever holds a `Cups` holds the **proof** that the check has taken place.
- `n @ 1..=50` in the pattern: "if it is in this range, call it `n`".

```scene
title One door, one check
w cloud 0,0.6 "Outside" "any number"
d lock 40,0.6 "try_from" "1 to 50?"
a gear 80,0 "water()" "no check"
b gear 80,1.2 "bill()" "no check"
x bad 40,1.8 "Error" ""
w -- d
d -- a
d -- b
d -- x
step The number 300 comes from a form on the internet. | w>d "300" orange | d
step The door says no, with a clear message. Nobody inside ever sees it. | d>x "OutOfRange(300)" red | x
step 12 is all right. From here on, it is no longer a number, but `Cups`. | w>d "12"; d>a "Cups(12)" green; d>b "Cups(12)" green | a,b
```

People call this **parse, don't validate**: do not ask "is this text all right?" and then hand on the text. Turn it into a type that can only be right. The standard library does the same: a `String` is always valid UTF-8, a `NonZeroU32` is never 0, an `IpAddr` is always an address.

### What a newtype should be able to do

An own type can do nothing at first. Give it only what makes sense for it:

```rust title="src/main.rs"
use std::fmt;
use std::iter::Sum;
use std::ops::{Add, Mul};

#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash, Default)]
struct Cents(u32);

impl Add for Cents {
    type Output = Self;
    fn add(self, other: Self) -> Self {
        Self(self.0 + other.0)
    }
}

impl Mul<u32> for Cents {
    type Output = Self;
    fn mul(self, times: u32) -> Self {
        Self(self.0 * times)
    }
}

impl Sum for Cents {
    fn sum<I: Iterator<Item = Self>>(iter: I) -> Self {
        iter.fold(Self::default(), Add::add)
    }
}

impl fmt::Display for Cents {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}.{:02} €", self.0 / 100, self.0 % 100)
    }
}

fn main() {
    let bill: Cents = [Cents(450) * 2, Cents(280)].into_iter().sum();
    println!("{bill}");
}
```

```bash
cargo run -q
```

```text
11.80 €
```

Money plus money: yes. Money times a number: yes. Money times money: does not exist, so there is no `impl` for it, and `bill * bill` does not compile. What you leave out is as important as what you write.

Traits that nearly every public type should have: `Debug` always, `Clone`, `PartialEq` when comparing makes sense, `Default` when there is a natural beginning, `Display` when people will read it. Your users **cannot** add them later (the orphan rule from the page about traits).

### Arguments: ask for little

```rust title="src/main.rs"
use std::path::Path;

/// Takes everything that can be seen as a path.
fn extension(file: impl AsRef<Path>) -> Option<String> {
    let extension = file.as_ref().extension()?;
    Some(extension.to_string_lossy().to_lowercase())
}

struct Guest {
    name: String,
}

impl Guest {
    /// Takes everything that can become a `String`.
    fn new(name: impl Into<String>) -> Self {
        Self { name: name.into() }
    }
}

/// Takes everything that you can loop over.
fn total(prices: impl IntoIterator<Item = u32>) -> u32 {
    prices.into_iter().sum()
}

fn main() {
    println!("{:?} {:?}", extension("Menu.TXT"), extension(String::from("notes")));
    println!("{} {}", Guest::new("Ada").name, Guest::new(String::from("Ben")).name);
    println!("{} {}", total([450, 280]), total((1..=3).map(|n| n * 100)));
}
```

```bash
cargo run -q
```

```text
Some("txt") None
Ada Ben
730 600
```

| You need | Take | Not |
| --- | --- | --- |
| To read a text | `&str` | `&String` |
| To read a list | `&[T]` | `&Vec<T>` |
| To keep a text | `String` or `impl Into<String>` | `&str` and a hidden copy |
| A file name | `impl AsRef<Path>` | `&str` |
| To go through values once | `impl IntoIterator<Item = T>` | `Vec<T>` |

The rule behind it: if you only look, borrow. If you keep it, take it. A hidden `.to_string()` inside takes away the caller's choice to give away a text that they no longer need.

Do not overdo it: each `impl` in an argument makes the messages of the compiler longer. For an internal function, `&str` is enough.

### Results: promise little

```rust norun
pub fn names(&self) -> &Vec<String>                        // promises a Vec for ever
pub fn names(&self) -> impl Iterator<Item = &str>          // promises only: you can go through it
```

With the second signature, you can switch to a `BTreeMap` later, and nobody notices.

`#[must_use]` above a function or a type warns people who throw away the result: `#[must_use = "the order is only sent with .send()"]`. `Result` already has it. That is why the compiler complains if you ignore one.

### Builders: many settings, few of them needed

A machine has twelve settings, and most people change two. A function with twelve arguments is out of the question, and Rust has no default values for arguments. The answer is a **builder**:

```rust title="src/main.rs"
use std::time::Duration;

#[derive(Debug)]
#[expect(dead_code, reason = "this example only prints it")]
struct Brewer {
    name: String,
    degrees: u8,
    timeout: Duration,
    milk: bool,
}

#[derive(Debug, PartialEq)]
enum BuildError {
    TooHot(u8),
}

#[must_use = "a builder does nothing until .build()"]
struct BrewerBuilder {
    name: String,
    degrees: u8,
    timeout: Duration,
    milk: bool,
}

impl Brewer {
    /// The name is needed, so it stands here. All else has a default.
    fn builder(name: impl Into<String>) -> BrewerBuilder {
        BrewerBuilder {
            name: name.into(),
            degrees: 92,
            timeout: Duration::from_secs(30),
            milk: false,
        }
    }
}

impl BrewerBuilder {
    fn degrees(mut self, degrees: u8) -> Self {
        self.degrees = degrees;
        self
    }

    fn timeout(mut self, timeout: Duration) -> Self {
        self.timeout = timeout;
        self
    }

    fn milk(mut self, milk: bool) -> Self {
        self.milk = milk;
        self
    }

    fn build(self) -> Result<Brewer, BuildError> {
        if self.degrees > 96 {
            return Err(BuildError::TooHot(self.degrees));
        }
        let Self { name, degrees, timeout, milk } = self;
        Ok(Brewer { name, degrees, timeout, milk })
    }
}

fn main() {
    println!("{:?}", Brewer::builder("Bruna").milk(true).degrees(94).build());
    println!("{:?}", Brewer::builder("Bruna").degrees(120).timeout(Duration::MAX).build().err());
}
```

```bash
cargo run -q
```

```text
Ok(Brewer { name: "Bruna", degrees: 94, timeout: 30s, milk: true })
Some(TooHot(120))
```

1. `Brewer::builder("Bruna")` gives a half-finished thing with good defaults.
2. Each method takes `self`, changes one field, and gives it back. That is why they can be chained.
3. `build()` checks everything together, at **one** place, and gives the finished thing or an error.

You have used builders already: `Command::new("ls").arg("-l").output()`. For small things, a struct with `Default` is enough: `Settings { milk: true, ..Settings::default() }`. Crates such as `bon` write the builder for you.

### States as types

Bruna can only brew when she is hot. In a normal program: `if !self.hot { return Err(...) }` in each method. The compiler can do this for you, if each **state** is a type of its own:

```rust title="src/main.rs"
use std::marker::PhantomData;

struct Cold;
struct Hot;

struct Machine<State> {
    cups: u32,
    state: PhantomData<State>,
}

impl Machine<Cold> {
    fn new() -> Self {
        Machine { cups: 0, state: PhantomData }
    }

    /// Uses up the cold machine and gives a hot one.
    fn heat(self) -> Machine<Hot> {
        println!("heating");
        Machine { cups: self.cups, state: PhantomData }
    }
}

impl Machine<Hot> {
    fn brew(&mut self) {
        self.cups += 1;
        println!("cup {}", self.cups);
    }

    fn cool(self) -> Machine<Cold> {
        Machine { cups: self.cups, state: PhantomData }
    }
}

/// These methods exist in each state.
impl<State> Machine<State> {
    fn cups(&self) -> u32 {
        self.cups
    }
}

fn main() {
    let mut bruna = Machine::new().heat();
    bruna.brew();
    bruna.brew();
    let bruna = bruna.cool();
    println!("{} cups today", bruna.cups());
}
```

```bash
cargo run -q
```

```text
heating
cup 1
cup 2
2 cups today
```

Now somebody wants to brew with a cold machine:

```bash
sed -i 's/Machine::new().heat()/Machine::new()/' src/main.rs
cargo check 2>&1 | grep -A 9 '^error' | head -n 10
```

```text title="Example run"
error[E0599]: no method named `brew` found for struct `Machine<Cold>` in the current scope
  --> src/main.rs:43:11
   |
 6 | struct Machine<State> {
   | --------------------- method `brew` not found for this struct
...
43 |     bruna.brew();
   |           ^^^^ method not found in `Machine<Cold>`
   |
   = note: the method was found for `Machine<Hot>`
```

`method not found in Machine<Cold>`. The method does not exist in this state. The editor does not even suggest it.

- `PhantomData<State>` is a field without size. It says: "this type belongs to me, although I store nothing of it". Without it, the compiler complains about an unused parameter.
- `heat(self)` takes the old machine **away**. Because of ownership, nobody can go on using the cold one. In most other languages, this pattern is not possible, since an old reference would still work.

```mermaid
stateDiagram-v2
  direction LR
  [*] --> Cold: new()
  Cold --> Hot: heat()
  Hot --> Hot: brew()
  Hot --> Cold: cool()
```

Each arrow is a method, and it exists only where it begins. From `Cold`, there is no arrow named `brew()`.

This is called **typestate**. Use it when a wrong order is really dangerous, for example "sign, then send", or "begin transaction, then commit". Do not use it when the state is only known while running (for example, read from a file) or when you want to have many machines in different states in one list. Then an `enum` is right.

### Keep the freedom to change

As soon as others use your crate, each public detail is a promise. **Semantic versioning** has three numbers, such as `1.4.2`: *major* (breaks something), *minor* (new, nothing breaks), *patch* (repair). `cargo update` takes minor and patch versions by itself. So if you break something in 1.5.0, you break it for everybody at night.

```boxes
title What does a new version promise?
row 1.4.2 to 1.4.3
seg patch | something repaired | green | 1
row 1.4.2 to 1.5.0
seg minor | something new, nothing breaks | blue | 2
row 1.4.2 to 2.0.0
seg major | you must adjust your program | red | 3
```

What breaks others?

| Change | Breaks? | Why |
| --- | --- | --- |
| New function | No | Nobody uses it yet |
| Function removed or renamed | **Yes** | |
| New variant in a public enum | **Yes** | Their `match` is no longer complete |
| New public field in a struct | **Yes** | They write `Config { a, b }`, and `c` is missing |
| New method without a body in a public trait | **Yes** | Their `impl` is no longer complete |
| `Clone` removed | **Yes** | |
| Panics now where it gave an error | **Yes** | It compiles, but behaves differently. The worst kind |

Three tools keep doors open:

```rust norun
#[non_exhaustive]
pub enum Error {
    NotFound,
    Timeout,
}

pub struct Config {
    timeout: u32, // private, with a method to read it
}

mod sealed {
    pub trait Sealed {}
}

/// Everybody can use it, only we can implement it.
pub trait Drink: sealed::Sealed {
    fn name(&self) -> &str;
}
```

- `#[non_exhaustive]`: in other crates, a `match` must have a `_ =>` arm. So new variants do not break anything. For structs, it forbids writing them down with `{ }` outside.
- Private fields with methods: the inside can change.
- A **sealed trait** needs a trait that is not reachable from outside. So nobody else can write an `impl`, and you can add methods.

`cargo semver-checks` compares your crate with the last published version, and tells you which rule you have broken. Put it into the CI of a library.

And if something must go: first `#[deprecated(since = "1.4.0", note = "use `order` instead")]`. All users then get a warning with your text. Remove it with 2.0.0.

## Worked example

Ben's function has been used by the four branches for a year:

```rust norun
pub fn order(table: u32, cups: u32, oat: bool, to_go: bool) -> bool
```

Zoë's questions, one after the other:

**1. What can be swapped?** `table` and `cups`, `oat` and `to_go`. So: `Table`, `Cups`, `Milk`, `Place`.

**2. Which values are nonsense?** 0 cups, table 900. So: `Cups` and `Table` check at the door.

**3. Which combinations are nonsense?** An order to go has no table! So `Place` is an enum with data: `AtTable(Table)` or `ToGo`. The wrong combination can no longer be written.

**4. What does the `bool` at the end mean?** "It worked." And if not? So: `Result<OrderNumber, OrderError>`.

**5. How do the branches get there without a bad night?** The old function stays, calls the new one, and is `#[deprecated]`.

```rust title="src/main.rs"
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Table(u8);

#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Cups(u8);

#[derive(Debug, Clone, Copy, PartialEq)]
pub enum Milk {
    Cow,
    Oat,
}

#[derive(Debug, Clone, Copy, PartialEq)]
pub enum Place {
    AtTable(Table),
    ToGo,
}

#[derive(Debug, PartialEq)]
#[non_exhaustive]
pub enum OrderError {
    NoSuchTable(u32),
    BadNumberOfCups(u32),
}

impl TryFrom<u32> for Table {
    type Error = OrderError;
    fn try_from(n: u32) -> Result<Self, OrderError> {
        match u8::try_from(n) {
            Ok(table @ 1..=20) => Ok(Self(table)),
            _ => Err(OrderError::NoSuchTable(n)),
        }
    }
}

impl TryFrom<u32> for Cups {
    type Error = OrderError;
    fn try_from(n: u32) -> Result<Self, OrderError> {
        match u8::try_from(n) {
            Ok(cups @ 1..=50) => Ok(Self(cups)),
            _ => Err(OrderError::BadNumberOfCups(n)),
        }
    }
}

/// Cannot fail: whoever has these values has checked them.
pub fn place_order(cups: Cups, milk: Milk, place: Place) -> String {
    let place = match place {
        Place::AtTable(table) => format!("table {}", table.0),
        Place::ToGo => String::from("to go"),
    };
    format!("{} x {milk:?} milk, {place}", cups.0)
}

#[deprecated(since = "1.4.0", note = "use `place_order`, which cannot be called with swapped values")]
pub fn order(table: u32, cups: u32, oat: bool, to_go: bool) -> bool {
    let milk = if oat { Milk::Oat } else { Milk::Cow };
    let new = || -> Result<String, OrderError> {
        let place = if to_go { Place::ToGo } else { Place::AtTable(table.try_into()?) };
        Ok(place_order(cups.try_into()?, milk, place))
    };
    new().map(|text| println!("{text}")).is_ok()
}

fn main() -> Result<(), OrderError> {
    let table = Table::try_from(4)?;
    println!("{}", place_order(12.try_into()?, Milk::Oat, Place::AtTable(table)));
    #[expect(deprecated, reason = "shows that the old way still works")]
    let worked = order(4, 0, false, false);
    println!("{worked}");
    Ok(())
}
```

```bash
cargo run -q
```

```text
12 x Oat milk, table 4
false
```

Look at `place_order`: no `if`, no `Result`. All checks have moved to the edge. Such a function is a joy to test.

**What you should remember:** what can be swapped, which values are nonsense, which combinations are nonsense, what does the result say?

## Demo lab

1. `./26-interface-design/setup.sh`, then `cd ~/rust-labs/26-interface-design`.
2. A small library controls the heating of the café: `set(room, degrees, eco, locked)`, all of them numbers and `bool`. `TASK.md` lists four mistakes that have really happened with it.
3. Design it new, so that the first three no longer compile, and the fourth gives an error at the door.
4. The tests in `tests/` give the new names. They do not compile at first. That is right.
5. `cargo test`, then compare with the solution.
6. `./26-interface-design/teardown.sh`

## Exercises

**Recall**

1. What does a newtype cost while the program runs?
2. Why does the field in `pub struct Cups(u8)` have no `pub`?
3. What is the effect of `#[non_exhaustive]` on an enum?

**Apply**

4. `fn transfer(from: u64, to: u64, amount: u64)`: write a better signature.
5. A percentage is always from 0 to 100. Write the type with `TryFrom<u8>`.
6. Which argument type do you choose for a function that searches for a word in a text and gives back the number of hits?

**Troubleshoot**

7. A newtype `Seconds(u64)` has a field with `pub`. Somebody writes `Seconds(minutes)`. What could you offer instead?
8. After your release 1.3.0, a user writes: "error: non-exhaustive patterns: `Error::Busy` not covered". What have you done, and what now?
9. `let b = Brewer::builder("x"); b.degrees(94); b.build()` says "use of moved value: `b`". Why?

**Design**

10. Typestate or enum: a parcel that is "ordered", "sent", "delivered", loaded from a database?
11. Your function gives back `HashMap<String, u32>`. What have you promised with it?
12. A colleague wants to make each number in the program a newtype. Where do you draw the line?

<details>
<summary>Solutions</summary>

1. Nothing. It is as large as its content, and the compiler removes the packaging.
2. So that nobody outside the module can create an unchecked value. The only way is the function that checks.
3. Other crates must have a `_ =>` arm in their `match`. New variants then break nothing. Inside the own crate, nothing changes.
4. `fn transfer(from: AccountId, to: AccountId, amount: Cents) -> Result<(), TransferError>`. `from` and `to` can still be swapped. A struct with named fields helps: `Transfer { from, to, amount }`.
5. `struct Percent(u8)`, and `try_from` gives `Ok` for `0..=100`, else an error with the value.
6. `fn count(text: &str, word: &str) -> usize`. Both only read. (They can be swapped. With two texts, often a method on a type `Text` helps: `text.count(word)`.)
7. Constructors with names: `Seconds::from_minutes(5)`. The standard library does it with `Duration::from_secs` and `from_millis`. Often `Duration` is already the right type.
8. A new variant in a public enum without `#[non_exhaustive]`. This breaks others. Publish 1.3.1 without it (and withdraw 1.3.0 with `cargo yank`), and add it in 2.0.0, together with `#[non_exhaustive]`.
9. Each method takes `self`, so it takes `b` away and gives back a new one. Chain the calls, or write `let b = b.degrees(94);`.
10. Enum. The state is only known while running, when it comes out of the database.
11. That it will always be a `HashMap`, with this hash function, with `String` keys, without a fixed order. Better an own type with methods, or an iterator.
12. Where values of different meaning meet in one signature, cross the border between modules, or have rules. A loop counter remains a `usize`.

</details>

## Break-fix scenario

Time limit: 20 minutes. `./26-interface-design/break.sh`, then `~/rust-labs/26-interface-design-broken`.

**The message:** "Our gift cards! A customer has bought a card for 20 euros and after paying 25 euros it has 4,294,966,796 cents. How can this be? We check the amount!" `cargo test` shows it.

<details>
<summary>Solution</summary>

1. `cargo test`: the test `a_card_never_pays_more_than_it_has` fails.
2. `Balance::new` checks nicely. But the field is `pub`, and in `pay`, somebody writes directly `self.balance.0 = self.balance.0.wrapping_sub(price)`. The door is locked, and beside it there is no wall.
3. Repair: move `Balance` into a module of its own, with a private field. Now the compiler shows **all** places that went past the check. (There are two. The second one is in `add`.)
4. The only way to take something out is now `Balance::take(price) -> Result<Balance, TooLittle>`, with `checked_sub`.
5. Lesson: an unbreakable rule needs a private field. As long as it is `pub`, it is only a request.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 8 of 10. Explain any wrong answer to yourself before you continue.

```quiz
? What is a newtype?
+ A struct with one field, which gives a value a meaning of its own
- A type that was added in the newest Rust version
- Another name for the same type, made with type
! With type, Table and Cups would still be the same and could be swapped.

? How much slower is a program that uses Cents(u32) instead of u32?
- About 5 percent
+ Not at all
- It depends on the number of values
! The packaging exists only while compiling.

? Type the name of the trait for a conversion that can fail.
= TryFrom | TryInto
! From is for conversions that always work.

? Why is a private field important for a checked type?
- It saves memory
+ Else everybody could create a value without the check
- Private fields are faster
! Then the check at the door would only be a request.

? A function only reads a list of numbers. Which argument type is best?
- Vec<u32>
- &Vec<u32>
+ &[u32]
! It takes a Vec, an array, and also a part of them.

? What does the last method of a builder, build(), usually do?
+ Check everything together and give the finished thing or an error
- Compile the program
- Delete the defaults
! So there is one single place for the check.

? Why does heat(self) in the typestate example take self and not &self?
- Because it is shorter
+ So that the cold machine can no longer be used afterwards
- Because PhantomData needs it
! Ownership makes the pattern safe.

? You add a variant to a public enum without non_exhaustive. Which number of the version must rise: major, minor or patch?
= major
! The match of the users is no longer complete, so their program does not compile.

? Type the attribute that warns people who ignore the result of a function.
= #[must_use] | must_use
! Result has it, too.

? When is an enum better than typestate?
- When there are only two states
+ When the state is only known while the program runs
- When the wrong order is dangerous
! For example when it is read from a file or a database.
```

## Common mistakes

- **`type Table = u32;` instead of a newtype.** This is only a second name. It protects from nothing.
- **`Deref` on a newtype, to save writing.** Then `Cents` can do everything that `u32` can do, also nonsense. Write the few methods that you need.
- **Everything generic.** `impl Into<Option<Cow<'a, str>>>` is not friendly. If a caller needs ten minutes to understand the signature, it is too clever.
- **Typestate for everything.** Six states and three type parameters, and nobody understands the messages.
- **`pub` out of convenience.** Making something public is easy. Taking it back costs a new major version.
- **An error type `String`.** The caller can print it, but not react to it.

## In production

- Before you write the code, write the **example** that you would like to have in the documentation. If it looks clumsy, the interface is clumsy.
- The [Rust API Guidelines](https://rust-lang.github.io/api-guidelines/) are a checklist of the library team. Go through it once before you publish a crate.
- In a large team, the types at the borders between modules are the most important part of a review. The inside can be repaired any time.
- For a program that only you deliver (no library), versions of the inside do not matter. There, change boldly: the compiler shows you all places.

## The same idea in other languages

| | Rust | [Python](/programming/python/16-type-hints/) | [Go](/programming/go/10-interfaces/) |
| --- | --- | --- | --- |
| Own type for a number | `struct Cents(u32)` | `NewType("Cents", int)`, only checked by tools | `type Cents uint32`, a real type of its own |
| Is the check at the door safe? | Yes, private field | A class can check, but the field can be reached | Outside the package, yes. But everybody can make the zero value |
| Many settings | Builder, or `..Default::default()` | Arguments with names and defaults | "Functional options", or a struct |
| State as a type | Safe, thanks to ownership | Not usual | Possible, but the old value remains usable |
| Private | Without `pub` | `_name`, only a request | Small first letter |

## Oral questions

1. What does "make wrong things impossible to write" mean? Give an example from your own work. (See [Mental model](#mental-model).)
2. What is the difference between checking a value and turning it into a type? ([Check once, at the door](#check-once-at-the-door))
3. How does a builder work, and when is it too much? ([Builders](#builders-many-settings-few-of-them-needed))
4. Why does typestate need ownership? ([States as types](#states-as-types))
5. Which changes break the users of a library? ([Keep the freedom to change](#keep-the-freedom-to-change))

## Cheat sheet

| You want | Write |
| --- | --- |
| A number with a meaning | `struct Cents(u32);` |
| Always valid | Private field and `impl TryFrom<u32>` |
| Range in a pattern, with a name | `n @ 1..=50` |
| Two or more possibilities | `enum`, not `bool` |
| Read a text, a list | `&str`, `&[T]` |
| Keep a text | `impl Into<String>` |
| Give back many values | `impl Iterator<Item = T>` |
| Many settings | Builder: `fn x(mut self, ...) -> Self` and `build()` |
| State as a type | `Machine<State>` with `PhantomData<State>` |
| Do not ignore the result | `#[must_use = "..."]` |
| New variants later | `#[non_exhaustive]` |
| Say goodbye to a function | `#[deprecated(since = "...", note = "...")]` |

## Primary sources

- [Rust API Guidelines](https://rust-lang.github.io/api-guidelines/)
- [The Cargo book: what breaks others](https://doc.rust-lang.org/cargo/reference/semver.html)
- [Rust Design Patterns](https://rust-unofficial.github.io/patterns/): newtype, builder, and others
- [`PhantomData`](https://doc.rust-lang.org/std/marker/struct.PhantomData.html) and [`TryFrom`](https://doc.rust-lang.org/std/convert/trait.TryFrom.html)
- [Attributes `non_exhaustive`, `must_use`, `deprecated`](https://doc.rust-lang.org/reference/attributes.html)
- NASA: [Mars Climate Orbiter](https://science.nasa.gov/mission/mars-climate-orbiter/)

```next
win Your functions only accept what makes sense. The compiler now knows the difference between a table and a cup.
hook In Bruna's memory lie 14 gigabytes of old log lines. Somewhere in them stands what happened in the night when R. left. Your laptop has 8 gigabytes of memory. How do you read a file that does not fit in?
/programming/rust/27-project-log-analyser/ | Project: a log analyser
```
