---
title: Structs and methods
description: Your own types with named fields, methods with self, &self and &mut self, constructors that check, derive, newtypes and memory layout.
sidebar:
  label: Structs and methods
  order: 11
---

*Tested with Rust 1.100.1 (edition 2024). Time: about 75 minutes with the lab.*

```story
"Two Latte for Ada, to go." In your program, this is `("Ada", "Latte", 2, true)`. In another function, somebody wrote `("Latte", "Ada", 2, true)`. Both are two texts, a number and a yes. The compiler was happy.
At the counter, Lena calls out: "One Ada for Latte!" Two guests laugh, a third one looks offended. Ada stands there without a coffee.
An order is not a row of four values. It is **a thing**, and its parts have names. It is time to tell the compiler what things exist in this café.
```

```guess
? Your type `Temperature` contains only one single number. Is it a waste to make an own type for it?
- Yes, a number is a number
+ No, and it costs nothing at run time
- No, but it makes the program slower
! In memory, it is exactly the number, not one byte more. But from now on, nobody can pass a pressure where a temperature is wanted. You get this protection for free.
```

## The basics first

### A form with fields

```bash
cargo new structs -q
cd structs
```

```rust
struct Order {
    guest: String,
    drink: String,
    cups: u32,
    to_go: bool,
}

fn main() {
    let order = Order {
        guest: String::from("Ada"),
        drink: String::from("Latte"),
        cups: 2,
        to_go: true,
    };
    println!("{} x {} for {}", order.cups, order.drink, order.guest);
    if order.to_go {
        println!("(to go)");
    }
}
```

```text
2 x Latte for Ada
(to go)
```

1. `struct Order { ... }` prints an empty **form**: which fields are there, and which type does each have? It is a new type. Its name begins with a capital letter.
2. `Order { guest: ..., ... }` fills in one form. This is an **instance** (a value) of the type. The order of the fields is not important. All fields must be filled in.
3. `order.cups` reads one field.

```boxes
title One Order on the stack. The texts themselves are in the heap
row
seg guest | String, 24 bytes | blue | 2
seg drink | String, 24 bytes | blue | 2
seg cups | u32, 4 bytes | green
seg to_go | bool, 1 byte | orange
```

Changing a field needs `mut`, and it is valid for the whole form: `let mut order = ...; order.cups += 1;`. There is no `mut` for a single field.

### Abilities: methods

An order can do something: calculate its price, for example. Functions that belong to a type stand in an `impl` block (*implementation*) and are called **methods**:

```rust
struct Order {
    drink: String,
    cups: u32,
}

impl Order {
    fn new(drink: &str, cups: u32) -> Self {
        Self {
            drink: drink.to_string(),
            cups,
        }
    }

    fn total(&self, cents: u32) -> u32 {
        self.cups * cents
    }

    fn one_more(&mut self) {
        self.cups += 1;
    }
}

fn main() {
    let mut order = Order::new("Latte", 2);
    order.one_more();
    println!("{} x {}: {}", order.cups, order.drink, order.total(420));
}
```

```text
3 x Latte: 1260
```

- `self` is **the thing in front of the dot**. In `order.total(420)`, `self` is `order`.
- `&self` means "I only look at myself", `&mut self` "I change myself". It is the sign on the wall from the page about borrowing.
- `Self` with a capital S is short for the type, here `Order`.
- `new` has no `self`. It creates something, so there is nothing in front of the dot yet. You call it with `::`, `Order::new(...)`. Such a function is called an **associated function**. `String::new()` and `Vec::with_capacity(5)` are of the same kind.
- `cups,` alone is short for `cups: cups`, if variable and field have the same name.

`new` is not a special word in Rust. It is a habit.

```scene
title The three ways to be self
o parcel 50,0.6 "order" "cups: 2"
a eye 0,0 "&self" "total()"
b tool 0,1.4 "&mut self" "one_more()"
c person 100,0.6 "self" "finish()"
o -- a
o -- b
o -- c
step `&self`: the method **looks**. Many may do this at the same time. | a>o "reads" green | hi a
step `&mut self`: the method **changes** something. It is alone while it does so. | b>o "+1" orange | hi b
step `self`: the method **takes** the thing. Afterwards, the caller no longer has it. | o>c "moved" red | hi c
```

### See what is inside

