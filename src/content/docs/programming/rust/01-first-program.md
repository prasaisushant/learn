---
title: The first program and Cargo
description: Install Rust, create a project with Cargo, build and run it, and read the compiler's messages as help instead of as punishment.
sidebar:
  label: The first program and Cargo
  order: 1
---

*Tested with Rust 1.100.1 (edition 2024), installed on Ubuntu 26.04 LTS. Time: about 75 minutes with the lab.*

```story
In the station branch of the Blue Cup stands a coffee machine called Bruna. She is big, red and beautiful, and inside her is a tiny computer: one weak chip, very little memory, no screen.
Its program was written twelve years ago in the language C, by a person who signed only as "R." It has three known faults. After cup number 255, the counter shows 0. On some mornings, the names of old drinks appear in new orders. And about every second Tuesday, Bruna simply stops.
"The factory no longer exists," says Mira. "Can you write her a new program? One that **does not do these things**?" You can. You will write it in Rust, and on the way you will understand each of the three faults.
```

```guess
? A program has a mistake: it uses a piece of memory that was already given back. When does a Rust programmer usually hear about it?
- When a customer calls
- When the program crashes
+ Before the program exists at all
! The Rust compiler reads your text and refuses to build a program with this mistake in it. No program, no crash, no phone call. This is the main idea of the whole language: **move the bad news to the front**.
```

## The basics first

### A program is a text that somebody must translate

The chip in a computer understands only numbers: very small, very simple orders such as "add these two" or "jump there". This is **machine code**. No person wants to write it.

So we write a text that people can read, the **source code**. Then somebody must translate it. There are two ways:

```cards
person | An interpreter | Like a person who translates a speech **while** you are speaking. Python works this way. You need the interpreter each time the program runs.
book | A compiler | Like a translator who translates a **whole book before** it is sold. Rust, C and Go work this way. The reader needs only the finished book.
```

