---
title: Trait objects and conversions
description: dyn Trait and its table of methods, static and dynamic calls, From and Into, TryFrom, AsRef, Deref, operators and downcasting.
sidebar:
  label: Trait objects and conversions
  order: 18
---

*Tested with Rust 1.100.1 (edition 2024). Time: about 75 minutes with the lab.*

```story
Lena wants one list for the office: Bruna from the station, Pocket from the market, the boiler from the harbour. She writes `vec![bruna, pocket, boiler]`, and the compiler answers: *expected Bruna, found Pocket*.
"But they are all machines!" she calls out. "For you", says Ada. "For the memory, they are three things of different size. How is it supposed to know where the second one begins?"
Lena thinks of the cloakroom at the opera. There, all coats look alike, too: each one is a small number on a hook. The coat itself hangs somewhere else.
```

```guess
? A list holds references to machines of different types. The program calls `machine.name()` for each. How does it know which code to run?
- It tries all of them
- The compiler has written it down for each place in the list
+ Next to the address of the machine lies a second address: a table with its functions
! It is two arrows instead of one: one to the data, one to the table of methods. This table is called the vtable, and you will measure it in a minute.
```

## The basics first

### One list, different types

```bash
cargo new objects -q
cd objects
```

```rust
trait Machine {
    fn name(&self) -> String;
    fn degrees(&self) -> u32;
}

struct Bruna {
    branch: String,
}

struct Pocket {
    tenths: u32,
}

impl Machine for Bruna {
    fn name(&self) -> String {
        format!("Bruna ({})", self.branch)
    }
    fn degrees(&self) -> u32 {
        92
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

fn main() {
    let all: Vec<Box<dyn Machine>> = vec![
        Box::new(Bruna { branch: String::from("station") }),
        Box::new(Pocket { tenths: 885 }),
        Box::new(Bruna { branch: String::from("airport") }),
    ];
    for machine in &all {
        println!("{:<17} {}", machine.name(), machine.degrees());
    }
}
```

```text
Bruna (station)   92
Pocket            88
Bruna (airport)   92
```

Two new things, and both are simple:

1. **`Box::new(x)`** puts `x` into the heap and gives you the address, a small note of fixed size. The `Box` is the owner. You know this from `String` and `Vec`: the note on the stack, the content in the heap. A `Box` is the same for one single value.
2. **`dyn Machine`** means "**some** type that is a `Machine`, and which one, I only know at run time". *dyn* is short for *dynamic*.

So `Vec<Box<dyn Machine>>` is a cloakroom: all hooks are equally large, and on each hangs a number for something that lies in the heap.

Such a value is called a **trait object**.

### The two arrows

A `Box<dyn Machine>` consists of two addresses:

```scene
title Box<dyn Machine>: two arrows
b box 0,1 "Box<dyn Machine>" "2 addresses, 16 bytes"
d gear 55,0 "Data" "Bruna, station"
v book 55,2 "Table for Bruna" "vtable"
n run 100,1.3 "Bruna::name" "code"
g run 100,2.7 "Bruna::degrees" "code"
b -- d
b -- v
v -- n
v -- g
step The first arrow points to the data in the heap. | b>d "where" blue | hi d
step The second one points to a small table. For each type that is a `Machine`, there is exactly one in the program. | b>v "what it can do" purple | hi v
step For `machine.name()`, the program looks into the table: at which address is the function `name` of **this** type? | v>n "name()" green | hi v
step Then it jumps there and gives it the first arrow as `self`. | n>d "&self" green | hi n
```

You can see it from outside:

```rust
use std::fmt::Display;

fn main() {
    println!("Box<u8>           {}", size_of::<Box<u8>>());
    println!("Box<dyn Display>  {}", size_of::<Box<dyn Display>>());
    println!("&u8               {}", size_of::<&u8>());
    println!("&dyn Display      {}", size_of::<&dyn Display>());
}
```

```text
Box<u8>           8
Box<dyn Display>  16
&u8               8
&dyn Display      16
```

Do you remember `Box<dyn Error>` from the page about errors? Now you can read it: "an address in the heap, with some type that is an `Error`".

### From one type to another

The second topic of this page is conversions. You already know `String::from("Ada")`. `From` is a trait, and you can use it for your types, too:

```rust
struct Celsius(f64);
struct Fahrenheit(f64);

impl From<Celsius> for Fahrenheit {
    fn from(c: Celsius) -> Self {
        Fahrenheit(c.0 * 1.8 + 32.0)
    }
}

fn show(f: Fahrenheit) {
    println!("{} °F", f.0);
}

fn main() {
    let a = Fahrenheit::from(Celsius(100.0));
    show(a);
    show(Celsius(90.0).into());
}
```

```text
212 °F
194 °F
```

You write only `From`. `into()` is the same way seen from the other side, and you get it for free. It takes the target from the context: `show` wants a `Fahrenheit`.

