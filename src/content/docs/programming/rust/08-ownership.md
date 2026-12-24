---
title: Ownership and moves
description: Every value has one owner, giving it away moves it, and at the end of the owner it is freed. Move, Clone, Copy and Drop, step by step.
sidebar:
  label: Ownership and moves
  order: 8
---

*Tested with Rust 1.100.1 (edition 2024). Time: about 90 minutes with the lab. Take your time here. This is the most important page of the course.*

```story
In the Blue Cup, there is only one key for the storage room. For years, there was trouble. Everybody lent it to everybody. Twice, somebody locked the door while Lena was still inside. Once, nobody locked it, because each believed that another would.
Mira made a rule: **the one who has the key locks up.** If you give the key away, it is no longer your business. If you have it in your pocket at closing time, you lock the door. No list, no meeting, no caretaker.
There has never been trouble again. This is how Rust manages memory. You know the whole idea already.
```

```guess
? `let a = String::from("Ada"); let b = a;` How many texts "Ada" are in the heap now?
- Two, `b` is a copy
+ One, and only `b` can use it
- One, and both can use it
! There is one text, and it has one owner. The key went from `a` to `b`. Whoever tries `a` now is stopped by the compiler. This sounds hard, and it is the reason why Rust needs no garbage collector.
```

## The basics first

### Three sentences

1. Every value has **one owner**, a variable.
2. There is only **one at a time**.
3. When the owner goes out of scope, the value is **freed**.

This is the whole rule. Now slowly, one after the other.

### The owner locks up

```bash
cargo new ownership -q
cd ownership
```

```rust
fn main() {
    {
        let name = String::from("Ada");
        println!("Hello {name}");
    }
    println!("The inner block is over.");
}
```

```text
Hello Ada
The inner block is over.
```

At the inner `}`, the scope of `name` ends. `name` is the owner of the text in the heap. So exactly there, the compiler inserts the giving back. You do not see it. You do not have to think of it. And it also happens at an early `return`, where R. had forgotten it.

We can make it visible. This type tells us when it is freed. (`struct` and `impl` come in a few pages. For now, take it as a bell on the key.)

```rust
struct Bell(&'static str);

impl Drop for Bell {
    fn drop(&mut self) {
        println!("  {} is freed", self.0);
    }
}

fn main() {
    let _a = Bell("a");
    {
        let _b = Bell("b");
        println!("end of the inner block");
    }
    let _c = Bell("c");
    println!("end of main");
}
```

```text
end of the inner block
  b is freed
end of main
  c is freed
  a is freed
```

`b` goes at the end of its block. At the end of `main`, first `c`, then `a`: **in reverse order**, like a pile of trays. What was created last may depend on what was there before, so it goes first.

### Giving away is a move

```rust fails
fn main() {
    let a = String::from("Ada");
    let b = a;
    println!("{b}");
    println!("{a}");
}
```

```text
error[E0382]: borrow of moved value: `a`
 --> src/main.rs:5:16
  |
2 |     let a = String::from("Ada");
  |         - move occurs because `a` has type `String`, which does not implement the `Copy` trait
3 |     let b = a;
  |             - value moved here
4 |     println!("{b}");
5 |     println!("{a}");
  |                ^ value borrowed here after move
  |
help: consider cloning the value if the performance cost is acceptable
  |
3 |     let b = a.clone();
  |              ++++++++

For more information about this error, try `rustc --explain E0382`.
error: could not compile `ownership` (bin "ownership") due to 1 previous error
```

Read it slowly, it is one of the best messages in Rust:

- `move occurs because a has type String, which does not implement the Copy trait`: `a` is a type that is given away and not copied.
- `value moved here`: line 3, there it happened.
- `value borrowed here after move`: line 5, there you still want to use it.
- `help: consider cloning the value`: a proposal, which we will discuss soon.

Why so strict? Look at the memory. A `String` is a note on the stack with an address:

```scene
title let b = a; moves the note
a letter 0,0 "a" "ptr, len 3, cap 3"
b letter 0,1.5 "b"
h box 100,0.75 "Heap" "Ada"
step `a` is the owner. Its note points to the letters. | a>h "owns" blue | hi a
step `let b = a;` copies the note, 24 bytes. The letters are not touched. | a>b "the note" orange | hi b
step Now there would be **two** notes for one place. At the end, both would give it back: a double free! | a>h "free" red ; b>h "free" red | hi h
step So Rust declares `a` invalid. Only `b` is the owner. At the end, the place is given back **once**. | b>h "owns" green | hi b
```