`println!("{order}")` does not work: Rust does not know how an order should look. But for searching mistakes, one line is enough:

```rust
#[derive(Debug)]
struct Order {
    drink: String,
    cups: u32,
}

fn main() {
    let order = Order { drink: String::from("Tea"), cups: 1 };
    println!("{order:?}");
    println!("{order:#?}");
    println!("{} {}", order.drink, order.cups);
}
```

```text
Order { drink: "Tea", cups: 1 }
Order {
    drink: "Tea",
    cups: 1,
}
Tea 1
```

`#[derive(Debug)]` says to the compiler: "write the code that prints this type for programmers". `{:#?}` prints it over several lines. Put `Debug` on every type you make.

:::tip[First visit?]
Fields, `new`, `&self`, `&mut self`, `derive(Debug)`: with this, you can do the lab. "Newtype" is the most valuable of the later parts.
:::

## Why this matters

In September 1999, the space probe Mars Climate Orbiter was lost. One program delivered an impulse in pound-force seconds, and another expected newton seconds. Both were simply numbers. The price: more than 300 million dollars.

`fn correct_course(impulse: f64)` accepts every number in the world. `fn correct_course(impulse: NewtonSeconds)` does not. A type of its own is a unit that the compiler checks. It is the cheapest insurance in programming.

## Objectives

After this page you can:

- define a struct, create it, read it and change it
- write methods, and choose between `self`, `&self` and `&mut self`
- write a constructor that does not let bad values in
- use `derive` for `Debug`, `Clone`, `PartialEq`, `Default` and more
- wrap a number in a newtype
- print a type nicely with `Display`
- say how a struct lies in memory

## Prerequisites

- [Borrowing](/programming/rust/09-borrowing/)
- [Strings and slices](/programming/rust/10-strings-and-slices/)

## Mental model

```mermaid
flowchart LR
  subgraph T["type Order"]
    F["Fields<br/>what it knows<br/>guest, drink, cups"]
    M["Methods, impl<br/>what it can do<br/>total, one_more"]
  end
  N["Order::new(...)<br/>the only door in"] --> T
  T --> U["the rest of the program<br/>uses only the methods"]
```

A struct is a small company department: it has **files** (fields) and **services** (methods). If others only use the services and do not rummage in the files, you can reorganise the files at any time. And you can guarantee that they are always in order.

## In depth

### Fields, borrowed and moved

Everything you know about ownership is valid for the fields, too. The struct is the **owner of its fields**. If it goes, they all go.

```rust fails
struct Order {
    drink: String,
    cups: u32,
}

fn main() {
    let order = Order { drink: String::from("Latte"), cups: 2 };
    let name = order.drink;
    println!("{name} {}", order.cups);
    print_order(order);
}

fn print_order(order: Order) {
    println!("{} x {}", order.cups, order.drink);
}
```

```text
error[E0382]: use of partially moved value: `order`
  --> src/main.rs:10:17
   |
 8 |     let name = order.drink;
   |                ----------- value partially moved here
 9 |     println!("{name} {}", order.cups);
10 |     print_order(order);
   |                 ^^^^^ value used here after partial move
   |
   = note: partial move occurs because `order.drink` has type `String`, which does not implement the `Copy` trait

For more information about this error, try `rustc --explain E0382`.
error: could not compile `structs` (bin "structs") due to 1 previous error
```

One field was moved out, so the form is incomplete. Usually `&order.drink` is what you want.

Different fields can be borrowed at the same time for changing, because the compiler sees that they are different places: `let a = &mut order.drink; let b = &mut order.cups;`. But a **method** with `&mut self` borrows the whole thing. This difference causes many conflicts, and it comes back two pages from here.

### Create from an example

```rust
#[derive(Debug, Clone)]
struct Machine {
    name: String,
    degrees: u32,
    bar: u32,
    active: bool,
}

fn main() {
    let station = Machine { name: String::from("station"), degrees: 92, bar: 9, active: true };
    let harbour = Machine {
        name: String::from("harbour"),
        degrees: 93,
        ..station.clone()
    };
    println!("{station:?}");
    println!("{harbour:?}");
    println!("{} {} {} {}", harbour.name, harbour.degrees, harbour.bar, harbour.active);
}
```

```text
Machine { name: "station", degrees: 92, bar: 9, active: true }
Machine { name: "harbour", degrees: 93, bar: 9, active: true }
harbour 93 9 true
```