:::tip[First visit?]
`Box<dyn Trait>` for mixed lists, and `From`/`into` for conversions: that is the core. "Enum, generic or dyn?" helps you to choose. `Deref`, operators and `Any` are for looking up.
:::

## Why this matters

Every program that can be **extended** needs this: a monitoring tool with plugins, a web server with a chain of filters, a logger that writes to a file, a screen or a network, depending on the settings. Which one it is stands in a file that is read at the start. The compiler cannot know it.

And conversions are the seams of a program. Most data errors happen there: a number that does not fit, a text that is cut off. You remember the first Ariane 5 rocket from the page about [values and types](/programming/rust/02-values-and-types/): a 64-bit decimal number had to become a 16-bit integer, and did not fit. In this lesson, you see which conversions can fail, and how the type says so.

## Objectives

After this page you can:

- build lists and fields with different types behind one trait
- explain the vtable, and what a dynamic call costs
- choose between enum, generics and `dyn`
- say which traits can be used as `dyn`, and how to make them fit
- write `From`, `TryFrom`, and use `AsRef` and `as` with care
- explain `Deref` and the automatic conversions of references
- define operators for your own types

## Prerequisites

- [Traits and generics](/programming/rust/17-traits/)
- [Errors](/programming/rust/15-errors/)

## Mental model

```mermaid
flowchart TD
  Q{"When is the type known?"}
  Q -->|"when compiling"| S["Generics, impl Trait<br/><b>static</b> call<br/>one copy of the code for each type"]
  Q -->|"only at run time"| D["dyn Trait<br/><b>dynamic</b> call<br/>one code, a table for each type"]
  Q -->|"it is one of few,<br/>all known to me"| E["enum<br/>match"]
```

- **Generics** are a tailor: for each customer, an own suit. It fits perfectly, and the workshop is full of suits.
- **`dyn`** is a coat rack: everything fits, if only it has a loop to hang it up.
- **An enum** is a box with labelled compartments: exactly these things, and no others.

## In depth

### Without a Box

`dyn Machine` alone has no known size, so it always needs something in front of it. `Box` is only one possibility:

```rust
use std::fmt::Display;

fn print_all(items: &[&dyn Display]) {
    for item in items {
        print!("{item} ");
    }
    println!();
}

fn choose(loud: bool) -> Box<dyn Display> {
    if loud { Box::new("COFFEE!") } else { Box::new(42) }
}

fn main() {
    let name = String::from("Ada");
    print_all(&[&name, &3, &'x', &2.5]);
    println!("{} {}", choose(true), choose(false));
}
```

```text
Ada 3 x 2.5 
COFFEE! 42
```

| Form | Means |
| --- | --- |
| `&dyn T` | Borrowed, only look |
| `&mut dyn T` | Borrowed, change |
| `Box<dyn T>` | Owned, one owner |
| `Rc<dyn T>`, `Arc<dyn T>` | Several owners (page 21, stage 5) |

`choose` shows a case that `impl Display` cannot do: in one branch it gives back a text, in the other a number. `impl Trait` always is **one** certain type.

### Enum, generic or dyn?

```rust
trait Shape {
    fn area(&self) -> f64;
}

struct Square(f64);
struct Circle(f64);

impl Shape for Square {
    fn area(&self) -> f64 {
        self.0 * self.0
    }
}

impl Shape for Circle {
    fn area(&self) -> f64 {
        std::f64::consts::PI * self.0 * self.0
    }
}

enum AnyShape {
    Square(Square),
    Circle(Circle),
}

fn by_generic<S: Shape>(shapes: &[S]) -> f64 {
    shapes.iter().map(|s| s.area()).sum()
}

fn by_dyn(shapes: &[Box<dyn Shape>]) -> f64 {
    shapes.iter().map(|s| s.area()).sum()
}

fn by_enum(shapes: &[AnyShape]) -> f64 {
    shapes
        .iter()
        .map(|s| match s {
            AnyShape::Square(s) => s.area(),
            AnyShape::Circle(c) => c.area(),
        })
        .sum()
}

fn main() {
    println!("{:.2}", by_generic(&[Square(2.0), Square(3.0)]));
    println!("{:.2}", by_dyn(&[Box::new(Square(2.0)), Box::new(Circle(1.0))]));
    println!("{:.2}", by_enum(&[AnyShape::Square(Square(2.0)), AnyShape::Circle(Circle(1.0))]));
}
```

```text
13.00
7.14
7.14
```

| | Generic | `dyn` | Enum |
| --- | --- | --- | --- |
| Mixed in one list | No | Yes | Yes |
| Others can add new types | Yes | Yes | No |
| Others can add new functions | No | No | Yes, a new `match` |
| Call | Direct, can be inlined | Through the table | `match`, can be inlined |
| Place in memory | In the list | Each in the heap, for `Box` | In the list, as large as the largest |
| Size of the program | Grows with each type | Small | Small |