This is called a **move**. It is cheap: only the 24 bytes of the note are copied, even if the text has a gigabyte. And it needs no check while the program runs. The compiler has done all of the work in advance.

### Functions take, too

Passing a value to a function is the same as `let`: the parameter becomes the new owner.

```rust fails
fn main() {
    let name = String::from("Ada");
    print_label(name);
    println!("Bye, {name}");
}

fn print_label(text: String) {
    println!("*** {text} ***");
}
```

```text
error[E0382]: borrow of moved value: `name`
 --> src/main.rs:4:21
  |
2 |     let name = String::from("Ada");
  |         ---- move occurs because `name` has type `String`, which does not implement the `Copy` trait
3 |     print_label(name);
  |                 ---- value moved here
4 |     println!("Bye, {name}");
  |                     ^^^^ value borrowed here after move
  |
note: consider changing this parameter type in function `print_label` to borrow instead if owning the value isn't necessary
 --> src/main.rs:7:22
  |
7 | fn print_label(text: String) {
  |    -----------       ^^^^^^ this parameter takes ownership of the value
  |    |
  |    in this function
help: consider cloning the value if the performance cost is acceptable
  |
3 |     print_label(name.clone());
  |                     ++++++++

For more information about this error, try `rustc --explain E0382`.
error: could not compile `ownership` (bin "ownership") due to 1 previous error
```

The key went into the function. At the end of `print_label`, `text` goes out of scope, so the text is freed. When `main` wants to use `name` again, it no longer exists.

In C, you would now have a "use after free". In Rust, you have a message.

And a function can give something away, with its result:

```rust
fn main() {
    let label = make_label("Ada");
    println!("{label}");
}

fn make_label(name: &str) -> String {
    let text = format!("*** {name} ***");
    text
}
```

```text
*** Ada ***
```

`text` belongs to the function. But it is given back as the result, so it **moves** out to `label`. It is not freed at the end of `make_label`, because `text` is no longer the owner there.

