---
title: Enums and pattern matching
description: Types with several possible forms, Option, match in depth, guards, bindings, if let, let else, and states that cannot be wrong.
sidebar:
  label: Enums and pattern matching
  order: 14
---

*Tested with Rust 1.100.1 (edition 2024). Time: about 80 minutes with the lab.*

```story
Ada has been coming for a latte since the first page. Today, she puts down her cup and looks over Lena's shoulder. "I've been writing Rust for ten years", she says. "May I?" From now on, she has a chair of her own behind the counter.
Lena has found a new fault, in the part of the old program that writes on the display. It says: "Heating. Brewing. Ready. Error 4." All at the same time.
There are four switches: `is_heating`, `is_brewing`, `is_ready`, `is_broken`. Each of them can be on or off. "How many combinations are that?" asks Ada. Lena counts on her fingers and gives up. "And how many of them make sense?" "Four", says Lena. "Maybe five."
All the others are lies that nobody has forbidden.
```

```guess
? A program has four `bool` switches for the state of a machine, but only 4 combinations make sense. How many senseless ones can happen?
- 4
- 8
+ 12
! Four switches have 2 × 2 × 2 × 2 = 16 combinations. 16 minus 4 is 12. On this page, you build a type that knows only the states that make sense. Then the 12 lies cannot even be written down.
```

## The basics first

### Exactly one of these

```bash
cargo new enums -q
cd enums
```

```rust
#[derive(Debug, Clone, Copy)]
enum Size {
    Small,
    Medium,
    Large,
}

fn main() {
    let cups = [Size::Small, Size::Large, Size::Medium];
    for size in cups {
        println!("{size:?} has {} ml", millilitres(size));
    }
}

fn millilitres(size: Size) -> u32 {
    match size {
        Size::Small => 180,
        Size::Medium => 250,
        Size::Large => 350,
    }
}
```

```text
Small has 180 ml
Large has 350 ml
Medium has 250 ml
```

1. `enum Size { ... }` defines a type with a fixed list of possible values. *Enum* is short for *enumeration*, a list. Each possible value is called a **variant**.
2. A `Size` is always **exactly one** of the three. Not two, not none, and not "extra large".
3. `Size::Small` names a variant: first the type, then two colons, then the variant.
4. `match` looks which variant it is, and takes the matching line.

A struct says: "this **and** this **and** this". An enum says: "this **or** this **or** this".

```cards
parcel | struct: and | An order has a guest **and** a drink **and** a number of cups | blue
router | enum: or | A size is small **or** medium **or** large | orange
```

### Variants with luggage

Here, Rust goes further than most languages. Each variant can carry its own values:

```rust
enum Payment {
    Cash { given: u32 },
    Card(String),
    Voucher,
}

fn main() {
    let payments = [
        Payment::Cash { given: 1000 },
        Payment::Card(String::from("4711")),
        Payment::Voucher,
    ];
    for payment in &payments {
        println!("{}", describe(payment, 780));
    }
}

fn describe(payment: &Payment, price: u32) -> String {
    match payment {
        Payment::Cash { given } => format!("cash, give back {}", given - price),
        Payment::Card(number) => format!("card ending with {number}"),
        Payment::Voucher => String::from("voucher, nothing to pay"),
    }
}
```

```text
cash, give back 220
card ending with 4711
voucher, nothing to pay
```

- `Cash { given: u32 }` has a field with a name, like a struct.
- `Card(String)` has a field without a name, like a tuple.
- `Voucher` has nothing.
- In the `match`, the pattern **unpacks** the luggage: `Payment::Card(number)` means "if it is a card, call the text in it `number`".

```scene
title match opens the parcel and looks what is in it
p parcel 0,1 "payment" "one Payment"
m router 45,1 "match" "which variant?"
a chart 100,0 "Cash" "given"
b passport 100,1 "Card" "number"
c letter 100,2 "Voucher" "nothing"
p -- m
m -- a
m -- b
m -- c
step One value comes. From outside, you only see: it is a `Payment`. | p>m "?" blue | hi m
step It is a `Cash`. Only on this way is there a value `given`. | m>a "given = 1000" green | hi a
step It is a `Card`. Only here is there a `number`. Nobody can ask for the card number of a cash payment. | m>b "number = 4711" green | hi b
step It is a `Voucher`. There is nothing to unpack. | m>c "" green | hi c
```

That is the difference to a struct with the fields `given`, `card_number`, `is_voucher`: there, you always have to remember which fields count right now. Here, you only get what exists.

### You already know one: Option

Since the second page, you have worked with `Some(...)` and `None`. Now you can read its definition. It stands in the standard library, and it is this short:

```rust norun
enum Option<T> {
    None,
    Some(T),
}
```

