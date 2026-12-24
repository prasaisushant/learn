---
title: Unsafe Rust
description: What unsafe really allows, which rules still apply, how to wrap it safely, and how to test it with Miri. With a small Vec of your own.
sidebar:
  label: Unsafe Rust
  order: 44
---

*Tested with Rust 1.100.1 (edition 2024) and Miri from the nightly toolchain, on Ubuntu 24.04. Time: about 110 minutes with the lab.*

```story
In the cellar of the café there is a grey metal door. "HIGH VOLTAGE. Only for trained persons" is written on it.
"Is it forbidden to open it?" asks Lena. "No", says the electrician. "Otherwise I couldn't do my work. It only means: in here, nobody protects you any more. Not the fuse, not the plastic cover. You alone have to know what you are doing."
"And how do you know that you have done it right?" He taps on a device with a red lamp. "I never believe myself. I measure."
In Rust, too, there is such a door. And such a device.
```

```guess
? Somebody writes `unsafe { ... }` around a piece of code. What does Rust stop checking in it?
- Everything: borrowing, types, lifetimes
- Borrowing and lifetimes, but the types are still checked
+ Nothing. The usual checks go on, but five additional things are allowed
! `unsafe` switches nothing off. It opens five doors that are otherwise closed. A `&mut` too many is an error also inside `unsafe`.
```

## The basics first

### Why is it needed at all?

The compiler knows what is right only as long as it can **prove** it. Some correct things it can't prove:

- "At this address there is a register of the hardware."
- "This C function gives back a valid pointer."
- "These two halves of a list do not overlap."

Somebody has to take the responsibility for that. `unsafe` means: **"Compiler, you can't check this. I have checked it."** Like a signature.

The word is a little unfortunate. It does not mean "this is dangerous", but "**I** guarantee it". "trust_me" would be more honest.

### The five additional things

Inside an `unsafe` block, you may additionally:

1. follow a raw pointer (`*const T`, `*mut T`)
2. call an `unsafe` function
3. read or write a `static mut`
4. implement an `unsafe` trait
5. read a field of a `union`

That is all. Raw pointers are the most important one:

```bash
cargo new danger -q
cd danger
```

```rust title="src/main.rs"
fn main() {
    let mut cups = 5;
    let pointer = &raw mut cups;

    println!("making a pointer is harmless: {}", !pointer.is_null());
    // SAFETY: `pointer` points to `cups`. That is still alive, and nobody else is using it.
    unsafe {
        *pointer += 1;
        println!("following it needs unsafe: {}", *pointer);
    }
    println!("{cups}");
}
```

```bash
cargo run -q
```

```text
making a pointer is harmless: true
following it needs unsafe: 6
6
```

- `&raw mut cups` makes a **raw pointer**, without a reference on the way. It is only an address: no lifetime, no borrowing, may be null, may point to nowhere.
- Making it is safe. **Following** it is not.
- `// SAFETY:` explains **why** it is right. That is a fixed custom, and Clippy can demand it.

### What happens if the guarantee is wrong?

Then the program has *undefined behaviour* (**UB**). This does not mean "it crashes". It means: **anything** may happen. It works for years. It works in debug, and not in release. It gives away passwords. The compiler relies on your word when it optimises. If the word was wrong, everything built on it falls down, often at a quite different place.

:::tip[First visit?]
Learn "The five additional things" and "A safe shell", and look at what Miri says. In years of ordinary work, many Rust programmers never write `unsafe` themselves. But you should be able to **read** it, because it is in every program, deep down in the libraries.
:::

## Why this matters

In January 2021, somebody took a close look at `smallvec`, a library that thousands of others use. When inserting several elements at once, it calculated the needed space once, and relied on what the iterator had announced about its length. But an iterator only says "**at least** so many". If more came, the function wrote beyond the edge of the buffer. From ordinary, safe code, somebody could destroy the memory (RUSTSEC-2021-0003).