`..station.clone()` means: "all other fields from there". It must stand at the end. `.clone()` works because of `derive(Clone)`.

### What derive can do

| Derive | You get | Needed for |
| --- | --- | --- |
| `Debug` | `{:?}` | Looking inside, tests. Always |
| `Clone` | `.clone()` | A real copy |
| `Copy` | Copy instead of move | Small types, if all fields are `Copy` |
| `PartialEq` | `==`, `!=` | Comparing, tests |
| `Eq` | "equality without exceptions" | Keys of a `HashMap` (a collection in which you look things up by name, see [Collections](/programming/rust/16-collections/)). Not possible with floats, because `NaN != NaN` |
| `Hash` | A checksum | Keys of a `HashMap` |
| `PartialOrd`, `Ord` | `<`, `>`, sorting | Sorting. Compares field by field, from top to bottom |
| `Default` | `Type::default()` | A start value: 0, `""`, `false`, empty list |

```rust
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Default)]
struct Version {
    major: u32,
    minor: u32,
}

fn main() {
    let a = Version { major: 1, minor: 9 };
    let b = Version { major: 1, minor: 12 };
    println!("{} {}", a < b, a == Version { major: 1, minor: 9 });
    println!("{:?}", Version::default());

    let mut all = [b, a, Version { major: 0, minor: 3 }];
    all.sort();
    println!("{all:?}");
}
```

```text
true true
Version { major: 0, minor: 0 }
[Version { major: 0, minor: 3 }, Version { major: 1, minor: 9 }, Version { major: 1, minor: 12 }]
```

Sorted as texts, "1.12" would come before "1.9". With this type, it is right. The order of the fields in the struct decides what counts first.

The condition is always: all fields can do it, too. If one field is a type without `Clone`, `derive(Clone)` fails and tells you which one.

### Print for people: Display

`{}` is for users. There, the compiler cannot guess. You write it once:

```rust
use std::fmt;

struct Cents(u64);

impl fmt::Display for Cents {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}.{:02}", self.0 / 100, self.0 % 100)
    }
}

fn main() {
    let price = Cents(1387);
    println!("Total: {price}");
    let text = price.to_string();
    println!("{text:>10}");
}
```

```text
Total: 13.87
     13.87
```

- `impl fmt::Display for Cents`: "the type `Cents` can do `Display`, and this is how". `Display` is a **trait**, an ability with a name. Traits come in the next stage. Until then, copy this form.
- `f` is the place into which is written. `write!` works like `print!`, but writes into `f`, and its result is given back (no semicolon!).
- `<'_>` is a hint about a lifetime. The next page explains it.
- Whoever can do `Display` gets `to_string()` for free.

### Newtype: one number, one meaning

`struct Cents(u64);` has no names for its fields, only positions, `self.0`. This is a **tuple struct**. With a single field, it is called a **newtype**, and it is one of the best tools in Rust:

```rust fails
struct Celsius(f64);
struct Bar(f64);

fn main() {
    let water = Celsius(92.0);
    let pump = Bar(9.0);
    set_heater(water);
    set_heater(pump);
}

fn set_heater(target: Celsius) {
    println!("heating to {} degrees", target.0);
}
```

```text
error[E0308]: mismatched types
  --> src/main.rs:8:16
   |
 8 |     set_heater(pump);
   |     ---------- ^^^^ expected `Celsius`, found `Bar`
   |     |
   |     arguments to this function are incorrect
   |
note: function defined here
  --> src/main.rs:11:4
   |
11 | fn set_heater(target: Celsius) {
   |    ^^^^^^^^^^ ---------------

For more information about this error, try `rustc --explain E0308`.
error: could not compile `structs` (bin "structs") due to 1 previous error
```

Two numbers, two meanings, no confusion. In memory, `Celsius` is exactly one `f64`. Good candidates: IDs (`UserId`, `OrderId`), units, money, texts with a special form (`Email`, `HostName`), and secrets.

### A door that checks

Now the most important step: a type whose bad values **cannot exist**.