`<T>` is a placeholder: "any type". `Option<u32>` is "a `u32` or nothing", `Option<String>` is "a text or nothing". And `Result` is the same kind:

```rust norun
enum Result<T, E> {
    Ok(T),
    Err(E),
}
```

No magic. Two ordinary enums.

:::tip[First visit?]
With variants, luggage and `match`, you can do the lab. Then read "States that cannot be wrong": it is the most important idea of the page. The table of patterns is for looking up.
:::

## Why this matters

In 2009, Tony Hoare, who invented the *null reference* in 1965, called it his **billion-dollar mistake**. In many languages, every reference can also be "nothing", and nothing in the type tells you. Whoever forgets the check gets a crash: `NullPointerException` in Java, `nil pointer dereference` in Go, `'NoneType' object has no attribute` in Python.

In Rust, a `String` is always a text. If there can be nothing, the type is `Option<String>`, and you cannot get to the text without thinking of the other case. A whole class of crashes is replaced by an enum with two lines.

## Objectives

After this page you can:

- define an enum whose variants carry different values
- take values apart with `match`, `if let`, `let ... else` and `matches!`
- write patterns with several values, ranges, conditions and names
- work with `Option` without a `match`
- change and move values out of an enum
- design a type so that wrong states cannot be written down
- say how much memory an enum needs, and why `Option<&T>` costs nothing

## Prerequisites

- [Structs and methods](/programming/rust/11-structs/)
- [Decisions and loops](/programming/rust/05-decisions-and-loops/)
- [Working with the borrow checker](/programming/rust/13-borrow-checker/)

## Mental model

```mermaid
stateDiagram-v2
  [*] --> Off
  Off --> Heating: switch on
  Heating --> Ready: warm enough
  Ready --> Brewing: start
  Brewing --> Ready: done
  Heating --> Broken: sensor fails
  Brewing --> Broken: no water
```

Draw your problem as boxes and arrows. **Each box becomes a variant.** What is known only in this box becomes the luggage of this variant. **Each arrow becomes a method.** If there is no arrow, there is no way.

## In depth

### match must be complete

```rust fails
enum Size {
    Small,
    Medium,
    Large,
}

fn main() {
    println!("{}", millilitres(Size::Large));
    println!("{}", millilitres(Size::Small));
    println!("{}", millilitres(Size::Medium));
}

fn millilitres(size: Size) -> u32 {
    match size {
        Size::Small => 180,
        Size::Medium => 250,
    }
}
```

```text
error[E0004]: non-exhaustive patterns: `Size::Large` not covered
  --> src/main.rs:14:11
   |
14 |     match size {
   |           ^^^^ pattern `Size::Large` not covered
   |
note: `Size` defined here
  --> src/main.rs:1:6
   |
 1 | enum Size {
   |      ^^^^
...
 4 |     Large,
   |     ----- not covered
   = note: the matched value is of type `Size`
help: ensure that all possible cases are being handled by adding a match arm with a wildcard pattern or an explicit pattern as shown
   |
16 ~         Size::Medium => 250,
17 ~         Size::Large => todo!(),
   |

For more information about this error, try `rustc --explain E0004`.
error: could not compile `enums` (bin "enums") due to 1 previous error
```

The compiler knows the list and sees what is missing. This is called **exhaustive** matching. Its real value comes later: in a year, somebody adds `Size::ExtraLarge`. The compiler then shows **every place** in the whole program that has to decide something new.

This is why you should not write `_ => ...` too quickly. `_` means "everything else", and also "everything that will ever be added". With `_`, the compiler stays silent in a year. Take it when "everything else" is really what you mean, for example for numbers.

### All patterns at a glance

A pattern is a picture of what a value can look like. Everything here can be combined:

```rust
fn judge(degrees: i32) -> &'static str {
    match degrees {
        i32::MIN..0 => "frozen",
        0 => "exactly zero",
        1 | 2 | 3 => "nearly frozen",
        4..=87 => "too cold",
        n if n % 2 == 1 => "odd and warm",
        88..=94 => "good",
        _ => "too hot",
    }
}

fn main() {
    for degrees in [-5, 0, 2, 60, 91, 92, 120] {
        println!("{degrees}: {}", judge(degrees));
    }
}
```

```text
-5: frozen
0: exactly zero
2: nearly frozen
60: too cold
91: odd and warm
92: good
120: too hot
```