The authors were experts. The code had been checked. The error was in one single sentence that nobody had written down: "There will not be more than announced". `unsafe` must never rely on something that safe code can do differently.

## Objectives

After this page you can:

- say exactly what `unsafe` allows and what it does not
- name the most important rules whose violation is UB
- build a safe type around an unsafe core
- write `SAFETY` comments that somebody can check
- find errors with Miri
- judge foreign `unsafe` code

## Prerequisites

- [Stack and heap](/programming/rust/07-stack-and-heap/), [Borrowing](/programming/rust/09-borrowing/), [Smart pointers](/programming/rust/21-smart-pointers/)
- [Atomics](/programming/rust/30-atomics/), for `Send` and `Sync`

## Mental model

```scene
title A safe shell around a dangerous core
user person 5,0.8 "Safe code" "may do anything"
api shield 38,0.8 "Public functions" "check everything"
core bolt 70,0.8 "unsafe" "10 lines"
mem chip 100,0.8 "Memory" ""
miri eye 70,2 "Miri" "watches"
user -- api
api -- core
core -- mem
miri .. core
step Safe code calls your type. It may call in any order, with any numbers. Even with malicious ones. | user>api "get(99)" orange | user
step The shell checks everything that the core relies on. Is 99 smaller than the length? No. So the answer is None. | api>user "None" green | api
step Only if all conditions are proven, the call goes on to the core. | user>api>core "get(3)" blue | core
step The core relies on it, and goes to the memory without a check. | core>mem "read" blue | mem
step Miri watches every single access in the tests, and reports each broken rule. | miri>core "allowed?" purple | miri
```

The rule about this is called **soundness**: a safe function must not lead to UB, **no matter how it is called**. If it can, the error is in the function, never in the caller.

## In depth

### The rules that still apply

Whoever writes `unsafe` promises, among other things:

| Rule | A violation |
| --- | --- |
| Only follow pointers that point to living, sufficiently large memory | Use after `drop`, beyond the edge |
| Pointers must be aligned (a `u32` at an address divisible by 4) | Reading a `u32` from the middle of a byte buffer |
| Values must be valid | A `bool` with the value 3, a `&T` that is null, a `String` that is not UTF-8 |
| Memory must be initialised before it is read | Reading a buffer that nobody has filled |
| Either one `&mut`, or any number of `&`, also if they come from raw pointers | Two `&mut` to the same place |
| No data races | Two threads, one is writing, no lock |

The fifth one surprises people who come from C. Making two `&mut` to the same place is UB, **even if you never use the second one to write**. The compiler relies on `&mut` being exclusive.

### Miri, the measuring device

Miri is an interpreter for Rust. It executes your program slowly, step by step, and knows for each byte who may use it. It is only in the nightly toolchain:

```bash norun
rustup toolchain install nightly --component miri
```

An error that does not attract attention in normal operation:

```rust title="src/main.rs"
fn main() {
    let mut cups = vec![1, 2, 3];
    let first = cups.as_ptr();
    cups.push(4);
    // Wrong! `push` may have moved the list to a larger place.
    println!("{}", unsafe { *first });
}
```

```bash
cargo run -q
```

```text title="Example run"
1
```

It even prints the **right** number! No crash, no warning. This is the most treacherous kind of UB: here, by chance, the list could grow at its old place. In another program, or next week, it can't. Now with Miri:

```bash
cargo +nightly miri run -q 2>&1 | grep -v '^$' | head -14
```

```text
error: Undefined Behavior: memory access failed: alloc299 has been freed, so this pointer is dangling
 --> src/main.rs:6:29
  |
6 |     println!("{}", unsafe { *first });
  |                             ^^^^^^ Undefined Behavior occurred here
  |
  = help: this indicates a bug in the program: it performed an invalid operation, and caused Undefined Behavior
  = help: see https://doc.rust-lang.org/nightly/reference/behavior-considered-undefined.html for further information
help: alloc299 was allocated here:
 --> src/main.rs:2:20
  |
2 |     let mut cups = vec![1, 2, 3];
  |                    ^^^^^^^^^^^^^
help: alloc299 was deallocated here:
```

