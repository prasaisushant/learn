---
title: Variables
description: let and mut, why values do not change by default, shadowing, constants and statics, scope, and how types are found.
sidebar:
  label: Variables
  order: 3
---

*Tested with Rust 1.100.1 (edition 2024). Time: about 60 minutes with the lab.*

```story
You read R.'s old program for the first time. In line 88 stands `t = 92;`. In line 410, `t = t + 1;`. In line 1377, `t = 0;`.
What is `t`? In line 88, it is the temperature of the water. In line 410, somebody uses it to count time. In line 1377, it is the tip.
"One name for three things," you murmur. And every line may change it. To know what `t` is in line 1400, you must read all 1399 lines before. **This** is why nobody has dared to repair Bruna for twelve years.
```

```guess
? In Rust, you write `let t = 92;` and later `t = 93;`. What happens?
- `t` is 93 now
+ The compiler refuses
- `t` is 92 and 93 at the same time
! A value with a name stays as it is, for ever, unless you say from the beginning that it may change. So if you see `let t = 92;`, you know what `t` is. You need not read the rest of the program.
```

## The basics first

### Give a value a name

```bash
cargo new variables -q
cd variables
```

```rust
fn main() {
    let temperature = 92;
    println!("The water has {temperature} degrees.");
    println!("Tea needs {} degrees more.", 100 - temperature);
}
```

```text
The water has 92 degrees.
Tea needs 8 degrees more.
```

`let temperature = 92;` does two things: it makes a place in memory for the value 92, and it gives this place a name. We say: the **variable** `temperature` is **bound** to 92. From then on, the name can be used wherever the value could stand.

The `=` is not the equals sign of mathematics. Read it from right to left: "take 92, and call it `temperature`".

### It does not change

```rust fails
fn main() {
    let temperature = 92;
    println!("{temperature}");
    temperature = 93;
    println!("{temperature}");
}
```

```text
error[E0384]: cannot assign twice to immutable variable `temperature`
 --> src/main.rs:4:5
  |
2 |     let temperature = 92;
  |         ----------- first assignment to `temperature`
3 |     println!("{temperature}");
4 |     temperature = 93;
  |     ^^^^^^^^^^^^^^^^ cannot assign twice to immutable variable
  |
help: consider making this binding mutable
  |
2 |     let mut temperature = 92;
  |         +++

For more information about this error, try `rustc --explain E0384`.
error: could not compile `variables` (bin "variables") due to 1 previous error
```

**Immutable** means "cannot be changed". The message tells you both the place of the first value and the solution. If the value really has to change, say so with **`mut`** (from *mutable*, changeable):

```rust
fn main() {
    let mut temperature = 92;
    println!("{temperature}");
    temperature = 93;
    println!("{temperature}");
    temperature += 5;
    println!("{temperature}");
}
```

```text
92
93
98
```

`temperature += 5` is short for `temperature = temperature + 5`. There are also `-=`, `*=`, `/=` and `%=`. (There is no `++` as in C.)

```scene
title A name with and without mut
a letter 0,0 "let cups = 26" "carved in stone"
b box 100,0 "26" "stays 26"
c letter 0,1.3 "let mut tank = 80" "written with chalk"
d box 100,1.3 "80" "may change"
a -- b
c -- d
step Without `mut`, name and value belong together until the end. | a>b "is" blue | hi a
step With `mut`, you can wipe out the value and write a new one. | c>d "now 75" orange | hi d
step But only a value of the **same type**. The box keeps its size. | c>d "now 70" orange | hi d
```

### Is this not annoying?

On the first day, yes. But look at what you get. In a program of 500 lines, perhaps 60 variables have no `mut` and 8 have one. If something goes wrong, you look at 8 names and not at 68. The word `mut` is a small warning sign: **here something moves.**

The compiler helps in the other direction, too. A `mut` that nobody needs gives a warning:

```rust warns
fn main() {
    let mut beans = 40;
    println!("{beans}");
}
```