| Pattern | Means |
| --- | --- |
| `0`, `'a'`, `"on"`, `true` | Exactly this value |
| `1 \| 2 \| 3` | One of these |
| `4..=87`, `0..10`, `100..` | In this range. `..=` with the last number, `..` without |
| `n` | Every value, and call it `n` |
| `_` | Every value, I don't need it |
| `n if n % 2 == 1` | Every value, but only if the condition is true. This is a **guard** |
| `n @ 88..=94` | In this range, **and** call it `n` |
| `Some(x)`, `Payment::Card(x)` | This variant, unpack |
| `Order { cups, .. }` | A struct, take `cups`, ignore the rest |
| `(a, _)` | A tuple, only the first |
| `[first, .., last]`, `[]`, `[one]` | A list, by length and place |

The lines are tried **from top to bottom**, and the first that fits wins. For guards, the compiler does not calculate. It does not know that "even or odd" is everything. So a `match` with only guards still needs a `_` at the end.

### Several values at once

Two questions that belong together make one tuple:

```rust
#[derive(Clone, Copy)]
enum Light {
    Red,
    Green,
}

fn main() {
    for (light, waiting) in [(Light::Red, 0), (Light::Red, 3), (Light::Green, 0), (Light::Green, 7)] {
        let action = match (light, waiting) {
            (Light::Red, 0) => "sleep",
            (Light::Red, n) if n > 2 => "switch soon",
            (Light::Red, _) => "wait",
            (Light::Green, n @ 1..=9) if n > 5 => "stay green for a long time",
            (Light::Green, _) => "stay green",
        };
        println!("{action}");
    }
}
```

```text
sleep
switch soon
stay green
stay green for a long time
```

It replaces nested `if`s, and you see all cases as a table. If you forget a combination, the program does not compile.

### Deep inside

Patterns can look into something that is in something else:

```rust
#[derive(Debug)]
enum Drink {
    Coffee { milk: bool },
    Tea,
}

struct Order {
    guest: Option<String>,
    drink: Drink,
}

fn main() {
    let orders = [
        Order { guest: Some(String::from("Ada")), drink: Drink::Coffee { milk: true } },
        Order { guest: None, drink: Drink::Coffee { milk: false } },
        Order { guest: Some(String::from("Ben")), drink: Drink::Tea },
        Order { guest: None, drink: Drink::Tea },
    ];
    for order in &orders {
        match order {
            Order { guest: Some(name), drink: Drink::Coffee { milk: true } } => {
                println!("a coffee with milk for {name}");
            }
            Order { guest: Some(name), drink } => println!("{drink:?} for {name}"),
            Order { guest: None, drink: Drink::Tea } => println!("a tea for somebody"),
            Order { guest: None, .. } => println!("a coffee for somebody"),
        }
    }
}
```

```text
a coffee with milk for Ada
a coffee for somebody
Tea for Ben
a tea for somebody
```

### When a match is too much

If only one case is interesting, there are shorter forms. You have seen them already. Here they are side by side:

```rust
#[derive(Debug, PartialEq)]
enum State {
    Ready,
    Broken(u8),
}

fn report(state: &State) -> String {
    let State::Broken(code) = state else {
        return String::from("all is well");
    };
    format!("please call the service, error {code}")
}

fn main() {
    let state = State::Broken(4);

    if let State::Broken(code) = &state {
        println!("error {code}");
    }
    if let State::Broken(code) = &state
        && *code > 3
    {
        println!("a serious one");
    }
    println!("{}", matches!(state, State::Broken(1..=9)));
    println!("{}", state == State::Ready);
    println!("{} / {}", report(&state), report(&State::Ready));

    let mut waiting = vec!["Tea", "Latte"];
    while let Some(drink) = waiting.pop() {
        println!("making {drink}");
    }
}
```

```text
error 4
a serious one
true
false
please call the service, error 4 / all is well
making Latte
making Tea
```

| Form | When |
| --- | --- |
| `match` | Two or more cases, all are to be handled |
| `if let ... = x` | Only one case is interesting |
| `if let ... = x && condition` | One case and a condition |
| `let ... = x else { return }` | One case is needed to go on, else leave. The good way stays on the left |
| `while let ... = x` | As long as the pattern fits |
| `matches!(x, pattern)` | Only a yes or no |

### Option without match

`Option` has many methods, so that you seldom need a `match`. Each of them stands for a common `match`:

```rust
fn main() {
    let table: Option<u32> = Some(7);
    let nobody: Option<u32> = None;

    println!("{} {}", table.unwrap_or(0), nobody.unwrap_or(0));
    println!("{:?} {:?}", table.map(|n| n * 10), nobody.map(|n| n * 10));
    println!("{:?}", table.filter(|n| *n > 10));
    println!("{:?} {:?}", nobody.or(Some(1)), table.or(Some(1)));
    println!("{:?}", table.and_then(|n| n.checked_sub(8)));
    println!("{:?}", nobody.ok_or("no table"));
    println!("{} {}", table.is_some(), table.is_some_and(|n| n > 5));
    println!("{:?}", table.zip(Some("Ada")));
}
```