**Recommendation:** you know all cases and they seldom change? Enum. It is chosen by the user, by a setting, or others should be able to add something? `dyn`. A function should be quick and works on one type at a time? Generic.

And the cost of a dynamic call? The jump through the table is about one to three nanoseconds. More important is what the compiler can **no longer** do: put the small function directly in the place of the call (*inlining*) and optimise across it. In an inner loop with a hundred million rounds, you notice it. For a logger, a plugin or a request to a database, never.

### Not every trait can be dyn

```rust fails
trait Copyable {
    fn copy_me(&self) -> Self;
    fn size(&self) -> usize;
}

impl Copyable for u32 {
    fn copy_me(&self) -> u32 {
        *self
    }
    fn size(&self) -> usize {
        4
    }
}

fn main() {
    let x: Box<dyn Copyable> = Box::new(5u32);
    println!("{} {}", x.size(), 5u32.copy_me());
}
```

```text
error[E0038]: the trait `Copyable` is not dyn compatible
  --> src/main.rs:16:20
   |
16 |     let x: Box<dyn Copyable> = Box::new(5u32);
   |                    ^^^^^^^^ `Copyable` is not dyn compatible
   |
note: for a trait to be dyn compatible it needs to allow building a vtable
      for more information, visit <https://doc.rust-lang.org/reference/items/traits.html#dyn-compatibility>
  --> src/main.rs:2:26
   |
 1 | trait Copyable {
   |       -------- this trait is not dyn compatible...
 2 |     fn copy_me(&self) -> Self;
   |                          ^^^^ ...because method `copy_me` references the `Self` type in its return type
   = help: consider moving `copy_me` to another trait
   = help: only type `u32` implements `Copyable`; consider using it directly instead.

For more information about this error, try `rustc --explain E0038`.
error: could not compile `objects` (bin "objects") due to 1 previous error
```

The table can only hold functions that look the same for all types. `-> Self` does not: once a `u32` comes back, once a `Bruna`. How much place should the caller reserve? A trait that fits is called **dyn compatible** (in older texts: *object safe*). The conditions for its methods:

- `Self` does not appear as a parameter or result (only as `&self`, `&mut self`, `self: Box<Self>` and similar)
- no generic parameters of their own, such as `fn f<T>(&self, x: T)`
- at least one `self` in front

Methods that do not fit can be left out of the table with `where Self: Sized`. `Sized` is an ability that the compiler itself gives to every type whose size is known while building. A `u32` has it, `Bruna` has it. `dyn Shape` does not, because anything could be behind it. So the line says: "this method exists only for real types, not for `dyn`." Then the rest is usable as `dyn`:

```rust
trait Shape {
    fn area(&self) -> f64;

    fn doubled(&self) -> Self
    where
        Self: Sized;
}

struct Square(f64);

impl Shape for Square {
    fn area(&self) -> f64 {
        self.0 * self.0
    }
    fn doubled(&self) -> Self {
        Square(self.0 * 2.0)
    }
}

fn main() {
    let big = Square(1.5).doubled();
    let shape: Box<dyn Shape> = Box::new(big);
    println!("{}", shape.area());
}
```

```text
9
```

### Composing: a wrapper around anything

The strength of trait objects shows when they contain each other:

```rust
trait Output {
    fn write(&mut self, line: &str);
}

struct Screen;

impl Output for Screen {
    fn write(&mut self, line: &str) {
        println!("{line}");
    }
}

struct Numbered {
    count: u32,
    inner: Box<dyn Output>,
}

impl Output for Numbered {
    fn write(&mut self, line: &str) {
        self.count += 1;
        self.inner.write(&format!("{:>3} {line}", self.count));
    }
}

struct Only {
    word: String,
    inner: Box<dyn Output>,
}

impl Output for Only {
    fn write(&mut self, line: &str) {
        if line.contains(&self.word) {
            self.inner.write(line);
        }
    }
}

fn build(numbered: bool, only: Option<&str>) -> Box<dyn Output> {
    let mut output: Box<dyn Output> = Box::new(Screen);
    if numbered {
        output = Box::new(Numbered { count: 0, inner: output });
    }
    if let Some(word) = only {
        output = Box::new(Only { word: word.to_string(), inner: output });
    }
    output
}

fn main() {
    let mut output = build(true, Some("ERROR"));
    for line in ["INFO start", "ERROR no water", "INFO heating", "ERROR no milk"] {
        output.write(line);
    }
}
```

```text
  1 ERROR no water
  2 ERROR no milk
```

Each layer only knows: "behind me is some `Output`". The settings decide at run time how the chain looks. The **middleware** of web servers works like this, as do the layers of a compressed, encrypted network connection.

### Conversions that can fail

`From` must **always** work. If it can go wrong, the trait is `TryFrom`, and it gives a `Result`:

```rust
#[derive(Debug, Clone, Copy, PartialEq)]
struct Percent(u8);

impl TryFrom<i64> for Percent {
    type Error = String;

    fn try_from(value: i64) -> Result<Self, Self::Error> {
        match u8::try_from(value) {
            Ok(n) if n <= 100 => Ok(Percent(n)),
            _ => Err(format!("{value} is not between 0 and 100")),
        }
    }
}

fn main() {
    println!("{:?}", Percent::try_from(80));
    println!("{:?}", Percent::try_from(300));
    let level: Result<Percent, _> = 12.try_into();
    println!("{level:?}");
    println!("{} {:?} {:?}", u64::from(7u32), u8::try_from(300i32), i32::try_from(5u64));
}
```

```text
Ok(Percent(80))
Err("300 is not between 0 and 100")
Ok(Percent(12))
7 Err(TryFromIntError(PosOverflow)) Ok(5)
```

Whoever writes `TryFrom` gets `try_into()` for free, as `From` brings `into()`. The target comes from the type on the left.

And the word `as`? It never fails, and that is exactly the danger:

```rust
fn main() {
    println!("{} {} {}", 300_i32 as u8, -1_i32 as u32, 3.99 as i32);
    println!("{} {}", 40_000.0 as i16, f64::NAN as i32);
}
```

```text
44 4294967295 3
32767 0
```

| Way | If it does not fit | Take it |
| --- | --- | --- |
| `u64::from(x)`, `x.into()` | Exists only where it always fits | First choice |
| `u8::try_from(x)?` | `Err` | If it can go wrong |
| `x as u8` | Silently cuts off. Decimal numbers stop at the limit | Only if you want exactly this |

With `try_from`, the number that was too large for Ariane 5 is an `Err`, and the compiler asks what you want to do with it. This question was what was missing there. With `as`, it would be a wrong number without a word.

### AsRef: be friendly to your callers

`std::fs::read_to_string` accepts a `&str`, a `String`, a `Path`. How?

```rust
use std::path::Path;

fn extension(path: impl AsRef<Path>) -> String {
    match path.as_ref().extension() {
        Some(e) => e.to_string_lossy().to_string(),
        None => String::from("none"),
    }
}

fn greet(name: impl Into<String>) -> String {
    let mut name: String = name.into();
    name.insert_str(0, "Hello ");
    name
}

fn main() {
    println!("{} {}", extension("menu.txt"), extension(String::from("Makefile")));
    println!("{} / {}", greet("Ada"), greet(String::from("Ben")));
}
```

```text
txt none
Hello Ada / Hello Ben
```

- `impl AsRef<Path>`: "give me something that can be **looked at** as a path". Costs nothing.
- `impl Into<String>`: "I need to **own** a `String` in the end". If the caller has one already, it is moved and not copied.

(`to_string_lossy()` turns the text of a path into a normal text. File names on Linux need not be valid UTF-8, and bad parts are replaced.)

### Deref: why &String fits for &str

On the page about strings, a `&String` was accepted where a `&str` was wanted. That is the trait `Deref`:

```rust
use std::ops::Deref;

struct Checked {
    text: String,
}

impl Checked {
    fn new(text: &str) -> Option<Self> {
        (!text.is_empty()).then(|| Self { text: text.to_string() })
    }
}

impl Deref for Checked {
    type Target = str;

    fn deref(&self) -> &str {
        &self.text
    }
}

fn length(text: &str) -> usize {
    text.len()
}

fn main() {
    if let Some(name) = Checked::new("Latte") {
        println!("{} {} {}", length(&name), name.to_uppercase(), name.starts_with('L'));
    }
    let boxed = Box::new(String::from("Tea"));
    println!("{}", length(&boxed));
}
```

```text
5 LATTE true
3
```

`Deref` says: "if you look **through** me, you see this". The compiler goes along this chain by itself, as far as necessary: `&Box<String>` to `&String` to `&str`. This is the **deref coercion**. And the dot for methods does the same: that is why `name.to_uppercase()` works, although `Checked` has no such method.

Use `Deref` only for types that **wrap** something: smart pointers and strict newtypes such as this one. It is not a replacement for inheritance.

### Operators for your types

`a + b` is short for `a.add(b)`, from the trait `Add`:

