---
title: Macros
description: Code that writes code. macro_rules with patterns and repetition, hygiene, derive macros with syn and quote, attribute macros, how to look into them, and when to leave it.
sidebar:
  label: Macros
  order: 46
---

*Tested with Rust 1.100.1 (edition 2024), syn 2 and quote 1 on Ubuntu 24.04. Time: about 100 minutes with the lab.*

```story
On the wall of the office hangs a rubber stamp in the shape of a cup. Ben has cut it himself. You press it on a card, and there it is: a cup, a line for the name, a line for the price.
"You could also draw each card by hand", says Ben. "For three cards, I would even advise you to do so. Making a stamp takes a whole afternoon."
"And from when on is it worth it?" "When you draw the tenth one, and notice that you have forgotten the line for the price on the seventh."
```

```guess
? `println!("{} costs {}", name)` has one value too few. When do you hear about it?
- When this line runs for the first time
+ When compiling
- Never, an empty text is printed
! `println!` is no function, but a macro. It runs **while compiling**, reads the text, counts the brackets, and writes suitable code. In C, `printf` has read the same text only at run time, for 50 years, with all the consequences.
```

## The basics first

### Code that writes code

A **function** gets values and gives back a value, while the program is running. A **macro** gets a piece of program text and gives back another piece of program text, while it is being compiled.

You recognise a call by the exclamation mark: `println!`, `vec!`, `assert_eq!`. And `#[derive(Debug)]` is one, too.

The simplest macro of your own:

```bash
cargo new stamps -q
cd stamps
```

```rust title="src/main.rs"
macro_rules! greet {
    ($name:expr) => {
        println!("Good morning, {}!", $name);
    };
}

fn main() {
    greet!("Ada");
    greet!(["Ben", "Zoë"].join(" and "));
}
```

```bash
cargo run -q
```

```text
Good morning, Ada!
Good morning, Ben and Zoë!
```

What happened?

1. `macro_rules! greet` makes a macro with one **rule**: a pattern, `=>`, a template.
2. The pattern `($name:expr)` means: here stands an *expression*. Call it `$name`.
3. The compiler replaces the line `greet!("Ada");` with the template, and puts `"Ada"` where `$name` stands.
4. Only then does it go on compiling. The program that runs no longer knows anything about a macro.

### What can stand in the pattern?

| Kind | Fits to | Example |
| --- | --- | --- |
| `expr` | An expression | `1 + 2`, `f(x)` |
| `ident` | A name | `cups`, `Latte` |
| `ty` | A type | `Vec<u32>` |
| `literal` | A fixed value | `"Tea"`, `5` |
| `pat` | A pattern | `Some(x)` |
| `block` | A block | `{ ... }` |
| `tt` | A single token, or something in brackets. The joker | `+`, `(a b)` |

### Repetition

```rust title="src/main.rs"
macro_rules! prices {
    ($($name:literal => $cents:expr),* $(,)?) => {{
        let mut map = std::collections::BTreeMap::new();
        $(
            map.insert($name, $cents);
        )*
        map
    }};
}

fn main() {
    let menu = prices! {
        "Tea" => 280,
        "Latte" => 300 + 80,
    };
    println!("{menu:?}");
}
```

```bash
cargo run -q
```

```text
{"Latte": 380, "Tea": 280}
```

`$( ... ),*` means: "the thing in the brackets, as often as you like, with a comma in between". In the template, `$( ... )*` repeats the lines just as often. It is like a stamp with a wheel for the date.

- `*` as often as you like (also never), `+` at least once, `?` once or never.
- `$(,)?` allows a comma at the end.
- The double braces `{{ }}`: the outer ones belong to the macro, the inner ones make a block that gives back a value.

:::tip[First visit?]
Up to here is enough to read and write simple macros. "Derive macros" explains what happens behind `#[derive(Serialize)]`. Read it when you want to look behind the curtain. Most programs never need a derive of their own.
:::

## Why this matters