```rust
mod tank {
    #[derive(Debug, Clone, Copy, PartialEq)]
    pub struct Percent(u8);

    impl Percent {
        pub fn new(value: u8) -> Option<Self> {
            if value <= 100 { Some(Self(value)) } else { None }
        }

        pub fn get(self) -> u8 {
            self.0
        }
    }
}

use tank::Percent;

fn main() {
    println!("{:?} {:?}", Percent::new(80), Percent::new(130));
    if let Some(level) = Percent::new(80) {
        show(level);
    }
}

fn show(level: Percent) {
    println!("{}{}", "#".repeat(usize::from(level.get() / 10)), " full");
}
```

```text
Some(Percent(80)) None
######## full
```

- `mod tank { ... }` is a **module**, a room with its own door. What is in it is private, unless `pub` (public) stands in front.
- The type is `pub`, but its field is not. From outside, nobody can write `Percent(130)`. The only way in is `Percent::new`, and it checks.
- `get(self)` may take the whole value, because `Percent` is `Copy`: it gets a copy.
- A module does not see the `use` lines above it. If it needs one, for example `use std::fmt;`, write it inside of the brackets again.
- So `show` need not check anything. Whoever has a `Percent` has a number from 0 to 100. **For sure.**

Do you remember the kitchen with the door for deliveries? This is the lock on this door. The principle has a name: *"Parse, don't validate."* Do not check a value again and again. Turn it once into a type that has passed the check.

### self that uses up

```rust fails
struct Order {
    id: u32,
}

struct Paid {
    id: u32,
}

impl Order {
    fn pay(self) -> Paid {
        Paid { id: self.id }
    }
}

fn main() {
    let order = Order { id: 7 };
    let paid = order.pay();
    println!("order {} is paid", paid.id);
    let again = order.pay();
    println!("{}", again.id);
}
```

```text
error[E0382]: use of moved value: `order`
  --> src/main.rs:19:17
   |
16 |     let order = Order { id: 7 };
   |         ----- move occurs because `order` has type `Order`, which does not implement the `Copy` trait
17 |     let paid = order.pay();
   |                      ----- `order` moved due to this method call
18 |     println!("order {} is paid", paid.id);
19 |     let again = order.pay();
   |                 ^^^^^ value used here after move
   |
note: `Order::pay` takes ownership of the receiver `self`, which moves `order`
  --> src/main.rs:10:12
   |
10 |     fn pay(self) -> Paid {
   |            ^^^^

For more information about this error, try `rustc --explain E0382`.
error: could not compile `structs` (bin "structs") due to 1 previous error
```

`pay(self)` takes the order. Afterwards, it no longer exists, and there is only a `Paid`. **Paying twice does not compile.** In other languages, one would write a field `is_paid`, a check and three tests. The page about designing an interface goes further with this idea.

### The dot is polite

For a method with `&self`, you write `order.total(420)` and not `(&order).total(420)`. The dot adds `&`, `&mut` or `*` as necessary. This is the *automatic referencing*. In all other places, you write them yourself.

Usually the `impl` block stands directly below the struct. There may be several `impl` blocks for one type.

### Structs without fields

`struct Marker;` has no fields and no size. It sounds useless, and it is the base for clever things: a place to hang methods on, or a mark for the compiler ("this connection is encrypted").

### How it lies in memory

```rust
struct Mixed {
    a: u8,
    b: u32,
    c: u8,
}

#[repr(C)]
struct AsWritten {
    a: u8,
    b: u32,
    c: u8,
}

fn main() {
    println!("{} {}", size_of::<Mixed>(), size_of::<AsWritten>());
    let m = Mixed { a: 1, b: 2, c: 3 };
    let w = AsWritten { a: 1, b: 2, c: 3 };
    println!("{} {}", m.a as u32 + m.b + m.c as u32, w.a as u32 + w.b + w.c as u32);
}
```

```text
8 12
6 6
```

```boxes
title The same three fields. In the order as written, half of the place is padding
row #[repr(C)]: 12
seg a | | blue
seg padding | 3 | gray | 3
seg b | 4 | green | 4
seg c | | orange
seg padding | 3 | gray | 3
row Rust: 8
seg b | 4 | green | 4
seg a | | blue
seg c | | orange
seg pad | 2 | gray | 2
seg | | gray | 4
```

A `u32` wants an address that can be divided by 4. Rust may sort the fields in memory so that there are few holes. With `#[repr(C)]`, it keeps your order, as C does. You need it only if you exchange data with C or with hardware. And a struct has **no** hidden extras: no header, no type information. A struct with a `u8` needs one byte.

## Worked example