```rust
use std::iter::Sum;
use std::ops::{Add, AddAssign, Index, Mul, Neg};

#[derive(Debug, Clone, Copy, PartialEq, Default)]
struct Cents(i64);

impl Add for Cents {
    type Output = Cents;
    fn add(self, other: Cents) -> Cents {
        Cents(self.0 + other.0)
    }
}

impl Mul<i64> for Cents {
    type Output = Cents;
    fn mul(self, times: i64) -> Cents {
        Cents(self.0 * times)
    }
}

impl Neg for Cents {
    type Output = Cents;
    fn neg(self) -> Cents {
        Cents(-self.0)
    }
}

impl AddAssign for Cents {
    fn add_assign(&mut self, other: Cents) {
        *self = *self + other;
    }
}

impl Sum for Cents {
    fn sum<I: Iterator<Item = Cents>>(items: I) -> Cents {
        items.fold(Cents::default(), Add::add)
    }
}

struct Menu(Vec<(&'static str, Cents)>);

impl Index<&str> for Menu {
    type Output = Cents;
    fn index(&self, name: &str) -> &Cents {
        match self.0.iter().find(|(n, _)| *n == name) {
            Some((_, price)) => price,
            None => panic!("no drink called {name:?}"),
        }
    }
}

fn main() {
    let menu = Menu(vec![("Latte", Cents(420)), ("Tea", Cents(280))]);
    let mut bill = menu["Latte"] * 2 + menu["Tea"];
    bill += -Cents(100);
    println!("{bill:?}");
    println!("{:?}", menu.0.iter().map(|(_, p)| *p).sum::<Cents>());
}
```

```text
Cents(1020)
Cents(700)
```

| You write | Trait and method | Here |
| --- | --- | --- |
| `a + b` | `Add`, `add` | `type Output` says which type comes out |
| `a += b` | `AddAssign`, `add_assign` | changes `a`, gives nothing back |
| `-a` | `Neg`, `neg` | |
| `a * 2` | `Mul<i64>`, `mul` | the type in the brackets is the one on the **right** |
| `menu["Tea"]` | `Index<&str>`, `index` | the method gives a reference, and Rust puts the `*` in front of it for you |
| `.sum::<Cents>()` | `Sum`, `sum` | says how a whole row is added up |

In `Sum`, `fold` begins with zero and adds one after the other. `Add::add` is the plus as a function. You could also write a loop.

What is **missing** is the best part: `Cents * Cents` does not exist, and neither does `Cents + 5`. Both are nonsense, and both do not compile. An operator should do what everybody expects from it. `+` for "add a file to an archive" is funny only once.

### Back to the real type

Sometimes you have a `Box<dyn Error>` and want to know whether it is a certain error. For errors, there is `downcast_ref`:

```rust
use std::error::Error;
use std::io;

fn work(kind: u32) -> Result<(), Box<dyn Error>> {
    match kind {
        0 => std::fs::read_to_string("none.txt").map(|_| ())?,
        _ => "x".parse::<u32>().map(|_| ())?,
    }
    Ok(())
}

fn main() {
    for kind in [0, 1] {
        let Err(problem) = work(kind) else { continue };
        match problem.downcast_ref::<io::Error>() {
            Some(e) if e.kind() == io::ErrorKind::NotFound => println!("no file, that is fine"),
            Some(e) => println!("other file problem: {e}"),
            None => println!("something else: {problem}"),
        }
    }
}
```

```text
no file, that is fine
something else: invalid digit found in string
```

(In `work`, both arms of the `match` must give the same type. So `.map(|_| ())` replaces the good value, once a text and once a number, by "nothing". The `?` leaves the function if there is an error, and packs it into the `Box`.)

`downcast_ref::<T>()` asks: "are you really a `T`?" and gives an `Option<&T>`. For all other types, the trait `std::any::Any` offers the same. Use it seldom. If you need it often, an enum would have been the better choice.

## Worked example

The office wants to be told when something is wrong, in different ways: on the screen, in a file, or as an SMS in urgent cases only. Which ones are active stands in a settings text. Later, there will be more.

**1. Enum, generic or `dyn`?** The settings decide at run time, several at once, and the list will grow. So `dyn`.

**2. What do all have in common?** They receive a message with an urgency. They can fail. So: `fn send(&mut self, message: &Message) -> Result<(), String>`.

**3. From text to type:** each line of the settings becomes a `Box<dyn Channel>`. That can fail, so a `Result`.