```text
warning: variable does not need to be mutable
 --> src/main.rs:2:9
  |
2 |     let mut beans = 40;
  |         ----^^^^^
  |         |
  |         help: remove this `mut`
  |
  = note: `#[warn(unused_mut)]` (part of `#[warn(unused)]`) on by default

40
```

:::tip[First visit?]
Three things are enough: `let` gives a name, `mut` allows changes, and names live until the closing bracket. Read [Shadowing](#shadowing-a-new-variable-with-the-old-name) as well, because you will see it in every Rust program. Then go to the lab.
:::

## Why this matters

Many of the most difficult faults in programs have the same form: "at this point, the value should be 5, and it is 7. Who has changed it?" In a large program with many threads at the same time, this search takes days.

Rust turns the question around. A value that nobody may change cannot be changed by mistake. And two parts of a program may read the same unchangeable value at the same time without any danger. This small rule about `let` is the first step to the large promise of Rust, *fearless concurrency*, in stage 5.

## Objectives

After this page you can:

- create variables with `let` and `let mut`, and explain why `mut` is not the standard
- use shadowing, and tell it apart from changing a value
- choose between `let`, `const` and `static`
- say where a variable begins to exist and where it ends
- write a type where the compiler cannot find it
- read the errors `E0384`, `E0381` and `E0284`

## Prerequisites

- [Values and types](/programming/rust/02-values-and-types/)

## Mental model

```mermaid
flowchart TD
  Q1{"Does the value ever change?"}
  Q1 -->|no| Q2{"Known when you write the program,<br/>and needed in many places?"}
  Q1 -->|yes| M["let mut x"]
  Q2 -->|yes| C["const X"]
  Q2 -->|no| L["let x<br/>(the normal case)"]
```

Begin always with `let`. Add `mut` only when the compiler asks for it. So you never have more changeable things than necessary, and it costs you no thinking at all.

## In depth

### Shadowing: a new variable with the old name

```rust
fn main() {
    let price = "350";
    let price: u32 = price.parse().unwrap();
    let price = price * 2;
    println!("{price}");
}
```

```text
700
```

There are three `let`, so there are **three variables**. Each new one has the same name and puts the older one into its shadow. This is **shadowing**.

- `"350"` is a text. `.parse()` tries to make a number out of it. The type `u32` on the left says which kind.
- `parse` can fail (what if the text is `"abc"`?). `.unwrap()` means: "give me the result, or panic". For learning, this is fine. The page about errors shows better ways.

Why not simply `mut`? Because of the type:

```rust fails
fn main() {
    let mut price = "350";
    price = 350;
    println!("{price}");
}
```

```text
error[E0308]: mismatched types
 --> src/main.rs:3:13
  |
2 |     let mut price = "350";
  |                     ----- expected due to this value
3 |     price = 350;
  |             ^^^ expected `&str`, found integer

