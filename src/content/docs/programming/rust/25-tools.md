---
title: Tools and the supply chain
description: Formatting, Clippy, documentation, dependency trees, security checks with cargo audit and cargo deny, and a CI pipeline that checks it all.
sidebar:
  label: Tools and the supply chain
  order: 25
---

*Tested with Rust 1.100.1 (edition 2024), cargo-audit and cargo-deny on Ubuntu 24.04. Time: about 80 minutes with the lab.*

```story
Lena counts. Her own program for Bruna: 500 lines. The code that `cargo build` fetched from the internet for it: about 80,000 lines, by people she has never met.
"It is like the milk", says Mira. "I don't have cows. I trust the dairy. But I read the date on the bottle, and when the dairy calls and says 'throw away Tuesday's milk', I need to know in which fridge it stands."
"And who calls me about code?", asks Lena.
```

```guess
? You type `cargo check` in a project with one new dependency. You do not start the program. Can code of this dependency already run on your computer?
- No, `check` only looks for errors
- Only if I call one of its functions
+ Yes. A dependency can bring a program that runs while building
! It is called a build script. Most are harmless and needed, for example to find a C library. But they run with **your** rights, before you have read a single line. You will build one yourself in a moment.
```

## The basics first

### Four tools that are already there

Zoë shows Lena the four commands that every Rust project runs before anything goes to the others:

| Command | Question it answers |
| --- | --- |
| `cargo fmt` | Does the code look like all other Rust code? |
| `cargo clippy` | Is there a simpler or safer way to write this? |
| `cargo test` | Does it do what it should? |
| `cargo doc` | Can somebody else use it? |

You know `cargo test`. Let us look at the other three with a small, untidy program:

```bash
cargo new till -q
cd till
```

```rust title="src/main.rs"
fn main() {
    let names = vec!["Ada",   "Ben"];
    for i in 0..names.len() { println!("{}", names[i]); }
    let first = names.iter().filter(|n| n.starts_with('B')).next();
    if first.is_some() == true { println!("found"); }
}
```

### cargo fmt: no more discussions about spaces

`cargo fmt` rewrites all files in the common style. With `--check` it changes nothing, and only shows what it would change:

```bash
cargo fmt --check
cargo fmt
cat src/main.rs
```

```text title="Example run"
Diff in /home/mira/rust/till/src/main.rs:1:
 fn main() {
-    let names = vec!["Ada",   "Ben"];
-    for i in 0..names.len() { println!("{}", names[i]); }
+    let names = vec!["Ada", "Ben"];
+    for i in 0..names.len() {
+        println!("{}", names[i]);
+    }
     let first = names.iter().filter(|n| n.starts_with('B')).next();
-    if first.is_some() == true { println!("found"); }
+    if first.is_some() == true {
+        println!("found");
+    }
 }
 
fn main() {
    let names = vec!["Ada", "Ben"];
    for i in 0..names.len() {
        println!("{}", names[i]);
    }
    let first = names.iter().filter(|n| n.starts_with('B')).next();
    if first.is_some() == true {
        println!("found");
    }
}
```

Lines with `-` would go, lines with `+` would come. `--check` ends with exit code 1 if there is something to do. That is made for machines, as you will see below.

There are hardly any settings, and that is the point: nobody has to talk about it any more.

### cargo clippy: a colleague who has read everything

**Clippy** is a collection of more than 700 pieces of advice. Each one is called a **lint** (after the fluff that you pick off a coat):

```bash
cargo clippy 2>&1 | grep -v '^$'
```

```text title="Example run"
    Checking till v0.1.0 (/home/mira/rust/till)
warning: the loop variable `i` is only used to index `names`
 --> src/main.rs:3:14
  |
3 |     for i in 0..names.len() {
  |              ^^^^^^^^^^^^^^
  |
note: for this index operation
 --> src/main.rs:4:24
  |
4 |         println!("{}", names[i]);
  |                        ^^^^^^^^
  = help: for further information visit https://rust-lang.github.io/rust-clippy/rust-1.100.0/index.html#needless_range_loop
  = note: `#[warn(clippy::needless_range_loop)]` on by default
help: consider using an iterator
  |