:::tip[First visit?]
Read [Three ways out](#three-ways-out) and [Copy](#small-values-are-copied) too, then do the lab. Then sleep on it. Really. Almost everybody needs two or three encounters with this page until it feels natural.
:::

## Why this matters

You have seen the four classic faults. Look how the three sentences deal with them:

| Fault | Why it cannot happen |
| --- | --- |
| Leak because of a forgotten `free` | The compiler inserts it at the end of the owner, at every exit |
| Double free | Only one owner, so freed only once |
| Use after free | After a move or at the end of the scope, the name can no longer be used |

And it is not only about memory. A file, a network connection, a lock, a database transaction: all of them must be given back. In Python there is `with`, in Go `defer`, and in Java `try-with-resources` for this. All of them must be **written** by somebody. In Rust, a file closes itself when its owner goes. It is the same rule.

In 2017, a wrong handling of memory at Cloudflare ("Cloudbleed") put pieces of foreign HTTPS sessions into web pages for months. A program written in C read past the end of its data. The rule with the key alone would not have stopped this one: in Rust, that is the job of the check at each position, which you know from [arrays](/programming/rust/02-values-and-types/#arrays-many-of-one-kind). Together, the two close all four classic faults. Later, the company wrote its new proxy in Rust.

## Objectives

After this page you can:

- name the three rules of ownership, and point to the owner of a value in any program
- say where a value is freed
- recognise a move in `let`, in calls, in results, in loops and in `match`
- choose between moving, borrowing, `clone` and `Copy`
- explain why an integer is copied and a `String` is moved
- read and solve the error `E0382`

## Prerequisites

- [Stack and heap](/programming/rust/07-stack-and-heap/): the picture of the `String`

## Mental model

**A variable is a pocket, and a value with a heap part is the key to a room.**

```mermaid
stateDiagram-v2
  [*] --> Owned: let a = String#58;#58;from(...)
  Owned --> Owned2: let b = a, f(a), return a
  Owned2: owned by somebody else
  Owned --> Freed: end of the scope
  Owned2 --> Freed: end of its scope
  Freed --> [*]
```

- A key is in exactly **one** pocket.
- If I give you the key, my pocket is empty.
- Whoever has the key at closing time locks up and gives the room back.
- If I only want you to look into the room, I need not give you the key. I open the door for a moment. This is **borrowing**, the next page.

When you are stuck, ask: *who has the key at this line?*

## In depth

### Three ways out

"Value used after move" has three good solutions. Which one is right depends on what you mean. (In the first one, a `&String` stands where a `&str` is wanted. Rust converts this by itself. Why, you'll see on the page about [text](/programming/rust/10-strings-and-slices/).)

```rust
fn main() {
    let name = String::from("Ada");

    // 1. Only let the function look: borrow
    print_label(&name);

    // 2. Give it a copy of its own: clone
    keep_label(name.clone());

    // 3. Give it away, because we do not need it any more: move
    keep_label(name);
}

fn print_label(text: &str) {
    println!("print {text}");
}

fn keep_label(text: String) {
    println!("keep {text}");
}
```

```text
print Ada
keep Ada
keep Ada
```

| Way | Costs | Use it if |
| --- | --- | --- |
| **Borrow**, `&name` | Nothing | The other one only looks or changes something. **The normal case** |
| **Move**, `name` | 24 bytes of copying | The other one should keep it, and you are finished with it |
| **Clone**, `name.clone()` | A new rental and copying of all letters | Both really need their own one |

The compiler often proposes `clone`, because it always works. Ask yourself first whether `&` is enough. But do not be ashamed of a `clone` either: a program that runs and copies a short text once too often is better than one that is never finished.

### Small values are copied

```rust
fn main() {
    let a = 26;
    let b = a;
    println!("{a} {b}");
}
```

```text
26 26
```

No error! Why? An `i32` has no part in the heap. There is no key, no room and nothing to give back. If you copy the 4 bytes, you have two complete, independent numbers. Nothing can go wrong, so nothing has to be forbidden.

Such types carry the mark **`Copy`**. They are copied where others are moved:

| `Copy` | Not `Copy` |
| --- | --- |
| All integers and floats, `bool`, `char` | `String`, `Vec`, `Box` |
| `&T`, a shared reference (also `&str`) | `&mut T`, a reference that may change |
| Tuples and arrays of `Copy` types | Tuples and arrays with one part that is not `Copy` |
| | Files, connections, locks |

The rule behind it: **whatever has something to give back cannot be `Copy`.** The compiler enforces it.

`Copy` and `Clone` are easily mixed up:

- **Copy** happens by itself, invisibly, and is always cheap (copy a few bytes).
- **Clone** you call by hand, `.clone()`, and it may be expensive. That is why you should see it in the text.

### Moves in unexpected places

**In a loop.** `for x in list` takes the list:

```rust fails
fn main() {
    let drinks = vec![String::from("Latte"), String::from("Tea")];
    for drink in drinks {
        println!("{drink}");
    }
    println!("{} drinks", drinks.len());
}
```

```text
error[E0382]: borrow of moved value: `drinks`
   --> src/main.rs:6:27
    |
  2 |     let drinks = vec![String::from("Latte"), String::from("Tea")];
    |         ------ move occurs because `drinks` has type `Vec<String>`, which does not implement the `Copy` trait
  3 |     for drink in drinks {
    |                  ------ `drinks` moved due to this implicit call to `.into_iter()`
...
  6 |     println!("{} drinks", drinks.len());
    |                           ^^^^^^ value borrowed here after move
    |
note: the `for` loop is desugared into a call to `std::iter::IntoIterator::into_iter`, which takes ownership of the receiver `self`, which moves `drinks`
   --> /home/mira/.rustup/toolchains/stable-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/iter/traits/collect.rs:312:18
    |
312 |     fn into_iter(self) -> Self::IntoIter;
    |                  ^^^^
help: consider iterating over a slice of the `Vec<String>`'s content to avoid moving into the `for` loop
    |
  3 |     for drink in &drinks {
    |                  +

For more information about this error, try `rustc --explain E0382`.
error: could not compile `ownership` (bin "ownership") due to 1 previous error
```

The loop takes each `String` out of the list and gives you the ownership. In the end, the list is used up. Usually, you only want to look. Then: `for drink in &drinks`. Here is the promised explanation for the `&` of the last stage.

**In a loop, a second kind.** A value can be moved only once, but a loop runs several times:

```rust fails
fn main() {
    let name = String::from("Ada");
    for _ in 0..2 {
        keep(name);
    }
}

fn keep(text: String) {
    println!("{text}");
}
```

```text
error[E0382]: use of moved value: `name`
 --> src/main.rs:4:14
  |
2 |     let name = String::from("Ada");
  |         ---- move occurs because `name` has type `String`, which does not implement the `Copy` trait
3 |     for _ in 0..2 {
  |     ------------- inside of this loop
4 |         keep(name);
  |              ^^^^ value moved here, in previous iteration of loop
  |
note: consider changing this parameter type in function `keep` to borrow instead if owning the value isn't necessary
 --> src/main.rs:8:15
  |
8 | fn keep(text: String) {
  |    ----       ^^^^^^ this parameter takes ownership of the value
  |    |
  |    in this function
help: consider cloning the value if the performance cost is acceptable
  |
4 |         keep(name.clone());
  |                  ++++++++

For more information about this error, try `rustc --explain E0382`.
error: could not compile `ownership` (bin "ownership") due to 1 previous error
```

`value moved here, in previous iteration of loop`: in the first round, the key was given away.

**Out of a list.** You cannot take a value out of the middle of a `Vec` as if it were nothing:

```rust fails
fn main() {
    let drinks = vec![String::from("Latte"), String::from("Tea")];
    let first = drinks[0];
    println!("{first}");
}
```

```text
error[E0507]: cannot move out of index of `Vec<String>`
 --> src/main.rs:3:17
  |
3 |     let first = drinks[0];
  |                 ^^^^^^^^^ move occurs because value has type `String`, which does not implement the `Copy` trait
  |
help: consider borrowing here
  |
3 |     let first = &drinks[0];
  |                 +
help: consider cloning the value if the performance cost is acceptable
  |
3 |     let first = drinks[0].clone();
  |                          ++++++++

For more information about this error, try `rustc --explain E0507`.
error: could not compile `ownership` (bin "ownership") due to 1 previous error
```

There would be a hole in the list, a note without a room. You have these possibilities:

```rust
fn main() {
    let mut drinks = vec![
        String::from("Latte"),
        String::from("Tea"),
        String::from("Mocha"),
    ];

    let look = &drinks[0];
    println!("only look:    {look}");

    let copy = drinks[0].clone();
    println!("copy:         {copy}");

    let taken = std::mem::take(&mut drinks[1]);
    println!("take, leave an empty text: {taken} {drinks:?}");

    let removed = drinks.remove(0);
    println!("take out, the others move up: {removed} {drinks:?}");
}
```

```text
only look:    Latte
copy:         Latte
take, leave an empty text: Tea ["Latte", "", "Mocha"]
take out, the others move up: Latte ["", "Mocha"]
```

`std::mem::take` takes the value and leaves the "empty" form of the type in its place, here `""`. So there is no hole. It is a small trick that professionals use every day.

**Only one part.** Out of a tuple or a type of your own, one part can be moved. The rest remains usable:

```rust fails
fn main() {
    let order = (String::from("Ada"), 3);
    let name = order.0;
    println!("{name} {}", order.1);
    println!("{order:?}");
}
```

```text
error[E0382]: borrow of partially moved value: `order`
 --> src/main.rs:5:16
  |
3 |     let name = order.0;
  |                ------- value partially moved here
4 |     println!("{name} {}", order.1);
5 |     println!("{order:?}");
  |                ^^^^^ value borrowed here after partial move
  |
  = note: partial move occurs because `order.0` has type `String`, which does not implement the `Copy` trait

For more information about this error, try `rustc --explain E0382`.
error: could not compile `ownership` (bin "ownership") due to 1 previous error
```

Line 4 is fine: the number is still there. Line 5 is not, because it wants the whole. This is called a **partial move**.

**Only on one way.** If a value is moved in only one branch, it is treated as gone afterwards:

```rust fails
fn main() {
    let name = String::from("Ada");
    let to_go = true;
    if to_go {
        drop(name);
    }
    println!("{name}");
}
```

```text
error[E0382]: borrow of moved value: `name`
 --> src/main.rs:7:16
  |
2 |     let name = String::from("Ada");
  |         ---- move occurs because `name` has type `String`, which does not implement the `Copy` trait
...
5 |         drop(name);
  |              ---- value moved here
6 |     }
7 |     println!("{name}");
  |                ^^^^ value borrowed here after move
  |
help: consider cloning the value if the performance cost is acceptable
  |
5 |         drop(name.clone());
  |                  ++++++++

For more information about this error, try `rustc --explain E0382`.
error: could not compile `ownership` (bin "ownership") due to 1 previous error
```

The compiler does not guess which way will be taken. If it **could** be gone, it is gone.

### A new value for an old name

If you assign a new value, the old one is freed at once:

```rust
struct Bell(&'static str);

impl Drop for Bell {
    fn drop(&mut self) {
        println!("  {} is freed", self.0);
    }
}

fn main() {
    let mut bell = Bell("first");
    println!("now a new one after the {}", bell.0);
    bell = Bell("second");
    println!("after that: {}", bell.0);

    let kept = Bell("third");
    drop(kept);
    println!("end of main");
}
```

```text
now a new one after the first
  first is freed
after that: second
  third is freed
end of main
  second is freed
```

`drop` is a completely ordinary function from the standard library. Its whole code is: `fn drop<T>(_x: T) {}`. (`<T>` and `T` mean: "a value of any type".) It takes the value and does nothing. Then the scope of its parameter ends. If you understand why this frees the value, you have understood ownership.

And after a move, you may give the empty variable a new value. Then it can be used again:

```rust
fn main() {
    let mut name = String::from("Ada");
    let first = name;
    name = String::from("Ben");
    println!("{first} {name}");
}
```

```text
Ada Ben
```

### Not only memory

```rust
use std::fs::File;
use std::io::Write;

fn main() {
    write_report().unwrap();
    println!("{}", std::fs::read_to_string("/tmp/report.txt").unwrap());
}

fn write_report() -> std::io::Result<()> {
    let mut file = File::create("/tmp/report.txt")?;
    file.write_all(b"cups: 26")?;
    Ok(())
}
```

```text
cups: 26
```

What is new here:

- **`File::create`** makes an empty file. **`write_all`** writes bytes into it, and `b"cups: 26"` is a text as a row of bytes. For `write_all`, one needs `use std::io::Write;`, which switches on the ability to write.
- **`std::io::Result<()>`** is a `Result` whose error type is already fixed: errors of files and networks. And `()` means that there is nothing to give back if it works.
- **`?`** means "if it is an error, leave the function with it". It has its page in stage 3.
- **`Ok(())`** at the end says: it worked, and there is nothing more to say.

Nowhere in this program stands `close`. `file` is the owner of an open file. At the end of `write_report`, also after an error, the owner goes, and the file is closed. This pattern has an ugly name, **RAII** ("resource acquisition is initialization"). Better remember it like this: **the thing cleans up after itself.**

### What does it cost at run time?

Almost nothing. The rules are checked while building, and then they are gone. In the finished program, there is only the same `free` that a perfect C programmer would have written. In a few cases ("moved in only one branch"), the program keeps a hidden yes/no mark, the *drop flag*, so that it knows at the end whether there is something to free.

### Can Rust leak nevertheless?

Yes, but not by accident. `std::mem::forget(x)` and `Box::leak(x)` do it on purpose. Two values with `Rc` that hold each other (the page about smart pointers) can do it. A thread that never ends keeps what it owns. And there is the list without a limit. Rust promises: no use after free, no double free. It does not promise that you never keep too much.

## Worked example

Lena's order queue. Orders arrive, are brewed and archived. Who is the owner at which moment?

**1. A first version** that does not compile:

```rust fails
fn main() {
    let mut queue = vec![String::from("Latte for Ada"), String::from("Tea for Ben")];
    let mut done: Vec<String> = Vec::new();

    for order in &queue {
        brew(order);
        done.push(order);
    }
    queue.clear();
    println!("done: {done:?}");
}

fn brew(order: &str) {
    println!("brewing {order}");
}
```

```text
error[E0308]: mismatched types
   --> src/main.rs:7:19
    |
  7 |         done.push(order);
    |              ---- ^^^^^ expected `String`, found `&String`
    |              |
    |              arguments to this method are incorrect
    |
note: method defined here
   --> /home/mira/.rustup/toolchains/stable-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/alloc/src/vec/mod.rs:962:12
    |
962 |     pub fn push(&mut self, value: T) {
    |            ^^^^
help: try using a conversion method
    |
  7 |         done.push(order.to_string());
    |                        ++++++++++++

For more information about this error, try `rustc --explain E0308`.
error: could not compile `ownership` (bin "ownership") due to 1 previous error
```

**2. Think with the key.** In `for order in &queue`, we only look at the orders. The keys stay in `queue`. But `done` wants to **keep** the orders, so it needs the keys. `expected String, found &String` says exactly this: "I need the thing itself, and you give me a view of it".

**3. What do we really want?** The orders should go **from** the queue **into** the archive. Nobody needs them twice. So no `clone`, but a move:

```rust
fn main() {
    let mut queue = vec![String::from("Latte for Ada"), String::from("Tea for Ben")];
    let mut done: Vec<String> = Vec::new();

    for order in queue.drain(..) {
        brew(&order);
        done.push(order);
    }

    queue.push(String::from("Mocha for Cleo"));
    println!("queue: {queue:?}");
    println!("done:  {done:?}");
}

fn brew(order: &str) {
    println!("brewing {order}");
}
```

```text
brewing Latte for Ada
brewing Tea for Ben
queue: ["Mocha for Cleo"]
done:  ["Latte for Ada", "Tea for Ben"]
```

`queue.drain(..)` takes all elements out (`..` means "from the beginning to the end"), but leaves the empty list with its capacity. If we did not need `queue` afterwards, `for order in queue` would be enough.

**4. Follow one order.** `queue` owns it. Then `order`. For the time of `brew(&order)`, it is only lent. Then `done`. At every line, you can say who has the key. And not a single letter was copied.

**What you should remember:** the error did not ask you "how do I make the compiler quiet?" It asked: **"Who should own this?"** Answer the question first. Then the code writes itself.

## Demo lab

1. `./08-ownership/setup.sh`, then `cd ~/rust-labs/08-ownership`.
2. Before you compile: read `src/main.rs`, and write next to each of the six places with a comment whether it is a **move**, a **copy**, or **not allowed at all**. (The clone comes only with your repair.) Then `cargo check`. How many did you get right?
3. `TASK.md`: repair the four errors. For each, there are the three ways. The rule for this lab: at most **one** `clone`.
4. `cargo run -q | diff - expected.txt && echo "Same!"`
5. The bells: the last part of the program contains three values with a bell. Write down in which order they will ring. Then look.
6. Move the `drop(second)` up and down. When does the compiler complain, and when does only the order change?
7. `./08-ownership/teardown.sh`

## Exercises

**Recall**

1. What are the three rules of ownership?
2. Why is `i32` `Copy`, and why is `String` not?
3. In which order are the variables of a block freed?

**Apply**

4. Write `fn shout(text: String) -> String` that gives back the text in capitals with a `!`. Call it so that the original can no longer be used. Then write a second version with `&str` with which it can.
5. Take the longest text out of a `Vec<String>`, so that it belongs to you and the others stay in the list. (First find the position, then `remove`.)
6. What does this print, and why? Think first.

   ```rust norun
   fn main() {
       let mut a = 5;
       let b = a;
       a += 1;
       println!("{a} {b}");
   }
   ```

**Troubleshoot**

7. `value moved here, in previous iteration of loop`. What are two repairs?
8. `cannot move out of index of Vec<String>`. Name three solutions, and what each one does with the list.
9. A program opens a file, writes, and then reads it again in the same function. It reads nothing. The writer was a `BufWriter`, which collects data and writes it at the end. What has ownership to do with it, and how do you repair it?

**Design**

10. A function `save_order(order: Order)` and a function `save_order(order: &Order)`. What does each one tell the caller? When do you choose which?
11. In a review, you see `.clone()` nine times in one function. What do you do?
12. Why is it good that a database connection is not `Copy`, and usually not `Clone` either?

<details>
<summary>Solutions</summary>

1. Each value has an owner; only one at a time; at the end of the owner, it is freed.
2. An `i32` has nothing in the heap, a copy is complete. Two copies of a `String` note would both free the same place.
3. In reverse order of their creation.
4. and 5.

   ```rust
   fn main() {
       let hello = String::from("hello");
       println!("{}", shout_ref(&hello));
       println!("{}", shout(hello));

       let mut names = vec![
           String::from("Ada"),
           String::from("Maximiliane"),
           String::from("Ben"),
       ];
       let mut best = 0;
       for (i, name) in names.iter().enumerate() {
           if name.len() > names[best].len() {
               best = i;
           }
       }
       let longest = names.remove(best);
       println!("{longest} {names:?}");
   }

   fn shout(text: String) -> String {
       format!("{}!", text.to_uppercase())
   }

   fn shout_ref(text: &str) -> String {
       format!("{}!", text.to_uppercase())
   }
   ```

   ```text
   HELLO!
   HELLO!
   Maximiliane ["Ada", "Ben"]
   ```

6. `6 5`. The number was copied.
7. Lend it (`&name`), or give each round its own copy (`name.clone()`). A third: create the value inside of the loop.
8. `&list[0]` (list unchanged), `.clone()` (list unchanged, costs a copy), `remove(0)` (shorter list), `std::mem::take(&mut list[0])` (an empty text remains).
9. The `BufWriter` writes its rest when it is freed, and that is at the end of the function. Free it earlier: `drop(writer)`, an inner block, or call `writer.flush()`.
10. The first one takes the order: afterwards, you no longer have it, and it may keep it. The second only looks. Choose the second if the function does not keep the value.
11. Ask at each one: does the other side really need its own? Often `&` is enough. If the clones are cheap and the code is clear, leave them. If the function is called a million times, measure.
12. A connection is a thing in the world. Two owners would send their messages into each other's conversation, and both would close it. As with a key.

</details>

## Break-fix scenario

Time limit: 15 minutes. `./08-ownership/break.sh`, then `~/rust-labs/08-ownership-broken`.

**The message:** "It compiles and gives the right result. But for one million orders, it needs more than twice the time and memory that it should. My colleague says that it copies everything three times." Find the unnecessary copies. The output must stay the same, and in the end **no** `clone` and no `to_string` may remain in the file. (`grep -c clone src/main.rs`)

<details>
<summary>Solution</summary>

1. `count_long(orders.clone())`: the function only counts. Give it `&orders`, and change the parameter to `&Vec<String>`. (Even better is `&[String]`, which the page about slices explains.)
2. `for order in orders.clone()`: only looks. `for order in &orders`.
3. `archive.push(order.clone())` in a loop over the orders, which nobody needs afterwards: `for order in orders { archive.push(order); }`, or without a loop: `let archive = orders;`. Moving a million texts costs 24 bytes.
4. Compare before and after the repair, and build each time: `cargo build --release -q`, then `time ./target/release/ownership`.
5. How had it come to this? At each error message, the author had taken the first proposal, `help: consider cloning`. The help is right: it compiles. But it cannot know what you **want**.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? How many owners does a value have at one moment? Type the number.
= 1
~ one
! This is why it can be freed exactly once.

? `let a = vec![1, 2]; let b = a;` What is true?
- Both can be used
+ Only `b` can be used
- Only `a` can be used
! The `Vec` was moved.

? `let a = 7; let b = a;` What is true?
+ Both can be used
- Only `b` can be used
- It does not compile
! Integers are `Copy`.

? When is the text of a `String` freed?
- When the garbage collector comes
- At the end of the program
+ At the end of the scope of its owner
! The compiler inserts it there.

? Which method makes a real second copy of a `String`? Type it.
~ clone
~ clone()
~ .clone()
! With its own place in the heap.

? You give a `String` to a function with the parameter `text: String`. Where is it freed, if the function does not give it away?
+ At the end of the function
- At the end of `main`
- Never
! The parameter is the new owner.

? What does a move of a text with 1 GB cost?
- Copying 1 GB
+ Copying 24 bytes
- Nothing can be moved that is so large
! Only the note on the stack moves.

? Which of these can never be `Copy`?
- A type with two `u8`
- A `char`
+ A type that has something to give back, such as a file
! Two copies would give it back twice.

? `for x in list { }` and afterwards `list.len()` is an error. What do you write instead? Type the loop head up to the bracket: for x in ...
~ for x in &list
~ &list
~ list.iter()
~ for x in list.iter()
! Then the loop only looks.

? In which order do `let a = ...; let b = ...;` ring their bells at the end of the block?
- First a, then b
+ First b, then a
- It is random
! In reverse order, because `b` may depend on `a`.
```

## Common mistakes

- **`clone` as a reflex.** It is a good emergency exit and a bad habit.
- **Taking `String` as a parameter for a function that only looks.** `&str` is better. Then the caller can keep its text.
- **Believing that a move costs a lot.** It is as cheap as an assignment.
- **Fighting the error line by line** instead of asking who should be the owner.
- **`let _ = guard();`** The underscore keeps nothing: the value is freed **at once**, in the same line. If it should live until the end of the block, write `let _guard = guard();`. With locks, this has already cost people days.

## In production

- **Locks, transactions, spans, temporary files:** in good libraries, all of them clean up when their owner goes. A database transaction that was not confirmed is rolled back if a `?` leaves the function in the middle.
- **A connection from a pool** goes back to the pool when its owner goes. If a function holds it longer than necessary, the pool is empty for the others. Then an earlier `drop(connection)` is a real repair.
- **`Arc`** (stage 5) is for things that several threads really own together, such as the configuration.
- **Reviews:** the signature is a contract. `fn send(mail: Mail)`: gone after sending, cannot be sent twice. The compiler enforces the rule "each mail only once". No comment could do this.

## The same idea in other languages

| | Rust | Python | Go |
| --- | --- | --- | --- |
| `b = a` with a list | Move: `a` is empty | Two names for **one** list. A change with `b` is visible in `a` | Two notes for one place, can surprise you with `append` |
| Real copy | `a.clone()` | `a.copy()` | `slices.Clone(a)` |
| Freed | At the end of the owner | When the last name is gone | Sometime later |
| Close a file | By itself | `with open(...)` | `defer file.Close()` |

The Python course shows what happens with [two names for one list](/programming/python/06-lists-and-tuples/). It is one of the most frequent surprises there. In Rust, the question cannot even come up.

## Oral questions

1. *Explain ownership in three sentences, without the word "memory".* ([Three sentences](#three-sentences), the story with the key)
2. *What happens in memory with `let b = a;`, for an `i32` and for a `String`?* ([Giving away is a move](#giving-away-is-a-move), [Small values are copied](#small-values-are-copied))
3. *Which possibilities do you have if the compiler says "value used after move"?* Strong answer: borrow, clone, give back or a new design, each with its price. ([Three ways out](#three-ways-out))
4. *How are files and locks released in Rust?* ([Not only memory](#not-only-memory))
5. *Can there be memory leaks in Rust?* ([Can Rust leak nevertheless?](#can-rust-leak-nevertheless))

## Cheat sheet

| Situation | What happens |
| --- | --- |
| `let b = a;` | `Copy` type: copied. Otherwise: moved |
| `f(a)` | The same, into the parameter |
| `return a`, or `a` as the last line | Moves out to the caller |
| `for x in v` | `v` is used up. `for x in &v` only looks |
| `v.push(a)` | `a` moves into the list |
| `let x = v[0];` | Only allowed for `Copy` types |
| `a = new;` | The old value is freed at once |
| `}` | All owners of the block are freed, in reverse order |

| Want | Write |
| --- | --- |
| Only look | `f(&a)` |
| Own copy | `a.clone()` |
| Free early | `drop(a)` |
| Take out and leave something empty | `std::mem::take(&mut a)` |
| Exchange, and get the old one | `std::mem::replace(&mut a, new)` |
| Empty a list, but keep it | `v.drain(..)` |
| React to being freed | `impl Drop for T` |

## Primary sources

- [The Rust Programming Language, chapter 4.1: what is ownership](https://doc.rust-lang.org/book/ch04-01-what-is-ownership.html)
- [The Rust Reference: destructors](https://doc.rust-lang.org/reference/destructors.html), the exact order of freeing
- [Standard library: `Copy`](https://doc.rust-lang.org/std/marker/trait.Copy.html), [`Drop`](https://doc.rust-lang.org/std/ops/trait.Drop.html), [`std::mem`](https://doc.rust-lang.org/std/mem/)
- [Incident report on memory leak caused by Cloudflare parser bug](https://blog.cloudflare.com/incident-report-on-memory-leak-caused-by-cloudflare-parser-bug/)

```next
You know who has the key at each line, and why Bruna will never again lose 24 bytes when a child types no name.
But a café in which you must give away the key each time somebody only wants to **look** would be tiring. So there is a second rule. It is the reason why a whole class of faults with threads does not exist in Rust, and it fits on a sign at the door: "many may look, or one may work".
/programming/rust/09-borrowing/ | Borrowing
```
