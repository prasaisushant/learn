---
title: Modules, crates and workspaces
description: Split a program into files and libraries, decide what is visible, use features, versions, the lock file and workspaces.
sidebar:
  label: Modules, crates and workspaces
  order: 23
---

*Tested with Rust 1.100.1 (edition 2024). Time: about 80 minutes with the lab.*

```story
The café has grown out of its cupboard. Coffee, bills, cleaning agents, Christmas decoration: everything lies in one drawer. Whoever looks for the corkscrew finds the tax return.
Lena's program looks exactly like this. `main.rs`, 2,300 lines. Ben wants to use only her price calculation in his own tool. "Just copy it", says Lena. Two weeks later, Lena corrects a mistake in it. Ben's copy does not know about it.
On Monday, Zoë comes with labels, boxes, and a key for one of the cupboards. "Not everybody needs to get at everything", she says.
```

```guess
? You write `serde = "1.0.200"` in your `Cargo.toml`. In a year, there are 1.0.230 and 2.0.0. Which one may Cargo take?
- Only 1.0.200
+ Up to 1.0.230 and further, but never 2.0.0
- Always the newest one, so 2.0.0
! The number is a **minimum**, and it stops before the next large version. What you really have is written in `Cargo.lock`. The two files do different jobs, and here you learn which.
```

## The basics first

### Rooms in one file

You already know one room: `mod tests`. A **module** is a room with a door. What is inside stays inside, unless you put `pub` in front of it:

```bash
cargo new cafe -q
cd cafe
```

```rust
mod price {
    pub fn total(cups: u32, cents: u32) -> u32 {
        round(cups * cents)
    }

    fn round(cents: u32) -> u32 {
        cents.next_multiple_of(10)
    }
}

fn main() {
    println!("{}", price::total(3, 415));
}
```

```text
1250
```

- `price::total`: the function `total` in the room `price`. The two colons are the way in, like the `/` in a path of directories.
- `round` has no `pub`. It is a private helper. `price::round(5)` in `main` would not compile.

### Rooms in own files

If a room becomes large, it gets its own file. In the main file, there is only a sign: "there is a room with this name".

```rust title="src/price.rs"
/// The price of several cups, rounded up to ten cents.
pub fn total(cups: u32, cents: u32) -> u32 {
    round(cups * cents)
}

fn round(cents: u32) -> u32 {
    cents.next_multiple_of(10)
}
```

```rust
mod price;

fn main() {
    println!("{}", price::total(3, 415));
}
```

```text
1250
```

`mod price;` with a semicolon means: "the content is in `src/price.rs`". In that file, there is **no** `mod price { }` around it. The name of the file is the name of the room.

This is the most frequent beginner's mistake of this page: one makes a new file, and Rust does not see it. A file belongs to the program only if some `mod` line names it.

```tree
title The files and the modules
folder cafe | one package
  file Cargo.toml | name, version, dependencies
  file Cargo.lock | the exact versions of everything
  folder src
    file main.rs | the program. Contains `mod price;` and `mod order;`
    file price.rs | the module price
    file order.rs | the module order
    folder order
      file line.rs | the module order::line. Named by `mod line;` in order.rs
```

### use: a short way

```rust title="src/order.rs"
pub struct Order {
    pub drink: String,
    cups: u32,
}

impl Order {
    pub fn new(drink: &str, cups: u32) -> Self {
        Self { drink: drink.to_string(), cups }
    }

    pub fn bill(&self) -> u32 {
        crate::price::total(self.cups, 415)
    }
}
```

```rust
mod order;
mod price;

use order::Order;

fn main() {
    let order = Order::new("Latte", 2);
    println!("{} {}", order.drink, order.bill());
}
```

```text
Latte 830
```

- `use order::Order;` makes `Order` known under its short name. It does not load anything. It is only a shortcut.
- `crate::price::total` begins at the root of the program, like a path that begins with `/`. `super::` goes one room up, like `..`.
- The struct is `pub`, but its field `cups` is not. Each field decides for itself.