The stock of beans in a branch. Rules: never below zero, never above the capacity, and a warning if less than a fifth is left.

**1. What does the thing know?** Its name, its content in grams, its capacity. **What can it do?** Take, fill, tell whether it is low.

**2. Which methods change something?** Take and fill: `&mut self`. Low: `&self`.

**3. What can go wrong?** Taking too much. Then nothing should be taken, and the caller must learn how much there is. Filling too much: fill up and say what is left over.

```rust
#[derive(Debug)]
struct Hopper {
    beans: String,
    grams: u32,
    capacity: u32,
}

impl Hopper {
    /// An empty container.
    fn new(beans: &str, capacity: u32) -> Self {
        Self { beans: beans.to_string(), grams: 0, capacity }
    }

    /// Fills up to the capacity. Gives back what did not fit.
    fn fill(&mut self, grams: u32) -> u32 {
        let room = self.capacity - self.grams;
        let taken = grams.min(room);
        self.grams += taken;
        grams - taken
    }

    /// Takes beans out. If there are not enough, nothing is taken.
    fn take(&mut self, grams: u32) -> Result<(), String> {
        match self.grams.checked_sub(grams) {
            Some(rest) => {
                self.grams = rest;
                Ok(())
            }
            None => Err(format!("{}: need {grams} g, have {} g", self.beans, self.grams)),
        }
    }

    fn is_low(&self) -> bool {
        self.grams < self.capacity / 5
    }
}

fn main() {
    let mut hopper = Hopper::new("Yirgacheffe", 1000);
    println!("left over: {}", hopper.fill(1200));

    for grams in [500, 320, 250, 100] {
        match hopper.take(grams) {
            Ok(()) => println!("took {grams}, low: {}", hopper.is_low()),
            Err(problem) => println!("{problem}"),
        }
    }
    println!("{hopper:?}");
}
```

```text
left over: 200
took 500, low: false
took 320, low: true
Yirgacheffe: need 250 g, have 180 g
took 100, low: true
Hopper { beans: "Yirgacheffe", grams: 80, capacity: 1000 }
```

**4. Why is `self.capacity - self.grams` safe?** Because `grams` is never larger than `capacity`. `new` begins with 0, `fill` stops at the capacity, and `take` only makes it smaller. Such a sentence, which is true before and after every method, is called an **invariant**. Write it down in the comment of the type. If all changes go through the methods, it holds for ever.

**What you should remember:** first ask what the thing knows and can do. Then ask what must **never** be true. Then let no door open that leads there.

## Demo lab

1. `./11-structs/setup.sh`, then `cd ~/rust-labs/11-structs`.
2. You build the bonus card of the café, as described in `TASK.md`: a type `Card` with stamps. Every tenth coffee is free.
3. First write the struct and empty methods with `todo!()`, so that `cargo check` is happy. Then fill in one after the other.
4. Decide for each method: `self`, `&self` or `&mut self`? Write the reason in one word next to it.
5. The number of stamps must never reach 10. Which method must take care of this? Try to break it from `main` with `ada.stamps = 99;`, and read the message. Then put `pub` before the field and try again. What have you lost?
6. `cargo run -q | diff - expected.txt && echo "Same!"`
7. `./11-structs/teardown.sh`

## Exercises

**Recall**

1. What is the difference between `Order::new(...)` and `order.total(...)`?
2. When do you take `self` without `&`?
3. What does `#[derive(PartialEq)]` do?

**Apply**

4. Write a type `Rect` with width and height, and the methods `area`, `is_square` and `scale(&mut self, factor: u32)`.
5. Write a newtype `Email` with `Email::parse(text: &str) -> Option<Email>`. Rule: exactly one `@`, with something before and after it.
6. Give `Rect` a `Display` that prints `3x4`.

**Troubleshoot**

7. `Order doesn't implement Debug`. What do you add, and where?
8. `cannot borrow order as mutable, as it is not declared as mutable` at `order.one_more()`. Why does a method call need `mut`?
9. `field cups of struct Order is private`. Which two ways are there, and which one is usually better?

**Design**

10. A function has the parameters `(from: u32, to: u32, amount: u32)`, all for a bank transfer. How do you make it safe against exchanged values?
11. When is a tuple enough, and when do you take a struct?
12. A struct `Config` has 25 fields. How can a caller set only two of them, comfortably?

