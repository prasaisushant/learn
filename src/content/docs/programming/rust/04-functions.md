---
title: Functions and expressions
description: Write your own functions, give them values, get values back, and understand why a missing semicolon changes everything.
sidebar:
  label: Functions and expressions
  order: 4
---

*Tested with Rust 1.100.1 (edition 2024). Time: about 75 minutes with the lab.*

```story
Mira wants a tax on the receipt. In the report program, the calculation of a line stands 30 times, once for each drink. You change all of them. It takes an hour.
In the evening, she calls: "The hot chocolate has no tax." You had changed 29.
There are two kinds of programmers: those who have been bitten by copied code, and those who are going to be. Today you learn to say something **once**.
```

```guess
? This function should give back the double: `fn double(n: i32) -> i32 { n * 2; }`. Something is wrong with it. What?
- `return` is missing
+ There is one semicolon too many
- `n` needs a `mut`
! The semicolon throws the result away. Without it, the function is right, even without the word `return`. When you have understood this page, you will find it quite logical.
```

## The basics first

### A machine with an entrance and an exit

A **function** is a small machine with a name. You put something in, it works, and something comes out. You need to know how it works only once: when you build it.

```bash
cargo new functions -q
cd functions
```

```rust
fn main() {
    let price = line_total(3, 350);
    println!("{price}");
    println!("{}", line_total(2, 280));
}

fn line_total(cups: u32, cents: u32) -> u32 {
    cups * cents
}
```

```text
1050
560
```

```boxes
title The first line of a function is its contract
row
seg fn | function | gray | 0.6
seg line_total | its name | blue | 1.4
seg (cups: u32, cents: u32) | what goes in, each with its type | green | 3
seg -> u32 | what comes out | orange | 1.2
```

Two words that people like to mix up: in the definition, `cups` and `cents` are the **parameters**, the names of the entrances. In the call, 3 and 350 are the **arguments**, the values that you put in.

```scene
title What happens when main calls line_total(3, 350)
m person 0,0.5 "main" "wants a price"
f gear 60,0.5 "line_total" "cups, cents"
r letter 100,1.4 "price" "1050"
m -- f
step `main` stops at this place and hands over the two values, in this order. | m>f "3, 350" blue | hi f
step In the function, `cups` is 3 now and `cents` is 350. It calculates. | | hi f
step The result goes back to exactly the place of the call. | f>m "1050" green | hi m
step It is as if `1050` had stood in this line. `price` gets it, and `main` goes on. | m>r "let price =" orange | hi r
```

- The **order** of the arguments decides, not their names.
- The function may stand below `main`. Rust reads the whole file first.
- Name it with a verb or with what it gives: `print_receipt`, `line_total`.

### In functions, types are a duty

Inside of a function, the compiler finds the types itself. In the first line of a function, you **must** write them. This is on purpose. The first line is a contract between two people: the one who writes the function and the one who uses it. A contract should not depend on guessing.

And the compiler enforces it on both sides:

```rust fails
fn main() {
    println!("{}", line_total(3));
}

fn line_total(cups: u32, cents: u32) -> u32 {
    cups * cents
}
```

```text
error[E0061]: this function takes 2 arguments but 1 argument was supplied
 --> src/main.rs:2:20
  |
2 |     println!("{}", line_total(3));
  |                    ^^^^^^^^^^--- argument #2 of type `u32` is missing
  |
note: function defined here
 --> src/main.rs:5:4
  |
5 | fn line_total(cups: u32, cents: u32) -> u32 {
  |    ^^^^^^^^^^            ----------
help: provide the argument
  |
2 |     println!("{}", line_total(3, /* u32 */));
  |                                +++++++++++

For more information about this error, try `rustc --explain E0061`.
error: could not compile `functions` (bin "functions") due to 1 previous error
```

### Functions that only do something

Not every function gives a result. Some print, write or switch something on. Then there is no `->`:

```rust
fn main() {
    greet("Lena");
    greet("Mira");
}

fn greet(name: &str) {
    println!("Good morning, {name}!");
}
```