```text
7 0
Some(70) None
None
Some(1) Some(7)
None
Err("no table")
true true
Some((7, "Ada"))
```

| Method | With `Some(x)` | With `None` |
| --- | --- | --- |
| `unwrap_or(d)` | `x` | `d` |
| `unwrap_or_default()` | `x` | 0, `""`, empty list |
| `map(f)` | `Some(f(x))` | `None` |
| `and_then(f)` | `f(x)`, which is itself an `Option` | `None` |
| `filter(f)` | `Some(x)` if `f` says yes, else `None` | `None` |
| `or(o)` | `Some(x)` | `o` |
| `ok_or(e)` | `Ok(x)` | `Err(e)` |
| `is_some_and(f)` | `f(x)`, a `bool` | `false` |
| `zip(o)` | A pair, if both are there | `None` |

`|n| n * 10` is a small function without a name, a **closure**: between the lines stands the parameter, behind it the result. You read it as "for `n`, give `n * 10`". There is a page about closures soon.

`unwrap()` and `expect("text")` give `x`, and end the program with `None`. They are for tests and for things that you can prove.

### An enum in a borrowed place

If you only have a reference, the pattern gives you references, too. That is usually what you want:

```rust
#[derive(Debug)]
enum State {
    Empty,
    Filled { grams: u32 },
}

fn add(state: &mut State, more: u32) {
    match state {
        State::Empty => *state = State::Filled { grams: more },
        State::Filled { grams } => *grams += more,
    }
}

fn main() {
    let mut state = State::Empty;
    add(&mut state, 100);
    add(&mut state, 50);
    println!("{state:?}");

    let mut coupon = Some(String::from("FREE-TEA"));
    let used = coupon.take();
    println!("{used:?} {coupon:?}");

    let old = std::mem::replace(&mut state, State::Empty);
    println!("{old:?} {state:?}");
}
```

```text
Filled { grams: 150 }
Some("FREE-TEA") None
Filled { grams: 150 } Empty
```

- `grams` is a `&mut u32` here, so `*grams += more` changes the number **in** the enum.
- `*state = ...` puts a new variant in the place of the old one.
- `coupon.take()` takes the value out and leaves `None`. It is the solution for "I want to have it, but I only have `&mut`".
- `std::mem::replace(&mut place, new)` does the same for every type: take the old, leave the new.

### States that cannot be wrong

Now back to Bruna and her four switches. The old way as a struct:

```rust norun
struct Machine {
    is_heating: bool,
    is_brewing: bool,
    is_ready: bool,
    is_broken: bool,
    error_number: u8,     // only if it is broken. Else 0?
    degrees: f64,         // only during heating?
    drink: String,        // only during brewing. Else empty? Or the old one?
}
```

Every comment in it is a rule that somebody will break. The new way:

```rust
#[derive(Debug, Clone, PartialEq)]
enum Machine {
    Off,
    Heating { degrees: u32 },
    Ready,
    Brewing { drink: String, seconds_left: u32 },
    Broken { code: u8 },
}

#[derive(Debug)]
enum Event {
    SwitchOn,
    Measured(u32),
    Start(String),
    Second,
    Fault(u8),
}

impl Machine {
    fn next(self, event: Event) -> Machine {
        use Machine::*;
        match (self, event) {
            (_, Event::Fault(code)) => Broken { code },
            (Off, Event::SwitchOn) => Heating { degrees: 20 },
            (Heating { .. }, Event::Measured(d)) if d >= 92 => Ready,
            (Heating { .. }, Event::Measured(degrees)) => Heating { degrees },
            (Ready, Event::Start(drink)) => Brewing { drink, seconds_left: 2 },
            (Brewing { seconds_left: 1, .. }, Event::Second) => Ready,
            (Brewing { drink, seconds_left }, Event::Second) => {
                Brewing { drink, seconds_left: seconds_left - 1 }
            }
            (state, _) => state,
        }
    }
}

fn main() {
    let events = [
        Event::Start(String::from("Latte")),
        Event::SwitchOn,
        Event::Measured(60),
        Event::Measured(93),
        Event::Start(String::from("Mocha")),
        Event::Second,
        Event::Second,
        Event::Fault(4),
        Event::SwitchOn,
    ];
    let mut machine = Machine::Off;
    for event in events {
        let text = format!("{event:?}");
        machine = machine.next(event);
        println!("{text:<18} -> {machine:?}");
    }
}
```