```rust
struct Message<'a> {
    urgent: bool,
    text: &'a str,
}

trait Channel {
    fn name(&self) -> &str;
    fn send(&mut self, message: &Message) -> Result<(), String>;
}

struct Screen;

struct Memory {
    name: String,
    lines: Vec<String>,
    limit: usize,
}

struct OnlyUrgent(Box<dyn Channel>);

impl Channel for Screen {
    fn name(&self) -> &str {
        "screen"
    }
    fn send(&mut self, message: &Message) -> Result<(), String> {
        println!("  screen shows: {}", message.text);
        Ok(())
    }
}

impl Channel for Memory {
    fn name(&self) -> &str {
        &self.name
    }
    fn send(&mut self, message: &Message) -> Result<(), String> {
        if self.lines.len() == self.limit {
            return Err(format!("full after {} messages", self.limit));
        }
        self.lines.push(message.text.to_string());
        Ok(())
    }
}

impl Channel for OnlyUrgent {
    fn name(&self) -> &str {
        self.0.name()
    }
    fn send(&mut self, message: &Message) -> Result<(), String> {
        if message.urgent { self.0.send(message) } else { Ok(()) }
    }
}

fn channel(line: &str) -> Result<Box<dyn Channel>, String> {
    let words: Vec<&str> = line.split(' ').collect();
    Ok(match words.as_slice() {
        ["screen"] => Box::new(Screen),
        ["memory", name, limit] => Box::new(Memory {
            name: name.to_string(),
            lines: Vec::new(),
            limit: limit.parse().map_err(|_| format!("bad limit {limit:?}"))?,
        }),
        ["urgent", ..] => Box::new(OnlyUrgent(channel(&words[1..].join(" "))?)),
        _ => return Err(format!("unknown channel {line:?}")),
    })
}

fn main() -> Result<(), String> {
    let settings = "screen\nurgent memory sms 1";
    let mut channels = settings.lines().map(|line| channel(line)).collect::<Result<Vec<_>, _>>()?;

    let messages = [
        Message { urgent: false, text: "milk is low" },
        Message { urgent: true, text: "no water" },
        Message { urgent: true, text: "smoke" },
    ];
    for message in &messages {
        println!("{}", message.text);
        for channel in &mut channels {
            if let Err(problem) = channel.send(message) {
                println!("  {} failed: {problem}", channel.name());
            }
        }
    }
    println!("{:?}", channel("pigeon").map(|c| c.name().to_string()));
    Ok(())
}
```

```text
milk is low
  screen shows: milk is low
no water
  screen shows: no water
smoke
  screen shows: smoke
  sms failed: full after 1 messages
Err("unknown channel \"pigeon\"")
```

**4. Look at `OnlyUrgent`.** It is not a new way of sending, but a rule around **any** way. "Urgent" for the screen would need no new line of code, only `urgent screen` in the settings.

**5. If one channel fails, the others still get their turn.** The error is reported, and the loop goes on. That is a decision, made in one place.

**What you should remember:** find the smallest common ability. Small traits can be combined, large ones cannot.

## Demo lab

1. `./18-trait-objects/setup.sh`, then `cd ~/rust-labs/18-trait-objects`.
2. You build a chain of rules that tests orders before they go to the kitchen: at most 10 cups, only known drinks, no milk coffee after 11 o'clock (Zoë's rule). `TASK.md` has the details.
3. Write the trait `Rule`, three types, and a function that builds the `Vec<Box<dyn Rule>>` from the text in `rules.txt`.
4. Write `Not(Box<dyn Rule>)`, which turns any rule around.
5. Change `rules.txt` and run it again, without compiling. That is what `dyn` is for.
6. `cargo run -q | diff - expected.txt && echo "Same!"`
7. `./18-trait-objects/teardown.sh`

## Exercises

**Recall**

1. What are the two addresses in a `Box<dyn Trait>`?
2. Which trait do you write so that `x.into()` works?
3. What does `300 as u8` give, and why?

**Apply**

4. Write a trait `Animal` with `sound(&self) -> &str`, three types, and a function that prints the sounds of a mixed list.
5. Write `TryFrom<&str>` for `enum Size { Small, Large }`, for `"S"` and `"L"`.
6. Give `struct Point { x: i32, y: i32 }` the operators `+` and `-`.

**Troubleshoot**

7. `error[E0277]: the size for values of type dyn Machine cannot be known at compilation time`. The line is `let v: Vec<dyn Machine>`. What is missing?
8. `error[E0038]: the trait Store is not dyn compatible`. The trait has `fn load<T>(&self, key: &str) -> T`. Name two ways.
9. `error[E0277]: the trait bound Cents: From<f64> is not satisfied`. Should you write it?

**Design**

10. A tool converts pictures: PNG, JPEG, WebP. You write all three yourself. A later version should allow plugins of other people. What do you take today, and what later?
11. A function takes `&Vec<String>`. What would be friendlier? And `&Box<dyn Machine>`?
12. A type `Port(u16)`: which conversions from and to numbers do you offer, with which traits? Port 0 is not allowed.

<details>
<summary>Solutions</summary>