For more information about this error, try `rustc --explain E0308`.
error: could not compile `variables` (bin "variables") due to 1 previous error
```

A changeable variable may get another **value**, but never another **type**.

| | `let mut x` and `x = ...` | a second `let x = ...` |
| --- | --- | --- |
| How many variables | One | Two |
| Other type possible | No | Yes |
| Afterwards changeable | Yes | No, if there is no `mut` |
| Typical use | Counters, sums, buffers | Steps of processing: text, then number, then rounded number |

Shadowing saves you from names such as `price_text`, `price_number`, `price_final`. After the last step, the raw value can no longer be used by mistake, and this is good.

### Where a variable lives: scope

A variable exists from its `let` to the end of the **block**, the `{ }` around it. This area is its **scope**:

```rust
fn main() {
    let cups = 26;
    {
        let cups = 99;
        let beans = 40;
        println!("inside:  cups {cups}, beans {beans}");
    }
    println!("outside: cups {cups}");
}
```

```text
inside:  cups 99, beans 40
outside: cups 26
```

```boxes
title The inner cups and the beans exist only between the inner brackets
row outer block
seg cups = 26 | the whole time | blue | 4
row inner block
seg | | gray | 1
seg cups = 99, beans = 40 | end at the inner } | orange | 2
seg | | gray | 1
```

Inside, the new `cups` puts the old one into its shadow. After the bracket `}`, the inner variables are gone, and the outer one is visible again, unchanged. If you use `beans` outside, you get `cannot find value beans in this scope`.

At first, this looks like a small detail. But remember it: **at the closing bracket, a variable ends.** In stage 2, you will see that exactly there, Rust cleans up memory, closes files and opens locks, without a word from you.

### A block gives a value

```rust
fn main() {
    let price = {
        let base = 350;
        let extra = 50;
        base + extra
    };
    println!("{price}");
}
```

```text
400
```

The last line in the block has **no semicolon**. So its value becomes the value of the whole block, and `price` gets it. `base` and `extra` do not dirty the rest of the program. The next page explains this in detail.

### First the name, later the value

```rust
fn main() {
    let drink;
    let hour = 9;
    if hour < 11 {
        drink = "Cappuccino";
    } else {
        drink = "Espresso";
    }
    println!("{drink}");
}
```

```text
Cappuccino
```

This is allowed even without `mut`, because `drink` gets its value only once. (`if` decides between two blocks. More on the page after the next.) But Rust checks that there **is** a value on every way:

```rust fails
fn main() {
    let drink: &str;
    let hour = 9;
    if hour < 11 {
        drink = "Cappuccino";
    }
    println!("{drink}");
}
```

```text
error[E0381]: used binding `drink` is possibly-uninitialized
 --> src/main.rs:7:16
  |
2 |     let drink: &str;
  |         ----- binding declared here but left uninitialized
3 |     let hour = 9;
4 |     if hour < 11 {
  |        --------- if this `if` condition is `false`, `drink` is not initialized
5 |         drink = "Cappuccino";
6 |     }
  |      - an `else` arm might be missing here, initializing `drink`
7 |     println!("{drink}");
  |                ^^^^^ `drink` used here but it is possibly-uninitialized
  |
  = note: when checking initialization, the compiler describes possible control-flow paths without evaluating whether branch conditions can actually have the values shown

For more information about this error, try `rustc --explain E0381`.
error: could not compile `variables` (bin "variables") due to 1 previous error
```

"Possibly without a value." After 11 o'clock, nobody has said what `drink` is. In C, you would now read whatever stood in this memory before. Do you remember? *On some mornings, the names of old drinks appear in new orders.* That was Bruna's **second fault**: R. had forgotten a value on one of the ways, and the display showed what an earlier order had left in the memory. In Rust, this program does not exist.

### When the compiler cannot find the type

Usually, you do not write types. The compiler looks at the value, and also at what you do with it later:

```rust
fn main() {
    let small = 26;
    let limit: u8 = 100;
    println!("{}", small < limit);
}
```

```text
true
```

`small` is a `u8` here, not an `i32`, because it is compared with a `u8`. But sometimes, nothing gives a hint:

```rust fails
fn main() {
    let price = "350".parse().unwrap();
    println!("{price}");
}
```

```text
error[E0284]: type annotations needed
    --> src/main.rs:2:9
     |
   2 |     let price = "350".parse().unwrap();
     |         ^^^^^         ----- type must be known at this point
     |
     = note: cannot satisfy `<_ as FromStr>::Err == _`
     = note: the type must also implement `FromStr`
