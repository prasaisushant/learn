---
title: Errors
description: Result, the question mark, own error types, the chain of causes, thiserror and anyhow, and when a panic is right.
sidebar:
  label: Errors
  order: 15
---

*Tested with Rust 1.100.1 (edition 2024), thiserror 2 and anyhow 1. Time: about 80 minutes with the lab.*

```story
Three o'clock at night. The telephone of Ada rings. "Bruna at the airport is standing still", says a tired voice. "On the display, it says: *Error 4*."
Ada opens the old manual. Page 212: "*Error 4: general error.*" She drives through the whole city, opens the machine, and searches for one and a half hours. The water tank had not been pushed in properly.
The program had known it all the time. It knew **which** sensor, **which** value, and **what it had wanted to do**. It just told nobody.
```

```guess
? A program cannot open a file. Which message helps the person who is called at night most?
- Error 2
- No such file or directory
+ cannot read the price list "/etc/cafe/prices.txt": No such file or directory
! The second one is right, but which file? The third one says **what** was tried, **with what**, and **why** it failed. Building such messages is a craft, and you learn it here.
```

## The basics first

### Things go wrong, and the type says so

```bash
cargo new errors -q
cd errors
```

```rust
fn main() {
    println!("{:?}", "42".parse::<u32>());
    println!("{:?}", "4x2".parse::<u32>());
    println!("{:?}", std::fs::read_to_string("prices.txt"));
}
```

```text
Ok(42)
Err(ParseIntError { kind: InvalidDigit })
Err(Os { code: 2, kind: NotFound, message: "No such file or directory" })
```