```text
Start("Latte")     -> Off
SwitchOn           -> Heating { degrees: 20 }
Measured(60)       -> Heating { degrees: 60 }
Measured(93)       -> Ready
Start("Mocha")     -> Brewing { drink: "Mocha", seconds_left: 2 }
Second             -> Brewing { drink: "Mocha", seconds_left: 1 }
Second             -> Ready
Fault(4)           -> Broken { code: 4 }
SwitchOn           -> Broken { code: 4 }
```

Read the `match` from top to bottom: it **is** the drawing from above, line by line.

- "Heating and brewing" cannot be written down. There is no such value.
- A drink without brewing does not exist. An error without a number does not exist, either.
- `next(self, ...)` takes the old state and gives the new one. The old state is gone, so nobody can use it by mistake.
- The last line, `(state, _) => state`, says: "everything else changes nothing". A Latte while the machine is off is ignored. Whether this is right is a question for Mira, not for the compiler. But the question now has **one** place.

This construction is called a **state machine**. You meet it everywhere: a connection (closed, waiting, open), an order (new, paid, sent), a container (created, running, stopped).

The rule has become famous as a sentence: ***make illegal states unrepresentable***. In plain words: build the type so that nonsense has no spelling.

```guess
? A user has an address for e-mail, or a phone number, or both, but never neither. Which type says exactly this?
- A struct with two `Option` fields
+ An enum with three variants: `Email(e)`, `Phone(p)`, `Both(e, p)`
- A struct with two `String` fields
! Two `Option`s would also allow "neither". The enum has exactly the three allowed cases.
```

### Methods, short names, numbers

An enum can have an `impl` block and `derive`, exactly like a struct. Three useful things:

```rust
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash, Default)]
enum Level {
    Debug = 10,
    #[default]
    Info = 20,
    Error = 40,
}

impl Level {
    const ALL: [Level; 3] = [Level::Debug, Level::Info, Level::Error];

    fn parse(text: &str) -> Option<Self> {
        Self::ALL.into_iter().find(|l| l.name() == text)
    }

    fn name(self) -> &'static str {
        match self {
            Self::Debug => "debug",
            Self::Info => "info",
            Self::Error => "error",
        }
    }
}

fn main() {
    println!("{:?} {:?}", Level::parse("error"), Level::parse("loud"));
    println!("{} {}", Level::Error > Level::Info, Level::default().name());
    println!("{}", Level::Error as u8);
}
```

```text
Some(Error) None
true info
40
```

- Variants without luggage can have a number. `as u8` gives it. The way back, from a number to a variant, you must write yourself, because not every number is valid.
- A constant can belong to a type, as `ALL` does here: `Self::ALL`.
- `find` goes through the elements and gives the first one for which the closure says yes, as an `Option`. (`into_iter()` starts the walk. More in [Iterators](/programming/rust/20-iterators/).)
- `PartialOrd` compares by the numbers of the variants. If you give no numbers, this is the order in which they stand.
- `#[default]` marks the variant for `Default`.
- `use Level::*;` lets you write `Error` instead of `Level::Error`. Do it only inside a small function.

:::caution[A trap with short names]
In a `match`, a word that the compiler does **not** know as a variant is a new variable, and it fits everything. If you write `Infoo => ...` without `Level::`, this line catches all cases. The compiler warns: `unreachable pattern` and `unused variable`. Take these warnings seriously. If the word is exactly the name of a variant, such as `Info` without `Level::`, the compiler even refuses it with an error.
:::

### How it lies in memory

```rust
enum Shape {
    Dot,
    Circle(u32),
    Rect(u32, u32),
}

fn main() {
    let all = [Shape::Dot, Shape::Circle(3), Shape::Rect(2, 5)];
    for shape in &all {
        let area = match shape {
            Shape::Dot => 0,
            Shape::Circle(r) => 3 * r * r,
            Shape::Rect(w, h) => w * h,
        };
        print!("{area} ");
    }
    println!();
    println!("Shape           {}", size_of::<Shape>());
    println!("u32             {}", size_of::<u32>());
    println!("Option<u32>     {}", size_of::<Option<u32>>());
    println!("&u32            {}", size_of::<&u32>());
    println!("Option<&u32>    {}", size_of::<Option<&u32>>());
    println!("String          {}", size_of::<String>());
    println!("Option<String>  {}", size_of::<Option<String>>());
}
```

```text
0 27 10 
Shape           12
u32             4
Option<u32>     8
&u32            8
Option<&u32>    8
String          24
Option<String>  24
```

```boxes
title A Shape: a small number says which variant it is. Then comes place for the largest one
row Rect
seg tag: 2 | 4 | orange | 4
seg w | 4 | blue | 4
seg h | 4 | blue | 4
row Circle
seg tag: 1 | 4 | orange | 4
seg r | 4 | blue | 4
seg unused | 4 | gray | 4
row Dot
seg tag: 0 | 4 | orange | 4
seg unused | 8 | gray | 8
```