<details>
<summary>Solutions</summary>

1. The first belongs to the type and has no `self`. The second works on a certain value.
2. If the method uses the value up or turns it into something else.
3. It makes `==` and `!=` possible, by comparing all fields.
4. and 5. and 6.

   ```rust
   use std::fmt;

   struct Rect {
       width: u32,
       height: u32,
   }

   impl Rect {
       fn area(&self) -> u32 {
           self.width * self.height
       }

       fn is_square(&self) -> bool {
           self.width == self.height
       }

       fn scale(&mut self, factor: u32) {
           self.width *= factor;
           self.height *= factor;
       }
   }

   impl fmt::Display for Rect {
       fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
           write!(f, "{}x{}", self.width, self.height)
       }
   }

   #[derive(Debug)]
   struct Email(String);

   impl Email {
       fn parse(text: &str) -> Option<Self> {
           let (name, domain) = text.split_once('@')?;
           if name.is_empty() || domain.is_empty() || domain.contains('@') {
               return None;
           }
           Some(Self(text.to_string()))
       }

       fn as_str(&self) -> &str {
           &self.0
       }
   }

   fn main() {
       let mut r = Rect { width: 3, height: 4 };
       r.scale(2);
       println!("{r} {} {}", r.area(), r.is_square());
       for text in ["mira@bluecup.example", "@x", "a@b@c", "nobody"] {
           match Email::parse(text) {
               Some(email) => println!("ok {}", email.as_str()),
               None => println!("bad {text}"),
           }
       }
   }
   ```

   ```text
   6x8 48 false
   ok mira@bluecup.example
   bad @x
   bad a@b@c
   bad nobody
   ```

   (The `?` after `split_once('@')` means: if it is `None`, leave the function with `None`. A `let ... else` is just as good.)
7. `#[derive(Debug)]` directly above the `struct`.
8. The method has `&mut self`, so the dot makes a `&mut order` out of it. For this, the owner must be `mut`.
9. Make the field `pub`, or add a method. The method is better: you can check, and you can change the inside later.
10. Newtypes: `from: AccountFrom, to: AccountTo, amount: Cents`, or a struct `Transfer { from, to, amount }`, whose fields must be named when it is created.
11. A tuple for two or three values that are taken apart at once. A struct as soon as the parts need a name or are used in several places.
12. `Default` and the update form: `Config { port: 8080, workers: 4, ..Config::default() }`. For more comfort, there is the builder pattern (stage 4).

</details>

## Break-fix scenario

Time limit: 15 minutes. `./11-structs/break.sh`, then `~/rust-labs/11-structs-broken`.

**The message:** "The timer of the washing program ends too early or never. I have checked every function, and each one is right."

<details>
<summary>Solution</summary>

1. In `main` stands `Timer::new(5, 30)`, and the function is `new(seconds: u64, minutes: u64)`. The author meant 5 minutes and 30 seconds. Two values of the same type, exchanged.
2. `fn tick(mut self)` takes a copy, because `Timer` is `Copy`. The copy counts, and the original in `main` stays as it was. So it never ends. Repair: `&mut self`.
3. The deeper repair: newtypes `Minutes` and `Seconds`, so that the first mistake cannot come back. And no `Copy` for a type that counts something. `Copy` is good for values (a number, a point), and dangerous for things with a state.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which word begins the block in which the methods stand? Type it.
= impl
! `impl Order { ... }`

? What is `self` in `order.total(420)`?
- `total`
+ `order`
- 420
! The thing in front of the dot.

? A method should change a field and leave the value with the caller. Which form?
- `self`
- `&self`
+ `&mut self`
! `self` would take it away, `&self` may only look.

? How do you call a function without `self`, such as `new`, of the type `Order`?
+ `Order::new()`
- `Order.new()`
- `order.new()`
! With two colons, because it belongs to the type.

? What makes `{:?}` possible for your own type? Type the name of the trait.
~ debug
~ #[derive(Debug)]
! `#[derive(Debug)]`

? What is a newtype?
- A type from the newest edition
+ A struct with one field that gives a value a meaning
- A copy of another type
! `struct Celsius(f64);`

? What does a newtype cost in memory, compared with its content?
- 8 bytes more
- A place in the heap
+ Nothing
! The compiler removes the wrapping.

