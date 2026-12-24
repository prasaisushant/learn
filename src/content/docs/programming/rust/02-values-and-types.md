---
title: Values and types
description: Whole numbers, decimal numbers, bool, char, tuples and arrays, how they are printed, and what happens when a number is too large.
sidebar:
  label: Values and types
  order: 2
---

*Tested with Rust 1.100.1 (edition 2024). Time: about 90 minutes with the lab.*

```story
Mira shows you her notebook. For twelve years, she has written down each evening what Bruna's cup counter says. On quiet days, it is right. On busy days, she writes a second number next to it, with a sigh: "26 (+256)".
"You add 256?" you ask. "If it was a good day, yes. If it was a **very** good day, I add it twice. You get a feeling for it."
Always 256. Never 250, never 300. A fault that is so exact is not a fault of a person. It is a fault of a **box that is too small**.
```

```guess
? Bruna's memory stores the counter in one byte. That is eight switches, each on or off. How many different values can one byte have?
- 8
- 100
+ 256
! Each switch doubles the possibilities: 2 × 2 × 2 × 2 × 2 × 2 × 2 × 2 = 256. So the values go from 0 to 255. What comes after 255? All switches are on. There is no next value.
```

## The basics first

### Every value has a type

A **value** is a piece of data: the number 26, the text `"Espresso"`, the answer "yes". A **type** says what kind of thing it is. From the type, the compiler knows two things: **how much memory** the value needs and **what you may do** with it. You can multiply numbers. You cannot multiply "Espresso" by "yes".

Start a project for this page:

```bash
cargo new values -q
cd values
```

(From now on, the page shows the content of `src/main.rs` and then what `cargo run -q` prints.)

```rust
fn main() {
    let cups = 26;
    let price = 3.5;
    let open = true;
    let size = 'L';
    let drink = "Espresso";
    println!("{cups} cups, {price}, open: {open}, size {size}, {drink}");
}
```

```text
26 cups, 3.5, open: true, size L, Espresso
```

1. `let cups = 26;` means: "let the name `cups` stand for the value 26". The next page is all about `let`.
2. In the text of `println!`, a name in curly brackets is replaced by its value.

Five values, five types:

```cards
list | `26` is an `i32` | A whole number, an **integer**. No decimal point.
chart | `3.5` is an `f64` | A number with a decimal point, a **floating-point** number.
yes | `true` is a `bool` | Only two values exist: `true` and `false`.
letter | `'L'` is a `char` | One single character, in **single** quotes.
book | `"Espresso"` is a `&str` | A text, in **double** quotes. The `&` in the name is explained in stage 2.
```

You did not write any type. The compiler looked at the values and concluded it. This is called **type inference**. If you want, you can write the type yourself, after a colon: `let cups: i32 = 26;`.

### Whole numbers come in sizes

Here Rust is different from many languages. It asks: **how large can your number become?** For each size, there is a type:

```boxes
title The letter says whether minus is allowed. The number says how many bits
row
seg u | **u**nsigned: 0 and more | blue
seg i | s**i**gned: also negative | purple
row
seg 8 | 1 byte | green | 0.7
seg 16 | 2 bytes | green | 0.9
seg 32 | 4 bytes | green | 1.2
seg 64 | 8 bytes | green | 1.6
seg 128 | 16 bytes | green | 2.2
```

A **bit** is one switch, 0 or 1. Eight bits are a **byte**. So a `u8` is a number without minus in 8 bits.

| Type | Smallest | Largest | For example |
| --- | --- | --- | --- |
| `u8` | 0 | 255 | One byte of a file, a percentage |
| `i8` | -128 | 127 | A temperature outside |
| `u16` | 0 | 65,535 | A network port |
| `i32` | about -2.1 billion | about 2.1 billion | The standard, if you say nothing |
| `u32` | 0 | about 4.3 billion | An IPv4 address |
| `i64` | about -9.2 × 10¹⁸ | about 9.2 × 10¹⁸ | Money in cents, points in time |
| `u64` | 0 | about 1.8 × 10¹⁹ | Bytes on a disk |
| `usize` | 0 | depends on the computer | Positions in lists and lengths |

`usize` is as wide as an address in memory: 64 bits on a normal computer, 32 on a small one. You need it as soon as you count or number things in memory.

### The riddle of Bruna

R., the author, had very little memory and used one byte for the cups. In Rust, this is a `u8`. What happens at 255 + 1?

```rust panics
fn main() {
    let mut cups: u8 = 255;
    println!("before: {cups}");
    cups += 1;
    println!("after: {cups}");
}
```

```text
before: 255

thread 'main' (5947) panicked at src/main.rs:4:5:
attempt to add with overflow
note: run with `RUST_BACKTRACE=1` environment variable to display a backtrace
```