(`Os` means that the error comes from the operating system. `code: 2` is its number there, "no such file", the same in every Linux program. `kind` is Rust's own name for it, good for comparing.)

A text need not be a number. A file need not exist. So `parse` and `read_to_string` do not simply give a number or a text, but a **`Result`**: an envelope with two forms.

- `Ok(42)`: it worked, and here is the value.
- `Err(...)`: it did not work, and here is the reason.

You must open the envelope to get to the value, and then you see both cases. There are no invisible errors that jump out of a function, as in many other languages. If a function can fail, its type says `Result`.

### Hand it on by hand

Suppose there is a file with two numbers, the price and the number of cups:

```bash
printf '420\n3\n' > order.txt
```

A function reads it and multiplies. **Three** things can fail: reading, the first number, the second number. By hand, it looks like this:

```rust norun
fn total(path: &str) -> Result<u32, String> {
    let text = match std::fs::read_to_string(path) {
        Ok(text) => text,
        Err(problem) => return Err(problem.to_string()),
    };
    // ... and the same twice more for the numbers
}
```

"If it is good, unpack it. If not, leave the function with the error." You would write these four lines hundreds of times. Rust has one character for them.

### The question mark

```rust
use std::error::Error;

fn total(path: &str) -> Result<u32, Box<dyn Error>> {
    let text = std::fs::read_to_string(path)?;
    let mut lines = text.lines();
    let price: u32 = lines.next().unwrap_or("").parse()?;
    let cups: u32 = lines.next().unwrap_or("").parse()?;
    Ok(price * cups)
}

fn main() {
    for path in ["order.txt", "other.txt", "Cargo.toml"] {
        match total(path) {
            Ok(cents) => println!("{path}: {cents}"),
            Err(problem) => println!("{path}: {problem}"),
        }
    }
}
```

```text
order.txt: 1260
other.txt: No such file or directory (os error 2)
Cargo.toml: invalid digit found in string
```

- `?` behind a `Result` means: **`Ok`? Unpack and go on. `Err`? Leave the function at once with this error.**
- `Ok(price * cups)` at the end packs the good result into its envelope.
- `Box<dyn Error>` is the type for "any error at all". You will understand its parts on the page about [trait objects](/programming/rust/18-trait-objects/). Until then, read it as one word. You need it here, because a file error and a number error are different types.

```scene
title The way of an error upwards
m person 0,1 "main()" "decides"
t file 50,1 "total()" "hands on"
r disk 100,0.4 "read_to_string()" "tries"
p gear 100,1.8 "parse()" "tries"
m -- t
t -- r
t -- p
step `main` asks for the total of `other.txt`. | m>t "total(...)?" blue | hi m
step `total` wants to read the file. | t>r "read" blue | hi t
step There is no such file. An `Err` comes back. | r>t "Err(not found)" red | hi r
step The `?` sees the `Err` and leaves at once. The two `parse` lines are never reached. | t>m "Err(not found)" red | hi t
step `main` is the place that knows what should happen: print it and go on with the next file. | | hi m
```

The rule for the whole page: **the place that notices an error seldom knows what to do about it.** So it hands the error on, until somebody knows.

:::tip[First visit?]
`Result`, `?` and `Box<dyn Error>`: this is enough for most small programs, and for the lab. "When to panic" is the next most important part.
:::

## Why this matters

On 18 November 2025, a large part of the internet showed error pages for hours: Cloudflare had a failure. A file with settings had suddenly become twice as large as usual, and a program had a fixed upper limit. The program was written in Rust. It **noticed** the problem correctly and got an `Err`. And then stood in the code: `.unwrap()`. It ended the thread, again and again, all over the world.

Rust does not prevent errors. It makes them visible. What happens then is your decision, and `unwrap` is a decision, too.

## Objectives

After this page you can:

- read and write functions with `Result`, and use `?`
- change errors with `map_err` and give them context
- write an own error type with `Display`, `Error` and `From`
- use `thiserror` for libraries and `anyhow` for programs, and say why
- print a chain of causes
- decide between `Result`, `Option` and a panic
- end a program with a good message and the right exit code

## Prerequisites

- [Enums and pattern matching](/programming/rust/14-enums/)
- [A complete small program](/programming/rust/06-input-and-programs/)

## Mental model

```mermaid
flowchart TD
  A["Something did not work"] --> B{"Can it happen<br/>in a correct program?"}
  B -->|"yes: file missing, network, input"| C{"Is there<br/>a reason to tell?"}
  C -->|yes| R["Result"]
  C -->|"no, there is just nothing"| O["Option"]
  B -->|"no: only if a programmer<br/>made a mistake"| P["panic!"]
```

Think of a parcel service. **`Result`**: the parcel comes back with a slip: "nobody at home". Every day, thousands of times, no drama. **`Option`**: there is no parcel for you today. **Panic**: the lorry has no floor. Stop everything, something is fundamentally wrong.

## In depth

### What ? does exactly

`let x = f()?;` is short for:

```rust norun
let x = match f() {
    Ok(value) => value,
    Err(error) => return Err(From::from(error)),
};
```

Two things are important:

1. It is a `return`. So the function itself must give back a `Result` (or an `Option`, then `?` leaves with `None`).
2. `From::from(error)` **converts** the error into the error type of your function, if there is a way. That is how a file error became a `Box<dyn Error>`.

If the function gives nothing back, you get a well-known message:

```rust fails
fn main() {
    let text = std::fs::read_to_string("prices.txt")?;
    println!("{text}");
}
```

```text
error[E0277]: the `?` operator can only be used in a function that returns `Result` or `Option` (or another type that implements `FromResidual`)
 --> src/main.rs:2:53
  |
1 | fn main() {
  | --------- this function should return `Result` or `Option` to accept `?`
2 |     let text = std::fs::read_to_string("prices.txt")?;
  |                                                     ^ cannot use the `?` operator in a function that returns `()`
  |
help: consider adding return type
  |
1 ~ fn main() -> Result<(), Box<dyn std::error::Error>> {
2 |     let text = std::fs::read_to_string("prices.txt")?;
3 |     println!("{text}");
4 +     Ok(())
  |

For more information about this error, try `rustc --explain E0277`.
error: could not compile `errors` (bin "errors") due to 1 previous error
```

Even `main` may give back a `Result`. The compiler suggests it. If it is an `Err`, the program prints it and ends with exit code 1:

```rust panics
use std::error::Error;

fn main() -> Result<(), Box<dyn Error>> {
    let text = std::fs::read_to_string("prices.txt")?;
    println!("{text}");
    Ok(())
}
```

```text
Error: Os { code: 2, kind: NotFound, message: "No such file or directory" }
```

It is printed with `{:?}`, the form for programmers. For small tools it is fine. For users, there is something better below.

### Working with a Result

`Result` has the same helpers as `Option`, plus some for the error side:

```rust
fn main() {
    let good: Result<u32, String> = Ok(92);
    let bad: Result<u32, String> = Err(String::from("sensor is silent"));

    println!("{} {}", good.clone().unwrap_or(0), bad.clone().unwrap_or(0));
    println!("{:?} {:?}", good.clone().map(|d| d + 1), bad.clone().map(|d| d + 1));
    println!("{:?}", bad.clone().map_err(|e| format!("tank: {e}")));
    println!("{:?} {:?}", good.clone().ok(), bad.clone().ok());
    println!("{:?}", bad.clone().or_else(|_| good.clone()));
    println!("{}", bad.as_ref().unwrap_or(&20));
    println!("{}", bad.is_err_and(|e| e.contains("silent")));

    let all: Result<Vec<u32>, _> = ["1", "2", "3"].iter().map(|t| t.parse::<u32>()).collect();
    println!("{all:?}");
    let all: Result<Vec<u32>, _> = ["1", "two", "3"].iter().map(|t| t.parse::<u32>()).collect();
    println!("{all:?}");
}
```

```text
92 0
Ok(93) Err("sensor is silent")
Err("tank: sensor is silent")
Some(92) None
Ok(92)
20
true
Ok([1, 2, 3])
Err(ParseIntError { kind: InvalidDigit })
```

| Method | Does |
| --- | --- |
| `map(f)` | Changes the value in `Ok` |
| `map_err(f)` | Changes the error in `Err` |
| `ok()` | Turns it into an `Option`, and throws the reason away |
| `or_else(f)` | Tries something else after an error |
| `unwrap_or(d)`, `unwrap_or_else(f)` | Value or replacement |
| `as_ref()` | Looks inside without taking anything away |
| `collect()` into a `Result<Vec<_>, _>` | All values, or the **first** error |

The last one is a small treasure: a list of envelopes becomes one envelope with a list. The two lines with `.iter().map(...)` read as "for each text `t`, parse it". Iterators have their own page soon.

### The compiler reminds you

```rust warns
fn main() {
    std::fs::write("/no/such/place.txt", "important");
    println!("saved!");
}
```

```text
warning: unused `Result` that must be used
 --> src/main.rs:2:5
  |
2 |     std::fs::write("/no/such/place.txt", "important");
  |     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  |
  = note: this `Result` may be an `Err` variant, which should be handled
  = note: `#[warn(unused_must_use)]` (part of `#[warn(unused)]`) on by default
help: use `let _ = ...` to ignore the resulting value
  |
2 |     let _ = std::fs::write("/no/such/place.txt", "important");
  |     +++++++

saved!
```

Here, the program is lying: nothing was saved. The compiler saw that the envelope was thrown away unopened. If you really do not care, write `let _ = ...;`, and a comment with the reason.

### Your own error type

`Box<dyn Error>` can be printed. But a caller cannot easily ask: "was it the file or the number?" For this, build an enum. With the last page, you can do that already:

```rust
use std::fmt;
use std::num::ParseIntError;

#[derive(Debug)]
enum PriceError {
    Read(std::io::Error),
    NoPrice { line: usize },
    BadNumber { line: usize, source: ParseIntError },
}

impl fmt::Display for PriceError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Read(_) => write!(f, "cannot read the price list"),
            Self::NoPrice { line } => write!(f, "line {line}: no price"),
            Self::BadNumber { line, .. } => write!(f, "line {line}: the price is not a number"),
        }
    }
}