Read it like every message of the compiler: **what** (a *dangling pointer*, one that points to memory given back), **where**, and further down also where the memory was allocated and where it was given back.

The second kind of error, two exclusive references:

```rust title="src/main.rs"
fn main() {
    let mut cups = 5;
    let pointer = &raw mut cups;
    // SAFETY: wrong! Both are `&mut` to the same place, and they live at the same time.
    let (a, b) = unsafe { (&mut *pointer, &mut *pointer) };
    *a += 1;
    *b += 1;
    println!("{cups}");
}
```

```bash
cargo run -q
echo "--- Miri:"
cargo +nightly miri run -q 2>&1 | grep -v '^$' | head -12
```

```text
7
--- Miri:
error: Undefined Behavior: trying to retag from <520> for Unique permission at alloc212[0x0], but that tag does not exist in the borrow stack for this location
 --> src/main.rs:5:27
  |
5 |     let (a, b) = unsafe { (&mut *pointer, &mut *pointer) };
  |                           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ Undefined Behavior occurred here
  |
  = help: this error occurs as part of retag at alloc212[0x0..0x4]
  = help: while retagging field .0
help: <520> was created by a Unique retag at offsets [0x0..0x4]
 --> src/main.rs:5:28
  |
5 |     let (a, b) = unsafe { (&mut *pointer, &mut *pointer) };
```

The rules about it are called *Stacked Borrows* or *Tree Borrows*: every reference has a ticket (*tag*). Whoever makes a new `&mut` makes the older tickets for this place invalid. Making the second reference took away the ticket of the first one. And here, both are to be used together. That is already enough, even before `*a += 1`.

Miri finds only what **really happens** in the run. So it needs tests that go to all corners. And it can hardly call foreign C code, and is about 50 times slower or more.

### A safe shell: split a list in two

`split_at_mut` gives two exclusive halves of a list. The borrow checker can't see that they do not overlap. So the standard library uses `unsafe`. Like this:

```rust title="src/main.rs"
use std::slice;

/// Splits a list into the part before `middle` and the part from `middle` on.
///
/// # Panics
/// If `middle` is larger than the length.
fn split<T>(list: &mut [T], middle: usize) -> (&mut [T], &mut [T]) {
    let length = list.len();
    assert!(middle <= length, "middle {middle}, but only {length} elements");
    let start = list.as_mut_ptr();

    // SAFETY: because of `assert!`, both parts lie inside the list: 0..middle and middle..length.
    // They do not overlap, so there are never two `&mut` to the same element.
    // Both borrow from `list` (the same lifetime), so nobody else can get at it.
    unsafe {
        (
            slice::from_raw_parts_mut(start, middle),
            slice::from_raw_parts_mut(start.add(middle), length - middle),
        )
    }
}

fn main() {
    let mut cups = [1, 2, 3, 4, 5];
    let (left, right) = split(&mut cups, 2);
    left[0] = 10;
    right[0] = 30;
    println!("{left:?} {right:?}");
}
```

```bash
cargo run -q
cargo +nightly miri run -q
```

```text
[10, 2] [30, 4, 5]
[10, 2] [30, 4, 5]
```

Look at the parts of this pattern. You will find them in every good library:

1. The function is **not** marked `unsafe`. Everybody may call it.
2. Before the `unsafe` block, **everything** is checked that it relies on.
3. The `SAFETY` comment goes through the conditions one by one.
4. The block is as small as possible.

Without the `assert!`, the function would be *unsound*: `split(&mut cups, 99)` would give a slice into foreign memory, without any `unsafe` at the caller.

### `unsafe fn`: the caller has to promise

If you can't check a condition, or if the check is too expensive, pass the duty on:

```rust title="src/main.rs"
#![warn(clippy::undocumented_unsafe_blocks, clippy::missing_safety_doc)]

struct Menu {
    prices: Vec<u32>,
}

impl Menu {
    /// The price at the place `index`, without a check.
    ///
    /// # Safety
    /// `index` must be smaller than [`Menu::len`].
    unsafe fn price_unchecked(&self, index: usize) -> u32 {
        debug_assert!(index < self.len());
        // SAFETY: the caller promises that `index` is smaller than the length.
        unsafe { *self.prices.get_unchecked(index) }
    }

    fn len(&self) -> usize {
        self.prices.len()
    }

    fn total(&self) -> u32 {
        // SAFETY: the range ends before `len`.
        (0..self.len()).map(|i| unsafe { self.price_unchecked(i) }).sum()
    }
}

fn main() {
    let menu = Menu { prices: vec![300, 380, 280] };
    println!("{}", menu.total());
}
```

```bash
cargo clippy -q
cargo run -q
```

```text
960
```

Two different things have the same name: `unsafe fn` means "**you** have to keep a condition, read `# Safety`". `unsafe { }` means "**I** have kept it". That is why since edition 2024 the block is needed also inside an `unsafe fn`: the duty of the caller and your own are two pairs of shoes.

(For this example, the unchecked access is of course nonsense: `self.prices.iter().sum()` is just as quick. See the page before.)

### `unsafe` traits: `Send` and `Sync`

`Send` means "may move to another thread", `Sync` "may be used by several at the same time". The compiler works it out for every type from its fields. A raw pointer has neither, because the compiler knows nothing about it. If you know better, you say:

```rust norun
// SAFETY: `Buffer` alone owns the memory behind the pointer, like a Vec.
unsafe impl<T: Send> Send for Buffer<T> {}
// SAFETY: with `&Buffer`, one can only read.
unsafe impl<T: Sync> Sync for Buffer<T> {}
```

Pay attention to the condition `T: Send`. Without it, somebody could carry an `Rc` into another thread, wrapped in your `Buffer`. Exactly this was forgotten in dozens of libraries, and found in 2020 with an automatic search (Rudra).

## Worked example

A small `Vec` of our own, called `Shelf`. It shows what the real one does all day, and where the dangers sit.