:::tip[First visit?]
`mod name;`, `pub`, `use`: this is enough to split a program into files. "A library and a program" is the next step, and then the lab. Features and workspaces can wait until a project needs them.
:::

## Why this matters

On 22 March 2016, thousands of builds all over the world broke within minutes. A developer had withdrawn a small package called `left-pad` from npm, the store for JavaScript. It had eleven lines of code, and it filled a text with spaces on the left. Large projects depended on it without knowing it, over five corners.

Your program is not only what you write. A small web service in Rust consists of 150 to 300 crates. Whoever builds software for others must know: what is mine, what is foreign, which version exactly, and who can change it. This page and the one after next are about it.

## Objectives

After this page you can:

- split a program into modules and files
- choose between private, `pub(crate)` and `pub`
- separate a library from a program
- read version numbers, and say what `Cargo.toml` and `Cargo.lock` are each for
- offer parts as features
- build a workspace with several crates
- find out where a dependency comes from

## Prerequisites

- [Project: a small grep](/programming/rust/22-project-grep/)
- [The first program and Cargo](/programming/rust/01-first-program/)

## Mental model

```cards
folder | Module | A room. Orders the code within a crate, and hides details | blue
box | Crate | A house. The unit that is compiled: one library or one program | green
parcel | Package | A plot with a `Cargo.toml`. At most one library, and any number of programs | orange
office | Workspace | A settlement. Several packages with one lock file and one `target` | purple
```

The questions they answer: a module says **where** something is. A crate says **what** is built. A package says **how it is shipped**. A workspace says **what belongs together**.

## In depth

### Who may see what?

| In front of it | Visible |
| --- | --- |
| nothing | In this module, and in all modules inside it |
| `pub(super)` | Also one room up |
| `pub(crate)` | In the whole crate, but not for others |
| `pub` | For everybody, if the way there is also `pub` |

```rust
mod kitchen {
    pub mod bar {
        pub fn serve() -> String {
            format!("coffee, {}", super::secret())
        }

        pub(crate) fn clean() -> &'static str {
            "clean"
        }
    }

    fn secret() -> &'static str {
        "7 grams of beans"
    }
}

use kitchen::bar;

fn main() {
    println!("{} {}", bar::serve(), bar::clean());
}
```

```text
coffee, 7 grams of beans clean
```

Inner rooms may look out: `bar` sees `secret`, although it is private. From outside, nobody looks in. This is the right direction: details know their surroundings, but the surroundings do not know the details.

If you break it, the message is clear:

```rust fails
mod kitchen {
    pub mod bar {
        pub fn serve() -> &'static str {
            super::secret()
        }
    }

    fn secret() -> &'static str {
        "7 grams of beans"
    }
}

fn main() {
    println!("{}", kitchen::bar::serve());
    println!("{}", kitchen::secret());
}
```

```text
error[E0603]: function `secret` is private
  --> src/main.rs:15:29
   |
15 |     println!("{}", kitchen::secret());
   |                             ^^^^^^ private function
   |
note: the function `secret` is defined here
  --> src/main.rs:8:5
   |
 8 |     fn secret() -> &'static str {
   |     ^^^^^^^^^^^^^^^^^^^^^^^^^^^

For more information about this error, try `rustc --explain E0603`.
error: could not compile `cafe` (bin "cafe") due to 1 previous error
```

**The rule:** begin with everything private. Make public only what somebody really needs. Taking something back is much harder than giving it.

### A library and a program

`main.rs` makes a program. `lib.rs` makes a **library**. A package can have both, and that is the usual form for all larger programs:

```rust title="src/lib.rs"
//! Everything for the café: prices and orders.

mod order;
mod price;

pub use order::Order;
pub use price::total;
```

```rust
use cafe::Order;

fn main() {
    let order = Order::new("Mocha", 4);
    println!("{} {} {}", order.drink, order.bill(), cafe::total(1, 299));
}
```

```text
Mocha 1660 300
```