impl std::error::Error for PriceError {
    fn source(&self) -> Option<&(dyn std::error::Error + 'static)> {
        match self {
            Self::Read(e) => Some(e),
            Self::BadNumber { source, .. } => Some(source),
            Self::NoPrice { .. } => None,
        }
    }
}

impl From<std::io::Error> for PriceError {
    fn from(e: std::io::Error) -> Self {
        Self::Read(e)
    }
}

fn sum(path: &str) -> Result<u32, PriceError> {
    let text = std::fs::read_to_string(path)?;
    let mut sum = 0;
    for (i, row) in text.lines().enumerate() {
        let line = i + 1;
        let (_, price) = row.split_once(' ').ok_or(PriceError::NoPrice { line })?;
        sum += price.parse::<u32>().map_err(|source| PriceError::BadNumber { line, source })?;
    }
    Ok(sum)
}

fn main() {
    std::fs::write("good.txt", "Latte 420\nTea 280").unwrap();
    std::fs::write("bad.txt", "Latte 420\nTea free").unwrap();
    std::fs::write("short.txt", "Latte 420\nTea").unwrap();

    for path in ["good.txt", "bad.txt", "short.txt", "none.txt"] {
        match sum(path) {
            Ok(sum) => println!("{path}: {sum}"),
            Err(PriceError::Read(_)) => println!("{path}: not there, taking the old prices"),
            Err(problem) => println!("{path}: {problem}"),
        }
    }
}
```

```text
good.txt: 700
bad.txt: line 2: the price is not a number
short.txt: line 2: no price
none.txt: not there, taking the old prices
```

Four parts, and each has a purpose:

1. **The enum:** what can go wrong, and which details belong to it. The line number is worth gold.
2. **`Display`:** one short sentence for people. Small first letter, no full stop at the end, because it is often put together with others.
3. **`Error`:** says "this is an error". The method `source` gives the **cause**, the error below it.
4. **`From`:** the way for `?`. Because of it, `read_to_string(path)?` becomes a `PriceError::Read` by itself.

And look at `main`: it can now **decide**. A missing file is not a drama here, it takes the old prices. That is what the enum is for.

### The chain of causes

Errors have layers, like an onion: "cannot start" because of "cannot read the price list" because of "permission denied".

```boxes
title An error with three layers
row main sees
seg cannot open the cash desk | the outermost layer, Display prints this one | blue | 5
row source() goes one step inwards
seg cannot open the cash desk | | gray | 1
seg cannot read the price list prices.txt | because of this | orange | 4
row source() once more
seg . | | gray | 1
seg . | | gray | 1
seg No such file or directory | the core | red | 3
```

With `source()`, you can print all layers. (The type in the line with `fn source` is the longest up to now. Copy it as it is. In words: "perhaps a reference to an error of any kind, which contains nothing borrowed". `self.source.as_ref()` gives a reference to the content of the `Box`.)

```rust
use std::error::Error;
use std::fmt;