1. The address of the data and the address of the vtable, the table with the functions of its real type.
2. `From`, for the target type. `Into` comes by itself.
3. 44. Only the lowest 8 bits stay: 300 - 256.
4. and 5. and 6.

   ```rust
   use std::ops::{Add, Sub};

   trait Animal {
       fn sound(&self) -> &str;
   }

   struct Dog;
   struct Cat;
   struct Parrot(String);

   impl Animal for Dog {
       fn sound(&self) -> &str {
           "woof"
       }
   }

   impl Animal for Cat {
       fn sound(&self) -> &str {
           "meow"
       }
   }

   impl Animal for Parrot {
       fn sound(&self) -> &str {
           &self.0
       }
   }

   fn concert(animals: &[Box<dyn Animal>]) -> String {
       animals.iter().map(|a| a.sound()).collect::<Vec<_>>().join(" ")
   }

   #[derive(Debug)]
   enum Size {
       Small,
       Large,
   }

   impl TryFrom<&str> for Size {
       type Error = String;

       fn try_from(text: &str) -> Result<Self, String> {
           match text {
               "S" => Ok(Self::Small),
               "L" => Ok(Self::Large),
               other => Err(format!("no such size: {other}")),
           }
       }
   }

   #[derive(Debug, Clone, Copy, PartialEq)]
   struct Point {
       x: i32,
       y: i32,
   }

   impl Add for Point {
       type Output = Point;
       fn add(self, o: Point) -> Point {
           Point { x: self.x + o.x, y: self.y + o.y }
       }
   }

   impl Sub for Point {
       type Output = Point;
       fn sub(self, o: Point) -> Point {
           Point { x: self.x - o.x, y: self.y - o.y }
       }
   }

   fn main() {
       println!("{}", concert(&[Box::new(Dog), Box::new(Cat), Box::new(Parrot("Error 4".into()))]));
       println!("{:?} {:?} {:?}", Size::try_from("S"), Size::try_from("L"), Size::try_from("M"));
       let (a, b) = (Point { x: 3, y: 4 }, Point { x: 1, y: 1 });
       println!("{:?} {:?}", a + b, a - b);
   }
   ```

   ```text
   woof meow Error 4
   Ok(Small) Ok(Large) Err("no such size: M")
   Point { x: 4, y: 5 } Point { x: 2, y: 3 }
   ```

7. Something of fixed size in front: `Vec<Box<dyn Machine>>` or `Vec<&dyn Machine>`.
8. Give back something fixed, such as `Vec<u8>` or a `String`, and convert outside. Or put `where Self: Sized` on this method and offer a second one for `dyn`.
9. Better not. 4.2 is not exactly 4.20 euros, and it is not clear whether cents or euros are meant. Offer named functions: `Cents::from_euros(...)`.
10. Today an enum: all cases are known, and the compiler checks completeness. Later a trait with `Box<dyn Format>` for the plugins. The enum can then implement the trait, too.
11. `&[String]`, or `&[impl AsRef<str>]`. And `&dyn Machine`: then everything fits, not only what lies in a `Box`.
12. `TryFrom<u16>` (fails with 0) and `From<Port> for u16` (always works). In addition `FromStr` for texts, and `Display`.

</details>

## Break-fix scenario

Time limit: 15 minutes. `./18-trait-objects/break.sh`, then `~/rust-labs/18-trait-objects-broken`.

**The message:** "The invoices for large customers are wrong. 700 euros become 44.64, nobody notices it, and the program has no errors."

<details>
<summary>Solution</summary>

1. Search for `as` in the code: `grep -n " as " src/main.rs`. In `Cents::from_euros` stands `(euros * 100.0).round() as u32 as u16`, and in the total `sum as u16`. The largest `u16` is 65,535, so 655.35 euros.
2. 70,000 cents `as u16`: 70,000 - 65,536 = 4,464. That is the 44.64. It is a silent cut.
3. The type inside becomes `u64`. For the exchange format of the old cash desk, which really can only do 16 bits, write `u16::try_from(total)`, and hand the error on. Better no invoice than a wrong one.
4. `from_euros(4.2)` works with a decimal number, which is only nearly 4.2. The solution takes euros and cents as two whole numbers, `Cents::new(4, 20)`.
5. `cargo clippy -- -W clippy::cast_possible_truncation -W clippy::cast_sign_loss` finds all such places. Switch it on for programs that deal with money.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? You want a list with values of different types that all have the trait `Machine`. Which type?
- `Vec<Machine>`
+ `Vec<Box<dyn Machine>>`
- `Vec<impl Machine>`
! Each `Box` is equally large, no matter what it points to.

? What does `Box::new(x)` do?
+ It puts `x` into the heap and gives you the address as the owner
- It copies `x`
- It makes `x` unchangeable
! A note on the stack, the content in the heap.

? How large is a `&dyn Display` on a 64-bit computer?
- 8 bytes
+ 16 bytes
- It depends on the type
! Two addresses: data and vtable.

? What is the vtable?
- A list of all variables
+ A table with the addresses of the functions of a type
- A part of the heap
! There is one for each pair of type and trait.

? Which conversion can fail and says so in its type?
- `From`
+ `TryFrom`
- `as`
! It gives a `Result`. `as` cuts off silently.

? What does `300 as u8` give? Type the number.
= 44
! 300 - 256.

? You implement `From<A> for B`. What do you get for free?
+ `Into<B>` for `A`
- `From<B> for A`
- `TryFrom<B> for A`
! The way back does not come by itself.

? All four cases are known, and each needs a different treatment in several functions. What is the first choice?
- `Box<dyn Trait>`
+ An enum
- `Any`
! With it, the compiler checks that no case is forgotten.