```text
Good morning, Lena!
Good morning, Mira!
```

(`&str` is the type of a text in quotes, as on the page about values.)

### The semicolon decides

Now the most important line of this page:

> The **last line without a semicolon** is the result of the function.

Put a semicolon there, and see what the compiler says:

```rust fails
fn main() {
    println!("{}", line_total(3, 350));
}

fn line_total(cups: u32, cents: u32) -> u32 {
    cups * cents;
}
```

```text
error[E0308]: mismatched types
 --> src/main.rs:5:41
  |
5 | fn line_total(cups: u32, cents: u32) -> u32 {
  |    ----------                           ^^^ expected `u32`, found `()`
  |    |
  |    implicitly returns `()` as its body has no tail or `return` expression
6 |     cups * cents;
  |                 - help: remove this semicolon to return this value

For more information about this error, try `rustc --explain E0308`.
error: could not compile `functions` (bin "functions") due to 1 previous error
```

"You promised me a `u32`, and I got `()`", nothing. And the help knows what is wrong: *remove this semicolon to return this value*. Why this is so, you learn now, in the mental model. Read on until there, even on your first visit.

## Why this matters

A bank had calculated the interest in two places: in the display for the customer and in the monthly statement. When the rule changed, a programmer changed the one place and did not know of the other. For three months, the customers saw one number on the screen and another on paper. The error was four lines long. The letters of apology were not.

A rule that stands in one place can be wrong. But it can never **contradict itself**.

## Objectives

After this page you can:

- write functions with parameters and a result
- explain the difference between a statement and an expression
- use blocks and `if` as values
- leave a function early with `return`
- give back several values
- cut a long program into functions that each do one thing
- read the errors `E0061`, `E0308` with `()`, and `E0425` with a variable of another function

## Prerequisites

- [Values and types](/programming/rust/02-values-and-types/), [Variables](/programming/rust/03-variables/)

## Mental model

In many languages, a program is a list of orders. In Rust, nearly everything is a **question with an answer**.

- An **expression** gives a value: `5`, `2 + 3`, `line_total(3, 350)`, also a whole block `{ ... }`.
- A **statement** does something and gives no value: `let x = 5;`.

**The semicolon makes a statement out of an expression.** It says: "Calculate this, and then throw the answer away."

```boxes
title The same line, with and without a semicolon
row cups * cents
seg 1050 | an expression: here is the answer | green | 3
row cups * cents;
seg () | a statement: calculated, thrown away, nothing left | red | 3
```

So a function body is simply a block. Its value is the value of the last expression. If the last line ends with a semicolon, there is nothing left, and "nothing" has the type `()`.

```mermaid
flowchart LR
  B["{ let tax = ...;<br/>net + tax }"] -->|"last line without ;"| V["value of the block"]
  V --> F["result of the function"]
  V --> L["or: let total = { ... };"]
```