In the summer of 2023, users of a popular crate noticed something strange. `serde_derive`, the macro behind `#[derive(Serialize)]`, no longer brought only its source code along, but also a finished binary for Linux. It was well meant: it saved some seconds of building time. But now, during every build, a program ran on the machines of a great many Rust developers that they could not check. In August there was an outcry, and the change was taken back.

It reminded everybody of something: **a procedural macro is a foreign program that runs on your machine while compiling**, with all of your rights. Not only the finished product has to be trusted, but also the tools.

## Objectives

After this page you can:

- write macros with `macro_rules!`, with several rules and repetition
- look at the code that a macro produces
- explain what "hygienic" means
- write a derive macro with `syn` and `quote`
- give errors that point to the right place
- decide when a function or a trait is better

## Prerequisites

- [Traits](/programming/rust/17-traits/), [Enums](/programming/rust/14-enums/), [Modules](/programming/rust/23-modules/)
- [Data formats](/programming/rust/36-data-formats/), for `derive`

## Mental model

```scene
title When does the macro run?
text file 5,0.8 "Program text" "#[derive(Hello)]"
tok parcel 38,0.8 "Tokens" "words, brackets"
mac gear 38,2.2 "Macro" "a small program"
tree list 70,0.8 "Checked program" "types, borrowing"
bin disk 100,0.8 "Machine code" ""
text -- tok
tok -- mac
tok -- tree
tree -- bin
step The compiler divides the text into tokens: names, signs, brackets. It does not know yet what they mean. | text>tok "read" blue | tok
step Then it finds a macro. It hands over the tokens to it, and the macro gives back other ones. This is repeated until there is no macro left. | tok>mac "tokens" orange; mac>tok "more tokens" green | mac
step Only now are names, types and borrowing checked. So a macro knows **no types**. It sees only text in pieces. | tok>tree "check" blue | tree
step The machine code contains no trace of the macro. It costs time while compiling, and none while running. | tree>bin "translate" gray | bin
```

## In depth

### Looking inside

If a macro does not do what you want, look at what it produces. `cargo expand` (`cargo install cargo-expand`) shows the program after all macros:

```bash
cargo expand 2>/dev/null | tail -14
```

```text title="Example run"
extern crate std;
#[prelude_import]
use std::prelude::rust_2024::*;
fn main() {
    let menu = {
        let mut map = std::collections::BTreeMap::new();
        map.insert("Tea", 280);
        map.insert("Latte", 300 + 80);
        map
    };
    {
        ::std::io::_print(format_args!("{0:?}\n", menu));
    };
}
```

There are no secrets in it. Do this once with `#[derive(Debug)]`, and once with `#[tokio::main]`. Then you know for the rest of your life what these lines do.

### Several rules

The rules are tried from top to bottom, like the arms of `match`. The first one that fits wins:

```rust title="src/main.rs"
/// How many cups for how many people? `cups!(for 3)`, `cups!(for 3, each 2)`, `cups!()`
macro_rules! cups {
    () => {
        0_u32
    };
    (for $people:expr) => {
        cups!(for $people, each 1)
    };
    (for $people:expr, each $cups:expr) => {
        $people * $cups
    };
}

fn main() {
    println!("{} {} {}", cups!(), cups!(for 3), cups!(for 1 + 2, each 2));
}
```

```bash
cargo run -q
```

```text
0 3 6
```

Two things are remarkable:

- Words such as `for` and `each` are allowed in the pattern. So you can invent small languages of your own. (Restrained, please.)
- `cups!(for 1 + 2, each 2)` gives 6, not 5. In C, `#define` would simply have put the text in, and calculated `1 + 2 * 2`. In Rust, an `expr` stays one piece.

### Hygiene

What if the macro uses a name inside that you use, too?

```rust title="src/main.rs"
macro_rules! double {
    ($value:expr) => {{
        let cups = 100;
        let _ = cups;
        $value * 2
    }};
}

fn main() {
    let cups = 3;
    println!("{}", double!(cups));
}
```