In the first line, `main` is the name of the *thread*, the line of work that runs your program, and the number behind it is its number in Linux. The most important part is the place, line 4, and the sentence below it. You may skip the last line about `RUST_BACKTRACE` for now, it's for large programs.

(`mut` allows us to change the value, and `cups += 1` means "make it one larger". Both are on the next page.)

The program **stops**. In Rust, this is called a **panic**: "Something happened that must never happen. I would rather stop than go on with nonsense." The message gives the place (`src/main.rs:4:5`) and the reason: *attempt to add with overflow*. **Overflow** means that the result does not fit into the box.

The old program in C did not stop. It threw away what did not fit:

```boxes
title 255 + 1 in one byte. The leading 1 has no place and falls off
row 255
seg (no place) | | gray | 1.4
seg 1111 1111 | all switches on | green | 3
row + 1
seg 1 | falls off | red | 1.4
seg 0000 0000 | what is left: 0 | orange | 3
```

It is the mileage counter of an old car: after 99999 comes 00000. So Mira was right all the time: add 256. The first of Bruna's three faults is solved.

:::caution[In the release build, it is different]
The check costs a little time. So in a **release build** it is switched off, and the number goes round to 0, exactly as with Bruna. Do not rely on the panic. [Below](#when-a-number-does-not-fit), you decide yourself what should happen.
:::

:::tip[First visit?]
Remember: integers have a size, `i32` is the standard, text stands in double quotes and one character in single quotes, and a number that is too large is a mistake that you must think about. Try the examples up to [Arrays](#arrays-many-of-one-kind). The rest can wait.
:::

## Why this matters

On 4 June 1996, the first Ariane 5 rocket flew for 37 seconds. Then it turned away from its path and destroyed itself, with four satellites on board. The reason: a program put a 64-bit number for the horizontal speed into a box of 16 bits. In the older, slower Ariane 4, the number had always fitted.

It is not only rockets. When the largest ID in a database table reaches 2,147,483,647, the end of a signed 32-bit number, a shop cannot save any more orders. This happens to real companies every year, and always on their best day, because only a **successful** system reaches the limit.

Many languages hide the size of a number. Rust makes you choose. It costs you one thought now, and saves the phone call later.

## Objectives

After this page you can:

- name the basic types and choose the right integer type for a job
- explain overflow, and decide with `checked_`, `saturating_` and `wrapping_` what should happen
- say why money is never stored in a floating-point number
- convert between number types, and say what `as` silently destroys
- group values in tuples and arrays, and read single elements
- print values in columns, with a fixed number of decimals, in binary and hexadecimal form

## Prerequisites

- [The first program and Cargo](/programming/rust/01-first-program/)
- Helpful, but not necessary: [Bits, bytes and number systems](/networking/00-2-bits-and-numbers/)

## Mental model

```mermaid
flowchart TB
  V[Value] --> S["Scalar:<br/>one single thing"]
  V --> C["Compound:<br/>several things together"]
  S --> I["Integer<br/>i32, u8, usize ..."]
  S --> F["Floating point<br/>f64, f32"]
  S --> B["bool"]
  S --> H["char"]
  C --> T["Tuple<br/>different types, fixed number"]
  C --> A["Array<br/>one type, fixed number"]
```

A type is a **box with a fixed size and a label**. The label says what is allowed inside. The size never changes while the program runs. Because the compiler knows every size in advance, it can lay the boxes next to each other without a gap and without looking anything up later. This is a large part of the speed of Rust.

## In depth

### Calculating

```rust
fn main() {
    println!("{}", 7 + 2);
    println!("{}", 7 - 2);
    println!("{}", 7 * 2);
    println!("{}", 7 / 2);
    println!("{}", 7 % 2);
    println!("{}", -7 / 2);
    println!("{}", -7 % 2);
    println!("{}", 7.0 / 2.0);
    println!("{}", 2 + 3 * 4);
    println!("{}", (2 + 3) * 4);
}
```

```text
9
5
14
3
1
-3
-1
3.5
14
20
```

An empty `{}` takes the next value after the comma. This is the form for calculations. In the brackets themselves, only a name may stand.

Three things to look at:

1. **`7 / 2` is 3.** Dividing two integers gives an integer. The rest is cut off, towards zero. That is why -7 / 2 is -3 and not -4.
2. **`%` gives the rest** of the division, the *remainder*. 7 = 3 × 2 + **1**. If the left number is negative, so is the rest. For a rest that is never negative, use `(-7_i32).rem_euclid(2)`, which gives 1.
3. `*` and `/` come before `+` and `-`, as at school. Brackets change it.

Rust never mixes types quietly:

```rust fails
fn main() {
    let cups = 3;
    let price = 3.5;
    println!("{}", cups * price);
}
```

```text
error[E0277]: cannot multiply `{integer}` by `{float}`
 --> src/main.rs:4:25
  |
4 |     println!("{}", cups * price);
  |                         ^ no implementation for `{integer} * {float}`
  |
  = help: the trait `Mul<{float}>` is not implemented for `{integer}`
  = help: the following other types implement trait `Mul<Rhs>`:
            `&f128` implements `Mul<f128>`
            `&f128` implements `Mul`
            `&f16` implements `Mul<f16>`
            `&f16` implements `Mul`
            `&f32` implements `Mul<f32>`
            `&f32` implements `Mul`
            `&f64` implements `Mul<f64>`
            `&f64` implements `Mul`
          and 57 others

For more information about this error, try `rustc --explain E0277`.
error: could not compile `values` (bin "values") due to 1 previous error
```

Such a message looks worse than it is. Read the first line and the place with the `^`, and skip the rest. (The long list says what **can** be multiplied. A *trait* is an ability of a type, and gets its own page in stage 3.)

"Cannot multiply an integer by a float." Other languages would convert here without a word. Rust wants to hear from you what you mean. How you say it comes [below](#from-one-type-to-another).

### Writing numbers

```rust
fn main() {
    let distance = 384_400_000;
    let mask = 0xff;
    let rights = 0o755;
    let flags = 0b1010_0001;
    let letter = b'A';
    let small = 26u8;
    let speed = 3e8;
    println!("{distance} {mask} {rights} {flags} {letter} {small} {speed}");
    println!("{} {}", u8::MAX, i32::MIN); // the largest and the smallest value of a type
}
```

```text
384400000 255 493 161 65 26 300000000
255 -2147483648
```

| Form | Meaning |
| --- | --- |
| `384_400_000` | The `_` is only for your eyes. The compiler ignores it |
| `0xff` | Hexadecimal, base 16. The digits are 0 to 9, then a to f for 10 to 15. `ff` = 15 × 16 + 15 = 255 |
| `0o755` | Octal, base 8, as in file permissions |
| `0b1010_0001` | Binary, base 2 |
| `b'A'` | The number of this letter as a `u8`. A has 65 |
| `26u8` | The type stands directly at the number |
| `3e8` | 3 × 10⁸, always a floating-point number |

### When a number does not fit

You have four ways to say what you want. All of them do the same in debug and in release builds:

```rust
fn main() {
    let cups: u8 = 250;
    println!("{:?}", cups.checked_add(10));
    println!("{:?}", cups.checked_add(5));
    println!("{}", cups.saturating_add(10));
    println!("{}", cups.wrapping_add(10));
    println!("{:?}", cups.overflowing_add(10));
}
```

```text
None
Some(255)
255
4
(4, true)
```

(`{:?}` prints a value in the form for programmers. Some values, such as `None` and `Some(255)`, have only this form.)

The form with the dot is new, and from now on you'll see it everywhere:

```boxes
title A method: something that a value can do
row read it from left to right
seg cups | the value | blue | 2
seg . | "do this:" | gray | 1
seg checked_add | the name of the ability | green | 4
seg (10) | what else it needs | orange | 2
```

A **method** is a function that belongs to a type. `cups.checked_add(10)` says: "cups, add 10, but carefully."

| Method | On overflow | Use it for |
| --- | --- | --- |
| `checked_add` | Gives `None`, "nothing". Otherwise `Some(result)` | Money, sizes, everything from outside. You must look at the answer |
| `saturating_add` | Stays at the largest value | Display, volume, counters where "at least so many" is enough |
| `wrapping_add` | Goes round | Checksums, random numbers. Here it is wanted |
| `overflowing_add` | Goes round and says whether it happened | Rare, for calculating with very large numbers |

The same exists for `_sub`, `_mul`, `_div` and more. `Some` and `None` belong to the type `Option`. It is so important that it gets its own page. For now: a box with a result, or an empty box.

The best solution is often simpler: **a larger type.** With a `u64`, Bruna could serve a billion cups per second for 584 years.

If you want the check in the release build, too, write this into `Cargo.toml`. For programs where a wrong number is worse than a stop, this is a good idea:

```toml
[profile.release]
overflow-checks = true
```

:::note[Minus with unsigned numbers]
The most frequent overflow in real programs is not at the top but at the bottom: `let left: usize = stock - sold;`, and one day, `sold` is larger. (With two fixed numbers, such as `3 - 5`, the compiler notices already while building.) There is no negative `usize`. So before a subtraction, ask yourself which number can be larger, or take `saturating_sub` or `checked_sub`.
:::

### Numbers with a decimal point

`f64` has 64 bits and about 15 to 17 reliable digits. `f32` has half of it, about 7. If you say nothing, you get `f64`, and this is nearly always right.

Floating-point numbers can be very large and very small, but they are **rounded**:

```rust
fn main() {
    println!("{}", 0.1 + 0.2);
    println!("{}", 0.1 + 0.2 == 0.3);
    println!("{}", 0.1_f32 + 0.2_f32);
    println!("{}", 1.0 / 3.0);
    println!("{}", 1.0 / 0.0);
    println!("{}", (0.0_f64 / 0.0).is_nan());
}
```

```text
0.30000000000000004
false
0.3
0.3333333333333333
inf
true
```

(`==` asks "are these equal?" and gives a `bool`.)

Why? In the decimal system, one third cannot be written down completely: 0.3333… and so on. In the binary system, the same is true for **one tenth**. So the computer stores the nearest possible number, and the tiny error becomes visible in the sum. This is not a fault of Rust. Python, Java and JavaScript give the same result, because all use the same standard (IEEE 754). And the clean `0.3` of the `f32` line is only luck: there, the two errors happen to cancel each other.

Two consequences:

1. **Never compare floats with `==`.** Ask whether they are near enough: `(a - b).abs() < 0.000_001`. (`abs` takes the minus away.)
2. **Never keep money in floats.** Count in the smallest unit, whole **cents**, in an `i64`:

```rust
fn main() {
    let price_cents: i64 = 350;
    let cups: i64 = 3;
    let total = price_cents * cups;
    println!("{}.{:02}", total / 100, total % 100);
}
```

```text
10.50
```

`total / 100` gives the whole euros and `total % 100` the rest. `{:02}` means "two places, filled with zero", so that 5 cents appear as `05`.

A division by zero gives `inf` (infinite) for floats, and `NaN` (*not a number*) for 0/0. For integers, it is a panic.

Useful methods of floats: `x.round()`, `x.floor()` (down), `x.ceil()` (up), `x.sqrt()` (square root), `x.powi(2)` (to the power of 2), `x.min(y)`, `x.max(y)`.

### From one type to another

There are three ways, from safe to dangerous:

```rust
fn main() {
    let cups: u8 = 26;

    // 1. from: always possible, nothing can be lost
    let a = i64::from(cups);
    let b = f64::from(cups);

    // 2. try_from: may fail, and says so
    let c = u8::try_from(200_i32);
    let d = u8::try_from(300_i32);

    // 3. as: always gives something
    let e = 300_i32 as u8;
    let f = -1_i32 as u32;
    let g = 3.99_f64 as i32;
    let h = 1e20 as i32;

    println!("{a} {b}");
    println!("{c:?} {d:?}");
    println!("{e} {f} {g} {h}");
}
```

```text
26 26
Ok(200) Err(TryFromIntError(PosOverflow))
44 4294967295 3 2147483647
```

- `i64::from(cups)`: every `u8` fits into an `i64`. If something could be lost, this line would not even compile. `::` means "the function `from` that belongs to `i64`".
- `u8::try_from(...)` looks first: `Ok(200)`, or an `Err` with the reason. The page about errors shows how to go on with it.
- `as` never complains. 300 becomes 44 (300 − 256). -1 becomes the largest `u32`. 3.99 loses its decimals. A float that is too large becomes the largest value of the target type.

```boxes
title 300 goes into a u8, which holds 0 to 255
row u8::try_from(300)
seg 300 | does not fit: you get an Err, and decide | orange | 3
row 300 as u8
seg 256 | cut off, without a word | red | 2
seg 44 | arrives | blue | 1
row i64::from(26_u8)
seg 26 | always fits | green | 3
```

`as` is the box cutter of Rust: useful, and people have cut themselves. And the Ariane rocket? Its program did notice that the number was too large. But nobody had written what should happen then, so the computer stopped. That is the second half of the lesson: `try_from` tells you, and **you** must have a plan for the answer. **Use `from` if it is possible, `try_from` if the value comes from outside, and `as` only if you know the range,** or when you want the cutting.

Now the price of three cups works: `f64::from(cups) * price`.

### Yes or no: bool

```rust
fn main() {
    let water = 80;
    let beans = 0;
    let has_water = water > 10;
    let has_beans = beans > 0;
    println!("{has_water} {has_beans}");
    println!("{}", has_water && has_beans);
    println!("{}", has_water || has_beans);
    println!("{}", !has_beans);
}
```

```text
true false
false
true
true
```

Comparisons give a `bool`: `==` equal, `!=` not equal, `<`, `>`, `<=`, `>=`. You connect them with `&&` (**and**: both), `||` (**or**: at least one) and `!` (**not**).

`&&` and `||` are lazy: if the first part already decides, the second is not calculated at all. In Rust, a number is never a `bool`. There is no "0 means false".

### One character: char

A `char` is one character of **Unicode**, the list of all characters in the world. It always needs 4 bytes:

```rust
fn main() {
    let a = 'é';
    let b = '☕';
    let c = '\n';
    println!("{a} {b} {}", b.len_utf8());
    println!("{} {}", 'e' as u32, b as u32);
    println!("{} {} {}", 'a'.is_alphabetic(), '7'.is_ascii_digit(), 'ß'.is_uppercase());
    println!("{:?}", c);
}
```

```text
é ☕ 3
101 9749
true true false
'\n'
```

- Every character has a number. `e` is 101, the cup is 9749.
- `b.len_utf8()` says that the cup needs 3 bytes inside of a text. There, characters are stored in a more economical way (UTF-8). [Strings](#text-for-now) come in stage 2.
- `'\n'` is **one** character: the line break. Others are `'\t'` (tab), `'\\'` (backslash) and `'\''`.

### Text, for now

For the first pages, you need only this:

```rust
fn main() {
    let drink = "Espresso";
    println!("{} has {} bytes", drink, drink.len());
    println!("{}", drink.to_uppercase());
    println!("one\ttwo\nthree");
    println!(r"C:\new\table");
}
```

```text
Espresso has 8 bytes
ESPRESSO
one	two
three
C:\new\table
```

`r"..."` is a **raw** text: backslashes have no meaning in it.

### Tuples: a few different things together

```rust
fn main() {
    let order = ("Espresso", 2, true);
    println!("{} x {}", order.1, order.0);

    let (drink, count, to_go) = order;
    println!("{drink}, {count}, to go: {to_go}");
    println!("{order:?}");
}
```

```text
2 x Espresso
Espresso, 2, to go: true
("Espresso", 2, true)
```

A **tuple** stands in round brackets. The values may have different types. The number of values is fixed.

- `order.0` is the first value. **Counting begins with 0**, as nearly everywhere in programming.
- `let (drink, count, to_go) = order;` opens the tuple and gives each part its own name. This is called **destructuring**.
- Its type is `(&str, i32, bool)`.

The empty tuple `()` is called **unit**. It means "nothing interesting". You will meet it in error messages: `expected i32, found ()` usually means "here should be a value, but there is none".

### Arrays: many of one kind

```rust
fn main() {
    let week: [u32; 7] = [310, 295, 402, 388, 510, 620, 180];
    println!("Monday: {}", week[0]);
    println!("Sunday: {}", week[6]);
    println!("Days: {}", week.len());
    println!("{week:?}");

    let empty = [0; 5];
    println!("{empty:?}");
}
```

```text
Monday: 310
Sunday: 180
Days: 7
[310, 295, 402, 388, 510, 620, 180]
[0, 0, 0, 0, 0]
```

An **array** stands in square brackets. All values have the **same type**, and the number is part of the type: `[u32; 7]` reads "seven times `u32`". `[0; 5]` means "five times the value 0".

```boxes
title The positions of an array begin with 0, and the last one is the length minus 1
row
seg 310 | [0] | blue
seg 295 | [1] | blue
seg 402 | [2] | blue
seg 388 | [3] | blue
seg 510 | [4] | blue
seg 620 | [5] | blue
seg 180 | [6] | blue
```

What if you ask for position 7?

```rust fails
fn main() {
    let week = [310, 295, 402, 388, 510, 620, 180];
    println!("{}", week[7]);
}
```

```text
error: this operation will panic at runtime
 --> src/main.rs:3:20
  |
3 |     println!("{}", week[7]);
  |                    ^^^^^^^ index out of bounds: the length is 7 but the index is 7
  |
  = note: `#[deny(unconditional_panic)]` on by default

error: could not compile `values` (bin "values") due to 1 previous error
```

Here, the compiler can see it while it builds the program. (`cargo check` alone does not find this one, because the check happens in a late step.) If the position is only known while the program runs, you get a panic instead:

```rust panics
fn main() {
    let week = [310, 295, 402, 388, 510, 620, 180];
    let day = "eightday".len() - 1;
    println!("{}", week[day]);
}
```

```text

thread 'main' (6326) panicked at src/main.rs:4:20:
index out of bounds: the len is 7 but the index is 7
note: run with `RUST_BACKTRACE=1` environment variable to display a backtrace
```

In C, this program would simply read what lies **behind** the array in the memory, some foreign data, and go on. This is exactly the mistake of Heartbleed from the last page. Rust checks each access.

If you are not sure whether a position exists, use `week.get(7)`. It gives `None` instead of a panic.

An array cannot grow. For lists that grow, there is `Vec`, which you will meet soon.

### How much memory?

```rust
use std::mem::size_of;

fn main() {
    println!("u8:         {}", size_of::<u8>());
    println!("i32:        {}", size_of::<i32>());
    println!("f64:        {}", size_of::<f64>());
    println!("bool:       {}", size_of::<bool>());
    println!("char:       {}", size_of::<char>());
    println!("usize:      {}", size_of::<usize>());
    println!("[u32; 7]:   {}", size_of::<[u32; 7]>());
    println!("(u8, u32):  {}", size_of::<(u8, u32)>());
}
```

```text
u8:         1
i32:        4
f64:        8
bool:       1
char:       4
usize:      8
[u32; 7]:   28
(u8, u32):  8
```

`use std::mem::size_of;` brings a function from the **standard library** (`std`), the collection that comes with Rust. The type stands between `::<` and `>`.

Seven times 4 bytes are 28: an array has no extra weight. But `(u8, u32)` needs 8 bytes instead of 5. The chip reads a `u32` fastest at an address that can be divided by 4, so three empty bytes are filled in (*padding*). On a small device with a million entries, you will think of it.

### Print nicely

Behind a colon in the brackets, you say how a value should look:

```rust
fn main() {
    let drink = "Latte";
    let price = 4.2;
    let cups = 26;
    println!("[{drink:<10}] [{drink:>10}] [{drink:^10}]");
    println!("[{price:.2}] [{price:8.2}]");
    println!("[{cups:5}] [{cups:05}] [{cups:+}]");
    println!("{cups:b} {cups:08b} {cups:x} {cups:#x} {cups:o}");
    println!("[{drink:.^15}]");
    println!("{{ and }}");
}
```

```text
[Latte     ] [     Latte] [  Latte   ]
[4.20] [    4.20]
[   26] [00026] [+26]
11010 00011010 1a 0x1a 32
[.....Latte.....]
{ and }
```

| Form | Meaning |
| --- | --- |
| `:<10` `:>10` `:^10` | 10 places wide: left, right, middle |
| `:.2` | Two decimals. The number is rounded |
| `:8.2` | Together 8 places, two of them decimals |
| `:05` | Five places, filled with zeros |
| `:+` | Always show the sign |
| `:b` `:x` `:o` | Binary, hexadecimal, octal. With `#`, the prefix comes with it |
| `:.^15` | A sign to fill, then the direction, then the width |
| `:?` | The form for programmers |
| `{{` | A real curly bracket |

`format!` works in the same way, but gives you the text instead of printing it: `let line = format!("{cups:05}");`. `eprintln!` prints to the error output.

## Worked example

Bruna's evening report. Three drinks, their number and price. The sum must be right to the cent, and the columns must be straight.

**1. Which types?** The number of cups: `u32`, enough for four billion. The money: cents as `u32`? A day never has more than 40 million. But the sum of a year for all branches might. `u64` costs nothing. We take it for both, then we need no conversion.

**2. Write it:**

```rust
fn main() {
    let cups: [u64; 3] = [212, 148, 96];
    let cents: [u64; 3] = [220, 350, 420];

    let espresso = cups[0] * cents[0];
    let cappuccino = cups[1] * cents[1];
    let latte = cups[2] * cents[2];
    let total = espresso + cappuccino + latte;

    println!("{:<12}{:>5}{:>8}.{:02}", "Espresso", cups[0], espresso / 100, espresso % 100);
    println!("{:<12}{:>5}{:>8}.{:02}", "Cappuccino", cups[1], cappuccino / 100, cappuccino % 100);
    println!("{:<12}{:>5}{:>8}.{:02}", "Latte", cups[2], latte / 100, latte % 100);
    println!("{:-<28}", "");
    println!("{:<12}{:>5}{:>8}.{:02}", "Total", cups[0] + cups[1] + cups[2], total / 100, total % 100);
}
```

```text
Espresso      212     466.40
Cappuccino    148     518.00
Latte          96     403.20
----------------------------
Total         456    1387.60
```

**3. Check one line by hand:** 212 × 2.20 = 466.40. Right. `{:-<28}` with an empty text is a trick: nothing, filled up with 28 minus signs.

**4. What would have happened with `u16` for the cents?** The largest `u16` is 65,535, so 655.35 euros. The total of 1387.60 does not fit. On a **quiet** day, the program would have been right. This is the kind of mistake that no test on a Monday morning finds.

**What you should remember:** choose the type for your best day, not for an average one. And note how three lines look almost the same. Repeating them hurts already. Functions and loops will take care of it.

## Demo lab

1. In the labs directory: `./02-values-and-types/setup.sh`, then `cd ~/rust-labs/02-values-and-types`.
2. Read `TASK.md`. Bruna measures the water in the tank as a number from 0 to 1023, and you must show it in millilitres and percent.
3. Start the program as it is: `cargo run -q`. It panics. Read the message: which line, which reason?
4. Repair the types. Do not use `as`. Use `u32::from(...)`.
   (`use std::hint::black_box;` at the top and `black_box(612)` are there to hide the number from the compiler. Otherwise it would calculate in advance and refuse to build. Try it: remove `black_box`, and read the message.)
5. Compare: `cargo run -q | diff - expected.txt && echo "Same!"`
6. Build it with `--release` **before** and after your repair. Before: no panic, but a wrong number. Write the wrong number of millilitres down and explain it. (Calculate 612 × 4500, and take away 65,536 as often as possible. Then divide by 1023.)
7. Clean up with `./02-values-and-types/teardown.sh`.

## Exercises

**Recall**

1. What is the largest value of a `u8`, and why exactly this?
2. What is the difference between `'A'`, `"A"` and `b'A'`?
3. Which three ways are there to convert numbers, and which one can lose something silently?

**Apply**

4. A video has 7,384 seconds. Print it as `2:03:04` (hours, minutes, seconds, the last two with two digits).
5. Print the number 201 in decimal, hexadecimal and binary form, in one line.
6. Put the name, the number of seats and "has a terrace" of a branch into a tuple. Print them with names after destructuring.

**Troubleshoot**

7. A program prints an average of 3 for the values 3 and 4. The line is `let average = (3 + 4) / 2;`. What is the reason, and what is the repair?
8. `let left: usize = stock - sold;` panics on some days with *attempt to subtract with overflow*. On which days, and what are two repairs?
9. In the release build, a temperature of 200 degrees is shown as -56. Which type and which conversion do you suspect?

**Design**

10. Which type do you choose for: a port number, the size of a file, the balance of an account, a year, a percentage with decimals, a phone number?
11. A counter for requests runs in a service that is never restarted. `u32` or `u64`? Calculate with 10,000 requests per second.
12. When would you want `saturating_sub` for the beans in the tank, and when would it hide a serious mistake?

<details>
<summary>Solutions</summary>

1. 255. Eight bits have 256 combinations, and the first is 0.
2. A `char` (4 bytes), a text (`&str`), the number 65 as a `u8`.
3. `from`, `try_from`, `as`. Only `as` loses silently.
4. ```rust
   fn main() {
       let t = 7384;
       println!("{}:{:02}:{:02}", t / 3600, t % 3600 / 60, t % 60);
   }
   ```

   ```text
   2:03:04
   ```

5. `println!("{0} {0:x} {0:b}", 201);` or three times the name of a variable. (A number in the brackets means "the value at this position".)
6. For example `let branch = ("harbour", 42, true); let (name, seats, terrace) = branch;`
7. Division of integers: 7 / 2 = 3. Repair: `(3.0 + 4.0) / 2.0`.
8. On days when more was sold than was in stock (a delivery that was not entered). `stock.saturating_sub(sold)` gives 0. `stock.checked_sub(sold)` lets you notice the problem.
9. A conversion with `as` to `i8`: 200 − 256 = -56.
10. `u16`; `u64`; `i64` in cents (it can be negative); `i32` or `u16`; `f64`; **a text**. A phone number is not a number: nobody adds phone numbers, and a leading 0 or + would be lost.
11. `u64`. A `u32` is full after 4,294,967,295 / 10,000 = 429,497 seconds, about five days.
12. For the display, 0 is fine. If the stock is used for ordering, "less than nothing" means that the data is wrong, and somebody must know it.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `./02-values-and-types/break.sh` and go to `~/rust-labs/02-values-and-types-broken`.

**The message:** "The monthly report of the four branches shows nonsense. In the test last January, everything was fine." The program must give what `expected.txt` says, and it must not use `as`.

<details>
<summary>Solution</summary>

1. `cargo run -q`: a panic, *attempt to multiply with overflow*, in the line that calculates the sales of the station. In January, there were few guests, and the number was small enough.
2. The cups are stored as `u16`, and so the product is a `u16`, too. 7,400 × 350 = 2,590,000 does not fit into 65,535. Change the type of `cups` **and** of `cents` to `u64`. (Both, because Rust multiplies only equal types.)
3. The next difference: the average is `6525` and not `6525.25`. An integer was divided by an integer. `total` is the sum of the cups, a `u64`, and there is no `f64::from` for it, because an `f64` has only 53 bits for exact digits. The solution without `as`: calculate in hundredths and print them like cents: `let hundredths = total * 100 / 4;`, then `{}.{:02}`.
4. `cargo run -q | diff - expected.txt` is silent.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which type does the compiler choose for `let n = 5;` if nothing else is known? Type it.
= i32
! The standard for integers. For decimals, it is `f64`.

? What is `9 / 4` in Rust?
+ 2
- 2.25
- 3
! Integer division cuts off the rest.

? What does `255_u8.checked_add(1)` give? Type it.
= None
! The result does not fit. `Some(...)` would be a result.

? What happens with `255_u8 + 1` in a normal release build, if the numbers are only known at run time?
- The program panics
+ The result is 0
- The result is 256
! The check is only active in debug builds, unless you switch it on in `Cargo.toml`.

? How do you store 19.99 euros?
- As an `f64` with 19.99
+ As the integer 1999, in cents
- As an `f32`, because it is smaller
! Floats round. Cents are exact.

? What is `300_i32 as u8`? Type the number.
= 44
! 300 - 256. `as` cuts off what does not fit.

? An array has the type `[i32; 10]`. Which is the last valid position?
= 9
! Counting begins with 0.

? Which type do lengths and positions in memory have?
~ usize
! As wide as an address of the computer.

? What does `{:>8.2}` do?
+ 8 places wide, to the right, two decimals
- 8 decimals, rounded to 2
- Prints the value 8 times
! Direction, width, then the decimals after the point.

? Which of these is one single character?
- `"x"`
+ `'x'`
- `x`
! Double quotes make a text, even if it has only one letter. Without quotes, it is a name.
```

## Common mistakes

- **Integer division by accident.** `1 / 3` is 0.
- **`as` everywhere, because then the compiler is quiet.** It is quiet, and your data is wrong.
- **Floats for money, and `==` between floats.**
- **Unsigned numbers, "because it can never be negative", and then a subtraction.** For differences, a signed type is often better.
- **Testing only with small values.** Test with 0, with the largest value and with one more.
- **`"A"` and `'A'` mixed up.** The message is `expected char, found &str`.

## In production

- **Metrics** such as those of Prometheus store everything as `f64`. Integers above 2⁵³ (about 9 × 10¹⁵) are no longer exact there. For byte counters, that is far away. For nanoseconds since 1970, it is not.
- **JSON** has the same limit in many languages, first of all in JavaScript. Therefore, large IDs are sent as **texts**.
- **IDs in databases:** take 64 bits from the beginning. To change a full 32-bit column on a table with two billion rows is a project of weeks.
- **Security:** an overflow while calculating a size is a classic attack ("give me 4 GB plus 10 bytes" becomes 10 bytes). For sizes from outside: `checked_mul`.

## The same idea in other languages

| | Rust | Python | Go |
| --- | --- | --- | --- |
| Integers | You choose the size | One type, grows without a limit | You choose the size, `int` is 64 bits |
| Too large | Panic (debug), round (release), or your choice | Never happens, only becomes slower | Goes round silently |
| `7 / 2` | 3 | 3.5 (`//` gives 3) | 3 |
| Mixed types | Not allowed | Converted for you | Not allowed |
| `0.1 + 0.2` | 0.30000000000000004 | the same | the same with variables |

The Python course explains the idea of values and names in [Values and variables](/programming/python/03-values-and-variables/).

## Oral questions

1. *What is an integer overflow, and what does Rust do about it?* Strong answer: result larger than the type; panic in debug, round in release, methods for a decision. ([When a number does not fit](#when-a-number-does-not-fit))
2. *Why is `0.1 + 0.2` not `0.3`?* ([Numbers with a decimal point](#numbers-with-a-decimal-point))
3. *`from`, `try_from` and `as`: when do you take which?* ([From one type to another](#from-one-type-to-another))
4. *What is the difference between a tuple and an array?* Strong answer: different types against one type; both have a fixed length. ([Tuples](#tuples-a-few-different-things-together))
5. *What happens if a program reads behind the end of an array, in Rust and in C?* ([Arrays](#arrays-many-of-one-kind))

## Cheat sheet

| Want | Write |
| --- | --- |
| A type of my own choice | `let n: u64 = 5;` or `5_u64` |
| Limits of a type | `u8::MAX`, `i32::MIN` |
| Add safely | `a.checked_add(b)`, `a.saturating_add(b)` |
| Convert without loss | `i64::from(x)` |
| Convert with a check | `u8::try_from(x)` |
| Rest of a division | `a % b`, never negative: `a.rem_euclid(b)` |
| Tuple | `let t = (1, "a");` `t.0` |
| Array | `let a = [1, 2, 3];` `a[0]` `a.len()` `a.get(9)` |
| Print | `{x}` `{x:?}` `{x:>8.2}` `{x:08b}` `{x:#x}` |
| Text instead of output | `format!("{x}")` |

## Primary sources

- [The Rust Programming Language, chapter 3.2: data types](https://doc.rust-lang.org/book/ch03-02-data-types.html)
- [Standard library: `u8`](https://doc.rust-lang.org/std/primitive.u8.html) and [`f64`](https://doc.rust-lang.org/std/primitive.f64.html), with all methods
- [Standard library: formatting](https://doc.rust-lang.org/std/fmt/)
- [Ariane 501 inquiry board report](https://esamultimedia.esa.int/docs/esa-x-1819eng.pdf)

```next
You know which box a number needs, and what happens when it is too small. The first of Bruna's three faults is solved.
In the example with the counter, there was a small word: `mut`. Without it, the program does not compile, because in Rust a value may **not** change unless you say so. Why would a language forbid the most normal thing in the world?
/programming/rust/03-variables/ | Variables
```