#[derive(Debug)]
struct Context {
    what: String,
    source: Box<dyn Error>,
}

impl fmt::Display for Context {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}", self.what)
    }
}

impl Error for Context {
    fn source(&self) -> Option<&(dyn Error + 'static)> {
        Some(self.source.as_ref())
    }
}

fn load() -> Result<String, Context> {
    std::fs::read_to_string("prices.txt").map_err(|e| Context {
        what: String::from("cannot read the price list prices.txt"),
        source: e.into(),
    })
}

fn start() -> Result<(), Context> {
    let prices = load().map_err(|e| Context {
        what: String::from("cannot open the cash desk"),
        source: e.into(),
    })?;
    println!("{prices}");
    Ok(())
}

fn main() {
    if let Err(problem) = start() {
        println!("Error: {problem}");
        let mut cause = problem.source();
        while let Some(e) = cause {
            println!("  because: {e}");
            cause = e.source();
        }
    }
}
```

```text
Error: cannot open the cash desk
  because: cannot read the price list prices.txt
  because: No such file or directory (os error 2)
```

`e.into()` packs the error into a `Box<dyn Error>`. It is the way of `From`, seen from the other side.

One rule from it: **either** print the cause in your `Display`, **or** give it in `source()`. Not both, or the message appears twice.

### thiserror: the same, but short

Nobody writes these 40 lines by hand every time. The crate `thiserror` writes `Display`, `Error` and `From` for you:

```bash
cargo add thiserror -q
```

```rust
use std::num::ParseIntError;