- The library has the name of the package, `cafe`. The program uses it like any foreign crate: `use cafe::Order;`.
- `main.rs` no longer has any `mod` lines. The rooms belong to the library now.
- `pub use order::Order;` is a **re-export**: "`Order` can be fetched directly at my entrance". Inside, you can move your rooms around without anybody outside noticing.
- `//!` is documentation for the thing in which it stands, here for the whole crate.

Why all this? The library can be tested (from outside, as the next page shows), and Ben can use it. The program is only a thin shell with arguments and output.

```mermaid
flowchart LR
  M["src/main.rs<br/>arguments, output, exit code"] -->|"use cafe::..."| L
  T["tests/*.rs<br/>tests from outside"] -->|"use cafe::..."| L
  B["Ben's tool"] -->|"cafe = 1.2"| L
  subgraph L["src/lib.rs: the library cafe"]
    P["mod price<br/>private"]
    O["mod order<br/>private"]
    X["pub use: the entrance"]
  end
  X --> P
  X --> O
```

Further programs of the same package go to `src/bin/`: `src/bin/report.rs` is started with `cargo run --bin report`. Examples go to `examples/`, and `cargo run --example NAME` runs them.

### Version numbers

Three numbers, and each is a promise (*semantic versioning*, semver):

```boxes
title 1.4.2
row
seg 1 | major: something breaks, you must change your code | red | 3
seg 4 | minor: something new, everything old still works | blue | 3
seg 2 | patch: only mistakes repaired | green | 3
```

In `Cargo.toml`, you write what you **accept**:

| You write | Accepted |
| --- | --- |
| `"1.4.2"` | From 1.4.2, but below 2.0.0 |
| `"0.4.2"` | From 0.4.2, but below **0.5.0**. Before 1.0, the second number counts as the large one |
| `"=1.4.2"` | Only exactly this one |
| `">=1.4, <1.7"` | A range |
| `"*"` | Everything. Forbidden on crates.io, and rightly so |

`Cargo.lock` holds what you **have**: the exact version of every crate, also of the indirect ones, each with a checksum.

| | `Cargo.toml` | `Cargo.lock` |
| --- | --- | --- |
| Who writes it | You | Cargo |
| Says | What is allowed | What is used |
| Changes | By hand, `cargo add` | `cargo update`, new dependency |
| Into Git? | Yes | Yes. For programs always, and for libraries it is recommended today, too |

```bash
cargo add rand@0.10 -q
cargo tree --depth 1
```

```text title="Example run"
cafe v0.1.0 (/home/mira/rust/cafe)
└── rand v0.10.5
```

```bash norun
cargo update --dry-run
```

`cargo tree` shows who brought whom. The most useful question in daily work is the other way round, *"who needs this crate?"*:

```bash
cargo tree -i rand_core
```

```text title="Example run"
rand_core v0.10.1
├── chacha20 v0.10.2
│   └── rand v0.10.5
│       └── cafe v0.1.0 (/home/mira/rust/cafe)
├── getrandom v0.4.4
│   └── rand v0.10.5 (*)
└── rand v0.10.5 (*)
```

`-i` stands for *invert*. In the CI, build with `cargo build --locked`: then Cargo stops if `Cargo.lock` does not match, instead of quietly fetching something new.

If two crates need incompatible versions of a third one, Cargo takes **both** in. Then you sometimes see strange messages such as "expected `Uuid`, found `Uuid`". They are two different types from two versions. `cargo tree -d` (*duplicates*) shows such cases.

### Dependencies from elsewhere

```toml norun
[dependencies]
serde = { version = "1", features = ["derive"] }     # from crates.io, with an additional part
price = { path = "../price" }                        # a directory next door
tools = { git = "https://example.org/tools.git", tag = "v1.2.0" }

[dev-dependencies]
tempfile = "3"       # only for tests and examples

[build-dependencies]
cc = "1"             # only for the build script build.rs
```

Do not write a `git` dependency without a `tag` or `rev`. A branch moves, and then your build of tomorrow is another one.

### Features: optional parts