An enum has a hidden number, the **tag** (also: *discriminant*), and place for its **largest** variant. So one very large variant makes all of them large. Clippy warns about this (`large_enum_variant`), and the solution is a `Box`, which you get to know in this stage.

And why do `&u32` and `Option<&u32>` have the same size? A reference is never 0. So Rust uses the 0 as the sign for `None`, and needs no tag. This is called the **niche** optimisation: a value that can never appear is used as a mark. A `String` has such niches, too. So an `Option` around a reference, `String` or `Vec` is **free**.

## Worked example

Lena wants to give the machine short commands by keyboard: `brew latte 2`, `clean`, `heat 92`, `stop`. From the text, a type should be made that is certainly right.

**1. Which commands exist, and what does each need?** That is the enum.

**2. Where can it go wrong?** Nothing written, unknown command, something missing, not a number, something too much. That is the second enum.

**3. Cut the line into words, then let `match` work on the slice:**

```rust
#[derive(Debug, PartialEq)]
enum Command {
    Brew { drink: String, cups: u32 },
    Heat(u32),
    Clean,
    Stop,
}

#[derive(Debug, PartialEq)]
enum Problem {
    Empty,
    Unknown(String),
    WrongUse(&'static str),
    NotANumber(String),
}

fn number(word: &str) -> Result<u32, Problem> {
    word.parse().map_err(|_| Problem::NotANumber(word.to_string()))
}

fn parse(line: &str) -> Result<Command, Problem> {
    let words: Vec<&str> = line.split_whitespace().collect();
    match words.as_slice() {
        [] => Err(Problem::Empty),
        ["clean"] => Ok(Command::Clean),
        ["stop" | "halt" | "quit"] => Ok(Command::Stop),
        ["heat", degrees] => Ok(Command::Heat(number(degrees)?)),
        ["brew", drink] => Ok(Command::Brew { drink: drink.to_string(), cups: 1 }),
        ["brew", drink, cups] => Ok(Command::Brew { drink: drink.to_string(), cups: number(cups)? }),
        ["brew", ..] => Err(Problem::WrongUse("brew DRINK [CUPS]")),
        ["heat", ..] => Err(Problem::WrongUse("heat DEGREES")),
        [other, ..] => Err(Problem::Unknown(other.to_string())),
    }
}

fn main() {
    for line in ["brew latte 2", "brew tea", "heat 92", "halt", "", "brew", "heat warm", "dance now"] {
        match parse(line) {
            Ok(command) => println!("{line:<13} {command:?}"),
            Err(problem) => println!("{line:<13} problem: {problem:?}"),
        }
    }
}
```

```text
brew latte 2  Brew { drink: "latte", cups: 2 }
brew tea      Brew { drink: "tea", cups: 1 }
heat 92       Heat(92)
halt          Stop
              problem: Empty
brew          problem: WrongUse("brew DRINK [CUPS]")
heat warm     problem: NotANumber("warm")
dance now     problem: Unknown("dance")
```

**4. What is new?** `["brew", drink]` is a list pattern: exactly two elements, the first is `brew`, and the second gets a name. `"stop" | "halt" | "quit"` stands **inside** the brackets. `map_err` changes the error, if there is one, and the `?` leaves the function with it. More about this on the next page.

**What you should remember:** list the cases first, as types: the good ones and the bad ones. Then the rest of the program writes itself, and the compiler counts along.

## Demo lab

1. `./14-enums/setup.sh`, then `cd ~/rust-labs/14-enums`.
2. You build the traffic light of the delivery entrance as a state machine. `TASK.md` has the drawing and the rules.
3. First write only the two enums, `Light` and `Event`, and run `cargo check`.
4. Then write `next` with a `match` on the pair. Begin with one arrow of the drawing, and let the compiler tell you what is missing.
5. Do not write `_` for the state until all arrows are there.
6. Add a new state `Night` (blinking), as the last part of the task says. **Count** how many places the compiler shows you.
7. `cargo run -q | diff - expected.txt && echo "Same!"`
8. `./14-enums/teardown.sh`

## Exercises

**Recall**

1. What is the difference between a struct and an enum, in one word each?
2. What happens if a variant is missing in a `match`?
3. What does `n @ 1..=9` do that `1..=9` does not?

**Apply**

4. Write an enum `Shape` with `Circle(f64)` and `Rect { w: f64, h: f64 }`, and a method `area`.
5. Write a function `first_and_last(list: &[i32]) -> Option<(i32, i32)>` with a list pattern.
6. Write `fn label(age: Option<u32>) -> &'static str`: "unknown", "child" (below 12), "teenager" (12 to 17), "adult".