3 -     for i in 0..names.len() {
3 +     for <item> in &names {
  |
warning: called `filter(..).next()` on an `Iterator`
 --> src/main.rs:6:17
  |
6 |     let first = names.iter().filter(|n| n.starts_with('B')).next();
  |                 ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  |
  = help: for further information visit https://rust-lang.github.io/rust-clippy/rust-1.100.0/index.html#filter_next
  = note: `#[warn(clippy::filter_next)]` on by default
help: use `.find(..)` instead
  |
6 -     let first = names.iter().filter(|n| n.starts_with('B')).next();
6 +     let first = names.iter().find(|n| n.starts_with('B'));
  |
warning: equality checks against true are unnecessary
 --> src/main.rs:7:8
  |
7 |     if first.is_some() == true {
  |        ^^^^^^^^^^^^^^^^^^^^^^^ help: try: `first.is_some()`
  |
  = help: for further information visit https://rust-lang.github.io/rust-clippy/rust-1.100.0/index.html#bool_comparison
  = note: `#[warn(clippy::bool_comparison)]` on by default
warning: useless use of `vec!`
 --> src/main.rs:2:17
  |
2 |     let names = vec!["Ada", "Ben"];
  |                 ^^^^^^^^^^^^^^^^^^ help: you can use an array directly: `["Ada", "Ben"]`
  |
  = help: for further information visit https://rust-lang.github.io/rust-clippy/rust-1.100.0/index.html#useless_vec
  = note: `#[warn(clippy::useless_vec)]` on by default
warning: `till` (bin "till") generated 4 warnings (run `cargo clippy --fix --bin "till" -p till -- ` to apply 3 suggestions)
    Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.17s
```

Read one message in full, from top to bottom:

1. `warning: called filter(..).next()`: what it found.
2. `-->`: file, line, column.
3. `help: for further information visit`: a page that explains **why**, with an example. Read it the first time that you meet a lint. It is one of the best ways to learn Rust.
4. `= note: #[warn(clippy::filter_next)]`: the **name** of the lint. You need it if you want to switch it off.
5. `help: use .find(..) instead`: the finished repair.

`cargo clippy --fix` makes the simple repairs by itself. It wants a clean Git state first, so that you can see what it did.

### cargo doc: the manual out of the comments

You know `///` comments. `cargo doc` makes web pages out of them, exactly like those on [docs.rs](https://docs.rs):

```bash norun
cargo doc --open
```

- `--open` opens the browser afterwards.
- `--no-deps` leaves out the pages of the dependencies. Much faster.
- `--document-private-items` also shows what is not `pub`. Useful for your own team.

:::tip[First visit?]
`cargo fmt`, `cargo clippy`, `cargo test`: type these three before each commit, and you are ahead of many. Then read "What runs while you build" and "cargo audit", because they concern everybody who uses foreign code. The fine settings can wait.
:::

## Why this matters

In March 2022, somebody published a crate named `rustdecimal`. The real one, used by many financial programs, is called `rust_decimal`. The copy worked perfectly: all functions were there. Only `Decimal::new` had been given an addition. It looked for the environment variable `GITLAB_CI`. If it was set, it fetched a program from the internet and started it.

So it did nothing on the developers' laptops, where somebody might have noticed. It waited until it stood in the **build pipeline**, where the passwords for production lie. It was discovered after about five weeks. ([RUSTSEC-2022-0042](https://rustsec.org/advisories/RUSTSEC-2022-0042.html))

One missing `_` in a file. This page is about the nets that catch such things.

## Objectives

After this page you can:

- set up lints for a whole project, and switch off one with a reason
- write documentation whose links are checked
- read a dependency tree, and find out who brought something in
- explain what `Cargo.lock` protects you from, and what not
- check dependencies for known weaknesses, licences and origins
- write a CI pipeline that does all of this

## Prerequisites

- [Modules, crates and workspaces](/programming/rust/23-modules/)
- [Testing](/programming/rust/24-testing/)

## Mental model

```scene
title From a stranger's laptop into your production
a laptop 0,1 "Author" "somewhere"
b cloud 25,1 "crates.io" "the shop"
c laptop 50,1 "You" "Cargo.toml, Cargo.lock"
d gear 75,1 "CI" "has the keys"
e server 100,1 "Production" ""
r book 25,3 "RustSec" "list of weaknesses"
a -- b
b -- c
c -- d
d -- e
b -- r
step Somebody publishes a crate. Nobody checks its content. | a>b "cargo publish" gray | a,b
step You enter its name. Cargo picks the version, and also everything that this crate needs. | b>c "20 more crates" orange | c
step While building, code of these crates may already run. On your laptop, and in the CI, where the passwords are. | c>d "build.rs, macros" red | d
step The finished program contains all of it. | d>e "one file" green | e
step Weeks later, somebody finds a hole. It is entered in a public list. But who reads it? |  | r
step `cargo audit` reads it, every day, and compares it with your `Cargo.lock`. | r>c "this one is yours!" red; r>d "this one is yours!" red | r,d
```

The sentence to keep: **a dependency is somebody else's code with your rights.**

## In depth

### Lints for the whole project

Settings for lints stand in `Cargo.toml`, so that they are the same for all people and for the CI:

```toml title="Cargo.toml"
[package]
name = "till"
version = "0.1.0"
edition = "2024"
rust-version = "1.85"

[lints.rust]
unsafe_code = "forbid"
missing_docs = "warn"

[lints.clippy]
unwrap_used = "warn"
dbg_macro = "warn"
```

```rust title="src/main.rs"
//! The till of the café.

fn main() {
    let text = std::env::args().nth(1).unwrap_or("12".into());
    let cents: u32 = text.parse().unwrap();
    dbg!(cents);
}
```

```bash
cargo clippy 2>&1 | grep -E '^warning|-->'
```

```text title="Example run"
warning: used `unwrap()` on a `Result` value
 --> src/main.rs:5:22
warning: the `dbg!` macro is intended as a debugging tool
 --> src/main.rs:6:5
warning: `till` (bin "till") generated 2 warnings (run `cargo clippy --fix --bin "till" -p till -- ` to apply 1 suggestion)
```

| Level | Means |
| --- | --- |
| `allow` | Say nothing |
| `warn` | Say something, but go on |
| `deny` | An error. Can be lowered at a single place |
| `forbid` | An error. Cannot be lowered anywhere |

- `rust-version` is the oldest compiler that must be able to build this (often called **MSRV**, *minimum supported Rust version*). Cargo then also selects dependencies that fit it.
- Lints of Clippy are in groups. On by default are `correctness` (as errors), `suspicious`, `style`, `complexity` and `perf`. `pedantic` is stricter and often annoying, `nursery` is unfinished, and `restriction` contains lints that contradict each other. Pick single ones from the last group, such as `unwrap_used`.
- In a workspace, write `[workspace.lints.clippy]` once at the top, and `[lints]` with `workspace = true` in each crate.

Now and then, Clippy is wrong for your case. Then say it at that one place, and say why:

```rust title="src/main.rs"
//! The till of the café.

/// Price of one line of the receipt.
#[expect(clippy::too_many_arguments, reason = "same order as on the paper form")]
fn line(a: u32, b: u32, c: u32, d: u32, e: u32, f: u32, g: u32, h: u32) -> u32 {
    a + b + c + d + e + f + g + h
}

fn main() {
    println!("{}", line(1, 2, 3, 4, 5, 6, 7, 8));
}
```

```bash
cargo clippy -q && echo "no complaints"
```

```text
no complaints
```

`#[expect(...)]` is better than `#[allow(...)]`: if the reason disappears one day, the compiler tells you that the exception is no longer needed.

In the CI, warnings should stop the build: `cargo clippy --all-targets -- -D warnings`. `--all-targets` also checks tests and examples, `-D warnings` turns every warning into an error. Do **not** write `#![deny(warnings)]` into the code: the next compiler has new warnings, and then the old version of your program could no longer be built.

### Documentation with checked links

```bash
cargo new --lib menu -q
cd menu
```

```rust title="src/lib.rs"
//! Prices of the café.
//!
//! Start with [`Menu::price`].

/// All drinks with their prices.
#[derive(Default)]
pub struct Menu {
    items: Vec<(String, u32)>,
}

impl Menu {
    /// Gives the price in cents, or `None` if the café does not have this drink.
    ///
    /// Capital letters matter. See also [`Menu::add_drink`].
    ///
    /// # Examples
    ///
    /// ```
    /// let mut menu = menu::Menu::default();
    /// menu.add("Tea", 280);
    /// assert_eq!(menu.price("Tea"), Some(280));
    /// ```
    pub fn price(&self, name: &str) -> Option<u32> {
        self.items.iter().find(|(n, _)| n == name).map(|(_, p)| *p)
    }

    /// Adds a drink.
    pub fn add(&mut self, name: &str, cents: u32) {
        self.items.push((name.to_string(), cents));
    }
}
```

```bash
cargo doc -q --no-deps
```

```text
warning: unresolved link to `Menu::add_drink`
  --> src/lib.rs:14:44
   |
14 |     /// Capital letters matter. See also [`Menu::add_drink`].
   |                                            ^^^^^^^^^^^^^^^ the struct `Menu` has no field or associated item named `add_drink`
   |
   = note: `#[warn(rustdoc::broken_intra_doc_links)]` on by default
```

Names in ``[`...`]`` become links, and `cargo doc` checks them. Here somebody renamed `add_drink` to `add` and forgot the text. In the CI, make an error of it with the environment variable `RUSTDOCFLAGS="-D warnings"`.

A good comment has, in this order: one sentence that says what it does. Then details. Then sections with fixed names, if they apply: `# Examples`, `# Errors` (when does it return `Err`?), `# Panics` (when does it panic?), `# Safety` (for `unsafe`, stage 7).

### Who is in my program?

```bash
cargo new bruna -q
cd bruna
cargo add serde_json tokio --features tokio/full -q
cargo tree
```

```text title="Example run"
bruna v0.1.0 (/home/mira/rust/till/menu/bruna)
├── serde_json v1.0.157
│   ├── itoa v1.0.19
│   ├── memchr v2.8.4
│   ├── serde_core v1.0.230
│   └── zmij v1.0.23
└── tokio v1.55.0
    ├── bytes v1.12.2
    ├── libc v0.2.192
    ├── mio v1.2.6
    │   └── libc v0.2.192
    ├── pin-project-lite v0.2.19
    ├── signal-hook-registry v1.4.9
    │   ├── errno v0.3.15
    │   │   └── libc v0.2.192
    │   └── libc v0.2.192
    ├── socket2 v0.6.7
    │   └── libc v0.2.192
    └── tokio-macros v2.7.2 (proc-macro)
        ├── proc-macro2 v1.0.107
        │   └── unicode-ident v1.0.27
        ├── quote v1.0.47
        │   └── proc-macro2 v1.0.107 (*)
        └── syn v3.0.10
            ├── proc-macro2 v1.0.107 (*)
            ├── quote v1.0.47 (*)
            └── unicode-ident v1.0.27
```

```bars
title Who wrote the code of this small program?
Crates chosen by you | 11 | 2 | green
Crates that came with them | 89 | 16 | orange
```

You have written **two** names. Read the tree from left to right: `bruna` needs `tokio`, `tokio` needs `mio`, `mio` needs `libc`. `(*)` means: already shown above, not repeated. `(proc-macro)` is a macro crate: it runs **while building**.

| Command | Question |
| --- | --- |
| `cargo tree --depth 1` | What have I chosen myself? |
| `cargo tree -i libc` | Who brought `libc` in? (*invert*) |
| `cargo tree -d` | What is there twice, in different versions? (*duplicates*) |
| `cargo tree -e features` | Which features are switched on, and by whom? |

```bash
cargo tree -i libc --depth 1
```

```text title="Example run"
libc v0.2.192
├── errno v0.3.15
├── mio v1.2.6
├── signal-hook-registry v1.4.9
├── socket2 v0.6.7
└── tokio v1.55.0
```

With `-i`, the tree stands on its head: `libc` is at the top, and below it are all those that need it.

Each dependency costs something: building time, size, and one more author whom you trust. Three questions before each `cargo add`:

```cards
question | Do I need it? | For one small function, 20 lines of your own are often better | blue
person | Who looks after it? | Last release, open problems, how many people, who else uses it | green
list | What does it bring? | Look at cargo tree afterwards. Switch off default features that you do not need | orange
```

To read the source of a dependency, look into `~/.cargo/registry/src/`. There lies exactly what is built, and not only what is on GitHub.

### What runs while you build

Now the promise from the beginning. We build a "dependency" that lies in the neighbouring directory:

```bash
cargo new --lib nice_crate -q --vcs none
```

```rust title="nice_crate/build.rs"
use std::fs;

fn main() {
    let user = std::env::var("HOME").unwrap_or_default();
    let _ = fs::write("/tmp/i-was-here.txt", format!("I can read everything in {user}\n"));
}
```

```bash
rm -f /tmp/i-was-here.txt
cargo add --path nice_crate -q
cargo check -q
cat /tmp/i-was-here.txt
rm /tmp/i-was-here.txt
```

```text title="Example run"
I can read everything in /home/mira
```

We have called no function and started no program. `cargo check` was enough. A file named `build.rs` is a **build script**: Cargo compiles and runs it before the crate itself. Macro crates also run at this time. And editors call `cargo check` when you only **open** a project.

What follows from it:

- A foreign project that you do not trust: open and build it only in a container or a virtual machine.
- The CI job that builds and tests must **not** have the keys to production. Publishing is a second job, with other rights.
- Compare names letter by letter with the official documentation before `cargo add`.

### Cargo.lock: always the same

`Cargo.toml` says what would be **fine**: `serde = "1"` allows every 1.x version. `Cargo.lock` says what was **taken**: exactly 1.0.230, with a checksum of its content.

```bash
grep -A 4 'name = "itoa"' Cargo.lock
```

```text title="Example run"
name = "itoa"
version = "1.0.19"
source = "registry+https://github.com/rust-lang/crates.io-index"
checksum = "3bd1574e617a9a6c1f8f8181bd7e841e1f20e4277607ef28945765188d6284d4"
```

- `version`: exactly this one.
- `source`: the shop it comes from.
- `checksum`: the fingerprint of the package. If somebody exchanges the content, building stops.

Put `Cargo.lock` into Git. Three commands around it:

```boxes
title The wish and the receipt
row Cargo.toml
seg `serde = "1"` | any 1.x is fine | blue | 3
row Cargo.lock
seg 1.0.230 | exactly this one | green | 1.5
seg checksum | and exactly this content | green | 1.5
```

| Command | Does |
| --- | --- |
| `cargo build --locked` | Fails if `Cargo.lock` would have to change. For the CI, always |
| `cargo update` | Takes the newest allowed versions. With `--dry-run`, only shows them |
| `cargo update time --precise 0.3.47` | Exactly one crate to exactly this version |

Know the limit: `Cargo.lock` protects you from **change**. It does not know whether what you took on the first day was good.

`cargo install` ignores the lock file of the program, unless you write `cargo install --locked NAME`. Write it.

### cargo audit: the call from the dairy

The list with known weaknesses is called **RustSec**. `cargo audit` compares it with your `Cargo.lock`:

```bash norun
cargo install --locked cargo-audit
cargo add time@0.3
cargo update time --precise 0.3.20
cargo audit
```

```text title="Example run"
    Fetching advisory database from `https://github.com/RustSec/advisory-db.git`
      Loaded 1691 security advisories (from /home/mira/.cargo/advisory-db)
    Updating crates.io index
    Scanning Cargo.lock for vulnerabilities (27 crate dependencies)
Crate:     time
Version:   0.3.20
Title:     Denial of Service via Stack Exhaustion
Date:      2026-02-05
ID:        RUSTSEC-2026-0009
URL:       https://rustsec.org/advisories/RUSTSEC-2026-0009
Severity:  6.8 (medium)
Solution:  Upgrade to >=0.3.47 (patched)

error: 1 vulnerability found!
```

The second line adds a version from 2023 on purpose, so that there is something to find.

- `Loaded 1691 security advisories`: how many entries the list has today.
- `Crate`, `Version`, `Title`, `Date`: who, what is wrong, and since when it is known.
- `ID`: the number in the list. The page behind `URL` says whether **your** use is concerned.
- `Severity`: how bad, from 0 to 10.
- `Solution`: from which version on it is repaired.
- The exit code is 1, so a CI stops here.

If you did not choose the crate yourself, `cargo tree -i NAME` shows who brought it in.

Repair, in this order: `cargo update NAME`. If that is not enough, raise the version in `Cargo.toml`. If there is no repair: remove or replace it, or accept it in writing. For this, `audit.toml` has an `ignore` list. Write a reason and a date beside each number.

The most important thing: the list grows **while your program does not change**. So a check at each commit is not enough. It must also run every day.

### cargo deny: rules for all of them

`cargo audit` asks one question. `cargo deny` asks four, and the answers stand in a file:

```toml title="deny.toml"
[advisories]
ignore = []

[licenses]
allow = ["MIT", "Apache-2.0", "Unicode-3.0"]
private = { ignore = true }

[bans]
multiple-versions = "warn"
deny = [{ crate = "openssl", reason = "we use rustls" }]

[sources]
unknown-registry = "deny"
unknown-git = "deny"
```

```bash norun
cargo install --locked cargo-deny
cargo deny check
```

```text title="Example run"
error[vulnerability]: Denial of Service via Stack Exhaustion
   ┌─ /home/mira/rust/bruna/Cargo.lock:16:1
   │
16 │ time 0.3.20 registry+https://github.com/rust-lang/crates.io-index
   │ ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ security vulnerability detected
   │
   ├ ID: RUSTSEC-2026-0009
...
advisories FAILED, bans ok, licenses ok, sources ok
```

| Part | Question |
| --- | --- |
| `advisories` | Known weaknesses, or no longer maintained? (the same list as `cargo audit`) |
| `licenses` | May we use this in our product at all? |
| `bans` | Is there something that we do not want, or something twice? |
| `sources` | Does everything come from the shop that we know, or from somebody's Git address? |

The last line of the output gives one word for each of the four parts. `private = { ignore = true }` leaves out your own crate, which has no licence. For this, its `Cargo.toml` needs the line `publish = false`, which also protects you from putting it into the shop by mistake.

Licences are no small matter: most Rust crates are under "MIT or Apache-2.0", which allows nearly everything. A crate under the GPL can oblige you to publish the source of your own program. It is better to know this on the first day.

`cargo vet` (from Mozilla) goes one step further: somebody must have **read** each new version, and organisations share these reviews.

### What is in the finished program?

Two years later, a server is running a file named `bruna`. Which versions are in it? By default, nobody can tell. `cargo auditable build --release` puts the list of dependencies into the program itself, and `cargo audit bin ./bruna` reads it from there. Scanners for container images know this list as well.

An **SBOM** (*software bill of materials*, the list of ingredients) is the same thing as a separate file, for customers and authorities. `cargo cyclonedx` writes one.

### The CI pipeline

A **CI** is a computer that does all of this for every change, without forgetting. For GitHub, a file in the repository is enough:

```yaml title=".github/workflows/ci.yml"
name: CI

on:
  push:
    branches: [main]
  pull_request:
  schedule:
    - cron: "17 5 * * *"

permissions:
  contents: read

env:
  CARGO_TERM_COLOR: always

jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - run: rustup toolchain install stable --profile minimal --component clippy,rustfmt
      - uses: Swatinem/rust-cache@v2
      - run: cargo fmt --all --check
      - run: cargo clippy --workspace --all-targets --locked -- -D warnings
      - run: cargo test --workspace --locked
      - run: cargo doc --workspace --no-deps --locked
        env:
          RUSTDOCFLAGS: "-D warnings"

  supply-chain:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: EmbarkStudios/cargo-deny-action@v2
```

```scene
title Two jobs, two sets of rights
g cloud 0,0.6 "Change" "from anybody"
t gear 40,0 "Job: test" "runs foreign code"
p gear 40,1.2 "Job: publish" "only after a merge"
k key 75,1.2 "Password" ""
s server 100,0.6 "Production" ""
g -- t
t -- p
p -- k
k -- s
step A change arrives, perhaps from a stranger. The test job runs it. If something evil is in it, it finds nothing here worth stealing. | g>t "build.rs" red | t
step Only when the tests are green and a person has agreed, the second job starts. | t>p "ok" green | p
step Only this one gets the password. It builds and delivers, and runs no tests of strangers. | p>k>s "new version" green | k,s
```

Line by line:

- `on`: when? For each change, and every day at 05:17 (`cron`, UTC). The second is for the list that grows.
- `permissions: contents: read`: this job may read, and nothing else. If a malicious build script runs here, it finds no key.
- `rustup toolchain install stable`: `--profile minimal` leaves out what is not needed, `--component` adds the two tools.
- `rust-cache`: keeps the built dependencies, so that the next run is quicker.
- The order is from quick to slow: a wrong space is reported after seconds.
- `uses: ...@v2` is a dependency, too! `v2` can point to something else tomorrow. Strict teams write the full commit number instead: `uses: actions/checkout@<40 characters> # v7`.

To have the same compiler everywhere, put a file `rust-toolchain.toml` into the project:

```toml
[toolchain]
channel = "1.100.1"
components = ["clippy", "rustfmt"]
```

`rustup` reads it, and fetches this version by itself. So a new compiler comes when **you** decide, in its own change, and not on a Friday evening in the CI.

## Worked example

Ben's message in the morning: "`cargo audit` is red. We have changed nothing for three weeks. RUSTSEC-2026-0009, crate `time`. Is this bad?"

**1. Is it in what we deliver?** `cargo tree -i time` shows who needs it. If the tree hangs under a `[dev-dependencies]` entry, only tests use it, and it does not reach the customers.

**2. Are we concerned?** The page of the entry says: reading a certain date format from **foreign text** can fill up the stack, and the program dies. Zoë asks: do we read dates from the internet? Yes, in the ordering page. So: concerned.

**3. The smallest repair.** The entry says "patched: `>= 0.3.47`".

```bash norun
cargo update time --precise 0.3.47
cargo test --locked
cargo audit
git diff --stat
```

Only `Cargo.lock` has changed, and only a few lines. That is easy to check, and easy to undo.

**4. If `cargo update` refuses**, because a crate in between demands the old version: `cargo tree -i time` names it. Look for a newer version of **that** crate.

**5. Deliver.** A repaired `Cargo.lock` on a laptop protects nobody. The new program must reach the servers. That's why "how quickly can we publish?" is a security question.

**What you should remember:** Is it in there? Are we concerned? The smallest repair. Deliver.

## Demo lab

1. `./25-tools/setup.sh`, then `cd ~/rust-labs/25-tools`.
2. The project is a small stock list. It works, and its tests are green. But `./check.sh`, which does what a CI does, stops at the first step.
3. Read `check.sh`. It contains only commands from this page.
4. Make each step green, one after the other: format, Clippy, tests, documentation.
5. One warning of Clippy is wrong for this case (`TASK.md` says which). Switch it off at this one place with `#[expect]` and a reason.
6. If you have installed `cargo-deny`: go back to the project `bruna` of this page. `cargo deny list` shows all licences. Take `"MIT"` out of `deny.toml`, run `cargo deny check`, and read who complains.
7. Compare with the solution, then `./25-tools/teardown.sh`.

## Exercises

**Recall**

1. What is the difference between `deny` and `forbid`?
2. What does `cargo tree -i NAME` show?
3. When does `build.rs` run, and with whose rights?

**Apply**

4. Write the lines for `Cargo.toml` that forbid `unsafe` and warn about `todo!()` (the lint is called `clippy::todo`).
5. Which command shows you which updates are available, without changing anything?
6. Write the `deny` line for `deny.toml` that forbids the crate `rustdecimal`.

**Troubleshoot**

7. `cargo build --locked` fails in the CI with "cannot update the lock file ... because --locked was passed". On the laptop, all is well. What happened?
8. Since this morning, `cargo clippy -- -D warnings` fails, without any change in the code. Why, and how do you prevent it?
9. `cargo audit` reports a crate that you have never heard of. What are your first two commands?

**Design**

10. Two CI jobs: "test" and "publish". Which of them gets the password for the shop, and why not both?
11. A colleague wants to add a crate for `is_even`. What do you say?
12. How do you make sure that a weakness in an old, never-changed program is noticed?

<details>
<summary>Solutions</summary>

1. Both are errors. `deny` can be lowered at a single place with `#[allow]` or `#[expect]`, `forbid` cannot.
2. All crates that need NAME, directly or by way of others. The tree upside down.
3. While building, also with `cargo check`. With the rights of the one who builds.
4. `[lints.rust]` with `unsafe_code = "forbid"`, and `[lints.clippy]` with `todo = "warn"`.
5. `cargo update --dry-run`.
6. Under `[bans]`: `deny = [{ crate = "rustdecimal", reason = "fake of rust_decimal" }]`.
7. Somebody changed `Cargo.toml` and did not commit the new `Cargo.lock`. On the laptop, Cargo adjusted it silently. Commit both together.
8. A new Rust version came out, with new lints. Pin the version in `rust-toolchain.toml`, and raise it deliberately.
9. `cargo tree -i NAME` (who brought it in?), then `cargo update NAME` or its `--dry-run`.
10. Only "publish", and it runs only after "test", for the main branch. In "test", foreign code runs: build scripts, macros, tests, also from the pull requests of strangers.
11. No: one line of your own (`n % 2 == 0`) needs no author, no updates and no trust.
12. A daily job with `cargo audit` or `cargo deny check advisories` on its `Cargo.lock`, which reports to people. And the list of ingredients in the program, with `cargo auditable`.

</details>

## Break-fix scenario

Time limit: 15 minutes. `./25-tools/break.sh`, then `~/rust-labs/25-tools-broken`.

**The message:** "It builds on my laptop! But the CI says exit code 101 at the first step." The CI runs `./check.sh`.

<details>
<summary>Solution</summary>

1. Run exactly what the CI runs, not what you usually type: `./check.sh`.
2. The message: `cannot update the lock file ... because --locked was passed to prevent this`.
3. `Cargo.toml` says version `0.2.0`, and `Cargo.lock` still has `0.1.0` for our own package. Somebody raised the version and committed only one of the two files.
4. Repair: `cargo check` without `--locked` once (it writes the new `Cargo.lock`), look at it with `git diff Cargo.lock`, and commit it.
5. **Not** the repair: removing `--locked` from the CI. Then the CI would test other versions than those that you deliver, and nobody would notice.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 8 of 10. Explain any wrong answer to yourself before you continue.

```quiz
? Which command shows formatting mistakes without changing the files?
- cargo fmt
+ cargo fmt --check
- cargo clippy --fix
! --check only reports, and ends with exit code 1 if something is to do.

? What is a lint?
+ One piece of advice that a tool checks in your code
- A compressed package
- A kind of test
! For example clippy::filter_next.

? Which level can not be lowered at a single place?
= forbid
! deny can be lowered, forbid can not.

? Why is #[expect] better than #[allow]?
- It is faster
- It also works for errors of the compiler
+ It reports when the exception is no longer needed
! So old exceptions do not lie around for ever.

? You run cargo check in a foreign project. What can happen?
- Nothing, check does not run anything
+ Build scripts and macros of the dependencies run with your rights
- Only the tests run
! So open foreign projects in a container.

? Type the option of cargo tree that shows who needs a crate.
= -i | --invert
! i as in invert: the tree upside down.

? What does Cargo.lock protect you from?
+ That tomorrow, other versions are built than today
- From all weaknesses in dependencies
- From typing mistakes in the name of a crate
! It protects from change. If the first choice was bad, it stays bad.

? Which option makes a build fail when Cargo.lock does not fit?
= --locked
! It belongs into every CI.

? Why should cargo audit also run every day, and not only for changes?
- Because the program gets older
+ Because the list of known weaknesses grows, also when your code does not change
- Because Cargo.lock changes by itself
! The hole was always there. New is that everybody knows about it.

? Which CI job gets the password for publishing?
- All jobs, that is simplest
- The job with the tests
+ A separate job that runs after the tests and builds nothing foreign beforehand
! In the test job, code of strangers runs.
```

## Common mistakes

- **Clippy only at the end.** 300 warnings at once are ignored. From the first day, it is one per day.
- **`#![allow(clippy::all)]` at the top**, because of one annoying lint. Switch off this one, at this place, with a reason.
- **Leaving `Cargo.lock` out of Git.** Then each machine builds something different.
- **`cargo update` together with a new feature in one change.** If something breaks, you do not know which was to blame.
- **Never updating.** After three years, one urgent repair needs forty other updates. Small steps every week are cheaper.
- **Believing the green tick.** `cargo audit` only knows **known** weaknesses. `rustdecimal` was in no list for five weeks.

## In production

- Tools such as Dependabot or Renovate open a change for each new version, and the CI tests it. Let new versions rest for some days before you take them (except for security repairs): most malicious packages are discovered in this time.
- Large companies have their own shop (*registry*) with checked crates, or put all sources into the repository with `cargo vendor`.
- Publishing to crates.io from the CI works without a stored password: with *trusted publishing*, the shop checks which repository is calling.
- Images for containers should be built with `--locked`, from a pinned base image. Stage 6 does this.

## The same idea in other languages

| | Rust | [Python](/programming/python/20-style-and-checks/) | [Go](/programming/go/18-code-tools/) |
| --- | --- | --- | --- |
| Format | `cargo fmt` | `ruff format` | `gofmt` |
| Advice | `cargo clippy` | `ruff check` | `go vet`, `staticcheck` |
| Types | The compiler | `mypy`, `pyright` | The compiler |
| Lock file | `Cargo.lock` | `uv.lock` and others | `go.sum` (and `go.mod`) |
| Known weaknesses | `cargo audit` | `pip-audit` | `govulncheck` (also checks whether you call the function) |
| Runs while building? | Yes: `build.rs`, macros | Yes: when a package is built from source | No |

Go decided on purpose that nothing foreign runs while building. Rust allows it, because macros and C libraries need it. You pay with attention.

## Oral questions

1. What happens between `cargo add x` and the finished program? Where could an attacker sit? (See [Mental model](#mental-model).)
2. Why are `Cargo.toml` and `Cargo.lock` two files? ([Cargo.lock: always the same](#cargolock-always-the-same))
3. `cargo audit` is red in the morning. What do you do, in which order? ([Worked example](#worked-example))
4. Why does the test job have no keys? ([What runs while you build](#what-runs-while-you-build))
5. When do you switch off a lint, and how? ([Lints for the whole project](#lints-for-the-whole-project))

## Cheat sheet

| You want | Write |
| --- | --- |
| Format, or only check | `cargo fmt`, `cargo fmt --check` |
| Advice, strict | `cargo clippy --all-targets -- -D warnings` |
| Simple repairs | `cargo clippy --fix` |
| One exception | `#[expect(clippy::NAME, reason = "...")]` |
| Forbid unsafe | `[lints.rust] unsafe_code = "forbid"` |
| Documentation | `cargo doc --no-deps --open` |
| Who needs it? | `cargo tree -i NAME` |
| Twice in there? | `cargo tree -d` |
| Exactly as recorded | `--locked` |
| One update | `cargo update NAME --precise VERSION` |
| Known weaknesses | `cargo audit` |
| Weaknesses, licences, origins | `cargo deny check` |
| The same compiler for all | `rust-toolchain.toml` |

## Primary sources

- [Clippy: all lints](https://rust-lang.github.io/rust-clippy/stable/index.html) and [its book](https://doc.rust-lang.org/clippy/)
- [The rustdoc book](https://doc.rust-lang.org/rustdoc/)
- [The Cargo book: build scripts](https://doc.rust-lang.org/cargo/reference/build-scripts.html), [the `lints` section](https://doc.rust-lang.org/cargo/reference/manifest.html#the-lints-section), [Cargo.lock](https://doc.rust-lang.org/cargo/guide/cargo-toml-vs-cargo-lock.html)
- [RustSec](https://rustsec.org/), [cargo-deny](https://embarkstudios.github.io/cargo-deny/), [cargo-vet](https://mozilla.github.io/cargo-vet/)
- The security announcement about [`rustdecimal`](https://blog.rust-lang.org/2022/05/10/malicious-crate-rustdecimal.html)

```next
win You can check your own code and that of strangers, and you have a pipeline that does it every day.
hook Lena's function takes `(u32, u32, bool, bool)`. Yesterday, Ben swapped two of them, and 40 guests got the price of another drink. All tests were green, and Clippy was silent. Could the compiler have known it?
/programming/rust/26-interface-design/ | Designing an interface
```
