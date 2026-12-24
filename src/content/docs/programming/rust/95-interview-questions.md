---
title: Interview questions
description: Rust interview questions from basic to advanced, each with a short answer, the details, and the question that often comes next.
sidebar:
  label: Interview questions
  order: 95
---

*For Rust 1.100, edition 2024. Everything here is taught in the lessons, and each answer has a link to its lesson.*

These are 97 questions that people ask in interviews for work with Rust: for developers, for systems programmers, and for platform engineers who write tools and services. The answers are closed, so that you can try first.

```cards
person | 1. Say it aloud | Read the question, and answer as if somebody sat in front of you. Knowing it and saying it are two different things.
eye | 2. Compare | Open the block. "Short answer" is what you can say in 30 seconds.
book | 3. Go deeper | Read the details, and open the lesson if something is new.
clock | 4. Come back | Mark the questions that you missed, and try them again after some days.
```

**What does a good answer look like?** First one clear sentence that answers the question. Then the reason, or how you would check it. Then one trap or one experience of your own. And then stop talking, and let the other person ask.

```story
There is a glass of water on the table, and a friendly face behind it. "So, tell me about ownership."
Lena would like to say everything at once: the stack, the heap, `Drop`, `Send`. Instead, she thinks of a key. "Each value has exactly one owner", she says. "Like the café: one person locks up in the evening. If you give away the key, you can't lock up any more, and nobody locks up twice."
The friendly face writes something down. "And if two people need to get in?" "Then I lend it. Many may look at the same time. But only one may rearrange, and only if nobody is looking."
"Why?" Lena smiles. She remembers a list that moved while somebody was still pointing at it.
```