```bash
cargo run -q
```

```text
6
```

6, and not 200. Variables that are made inside a macro live in a world of their own. This is called **hygiene**. The two `cups` have the same name, but different colours.

Not protected are paths. If your macro calls `HashMap`, it is looked up at the place of the **caller**. So always write complete paths: `$crate::parse(...)` for things from your own crate (`$crate` always means the crate in which the macro stands), and `::std::collections::HashMap` for others.

### A real use: tests from a table

The most frequent honest reason for a macro in everyday life:

```rust title="src/lib.rs"
/// Cents out of a text such as "3.80".
pub fn cents(text: &str) -> Option<u32> {
    let (euros, rest) = text.split_once('.').unwrap_or((text, "00"));
    if rest.len() != 2 {
        return None;
    }
    euros.parse::<u32>().ok()?.checked_mul(100)?.checked_add(rest.parse().ok()?)
}

#[cfg(test)]
mod tests {
    macro_rules! cases {
        ($($name:ident: $text:literal => $expected:expr;)*) => {
            $(
                #[test]
                fn $name() {
                    assert_eq!(super::cents($text), $expected);
                }
            )*
        };
    }

    cases! {
        ordinary: "3.80" => Some(380);
        whole_euros: "4" => Some(400);
        one_digit: "3.8" => None;
        nonsense: "abc" => None;
        too_much: "99999999.00" => None;
    }
}
```

```bash
cargo test -q --lib -- --format pretty 2>/dev/null | grep '^test'
```

```text title="Example run"
test tests::nonsense ... ok
test tests::one_digit ... ok
test tests::too_much ... ok
test tests::whole_euros ... ok
test tests::ordinary ... ok
test result: ok. 5 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
```

A loop over a table could do almost the same. The difference: with the macro, each case is a test of its own, with its own name, and **all** failures are shown, not only the first one. (The crate `rstest` offers this ready-made.)

### Derive macros

`macro_rules!` can only recognise patterns. For `#[derive(Something)]`, you need more: a real program that reads the fields of a struct. That is a **procedural macro**. It must live in a crate of its own, because it has to be translated **before** your program.

Our goal: `#[derive(Card)]` makes a card out of every struct, with all of its fields. First the trait, in an ordinary crate, and beside it the crate for the macro:

```bash
cd ..
mkdir workshop
cd workshop
cat > Cargo.toml << 'END'
[workspace]
members = ["card", "card-derive"]
resolver = "3"
END
cargo new --lib card -q
cargo new --lib card-derive -q
cat >> card-derive/Cargo.toml << 'END'

[lib]
proc-macro = true
END
cargo add -q -p card-derive syn quote proc-macro2
cargo add -q -p card --path card-derive
```

```rust title="card-derive/src/lib.rs"
use proc_macro::TokenStream;
use quote::quote;
use syn::{Data, DeriveInput, Error, Fields, parse_macro_input};

#[proc_macro_derive(Card, attributes(card))]
pub fn derive_card(input: TokenStream) -> TokenStream {
    let input = parse_macro_input!(input as DeriveInput);
    expand(input).unwrap_or_else(Error::into_compile_error).into()
}

fn expand(input: DeriveInput) -> syn::Result<proc_macro2::TokenStream> {
    let name = &input.ident;
    let Data::Struct(data) = &input.data else {
        return Err(Error::new_spanned(name, "a card can only be made from a struct"));
    };
    let Fields::Named(fields) = &data.fields else {
        return Err(Error::new_spanned(name, "the fields need names"));
    };

    let mut lines = Vec::new();
    for field in &fields.named {
        let ident = field.ident.as_ref().expect("named fields have a name");
        let mut label = ident.to_string();
        let mut skip = false;
        // #[card(skip)] and #[card(label = "...")]
        for attribute in field.attrs.iter().filter(|a| a.path().is_ident("card")) {
            attribute.parse_nested_meta(|meta| {
                if meta.path.is_ident("skip") {
                    skip = true;
                    Ok(())
                } else if meta.path.is_ident("label") {
                    label = meta.value()?.parse::<syn::LitStr>()?.value();
                    Ok(())
                } else {
                    Err(meta.error("only `skip` and `label` are known here"))
                }
            })?;
        }
        if !skip {
            lines.push(quote! {
                text.push_str(&::std::format!("{:<10}{}\n", #label, self.#ident));
            });
        }
    }

    let title = name.to_string();
    let (impl_generics, type_generics, where_clause) = input.generics.split_for_impl();
    Ok(quote! {
        impl #impl_generics ::card::Card for #name #type_generics #where_clause {
            fn card(&self) -> ::std::string::String {
                let mut text = ::std::format!("== {} ==\n", #title);
                #(#lines)*
                text
            }
        }
    })
}
```