note: required by a bound in `core::str::<impl str>::parse`
    --> /home/mira/.rustup/toolchains/stable-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/str/mod.rs:2776:21
     |
 131 | impl str {
...
2776 |     pub fn parse<F: FromStr>(&self) -> Result<F, F::Err> {
     |                     ^^^^^^^ required by this bound in `core::str::<impl str>::parse`
help: consider giving `price` an explicit type
     |
   2 |     let price: /* Type */ = "350".parse().unwrap();
     |              ++++++++++++

For more information about this error, try `rustc --explain E0284`.
error: could not compile `variables` (bin "variables") due to 1 previous error
```

"I should make something out of this text. But what?" (Its sister `E0282` begins with the same words, for example for `let list = Vec::new();`, if nothing ever says what goes into the list. The repair is the same.) There are two ways to answer:

```rust
fn main() {
    let a: u32 = "350".parse().unwrap();
    let b = "350".parse::<f64>().unwrap();
    println!("{a} {b:?}");
}
```

```text
350 350.0
```

The second form, `::<f64>`, is called **turbofish**, because it looks like a fish in a hurry. It gives a type to a function.

### Constants

```rust
const SECONDS_PER_DAY: u64 = 24 * 60 * 60;
const MAX_CUPS: u32 = 100_000;

fn main() {
    println!("{SECONDS_PER_DAY} {MAX_CUPS}");
}
```

```text
86400 100000
```

A `const` is not a place in memory. It is a **name for a value that the compiler puts in** wherever the name stands.

- The type must be written.
- The value must be known when the program is built. Calculations are allowed. The result of a function that reads a file is not.
- It can stand outside of functions, and is then visible everywhere in the file.
- Names in CAPITALS with `_`.

Why not simply write 86400? Because of the person who reads it in two years. A number without a name in the middle of the code is called a **magic number**. Give it a name.

There is also `static`:

```rust
static GREETING: &str = "Welcome to the Blue Cup";

fn main() {
    println!("{GREETING}");
}
```

```text
Welcome to the Blue Cup
```

A `static` is a real place in memory that exists once and for the whole time of the program. For normal values, take `const`. You need `static` for things that must exist exactly once, such as a common counter for all threads. That comes in stage 5. A changeable one, `static mut`, exists, but every use needs `unsafe`, for a good reason: everybody could change it at any time. This was R.'s `t`.

### Names

| Thing | Form | Example |
| --- | --- | --- |
| Variables, functions, files | `snake_case` | `water_level` |
| Constants, statics | `SCREAMING_SNAKE_CASE` | `MAX_CUPS` |
| Types | `UpperCamelCase` | `CoffeeMachine` |

The compiler gives a warning if you do it differently. A name may contain letters, digits and `_`, but not begin with a digit. Words of the language itself (`let`, `fn`, `match`, `type` and more) are taken.

**The underscore** has a special meaning:

```rust
fn main() {
    let _later = 5;
    let (cups, _) = (26, "not interesting");
    let _ = "350".parse::<u32>();
    println!("{cups}");
}
```

```text
26
```

- `_later`: "I know that this is not used. No warning, please."
- `_` alone: "I do not even want a name for it." The value is not kept.

### Look inside: dbg!

If you want to know a value while you are searching for a fault, `dbg!` is better than `println!`:

```rust
fn main() {
    let cups = 26;
    let total = dbg!(cups * 350) + 100;
    dbg!(total);
}
```

```text
[src/main.rs:3:17] cups * 350 = 9100
[src/main.rs:4:5] total = 9200
```

It prints the file, the line, the column, the expression **and** the value, on the error output, and passes the value on. So you can put it into the middle of a calculation. Remove it before you give the program to others.

### What does a variable cost?

Nothing, usually. A variable that never changes often does not even exist in the finished program: the compiler puts the value directly where it is needed. So use many variables with good names. `let sales_per_cup = total / cups;` in a line of its own is not slower than a long formula. It is only easier to read.

## Worked example

The temperature control of Bruna. The sensor gives a text in tenths of a degree, `" 923 "`. The display should show whole degrees, and a warning light if it is above 95.

**1. A first version,** as people write it who come from other languages: one variable, always changed.

```rust fails
fn main() {
    let mut t = " 923 ";
    t = t.trim();
    t = t.parse().unwrap();
    t = t / 10.0;
    println!("{t}");
}
```

```text
error[E0277]: the trait bound `&str: FromStr` is not satisfied
    --> src/main.rs:4:11
     |
   4 |     t = t.parse().unwrap();
     |           ^^^^^ the trait `FromStr` is not implemented for `&str`
     |
help: the trait `FromStr` is implemented for `String`
    --> /home/mira/.rustup/toolchains/stable-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/alloc/src/string.rs:2924:1
     |
2924 | impl FromStr for String {
     | ^^^^^^^^^^^^^^^^^^^^^^^
note: required by a bound in `core::str::<impl str>::parse`
    --> /home/mira/.rustup/toolchains/stable-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/str/mod.rs:2776:21
     |
 131 | impl str {
...
2776 |     pub fn parse<F: FromStr>(&self) -> Result<F, F::Err> {
     |                     ^^^^^^^ required by this bound in `core::str::<impl str>::parse`

error[E0369]: cannot divide `&str` by `{float}`
 --> src/main.rs:5:11
  |
5 |     t = t / 10.0;
  |         - ^ ---- {float}
  |         |
  |         &str

Some errors have detailed explanations: E0277, E0369.
For more information about an error, try `rustc --explain E0277`.
error: could not compile `variables` (bin "variables") due to 2 previous errors
```

**2. Read it.** It's long, but the first line is enough. In plain words: "`FromStr` is the ability to be made out of a text. `&str` does not have it." Why `&str`? Because `t` began as a text, and its type never changes. So `parse` is asked to make a text out of a text. And in the next line, a text cannot be divided by 10. Two complaints, one reason: `t` is a text and must remain one. (`trim` cuts off spaces at both ends.)

**3. Say what each step gives.** Each step gets a `let`:

```rust
const WARN_ABOVE: f64 = 95.0;

fn main() {
    let raw = " 923 ";
    let tenths: f64 = raw.trim().parse().unwrap();
    let degrees = tenths / 10.0;
    let too_hot = degrees > WARN_ABOVE;
    println!("{degrees:.0} degrees, warning: {too_hot}");
}
```

```text
92 degrees, warning: false
```

**4. Compare.** Not a single `mut`. Each name says what it holds, including the unit: `tenths` is not `degrees`. The Mars probe *Climate Orbiter* was lost in 1999 because one program calculated in pounds and the other in newtons. A name costs nothing.

**What you should remember:** do not change a value step by step. Make a new value at each step.

## Demo lab

1. `./03-variables/setup.sh`, then `cd ~/rust-labs/03-variables`.
2. The project contains a part of R.'s old program, translated into Rust word by word: everything is `mut`, and the variable `t` has three jobs. It does not compile. Read `TASK.md`.
3. `cargo check`. What does each message say? Write down the error codes, and look one of them up with `rustc --explain`.
4. Rewrite it: one name for each thing, constants for the numbers 95 and 350, and no `mut` that is not necessary. In the end, there should be exactly **one** `mut`.
5. `cargo run -q | diff - expected.txt && echo "Same!"`
6. `cargo clippy` should be silent.
7. `./03-variables/teardown.sh`

## Exercises

**Recall**

1. What does `mut` allow, and what does it still not allow?
2. What is the difference between shadowing and changing a value?
3. Name two differences between `let` and `const`.

**Apply**

4. Turn the text `" 42 "` into a number and print its double. Use only the name `n`, and no `mut`.
5. Exchange the values of two variables `a` and `b`, so that afterwards `a` has the old value of `b`. (A tuple helps: `let (a, b) = ...`.)
6. Write a constant for the number of minutes in a week, as a calculation.

**Troubleshoot**

7. `error[E0384]: cannot assign twice to immutable variable`. Which two repairs are possible, and how do you decide?
8. `error[E0282]: type annotations needed`. What does the compiler want from you?
9. This program prints 5, and the author expected 6. Why?

   ```rust norun
   fn main() {
       let count = 5;
       {
           let count = count + 1;
       }
       println!("{count}");
   }
   ```

**Design**

10. In your team, somebody writes `let mut` everywhere, "so that I need not think about it". What do you answer?
11. Which of these do you make a `const`: the number of days in a week, the price of an Espresso, the address of a database, the maximum length of a line on the display?
12. A function has 14 variables. What does this tell you, and what could you do?

<details>
<summary>Solutions</summary>

1. Another value. Not another type.
2. Shadowing creates a new variable with the same name; the type may be another one. Changing puts a new value into the same variable and needs `mut`.
3. `const` needs a type, and its value must be known while building. It can stand outside of functions. It can never be `mut`.
4. ```rust
   fn main() {
       let n = " 42 ";
       let n: i32 = n.trim().parse().unwrap();
       println!("{}", n * 2);
   }
   ```

   ```text
   84
   ```

5. `let (a, b) = (b, a);`
6. `const MINUTES_PER_WEEK: u32 = 7 * 24 * 60;`
7. Add `mut`, or use a new `let`. If it is the same thing at a later time (a counter), take `mut`. If it is a new thing, take a new variable, preferably with a new name.
8. A type, for example `let n: u32 = ...` or `parse::<u32>()`.
9. The inner `let` makes a new variable that ends at the inner bracket. Without the inner `let`, and with `let mut count` outside, it would be 6. (The compiler gives a hint, too: the inner `count` is never used.)
10. The word `mut` tells the reader what changes. If it stands everywhere, it tells nothing. And the compiler can no longer warn about an accidental change.
11. The days: yes. The length of the line: yes, if the display never changes. The price and the address: no. They change without a new program, so they belong into a configuration.
12. It probably does several jobs. Divide it into functions (next page), or give parts of it their own block.

</details>

## Break-fix scenario

Time limit: 10 minutes. `./03-variables/break.sh`, then `~/rust-labs/03-variables-broken`.

**The message:** "The program compiles and has no errors, but the sum of the day is always 0. The compiler gave some warnings, but it runs, so I ignored them."

<details>
<summary>Solution</summary>

1. `cargo run -q` shows `Total: 0.00`. And the warnings: `unused variable: total`, twice.
2. In the inner blocks stands `let total = total + ...`. Each time, a **new** variable is created, which ends at the bracket. The outer `total` never changes.
3. Repair: outside `let mut total = 0;`, inside `total += ...` without `let`.
4. **The lesson:** the compiler had seen the fault. The warning "unused variable" was the solution, in the first line of the output.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which word allows a variable to change? Type it.
= mut
! From *mutable*.

? `let x = 5; let x = "five";` What is this?
- An error, because the type changes
+ Shadowing: two variables with the same name
- A change of x
! Each `let` creates a new variable. The type may be different.

? `let mut x = 5; x = "five";` What is this?
+ An error, because the type changes
- Shadowing
- Allowed because of `mut`
! `mut` allows another value, not another type.

? Where does a variable end?
- At the next semicolon
+ At the closing bracket of its block
- At the end of the program
! This area is called its scope.

? Which of these is a correct constant?
- `const max = 10;`
- `let const MAX: u32 = 10;`
+ `const MAX: u32 = 10;`
! With a type, and in capitals.

? `let n = "7".parse().unwrap();` does not compile. What is missing?
+ The type of `n`
- The word `mut`
- A second `unwrap`
! `parse` can make many types out of a text.

? You use a variable that has a value only on one of two ways. What does Rust do?
- It takes 0
- It takes what stands in the memory
+ It refuses to compile
! Error E0381. In C, you would read old data.

? What does `+=` do in `cups += 2;`?
+ It adds 2 to `cups`
- It compares `cups` with 2
- It creates a new variable
! Short for `cups = cups + 2`. It needs `mut`.

? Which macro prints the file, the line, the expression and its value? Type the name with the exclamation mark.
~ dbg!
! It writes to the error output and passes the value on.

? How do you name a variable for the number of guests in Rust style? Two words, "guest" and "count".
= guest_count
! `snake_case`.
```

## Common mistakes

- **Writing `mut` everywhere.** Begin without it.
- **An accidental `let` in an inner block,** so that a new variable is filled instead of the old one.
- **Shadowing over long distances.** If the two `let` are 60 lines apart, the reader is confused. Use it for steps that stand close together.
- **Names without a unit:** `timeout = 30`. Seconds? Milliseconds? Write `timeout_secs`.
- **Ignoring warnings.**

## In production

- **Configuration is not a constant.** Addresses, passwords, limits and prices are read from the environment or a file when the program starts, then given on as immutable values. This way, the same binary runs in the test and in the real environment.
- **Secrets never stand in a `const`.** Everybody who has the binary can read them, with the command `strings`.
- **Limits belong to one place,** with a name: `const MAX_BODY_BYTES: usize = 2 * 1024 * 1024;`. At three o'clock in the morning, somebody will search for it.
- **`static` for things that exist once:** counters for metrics, compiled search patterns, the logger. You will meet `LazyLock` and atomics for this.

## The same idea in other languages

| | Rust | Python | Go |
| --- | --- | --- | --- |
| New variable | `let x = 5;` | `x = 5` | `x := 5` |
| May change | Only with `mut` | Always | Always |
| May change its type | No (but shadowing) | Yes | No |
| Constant | `const`, checked | Only a habit: CAPITALS | `const`, checked |
| Without a first value | Does not compile | Error at run time | Gets the zero value (0, `""`) |
| Unused | Warning | Nothing | Error |

In Python, a name is a tag that is tied to a value, and two tags can be on one value. In Rust, a variable **is** the place of the value. This difference is the reason for stage 2 of this course.

## Oral questions

1. *Why are variables in Rust immutable by default?* Strong answer: fewer places to search, the reader knows more, safe to share between threads. ([Is this not annoying?](#is-this-not-annoying))
2. *Shadowing: what is it, and when is it useful?* ([Shadowing](#shadowing-a-new-variable-with-the-old-name))
3. *`const`, `static`, `let`: when do you use which?* ([Constants](#constants))
4. *How does Rust prevent the use of a variable without a value?* Strong answer: the compiler follows all ways through the code. ([First the name, later the value](#first-the-name-later-the-value))
5. *When must you write a type?* Strong answer: constants, function parameters (next page), and where nothing gives a hint, such as `parse`. ([When the compiler cannot find the type](#when-the-compiler-cannot-find-the-type))

## Cheat sheet

| Want | Write |
| --- | --- |
| Name a value | `let cups = 26;` |
| With a type | `let cups: u32 = 26;` |
| Changeable | `let mut cups = 26;` `cups += 1;` |
| New value, new type, old name | `let price: u32 = price.parse().unwrap();` |
| Constant | `const MAX: u32 = 100;` |
| One place for the whole program | `static NAME: &str = "Bruna";` |
| Text to number | `"42".trim().parse::<u32>()` |
| Not used on purpose | `let _x = 5;` |
| Look at a value | `dbg!(x);` |

| Error | Means |
| --- | --- |
| E0384 | You change something without `mut` |
| E0381 | Used, but perhaps without a value |
| E0282, E0284 | Say the type |
| E0425 | Name unknown, or already out of its scope |
| E0308 | Other type expected |

## Primary sources

- [The Rust Programming Language, chapter 3.1: variables and mutability](https://doc.rust-lang.org/book/ch03-01-variables-and-mutability.html)
- [The Rust Reference: variables](https://doc.rust-lang.org/reference/variables.html), [constant items](https://doc.rust-lang.org/reference/items/constant-items.html), [static items](https://doc.rust-lang.org/reference/items/static-items.html)
- [Rust API guidelines: naming](https://rust-lang.github.io/api-guidelines/naming.html)

```next
You decide what may change and what may not, and you know why old drinks appeared on Bruna's display. Two faults are solved.
The report on the last page had three lines that looked almost the same. Soon there will be thirty drinks. Is there a way to write a line once and use it thirty times?
/programming/rust/04-functions/ | Functions and expressions
```