? Which trait makes a `&String` fit for a `&str`? Type its name.
= Deref
! The compiler follows the chain by itself.

? Why can a trait with `fn copy_me(&self) -> Self` not be used as `dyn`?
- `Self` is a reserved word
+ The caller would not know how large the result is
- It has no default
! With `where Self: Sized`, such a method can be left out of the table.
```

## Common mistakes

- **`Box<dyn Trait>` out of habit** from object-oriented languages. Ask first whether an enum is enough.
- **`as` between numbers without thinking.** Take `from` or `try_from`.
- **`&Box<dyn T>`, `&String`, `&Vec<T>` as parameters.** `&dyn T`, `&str`, `&[T]` are friendlier.
- **`impl Into` and not `impl From`.** Write `From`, then you have both.
- **`Deref` for inheritance.** "A `Manager` derefs to `Employee`" confuses every reader.
- **Large traits with 15 methods.** Every implementation and every test double must have them all.

## In production

- **Which part of a service is `dyn`?** Typically the edges: storage, clock, notification. They are chosen at the start, and the call is slow anyway.
- **`Box<dyn Trait + Send + Sync>`** is what you see in services with threads. The additions say: may go to another thread. Stage 5 explains them.
- **Plugins from other files:** Rust has no fixed format for compiled code between versions of the compiler. So real plugins run as own processes, with a C interface, or as WebAssembly (stage 7).
- **Clippy** has a group of lints for conversions, in `clippy::pedantic`: `cast_possible_truncation`, `cast_precision_loss`, `cast_sign_loss`.

## The same idea in other languages

| | Rust | [Python](/programming/python/14-data-model/) | [Go](/programming/go/10-interfaces/) |
| --- | --- | --- | --- |
| Mixed list | `Vec<Box<dyn T>>` | Every list | `[]T` with an interface `T` |
| Table of methods | Only with `dyn` | Always, a dictionary for each class | For each interface value |
| Two arrows | `dyn` is data + vtable | One, to the object | An interface value is type + data |
| Asking for the real type | `downcast_ref` | `isinstance` | `x.(T)`, `switch x.(type)` |
| Own operators | Traits such as `Add` | `__add__` | Not possible |
| Conversion of numbers | `from`, `try_from`, `as` | `int(x)`, never cuts | `uint8(x)`, cuts silently |

In Go, every interface is "dyn", and in Python, everything is. Rust lets you choose for each place, and you can see the choice in the code.

## Oral questions

1. *What happens at the call `machine.name()` for a `Box<dyn Machine>`?* ([The two arrows](#the-two-arrows))
2. *Enum, generics, `dyn`: how do you decide?* ([Enum, generic or dyn?](#enum-generic-or-dyn))
3. *What costs more in a dynamic call than the jump itself?* ([Enum, generic or dyn?](#enum-generic-or-dyn))
4. *Why is `as` dangerous, and what do you take instead?* ([Conversions that can fail](#conversions-that-can-fail))
5. *What does `Deref` do, and when should you not implement it?* ([Deref](#deref-why-string-fits-for-str))

## Cheat sheet

| Want | Write |
| --- | --- |
| Mixed list | `Vec<Box<dyn Machine>>` |
| Borrowed | `fn show(m: &dyn Machine)` |
| Chosen at run time | `fn build(...) -> Box<dyn Machine>` |
| Always works | `impl From<A> for B`, `a.into()` |
| Can fail | `impl TryFrom<A> for B`, `B::try_from(a)?` |
| Number to number | `u64::from(x)`, `u8::try_from(x)?` |
| Accept many texts or paths | `impl AsRef<str>`, `impl AsRef<Path>`, `impl Into<String>` |
| Look through a wrapper | `impl Deref for W { type Target = T; ... }` |
| `+` | `impl Add for T { type Output = T; ... }` |
| Method not for `dyn` | `where Self: Sized` |
| What is it really? | `e.downcast_ref::<io::Error>()` |

## Primary sources

- [The Rust Programming Language, chapter 18: object-oriented features](https://doc.rust-lang.org/book/ch18-00-oop.html)
- [The Rust Reference: trait objects](https://doc.rust-lang.org/reference/types/trait-object.html) and [dyn compatibility](https://doc.rust-lang.org/reference/items/traits.html#dyn-compatibility)
- [Standard library: `std::convert`](https://doc.rust-lang.org/std/convert/) and [`std::ops`](https://doc.rust-lang.org/std/ops/)
- [Ariane 5, Flight 501 Failure](http://sunnyday.mit.edu/nasa-class/Ariane5-report.html), the report of the inquiry board

```next
win One list for all machines, and rules that can be plugged together like building blocks.
hook In the last pages, small functions without a name appeared again and again: `|d| d.name`, `|| problem()`. Some of them **remember** things from their surroundings. How does that work, if nobody owns anything twice?
/programming/rust/19-closures/ | Closures
```