A **feature** is a switch at build time. Not everybody needs everything:

```bash
cargo remove rand -q
cat >> Cargo.toml <<'END'

[features]
default = ["tax"]
tax = []
english = []
END
```

```rust title="src/lib.rs"
//! Everything for the café: prices and orders.

mod order;
mod price;

pub use order::Order;
pub use price::total;

#[cfg(feature = "tax")]
pub fn tax(cents: u32) -> u32 {
    cents * 19 / 119
}

pub fn greeting() -> &'static str {
    if cfg!(feature = "english") { "Good morning" } else { "Guten Morgen" }
}
```

```rust
fn main() {
    println!("{}", cafe::greeting());
    #[cfg(feature = "tax")]
    println!("tax: {}", cafe::tax(1190));
    #[cfg(not(feature = "tax"))]
    println!("without tax");
}
```

```bash
cargo run -q
echo ---
cargo run -q --no-default-features --features english
```

```text
Guten Morgen
tax: 190
---
Good morning
without tax
```

- `#[cfg(feature = "tax")]` leaves the next thing out completely if the switch is off. It is not even compiled.
- `cfg!(...)` gives a `true` or `false` that is already known at build time.
- `default` is switched on if nobody says anything.
- A feature can bring in a crate: `english = ["dep:fluent"]`, with `fluent = { version = "0.17", optional = true }`.

**Features only add.** If one crate in your tree wants a feature, it is switched on for all of them (*feature unification*). So a feature must never take something away or change its behaviour. A `no-tax` would be a bad idea. (My `english` above is therefore a borderline case, and fine for a program, but not for a library.)

`cfg` knows more: `#[cfg(target_os = "linux")]`, `#[cfg(test)]`, `#[cfg(debug_assertions)]`.

### Workspaces: several crates, one project

As soon as there are several crates that belong together, put a roof over them:

```bash
cd ..
mkdir bluecup && cd bluecup
cat > Cargo.toml <<'END'
[workspace]
resolver = "3"
members = ["crates/*"]

[workspace.package]
version = "0.3.0"
edition = "2024"

[workspace.dependencies]
price = { path = "crates/price" }

[workspace.lints.clippy]
unwrap_used = "warn"
END
cargo new --lib crates/price -q --vcs none
cargo new crates/till -q --vcs none
cargo add price -p till -q
cat crates/till/Cargo.toml
```

```text
[package]
name = "till"
version.workspace = true
edition.workspace = true

[dependencies]
price.workspace = true

[lints]
workspace = true
```

```rust title="crates/price/src/lib.rs"
/// The price of several cups.
pub fn total(cups: u32, cents: u32) -> u32 {
    cups * cents
}
```

```rust title="crates/till/src/main.rs"
fn main() {
    println!("{}", price::total(2, 420));
}
```

```bash
cargo run -q -p till
cargo check -q --workspace
ls
```

```text
840
Cargo.lock
Cargo.toml
crates
target
```

- **One** `Cargo.lock` and **one** `target` for all. So everybody uses the same versions, and nothing is compiled twice.
- `version.workspace = true` and `price.workspace = true` mean "as written in the roof". So a version stands in one place only.
- `-p NAME` picks one package, `--workspace` takes all.
- `[lints] workspace = true` in a crate takes over the common rules of Clippy.

```tree
title A workspace with four crates
folder bluecup
  file Cargo.toml | the roof: members, common versions, common lints
  file Cargo.lock | one for all
  folder target | one for all
  folder crates
    folder price | library, knows nobody
    folder orders | library, uses price
    folder till | program, uses orders
    folder kitchen-api | program, uses orders
```