```rust title="src/lib.rs"
//! A list that grows, built by hand.
#![warn(clippy::undocumented_unsafe_blocks)]

use std::alloc::{self, Layout};
use std::ops::{Deref, DerefMut};
use std::ptr::{self, NonNull};

/// Invariants (what is always true, before and after every public function):
/// 1. `start` points to memory for `capacity` elements, or `capacity` is 0.
/// 2. The first `length` places are initialised, and `length <= capacity`.
/// 3. The memory belongs to this shelf alone.
pub struct Shelf<T> {
    start: NonNull<T>,
    capacity: usize,
    length: usize,
}

impl<T> Shelf<T> {
    pub const fn new() -> Self {
        assert!(size_of::<T>() != 0, "types without a size are not supported here");
        Shelf { start: NonNull::dangling(), capacity: 0, length: 0 }
    }

    pub fn push(&mut self, value: T) {
        if self.length == self.capacity {
            self.grow();
        }
        // SAFETY: after `grow`, `length < capacity`. So the place is inside our memory (1),
        // and it is not initialised (2). `write` does not drop an old value.
        unsafe { self.start.add(self.length).write(value) };
        self.length += 1;
    }

    pub fn pop(&mut self) -> Option<T> {
        self.length = self.length.checked_sub(1)?;
        // SAFETY: the place was initialised (2). Because `length` is already smaller,
        // it now counts as empty. So nobody reads or drops the value a second time.
        Some(unsafe { self.start.add(self.length).read() })
    }

    fn grow(&mut self) {
        let new = if self.capacity == 0 { 4 } else { self.capacity * 2 };
        let layout = Layout::array::<T>(new).expect("the shelf is too large");
        // SAFETY: the layout is not empty, because `T` has a size and `new` is at least 4.
        // With `realloc`, the old layout is the one with which we have allocated (1).
        let memory = unsafe {
            if self.capacity == 0 {
                alloc::alloc(layout)
            } else {
                let old = Layout::array::<T>(self.capacity).expect("it was valid before");
                alloc::realloc(self.start.as_ptr().cast(), old, layout.size())
            }
        };
        self.start = NonNull::new(memory.cast()).unwrap_or_else(|| alloc::handle_alloc_error(layout));
        self.capacity = new;
    }
}

impl<T> Default for Shelf<T> {
    fn default() -> Self {
        Self::new()
    }
}

/// With this, a shelf can do everything that a slice can: `len`, `iter`, `[i]`, `sort` ...
impl<T> Deref for Shelf<T> {
    type Target = [T];
    fn deref(&self) -> &[T] {
        // SAFETY: the first `length` places are initialised (2), and `&self` prevents changes.
        unsafe { std::slice::from_raw_parts(self.start.as_ptr(), self.length) }
    }
}

impl<T> DerefMut for Shelf<T> {
    fn deref_mut(&mut self) -> &mut [T] {
        // SAFETY: as in `deref`, and `&mut self` makes sure that we are alone.
        unsafe { std::slice::from_raw_parts_mut(self.start.as_ptr(), self.length) }
    }
}

impl<T> Drop for Shelf<T> {
    fn drop(&mut self) {
        if self.capacity == 0 {
            return;
        }
        let layout = Layout::array::<T>(self.capacity).expect("it was valid before");
        // SAFETY: first drop the initialised elements, each exactly once,
        // then give the memory back with the layout with which we fetched it.
        unsafe {
            ptr::drop_in_place(&raw mut **self);
            alloc::dealloc(self.start.as_ptr().cast(), layout);
        }
    }
}

// SAFETY: the shelf owns its elements alone (3), like a Vec.
unsafe impl<T: Send> Send for Shelf<T> {}
// SAFETY: with `&Shelf`, only reading is possible.
unsafe impl<T: Sync> Sync for Shelf<T> {}

#[cfg(test)]
mod tests {
    use super::*;
    use std::rc::Rc;

    #[test]
    fn grows_and_shrinks() {
        let mut shelf = Shelf::new();
        for n in 0..100 {
            shelf.push(n.to_string());
        }
        assert_eq!(shelf.len(), 100);
        assert_eq!(shelf[42], "42");
        assert_eq!(shelf.pop().as_deref(), Some("99"));
        shelf.sort();
        assert_eq!(shelf[1], "1");
    }

    #[test]
    fn everything_is_dropped_exactly_once() {
        let cup = Rc::new(());
        let mut shelf = Shelf::new();
        for _ in 0..10 {
            shelf.push(Rc::clone(&cup));
        }
        drop(shelf.pop());
        assert_eq!(Rc::strong_count(&cup), 10);
        drop(shelf);
        assert_eq!(Rc::strong_count(&cup), 1);
    }

    #[test]
    fn an_empty_one_is_fine() {
        let mut shelf = Shelf::<u8>::new();
        assert_eq!(shelf.pop(), None);
        assert!(shelf.is_empty());
    }
}
```

```bash
rm src/main.rs
cargo clippy -q --all-targets
cargo test -q 2>&1 | grep 'test result' | head -1
cargo +nightly miri test -q 2>&1 | grep -E 'test result|error' | head -1
```

```text title="Example run"
test result: ok. 3 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
test result: ok. 3 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.96s
```

What is worth looking at:

- **The invariants stand at the type**, numbered. Every `SAFETY` comment refers to them. So a checker can go through them one by one.
- **The danger is not only in the `unsafe` blocks.** `self.length += 1` is safe code. But if somebody writes `+= 2` there, `deref` reads foreign memory. That is why the fields are private: **the border of `unsafe` is the module**, not the block.
- **`pop` first makes `length` smaller, then reads.** `read` copies the bytes, and the old place still contains them. If it still counted as filled, the value would be dropped twice.
- **`write` instead of `=`.** `*place = value` would first drop the "old value". But there is none, only garbage.

Now a test of the measuring device: does Miri find it if we break something? We make `pop` forget to shorten the list:

```bash
cp src/lib.rs lib.rs.good
sed -i 's/self.length = self.length.checked_sub(1)?;/self.length.checked_sub(1)?;/; s/Some(unsafe { self.start.add(self.length).read() })/Some(unsafe { self.start.add(self.length - 1).read() })/' src/lib.rs
cargo +nightly miri test -q everything 2>&1 | grep -E '^error' | head -2
mv lib.rs.good src/lib.rs
cd ..
```

```text title="Example run"
error: Undefined Behavior: constructing invalid value of type &std::rc::RcInner<()>: encountered a dangling reference (use-after-free)
error: aborting due to 1 previous error
```

**What you should remember:** `unsafe` is a signature under a sentence. Write the sentence down. Keep the block small and the module closed. Let Miri measure. And ask first whether it can be done without.

## Demo lab

1. `./44-unsafe-rust/setup.sh`, then `cd ~/rust-labs/44-unsafe-rust`.
2. You build a **ring buffer** with a fixed size, as it is used in drivers and queues: `push_back`, `pop_front`, `iter`, `Drop`. `src/lib.rs` contains the type, the invariants and the signatures.
3. The tests must be green, first with `cargo test`, then with `cargo +nightly miri test`.
4. Every `unsafe` block gets a `SAFETY` comment (`cargo clippy` demands it).
5. Compare with the solution, then `./44-unsafe-rust/teardown.sh`.

## Exercises

**Recall**

1. Name the five things that `unsafe` additionally allows.
2. What does undefined behaviour mean?
3. What is the difference between `unsafe fn` and an `unsafe` block?

**Apply**

4. Write `fn first_and_last<T>(list: &mut [T]) -> Option<(&mut T, &mut T)>`, without `unsafe`. (Hint: patterns for slices.)
5. Write a `SAFETY` comment for `unsafe { String::from_utf8_unchecked(bytes) }`, when `bytes` contains only digits.
6. With which command do you find all `unsafe` blocks in your program, and what do you do if there are to be none?

**Troubleshoot**

7. A program works in debug. In release, it gives wrong numbers now and then. In it, there is one `unsafe` block. What do you do?
8. In a review, you see: `// SAFETY: this is fast`. What do you answer?
9. `pub fn get(&self, i: usize) -> &T { unsafe { self.data.get_unchecked(i) } }`. What is wrong with it, although it "has never crashed"?

**Design**

10. When is `unsafe` justified? Give three good reasons and one bad one.
11. How do you check a foreign crate with much `unsafe`, before you use it?
12. You want to build a list in which every element knows its predecessor and successor. Which ways are there without `unsafe`?

<details>
<summary>Solutions</summary>

1. Follow raw pointers, call unsafe functions, use `static mut`, implement unsafe traits, read fields of a union.
2. The program has violated a rule that the compiler relies on. Everything may happen, also something that looks right, and at a different place.
3. `unsafe fn`: the caller has to keep a condition. The block: the author confirms that all conditions in it are met.
4. `match list { [first, .., last] => Some((first, last)), _ => None }`. A pattern shows the compiler that the two are different elements.
5. `// SAFETY: all bytes are ASCII digits (checked above with is_ascii_digit), and ASCII is always valid UTF-8.`
6. `command grep -rn "unsafe" src`. With `#![forbid(unsafe_code)]` at the top of `lib.rs`, every one becomes an error, and nobody can switch it off again below.
7. Suspect UB. Write a test that goes through this place, and run it with Miri. Release only makes visible what was already wrong.
8. That is a reason for wanting it, but no reason why it is **right**. Which conditions does the called function have, and why is each of them met here?
9. It is *unsound*: safe code can call `get(99)` and read foreign memory. Either check, or mark it `unsafe fn` with `# Safety`.
10. Good: calling C or the operating system, hardware, a data structure that the borrow checker can't express. Also a measured, important gain in speed. Bad: "The borrow checker is annoying."
11. Are there `SAFETY` comments? Does Miri run in its CI? Are there entries at RustSec? Who uses it? And is there one without `unsafe`?
12. `Rc<RefCell<…>>` with `Weak` backwards. Or all elements in one `Vec`, and the neighbours as numbers (indexes). The second one is usually simpler and quicker.