**Troubleshoot**

7. `error[E0004]: non-exhaustive patterns: None not covered`. What did you forget?
8. `error[E0507]: cannot move out of *state which is behind a mutable reference`. You have `state: &mut State` and want the text from it. Which two ways are there?
9. A `match` always takes the first line, whatever comes. The first line is `ready => ...`. Why?

**Design**

10. A download is waiting, or running with a percentage, or done with a path, or failed with a reason and the number of attempts. Write the type.
11. A struct has the fields `error: Option<String>` and `result: Option<Data>`. Which combinations are nonsense? What is the better type?
12. When is `_ => ...` right, and when is it dangerous?

<details>
<summary>Solutions</summary>

1. Struct: **and**. Enum: **or**.
2. The program does not compile, and the message names the missing variant.
3. It gives the number a name, so that you can use it on the right.
4. and 5. and 6.

   ```rust
   enum Shape {
       Circle(f64),
       Rect { w: f64, h: f64 },
   }

   impl Shape {
       fn area(&self) -> f64 {
           match self {
               Shape::Circle(r) => std::f64::consts::PI * r * r,
               Shape::Rect { w, h } => w * h,
           }
       }
   }

   fn first_and_last(list: &[i32]) -> Option<(i32, i32)> {
       match list {
           [] => None,
           [one] => Some((*one, *one)),
           [first, .., last] => Some((*first, *last)),
       }
   }

   fn label(age: Option<u32>) -> &'static str {
       match age {
           None => "unknown",
           Some(..12) => "child",
           Some(12..=17) => "teenager",
           Some(_) => "adult",
       }
   }

   fn main() {
       println!("{:.2} {}", Shape::Circle(1.0).area(), Shape::Rect { w: 2.0, h: 3.5 }.area());
       println!("{:?} {:?} {:?}", first_and_last(&[]), first_and_last(&[4]), first_and_last(&[4, 5, 6]));
       println!("{} {} {} {}", label(None), label(Some(3)), label(Some(17)), label(Some(18)));
   }
   ```

   ```text
   3.14 7
   None Some((4, 4)) Some((4, 6))
   unknown child teenager adult
   ```

7. The case `None` of an `Option`.
8. Only look, with a reference (`match state` instead of `match *state`), or take it out and leave something: `std::mem::replace(state, State::Empty)`, or `.take()` for an `Option`.
9. `ready` with a small letter is not a variant, but a new variable that fits everything. You want `State::Ready`.
10. `enum Download { Waiting, Running { percent: u8 }, Done { path: String }, Failed { reason: String, attempts: u32 } }`
11. Both `None`, and both `Some`. Better: `Result<Data, String>`.
12. Right, if new cases should really be treated in the same way, or for open sets such as numbers and texts. Dangerous for your own enums, because the compiler can no longer show you the forgotten places.

</details>

## Break-fix scenario

Time limit: 15 minutes. `./14-enums/break.sh`, then `~/rust-labs/14-enums-broken`.

**The message:** "The doors of the store room: the display says 'locked' for a door that is wide open, and an alarm is never shown. There are only warnings from the compiler, no errors."

<details>
<summary>Solution</summary>

1. Read the warnings: `unreachable pattern` and `unused variable: LOCKED`. In `show` stands `LOCKED`, and no variant has this name: it is called `Door::Locked`. So `LOCKED` is a new variable, which fits every door. Everything below is never reached.
2. In `next`, a `_ => Door::Closed` at the end swallows the event `Forced`. It was added later, and because of the `_`, the compiler could not warn. Write the cases out: every state with `Event::Forced` becomes `Door::Alarm`.
3. For the future: `#![deny(unreachable_patterns)]` at the top of the file turns the first warning into an error. And no `_` for your own enums.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which keyword defines a type that is always exactly one of several variants? Type it.
= enum
! A struct has all of its fields, an enum is one of its variants.

? How do you write the variant `Small` of the enum `Size`? Type it.
= Size::Small
! Type, two colons, variant.

? You add a new variant to an enum. What shows you all places that must be changed?
- A search in the text
+ The compiler, as long as the `match` has no `_`
- Only the tests
! Every `match` must be complete.

? Which type does `None` belong to?
+ `Option`
- `Result`
- It is a keyword, as `null`
! An ordinary enum of the standard library.

? What does `Some(5).map(|n| n * 2)` give?
- `10`
+ `Some(10)`
- `None`
! `map` changes the content and leaves the wrapping.

? You only have `&mut Option<String>` and want to own the text. Which method? Type its name.
~ take
~ take()
! It leaves `None` in its place.