? How do you make sure that a `Percent` is never above 100?
- With a comment
+ With a private field and a constructor that checks
- With `#[derive(Percent)]`
! Then there is no other way in.

? `Order { cups: 3, ..old }` What does `..old` do?
+ It takes all other fields from `old`
- It compares with `old`
- It leaves the other fields empty
! The struct update form.

? A method has the form `fn pay(self) -> Paid`. What can you no longer do afterwards?
- Use the result
+ Use the original value
- Call other functions
! It was moved. So nothing can be paid twice.
```

## Common mistakes

- **All fields `pub`.** Then nobody can guarantee anything about the values.
- **`&mut self` for everything.** It blocks all others. Take `&self` where nothing changes.
- **Getters and setters for each field,** as in some Java schools. Offer actions (`take`, `fill`), not access to the drawers.
- **A `bool` for a state that has three values.** The next stage has enums for this.
- **`String` fields for everything:** `status: String`. Then "redy" is a valid status.
- **`Copy` on a type with a state.**

## In production

- **Configuration, requests, answers:** with the crate `serde`, a `derive` turns a struct into JSON and back. Your structs then **are** the documentation of the interface.
- **IDs as newtypes** prevent the classic fault "deleted the user with the number of the order".
- **Secrets:** a type `Secret(String)` whose `Debug` prints only `[hidden]` keeps passwords out of the logs. The crate `secrecy` offers it.
- **`#[must_use]`** above a type or function gives a warning if somebody ignores the result.

## The same idea in other languages

| | Rust | [Python](/programming/python/13-classes/) | [Go](/programming/go/09-structs-and-methods/) |
| --- | --- | --- | --- |
| Own type | `struct` | `class`, `@dataclass` | `struct` |
| Methods | In `impl`, with `self` | In the class, with `self` | `func (o Order) Total()` |
| May the method change it? | `&mut self` says so | Always | Only with a pointer, `(o *Order)` |
| Inheritance | No | Yes | No |
| Private | Per module, checked | Only a habit, `_name` | Per package, small first letter |
| Missing field | Does not compile | Error at run time | Becomes the zero value |

Rust has no classes that inherit from each other. Common abilities are described with traits, and things are put together from parts.

## Oral questions

1. *`self`, `&self`, `&mut self`: what does each tell the caller?* ([Abilities: methods](#abilities-methods))
2. *What is an invariant, and how do you protect it?* ([Worked example](#worked-example))
3. *What does "Parse, don't validate" mean? Give an example.* ([A door that checks](#a-door-that-checks))
4. *What is the use of a newtype around a number?* ([Newtype](#newtype-one-number-one-meaning))
5. *Why is a struct in Rust often smaller than the same one in C?* ([How it lies in memory](#how-it-lies-in-memory))

## Cheat sheet

| Want | Write |
| --- | --- |
| Type | `struct Order { drink: String, cups: u32 }` |
| Value | `Order { drink, cups: 2 }`, `Order { cups: 2, ..old }` |
| Methods | `impl Order { fn total(&self) -> u32 { ... } }` |
| Constructor | `fn new(...) -> Self { Self { ... } }` |
| Newtype | `struct Cents(u64);`, access with `.0` |
| Usual set | `#[derive(Debug, Clone, PartialEq)]` |
| For keys and sorting | add `Eq, Hash`, or `PartialOrd, Eq, Ord` |
| Take apart | `let Order { drink, cups } = order;` |
| For users | `impl fmt::Display for Order` |
| Fixed layout | `#[repr(C)]` |

## Primary sources

- [The Rust Programming Language, chapter 5: structs](https://doc.rust-lang.org/book/ch05-00-structs.html)
- [The Rust Reference: type layout](https://doc.rust-lang.org/reference/type-layout.html), [derive](https://doc.rust-lang.org/reference/attributes/derive.html)
- [Alexis King: Parse, don't validate](https://lexi-lambda.github.io/blog/2019/11/05/parse-don-t-validate/)
- [NASA: Mars Climate Orbiter](https://science.nasa.gov/mission/mars-climate-orbiter/)

```next
Your things have names, abilities and a door that lets no nonsense in. Ada has her Latte.
Now you want to be thrifty: must an `Order` really own its texts? A `&str` in the struct would be enough, a mere view. You write it, and the compiler asks a question that you have never heard before: "expected named lifetime parameter".
/programming/rust/12-lifetimes/ | Lifetimes
```