</details>

## Break-fix scenario

Time limit: 25 minutes. `./44-unsafe-rust/break.sh`, then `~/rust-labs/44-unsafe-rust-broken`.

**The message:** "Our queue for orders has run for months. Since we also send names (`String`) through it instead of numbers, the program sometimes ends with `free(): double free detected`."

<details>
<summary>Solution</summary>

1. The test with numbers is green, even now. The test that counts with `Rc` is red. So something is dropped wrongly: numbers do not have to be cleaned up.
2. `cargo +nightly miri test` names even the place: `memory leaked: alloc..., allocated here`.
3. **First fault:** on a full ring, `push_back` overwrites the oldest value with `write`. `write` does not drop the old one, so it leaks: 7 instead of 5. Repair: fetch the oldest one with `pop_front` first, and drop it.
4. Now the test crashes completely, and Miri reports `dangling reference (use-after-free)`. **Second fault:** `clear` drops all elements, but does not set `length` to 0. So `Drop` drops them a second time. Repair: set `length` to 0 **before** dropping. Then, even with a panic in the middle, nothing happens twice (at worst, something leaks).
5. **Third fault:** `unsafe impl<T> Send` without `T: Send`. No test finds this one, only reading. The comment above it says why somebody **wanted** it, not why it is right. Repair: the condition.
6. Lesson: test `unsafe` containers with types that count (`Rc`, `String`), not with numbers. And always run Miri.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 8 of 10. Explain any wrong answer to yourself before you continue.

```quiz
? What does an unsafe block switch off?
- The borrow checker
- The check of the types
+ Nothing, it only allows five additional things
! Everything else is checked as usual.

? Which comment belongs above every unsafe block?
= SAFETY | // SAFETY: | SAFETY: | // SAFETY
! With the reason why every condition is met.

? A program with undefined behaviour ...
- always crashes
- is always slower
+ may do anything, also seem to work
! That is what makes it dangerous.

? What may safe code do with your type?
+ Call its functions in any order with any values, without UB
- Only what the documentation describes
- Only what the tests check
! If safe code can cause UB, your type is unsound.

? Which tool executes the tests step by step and finds broken rules?
= miri | Miri | cargo miri
! It is part of the nightly toolchain.

? Making a raw pointer is ...
+ safe, only following it needs unsafe
- always unsafe
- not possible in Rust
! An address alone does no harm.

? Which method puts a value into memory that is not initialised, without dropping an "old" value?
= write | ptr::write | .write()
! An assignment with = would first drop the garbage.

? Why are the fields of a type like Vec private?
- Because of the speed
+ Safe code could otherwise break the invariants that unsafe relies on
- Because raw pointers must not be public
! The border of unsafe is the module.

? unsafe impl Send for Buffer of T: which condition is needed?
= T: Send | Send
! Otherwise one could smuggle an Rc into another thread.

? With which lint attribute do you prohibit unsafe code in the whole crate?
- deny(danger)
+ forbid(unsafe_code)
- no_unsafe
! forbid can't be switched off again further down.
```

## Common mistakes