#[derive(Debug, thiserror::Error)]
enum PriceError {
    #[error("cannot read the price list")]
    Read(#[from] std::io::Error),
    #[error("line {line}: no price")]
    NoPrice { line: usize },
    #[error("line {line}: the price is not a number")]
    BadNumber { line: usize, source: ParseIntError },
}

fn check(row: &str) -> Result<u32, PriceError> {
    let (_, price) = row.split_once(' ').ok_or(PriceError::NoPrice { line: 1 })?;
    price.parse().map_err(|source| PriceError::BadNumber { line: 1, source })
}

fn read(path: &str) -> Result<String, PriceError> {
    Ok(std::fs::read_to_string(path)?)
}

fn main() {
    println!("{:?}", check("Tea 280"));
    for problem in [check("Tea").unwrap_err(), check("Tea x").unwrap_err(), read("none.txt").unwrap_err()] {
        println!("{problem}");
    }
}
```

```text
Ok(280)
line 1: no price
line 1: the price is not a number
cannot read the price list
```

- `#[error("...")]` is the text for `Display`, with the fields in curly brackets.
- `#[from]` writes the `From`, and also marks the cause.
- A field called `source` is the cause automatically.
- `unwrap_err()` is the opposite of `unwrap()`: it takes the error out.

### anyhow: for programs

In a program, nobody asks for the kind of error. It is printed, and that is all. For this, there is `anyhow`:

```bash
cargo add anyhow -q
cargo remove thiserror -q
```

```rust panics
use anyhow::{Context, Result, bail, ensure};

fn load(path: &str) -> Result<Vec<u32>> {
    let text = std::fs::read_to_string(path)
        .with_context(|| format!("cannot read the price list {path}"))?;
    let mut prices = Vec::new();
    for (i, row) in text.lines().enumerate() {
        let Some((name, price)) = row.split_once(' ') else {
            bail!("line {}: no price", i + 1);
        };
        let price: u32 = price.parse().with_context(|| format!("line {}: price of {name}", i + 1))?;
        ensure!(price < 10_000, "line {}: {price} is too expensive", i + 1);
        prices.push(price);
    }
    Ok(prices)
}

fn main() -> Result<()> {
    println!("{:?}", load("good.txt")?);
    println!("{}", load("none.txt").unwrap_err());
    println!("{:#}", load("bad.txt").unwrap_err());
    load("bad.txt").context("cannot open the cash desk")?;
    Ok(())
}
```

```text
[420, 280]
cannot read the price list none.txt
line 2: price of Tea: invalid digit found in string
Error: cannot open the cash desk

Caused by:
    0: line 2: price of Tea
    1: invalid digit found in string
```

- `anyhow::Result<T>` is a `Result` with an error type that can hold **every** error.
- `.context("...")` lays a new layer around it. `.with_context(|| ...)` does the same, but builds the text only if it is needed.
- `bail!("...")` is short for "leave with this error". `ensure!(condition, "...")` leaves if the condition is **not** true.
- `{}` prints the uppermost layer, `{:#}` all layers in one line, and `{:?}` all of them as a list. That is what `main` uses.

Compare the last message with "Error 4".

Cargo warns about crates that no code uses. So take it out again before you go on:

```bash
cargo remove anyhow -q
```

| | `thiserror` | `anyhow` |
| --- | --- | --- |
| For | Libraries, and layers whose callers want to decide | Programs, scripts, the uppermost layer |
| The caller can | `match` on the variant | Print. Asking for a type is possible, but awkward |
| You write | An enum with all cases | A sentence for each place |

### When to panic

A **panic** ends the thread, and in a small program, that means everything: `panic!("...")`, `unwrap()` on an `Err` or `None`, `expect("...")`, an index outside of the list, a division by zero.

```rust panics
fn main() {
    let port: u16 = "8080".parse().expect("8080 is a valid port");
    println!("{port}");
    let missing: Option<u32> = None;
    let number = missing.expect("the table was set in the constructor");
    println!("{number}");
}
```

```text
8080

thread 'main' (9640) panicked at src/main.rs:5:26:
the table was set in the constructor
note: run with `RUST_BACKTRACE=1` environment variable to display a backtrace
```

| Situation | Right |
| --- | --- |
| Input, files, network, other people | `Result`. It **will** go wrong |
| Tests, examples, a first try | `unwrap()` is fine |
| You can **prove** that it works | `expect("...")`, and the text is the proof |
| An invariant is broken, going on would destroy data | `panic!`. Better stop than write nonsense |
| A place that is not finished | `todo!()` |
| A place that can never be reached | `unreachable!("...")` |

In the text of `expect`, write **why it should work**, not what went wrong. Then the person who sees it knows which belief was false.

A panic is not a crash as in C. It is an orderly retreat: the stack is **unwound**, every value is dropped, files are closed. With `RUST_BACKTRACE=1`, you also see how it got there:

```bash
RUST_BACKTRACE=1 cargo run -q 2>&1 | grep -A1 ' errors::'
```

```text
   5: errors::main
             at ./src/main.rs:5:26
```

Read a backtrace from top to bottom, and search for the first line with the name of **your** crate. Everything above it is only the machinery of the panic.

Two more things you should know:

- In `Cargo.toml`, `panic = "abort"` under `[profile.release]` ends the process at once, without unwinding. The program becomes a little smaller.
- `std::panic::catch_unwind` catches a panic. Web servers use it, so that one bad request does not end all others. It is not a replacement for `Result`.

### A good end for a program

For users: a message on standard error, a sensible exit code, and nothing technical. This pattern fits every tool:

```rust panics
use std::error::Error;
use std::process::ExitCode;

fn run() -> Result<(), Box<dyn Error>> {
    let path = std::env::args().nth(1).unwrap_or(String::from("bad.txt"));
    let text = std::fs::read_to_string(&path)?;
    if !text.lines().all(|line| line.contains('0')) {
        return Err(format!("{path} has a line without a price").into());
    }
    Ok(())
}

fn main() -> ExitCode {
    match run() {
        Ok(()) => ExitCode::SUCCESS,
        Err(problem) => {
            eprintln!("cashdesk: {problem}");
            ExitCode::FAILURE
        }
    }
}
```

```text
cashdesk: bad.txt has a line without a price
```

A text becomes a `Box<dyn Error>` with `.into()`. `main` is only the door. All the work is in `run`, and there `?` works comfortably. `eprintln!` writes to standard error, so the message does not end up in a pipe with the data.

### Do not stop at the first error

`?` stops at once. If a user has made five mistakes in a file, they get five rounds. A kind program collects:

```rust
fn check(text: &str) -> Result<u32, Vec<String>> {
    let mut sum = 0;
    let mut problems = Vec::new();
    for (i, row) in text.lines().enumerate() {
        match row.parse::<u32>() {
            Ok(n) => sum += n,
            Err(e) => problems.push(format!("line {}: {row:?}: {e}", i + 1)),
        }
    }
    if problems.is_empty() { Ok(sum) } else { Err(problems) }
}

fn main() {
    println!("{:?}", check("420\n280"));
    for problem in check("420\nfree\n-3\n280\n\n").unwrap_err() {
        println!("{problem}");
    }
}
```

```text
Ok(700)
line 2: "free": invalid digit found in string
line 3: "-3": invalid digit found in string
line 5: "": cannot parse integer from empty string
```

The Rust compiler does the same. That is why it so often shows you three errors at once.

## Worked example

Bruna reads her settings from a file. Rules: `degrees` must be there and lie between 80 and 96. `bar` may be missing, then it is 9. Unknown names are a mistake, because they are usually typing errors.

**1. Who calls, and what can they do about it?** The start of the program calls it. It can only print. But the tests want to know exactly which case it was. So: an enum.

**2. Collect the cases** before you write the function: `Read`, `Syntax` with the line, `Unknown` with the name, `Missing` with the name, `Range` with name and value.

**3. For each case one sentence** that says what was wrong **and** what would be right.

```bash
cargo add thiserror -q
```

```rust
#[derive(Debug, thiserror::Error)]
enum ConfigError {
    #[error("line {line}: expected `name = number`, found {found:?}")]
    Syntax { line: usize, found: String },
    #[error("line {line}: unknown setting {name:?}, allowed are degrees and bar")]
    Unknown { line: usize, name: String },
    #[error("the setting {0:?} is missing")]
    Missing(&'static str),
    #[error("degrees = {0} is out of range, allowed are 80 to 96")]
    Range(u32),
}

#[derive(Debug, PartialEq)]
struct Config {
    degrees: u32,
    bar: u32,
}

fn parse(text: &str) -> Result<Config, ConfigError> {
    let mut degrees = None;
    let mut bar = None;
    for (i, row) in text.lines().enumerate() {
        let line = i + 1;
        let row = row.trim();
        if row.is_empty() || row.starts_with('#') {
            continue;
        }
        let syntax = || ConfigError::Syntax { line, found: row.to_string() };
        let (name, value) = row.split_once('=').ok_or_else(syntax)?;
        let value: u32 = value.trim().parse().map_err(|_| syntax())?;
        match name.trim() {
            "degrees" => degrees = Some(value),
            "bar" => bar = Some(value),
            other => return Err(ConfigError::Unknown { line, name: other.to_string() }),
        }
    }
    let degrees = degrees.ok_or(ConfigError::Missing("degrees"))?;
    if !(80..=96).contains(&degrees) {
        return Err(ConfigError::Range(degrees));
    }
    Ok(Config { degrees, bar: bar.unwrap_or(9) })
}

fn main() {
    for text in [
        "# Bruna\ndegrees = 92\n",
        "degrees = 92\nbar = 8",
        "degrees = hot",
        "\ndegres = 92",
        "bar = 9",
        "degrees = 920",
    ] {
        match parse(text) {
            Ok(config) => println!("{config:?}"),
            Err(problem) => println!("{problem}"),
        }
    }
}
```

```text
Config { degrees: 92, bar: 9 }
Config { degrees: 92, bar: 8 }
line 1: expected `name = number`, found "degrees = hot"
line 2: unknown setting "degres", allowed are degrees and bar
the setting "degrees" is missing
degrees = 920 is out of range, allowed are 80 to 96
```

**4. Look at the fourth message.** `degres` is written with one e too few. Without the rule "unknown names are a mistake", the program would have said: "degrees is missing". True, but it costs somebody half an hour: "It **is** there, I can see it!"

`syntax` is a closure that builds the same error in two places. `ok_or_else(f)` calls `f` only if there is really an error. `ok_or(value)` builds the value always.

Take the crate out again:

```bash
cargo remove thiserror -q
```

**What you should remember:** errors are part of the interface. Collect them before you program. Each one says where, what was found, and what would have been right.

## Demo lab

1. `./15-errors/setup.sh`, then `cd ~/rust-labs/15-errors`.
2. The program reads a list of deliveries. It works, but it is full of `unwrap()`. Try the four files in `data/`: `cargo run -q -- data/good.txt`, and so on.
3. Write down for each bad file what you learn from the panic. Would Ada at three in the morning know what to do?
4. `TASK.md` has the rules. Write the enum `DeliveryError`, by hand or with `thiserror`, and replace one `unwrap()` after the other by `?`.
5. `grep -c unwrap src/main.rs` must be 0 at the end.
6. Check the exit code: `cargo run -q -- data/none.txt; echo $?` prints 1.
7. `cargo run -q | diff - expected.txt && echo "Same!"`
8. `./15-errors/teardown.sh`

## Exercises

**Recall**

1. What does `?` do with an `Ok`, and what with an `Err`?
2. Which trait makes it possible for `?` to change the type of an error?
3. What is the difference between `{}`, `{:#}` and `{:?}` for an `anyhow` error?

**Apply**

4. Write `fn divide(a: i32, b: i32) -> Result<i32, String>`.
5. Write `fn first_even(text: &str) -> Option<u32>`: the first word of the text, if it is an even number. Use `?` with `Option`.
6. Write `fn all_ports(text: &str) -> Result<Vec<u16>, String>` for `"80,443,8080"`. The message must contain the bad part.

**Troubleshoot**

7. `error[E0277]: the ? operator can only be used in a function that returns Result or Option`. Which two solutions are there?
8. `error[E0277]: ? couldn't convert the error to PriceError`. What is missing, and what can you do instead?
9. A log shows: `cannot read a.txt: No such file: No such file`. Where does the repetition come from?

**Design**

10. You write a library that reads a file format. `anyhow` or an enum? Why?
11. A service receives a bad request and answers with an error. Which details go to the user, and which only into the log?
12. In which of these places is `expect` justified: reading a port from an environment variable at the start, parsing the constant `"127.0.0.1"`, reading an answer from the network?

<details>
<summary>Solutions</summary>

1. `Ok`: takes the value out and goes on. `Err`: leaves the function with the error, converted if necessary.
2. `From`.
3. Only the uppermost layer; all layers in one line; all layers as a list (with the backtrace, if it is switched on).
4. and 5. and 6.