The Rust compiler is called `rustc`. From your text, it makes one finished file, the **binary**. This file runs without Rust. You can copy it to another computer of the same kind that has never heard of Rust. (For a different kind of chip, such as Bruna's, the compiler makes a different file. That is one more option, and comes much later.)

There is a second difference, and it is the reason why Rust exists. A person who translates while you speak notices a nonsense sentence only when you arrive at it. The book translator reads everything first and can call you: "On page 40, the dead uncle opens the door. Is this right?"

```scene
title The compiler stands between your text and the machine
y person 0,0.5 "You" "source code"
c eye 48,0.5 "Compiler" "rustc"
b box 100,0 "Binary" "runs alone"
e letter 100,1.3 "Message" "what, where, why"
y -- c
c -- b
c -- e
step You give the compiler your text. | y>c "main.rs" blue | hi c
step It reads **everything** and checks it. Does each value have the right kind? Is each piece of memory used correctly? | | hi c
step If something is wrong, there is **no program**. You get a message with the place and the reason. | c>e "error" red ; e>c>y "" red | hi e
step You repair it and try again. Now the checks pass, and the compiler builds the binary. | y>c "main.rs" blue ; c>b "build" green | hi b
```

At the beginning, the compiler will say "no" many times. Everybody has this experience. It is not an examination that you fail. It is a colleague who reads your work before the customer does.

### Install Rust

You need a linker and some basic tools. On Ubuntu, they come with this:

```bash norun
sudo apt install build-essential curl git
```

`build-essential` is a package that brings the C compiler `gcc` and its friends. Rust uses one of them, the **linker**, for the last step: it joins all translated pieces to one file.

Now Rust itself. The official way is a small tool called `rustup`:

```bash norun
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh
```

What does this line say?

| Part | Meaning |
| --- | --- |
| `curl ... https://sh.rustup.rs` | Fetch the text at this address. It is a shell script |
| `--proto '=https'` | Use only HTTPS, never a connection without encryption |
| `--tlsv1.2` | Accept only TLS 1.2 or newer |
| `-s` | Silent: no progress display |
| `-S` | But show errors |
| `-f` | Fail on an error page, instead of giving the error page to the shell |
| `\| sh` | Hand the text to a shell, which runs it |

The script asks what to do. Press Enter for the standard installation. It does not need `sudo`: everything goes into your own home directory, below `~/.cargo` and `~/.rustup`.

Then tell the open shell where the new commands are. (New terminals know it by themselves.)

```bash norun
. "$HOME/.cargo/env"
```

And ask:

```bash
rustc --version
cargo --version
```

```text
rustc 1.100.1 (20ddd0171 2026-11-25)
cargo 1.100.1 (3acc79c0c 2026-11-05)
```

First the name, then the version, then in brackets a short number of the exact source state and its date. Your version may be higher. Rust promises that old programs still build with new versions.

:::caution[Piping a script from the internet into a shell]
You run a foreign program without having seen it. Here it comes from the makers of the language over an encrypted connection, so you trust them in any case. For anything else: save it to a file first, read it, then run it.
:::

### The first program

`cargo` is the tool you will use every day. It creates projects, calls the compiler, fetches libraries and runs tests. Create a project called `bruna`:

```bash
cargo new bruna
cd bruna
```

```text
    Creating binary (application) `bruna` package
note: see more `Cargo.toml` keys and their definitions at https://doc.rust-lang.org/cargo/reference/manifest.html
```

Cargo made a directory with everything that a program needs:

```tree
title What cargo new creates
folder bruna | the project
  file Cargo.toml | name, version, libraries
  folder src | the source code
    file main.rs | here the program begins
  file .gitignore | Git leaves the built files out
  folder .git | a new Git repository
```

There is already a program in `src/main.rs`:

```bash
cat src/main.rs
```

```text
fn main() {
    println!("Hello, world!");
}
```

Run it:

```bash
cargo run
```

```text title="Example run"
   Compiling bruna v0.1.0 (/home/mira/rust/bruna)
    Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.14s
     Running `target/debug/bruna`
Hello, world!
```

You have written, well, received, your first Rust program. The first three lines come from Cargo:

1. `Compiling`: it calls the compiler for your project, with version and place.
2. `Finished`: it worked. `dev` profile means a build for you, the developer: made quickly, not optimised, and with extra information for searching bugs (`debuginfo`). Then the time.
3. `Running`: the file that it now starts.
4. Only `Hello, world!` comes from **your** program.

With `-q` (quiet), Cargo keeps quiet if everything is fine. On this site, we use it from now on, so that you see only the program.

### Change it

Open `src/main.rs` in your editor. Delete everything and type this. Really type it, do not copy: your fingers must learn it, too.

```rust
fn main() {
    println!("Good morning, I am Bruna.");
    println!("Water: ok");
    println!("Beans: ok");
}
```

```bash
cargo run -q
```

```text
Good morning, I am Bruna.
Water: ok
Beans: ok
```

Each part has a job:

```boxes
title Every sign in println!("Water: ok"); has a meaning
row
seg println | "print a line" | blue | 1.3
seg ! | this is a macro | purple | 0.8
seg ( | here begins what I give you | gray | 0.8
seg "Water: ok" | a text, in double quotes | green | 1.6
seg ) | here it ends | gray | 0.8
seg ; | the order is complete | orange | 0.9
```

- `fn main()`: `fn` means **function**, a piece of work with a name. The function with the name `main` is special: every program begins there.
- `{` and `}`: what stands between these curly brackets belongs to `main`.
- `;`: ends one order, like the full stop at the end of a sentence.
- `!`: `println!` is a **macro**. For now, this means only: a special command that needs the `!`. Why it is not an ordinary function has its own page much later.
- The orders run **from top to bottom**, one after the other.

The four spaces on the left are only for the eyes. Rust uses the brackets, not the spaces. A tool will put the spaces right for you (soon).

### The first quarrel with the compiler

Now make a mistake on purpose. Remove the `;` after the first line, and write `printn` instead of `println` in the second:

```rust fails
fn main() {
    println!("Good morning, I am Bruna.")
    printn!("Water: ok");
}
```

```bash
cargo run -q
```

```text
error: expected `;`, found `printn`
 --> src/main.rs:2:42
  |
2 |     println!("Good morning, I am Bruna.")
  |                                          ^ help: add `;` here
3 |     printn!("Water: ok");
  |     ------ unexpected token

error: cannot find macro `printn` in this scope
  --> src/main.rs:3:5
   |
 3 |     printn!("Water: ok");
   |     ^^^^^^
   |
note: similarly named macro `print` defined here
  --> /home/mira/.rustup/toolchains/stable-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/std/src/macros.rs:86:1
   |
86 | macro_rules! print {
   | ^^^^^^^^^^^^^^^^^^
help: a macro with a similar name exists
   |
 3 -     printn!("Water: ok");
 3 +     print!("Water: ok");
   |

error: could not compile `bruna` (bin "bruna") due to 2 previous errors
```

Do not look at the amount. Look at the parts. Every message has the same form:

| Part | Here | What it is for |
| --- | --- | --- |
| `error: ...` | `expected ;` | **What** is wrong |
| `--> src/main.rs:2:42` | file, line 2, column 42 | **Where** |
| The picture with `^` | shows the place | Where, for the eyes |
| `help: ...` | `add ; here` | A proposal. Very often, it is right |

**Start with the first message.** Repair it, and build again. Later messages are often only consequences of the first one.

Add the `;` and build again. Now only the second mistake is left:

```rust fails
fn main() {
    println!("Good morning, I am Bruna.");
    printn!("Water: ok");
}
```

```text
error: cannot find macro `printn` in this scope
  --> src/main.rs:3:5
   |
 3 |     printn!("Water: ok");
   |     ^^^^^^
   |
note: similarly named macro `print` defined here
  --> /home/mira/.rustup/toolchains/stable-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/std/src/macros.rs:86:1
   |
86 | macro_rules! print {
   | ^^^^^^^^^^^^^^^^^^
help: a macro with a similar name exists
   |
 3 -     printn!("Water: ok");
 3 +     print!("Water: ok");
   |

error: could not compile `bruna` (bin "bruna") due to 1 previous error
```

It has looked for similar names and proposes `print!`. This command exists: it prints without starting a new line afterwards. But we wanted `println!`. So the help is a good **proposal**, not an order. You decide. (In the help, `-` stands before the line as it is, and `+` before the line as the compiler proposes it. In other messages, you will also see `~` or `+++` below a line: they mark what would be changed or added.)

The long line with `note:` points into the library of Rust itself, where `print!` is written. You may skip such lines for now.

So we write what we wanted, and all is well again:

```rust
fn main() {
    println!("Good morning, I am Bruna.");
    println!("Water: ok");
    println!("Beans: ok");
}
```

```text
Good morning, I am Bruna.
Water: ok
Beans: ok
```

:::tip[First visit?]
You can create a project, run it and read an error message. This is enough for today. Try the [lab](#demo-lab), then go to [Values and types](/programming/rust/02-values-and-types/). The rest of this page explains what happens behind the commands. Come back when you want to know.
:::

## Why this matters

In 2014, a mistake in the C library OpenSSL became famous under the name **Heartbleed**. A program believed the length that a stranger sent, and read further than the end of its own data. In this way, anybody could read passwords and private keys out of the memory of a large part of the web servers in the world. The mistake was two years old, and many good people had looked at that code.

Google and Microsoft have both reported about their own large C and C++ programs that around **70 percent** of the serious security holes are of this kind: wrong use of memory. These are not beginner's mistakes. Experts make them, because no person can think of everything in a million lines.

Rust gives this job to the compiler. That is why parts of the Linux kernel, of Android, of Windows, of Firefox, and the networks of Cloudflare and Amazon are written in Rust today. Even the command `ls` on Ubuntu 26.04 is a Rust program.

## Objectives

After this page you can:

- explain what a compiler does, and how it differs from an interpreter
- create, check, build and run a project with Cargo
- say what each file in the project is for
- read a compiler message: what, where, why, and the proposed help
- tell a debug build from a release build
- find the explanation of an error code and the documentation without the internet

## Prerequisites

- [The shell](/linux/01-shell/): change directories, run commands
- An editor in which you can write a text file. A good free choice is VS Code with the extension **rust-analyzer**: it shows the compiler's messages while you type.

You do **not** need to know another programming language. If this is your first one, take your time in stage 2 of the course.

## Mental model

```mermaid
flowchart LR
  T["Cargo.toml<br/>name, libraries"] --> C[cargo]
  S["src/main.rs<br/>your text"] --> C
  C -->|"calls"| R["rustc<br/>checks, translates"]
  R -->|"pieces of machine code"| L["linker<br/>joins them"]
  L --> B["target/debug/bruna<br/>one file, runs alone"]
```

Think of a building site. **You** draw the plan (`main.rs`). **Cargo** is the site manager: it knows the material list (`Cargo.toml`), orders what is missing and calls the workers. **rustc** is the engineer who checks the plan very strictly and then has the parts made. The **linker** puts the parts together. In the end stands a house that needs neither the manager nor the engineer any more.

## In depth

### What stands in Cargo.toml

```bash
cat Cargo.toml
```

```text
[package]
name = "bruna"
version = "0.1.0"
edition = "2024"

[dependencies]
```

The format is **TOML**: sections in square brackets, and in them lines with `name = value`.

- `[package]`: facts about your project.
- `name`: also the name of the binary.
- `version`: three numbers, for example 1.4.2. The first changes when something incompatible happens, the second for new abilities, the third for repairs.
- `edition`: which dialect of the language you write. Every few years, there is a new edition (2015, 2018, 2021, 2024) that may change small rules. The compiler knows all of them, and a project keeps its own until you change this line. So old code never breaks.
- `[dependencies]`: libraries from other people. Still empty. In Rust, a library or a program is called a **crate**, and most public ones are at [crates.io](https://crates.io).

### What Cargo builds, and where

After `cargo run`, there are two more things in the project: the file `Cargo.lock` and the directory `target`.

```bash
ls
ls -lh target/debug/bruna
./target/debug/bruna
```

```text title="Example run"
Cargo.lock
Cargo.toml
src
target
-rwxr-xr-x 1 root root 4.3M Dec 24 08:48 target/debug/bruna
Good morning, I am Bruna.
Water: ok
Beans: ok
```

- `Cargo.lock` notes the exact version of every library that was used. So everybody who builds the project gets the same result. Cargo writes it, you never do. Put it into Git.
- `target` holds everything built. You can delete it at any time (`cargo clean` does so), and Cargo builds it again. Never put it into Git. It can grow to several gigabytes.
- `target/debug/bruna` is your program. It runs without Cargo.

Several megabytes for three lines? Most of it is information for searching bugs. This leads to the two kinds of building.

### Debug and release

```bash
cargo build --release
```

```text title="Example run"
   Compiling bruna v0.1.0 (/home/mira/rust/bruna)
    Finished `release` profile [optimized] target(s) in 0.72s
```

`release` is the name of the kind of building, and `[optimized]` means: the compiler has taken more time to make the program fast. After a build without `--release`, `dev` and `[unoptimized + debuginfo]` stand in this line.

| | `cargo build` | `cargo build --release` |
| --- | --- | --- |
| Goes to | `target/debug/` | `target/release/` |
| The build takes | short | longer |
| The program runs | slowly | fast, often 10 to 100 times |
| Extra checks, for example for numbers that are too large | yes | not all |
| For | working on it | giving it to others, measuring |

**The classic beginner's mistake:** "I heard Rust is fast, but my program is slower than Python!" It was the debug build. Never measure the speed without `--release`.

### Four commands for the same text

```cards
eye | `cargo check` | Only checks, and builds no program. The fastest answer to "is my code right?" You will use it most.
box | `cargo build` | Checks and builds the program.
run | `cargo run` | Builds if necessary and starts it.
tool | `cargo clean` | Deletes `target`.
```

If you give your program its own arguments, put two dashes in front: `cargo run -- --help`. What stands before `--` is for Cargo, what stands after it goes to your program.

### Error codes and the built-in book

Many messages have a code such as `E0425`. Take this program:

```rust fails
fn main() {
    println!("Cups today: {}", cups);
}
```

```text
error[E0425]: cannot find value `cups` in this scope
 --> src/main.rs:2:32
  |
2 |     println!("Cups today: {}", cups);
  |                                ^^^^ not found in this scope

For more information about this error, try `rustc --explain E0425`.
error: could not compile `bruna` (bin "bruna") due to 1 previous error
```

The `{}` is a place in the text where a value is put in (more on the next page). Here, nobody has said what `cups` is. The last line shows where you can read more:

```bash
rustc --explain E0425 | head -n 20
```

````text
An unresolved name was used.

Erroneous code examples:

```
something_that_doesnt_exist::foo;
// error: unresolved name `something_that_doesnt_exist::foo`

// or:

trait Foo {
    fn bar() {
        Self; // error: unresolved name `Self`
    }
}

// or:

let x = unknown_variable;  // error: unresolved name `unknown_variable`
```
````

(`head -n 20` shows only the first 20 lines.) Each code has such an explanation with an example of the mistake and its repair. It works without the internet, as does the whole documentation: `rustup doc` opens it in your browser, and `rustup doc --book` opens the official book.

### Errors and warnings

An **error** means: no program. A **warning** means: I build it, but look at this.

```rust warns
fn main() {
    let water = 100;
    println!("Beans: ok");
}
```

```bash
cargo run -q
```

```text
warning: unused variable: `water`
 --> src/main.rs:2:9
  |
2 |     let water = 100;
  |         ^^^^^ help: if this is intentional, prefix it with an underscore: `_water`
  |
  = note: `#[warn(unused_variables)]` (part of `#[warn(unused)]`) on by default

Beans: ok
```

`let water = 100;` gives a value a name (this comes on the next pages). But the name is never used. Perhaps you forgot something? The program ran in spite of it. `unused_variables` is the name of this check. The part `on by default` says that it is always switched on. Take warnings seriously. A project with 200 ignored warnings hides the one that matters. The aim is zero.

### Comments

Everything after `//` until the end of the line is for people. The compiler jumps over it:

```rust
// Shown when the machine wakes up.
fn main() {
    println!("Good morning!"); // the display has 16 characters
    /* A comment
       over several lines. */
    println!("Coffee?");
}
```

```text
Good morning!
Coffee?
```

Write **why**, not what. `// print good morning` helps nobody. `// the display has 16 characters` does.

There is a third kind, `///`, which becomes a documentation page. It comes later in the course.

### One look for all: rustfmt

People can quarrel about spaces for years. Rust ended this with a tool. Suppose that your file looks like this:

```rust
fn main(){println!("Water: ok");
        println!( "Beans: ok" ) ;
}
```

```bash
cargo fmt
cat src/main.rs
```

```text
fn main() {
    println!("Water: ok");
    println!("Beans: ok");
}
```

`cargo fmt` rewrites your files in the standard form. It changes only the look, never the meaning. Set your editor so that it does this on each save, and never think about it again.

Its sister is `cargo clippy`. It gives advice about style and typical mistakes, far more than the compiler does. You will meet it again.

### rustup, the tool that manages the tools

| Command | What it does |
| --- | --- |
| `rustup update` | Installs the newest version |
| `rustup show` | Shows what is installed and active |
| `rustup component add clippy rustfmt` | Adds tools. The standard installation has these two already |
| `rustup target add aarch64-unknown-linux-gnu` | Adds what you need to build for another kind of computer, here 64-bit ARM |
| `rustup doc` | Opens the documentation on your disk |

Rust has three **channels**: `stable` (a new version every six weeks, use this one), `beta` (the next one, for testing) and `nightly` (built every night, with unfinished features).

A project can fix its version in a file `rust-toolchain.toml`. Then everybody in the team, and the build server, uses the same one:

```toml
[toolchain]
channel = "1.100.1"
components = ["clippy", "rustfmt"]
```

### Without Cargo

For one single file, you can call the compiler yourself. You will rarely do it, but it takes the magic away from Cargo:

```bash
rustc src/main.rs -o bruna-small
./bruna-small
file bruna-small | cut -d, -f1,2
ldd bruna-small
```

```text title="Example run"
Water: ok
Beans: ok
bruna-small: ELF 64-bit LSB pie executable, x86-64
	linux-vdso.so.1 (0x00007f503cbe6000)
	libgcc_s.so.1 => /lib/x86_64-linux-gnu/libgcc_s.so.1 (0x00007f503cb50000)
	libc.so.6 => /lib/x86_64-linux-gnu/libc.so.6 (0x00007f503c800000)
	/lib64/ld-linux-x86-64.so.2 (0x00007f503cbe8000)
```

- `-o bruna-small` gives the name of the output file.
- `file` says what a file is: a program (ELF) for 64-bit x86 computers.
- `ldd` shows which shared libraries it needs. Rust itself is **inside** the file. Only the C library of the system is outside. So the binary runs on any Linux of the same kind whose C library is **not older** than yours. How to get rid of this last tie is explained in the page about building and releasing.

## Worked example

Bruna's display has 16 characters per line. The first task: a start screen, clean and without a warning.

**1. A new project.**

```bash
cd ..
cargo new screen
cd screen
```

```text
    Creating binary (application) `screen` package
note: see more `Cargo.toml` keys and their definitions at https://doc.rust-lang.org/cargo/reference/manifest.html
```

**2. Write the text.** With a mistake that everybody makes once: a quotation mark inside of a text.

```rust fails
fn main() {
    println!("+----------------+");
    println!("| Blue Cup       |");
    println!("| "Bruna"  v0.1  |");
    println!("+----------------+");
}
```

```bash
cargo check -q
```

```text
error: expected `,`, found `"  v0.1  |"`
 --> src/main.rs:4:23
  |
4 |     println!("| "Bruna"  v0.1  |");
  |                       ^^^^^^^^^^^ expected `,`

error: could not compile `screen` (bin "screen") due to 1 previous error
```

**3. Read it.** Line 4. The text ended at the second `"`, and then came a word that does not fit. The compiler expected a comma. This time, there is no useful `help`. What we want to say is: "this quotation mark belongs to the text". For this, a backslash stands in front: `\"`.

**4. Repair.**

```rust
fn main() {
    println!("+----------------+");
    println!("| Blue Cup       |");
    println!("| \"Bruna\"  v0.1  |");
    println!("+----------------+");
}
```

```bash
cargo run -q
```

```text
+----------------+
| Blue Cup       |
| "Bruna"  v0.1  |
+----------------+
```

**5. Make the version for the machine.**

```bash
cargo build --release -q
ls target/release/screen
```

```text
target/release/screen
```

**What you should remember:** check early (`cargo check` costs less than a second), read the first message, repair one thing, check again.

## Demo lab

You need a machine with Rust. The labs of this course are in the repository of this site.

1. Get the files, and go to the labs:

   ```bash norun
   git clone https://github.com/prasaisushant/learn.git
   cd learn/labs/programming/rust
   ```

2. Prepare the lab. This copies a small project to `~/rust-labs/01-first-program`:

   ```bash norun
   ./01-first-program/setup.sh
   cd ~/rust-labs/01-first-program
   ```

3. Look at the project with `ls` and `cat Cargo.toml`. What is the name of the program?
4. Read `TASK.md`. The program must show Bruna's menu exactly as in `expected.txt`. One hint: a backslash has a special meaning inside a text, as in `\"`. If you want to print the backslash itself, write two: `\\`.
5. Edit `src/main.rs`. After each change: `cargo check`. Provoke at least three different errors on purpose and read them: a missing bracket, a missing quotation mark, a wrong name.
6. Compare your output with the expected one:

   ```bash norun
   cargo run -q | diff - expected.txt && echo "Same!"
   ```

   `diff` shows the lines that are different. The `-` means "what comes through the pipe". If there is no difference, `diff` is silent, and you see `Same!`.
7. Format the code with `cargo fmt`, and ask `cargo clippy` for advice.
8. Build with `--release` and compare the sizes with `ls -lh target/debug/first-program target/release/first-program`.
9. Clean up: go back to the labs directory and run `./01-first-program/teardown.sh`.

All labs work this way: `setup.sh` prepares, `TASK.md` tells you the job, `break.sh` brings the broken program for the break-fix part, `teardown.sh` deletes the copy in `~/rust-labs`. A solution is in the directory `solution` of the lab. Look at it afterwards.

## Exercises

**Recall**

1. What is the difference between a compiler and an interpreter?
2. What does `cargo check` do that `cargo build` also does, and what does it leave out?
3. Which of these belong into Git: `Cargo.toml`, `Cargo.lock`, `target/`, `src/`?

**Apply**

4. Create a project `label` that prints your name in a frame of `*` signs.
5. Print this line exactly: `Say "ah" \ and "oh"`. (The backslash is a special sign in a text. To get one, write two.)
6. Find the explanation for the error `E0384` without the internet. What is its subject?

**Troubleshoot**

7. `cargo run` says: `error: could not find Cargo.toml in /home/mira or any parent directory`. What is the reason?
8. `cargo build` says ``error: linker `cc` not found``. What is missing, and how do you get it?
9. A colleague gets 14 errors and starts with the last one. What do you advise, and why?

**Design**

10. Your team has five developers and one build server. How do you make sure that all use the same Rust version, the same library versions and the same formatting?
11. Bruna's computer has an ARM chip and no internet connection. Do you install Rust on it? What do you do instead?
12. A program is slow. A colleague wants to rewrite it at once. Which question do you ask first?

<details>
<summary>Solutions</summary>

1. A compiler translates the whole program before it runs and leaves a finished file. An interpreter translates while the program runs, and is needed each time.
2. Both check your code. (A few rare checks happen only in a real build. You'll meet one on the next page.) `cargo check` does not make a program, so it is much faster.
3. All except `target/`.
4. For example:

   ```rust norun
   fn main() {
       println!("************");
       println!("*  Lena    *");
       println!("************");
   }
   ```

5. `println!("Say \"ah\" \\ and \"oh\"");`
6. `rustc --explain E0384`: it is about a variable that gets a second value although it is not allowed to change.
7. You are not in a project directory. `cd` into the one with `Cargo.toml`.
8. The linker, which comes with the C tools. On Ubuntu: `sudo apt install build-essential`.
9. Start with the first. The others are often consequences and disappear by themselves.
10. A file `rust-toolchain.toml` with a fixed version, `Cargo.lock` in Git, and the build server runs `cargo fmt --check`. (`--check` changes nothing. It fails if a file is not formatted.)
11. No. Build on your computer for the target `aarch64-unknown-linux-gnu` and copy the finished binary. It needs no Rust there. (Doing this really takes one more tool, a linker for ARM. It comes in the page about releasing.)
12. "Did you measure the release build?"

</details>

## Break-fix scenario

Time limit: 10 minutes. In the labs directory, run `./01-first-program/break.sh`. It creates `~/rust-labs/01-first-program-broken`.

**The message:** "I only wanted to change the greeting, and now nothing works any more." The program must build without errors **and without warnings**, and print what `expected.txt` says.

<details>
<summary>Solution</summary>

1. `cargo check` shows ``error: mismatched closing delimiter: `}` ``. The picture marks line 4 with `unclosed delimiter`: in the second `println!`, one `)` is missing.
2. The next check: ``cannot find macro `prinltn` in this scope``. A typing mistake. The help line gives the right name.
3. Now it builds, but with a warning: `unused variable: beans`. The line with `let beans` is left over. Delete it.
4. `cargo run -q | diff - expected.txt` still shows a difference: the text says `Good moning`. **The compiler checks the form, not the sense.** It cannot know what you wanted to say. For this, you compare the output, and later you write tests.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which command only checks the code and does not make a program? Type the full command.
= cargo check
! It is the fastest way to know whether the code is right.

? What does the binary need on the computer where it runs?
+ Nothing of Rust. Only the C library of the system
- The Rust compiler
- Cargo and the source code
! It is finished machine code. This is the advantage of a compiler.

? In which function does every program begin? Type its name.
= main
= main()
! `fn main()`.

? `error: expected ;` stands at `src/main.rs:7:30`. What is 30?
- The number of errors
- The error code
+ The column, the 30th character of line 7
! File, line, column.

? There are nine error messages. Where do you start?
+ With the first
- With the last
- With the longest
! The later ones are often only consequences.

? Which directory can you delete at any time?
~ target
~ target/
! Cargo builds it again. `cargo clean` does the same.

? Your program is slow. What do you check first?
- Whether the computer is new enough
+ Whether you measured the release build
- Whether the code has comments
! A debug build can be many times slower.

? What does a warning mean?
- The program was not built
+ The program was built, but something looks wrong
- The computer is in danger
! Errors stop the build. Warnings do not.

? Which file notes the exact versions of all libraries?
- Cargo.toml
+ Cargo.lock
- main.rs
! `Cargo.toml` says what you want, `Cargo.lock` what was really taken.

? How do you write a double quotation mark inside of a text?
+ `\"`
- `""`
- `'`
! The backslash says: the next sign belongs to the text.
```

## Common mistakes

- **Measuring the debug build.** Always `--release`.
- **Fighting with the message instead of reading it.** The answer often stands behind `help:`.
- **Repairing five things at once.** One thing, then `cargo check`.
- **Putting `target/` into Git or into a backup.** It is large and useless.
- **Deleting `Cargo.lock` "to be on the safe side".** Then the next build may take other library versions.
- **Running `sudo cargo`.** It then creates files that belong to root, and your next normal build fails with "Permission denied".
- **Installing an old Rust from the packages of the distribution** and wondering why examples do not build. Use rustup.

## In production

- **CI** (a build server) runs these commands for every change, and stops at the first failure: `cargo fmt --check`, `cargo clippy -- -D warnings` (treat warnings as errors), `cargo test`, `cargo build --release --locked`. `--locked` means: if `Cargo.lock` does not fit, fail, and do not quietly take new versions.
- **Containers:** you build in a large image with Rust and copy only the binary into a small one. The finished image often has less than 20 MB. The page about releasing shows it.
- **Fixed versions:** a service that you build again in three years needs `rust-toolchain.toml` and `Cargo.lock`.
- **Build time** is the known weakness of Rust. Large projects need minutes. A cache for `target/` and for `~/.cargo/registry` in CI helps most.

## The same idea in other languages

| | Rust | Python | Go |
| --- | --- | --- | --- |
| Translated | Before, by `rustc` | While running, by the interpreter | Before, by the Go compiler |
| You deliver | One binary | The source, and a Python on the target | One binary |
| Project file | `Cargo.toml` | `pyproject.toml` | `go.mod` |
| Exact versions | `Cargo.lock` | depends on the tool, for example `uv.lock` | `go.sum` protects the versions of `go.mod` |
| Finds a wrong type | Before the program exists | When the line runs | Before the program exists |
| Finds wrong use of memory | Before the program exists | Not possible, a garbage collector cleans up | Not possible, a garbage collector cleans up |

[What is programming?](/programming/python/01-what-is-programming/) in the Python course explains programs and languages from the very beginning.

## Oral questions

1. *What happens between `cargo run` and the first line of output?* Strong answer: Cargo reads `Cargo.toml`, looks whether something changed, calls rustc, the linker joins the parts, then the binary starts. ([Mental model](#mental-model))
2. *Why does somebody choose a language with such a strict compiler?* Strong answer: memory mistakes and their security holes are found before the program exists; the price is time at the beginning. ([Why this matters](#why-this-matters))
3. *Debug and release: the difference, and when do you use which?* ([Debug and release](#debug-and-release))
4. *What are `Cargo.toml` and `Cargo.lock` for?* Strong answer: wish and result; the second one makes builds repeatable. ([What Cargo builds](#what-cargo-builds-and-where))
5. *How do you read a compiler message?* Strong answer: first message, what, where, help, `--explain`. ([The first quarrel](#the-first-quarrel-with-the-compiler))

## Cheat sheet

| Task | Command |
| --- | --- |
| New project | `cargo new NAME` |
| Check only | `cargo check` |
| Build and run | `cargo run`, quiet: `cargo run -q` |
| Arguments for your program | `cargo run -- ARG` |
| For others, fast | `cargo build --release` |
| Format, advice | `cargo fmt`, `cargo clippy` |
| Explain an error | `rustc --explain E0425` |
| Documentation | `rustup doc` |
| New version of Rust | `rustup update` |
| Delete built files | `cargo clean` |

## Primary sources

- [The Rust Programming Language, chapter 1](https://doc.rust-lang.org/book/ch01-00-getting-started.html)
- [The Cargo Book](https://doc.rust-lang.org/cargo/)
- [The rustup book](https://rust-lang.github.io/rustup/)
- [Index of error codes](https://doc.rust-lang.org/error_codes/error-index.html)
- [Chromium: memory safety](https://www.chromium.org/Home/chromium-security/memory-safety/), the source of the 70 percent

```next
You can create a Rust project, build it for yourself and for others, and you read a compiler message instead of being afraid of it.
Bruna's old counter goes from 255 back to 0. It is no accident that it happens at exactly this number, and in a Rust program you will see it happen, or be stopped, on the next page.
/programming/rust/02-values-and-types/ | Values and types
```