```rust title="card/src/lib.rs"
/// Something that can be written on a card.
pub trait Card {
    fn card(&self) -> String;
}

/// `use card::Card` brings both: the trait and the macro.
pub use card_derive::Card;
```

```bash
mkdir card/examples
cat > card/examples/menu.rs << 'END'
use card::Card;

#[derive(Card)]
struct Drink {
    name: String,
    #[card(label = "price")]
    cents: u32,
    #[card(skip)]
    _secret_recipe: String,
}

fn main() {
    let drink = Drink { name: "Latte".into(), cents: 380, _secret_recipe: "cinnamon!".into() };
    print!("{}", drink.card());
}
END
cargo run -q --example menu
```

```text
== Drink ==
name      Latte
price     380
```

The three parts of every derive macro:

1. **syn** makes a tree out of the tokens: `DeriveInput` with name, fields, attributes.
2. Your code walks through the tree.
3. **quote** makes tokens out of a template. `#name` puts a value in, `#( ... )*` repeats.

```mermaid
flowchart TD
  A["Tokens<br/>struct Drink {...}"] -->|"syn"| B["Tree<br/>name, fields"]
  B -->|"your code"| C["What is needed<br/>labels, lines"]
  C -->|"quote"| D["Tokens<br/>impl Card for Drink {...}"]
```

And it is important what happens with **wrong** use. A `panic!` in a macro gives a poor message. With `Error::new_spanned`, the error points exactly to the place:

```bash
cat > card/examples/wrong.rs << 'END'
use card::Card;

#[derive(Card)]
struct Drink {
    #[card(lable = "price")]
    cents: u32,
}

fn main() {}
END
cargo build -q --example wrong 2>&1 | head -6
rm card/examples/wrong.rs
```

```text
error: only `skip` and `label` are known here
 --> card/examples/wrong.rs:5:12
  |
5 |     #[card(lable = "price")]
  |            ^^^^^
```

It looks like a message from the compiler itself. That is the difference between a macro that people like, and one that they curse.

### The other two kinds

| Kind | Looks like | What it may do | Known example |
| --- | --- | --- | --- |
| Derive | `#[derive(X)]` | **Add** something | `Serialize`, `Parser`, `Error` |
| Attribute | `#[x]` above a function | **Replace** what is below it | `#[tokio::main]`, `#[instrument]` |
| Function-like | `x!(...)` | Anything | `sqlx::query!`, `json!` |

`#[tokio::main]` turns your `async fn main` into an ordinary `main` that starts the runtime. `sqlx::query!` even asks the database **while compiling** whether the table exists.

### When not?

Go through this list from the top:

1. Is a **function** enough? Then take it.
2. Is a **generic function** or a **trait** enough? Then take it.
3. Does the number of arguments vary, is a new name to arise, or is code needed for each field? Then `macro_rules!`.
4. Must the fields of a type be read? Then derive. But first look whether there is a finished one.

Macros have a price: longer building, harder to read, weaker help in the editor. `syn` is among the crates that need the most time in many builds.