| Topic | Questions | Basic | Intermediate | Advanced |
| --- | --- | --- | --- | --- |
| [The language](#the-language) | 14 | 8 | 6 | 0 |
| [Ownership, borrowing, lifetimes](#ownership-borrowing-lifetimes) | 10 | 3 | 6 | 1 |
| [Traits, generics, macros](#traits-generics-macros) | 9 | 1 | 7 | 1 |
| [Tests and tools](#tests-and-tools) | 6 | 2 | 4 | 0 |
| [Threads and async](#threads-and-async) | 12 | 3 | 6 | 3 |
| [Services and data](#services-and-data) | 8 | 0 | 8 | 0 |
| [Performance, unsafe, C](#performance-unsafe-c) | 7 | 0 | 5 | 2 |
| [Linux and small devices](#linux-and-small-devices) | 6 | 0 | 4 | 2 |
| [Complex systems](#complex-systems) | 9 | 0 | 4 | 5 |
| [What is wrong here?](#what-is-wrong-here) | 6 | 0 | 4 | 2 |
| [Scenarios: what do you do?](#scenarios-what-do-you-do) | 7 | 0 | 5 | 2 |
| [How you work](#how-you-work) | 3 | 1 | 2 | 0 |

After the questions, go on with the [interview tasks](/programming/rust/96-interview-tasks/). There, you write and repair code yourself.

## The language

<details>
<summary><strong>Basic</strong> · What kind of language is Rust, and what is it good for?</summary>

**Short answer.** Rust is compiled to machine code, has static types, and manages memory without a garbage collector. It is as fast as C and C++, but the compiler rules out whole classes of faults, such as use after free and data races.

**Go deeper.** Good places: programs that run for years without a pause (proxies, databases, agents on each server), small devices, libraries for other languages, command-line tools that start at once. Weaker places: small scripts, quick trials with data, and teams that have no time to learn. The price is paid while writing and compiling, not while running. See [Debug and release](/programming/rust/01-first-program/#debug-and-release).

**They may ask next.** *Name three known programs in Rust.* ripgrep, the micro virtual machine Firecracker, and Cloudflare's proxy Pingora. There is also Rust code in the Linux kernel.

</details>

<details>
<summary><strong>Basic</strong> · What is the difference between <code>String</code> and <code>&amp;str</code>?</summary>

**Short answer.** `String` owns its text in the heap and can grow. `&str` is only a view of text that belongs to somebody else: an address and a length.

**Go deeper.** For parameters, take `&str`: a `&String` is converted automatically, and a fixed text `"latte"` fits as well. As a result, and in structs, mostly take `String`, because then nobody has to think about how long the original lives. See [The same for text](/programming/rust/10-strings-and-slices/#the-same-for-text-str).

**They may ask next.** *Why is there no `text[0]`?* Because a letter can have one to four bytes in UTF-8. So Rust asks you to say what you want: `bytes()`, `chars()`, or a range with `get(0..3)`.

</details>

<details>
<summary><strong>Basic</strong> · What happens when a number becomes too large?</summary>

**Short answer.** In a debug build the program panics. In a release build it wraps around: 255 plus 1 in a `u8` becomes 0.

**Go deeper.** For places where it matters, say what you want: `checked_add` gives an `Option`, `saturating_add` stops at the limit, `wrapping_add` wraps on purpose. With `overflow-checks = true` in the release profile, the panic stays there too. See [When a number does not fit](/programming/rust/02-values-and-types/#when-a-number-does-not-fit).

**They may ask next.** *And what does `300_i32 as u8` do?* It cuts off silently and gives 44. `u8::try_from(300)` gives an error instead.

</details>

<details>
<summary><strong>Basic</strong> · What is an enum in Rust, and how does it differ from an enum in C?</summary>

**Short answer.** A value that is exactly one of several variants, and each variant can carry its own data. In C, an enum is only a number with a name.

**Go deeper.** Together with `match`, this is one of the greatest strengths of the language: the compiler demands that each variant is dealt with. If a new one is added, it shows all places that have to think about it. `Option` and `Result` are ordinary enums. See [Variants with luggage](/programming/rust/14-enums/#variants-with-luggage).

**They may ask next.** *How much memory does an enum need?* As much as its largest variant, plus mostly a small tag. For `Option<Box<T>>` not even that, because the address 0 is used for `None`.

</details>

<details>
<summary><strong>Basic</strong> · Why does Rust have no null?</summary>

**Short answer.** Because "perhaps there is nothing" stands in the type: `Option<T>`. You cannot use the value before you have asked whether it is there.

**Go deeper.** In other languages, each reference can be null, and forgetting the check becomes visible only while running. Here, `T` and `Option<T>` are different types. Usual tools: `match`, `if let`, `let else`, `?`, `unwrap_or`, `map`. See [You already know one: Option](/programming/rust/14-enums/#you-already-know-one-option).

**They may ask next.** *When is `unwrap` acceptable?* In tests, in examples, and where a reason in the code guarantees it. Then rather `expect("why this cannot happen")`.

</details>

<details>
<summary><strong>Basic</strong> · How does error handling work in Rust?</summary>

**Short answer.** Functions that can fail return `Result<T, E>`. The question mark takes out the value, or returns the error to the caller at once. Exceptions do not exist.

**Go deeper.** `?` also converts the error with `From` into the error type of the function. So one can see each place where something can fail, by one character. `panic!` is for broken promises inside the program, not for missing files. See [What ? does exactly](/programming/rust/15-errors/#what--does-exactly).

**They may ask next.** *Can you use `?` in `main`?* Yes, if `main` returns a `Result`. An error gives exit code 1.

</details>

<details>
<summary><strong>Intermediate</strong> · When do you use <code>thiserror</code>, and when <code>anyhow</code>?</summary>

**Short answer.** `thiserror` for libraries: callers get an enum and can react to each case. `anyhow` for programs: one error type for everything, with context for people.

**Go deeper.** The question behind it: does somebody need to **distinguish** the errors, or only **read** them? With `anyhow`, add a sentence at every layer: `.with_context(|| format!("reading {path}"))`. With `thiserror`, `#[from]` writes the conversions, and `#[source]` keeps the chain of causes. See [anyhow: for programs](/programming/rust/15-errors/#anyhow-for-programs).

**They may ask next.** *What do you lose if a library returns `anyhow::Error`?* Callers can only guess with `downcast_ref`, and it is no longer visible what can go wrong.

</details>

<details>
<summary><strong>Basic</strong> · What is the difference between <code>Vec&lt;T&gt;</code>, <code>[T; N]</code> and <code>&amp;[T]</code>?</summary>

**Short answer.** `[T; N]` is an array with a fixed length, lying directly in the variable. `Vec<T>` lies in the heap and can grow. `&[T]` is a view of a part of either.

**Go deeper.** So take `&[T]` for reading parameters, it fits both. A `Vec` is three words: address, length, capacity. If the capacity is not enough, it allocates a larger place and moves everything. `Vec::with_capacity` saves this when the number is known. See [A view of a part](/programming/rust/10-strings-and-slices/#a-view-of-a-part-the-slice).

**They may ask next.** *What happens at `list[10]` if there are only 5?* A panic, never foreign memory. `list.get(10)` gives `None`.

</details>

<details>
<summary><strong>Intermediate</strong> · What does <code>match</code> on a reference do, and what are binding modes?</summary>

**Short answer.** If you match on a `&Option<String>`, the names in the pattern automatically become references. So nothing is moved out.

**Go deeper.** That is why `match &self.name { Some(n) => .. }` works, and `match self.name { Some(n) => .. }` behind `&self` fails with E0507: it would move the text out of something that is only borrowed. Other ways out: `as_ref()`, `as_deref()`, or `take()` with `&mut`. See [An enum in a borrowed place](/programming/rust/14-enums/#an-enum-in-a-borrowed-place).

**They may ask next.** *What does `Option::take` do?* It takes the value out and leaves `None` in its place. This is allowed behind `&mut`, because the place stays filled.

</details>

<details>
<summary><strong>Basic</strong> · What do <code>derive</code>, <code>Debug</code> and <code>Display</code> mean?</summary>

**Short answer.** `#[derive(..)]` lets the compiler write the code for common abilities. `Debug` is the output for programmers (`{:?}`), `Display` is the one for people (`{}`), and you always write it yourself.

**Go deeper.** Usual ones: `Debug`, `Clone`, `PartialEq`, `Eq`, `Hash`, `Default`. Give nearly every public type `Debug`, otherwise users cannot use it in `assert_eq!`. Careful with secrets: a password should not have a derived `Debug`. See [What derive can do](/programming/rust/11-structs/#what-derive-can-do).

**They may ask next.** *What does `Default` do?* It gives a starting value for each field. With `..Default::default()` you set only the interesting ones.

</details>

<details>
<summary><strong>Intermediate</strong> · What are iterators, and why are they called lazy?</summary>

**Short answer.** An iterator gives the next element on request. Stations such as `map` and `filter` only remember what to do. Work begins only when a consumer such as `collect`, `sum` or a `for` loop asks.

**Go deeper.** So there is no list in between, and `take(5)` of an endless one works. The compiler makes one single loop out of the chain, so it is as fast as one written by hand, sometimes faster, because the checks of the index are left out. See [Lazy](/programming/rust/20-iterators/#lazy-nothing-happens-by-itself).

**They may ask next.** *What is the difference between `iter`, `iter_mut` and `into_iter`?* They give `&T`, `&mut T` and `T`. The last one uses up the collection.

</details>

<details>
<summary><strong>Intermediate</strong> · What is <code>Cow</code>?</summary>

**Short answer.** An enum that contains either something borrowed or something owned. It is for functions that mostly pass the input on unchanged, and only sometimes have to build something new.

**Go deeper.** Example: replace special characters. If there are none, `Cow::Borrowed(input)` costs nothing. serde uses it with `#[serde(borrow)]` for texts with and without escapes. See [Cow](/programming/rust/21-smart-pointers/#cow-copy-only-if-necessary).

**They may ask next.** *What does `to_mut` do?* It makes a copy the first time you want to change something. After that it is owned.

</details>

<details>
<summary><strong>Intermediate</strong> · How do modules, crates and packages relate?</summary>

**Short answer.** A module groups code inside a crate. A crate is what the compiler builds in one go: a library or a program. A package is a folder with `Cargo.toml`, with at most one library and any number of programs.

**Go deeper.** Everything is private at first. `pub` opens, `pub(crate)` opens within the crate only. Several packages with one common `Cargo.lock` and `target` form a workspace. See [A library and a program](/programming/rust/23-modules/#a-library-and-a-program).

**They may ask next.** *What do you gain from many small crates?* Only changed ones are built again, in parallel, and the borders are real: circles are not possible.

</details>

<details>
<summary><strong>Intermediate</strong> · What does <code>cargo add foo@1.4</code> allow, and what does the lock file do?</summary>

**Short answer.** `"1.4"` means: at least 1.4.0, but below 2.0.0. `Cargo.lock` holds the exact versions that were chosen, with their checksums.

**Go deeper.** With 0.x, the second number counts as the large one: `"0.4"` allows 0.4.9, but not 0.5. For programs, the lock file belongs in Git, and the pipeline builds with `--locked`. `cargo update` moves on within the allowed limits. See [Version numbers](/programming/rust/23-modules/#version-numbers).

**They may ask next.** *Can two versions of the same crate be in one program?* Yes, if they are not compatible, such as 1.x and 2.x. Their types are then different types, which leads to confusing errors. `cargo tree -d` shows them.

</details>

## Ownership, borrowing, lifetimes

<details>
<summary><strong>Basic</strong> · What is ownership?</summary>

**Short answer.** Each value has exactly one owner. There can be only one at a time. When the owner goes out of scope, the value is cleared away.

**Go deeper.** That replaces `free` and the garbage collector: the compiler knows the place at which something has to be freed, and writes it in there. It also applies to files, locks and connections, not only to memory. See [Three sentences](/programming/rust/08-ownership/#three-sentences).

**They may ask next.** *What is a move?* Handing the value to a new owner. Only the few bytes of the handle are copied, and the old name can no longer be used.

</details>

<details>
<summary><strong>Basic</strong> · What are the rules of borrowing?</summary>

**Short answer.** At one time, there may be either any number of `&T` for reading, or exactly one `&mut T` for changing. And a reference must not live longer than its value.

**Go deeper.** "Shared or changeable, never both." This prevents changing a list while somebody walks through it, and data races between threads. A loan ends at its last use, not at the end of the block. See [The sign on the wall](/programming/rust/09-borrowing/#the-sign-on-the-wall).

**They may ask next.** *Why is it a fault to push to a `Vec` while holding a reference to its first element?* The list may move to a new place while growing, and the reference would point to freed memory. In C++ this compiles.

</details>

<details>
<summary><strong>Basic</strong> · What is the difference between <code>Copy</code> and <code>Clone</code>?</summary>

**Short answer.** `Copy` happens by itself when assigning, by simply copying the bytes. `Clone` is an explicit call and may be expensive.

**Go deeper.** Numbers, `bool`, `char` and `&T` are `Copy`. `String` and `Vec` are not, otherwise two owners would free the same place. A type with `Drop` can never be `Copy`. See [Small values are copied](/programming/rust/08-ownership/#small-values-are-copied).

**They may ask next.** *What does `Rc::clone` copy?* Only the pointer. It counts up the number of owners.

</details>

<details>
<summary><strong>Intermediate</strong> · What is a lifetime, and what does <code>'a</code> in a function mean?</summary>

**Short answer.** A lifetime is the section of the program in which a reference is valid. `'a` in a signature says how the inputs and the output hang together: "the result lives at most as long as this input".

**Go deeper.** The note changes nothing about how long something lives. It is only a statement that the compiler checks, both inside the function and at every call. Mostly the compiler fills it in by itself, for example when there is only one reference as input. See [What the compiler wants to know](/programming/rust/12-lifetimes/#what-the-compiler-wants-to-know).

**They may ask next.** *When must you write it?* With several reference inputs and a reference as the result, and in structs that contain references.

</details>

<details>
<summary><strong>Intermediate</strong> · What does <code>'static</code> mean?</summary>

**Short answer.** As `&'static T`: valid until the end of the program, such as a fixed text. As a condition `T: 'static`: the type contains no borrowed things that could expire.

**Go deeper.** The second one is met by a `String` as well, although it is cleared away soon. `thread::spawn` and `tokio::spawn` demand it because nobody knows how long the task runs. Way out: `move`, `Arc`, or `thread::scope`. See ['static](/programming/rust/12-lifetimes/#static).

**They may ask next.** *So does `T: 'static` mean that the value lives for ever?* No. It means that you may keep it for as long as you want.

</details>

<details>
<summary><strong>Intermediate</strong> · The borrow checker complains. How do you proceed?</summary>

**Short answer.** Read which two uses are in conflict, and where the first one is used last. Then: let the loan end sooner, borrow less, or change the order.

**Go deeper.** Usual repairs from cheap to expensive: put the value into a variable first, borrow single fields instead of `self`, use `entry`, `take` or `mem::replace`, work with an index, collect first and change afterwards. `clone` is fine where it does not cost anything noticeable, but not as the first reflex. See [Four steps](/programming/rust/13-borrow-checker/#four-steps).

**They may ask next.** *Name an error that is really a design error.* Structs that point at each other in a circle. Better: all in one `Vec`, and connections as numbers.

</details>

<details>
<summary><strong>Intermediate</strong> · What are <code>Rc</code>, <code>RefCell</code> and <code>Weak</code> for?</summary>

**Short answer.** `Rc` gives several owners in one thread. `RefCell` moves the borrowing rules to run time, so that you can change behind a shared reference. `Weak` points without owning, against circles.

**Go deeper.** `RefCell` panics if you break the rule while running, so keep the guard short. Between threads: `Arc` instead of `Rc`, and `Mutex` instead of `RefCell`. See [Which one do I take?](/programming/rust/21-smart-pointers/#which-one-do-i-take).

**They may ask next.** *Can Rust leak memory?* Yes, for example two `Rc` pointing at each other, or `Box::leak`. This is regarded as safe, because nothing reads wrong memory.

</details>

<details>
<summary><strong>Intermediate</strong> · What is interior mutability?</summary>

**Short answer.** Changing something through a `&T`. This is allowed only through types that ensure the rules in another way: `Cell` by copying, `RefCell` by counting, `Mutex` by a lock, atomics by the processor.

**Go deeper.** All of them are built on `UnsafeCell`, the only type for which the compiler accepts changes behind `&`. Typical use: a cache inside an object that is only readable from outside. See [RefCell](/programming/rust/21-smart-pointers/#change-behind-a-shared-reference-refcell).

**They may ask next.** *Why is `RefCell` not `Sync`?* Its counter is an ordinary number. Two threads could both see "free" at the same moment.

</details>

<details>
<summary><strong>Intermediate</strong> · When is <code>Drop</code> called, and in which order?</summary>

**Short answer.** At the end of the scope, in the reverse order of creation. The fields of a struct are cleared in the order in which they are written down.

**Go deeper.** Earlier: `drop(value)`. Not at all: after a move the new owner does it. If `panic = "abort"` is set, or with `process::exit`, nothing runs. So never rely on `Drop` for something that must be in the database. See [Drop](/programming/rust/21-smart-pointers/#drop-tidy-up-at-the-end).

**They may ask next.** *What is this pattern called?* RAII. Examples: `File` closes itself, `MutexGuard` unlocks itself.

</details>

<details>
<summary><strong>Advanced</strong> · Why can't a struct contain a reference to its own field?</summary>

**Short answer.** Because each value may be moved. After the move, the reference would point to the old place.

**Go deeper.** Ways out: store positions (`Range<usize>`) instead of references, separate the owner and the view into two structs, or `Pin` with a crate such as `ouroboros`. Futures of `async fn` are exactly such structures, which is why they need `Pin`. See [The struct that contains itself](/programming/rust/12-lifetimes/#the-struct-that-contains-itself).

**They may ask next.** *What does `Pin` promise?* That the value stays at its place until it is cleared away. For most types (`Unpin`), this means nothing.

</details>

## Traits, generics, macros

<details>
<summary><strong>Basic</strong> · What is a trait?</summary>

**Short answer.** A description of an ability: a list of functions that a type must have. Like an interface, but you can also give it to foreign types, and it can contain finished methods.

**Go deeper.** Rust has no inheritance. You compose instead: small traits, and structs that contain others. `#[derive]` and `impl Trait for Type` are always explicit, unlike in Go. See [An ability with a name](/programming/rust/17-traits/#an-ability-with-a-name).

**They may ask next.** *What is the orphan rule?* Either the trait or the type must be from your own crate. Otherwise two crates could contradict each other. The way around is a newtype.

</details>

<details>
<summary><strong>Intermediate</strong> · Generics or <code>dyn Trait</code>?</summary>

**Short answer.** With generics, the compiler builds a version of its own for each type: fast, but more code and longer build times. With `dyn`, there is one version, and the right function is looked up in a table while running.

**Go deeper.** Rule of thumb: generics by default. `dyn` for lists with different types, for plugins, and at large seams to save build time. An enum if all variants are known: that is often the simplest. The call through `dyn` costs around a nanosecond, but it prevents inlining. See [Enum, generic or dyn?](/programming/rust/18-trait-objects/#enum-generic-or-dyn).

**They may ask next.** *How large is a `&dyn Trait`?* Two words: a pointer to the value and one to the table (vtable).

</details>

<details>
<summary><strong>Intermediate</strong> · When can a trait not be used as <code>dyn</code>?</summary>

**Short answer.** When the table could not contain its functions: for generic methods, for methods that return `Self`, or without `self`.

**Go deeper.** With `where Self: Sized`, single methods can be taken out, and then the rest works. `Iterator` does it like this. An `async fn` in a trait is not possible with `dyn` directly either; there one returns a `Pin<Box<dyn Future>>`, or uses the crate `async-trait`. See [Not every trait can be dyn](/programming/rust/18-trait-objects/#not-every-trait-can-be-dyn).

**They may ask next.** *Why is `Clone` not possible as `dyn`?* `clone` returns `Self`, whose size is unknown here.

</details>

<details>
<summary><strong>Intermediate</strong> · Associated type or generic parameter: what is the difference?</summary>

**Short answer.** With an associated type, there is only one implementation per type: `Iterator` has exactly one `Item`. With a generic parameter there can be many: `From<u8>` and `From<&str>` for the same type.

**Go deeper.** Ask: "May the caller choose, or is it a consequence of the type?" Associated types also make signatures shorter, because nobody has to name them. See [Associated types](/programming/rust/17-traits/#associated-types).

**They may ask next.** *Why implement `From` and not `Into`?* `Into` comes for free with it.

</details>

<details>
<summary><strong>Intermediate</strong> · What does "zero-cost abstraction" mean? Give an example.</summary>

**Short answer.** What you don't use costs nothing, and what you do use, you could not write better by hand. Chains of iterators, newtypes and generics disappear when compiling.

**Go deeper.** `struct Cents(u32)` is exactly as large as a `u32`. But the build time is paid for, and in debug builds the abstractions are still there and slow. So measure only with `--release`. See [Is it quick?](/programming/rust/20-iterators/#is-it-quick).

**They may ask next.** *Name an abstraction that does cost something.* `dyn` calls, `Arc` (counting), bounds checks where the compiler cannot prove them away.

</details>

<details>
<summary><strong>Intermediate</strong> · What do <code>Send</code> and <code>Sync</code> mean?</summary>

**Short answer.** `Send`: the value may be handed to another thread. `Sync`: several threads may look at it at the same time, so `&T` is `Send`.

**Go deeper.** The compiler gives them out automatically if all fields have them. `Rc` is neither of the two, `Cell` is `Send` but not `Sync`, and `MutexGuard` is not `Send`. This is why data races are compile errors. See [Which values may go to another thread?](/programming/rust/28-threads-and-channels/#which-values-may-go-to-another-thread).

**They may ask next.** *May you implement them by hand?* Only with `unsafe impl`. Then you promise what the compiler cannot check.

</details>

<details>
<summary><strong>Intermediate</strong> · Which kinds of macros are there, and when do you write one?</summary>

**Short answer.** `macro_rules!` works with patterns. Procedural macros are programs that get code and return code: derive, attribute, and function-like ones.

**Go deeper.** First a function, then a generic function, and only then a macro: for a variable number of arguments, new syntax, or code for each field of a struct. Procedural macros need a crate of their own and cost build time. `cargo expand` shows the result. See [The other two kinds](/programming/rust/46-macros/#the-other-two-kinds).

**They may ask next.** *What is hygiene?* Names that a macro creates do not collide with yours.

</details>

<details>
<summary><strong>Advanced</strong> · What does <code>for&lt;'a&gt; Fn(&amp;'a str) -&gt; &amp;'a str</code> mean?</summary>

**Short answer.** A function that works for **every** lifetime, not only for one that is fixed by the caller. It is called a higher-ranked trait bound.

**Go deeper.** You need it when your function creates the text itself and passes it to the closure: the caller cannot know its lifetime. In `Fn(&str) -> &str`, the compiler fills in the `for` by itself. See [More than one, and conditions](/programming/rust/12-lifetimes/#more-than-one-and-conditions).

**They may ask next.** *Where do you meet it in the wild?* At `T: for<'de> Deserialize<'de>`, which is the same as `DeserializeOwned`.

</details>

<details>
<summary><strong>Intermediate</strong> · What are the three closure traits?</summary>

**Short answer.** `Fn` only reads what it has captured and may be called as often as you like. `FnMut` changes it. `FnOnce` uses it up and can be called only once.

**Go deeper.** Every `Fn` is also `FnMut`, and each `FnMut` is also `FnOnce`. So as a parameter, demand as little as possible: `FnOnce` if you call it only once. `move` decides how things are captured, not which trait results. See [The three traits](/programming/rust/19-closures/#the-three-traits).

**They may ask next.** *How do you return a closure?* As `impl Fn(i32) -> i32`, or as `Box<dyn Fn(i32) -> i32>` if there are different ones.

</details>

## Tests and tools

<details>
<summary><strong>Basic</strong> · Where do tests go in a Rust project?</summary>

**Short answer.** Unit tests next to the code in `mod tests` with `#[cfg(test)]`, they see private things. Integration tests in `tests/`, they use the library as a stranger would. And examples in the documentation, which are run as tests.

**Go deeper.** `cargo test` runs all of them, in several threads. A name as an argument filters. With `-- --nocapture` you see the output. `cargo nextest` is faster and runs each test as its own process. See [Tests from outside](/programming/rust/24-testing/#tests-from-outside).

**They may ask next.** *How do you test a program itself?* With the crate `assert_cmd`, or with `env!("CARGO_BIN_EXE_name")`: start it, then check the output and the exit code.

</details>

<details>
<summary><strong>Intermediate</strong> · What are property tests and fuzzing?</summary>

**Short answer.** With property tests, you write a rule ("reading what was written gives the same"), and a crate like `proptest` looks for a counterexample. With fuzzing, a program runs for hours with changed bytes, guided by which code was reached.

**Go deeper.** Property tests are good for parsers, conversions, and data structures compared with a simple model. Fuzzing with `cargo fuzz` is good for everything that reads foreign bytes. Found cases go into the normal tests. See [Property tests](/programming/rust/24-testing/#property-tests).

**They may ask next.** *What is shrinking?* Making the found counterexample smaller, until only the essential is left.

</details>

<details>
<summary><strong>Basic</strong> · What do clippy and rustfmt do?</summary>

**Short answer.** `cargo fmt` gives all code the same look. `cargo clippy` finds code that is allowed, but unusual, slow or probably wrong, and says why.

**Go deeper.** In the pipeline: `cargo fmt --check` and `cargo clippy --all-targets -- -D warnings`. Exceptions with `#[expect(..., reason = "...")]`: that reports itself when it is no longer needed. See [clippy](/programming/rust/25-tools/#cargo-clippy-a-colleague-who-has-read-everything).

**They may ask next.** *Would you set `-D warnings` in the code itself?* No. A new compiler with new warnings would then break the build for everyone. In the pipeline, with a fixed version, it's fine.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you check your dependencies?</summary>

**Short answer.** `cargo audit` compares the lock file with the known vulnerabilities. `cargo deny` also checks licences, sources and doubles. `cargo tree` shows who brings whom.

**Go deeper.** And before adding: is it needed at all, who maintains it, how much `unsafe`, how many dependencies of its own, does it have a `build.rs`? That one runs while building, with the rights of your user. Build with `--locked`. See [cargo audit](/programming/rust/25-tools/#cargo-audit-the-call-from-the-dairy).

**They may ask next.** *A vulnerability is reported in a crate that you do not use directly. What do you do?* `cargo tree -i name` shows the way to it. Then `cargo update -p name`, and if that isn't possible, ask or update the one in between.

</details>

<details>
<summary><strong>Intermediate</strong> · A build takes ten minutes. What do you do?</summary>

**Short answer.** Measure first: `cargo build --timings`. Then: `cargo check` while writing, throw out unneeded features and crates, use a faster linker, split large crates, and cache in the pipeline.

**Go deeper.** Usual suspects: procedural macros, heavily generic crates, two versions of the same crate, `lto = "fat"` in a profile which isn't meant for releases. In a container: build the dependencies in a layer of their own. See [Building more quickly](/programming/rust/42-building-and-releasing/#building-more-quickly).

**They may ask next.** *Why is the release build so much slower?* Because the optimiser is at work. LTO and `codegen-units = 1` make it slower still, and the program a bit faster.

</details>

<details>
<summary><strong>Intermediate</strong> · What is special about building with <code>musl</code>?</summary>

**Short answer.** The program contains its C library and runs on every Linux without anything else, also in an empty container image.

**Go deeper.** Price: the memory allocator of musl is slow with many threads (use another, such as mimalloc), and the resolution of names behaves a bit differently. In an empty image, remember certificates and time zones. See [One file for every Linux](/programming/rust/42-building-and-releasing/#one-file-for-every-linux).

**They may ask next.** *Your program says "GLIBC_2.39 not found". Why?* It was built on a newer system than the one on which it runs. Build on an old one, or with musl.

</details>

## Threads and async

<details>
<summary><strong>Basic</strong> · How do you share data between threads?</summary>

**Short answer.** `Arc<Mutex<T>>`: `Arc` for several owners, `Mutex` so that only one changes at a time. Or you don't share, and send the values through a channel.

**Go deeper.** The data lies **inside** the lock, so nobody can reach it without locking. If threads end within a function, `thread::scope` is enough, and you can simply borrow, without `Arc`. See [When threads live longer: Arc](/programming/rust/29-shared-state/#when-threads-live-longer-arc).

**They may ask next.** *What is a poisoned lock?* A thread has panicked while holding it. `lock()` then gives an error, because the data may be half changed.

</details>

<details>
<summary><strong>Intermediate</strong> · Does Rust protect against deadlocks and race conditions?</summary>

**Short answer.** Against data races yes, at compile time. Against deadlocks and logical races no.

**Go deeper.** Deadlock: two locks in a different order, or the same one twice in one thread. Remedy: a fixed order, short guards, or one lock for both. A logical race: check, let go, then act. Remedy: check and act under one lock. See [Deadlock](/programming/rust/29-shared-state/#deadlock-everybody-waits-for-everybody).

**They may ask next.** *Show me a hidden double lock.* `match map.lock().unwrap().get(..) { None => map.lock()... }`: in a `match`, the guard lives to the end of the block.

</details>

<details>
<summary><strong>Intermediate</strong> · Lock or channel?</summary>

**Short answer.** A lock for data that many look at briefly. A channel when work or ownership is handed on, or when one thread should own something alone.

**Go deeper.** With a channel, choose a limit, otherwise the queue grows without end if the receiver is slower. In [the database server](/programming/rust/54-database-server/), one thread owned everything, and this saved many locks, because it could collect orders and sync them together. See [Lock or channel?](/programming/rust/29-shared-state/#lock-or-channel).

**They may ask next.** *What happens to the receiver when all senders are gone?* `recv` returns an error or `None`, and the loop ends. If it doesn't end, somebody has forgotten to drop a clone of the sender.

</details>

<details>
<summary><strong>Advanced</strong> · Explain <code>Relaxed</code>, <code>Acquire</code>, <code>Release</code> and <code>SeqCst</code>.</summary>

**Short answer.** `Relaxed`: only this one variable counts, nothing about the others. `Release` when writing and `Acquire` when reading belong together: whoever sees the flag also sees everything that was written before it. `SeqCst`: in addition, all threads agree on one common order.

**Go deeper.** A counter for statistics: `Relaxed`. "Data are ready": `Release` and `Acquire`. On x86, mistakes often go unnoticed, on ARM they show up. The crate `loom` tries out the possible orders. See [The four orders](/programming/rust/30-atomics/#the-four-orders).

**They may ask next.** *What is `compare_exchange` good for?* "Change it only if it is still what I saw." This builds locks and counters with a limit. It needs a loop, because someone may be faster.

</details>

<details>
<summary><strong>Intermediate</strong> · What is false sharing?</summary>

**Short answer.** Two threads change different variables that lie in the same cache line, usually 64 bytes. The line is thrown back and forth between the cores, and all of it gets slow.

**Go deeper.** Remedy: `#[repr(align(128))]` or `CachePadded` from crossbeam, or better: count locally in each thread, and add up at the end. See [False sharing](/programming/rust/30-atomics/#false-sharing-slow-without-a-reason).

**They may ask next.** *How do you notice it?* More threads make the program slower, although there is no lock. `perf c2c` shows the lines.

</details>

<details>
<summary><strong>Basic</strong> · What is a future, and what does <code>.await</code> do?</summary>

**Short answer.** A future is a value that describes work that will be finished some time. By itself it does nothing. `.await` drives it until the result is there, and gives the thread away while waiting.

**Go deeper.** The compiler makes a state machine out of an `async fn`, with one state per `.await`. The runtime (such as tokio) calls `poll`. It gives `Ready` or `Pending`, and in the second case a `Waker` reports when it's worth asking again. See [The two words](/programming/rust/31-how-async-works/#the-two-words).

**They may ask next.** *Why does Rust not have a runtime of its own?* Because it should also fit on small devices and into the kernel. So everyone chooses: tokio for servers, Embassy for microcontrollers.

</details>

<details>
<summary><strong>Basic</strong> · Threads or async?</summary>

**Short answer.** Async for a lot of waiting: thousands of connections. Threads for a lot of computing, and for simple programs with few tasks.

**Go deeper.** A waiting task needs some hundred bytes up to a few kilobytes, a thread mostly more, plus the switch through the kernel. But async has its price: cancelling, `Send` conditions, harder error messages. A tool that asks five addresses needs only `thread::scope`. See [How many threads?](/programming/rust/28-threads-and-channels/#how-many-threads).

**They may ask next.** *Why does computing in an async task harm others?* It does not give the thread back. Other tasks on this thread stand still.

</details>

<details>
<summary><strong>Intermediate</strong> · You have to do something blocking in tokio. How?</summary>

**Short answer.** `tokio::task::spawn_blocking`: this runs on extra threads made for it. For heavy computing, better a pool of its own, such as rayon, and the result comes back with a `oneshot`.

**Go deeper.** Blocking means: `std::thread::sleep`, large files, password hashing, old database drivers, and long loops. Rule of thumb: more than 10 to 100 microseconds without `.await` is too long. See [Never block the waiter](/programming/rust/32-tokio/#never-block-the-waiter).

**They may ask next.** *Can you cancel `spawn_blocking`?* No, not once it has started. It runs to the end.

</details>

<details>
<summary><strong>Advanced</strong> · What is cancel safety?</summary>

**Short answer.** A future can be dropped at each `.await`, for example by `timeout` or `select!`. It is cancel safe if nothing gets lost by that.

**Go deeper.** `recv()` of a channel is safe. `read_exact` is not: the bytes that were already read are gone. Remedies: keep the state outside the future, pin the future outside the loop and go on with it, or give the work to a task of its own. See [Cancel safety](/programming/rust/33-async-in-depth/#cancel-safety-may-i-interrupt-this).

**They may ask next.** *What happens to a task when you drop its `JoinHandle`?* It goes on running. Only `abort` ends it, or a `JoinSet` that is dropped.

</details>

<details>
<summary><strong>Intermediate</strong> · May you hold a lock across an <code>.await</code>?</summary>

**Short answer.** With `std::sync::Mutex` no: the guard is not `Send`, and others would block the threads. With `tokio::sync::Mutex` it is possible, but mostly there is a better way.

**Go deeper.** Better: lock, copy out what you need, unlock, then wait. Or one task owns the data, and the others send it messages. The lock from `std` is right and faster if nothing is awaited inside. See [A lock across .await](/programming/rust/32-tokio/#a-lock-across-await).

**They may ask next.** *The compiler says "future cannot be sent between threads safely". What does it want?* Something that isn't `Send` lives across an `.await`. The message names the variable and the line. Put it into a block of its own.

</details>

<details>
<summary><strong>Intermediate</strong> · How does a service stop gracefully?</summary>

**Short answer.** On SIGTERM: accept nothing new, bring running things to an end, with a time limit, then close connections and end.

**Go deeper.** Tools: `CancellationToken` as the sign, `TaskTracker` or `JoinSet` for waiting. In Kubernetes first fail the readiness check and wait a few seconds, because the news takes a while until it reaches every load balancer. See [Stopping gracefully](/programming/rust/33-async-in-depth/#stopping-gracefully).

**They may ask next.** *What happens to the tasks if `main` simply returns?* They are dropped at their next `.await`. Half done work stays half done.

</details>

<details>
<summary><strong>Advanced</strong> · Why does <code>poll</code> take a <code>Pin&lt;&amp;mut Self&gt;</code>?</summary>

**Short answer.** Because a future may contain references to its own variables, from one `.await` to the next. If it were moved in between, they would point into nowhere.

**Go deeper.** `Pin` says: from the first `poll` on, it stays where it is. `Box::pin` puts it in the heap, `pin!` on the stack. In everyday life, you meet it with `select!` in loops, streams and `dyn Future`. See [What is Pin for?](/programming/rust/31-how-async-works/#what-is-pin-for).

**They may ask next.** *What is `Unpin`?* "I don't mind being moved." This applies to nearly all ordinary types.

</details>

## Services and data

<details>
<summary><strong>Intermediate</strong> · How do you build a web service in Rust?</summary>

**Short answer.** Mostly with axum on tokio. Handlers are async functions, their parameters are extractors that take apart the request, and the result can be turned into a response.

**Go deeper.** Common state with `State<AppState>`, errors as an enum with `IntoResponse`, and everything general (time limits, logs, limits) as layers from tower. Test it without a network with `oneshot`. See [Input: extractors](/programming/rust/38-web-services/#input-extractors).

**They may ask next.** *In which order do layers run?* With `Router::layer`, the one added last is on the outside and sees the request first. With `ServiceBuilder` it is the other way round, from top to bottom.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you change JSON without breaking older clients?</summary>

**Short answer.** Only add, with `#[serde(default)]`, never rename or change the meaning in one step. First read both forms, then write the new one, and at the end remove the old one.

**Go deeper.** serde ignores unknown fields unless you say `deny_unknown_fields`. This is good between services, and bad for configuration files, where it finds typing errors. See [Rebuilding at full speed](/programming/rust/58-large-systems/#rebuilding-at-full-speed).

**They may ask next.** *Is money a float in JSON?* Better an integer in cents, or a text. `0.1 + 0.2` is not `0.3`.

</details>

<details>
<summary><strong>Intermediate</strong> · Which settings does an HTTP client need?</summary>

**Short answer.** One single client for everything (it contains the connections), a time limit for connecting and one for the whole request, a limit for the size of the answer, and repeating with growing, random pauses.

**Go deeper.** `reqwest` has no time limit by default. Repeat only harmless requests, or with an idempotency key. Check the status: an answer with 500 is not an `Err` until you call `error_for_status()`. See [Time limits](/programming/rust/37-http-clients/#time-limits).

**They may ask next.** *Why chance in the pauses?* Otherwise all clients come back at the same moment.

</details>

<details>
<summary><strong>Intermediate</strong> · How does <code>sqlx</code> prevent SQL injection, and what does <code>query!</code> do?</summary>

**Short answer.** Values go separately from the text of the query, with `$1` and `bind`. `query!` in addition checks the query against a real database while building.

**Go deeper.** So a wrong column name is a compile error. For building without a database, `cargo sqlx prepare` stores the results as files in the repository. Names of tables and columns can't be bound; allow them only from a fixed list. See [Never glue SQL together](/programming/rust/39-databases/#never-glue-sql-together).

**They may ask next.** *What does a pool do?* It keeps connections open and lends them. If all are lent, you wait. So hold no connection while asking another service.

</details>

<details>
<summary><strong>Intermediate</strong> · Two guests buy the last croissant at the same moment. How do you prevent it?</summary>

**Short answer.** Check and change in one statement: `UPDATE ... SET stock = stock - 1 WHERE id = $1 AND stock > 0`, then look at the number of changed rows.

**Go deeper.** Other ways: `SELECT ... FOR UPDATE` in a transaction, a version number (optimistic), or the level `SERIALIZABLE` with repeating. A lock in the program does not help as soon as there are two copies of it. See [The last croissant](/programming/rust/39-databases/#the-last-croissant).

**They may ask next.** *And a `CHECK (stock >= 0)`?* Always as well. It's the last net if someone forgets the rule.

</details>

<details>
<summary><strong>Intermediate</strong> · What belongs in logs, metrics and traces?</summary>

**Short answer.** Metrics say **that** something is wrong and how much. Traces show **where** the time goes. Logs say **what exactly** happened in a single case.

**Go deeper.** In Rust: `tracing` with fields instead of sentences, `#[instrument(skip(password))]`, metrics for Prometheus, traces with OpenTelemetry. Never a user's id as a label of a metric: every value becomes a time series of its own. See [Three kinds of lamps](/programming/rust/40-observability/#three-kinds-of-lamps).

**They may ask next.** *Average or percentile?* Percentiles, such as p99. The average hides the bad experiences. And you cannot average percentiles of several servers.

</details>

<details>
<summary><strong>Intermediate</strong> · What does "exactly once" mean with message queues?</summary>

**Short answer.** Delivering exactly once across a network isn't possible. You deliver at least once, and make the processing idempotent, so the result is as if it had happened once.

**Go deeper.** Write down the id of the message in the same transaction as the work. If it is already there: do nothing, but confirm it. For sending, there's the outbox: the message lies first in a table, in the same transaction as the data. See [At most, at least, exactly](/programming/rust/41-grpc-and-queues/#at-most-at-least-exactly).

**They may ask next.** *A message always fails. What now?* After a few attempts it goes into a separate queue (dead letter), and somebody gets a message. Otherwise it blocks everything.

</details>

<details>
<summary><strong>Intermediate</strong> · gRPC or REST?</summary>

**Short answer.** gRPC between your own services: a contract, generated code, streams, deadlines. REST with JSON towards the outside and for browsers: everybody can read it, and `curl` is enough.

**Go deeper.** With gRPC, one long HTTP/2 connection is used, so a load balancer that only distributes connections sends everything to one server. You need one that distributes requests. See [Calling or sending?](/programming/rust/41-grpc-and-queues/#calling-or-sending).

**They may ask next.** *What must never be changed in a `.proto`?* The number of a field, and it must not be given out again after deleting. Write `reserved`.

</details>

## Performance, unsafe, C

<details>
<summary><strong>Intermediate</strong> · A Rust program is slow. How do you proceed?</summary>

**Short answer.** First: was it built with `--release`? Then measure with a realistic load, take a profile (`perf`, `samply`), and change only the hottest place. Then measure again.

**Go deeper.** Usual findings: missing buffers (`BufReader`, `BufWriter`), many small allocations, `clone` in the loop, the safe but slow hash function in `HashMap`, a bad algorithm. For readable profiles: `debug = "line-tables-only"` in the release profile. See [The profile](/programming/rust/43-performance/#where-does-the-time-go-the-profile).

**They may ask next.** *A flame graph shows 40 % in `malloc`. What next?* Use memory again (`clear` instead of new), `with_capacity`, `&str` instead of `String`, and only at the end another allocator.

</details>

<details>
<summary><strong>Intermediate</strong> · Why does the arrangement of data matter so much?</summary>

**Short answer.** Because the processor calculates in less than a nanosecond, but waits about a hundred for the main memory. It loads whole lines of 64 bytes, and guesses the next ones if you walk straight on.

**Go deeper.** So: `Vec` instead of linked lists, small types, and separate arrays for fields that are read alone (struct of arrays). A `LinkedList` is nearly always the slower choice, even where the O notation speaks for it. See [The cellar: arrange the data](/programming/rust/43-performance/#the-cellar-arrange-the-data).

**They may ask next.** *What does the compiler do with the order of the fields in a struct?* It sorts them to save gaps, unless you write `#[repr(C)]`.

</details>

<details>
<summary><strong>Intermediate</strong> · What does <code>unsafe</code> allow, and what does it not switch off?</summary>

**Short answer.** Five things: follow raw pointers, call unsafe functions, implement unsafe traits, access changeable statics, and read fields of unions. The borrow checker and all types stay on.

**Go deeper.** `unsafe` means: "I have checked what the compiler can't check." Keep it small, wrap it in a safe function, write `// SAFETY:` with the reason, and test with Miri. See [The five additional things](/programming/rust/44-unsafe-rust/#the-five-additional-things).

**They may ask next.** *What is undefined behaviour?* A broken promise, after which the compiler may do anything. It can seem to work for years, and break with the next version.

</details>

<details>
<summary><strong>Advanced</strong> · How do you make a safe interface around unsafe code?</summary>

**Short answer.** No safe call, however stupid, may lead to undefined behaviour. So the function checks all conditions itself, or the types make wrong use impossible.

**Go deeper.** Example `split_at_mut`: it checks the position, then makes two pieces that don't overlap. The lifetimes in the signature do the rest. If a condition can't be checked, the function itself is `unsafe`, with a section `# Safety`. See [A safe shell](/programming/rust/44-unsafe-rust/#a-safe-shell-split-a-list-in-two).

**They may ask next.** *How far does a mistake in unsafe code reach?* As far as the module in which the private fields are accessible. That's why the fields must be private.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you call a C library from Rust?</summary>

**Short answer.** `bindgen` makes the declarations from the header, `build.rs` builds or finds the library. Around it goes a small safe layer with Rust types, `Result`, and `Drop` for freeing.

**Go deeper.** Convention: two crates, `name-sys` for the raw calls, `name` for the safe ones. Texts with `CString` and `CStr`. Who allocates also frees. Structs that both sides know need `#[repr(C)]`. See [A wall with a window](/programming/rust/45-working-with-c/#a-wall-with-a-window).

**They may ask next.** *What about a panic that reaches C?* With `extern "C"`, the program is aborted. So catch it at the border with `catch_unwind` and return an error code.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you bring Rust into an existing C or C++ project?</summary>

**Short answer.** Piece by piece, at a clear border: one library, best where foreign data is read. With `crate-type = ["staticlib"]`, `#[unsafe(no_mangle)] pub extern "C" fn`, and `cbindgen` for the header.

**Go deeper.** Let both versions run side by side for a while and compare the results. No large rewrite: the old code knows special cases that nobody remembers. For C++, there is also the crate `cxx`. See [Rust for C](/programming/rust/45-working-with-c/#the-other-direction-rust-for-c).

**They may ask next.** *Which part would you take first?* One which has many faults, is well tested and has a small interface. For example, a parser.

</details>

<details>
<summary><strong>Advanced</strong> · What do the settings <code>lto</code>, <code>codegen-units</code>, <code>panic</code> and <code>opt-level</code> do?</summary>

**Short answer.** `lto` optimises across crate borders. `codegen-units = 1` gives the optimiser everything in one piece. `panic = "abort"` leaves out the clearing up. `opt-level` 3 is for speed, `"s"` and `"z"` are for size.

**Go deeper.** The first two typically bring a few percent in speed and a smaller file, for a clearly longer build. With `abort`, `catch_unwind` no longer works, so one panic in a server takes all requests with it. See [The knobs](/programming/rust/42-building-and-releasing/#the-knobs).

**They may ask next.** *And `target-cpu=native`?* It uses all commands of the building machine. On an older one, the program dies with "illegal instruction".

</details>

## Linux and small devices

<details>
<summary><strong>Intermediate</strong> · What happens between <code>File::open</code> and the disk?</summary>

**Short answer.** The standard library calls the C library, that one makes the system call `openat`, and the kernel gives back a number, the file descriptor. `File` is this number with an owner that closes it at the end.

**Go deeper.** `strace -f` shows the calls. Each one costs some hundred nanoseconds, so a `BufReader` is worth it. When writing, "ok" only means that the data is in the kernel: only `sync_all` or `sync_data` waits for the disk. See [Who writes the slips?](/programming/rust/47-linux/#who-writes-the-slips).

**They may ask next.** *What is `OwnedFd`?* A descriptor with an owner. `BorrowedFd` is the borrowed form, with a lifetime. So the rules of memory also hold for descriptors.

</details>

<details>
<summary><strong>Advanced</strong> · How does a server with 10,000 connections wait on Linux?</summary>

**Short answer.** With `epoll`: the program gives the kernel a list of descriptors once, and then gets only those where something has happened. tokio does this through the crate `mio`.

**Go deeper.** Level-triggered reports as long as something is there, edge-triggered only on a change, so you have to read until `WouldBlock`. `io_uring` goes further: whole jobs are handed over, not only "it's ready". See [epoll](/programming/rust/47-linux/#waiting-for-many-things-at-once-epoll).

**They may ask next.** *And for files?* `epoll` does not help with ordinary files. That's why tokio does file work on extra threads.

</details>

<details>
<summary><strong>Intermediate</strong> · What is a container from the kernel's point of view?</summary>

**Short answer.** An ordinary process with a restricted view (namespaces), a budget (cgroups), its own root directory (`pivot_root`) and fewer rights (capabilities, seccomp).

**Go deeper.** Order when starting: create the namespaces, start a new process because of the PID namespace, prepare mounts, change the root, drop rights, `exec`. PID 1 inside must pass on signals and collect ended children. See [Glasses](/programming/rust/51-project-container-starter/#step-3-glasses).

**They may ask next.** *Why not `fork` in a program with several threads?* In the child, only the calling thread is alive. Locks of the others stay locked for ever. So between `fork` and `exec` only do things that are allowed there.

</details>

<details>
<summary><strong>Advanced</strong> · What is eBPF, and what does Rust have to do with it?</summary>

**Short answer.** Small programs that run inside the kernel, checked before by the verifier. They are used for measuring, networks and security. With the crate `aya`, both halves can be written in Rust, the one in the kernel and the one outside.

**Go deeper.** The verifier demands that the program ends, checks each access to memory, and limits the stack to 512 bytes. In the kernel part, there is no standard library (`no_std`). The two halves talk through maps. See [The verifier](/programming/rust/48-ebpf/#the-verifier).

**They may ask next.** *Is a program that compiles accepted by the verifier?* Not necessarily. It looks at the finished byte code. The message shows at which instruction it isn't satisfied.

</details>

<details>
<summary><strong>Intermediate</strong> · What does <code>#![no_std]</code> mean?</summary>

**Short answer.** The program does without the standard library, because there is no operating system. `core` stays, and with an allocator of your own, also `alloc` with `Vec` and `String`.

**Go deeper.** `Option`, `Result`, iterators, traits and async work without a heap. Missing: files, threads, networks, `println!`. You need a panic handler and an entry point (such as `cortex-m-rt`). For portable drivers, there is `embedded-hal`. See [What is missing?](/programming/rust/49-embedded/#what-is-missing).

**They may ask next.** *How do you test such code?* Separate the logic into a crate without hardware, and test it on the computer. The rest in an emulator such as QEMU, or on the board with `probe-rs`.

</details>

<details>
<summary><strong>Intermediate</strong> · What is WebAssembly good for outside of the browser?</summary>

**Short answer.** As a safe box for foreign code: plugins in proxies, functions at the edge of a network. A module sees nothing that you don't give it, and starts within microseconds up to milliseconds.

**Go deeper.** With `wasmtime`, you can limit memory and calculating time (fuel). Between inside and outside go only numbers at first; the component model adds texts and lists with an interface file (WIT). See [WASI](/programming/rust/50-webassembly/#on-the-command-line-wasi).

**They may ask next.** *Does it replace containers?* For small functions partly. For existing programs with many system calls, no.

</details>

## Complex systems

<details>
<summary><strong>Intermediate</strong> · How does a load balancer notice that a server is ill?</summary>

**Short answer.** By asking regularly (active), and by watching the real requests (passive). It takes a server out only after several failures, and back in only after several successes.

**Go deeper.** If all seem ill, better send to all than to nobody: probably the check is wrong. Without a memory for "three in a row", servers jump in and out. For distributing: "pick two at random, take the less busy one" is simple and very good. See [Alive, or only a bit tired?](/programming/rust/52-load-balancer/#alive-or-only-a-bit-tired).

**They may ask next.** *When may it repeat a request?* If the server hasn't received it, or if the method is harmless, such as GET. And only with a budget.

</details>

<details>
<summary><strong>Advanced</strong> · How does a storage engine survive a power cut?</summary>

**Short answer.** Each change first goes to the end of a log, with a checksum, and is synced. Only then does it say "ok". After the start, the log is read again, up to the first damaged entry.

**Go deeper.** New files appear in one step: write to a side file, sync, `rename`, sync the directory. If `fsync` fails, do not try again: the kernel may have thrown the pages away. Stop, and start again from the log. See [What Ok means](/programming/rust/53-storage-engine/#what-ok-means).

**They may ask next.** *Isn't one sync per write terribly slow?* That's why many writes share one (group commit).

</details>

<details>
<summary><strong>Advanced</strong> · LSM tree or B-tree?</summary>

**Short answer.** LSM: write in order, merge later. Good for many writes. B-tree: change in place. Good for many reads, with steady times.

**Go deeper.** LSM pays when reading (several tables, that's why there are Bloom filters) and when merging in the background. B-trees pay with random writes, plus a log. RocksDB and Cassandra are of the first kind, PostgreSQL and SQLite of the second. See [Sorted tables](/programming/rust/53-storage-engine/#sorted-tables).

**They may ask next.** *What is a tombstone?* A mark "deleted" in an LSM tree. It may only disappear when no older table contains the key any more.

</details>

<details>
<summary><strong>Intermediate</strong> · Why does a protocol put the length in front?</summary>

**Short answer.** TCP transports bytes, not messages. One `read` can give half a request or three. With the length, the reader knows when it is complete, and the content may contain anything.

**Go deeper.** Check the length **before** you allocate: a stranger says "4 GB follow", and your memory is gone. In tokio, collect in a `BytesMut` until a frame is complete, and keep the rest. See [A stream has no messages](/programming/rust/54-database-server/#a-stream-has-no-messages).

**They may ask next.** *What is pipelining?* Sending several requests without waiting for each answer. It saves round trips, and the answers come in the same order.

</details>

<details>
<summary><strong>Advanced</strong> · Explain Raft in one minute.</summary>

**Short answer.** An odd number of servers elects a leader. All changes go to it, it writes them into its log and sends them to the others. As soon as a majority has it on disk, it counts, and is never lost.

**Go deeper.** If the leader is silent, one with a random waiting time starts an election with a new, higher term. You vote only for someone whose log is at least as up to date. Two majorities always share at least one server, so there can't be two decisions. See [One gives the orders](/programming/rust/55-replicated-store/#one-gives-the-orders).

**They may ask next.** *Why not four servers instead of three?* Four need three for a majority, so they can stand only one failure as well, exactly like three. And it costs more.

</details>

<details>
<summary><strong>Advanced</strong> · How do you test a distributed system?</summary>

**Short answer.** With a simulation: the core has no clock and no network. A test plays the world with lost, doubled and late messages and crashes, and all chance comes from one seed. After each step, it checks the promises.

**Go deeper.** Then a found fault can be repeated exactly. And check that the test can find anything: build in faults on purpose. In addition: real processes, `kill -9`, cut networks (as Jepsen does). See [Practising accidents](/programming/rust/58-large-systems/#practising-accidents-simulation).

**They may ask next.** *What spoils the repeatability?* The order of a `HashMap`, real clocks, real threads.

</details>

<details>
<summary><strong>Intermediate</strong> · You need a job queue. Is PostgreSQL enough?</summary>

**Short answer.** Usually yes, up to some thousand jobs per second: `SELECT ... FOR UPDATE SKIP LOCKED`. The great advantage: the job and the data are in the same transaction.

**Go deeper.** A worker borrows a job with an expiry time. If it dies, the job becomes free again. So a job can run twice, and the work has to stand that. When finishing, check the attempt number, so that a late worker overwrites nothing. See [Why a table in the database?](/programming/rust/56-job-system/#why-a-table-in-the-database).

**They may ask next.** *When do you need Kafka?* With several independent readers, with reading again from the start, or with a far larger amount.

</details>

<details>
<summary><strong>Intermediate</strong> · What is a control loop in Kubernetes?</summary>

**Short answer.** A program that compares again and again what should be with what is, and removes the difference. It reacts to the state and not to the single event.

**Go deeper.** So a lost message does no harm, and a crash doesn't either. In Rust with `kube`: `reconcile` gets the object, uses server-side apply, and says when it wants to look again. Owners clear up inside the cluster, finalizers outside. See [Level, not edge](/programming/rust/57-kubernetes-operator/#level-not-edge).

**They may ask next.** *How does an operator overload the API server?* For example by writing the status in every run, which wakes it up again.

</details>

<details>
<summary><strong>Advanced</strong> · What is a retry storm, and what helps?</summary>

**Short answer.** A short disturbance, all repeat, and the repetitions keep up the overload even though the cause has gone. It helps most if the overloaded server throws away old requests and says no early.

**Go deeper.** In addition: a budget for repeating (such as 10 %), growing random pauses, repeating in one layer only, short queues, passing on the deadline. A budget alone often doesn't bring the system back, it only stops it from getting worse. See [The storm that does not end](/programming/rust/58-large-systems/#the-storm-that-does-not-end).

**They may ask next.** *How do you calculate how many requests are inside at the same time?* Little's law: arrivals per second × duration.

</details>

## What is wrong here?

<details>
<summary><strong>Intermediate</strong> · Why doesn't this compile, and how do you repair it?</summary>

```rust norun
fn main() {
    let mut orders = vec![String::from("latte")];
    let first = &orders[0];
    orders.push(String::from("tea"));
    println!("{first}");
}
```

**Short answer.** `first` borrows the list, and `push` wants to change it in the meantime (E0502). While growing, the list may move, and `first` would then point to freed memory.

**Go deeper.** Repairs: print before pushing, `orders[0].clone()`, or remember the index 0 instead of the reference. See [The list that moves](/programming/rust/09-borrowing/#the-list-that-moves).

**They may ask next.** *Would it compile without the `println!`?* Yes. The loan ends at its last use.

</details>

<details>
<summary><strong>Intermediate</strong> · What is the fault in this function?</summary>

```rust norun
fn menu() -> &str {
    let text = String::from("latte, tea");
    &text
}

fn main() {
    println!("{}", menu());
}
```

**Short answer.** It wants to return a view of a text that is cleared away at the end of the function. The compiler asks for a lifetime (E0106), but none would be right.

**Go deeper.** Return the `String` itself. If it's a fixed text: `-> &'static str` with `"latte, tea"`. See [No sign to a house that is gone](/programming/rust/09-borrowing/#no-sign-to-a-house-that-is-gone).

**They may ask next.** *Would `'a` help?* No. With a lifetime, the next error comes: E0515, the function returns a reference to its own variable.

</details>

<details>
<summary><strong>Advanced</strong> · This server hangs from time to time. Why?</summary>

```rust norun
use std::{collections::HashMap, sync::Mutex};

fn price(cache: &Mutex<HashMap<String, u32>>, drink: &str) -> u32 {
    match cache.lock().unwrap().get(drink) {
        Some(price) => *price,
        None => {
            let price = 350;
            cache.lock().unwrap().insert(drink.to_string(), price);
            price
        }
    }
}

fn main() {
    let cache = Mutex::new(HashMap::from([("latte".to_string(), 350)]));
    println!("{}", price(&cache, "latte"));
}
```

**Short answer.** It locks twice. The guard from the line with `match` lives until the end of the whole `match`, so the second `lock()` waits for itself. It happens only for drinks that aren't in the cache yet.

**Go deeper.** Repair: `let known = cache.lock().unwrap().get(drink).copied();` as a line of its own, the guard ends at the semicolon. Or lock once and use `entry`. See [How long does a guard live?](/programming/rust/29-shared-state/#keep-it-short-how-long-does-a-guard-live).

**They may ask next.** *And with `if let ... else`?* Since edition 2024, the guard is already released before the `else`. With `match` it is not.

</details>

<details>
<summary><strong>Intermediate</strong> · Why does this take 3 seconds and not 1?</summary>

```rust norun
use std::time::Duration;
use tokio::time::sleep;

async fn ask(server: u32) -> u32 {
    sleep(Duration::from_secs(1)).await;
    server
}

#[tokio::main]
async fn main() {
    let (a, b, c) = (ask(1).await, ask(2).await, ask(3).await);
    println!("{}", a + b + c);
}
```

**Short answer.** Each `.await` waits until this one is finished. The next future does not even begin before that, because futures are lazy.

**Go deeper.** `let (a, b, c) = tokio::join!(ask(1), ask(2), ask(3));` For a list of unknown length, a `JoinSet`, or `buffer_unordered(10)` with a limit. See [Two things at the same time](/programming/rust/32-tokio/#two-things-at-the-same-time).

**They may ask next.** *Does `join!` use several threads?* No, all three run in the same task. Only `spawn` can spread over threads.

</details>

<details>
<summary><strong>Intermediate</strong> · This writes 100,000 lines and is slow. Why?</summary>

```rust norun
use std::{fs::File, io::Write};

fn main() -> std::io::Result<()> {
    let mut file = File::create("/tmp/orders.txt")?;
    for number in 0..100_000 {
        writeln!(file, "order {number}")?;
    }
    Ok(())
}
```

**Short answer.** `File` has no buffer. So each line is at least one system call.

**Go deeper.** `BufWriter::new(file)`, and at the end `flush()?`. Without the `flush`, the rest is written in `Drop`, and an error there disappears silently. See [The simplest measurement](/programming/rust/43-performance/#the-simplest-measurement).

**They may ask next.** *Does `flush` mean that it is safe on the disk?* No, only in the kernel. For that, `sync_all`.

</details>

<details>
<summary><strong>Advanced</strong> · Two threads, and sometimes more than 10 places are given out. What is missing?</summary>

```rust norun
use std::sync::atomic::{AtomicU32, Ordering};

static TAKEN: AtomicU32 = AtomicU32::new(0);

fn take_a_place() -> bool {
    if TAKEN.load(Ordering::SeqCst) < 10 {
        TAKEN.fetch_add(1, Ordering::SeqCst);
        return true;
    }
    false
}

fn main() {
    println!("{}", (0..20).filter(|_| take_a_place()).count());
}
```

**Short answer.** Between looking and adding, another thread can come in between. Both steps are atomic, but not both together. No order such as `SeqCst` helps against that.

**Go deeper.** `TAKEN.fetch_update(SeqCst, SeqCst, |n| (n < 10).then_some(n + 1)).is_ok()`: it changes only if nobody was faster, and otherwise tries again. Or simply a `Semaphore`. See [Change only if nobody was quicker](/programming/rust/30-atomics/#change-only-if-nobody-was-quicker).

**They may ask next.** *Is this a data race?* No, it's a race condition. Data races cannot happen in safe Rust, this can.

</details>

## Scenarios: what do you do?

<details>
<summary><strong>Intermediate</strong> · The memory of your Rust service grows every day. Where do you look?</summary>

**Short answer.** Rarely a real leak. Mostly something grows that is still owned: a `HashMap` as a cache without a limit, an unbounded channel, tasks that never end, or circles with `Rc`/`Arc`.

**Go deeper.** First measure: the number of tasks (`tokio-console`, or a metric), the lengths of queues and caches. Then a profile of the heap, with `heaptrack` or the profiler of jemalloc. Also possible: the allocator does not give freed memory back to the system, then it stays high but does not grow any further. See [Can Rust leak?](/programming/rust/08-ownership/#can-rust-leak-nevertheless).

**They may ask next.** *What would you do right away?* A limit for memory, so that the service is restarted before it takes others with it, and a metric for each queue.

</details>

<details>
<summary><strong>Intermediate</strong> · In production a thread panics. What happens, and what do you do?</summary>

**Short answer.** Only this thread (or this tokio task) ends, the others go on running. The `JoinHandle` reports the error. If nobody looks at it, a part of the program is silently missing.

**Go deeper.** So watch over the important tasks: if one ends, end the whole program, and let systemd or Kubernetes start it again. For the message: a panic hook that writes to the log, `RUST_BACKTRACE=1`, and debug information kept separately. See [What if a thread panics?](/programming/rust/28-threads-and-channels/#what-if-a-thread-panics).

**They may ask next.** *Would you set `panic = "abort"`?* If half a program is worse than none: yes. For a server with many guests in one process rather no.

</details>

<details>
<summary><strong>Intermediate</strong> · All requests hang, the CPU is at 0 %. What do you do?</summary>

**Short answer.** They are waiting for something: a deadlock, an exhausted pool, a neighbour without a time limit, or blocked threads of the runtime. Look at the stacks: `gdb -p PID -batch -ex 'thread apply all bt'`, or `tokio-console`.

**Go deeper.** If all runtime threads stand in the same `lock` or `read`, somebody is blocking inside async. If they are all idle in `epoll_wait`, then tasks are waiting: look for pools and channels. `ss -tnp` shows open connections. See [Finding a hanging task](/programming/rust/33-async-in-depth/#finding-a-hanging-task).

**They may ask next.** *What prevents it the next time?* A time limit around every foreign call, and a metric for "how many are waiting for a connection".

</details>

<details>
<summary><strong>Intermediate</strong> · The service is slow only in the container. What could it be?</summary>

**Short answer.** Often the CPU limit: the process sees many cores, starts many threads, uses up its share early in each period, and then all of them stand still.

**Go deeper.** Look at `nr_throttled` in `cpu.stat`. Rust's `available_parallelism` takes cgroup quotas into account on Linux, but other libraries may not. Further candidates: musl's allocator, a debug build in the image, missing disk cache because of a small memory limit. See [How many threads?](/programming/rust/28-threads-and-channels/#how-many-threads).

**They may ask next.** *How do you set the number of threads in tokio?* `TOKIO_WORKER_THREADS`, or `worker_threads` in the builder.

</details>

<details>
<summary><strong>Advanced</strong> · A vulnerability in <code>openssl</code> is reported. You have 40 Rust services. What do you do?</summary>

**Short answer.** First find out who is affected: the lock files of all repositories, and the list inside the finished files (`cargo auditable`). Many use `rustls` and don't contain it at all.

**Go deeper.** Then sort by exposure, update with `cargo update -p`, build again, roll out in steps. Think of statically linked programs: updating the package of the operating system does nothing for them. After that: automatic checks each day, not only when building. See [What is in the finished program?](/programming/rust/25-tools/#what-is-in-the-finished-program).

**They may ask next.** *And if there's no update yet?* Is the affected function used at all? Can the way be closed in front of it, or the feature be switched off? Write the decision down.

</details>

<details>
<summary><strong>Intermediate</strong> · A colleague wants to rewrite a working Python service in Rust, because it is slow. Your answer?</summary>

**Short answer.** First measure where the time goes. If it waits for the database, Rust changes nothing. If one place computes, only this place could be moved to Rust, with PyO3.

**Go deeper.** Good reasons for Rust: high computing costs, much memory, strict limits for latency, foreign bytes. Against it: learning time, slower development, two languages in the team. An experiment with one part and numbers is better than a debate. See [Replacing the old](/programming/rust/58-large-systems/#replacing-the-old).

**They may ask next.** *How long until the team is productive?* Plan weeks up to a few months, and code reviews by somebody who knows it. Say honestly that it depends on the people.

</details>

<details>
<summary><strong>Advanced</strong> · After the release, the error rate rises from 0.1 to 2 %. What do you do?</summary>

**Short answer.** Roll back first, then investigate. For this, going back must always be possible, also with the data.

**Go deeper.** Then compare: which errors, which version, which part of the guests? Look at the difference between the versions, including `Cargo.lock`. And afterwards: could a rollout in steps, with an automatic stop, have found it at 1 % of the guests? See [Out into the world, in steps](/programming/rust/42-building-and-releasing/#out-into-the-world-in-steps).

**They may ask next.** *The new version has already changed the database. Now what?* If the change was only an extension, the old version goes on running. This is exactly why format changes are done in four steps.

</details>

## How you work

<details>
<summary><strong>Basic</strong> · How do you review Rust code? What do you look at?</summary>

**Short answer.** First: is it the right solution, and are there tests? Then: `unwrap` and index access on foreign data, `unsafe` without a reason, `clone` in hot loops, waits without a time limit, locks across `.await`, queues without a limit.

**Go deeper.** And the interface: can it be used wrongly? Two `u32` side by side, or a `bool` in a call, are hints. Leave the format to the tools. See [Interface design](/programming/rust/26-interface-design/#two-numbers-are-not-the-same-thing).

**They may ask next.** *How do you say it?* As a question or with the reason, and clearly marked whether it must be changed or is only a taste.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you find your way in a large, foreign Rust project?</summary>

**Short answer.** `cargo tree --workspace --depth 1` for the parts, `cargo doc --open` for the types, then follow one single request from `main` to the end. Then the tests.

**Go deeper.** The types tell a lot: look for the central structs and enums, and for traits at the seams. `git log -- file` says why something is as it is. A small change on the first day (a test, a message) shows whether building and testing work. See [The shape of a large project](/programming/rust/58-large-systems/#the-shape-of-a-large-rust-project).

**They may ask next.** *What do you ask your colleagues?* "Which place are you afraid of?"

</details>

<details>
<summary><strong>Intermediate</strong> · Tell me about a mistake you made.</summary>

**Short answer.** Choose a real one, with an effect, and tell it in four steps: what happened, how it was noticed, what you did, and what is different since then.

**Go deeper.** The last step is the most important one, and it shouldn't be "I'm more careful now". Better: a test, a limit, an alarm, a check in the pipeline. No blame on others. If you have no professional example, take one from a lab of this course, and say so. See [Worked example](/programming/rust/58-large-systems/#worked-example).

**They may ask next.** *And if they ask about something you don't know?* Say so, and then how you would find out. This is a better answer than a guess with a firm voice.

</details>

## Questions that you can ask

An interview goes in both directions. Good questions show experience, and the answers tell you where you would be going:

- Which part of the system is in Rust, and why exactly this one?
- How long does it take from a finished change until it runs in production? What stands in between?
- What was the last failure, and what is different since then?
- How do you treat `unsafe`? Who looks at it?
- How do people who come new to Rust learn it in your team?

```next
win You can not only write Rust, you can also explain it, in one clear sentence and with an example.
hook "Very nice", says the friendly face, and pushes a laptop across the table. "And now, please show me. You have half an hour."
/programming/rust/96-interview-tasks/ | Interview tasks
```