? What does the guard do in `n if n > 5 => ...`?
+ The line is only taken if the condition is true
- It changes `n`
- It ends the program if `n` is too small
! If it is false, the next lines are tried.

? How large is `Option<&u32>`, if `&u32` has 8 bytes?
- 9 bytes
- 16 bytes
+ 8 bytes
! A reference is never 0, so 0 can mean `None`.

? Which pattern fits a list with at least two elements and takes only the first and the last?
- `[first, last]`
+ `[first, .., last]`
- `[first | last]`
! `..` stands for any number of elements between them, also none.

? What does "make illegal states unrepresentable" mean?
- Check all values at the beginning of each function
+ Choose types in which a wrong combination cannot be written
- Print an error for each wrong state
! What cannot be written down need not be tested.
```

## Common mistakes

- **Several `bool` fields for one state.** If two of them can never be true together, it is an enum.
- **`_ =>` too early.** Write the variants out. Your future self will thank you.
- **A text as a kind:** `if kind == "admin"`. Turn the text into an enum once, at the door.
- **`match` with `Some(x) => Some(...)`, `None => None`.** That is `map`.
- **`unwrap()` because it was quicker.** `let ... else` is just as short and has a second way.
- **A `clone()` only to please a `match`.** Usually `match &value` is enough.

## In production

- **Protocols and events:** an enum is the natural type for "a message can be A, B or C". The crate `serde` turns it into JSON and back, with the name of the variant as a mark.
- **`#[non_exhaustive]`** above a public enum tells other crates: "there may be more variants later, so please have a `_`". The standard library does this with `std::io::ErrorKind`.
- **Unknown values from outside:** a server can send a new status tomorrow. A variant `Other(String)` keeps old programs running.
- **Size:** in a list with a million enums, the largest variant counts. Measure with `size_of`.

## The same idea in other languages

| | Rust | Python | Go |
| --- | --- | --- | --- |
| Fixed list of values | `enum` | `enum.Enum` | `const` with `iota` |
| Variants with different values | `enum` | Several classes and `match` | An interface with several structs |
| Forgotten case | Does not compile | Only with a type checker | Not noticed |
| Nothing | `Option<T>` | `None` for every variable | `nil`, or the zero value |

The idea is old. It comes from ML, a language of the 1970s, where it is called *sum type* or *tagged union*. Swift, Kotlin, TypeScript and others have a form of it today.

## Oral questions

1. *What can a Rust enum do that a list of constants cannot?* ([Variants with luggage](#variants-with-luggage))
2. *Why is `null` called the billion-dollar mistake, and what does Rust do instead?* ([Why this matters](#why-this-matters))
3. *Why can `_` be dangerous in a `match`?* ([match must be complete](#match-must-be-complete))
4. *Explain "make illegal states unrepresentable" with an example.* ([States that cannot be wrong](#states-that-cannot-be-wrong))
5. *Why does an `Option<&T>` need no additional memory?* ([How it lies in memory](#how-it-lies-in-memory))

## Cheat sheet

| Want | Write |
| --- | --- |
| Type | `enum Payment { Cash { given: u32 }, Card(String), Voucher }` |
| All cases | `match p { Payment::Card(n) => ..., ... }` |
| One case | `if let Payment::Card(n) = &p { ... }` |
| One case or leave | `let Payment::Card(n) = p else { return };` |
| Yes or no | `matches!(p, Payment::Voucher)` |
| Several, range, condition | `1 \| 2`, `3..=9`, `n if n > 5`, `n @ 3..=9` |
| Value or default | `x.unwrap_or(0)` |
| Change the content | `x.map(\|n\| n + 1)` |
| Take out, leave `None` | `x.take()` |
| Take out, leave something | `std::mem::replace(&mut x, new)` |
| Number of a variant | `Level::Error as u8` |

## Primary sources

- [The Rust Programming Language, chapter 6: enums](https://doc.rust-lang.org/book/ch06-00-enums.html) and [chapter 19: patterns](https://doc.rust-lang.org/book/ch19-00-patterns.html)
- [The Rust Reference: patterns](https://doc.rust-lang.org/reference/patterns.html)
- [Standard library: `Option`](https://doc.rust-lang.org/std/option/enum.Option.html), with all its methods and the table of the types for which `None` is free
- [Tony Hoare: Null References, the Billion Dollar Mistake](https://www.infoq.com/presentations/Null-References-The-Billion-Dollar-Mistake-Tony-Hoare/), the talk of 2009

```next
win You can build a type with exactly as many values as there are truths. Bruna can no longer heat and brew at once.
hook In the worked example, a small `?` stood behind a function call, and an error travelled upwards by itself. How does it do that? And what does a good error say to the person who is called at three in the morning?
/programming/rust/15-errors/ | Errors
```