## Worked example

Lena's twelve lines for the ninth time: types for ids. `OrderId`, `GuestId`, `BranchId`, all with a number inside, that must not be mixed up ([newtype](/programming/rust/26-interface-design/)). Each needs `new`, `Display`, `FromStr` and a prefix, so that one recognises them in the log: `order-17`.

```bash
cd ..
cargo new --lib ids -q
cd ids
```

```rust title="src/lib.rs"
//! Ids that can't be mixed up.

/// The text is not an id of this kind.
#[derive(Debug, PartialEq, Eq)]
pub struct BadId;

/// Makes types for ids. For each one: a doc comment, the name, the prefix.
#[macro_export]
macro_rules! ids {
    ($(
        $(#[$meta:meta])*
        $vis:vis struct $name:ident = $prefix:literal;
    )+) => {
        $(
            $(#[$meta])*
            #[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, PartialOrd, Ord)]
            $vis struct $name(u64);

            impl $name {
                pub const PREFIX: &'static str = $prefix;

                pub const fn new(number: u64) -> Self {
                    Self(number)
                }
            }

            impl ::std::fmt::Display for $name {
                fn fmt(&self, f: &mut ::std::fmt::Formatter<'_>) -> ::std::fmt::Result {
                    ::std::write!(f, "{}-{}", Self::PREFIX, self.0)
                }
            }

            impl ::std::str::FromStr for $name {
                type Err = $crate::BadId;

                fn from_str(text: &str) -> ::std::result::Result<Self, Self::Err> {
                    $crate::number_after(Self::PREFIX, text).map(Self)
                }
            }
        )+
    };
}

/// The actual work is an ordinary function, not a part of the macro.
#[doc(hidden)]
pub fn number_after(prefix: &str, text: &str) -> Result<u64, BadId> {
    let number = text.strip_prefix(prefix).and_then(|rest| rest.strip_prefix('-')).ok_or(BadId)?;
    number.parse().map_err(|_| BadId)
}

#[cfg(test)]
mod tests {
    use super::BadId;

    ids! {
        /// One order at the counter.
        pub struct OrderId = "order";
        struct GuestId = "guest";
    }

    #[test]
    fn there_and_back() {
        let id = OrderId::new(17);
        assert_eq!(id.to_string(), "order-17");
        assert_eq!("order-17".parse(), Ok(id));
        assert_eq!("guest-17".parse::<OrderId>(), Err(BadId));
        assert_eq!("guest-3".parse(), Ok(GuestId::new(3)));
    }
}
```

```bash
cargo clippy -q --all-targets && cargo test -q 2>/dev/null | grep 'test result' | head -1
cd ..
```

```text title="Example run"
test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
```

What makes this macro a good one:

1. **It looks like Rust.** `struct OrderId = "order";` can be understood without a manual.
2. **It passes on what does not concern it:** `$(#[$meta:meta])*` takes all attributes and doc comments along, `$vis:vis` the `pub`.
3. **As little as possible is in the template.** The function `number_after` does the work. It can be tested, and it is compiled only once instead of nine times.
4. **Complete paths**, with `$crate` and `::std`. So it also works in a crate that has a `Result` of its own.

**What you should remember:** A macro is a stamp: pattern in, code out, before the types are checked. Try a function first. If a macro is needed, keep it thin, and look at its result with `cargo expand`.

## Demo lab

1. `./46-macros/setup.sh`, then `cd ~/rust-labs/46-macros`.
2. Three macros with `macro_rules!`: `hashmap!`, `ensure!` (gives back an `Err` if a condition is not met), and `states!` (an enum with `ALL`, `name()` and `FromStr`).
3. A derive macro in `builder-derive`: `#[derive(Builder)]` produces a builder for a struct. The skeleton with `syn` is there.
4. `cargo test --workspace`. The tests also check the error messages of the derive macro.
5. Compare with the solution, then `./46-macros/teardown.sh`.

## Exercises