When does splitting pay off? If a part is used **separately** (Ben's tool), if it is to be **published**, if it **must not** know something (the price calculation knows nothing about the database), or if compile times become long. Not because "it looks tidier". Modules are enough for that.

### Where does the time go?

The crate is the unit of compilation. If you change one line, its crate is built again, and everything that depends on it. So a shape like a **bush** is good: many crates side by side can be built in parallel. A shape like a **chain** is bad: each waits for the one before. `cargo build --timings` writes a page with a picture of it to `target/cargo-timings/`.

### Publishing a crate

`cargo publish` puts a crate on [crates.io](https://crates.io/). For this, it needs a `description` and a `license` in the `Cargo.toml`. Three facts:

- A published version **stays for ever**. You can only *yank* it: then new projects no longer take it, but those that have it in their lock file can still build. That is the lesson from `left-pad`.
- `cargo publish --dry-run` shows what would go up. `cargo package --list` shows the files. Look at it, before a password file travels along.
- Companies use their own store for private crates (a *registry*), or simply a workspace.

## Worked example

Lena's `main.rs` from the last page, the small grep, has 300 lines. We cut it up without changing what it does.

**1. Which parts can be explained separately?** Options (arguments), search (one source), walk (directories), main (output and exit code).

**2. Who needs whom?** `search` needs the options, `walk` needs nobody, `main` needs all. No circle. If there were one, the cut would be in the wrong place.

**3. What is the entrance?** From outside, one wants `Options` and `run`. All others stay private.

```tree
title The files of mgrep
folder mgrep
  file Cargo.toml
  folder src
    file main.rs | 25 lines: read arguments, call `mgrep::run`, exit code
    file lib.rs | `mod options; mod search; mod walk;` and `pub use`, `pub fn run`
    file options.rs | `Options`, `UsageError`, their tests
    file search.rs | `pub(crate) fn search`, its tests
    file walk.rs | `pub(crate) fn walk`
  folder tests
    file cli.rs | starts the finished program, next page
```

**4. Move one part at a time,** and run `cargo test` after each one. The order: first `lib.rs` with everything in it, then `options`, `walk`, `search`. Clippy and the compiler tell you what became unused.

**5. The tests move along.** Each module keeps its small tests in its own `mod tests`.

**What you should remember:** cut where a sentence such as "this part does X" is true without an "and". Move, test, move, test. Never cut and improve in the same step.

## Demo lab

1. `./23-modules/setup.sh`, then `cd ~/rust-labs/23-modules`.
2. A program in one single file: stock, prices, report. It works, and has tests.
3. Turn it into a library with three modules and a thin `main.rs`. `TASK.md` says what should be visible from outside, and what not.
4. After each step: `cargo test && cargo run -q | diff - expected.txt`.
5. In `tests/outside.rs` stands a test that only sees the public entrance. It compiles only when your `pub use` lines are right.
6. Then try to change the field `grams` from `main.rs`. It must **not** work.
7. `./23-modules/teardown.sh`

## Exercises

**Recall**

1. What is the difference between `mod price;` and `use price::total;`?
2. What are `crate::` and `super::`?
3. Which file belongs to `mod line;` inside `src/order.rs`?

**Apply**

4. Write the `Cargo.toml` line for "any 2.x from 2.3 on, with the feature `json`, without the default features".
5. Which command shows why the crate `syn` is in your build?
6. You have the workspace `bluecup`. Add a crate `report`, a program that uses `price`. Which commands?

**Troubleshoot**

7. `error[E0583]: file not found for module stock`. What is missing, and where does Rust look?
8. `error[E0603]: function round is private`. Two possible repairs. Which one is usually right?
9. A colleague gets another version of a crate than you. `Cargo.lock` is listed in `.gitignore`. Explain.

**Design**

10. A company has five services and the same code for reading configurations in each of them. Workspace, own registry or copies?
11. Is this a breaking change (major) or not: (a) a new public function, (b) a new public field in a struct with only public fields, (c) a new variant in a public enum, (d) a function that now demands `T: Clone`?
12. Your library can use either of two crates for TLS. Someone proposes the features `tls-a` and `tls-b`. What happens if both are switched on, and what do you do?

<details>
<summary>Solutions</summary>

1. `mod` says that the module exists and belongs to the program. `use` only gives a short name for something that already exists.
2. The root of the own crate, and the module one level up.
3. `src/order/line.rs`.
4. `thing = { version = "2.3", default-features = false, features = ["json"] }`
5. `cargo tree -i syn`
6. `cargo new crates/report --vcs none`, then `cargo add price -p report`. The `members = ["crates/*"]` finds it by itself.
7. The file `src/stock.rs` (or the older form `src/stock/mod.rs`).
8. Make it `pub`, or use a public function that does the whole job. Usually the second, because `round` was hidden on purpose.
9. Without a lock file, everybody gets the newest allowed version at the time of their first build. Put it into Git, and use `--locked` in the CI.
10. If the services live in one repository: a workspace with a common crate. If they live in separate ones: a private registry, or a `git` dependency with a `tag`. No copies.
11. (a) No. (b) Yes, because others create the struct with all fields. (c) Yes, because of complete `match`es, unless the enum is `#[non_exhaustive]`. (d) Yes, because old calls may no longer compile.
12. Because features add up, both can be on at any time. The code must have an answer to it: an order of preference, or a choice at run time. A `compile_error!("...")` for both is honest, but annoys users whose tree switches on both.

</details>

## Break-fix scenario

Time limit: 20 minutes. `./23-modules/break.sh`, then `~/rust-labs/23-modules-broken`.

**The message:** "I have only moved code into files. Now there are errors everywhere, and one file seems to be ignored: I can write nonsense into it, and nobody complains."

<details>
<summary>Solution</summary>

1. The ignored file is `src/price.rs`: no `mod price;` in `lib.rs`. Without this line, the file does not exist for Rust.
2. `stock.rs` contains `mod stock { ... }` around everything. The path would then be `stock::stock::Stock`. Remove the outer frame.
3. In `report.rs`, `use stock::Stock;`. Inside of a crate, paths begin with `crate::`: `use crate::stock::Stock;`.
4. `main.rs` has `mod stock;` **and** uses the library. Then the module exists twice, as two different types: "expected `cafe::Stock`, found `Stock`". Remove the `mod` lines from `main.rs`.
5. `grams` was made `pub` "so that it works". Set it back to private, and use the method `take`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? You create `src/stock.rs`. What does Rust still need, so that the file is part of the program?
- An entry in `Cargo.toml`
+ A line `mod stock;`
- Nothing
! Without a `mod` line, the file is ignored.

? Which word makes a function visible from outside of its module? Type it.
= pub
! Everything is private at first.

? What does `pub(crate)` mean?
- Visible for all other crates
+ Visible in the whole crate, but not outside
- Visible only in this file
! Ideal for internal helpers.

? Which file turns a package into a library? Type the name.
~ lib.rs
~ src/lib.rs
! `main.rs` makes a program. Both can exist side by side.

? `rand = "0.9.1"` in `Cargo.toml`. Which version may Cargo take?
- 0.10.0
+ 0.9.7
- 0.9.0
! Before 1.0, the second number counts as the large one, and 0.9.1 is the minimum.

? Where do the exact versions of all crates stand? Type the name of the file.
= Cargo.lock
! It belongs into Git.

? Which command answers "who needs the crate `syn`?"
+ `cargo tree -i syn`
- `cargo search syn`
- `cargo update syn`
! `-i` turns the tree around.

? Why must a feature only add something?
- Because of the size
+ Because one crate in the tree can switch it on for all
- Because Cargo checks it
! Feature unification.

? What do all crates of a workspace share?
- Their version number, always
+ `Cargo.lock` and `target`
- All their private functions
! So everybody has the same versions, and nothing is built twice.

? What is `pub use order::Order;` in `lib.rs` good for?
+ Users find `Order` directly at the entrance, and the inner structure stays free
- It makes a copy of the type
- It loads the file `order.rs`
! A re-export.
```

## Common mistakes

- **`mod` in every file that uses something.** Exactly one `mod` line for each module, in its parent. All others use `use`.
- **Everything `pub`,** so that it compiles.
- **A module `utils`** that becomes a drawer for everything. Name it after what it is about.
- **Splitting by kind:** `structs.rs`, `traits.rs`, `functions.rs`. Better by subject: `order.rs`, `price.rs`.
- **30 tiny crates** for a small program.
- **`Cargo.lock` in `.gitignore`.**

## In production

- **CI:** `cargo build --locked --workspace`. If the lock file does not match, it stops.
- **Updates:** `cargo update` regularly and in small portions, with tests, rather than once a year. Tools such as Dependabot and Renovate open a pull request for each.
- **Without a network:** `cargo vendor` copies all sources into a directory. Then the build works on a machine without internet access.
- **Minimum version of Rust:** `rust-version = "1.90"` in the `Cargo.toml` tells users what they need. With `resolver = "3"`, Cargo also chooses matching versions of the dependencies.
- **Layers:** the core of the business does not depend on the database or the web. Crates can enforce this, because a dependency that is not in the `Cargo.toml` cannot be used.

## The same idea in other languages

| | Rust | [Python](/programming/python/11-modules-and-packages/) | [Go](/programming/go/13-packages-and-modules/) |
| --- | --- | --- | --- |
| Smallest room | `mod`, also several in one file | A file | A directory (*package*) |
| Unit for shipping | Crate, package | Distribution (wheel) | Module |
| Private | Everything without `pub` | `_name`, only a habit | Small first letter |
| What is allowed | `Cargo.toml` | `pyproject.toml` | `go.mod` |
| What is used | `Cargo.lock` | A lock file, for example of `uv` | `go.mod` and `go.sum` |
| Which version is chosen | The **newest** allowed one | The newest allowed one | The **oldest** that is enough for all |
| Circles between units | Not between crates, allowed between modules | Allowed, and often a trap | Forbidden between packages |

## Oral questions

1. *Module, crate, package, workspace: what is what?* ([Mental model](#mental-model))
2. *What is the difference between `Cargo.toml` and `Cargo.lock`?* ([Version numbers](#version-numbers))
3. *Why does one put the code into a library, and only a thin shell into `main.rs`?* ([A library and a program](#a-library-and-a-program))
4. *What does a version number such as 2.4.1 promise?* ([Version numbers](#version-numbers))
5. *Why must features only add something?* ([Features](#features-optional-parts))

## Cheat sheet

| Want | Write |
| --- | --- |
| Module in its own file | `mod price;` and `src/price.rs` |
| Module in a module | `mod line;` in `order.rs`, and `src/order/line.rs` |
| Path from the root | `crate::price::total` |
| Visible in the crate | `pub(crate) fn ...` |
| Entrance | `pub use order::Order;` |
| Who needs it? | `cargo tree -i NAME` |
| Twice? | `cargo tree -d` |
| Renew within the limits | `cargo update`, `cargo update -p NAME` |
| Feature | `[features]`, `#[cfg(feature = "x")]`, `--features x` |
| Workspace | `[workspace] members = ["crates/*"]` |
| One package | `cargo test -p price` |
| Do not change anything | `cargo build --locked` |

## Primary sources

- [The Rust Programming Language, chapter 7: packages, crates, modules](https://doc.rust-lang.org/book/ch07-00-managing-growing-projects-with-packages-crates-and-modules.html)
- [The Cargo Book](https://doc.rust-lang.org/cargo/): [dependencies](https://doc.rust-lang.org/cargo/reference/specifying-dependencies.html), [features](https://doc.rust-lang.org/cargo/reference/features.html), [workspaces](https://doc.rust-lang.org/cargo/reference/workspaces.html), [SemVer compatibility](https://doc.rust-lang.org/cargo/reference/semver.html)
- [npm blog: kik, left-pad, and npm](https://blog.npmjs.org/post/141577284765/kik-left-pad-and-npm)

```next
win Each part has its own room, its own door, and only those who need it have the key.
hook Lena moves a function, presses save, and hopes. "How do you know that everything still works?" asks Zoë. "I have clicked through it." "All 43 cases?"
/programming/rust/24-testing/ | Testing
```