| Mistake | Effect | Better |
| --- | --- | --- |
| `unsafe` to calm the borrow checker | UB | Another structure, indexes, `split_at_mut` |
| No condition checked in a safe function | Unsound | `assert!` or `unsafe fn` |
| `mem::transmute` between types | Invalid values, wrong lifetimes | `from_ne_bytes`, `as`, the crate `zerocopy` |
| A block of 40 lines | Nobody knows which line needs it | One operation per block |
| `static mut` | Data races | `static` with an atomic, `Mutex` or `OnceLock` |
| Tested only with numbers | `Drop` errors stay hidden | `Rc`, `String`, Miri |

## In production

- `#![forbid(unsafe_code)]` in every crate that does not need it. That is most of them.
- Where it is needed: a separate small crate for it, Miri in CI, and a second pair of eyes for each change.
- `cargo geiger` counts `unsafe` in the dependencies. The number says nothing about good or bad. But it says where to look.
- For code that is called with foreign data, additionally fuzzing with the AddressSanitizer: `cargo fuzz` does both, see [Testing](/programming/rust/24-testing/).

## The same idea in other languages

| | Rust | [Go](/programming/go/39-cgo-and-unsafe/) | C |
| --- | --- | --- | --- |
| Raw pointers | `*mut T`, only with `unsafe` | `unsafe.Pointer` | Every pointer |
| What is marked | Every place | The import of `unsafe` | Nothing |
| Checking device | Miri, sanitizers | `-race`, `go vet` | Valgrind, sanitizers |
| Who is responsible | The author of the block | The author of the package | Everybody, everywhere |

The gain of Rust is not that there is no danger. It is that you know **where** it is. In a C program with a million lines, a million lines are suspicious. In a Rust program, perhaps a thousand.

## Oral questions

1. What does `unsafe` mean, and what does it not mean? (See [The basics first](#the-basics-first).)
2. Explain "soundness" with an example. ([Mental model](#mental-model), [A safe shell](#a-safe-shell-split-a-list-in-two))
3. Which rules must `unsafe` code keep? ([The rules that still apply](#the-rules-that-still-apply))
4. What can Miri do, and what can't it do? ([Miri, the measuring device](#miri-the-measuring-device))
5. Why is it not enough to check only the lines inside the `unsafe` blocks? ([Worked example](#worked-example))

## Cheat sheet

```rust norun
let p: *const T = &raw const x;      // a pointer, without a reference
let p: *mut T = &raw mut x;
unsafe { p.read() }                  // copies the bytes out
unsafe { p.write(value) }            // without dropping the old one
unsafe { p.add(3) }                  // 3 elements further
unsafe { &*p }                       // a reference out of it. All rules for & apply
NonNull<T>                           // *mut T that is never null. Option of it costs nothing
MaybeUninit<T>                       // memory that is perhaps not initialised
UnsafeCell<T>                        // the only legal way to change something through &T
```

```bash norun
cargo +nightly miri test
cargo +nightly miri run
RUSTFLAGS=-Zsanitizer=address cargo +nightly test --target x86_64-unknown-linux-gnu
```

## Primary sources

- [The Rust Reference: behaviour considered undefined](https://doc.rust-lang.org/reference/behavior-considered-undefined.html)
- [The Rustonomicon](https://doc.rust-lang.org/nomicon/), with a complete `Vec`
- [Miri](https://github.com/rust-lang/miri)
- [RUSTSEC-2021-0003: smallvec](https://rustsec.org/advisories/RUSTSEC-2021-0003.html)
- [Ralf Jung: Undefined behavior deserves a better reputation](https://www.ralfj.de/blog/2021/11/18/ub-good-idea.html)

```next
win You have opened the grey door, measured, and closed it again. And you have built your own `Vec`, that passes the strictest check there is.
hook Behind the door there is an old acquaintance: the C program by "R.". Two hundred lines in it still do something that nobody understands, and that nobody dares to write again. What if Lena did not have to? What if she could simply call them?
/programming/rust/45-working-with-c/ | Working with C
```