**Recall**

1. When does a macro run, and what does it get?
2. What does `$( $x:expr ),+` mean?
3. Why must a derive macro be in a crate of its own?

**Apply**

4. Write `max!(a, b, c, ...)` for any number of values.
5. What does `matches!(order, Order::Paid { .. })` presumably produce? Write it down.
6. Write a macro `time_it!("name", { ... })` that measures the duration of a block, prints it and gives back the value of the block.

**Troubleshoot**

7. `error: no rules expected the token ","`. What do you do?
8. Your macro works in your crate. Another one gets `cannot find function helper in this scope`. What is missing?
9. Since you have introduced a derive macro, `cargo build` needs 15 seconds longer. How do you find out whether it is the reason?

**Design**

10. A colleague wants a macro that turns `SELECT name FROM drinks` into code. What do you say about it?
11. Name two reasons for `#[derive(Builder)]` from a crate, and one for writing the builder by hand.
12. How do you test a macro that is supposed to give an error message?

<details>
<summary>Solutions</summary>

1. While compiling, before the types are checked. It gets tokens, that is, program text in pieces.
2. One or more expressions, separated by commas.
3. The compiler has to be able to execute it while it translates your crate. So it must be finished before.
4. `macro_rules! max { ($x:expr) => { $x }; ($x:expr, $($rest:expr),+) => {{ let (a, b) = ($x, max!($($rest),+)); if a > b { a } else { b } }}; }`
5. `match order { Order::Paid { .. } => true, _ => false }`.
6. `macro_rules! time_it { ($name:literal, $body:block) => {{ let start = ::std::time::Instant::now(); let value = $body; ::std::println!("{}: {:?}", $name, start.elapsed()); value }}; }`
7. The call fits to none of the patterns. Often it is a comma at the end: add `$(,)?`.
8. `$crate::` in front of the call, and `helper` must be `pub`.
9. `cargo build --timings` makes a page with the time of each crate. Look for `syn` and for the crate with the macro.
10. It exists already: `sqlx::query!` checks against the real database. Writing one yourself means writing a parser for SQL.
11. For: many structs, changes to fields take effect at once. By hand: `build()` has to check rules between the fields.
12. With `trybuild`: it compiles small files that must fail, and compares the message.

</details>

## Break-fix scenario

Time limit: 20 minutes. `./46-macros/break.sh`, then `~/rust-labs/46-macros-broken`.

**The message:** "Our macro `measure!` writes how many cups are left in the store. Since we have it, the store is empty twice as fast. And the freezer reports 0 degrees."

<details>
<summary>Solution</summary>

1. The test takes one cup, and two are gone. `cargo expand --lib` shows the reason at once: `$value` appears **twice** in the template, once for printing, once for the result. So `take_cup()` is called twice.
2. Repair: evaluate it once, at the beginning: `let value = $value;`, and from then on use only `value`.
3. The second test is also red: `largest!` says that 0 is the largest of -18, -21 and -19. The template begins with `let mut largest = 0;`, a number that nobody has passed. That is necessary only because `$(...)*` also allows **no** number at all. Repair: `+` instead of `*`, and begin with the first number. Now `largest!()` is an error when compiling, and no longer a wrong 0.
4. Lesson: every `$x:expr` may appear only **once** in the template. Who calls the macro sees only one call.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 8 of 10. Explain any wrong answer to yourself before you continue.