:::tip[First visit?]
You know functions now. Look at [if as an expression](#if-as-an-expression) and [Early return](#early-return), then do the lab. The part about what happens in memory can wait until stage 2.
:::

## In depth

### Early return

`return` leaves a function at once, with a value:

```rust
fn main() {
    println!("{}", discount(3));
    println!("{}", discount(12));
}

fn discount(cups: u32) -> u32 {
    if cups < 10 {
        return 0;
    }
    let rounds = cups / 10;
    rounds * 100
}
```

```text
0
100
```

At the end of a function, nobody in Rust writes `return`. The last expression is enough. Use `return` for the cases that are decided **early**: "nothing to do here, goodbye". So the special cases stand at the top, and the normal way below them stays free of nesting.

### if as an expression

An `if` with `else` gives a value, too:

```rust
fn main() {
    println!("{} {}", size_name(200), size_name(400));
}

fn size_name(ml: u32) -> &'static str {
    if ml < 300 {
        "small"
    } else {
        "large"
    }
}
```

```text
small large
```

Look: no semicolon after `"small"`, and none after `"large"`. Each of the two blocks has a value. The `if` has the value of the block that runs. The function has the value of the `if`.

(What is `&'static str`? The type of a text that stands in the program itself. If a function **gives back** such a text, Rust wants to know how long it lives. `'static` means "as long as the program runs". The page about lifetimes explains it. Until then, take it as a fixed form.)

Both blocks must have the same type, because the compiler must know in advance what comes out:

```rust fails
fn main() {
    let ml = 200;
    let price = if ml < 300 { 250 } else { "ask Mira" };
    println!("{price}");
}
```

```text
error[E0308]: `if` and `else` have incompatible types
 --> src/main.rs:3:44
  |
3 |     let price = if ml < 300 { 250 } else { "ask Mira" };
  |                               ---          ^^^^^^^^^^ expected integer, found `&str`
  |                               |
  |                               expected because of this

For more information about this error, try `rustc --explain E0308`.
error: could not compile `functions` (bin "functions") due to 1 previous error
```

### Give back several values

A function has only one exit. But a tuple is one value with several parts:

```rust
fn main() {
    let (euros, cents) = split(1387);
    println!("{euros} euros and {cents} cents");
}

fn split(total: u64) -> (u64, u64) {
    (total / 100, total % 100)
}
```

```text
13 euros and 87 cents
```

With two values of the same type, this is comfortable and a bit dangerous: who guarantees that nobody exchanges them? From stage 3 on, you will use your own types with named parts.

### Parameters are new variables

```rust
fn main() {
    let cups = 5;
    add_one(cups);
    println!("main:    {cups}");
}

fn add_one(mut cups: u32) {
    cups += 1;
    println!("add_one: {cups}");
}
```

```text
add_one: 6
main:    5
```

The function got a **copy** of the 5. What it does with it does not concern `main`. The name is the same, but it is another box in another place. Each function has its own scope. That is why it cannot see the variables of the caller:

```rust fails
fn main() {
    let price = 350;
    show();
}

fn show() {
    println!("{price}");
}
```

```text
error[E0425]: cannot find value `price` in this scope
 --> src/main.rs:7:16
  |
7 |     println!("{price}");
  |                ^^^^^ not found in this scope

warning: unused variable: `price`
 --> src/main.rs:2:9
  |
2 |     let price = 350;
  |         ^^^^^ help: if this is intentional, prefix it with an underscore: `_price`
  |
  = note: `#[warn(unused_variables)]` (part of `#[warn(unused)]`) on by default

For more information about this error, try `rustc --explain E0425`.
error: could not compile `functions` (bin "functions") due to 1 previous error; 1 warning emitted
```

At first, this seems impractical. In truth, it is a protection. You can read `show` alone and know everything that it uses. What a function needs, it gets through its parameters.

This copying is only so simple with small values such as numbers. For a large text, copying would be expensive. What Rust does then is the subject of stage 2, and it is the most interesting idea of the whole language.

### What happens in memory

Each call gets a small area for its parameters and variables. This area is called a **stack frame**. The frames lie on each other like trays in a canteen:

```scene
title The stack during a call
a box 50,2 "main" "cups = 5"
b box 50,1 "print_receipt" "cups = 5"
c box 50,0 "line_total" "cups = 5, cents = 350"
step The program starts. There is only the tray of `main`. | | hi a
step `main` calls `print_receipt`: a new tray is put on top. | a>b "call" blue | hi b
step It calls `line_total`: one more tray. Only the top one is being worked on. | b>c "call" blue | hi c
step `line_total` is finished. Its tray is taken away, and its variables are gone with it. | c>b "1750" green | hi b
step And so on, until only `main` is left. | b>a "done" green | hi a
```

This stack has a limit: 8 megabytes on Linux for the main thread. If a function calls itself without an end, it is full:

```rust panics warns
fn main() {
    println!("{}", forever(1));
}

fn forever(n: u64) -> u64 {
    forever(n + 1) + 1
}
```

```text
warning: function cannot return without recursing
 --> src/main.rs:5:1
  |
5 | fn forever(n: u64) -> u64 {
  | ^^^^^^^^^^^^^^^^^^^^^^^^^ cannot return without recursing
6 |     forever(n + 1) + 1
  |     -------------- recursive call site
  |
  = help: a `loop` may express intention better if this is on purpose
  = note: `#[warn(unconditional_recursion)]` on by default


thread 'main' (8831) has overflowed its stack
fatal runtime error: stack overflow, aborting
/bin/bash: line 1:  8831 Aborted                 cargo run -q
```

The compiler even warned you. **Stack overflow** is the name of this fault, and a well-known website has its name from it.

### A function that calls itself

This is called **recursion**. It needs an end:

```rust
fn main() {
    println!("{}", factorial(5));
}

/// 5! = 5 * 4 * 3 * 2 * 1
fn factorial(n: u64) -> u64 {
    if n <= 1 { 1 } else { n * factorial(n - 1) }
}
```

```text
120
```

`factorial(5)` asks `factorial(4)`, which asks `factorial(3)`, down to 1. Then all answers travel back. Recursion fits to things that contain themselves, such as directories in directories. For simple counting, a loop is better: it needs no trays.

### Functions that never come back

```rust norun
fn give_up(reason: &str) -> ! {
    eprintln!("Bruna gives up: {reason}");
    std::process::exit(1);
}
```

The type `!` is called **never**. It says: this function does not return, because it ends the program, panics or runs for ever. `std::process::exit(1)` ends the program with the exit code 1. (0 means "good", everything else "not good". See [the shell](/linux/01-shell/).)

Because "never" fits everywhere, this is allowed: `let n: u32 = if ok { 5 } else { give_up("no water") };`. In the `else` way, nobody ever waits for a value.

### Unfinished functions: todo!

```rust norun
fn order_beans(kilos: u32) -> u32 {
    todo!("call the supplier")
}
```

`todo!()` fits every type. So you can write down the whole structure of a program first, let the compiler check it, and fill in the functions one after the other. If the program runs into a `todo!`, it panics with your text. For ways that must be impossible, there is `unreachable!()`.

### Describe a function

Three slashes make a text that belongs to the function:

```rust norun
/// Price of one line on the receipt, in cents.
///
/// # Panics
///
/// In debug builds if the result does not fit into a `u32`.
fn line_total(cups: u32, cents: u32) -> u32 {
    cups * cents
}
```

(The text is written in Markdown, as in many notes and wikis: `#` makes a heading. `Panics` is the usual heading for "when does this function stop the program?")

Your editor shows this text when the mouse is over a call. `cargo doc --open` makes web pages out of it. Write what somebody must know who **uses** the function without reading it: units, limits, when it fails.

### const fn

A function with `const` in front can already run while the program is being built:

```rust
const fn minutes(hours: u32) -> u32 {
    hours * 60
}

const OPEN: u32 = minutes(7);

fn main() {
    println!("{OPEN} {}", minutes(18));
}
```

```text
420 1080
```

An ordinary `fn` could not be used for a constant: *cannot call non-const function in constants*.

### Does a call cost time?

A little: preparing the tray, jumping there and back, one or two billionths of a second. For small functions, the compiler does not even do this. In the release build, it puts the content of the function directly into the place of the call (**inlining**). So never write long functions "because of the speed". Good names are free.

### How large should a function be?

There is no rule with a number. But there are signs that it should be cut:

- You need the word **"and"** to describe it: "reads the file **and** calculates **and** prints".
- You feel the wish to write a comment such as `// now calculate the tax`. Make a function called `tax`.
- It does not fit on the screen.
- You cannot test the calculation without also printing.

The last one is the most important. Separate **calculating** from **showing**: a function that calculates gets values and gives a value. It prints nothing. Such a function is easy to test, easy to use again, and easy to trust. It is called a **pure** function.

## Worked example

The evening report from the page about [values](/programming/rust/02-values-and-types/#worked-example), now without copied lines, and with the tax for Mira: 19 percent, contained in the price.

**1. Which small machines do we need?** Ask, what could be described in one short sentence:

- the price of a line, from number and price: `line_total`
- the tax that is contained in a price: `tax_inside`
- a line of the report: `print_line`

**2. The structure first.** With `todo!`, you can check it at once:

```rust norun
fn line_total(cups: u64, cents: u64) -> u64 {
    todo!()
}

fn tax_inside(gross: u64) -> u64 {
    todo!()
}
```

**3. The calculation of the tax.** The price contains 119 percent, and 19 of them are the tax. So: `gross * 19 / 119`. An integer division cuts off, but we want to round to the nearest cent. The trick: add half of the divisor before dividing: `(gross * 19 + 59) / 119`.

**4. All together:**

```rust
const TAX_PERCENT: u64 = 19;

fn main() {
    print_line("Espresso", 212, 220);
    print_line("Cappuccino", 148, 350);
    print_line("Hot chocolate", 31, 390);
}

fn print_line(drink: &str, cups: u64, cents: u64) {
    let gross = line_total(cups, cents);
    let tax = tax_inside(gross);
    println!("{drink:<14}{cups:>4}{:>10} (tax {})", money(gross), money(tax));
}

fn line_total(cups: u64, cents: u64) -> u64 {
    cups * cents
}

/// The tax that a gross price already contains, rounded to the nearest cent.
fn tax_inside(gross: u64) -> u64 {
    let whole = 100 + TAX_PERCENT;
    (gross * TAX_PERCENT + whole / 2) / whole
}

/// Cents as a text with two decimals.
fn money(cents: u64) -> String {
    format!("{}.{:02}", cents / 100, cents % 100)
}
```

```text
Espresso       212    466.40 (tax 74.47)
Cappuccino     148    518.00 (tax 82.71)
Hot chocolate   31    120.90 (tax 19.30)
```

(`String` is the type of a text that is created while the program runs. `format!` gives one. The difference between `String` and `&str` is a main subject of stage 2.)

**5. Check:** 466.40 × 19 / 119 = 74.467…, so 74.47. Right.

**What you should remember:** `line_total`, `tax_inside` and `money` print nothing. If the tax changes, you change **one** line. And the hot chocolate cannot be forgotten.

## Demo lab

1. `./04-functions/setup.sh`, then `cd ~/rust-labs/04-functions`.
2. The program works, but everything stands in `main`, four times almost the same. Read `TASK.md`.
3. Before you change anything, save the output: `cargo run -q > before.txt`. This is your safety net.
4. Take out one function: `points`. Run `cargo run -q | diff - before.txt`. No difference? Then the next one. **Small steps, a check after each.** This way of working is called **refactoring**: other structure, same behaviour.
5. Now the new wish in `TASK.md`: from 100 points on, there is a bonus of 10 points. In how many places do you change something?
6. `cargo run -q | diff - expected.txt && echo "Same!"`
7. Provoke the mistake with the semicolon in `points`, and read the message again. You will meet it for the rest of your life with Rust.
8. `./04-functions/teardown.sh`

## Exercises

**Recall**

1. What is the difference between a parameter and an argument?
2. What does the semicolon do to an expression?
3. What does `-> !` mean?

**Apply**

4. Write `fn celsius(fahrenheit: f64) -> f64`. (Take away 32, then times 5, divided by 9.) Test it with 212.
5. Write `fn biggest(a: i32, b: i32, c: i32) -> i32` with `if`, without `max`.
6. Write `fn hms(seconds: u32) -> (u32, u32, u32)` and print 7,384 seconds as `2:03:04`.

**Troubleshoot**

7. `expected u32, found ()`. Which two mistakes are the usual reasons?
8. `this function takes 2 arguments but 3 arguments were supplied`. How do you find out quickly what the function wants?
9. A function should raise the counter by one. In it, the number is right, but outside nothing has changed. Why?

**Design**

10. A function is called `check_and_save_and_print_order` and has 9 parameters. What does this tell you, and how do you cut it?
11. Why should `line_total` not print anything itself?
12. Your colleague gives back `(f64, f64)` for the position of a branch, latitude and longitude. What can go wrong?

<details>
<summary>Solutions</summary>

1. The parameter is the name in the definition, the argument is the value in the call.
2. It throws the value away. The result is `()`.
3. The function never returns.
4. and 5. and 6.

   ```rust
   fn main() {
       println!("{}", celsius(212.0));
       println!("{}", biggest(3, 9, 4));
       let (h, m, s) = hms(7384);
       println!("{h}:{m:02}:{s:02}");
   }

   fn celsius(fahrenheit: f64) -> f64 {
       (fahrenheit - 32.0) * 5.0 / 9.0
   }

   fn biggest(a: i32, b: i32, c: i32) -> i32 {
       if a >= b && a >= c {
           a
       } else if b >= c {
           b
       } else {
           c
       }
   }

   fn hms(seconds: u32) -> (u32, u32, u32) {
       (seconds / 3600, seconds % 3600 / 60, seconds % 60)
   }
   ```

   ```text
   100
   9
   2:03:04
   ```

7. A semicolon after the last line, or a way through the function that ends without a value, for example an `if` without `else`.
8. The message itself shows the first line of the function (`note: function defined here`). Your editor shows it when the mouse is over the name.
9. The parameter is a copy. The function must give the new value back: `count = add_one(count);`.
10. It has at least three jobs. `check_order`, `save_order`, `print_order`, and a type of its own for the order (stage 3), so that the 9 parameters become one.
11. Then it could only be used where printing is wanted. As a pure function, it can be used in the report, on a web page, in a test.
12. Somebody exchanges the two, and the compiler cannot notice it, because both are `f64`. Better a type of its own with the names `latitude` and `longitude`.

</details>

## Break-fix scenario

Time limit: 15 minutes. `./04-functions/break.sh`, then `~/rust-labs/04-functions-broken`.

**The message:** "I have cut the program into functions, as you said. Now I have three errors, and I am sure that eight cups give no discount, but the program takes one off."

<details>
<summary>Solution</summary>

1. `expected u32, found ()` at `total`: a semicolon after the last expression. Remove it.
2. `cannot find value cups in this scope` in `delivery`: the function uses a variable of `main`. It must get it as a parameter: `fn delivery(cups: u32) -> u32`, and in the call `delivery(cups)`.
3. The function `delivery` has an `if` without `else`: `expected u32, found ()`. For 20 cups and more, the delivery is free, so the other way gives 0.
4. Now it builds, but the goods cost 2520 and not 2800. In the call stands `total(cents, cups)`, and the function is `total(cups, cents)`. For the product alone, the order is not important. But from 20 "cups" on there is a discount, and 350 is more than 20. **Two parameters of the same type can be exchanged without the compiler noticing.**

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does this function give back? `fn f() -> i32 { let x = 3; x + 1 }`
- 3
+ 4
- Nothing, `return` is missing
! The last expression without a semicolon is the result.

? Which type has a block whose last line ends with a semicolon?
- `i32`
- `!`
+ `()`
! The value was thrown away. "Nothing" has the type `()`.

? What must stand in the first line of a function?
+ The type of each parameter
- The word `return`
- The word `mut`
! The signature is a contract, so nothing is guessed there.

? Which word leaves a function at once? Type it.
= return
! For early exits. At the end, the last expression is enough.

? `fn f(n: i32) { n + 1 }` does not compile. Why?
+ `-> i32` is missing
- `n` must be `mut`
- The semicolon is missing, and nothing else can help
! The function promises no result, but the last line gives one.

? A function changes its parameter `mut n: u32`. What does the caller see?
- The changed value
+ Nothing. The function has its own copy
- An error
! A number is copied when it is passed.

? Which macro marks an unfinished function and fits every type? Type it with the exclamation mark.
~ todo!
~ todo!()
! It panics if the program gets there.

? A function calls itself without an end. What happens?
- The program runs for ever
- Nothing
+ The stack is full, and the program is stopped
! Each call needs a frame, and the stack has a limit.

? How do you give back two values?
- With two `return`
+ With a tuple
- It is impossible
! `-> (u64, u64)`.

? `let x = if ok { 5 } else { "no" };` What is wrong?
- The semicolon after 5 is missing
+ The two blocks have different types
- `if` cannot give a value
! The compiler must know the type of `x` in advance.
```

## Common mistakes

- **The semicolon on the last line.** `expected ..., found ()`.
- **Printing instead of giving back.** The function shows the right number, but nobody can calculate with it.
- **Using variables of another function.** Pass them.
- **Many parameters of the same type,** exchanged in the call.
- **`return x;` on the last line.** Not wrong, but clippy will remind you: `needless return`.
- **One function for everything, with a `bool` as a switch:** `save(order, true, false)`. Nobody knows what `true` means. Better two functions.

## In production

- **Testing begins here.** Only what is in a function of its own can be tested on its own. In services, people separate the "core" (pure functions with the rules) from the "shell" (network, database, output).
- **Limit recursion on data from outside.** A JSON text with 100,000 opened brackets has already brought down servers, because the reader called itself for each bracket. Good libraries have a limit for the depth.
- **Stack size of threads:** other threads have only 2 megabytes in Rust, not 8. A deep recursion that works in the test in `main` can fall over in a server.
- **The backtrace** of a panic (`RUST_BACKTRACE=1 cargo run`) is the pile of trays at this moment: which function had called which. Good function names make it readable at three o'clock in the morning.

## The same idea in other languages

| | Rust | Python | Go |
| --- | --- | --- | --- |
| Definition | `fn add(a: i32, b: i32) -> i32` | `def add(a, b):` | `func add(a, b int) int` |
| Result | Last expression, or `return` | Only `return`, otherwise `None` | Only `return` |
| Several results | A tuple | A tuple | Several results directly |
| Default values for parameters | No | Yes | No |
| Call with names | No | Yes, `add(a=1, b=2)` | No |
| Forgotten result | Error | `None` comes out, fails later | Error |

See also [Functions](/programming/python/08-functions/) in the Python course.

## Oral questions

1. *Statement and expression: what is the difference, and why is it important in Rust?* ([Mental model](#mental-model))
2. *Why must you write the types of parameters, but not those of variables?* ([In functions, types are a duty](#in-functions-types-are-a-duty))
3. *What happens in memory during a function call?* Strong answer: a frame for parameters and variables, removed at the end; the limit; stack overflow. ([What happens in memory](#what-happens-in-memory))
4. *What is a pure function, and what is it good for?* ([How large should a function be?](#how-large-should-a-function-be))
5. *How do you change the structure of a program without breaking it?* Strong answer: save the output, small steps, compare after each. ([Demo lab](#demo-lab))

## Cheat sheet

| Want | Write |
| --- | --- |
| Function with a result | `fn f(a: u32, b: u32) -> u32 { a + b }` |
| Without a result | `fn show(text: &str) { ... }` |
| Early exit | `if a == 0 { return 0; }` |
| Several values | `-> (u32, u32)` and `let (x, y) = f();` |
| Never returns | `-> !` |
| Not finished yet | `todo!()` |
| Runs while building | `const fn` |
| Description | `/// Text` above the function |
| Choose a value | `let x = if a { 1 } else { 2 };` |

| Error | Means |
| --- | --- |
| E0308 `found ()` | A semicolon too many, or a way without a value |
| E0061 | Wrong number of arguments |
| E0425 | This function does not know the name |

## Primary sources

- [The Rust Programming Language, chapter 3.3: functions](https://doc.rust-lang.org/book/ch03-03-how-functions-work.html)
- [The Rust Reference: statements and expressions](https://doc.rust-lang.org/reference/statements-and-expressions.html)
- [Standard library: `todo!`](https://doc.rust-lang.org/std/macro.todo.html), [the never type](https://doc.rust-lang.org/std/primitive.never.html)

```next
You can say something once and use it as often as you like, and you know the secret of the last semicolon.
But `print_line` still stands there three times, once per drink. And Bruna must ask again and again: is there still water? The program must learn to decide and to repeat.
/programming/rust/05-decisions-and-loops/ | Decisions and loops
```