   ```rust
   fn divide(a: i32, b: i32) -> Result<i32, String> {
       a.checked_div(b).ok_or(format!("cannot divide {a} by {b}"))
   }

   fn first_even(text: &str) -> Option<u32> {
       let word = text.split_whitespace().next()?;
       let number: u32 = word.parse().ok()?;
       (number % 2 == 0).then_some(number)
   }

   fn all_ports(text: &str) -> Result<Vec<u16>, String> {
       let mut ports = Vec::new();
       for part in text.split(',') {
           ports.push(part.trim().parse().map_err(|e| format!("bad port {part:?}: {e}"))?);
       }
       Ok(ports)
   }

   fn main() {
       println!("{:?} {:?}", divide(7, 2), divide(7, 0));
       println!("{:?} {:?} {:?}", first_even("8 cups"), first_even("7 cups"), first_even(""));
       println!("{:?}", all_ports("80, 443,8080"));
       println!("{:?}", all_ports("80,99999"));
   }
   ```

   ```text
   Ok(3) Err("cannot divide 7 by 0")
   Some(8) None None
   Ok([80, 443, 8080])
   Err("bad port \"99999\": number too large to fit in target type")
   ```

   (`checked_div` gives `None` for a division by zero. `condition.then_some(x)` gives `Some(x)` if the condition is true, else `None`.)
7. Let the function give back a `Result`, or handle the error on the spot with `match` or `unwrap_or`.
8. An `impl From<ThatError> for PriceError` (or `#[from]`). Instead: `.map_err(...)` in this place.
9. `Display` prints the cause, and the program also prints the chain with `source()`. Only one of the two may do it.
10. An enum, for example with `thiserror`. The callers do not know you and must be able to decide. With `anyhow`, they could only read texts.
11. To the user: what they did wrong, and an ID of the request. Into the log: the chain, paths, addresses, names of tables. Internal details help attackers.
12. The constant: yes, it can be proven. The port at the start: a clean message with an exit code is better, but ending is right. The network: never.

</details>

## Break-fix scenario

Time limit: 20 minutes. `./15-errors/break.sh`, then `~/rust-labs/15-errors-broken`.

**The message:** "The nightly export says 'export finished' every night, exit code 0. But since Tuesday, the file always says `0 sales, 0 cents`. There is nothing in the log."

<details>
<summary>Solution</summary>

1. The program is silent about three errors. Search for the places where a `Result` disappears: `let _ =`, `.ok()`, `unwrap_or_default()`.
2. `read_to_string(path).unwrap_or_default()`: if the file is missing, it goes on with an empty text. That is where the zeros in the export come from. They look like a very quiet day. Replace it by `with_context(...)?`, or `map_err(...)?`.
3. `line.parse().ok()` with `continue` skips broken lines silently. Count them, name them, and decide with the owner of the data whether that is allowed. Here, it is an error.
4. `let _ = std::fs::write(...)`: a full disk would never be noticed. Use `?`.
5. `main` prints "finished" in any case. Let it give back a `Result`, so that the exit code is right. A scheduler such as cron looks **only** at the exit code.
6. The path was wrong since Tuesday (`sales.txt` was renamed to `sales.csv`). With the first repair, the program says it itself in one line.
7. After that comes the next message: `line 3: "26O": invalid digit found in string`. Somebody typed the letter O instead of a zero. Before, this sale would have been missing in the sum, and nobody would have known.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which character hands an error on to the caller? Type it.
= ?
! `Ok` is unpacked, `Err` leaves the function.

? What must a function give back so that you can use `?` on a `Result` in it?
- Nothing special
+ A `Result`
- A `String`
! `?` is a `return Err(...)`.

? Which method changes only the error in a `Result`? Type its name.
~ map_err
~ map_err()
! `map` changes the value in `Ok`.

? A file that a user named does not exist. What is right?
- `panic!`
+ A `Result` with an `Err`
- Going on with an empty text
! It can happen in a correct program at any time.

? Which crate is made for error types in libraries?
+ `thiserror`
- `anyhow`
- `rand`
! It writes `Display`, `Error` and `From` for your enum.

? What does `.context("cannot open the cash desk")` do?
- It repairs the error
+ It lays a layer with this text around the error
- It writes into the log
! The original error stays below as the cause.

? What should the text in `expect("...")` say?
- "failed"
+ Why it should have worked
- The name of the function
! It is the proof. If it appears, you know which belief was false.

? What does collecting into `Result<Vec<u32>, _>` give, if the second of five elements is an `Err`?
- A list with four numbers
+ This one `Err`
- A panic
! All values, or the first error.

? Which exit code does a program have if `main` gives back an `Err`? Type the number.
= 1
! Every other number than 0 means "failed".

? `let _ = std::fs::remove_file(path);` What does it say?
+ I know that this can fail, and I do not care
- The file is removed later
- The error is written into the log
! Only do it if it is true, and write the reason next to it.
```

## Common mistakes

- **`unwrap()` in the program for the users.** Search for it before you publish: `cargo clippy -- -W clippy::unwrap_used`.
- **Errors as texts, compared later:** `if e.to_string().contains("not found")`. The text will change one day. Take an enum or `e.kind()`.
- **"Something went wrong."** What, where, with what?
- **Print and hand on.** Then the same error stands in the log five times. Either handle it or hand it on.
- **`unwrap_or_default()` for errors.** It turns "I don't know" into "zero". In a bill, this is a lie.
- **One giant error type for the whole program** with 60 variants. Better one per module, and `anyhow` at the top.

## In production

- **Repeatable or not?** For a service, the most important question about an error is: does it make sense to try again? Give your error type a method `is_retryable()`.
- **Panic in a service** ends one thread or one task, not always the process. Then the service runs, but a part of it is dead. Decide consciously: many teams set `panic = "abort"`, so that systemd or Kubernetes starts the whole thing again.
- **Structured logs** take the chain as a field, so you can search for it. More in stage 6.
- **Backtraces:** `anyhow` records one if `RUST_BACKTRACE=1` or `RUST_LIB_BACKTRACE=1` is set.

## The same idea in other languages

| | Rust | [Python](/programming/python/10-errors/) | [Go](/programming/go/11-errors/) |
| --- | --- | --- | --- |
| An error is | A value, `Err(e)` | An exception that flies upwards | A value, the second result |
| Hand it on | `?` | Happens by itself | `if err != nil { return err }` |
| Can you see it in the type? | Yes | No | Yes, `error` |
| Forgotten | The compiler warns, and you do not get the value | Program ends with a traceback | The program goes on with the zero value |
| Context | `.context("...")` | `raise ... from e` | `fmt.Errorf("...: %w", err)` |
| Programmer's mistake | `panic!` | `AssertionError` and others | `panic` |

## Oral questions

1. *What does `?` do exactly? Say it as a `match`.* ([What ? does exactly](#what--does-exactly))
2. *When is a panic right, and when a `Result`?* ([When to panic](#when-to-panic))
3. *Why does an own error type need `Display`, `source` and `From`?* ([Your own error type](#your-own-error-type))
4. *`thiserror` or `anyhow`: how do you decide?* ([anyhow: for programs](#anyhow-for-programs))
5. *What makes a good error message? Improve "Error 4".* ([Worked example](#worked-example))

## Cheat sheet

| Want | Write |
| --- | --- |
| Hand on | `let x = f()?;` |
| With context | `f().with_context(\|\| format!("cannot read {path}"))?` |
| Change the type | `f().map_err(MyError::Read)?` |
| `Option` to `Result` | `x.ok_or(MyError::Missing)?` |
| `Result` to `Option` | `r.ok()` |
| Leave with an error | `return Err(...)`, `bail!("...")` |
| Condition | `ensure!(n > 0, "...")` |
| Own type | `#[derive(Debug, thiserror::Error)] enum E { #[error("...")] A }` |
| Any error | `Box<dyn Error>`, `anyhow::Error` |
| All or the first error | `.collect::<Result<Vec<_>, _>>()?` |
| Backtrace | `RUST_BACKTRACE=1` |

## Primary sources

- [The Rust Programming Language, chapter 9: error handling](https://doc.rust-lang.org/book/ch09-00-error-handling.html)
- [Standard library: `Result`](https://doc.rust-lang.org/std/result/) and [`std::error::Error`](https://doc.rust-lang.org/std/error/trait.Error.html)
- [Documentation of `thiserror`](https://docs.rs/thiserror/) and [`anyhow`](https://docs.rs/anyhow/)
- [Cloudflare: outage on November 18, 2025](https://blog.cloudflare.com/18-november-2025-outage/), with the line of code

```next
win "Error 4" has become a sentence that names the line, the value and the way out. Ada can sleep.
hook Lena wants to know which drink was sold most often this month. There are 40,000 orders. With a `Vec`, her program needs minutes. With the right container, it is a blink. Which one is it, and why?
/programming/rust/16-collections/ | Collections
```