```quiz
? When does a macro run?
+ While compiling
- When the program starts
- At each call, while the program is running
! It costs building time, but no run time.

? Which kind stands for a name such as cups in a pattern?
= ident
! expr stands for an expression, ty for a type.

? What does $( ... ),* mean?
- Exactly one, with a comma
+ Any number, separated by commas
- At least two
! A plus sign would mean at least one.

? What does a macro know about the types of its arguments?
- Everything
- Only the size
+ Nothing, it sees only tokens
! The types are checked after it.

? Which command shows the code after all macros?
= cargo expand
! The first thing to do when a macro behaves strangely.

? A variable made inside macro_rules has the same name as one of yours. What happens?
+ Nothing, they are different variables
- Yours is overwritten
- The compiler reports an error
! This is called hygiene.

? How do you refer to your own crate inside a macro?
= $crate | $crate::
! It works also if the macro is used in another crate.

? Which crate turns tokens into a tree?
= syn
! quote does it the other way round: from a template to tokens.

? Why is $value used twice in a template dangerous?
- It does not compile
+ The expression of the caller is executed twice
- The result is of a different type
! Put it into a variable first.

? What is the first choice if you want to avoid repetition?
- A derive macro
- macro_rules
+ A function
! Then generics and traits. Macros come last.
```

## Common mistakes

| Mistake | Effect | Better |
| --- | --- | --- |
| `$x` several times in the template | Executed several times | `let x = $x;` |
| Paths without `$crate` or `::std` | Works only in your own crate | Complete paths |
| `panic!` in a derive macro | A message without a place | `syn::Error::new_spanned` |
| The whole logic in the template | Slow building, hard to test | Call a function |
| A language of your own | Nobody understands it | It should look like Rust |

## In production

- Procedural macros and `build.rs` run on the machine of the developer and in CI, with all rights. Check new ones like any dependency (`cargo deny`, `cargo vet`), and give the CI job no secrets that the build does not need.
- `cargo build --timings` shows which macros cost time.
- For a public macro: tests with `trybuild`, and an example in the documentation with the code that it produces.

## The same idea in other languages

| | Rust | [Python](/programming/python/33-bytecode/) | Go | C |
| --- | --- | --- | --- | --- |
| Means | Macros | Decorators, metaclasses | `go generate` | `#define` |
| When | Compiling | At run time, when importing | Before compiling, by hand | Before compiling, only text |
| Protected from name clashes | Yes | Yes | Not applicable | No |
| Result visible | `cargo expand` | Only by trying | Ordinary files in the project | `gcc -E` |

Go deliberately has no macros. There, code is generated as a file, and is checked in. That is more cumbersome, but everybody can read it.

## Oral questions

1. What is the difference between a macro and a function? (See [The basics first](#the-basics-first).)
2. Explain hygiene, and what it does **not** cover. ([Hygiene](#hygiene))
3. How does a derive macro work, from the token to the finished `impl`? ([Derive macros](#derive-macros))
4. Which risks do procedural macros have? ([Why this matters](#why-this-matters))
5. When do you write a macro, and when not? ([When not?](#when-not))

## Cheat sheet

```rust norun
macro_rules! name {
    ($a:expr, $b:ident) => { ... };          // rules from top to bottom
    ($($x:expr),* $(,)?) => {{ $( f($x); )* }};
}
#[macro_export]                              // visible for other crates
$crate::helper()                             // a path into your own crate
stringify!($x)  concat!("a", "b")            // text out of tokens
```

```bash norun
cargo expand --lib path::to::module
cargo build --timings
```

## Primary sources

- [The Rust Reference: macros by example](https://doc.rust-lang.org/reference/macros-by-example.html) and [procedural macros](https://doc.rust-lang.org/reference/procedural-macros.html)
- [The Little Book of Rust Macros](https://lukaswirth.dev/tlborm/)
- [syn](https://docs.rs/syn) and [quote](https://docs.rs/quote)
- [proc-macro-workshop by David Tolnay](https://github.com/dtolnay/proc-macro-workshop): five exercises, the best ones there are
- [serde issue 2538: precompiled binary](https://github.com/serde-rs/serde/issues/2538)

```next
win You can cut stamps now. And you know when three cards by hand are quicker.
hook Until now, we have always asked politely: "Open this file", "Give me memory". The standard library passed it on. But to whom? Behind the counter sits somebody who decides about everything on this computer. Time to speak to them directly.
/programming/rust/47-linux/ | Linux from Rust
```
