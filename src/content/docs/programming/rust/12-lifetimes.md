---
title: Lifetimes
description: What 'a really means, when you must write it, functions and structs that give back views, 'static, and how to avoid lifetimes when they get in the way.
sidebar:
  label: Lifetimes
  order: 12
---

*Tested with Rust 1.100.1 (edition 2024). Time: about 75 minutes with the lab.*

```story
Mira finds a coat that a guest has forgotten. In the pocket is a cloakroom ticket from the theatre next door: number 17. She goes there with it.
The theatre was closed in spring. In the building is a bicycle shop now. The ticket is perfectly fine. Only what it stands for no longer exists.
"Somebody should have written on the ticket how long it is valid," says Mira. This is precisely what you will do today. The strange `'a` in Rust is nothing but this: a remark on a ticket.
```

```guess
? You write `'a` into the first line of a function. How much longer does the value live because of it?
- Until the end of the program
- Until the end of the calling function
+ Not one moment longer
! This is the most frequent misunderstanding about lifetimes. `'a` does not **change** anything. It only **describes** what is true anyway, so that the compiler can check it. The remark on the ticket does not keep the theatre open.
```

## The basics first

### What the compiler wants to know

```bash
cargo new lifetimes -q
cd lifetimes
```

A function gets two texts and gives back the longer one:

```rust fails
fn main() {
    println!("{}", longer("Espresso", "Tea"));
}

fn longer(a: &str, b: &str) -> &str {
    if a.len() >= b.len() { a } else { b }
}
```

```text
error[E0106]: missing lifetime specifier
 --> src/main.rs:5:32
  |
5 | fn longer(a: &str, b: &str) -> &str {
  |              ----     ----     ^ expected named lifetime parameter
  |
  = help: this function's return type contains a borrowed value, but the signature does not say whether it is borrowed from `a` or `b`
help: consider introducing a named lifetime parameter
  |
5 | fn longer<'a>(a: &'a str, b: &'a str) -> &'a str {
  |          ++++     ++          ++          ++

For more information about this error, try `rustc --explain E0106`.
error: could not compile `lifetimes` (bin "lifetimes") due to 1 previous error
```

The message contains the question: *"the signature does not say whether it is borrowed from `a` or `b`"*.

Why is this important? Think of the caller. It gets a ticket, a `&str`. How long is it valid? As long as the text behind it lives. But **which** text, the first or the second? This can only be known when the program runs. The compiler checks the caller, though, by looking only at the first line of the function. So this line must say it.

### The answer

```rust
fn main() {
    println!("{}", longer("Espresso", "Tea"));
}

fn longer<'a>(a: &'a str, b: &'a str) -> &'a str {
    if a.len() >= b.len() { a } else { b }
}
```

```text
Espresso
```

Read it like a sentence:

```boxes
title fn longer<'a>(a: &'a str, b: &'a str) -> &'a str
row
seg <'a> | there is a span of time, we call it 'a | purple | 1.4
seg a: &'a str | a is valid during 'a | blue | 1.4
seg b: &'a str | b, too | blue | 1.4
seg -> &'a str | then the result is also valid during 'a | green | 1.8
```

Or shorter: **"The result may come from `a` or `b`. So use it only as long as both are still there."**

- A name with a small mark in front, `'a`, is a **lifetime**. You say "tick a". Any name is possible, `'a` is the habit.
- `<'a>` after the function name introduces it, as `let` introduces a variable.

### The compiler uses it for checking

```rust fails
fn main() {
    let first = String::from("Espresso");
    let winner;
    {
        let second = String::from("Tea");
        winner = longer(&first, &second);
    }
    println!("{winner}");
}

fn longer<'a>(a: &'a str, b: &'a str) -> &'a str {
    if a.len() >= b.len() { a } else { b }
}
```

```text
error[E0597]: `second` does not live long enough
 --> src/main.rs:6:33
  |
5 |         let second = String::from("Tea");
  |             ------ binding `second` declared here
6 |         winner = longer(&first, &second);
  |                                 ^^^^^^^ borrowed value does not live long enough
7 |     }
  |     - `second` dropped here while still borrowed
8 |     println!("{winner}");
  |                ------ borrow later used here

For more information about this error, try `rustc --explain E0597`.
error: could not compile `lifetimes` (bin "lifetimes") due to 1 previous error
```

You may object: "But `Espresso` is longer, and `first` is still alive!" True. But the compiler does not run the program. It reads the contract: valid only as long as **both**. And `second` is gone at the bracket.

```scene
title The ticket is only valid as long as both theatres are open
f house 0,0 "first" "lives until the end"
s house 0,1.5 "second" "lives in the block"
w letter 60,0.75 "winner" "valid: both"
u person 100,0.75 "println!" "uses it"
step `winner` could come from `first` or from `second`. | f>w "'a" blue ; s>w "'a" blue | hi w
step The block ends. `second` is freed. | s>s "" red | hi s
step From now on, the ticket is no longer valid, even if it points to `first` today. | s>w "gone" red | hi w
step Here it is used nevertheless. Error. | w>u "?" red | hi u
```

:::tip[First visit?]
You now know what a lifetime is. In daily work, you write them rarely, because the compiler fills in the simple cases itself. Read the [three rules](#why-you-have-not-needed-it-until-now), do the lab, and take the tip: **if in doubt, own the value.**
:::

## Why this matters

Many programs are slow because they copy the same text again and again. A parser that reads a file of 2 GB and makes a new `String` for each word needs ten times as long as one that only shows views. In C, people write the fast version and hope. Every few months, one of these programs is in the news, because a view was still in use when the text had gone.

Lifetimes are the reason why you can dare to write the fast version in Rust. The compiler proves that no view lives too long. There is no other widely used language that offers this.

## Objectives

After this page you can:

- explain in your own words what `'a` says and what it does not do
- say when you must write lifetimes, and when they are filled in
- write functions and structs that give back views
- read the errors `E0106`, `E0597` and `E0621`
- explain what `'static` means, and what it does not mean
- decide when to own instead of borrowing

## Prerequisites

- [Borrowing](/programming/rust/09-borrowing/), above all [no sign to a house that is gone](/programming/rust/09-borrowing/#no-sign-to-a-house-that-is-gone)
- [Structs and methods](/programming/rust/11-structs/)

## Mental model

```mermaid
flowchart LR
  I["input<br/>&'a str"] -->|"the function looks into it"| F["function"]
  F --> O["output<br/>&'a str"]
  O -.->|"points into"| I
  I2["other input<br/>&str"] --> F
```

**A lifetime connects an output with the input from which it was borrowed.** Nothing else. When you see a signature with lifetimes, look for the same letters on both sides of the `->`: there runs the connection.

- `&'a str` in, `&'a str` out: the output hangs on this input.
- An input **without** the letter is not connected. The output does not care when it goes.

## In depth

### Why you have not needed it until now

You have already written such functions: `fn first_word(text: &str) -> &str`. Why was there no question? Because the compiler fills in the obvious. This is called **elision**, and it has three rules:

1. Each reference in the parameters gets its own lifetime.
2. If there is exactly **one** input lifetime, the output gets it.
3. If there is a `&self` or `&mut self`, the output gets the lifetime of `self`.

| You write | The compiler reads |
| --- | --- |
| `fn first_word(text: &str) -> &str` | `fn first_word<'a>(text: &'a str) -> &'a str` (rule 2) |
| `fn name(&self) -> &str` | `fn name<'a>(&'a self) -> &'a str` (rule 3) |
| `fn longer(a: &str, b: &str) -> &str` | Two inputs, no `self`: nothing fits. **You must say it** |

These rules cover far more than nine tenths of all functions.

### Only one of the inputs

If the result can come only from one parameter, say exactly this:

```rust
fn main() {
    let line = String::from("branch=harbour");
    let value;
    {
        let key = String::from("branch");
        value = value_of(&line, &key);
    }
    println!("{value:?}");
}

fn value_of<'a>(line: &'a str, key: &str) -> Option<&'a str> {
    line.strip_prefix(key)?.strip_prefix('=')
}
```

```text
Some("harbour")
```

The result hangs only on `line`. `key` may go before, and it does. If you had written `'a` on both, this program would be refused without need. So: **as few connections as possible, as many as true.**

And if you forget a connection that exists, the compiler notices it in the function:

```rust fails
fn main() {
    println!("{}", pick("a", "b"));
}

fn pick<'a>(a: &'a str, b: &str) -> &'a str {
    if a.is_empty() { b } else { a }
}
```

```text
error[E0621]: explicit lifetime required in the type of `b`
 --> src/main.rs:6:23
  |
6 |     if a.is_empty() { b } else { a }
  |                       ^ lifetime `'a` required
  |
help: add explicit lifetime `'a` to the type of `b`
  |
5 | fn pick<'a>(a: &'a str, b: &'a str) -> &'a str {
  |                             ++

For more information about this error, try `rustc --explain E0621`.
error: could not compile `lifetimes` (bin "lifetimes") due to 1 previous error
```

The help proposes to connect `b` as well. Here, this is right, because the result really may come from `b`. Remember the two directions: a connection **too few** is an error in the function, and one **too many** is a problem for the callers.

### Structs that hold a view

```rust fails
struct Entry {
    branch: &str,
    cups: u32,
}

fn main() {}
```

```text
error[E0106]: missing lifetime specifier
 --> src/main.rs:2:13
  |
2 |     branch: &str,
  |             ^ expected named lifetime parameter
  |
help: consider introducing a named lifetime parameter
  |
1 ~ struct Entry<'a> {
2 ~     branch: &'a str,
  |

For more information about this error, try `rustc --explain E0106`.
error: could not compile `lifetimes` (bin "lifetimes") due to 1 previous error
```

A struct with a view needs a remark, too: how long is the whole thing valid?

```rust
#[derive(Debug)]
struct Entry<'a> {
    branch: &'a str,
    cups: u32,
}

impl<'a> Entry<'a> {
    fn parse(line: &'a str) -> Option<Self> {
        let (branch, cups) = line.split_once(';')?;
        Some(Entry { branch, cups: cups.trim().parse().ok()? })
    }

    fn branch(&self) -> &'a str {
        self.branch
    }
}

fn main() {
    let text = String::from("harbour;148\nstation;212\nbroken\n");
    let mut entries = Vec::new();
    for line in text.lines() {
        if let Some(entry) = Entry::parse(line) {
            entries.push(entry);
        }
    }
    println!("{entries:?}");
    println!("{} cups", entries[0].cups + entries[1].cups);
    let first = entries[0].branch();
    drop(entries);
    println!("{first}");
}
```

```text
[Entry { branch: "harbour", cups: 148 }, Entry { branch: "station", cups: 212 }]
360 cups
harbour
```

- `Entry<'a>` means: "an entry that contains a view which is valid during `'a`". An `Entry` may not live longer than the text in which it looks.
- `impl<'a> Entry<'a>`: first introduce the name, then use it.
- `.ok()?`: turns a `Result` into an `Option`, and leaves with `None` if it failed.
- `branch()` gives back `&'a str`, not `&str`. The difference is fine and important: the result hangs on the **text**, not on the `Entry`. That is why `first` is still valid after `drop(entries)`. With `-> &str`, rule 3 would connect it with `self`, and `drop(entries)` would be an error.

Not a single letter of the text was copied here.

### Own or borrow in structs?

Beginners put `&str` into every struct, "because it is faster". Then the lifetime spreads: whoever contains an `Entry<'a>` needs an `<'a>` himself, and so on through the whole program. And a struct with a view into something can never be stored together with that something.

| The struct lives | Take |
| --- | --- |
| Short, within one function, while the text exists (parser, iterator, view) | `&'a str` |
| Long: in a list, in the state of a service, across threads, in the answer of a function | `String` |
| You are not sure | `String` |

The rule of thumb: **structs own their data.** Change it when a measurement gives you a reason.

### The struct that contains itself

Sooner or later, everybody tries this:

```rust norun
struct Document {
    text: String,
    words: Vec<&str>, // views into text?
}
```

It does not work, whatever `'a` you write. Why? If the `Document` is moved, for example into a list, its address changes. In general, references into oneself would then point into nothing. Rust has no form to describe this. The solutions:

- Keep the text and the views separate: the caller holds the text, `Document<'a>` only the views.
- Store **positions** instead of views: `words: Vec<(usize, usize)>` or `Vec<Range<usize>>`, and cut out when needed.

The second is the same trick as on the page about borrowing: numbers instead of signs.

### 'static

`'static` is the longest lifetime: until the end of the program. All texts in quotes have it, because they stand in the program file.

```rust
fn main() {
    let fixed: &'static str = "Espresso";
    println!("{fixed} {}", state(2));
}

fn state(n: u8) -> &'static str {
    match n {
        0 => "off",
        _ => "on",
    }
}
```

```text
Espresso on
```

Now you also know why `state_name` had to say `&'static str`: there is no reference among the inputs on which the result could hang.

You also meet `'static` as a condition, above all with threads: `T: 'static`. (`T` stands for any type. What stands behind the colon is a condition that this type must meet. More on this in [Traits](/programming/rust/17-traits/).) There, it does **not** mean "must live for ever". It means: **"contains no borrowed parts that could expire."** A `String` fulfils this, because it owns everything. A `&'a str` does not. So if the compiler says `argument requires that x is borrowed for 'static`, the solution is hardly ever to write `'static` somewhere. It is: **give an owned value, not a view.**

### More than one, and conditions

Sometimes two lifetimes are right, and one must be longer than the other:

```rust
struct Parser<'text> {
    rest: &'text str,
}

impl<'text> Parser<'text> {
    fn next_word(&mut self) -> Option<&'text str> {
        let start = self.rest.trim_start();
        if start.is_empty() {
            return None;
        }
        let end = start.find(' ').unwrap_or(start.len());
        let (word, rest) = start.split_at(end);
        self.rest = rest;
        Some(word)
    }
}

fn main() {
    let text = String::from("two latte to go");
    let mut parser = Parser { rest: &text };
    let first = parser.next_word();
    let second = parser.next_word();
    println!("{first:?} {second:?} rest {:?}", parser.rest);
}
```

```text
Some("two") Some("latte") rest " to go"
```

In `next_word(&mut self) -> Option<&'text str>`, two lifetimes are hidden: the short one of `&mut self` (only for the call), and `'text`. If the result hung on `&mut self`, `first` would keep the parser locked, and the second call would be a conflict with two writers. Because we wrote `'text`, the words hang only on the text. This one letter decides whether the type can be used. Give the lifetime a speaking name when there are several.

The condition `'long: 'short` reads "`'long` lives at least as long as `'short`". You rarely need to write it, but you will see it in error messages and in libraries.

### `'_`: "there is one, but it is not interesting"

`fn fmt(&self, f: &mut fmt::Formatter<'_>)`: the `Formatter` contains a view. With `'_`, you make this visible without giving it a name. Some teams switch on the check `elided_lifetimes_in_paths`, so that nobody forgets it.

### What the compiler cannot see

The check is careful: it accepts only what it can prove. So there are correct programs that it refuses, though fewer with each version. A known case is a function that looks into a map, returns the found reference, and otherwise inserts something. If you are sure that you are right and the compiler says no, ask first whether a small change helps (look up again, or take a method such as `entry`). It nearly always does.

## Worked example

A small reader for configuration lines. `port = 8080 # the web shop`. We want name and value as views into the text, without copying.

**1. The type.** Both views come from the same text, so one lifetime is enough:

```rust norun
struct Setting<'t> {
    name: &'t str,
    value: &'t str,
}
```

**2. The function for one line.** One input, so the compiler could fill it in. We write `Option<Setting<'_>>`, so that the reader sees: here is a view in it.

**3. The function that searches** gets two texts. On which one does the result hang? On the text, not on the name that we look for:

```rust
#[derive(Debug, PartialEq)]
struct Setting<'t> {
    name: &'t str,
    value: &'t str,
}

fn parse_line(line: &str) -> Option<Setting<'_>> {
    let content = match line.split_once('#') {
        Some((before, _comment)) => before,
        None => line,
    };
    let (name, value) = content.split_once('=')?;
    Some(Setting { name: name.trim(), value: value.trim() })
}

fn lookup<'t>(text: &'t str, name: &str) -> Option<&'t str> {
    for line in text.lines() {
        if let Some(setting) = parse_line(line)
            && setting.name == name
        {
            return Some(setting.value);
        }
    }
    None
}

fn main() {
    let text = String::from("# Blue Cup\nport = 8080 # the web shop\nname=station\n");
    println!("{:?}", parse_line("port = 8080 # x"));

    let port = {
        let wanted = String::from("port");
        lookup(&text, &wanted)
    };
    println!("{port:?} {:?}", lookup(&text, "color"));
}
```

```text
Some(Setting { name: "port", value: "8080" })
Some("8080") None
```

**4. Check the connection.** `wanted` dies at the inner bracket, and `port` is still used afterwards. It compiles, because the signature says that the result hangs only on `text`. If you write `name: &'t str` as well, exactly this program breaks. Try it.

**5. And now the honest question:** was it worth it? For a configuration of 20 lines: no. `String` would have been simpler and just as good. For the log analyser with 100 million lines, it is the difference between one minute and ten.

**What you should remember:** when writing a signature, ask "**into which input does the result look?**" and put the letter there, and only there.

## Demo lab

1. `./12-lifetimes/setup.sh`, then `cd ~/rust-labs/12-lifetimes`.
2. The program reads an access log of the web shop. All views, no copies. The lifetimes are missing. `TASK.md` lists the functions.
3. Before `cargo check`, decide for each function on paper: into which input does the result look? Does elision do it, or must you write something?
4. Write the lifetimes. No `'static`, no `clone`, no `String` in the structs.
5. `cargo run -q | diff - expected.txt && echo "Same!"`
6. Make a wrong connection on purpose: in `find_status`, put the same letter on both parameters. Which line in `main` breaks, and why?
7. `./12-lifetimes/teardown.sh`

## Exercises

**Recall**

1. What does `'a` in a signature say? What does it not do?
2. Which three rules fill in lifetimes?
3. What does `T: 'static` mean for a type such as `String`?

**Apply**

4. Write `fn shorter<'a>(...)` that gives back the shorter of two slices `&[i32]`.
5. Write a struct `Excerpt<'a>` with a part of a text and a method `fn words(&self) -> usize`.
6. Write `fn split_header(line: &str) -> Option<(&str, &str)>` for `Name: value`. Do you need lifetimes?

**Troubleshoot**

7. `missing lifetime specifier`, and the help proposes `'static`. The function builds a text with `format!`. Is the help right?
8. `text does not live long enough` when pushing into a list that was created **before** the text. What is the reason, and what are two repairs?
9. After adding a method `fn first(&mut self) -> &str`, a second call is an error as long as the first result is in use. Why, and what could the signature look like?

**Design**

10. A struct `Request` in a web service: `&'a str` or `String`? The request is handed to a background job.
11. In a review, you see a struct with three lifetimes. Which questions do you ask?
12. Your team argues: "Lifetimes are too difficult, we `clone` everything." What is right about it, and what is not?

<details>
<summary>Solutions</summary>

1. The result is valid only as long as the marked inputs. It does not make anything live longer.
2. Each input reference its own; one input: the output gets it; with `self`: the output gets that of `self`.
3. That it contains no borrowed parts that can expire. A `String` always fulfils it.
4. and 5. and 6.

   ```rust
   fn main() {
       println!("{:?}", shorter(&[1, 2, 3], &[4]));
       let text = String::from("Two Latte. One Tea.");
       let excerpt = Excerpt { part: &text[..10] };
       println!("{:?} has {} words", excerpt.part, excerpt.words());
       println!("{:?} {:?}", split_header("Host: x.example"), split_header("nothing"));
   }

   fn shorter<'a>(a: &'a [i32], b: &'a [i32]) -> &'a [i32] {
       if a.len() <= b.len() { a } else { b }
   }

   struct Excerpt<'a> {
       part: &'a str,
   }

   impl Excerpt<'_> {
       fn words(&self) -> usize {
           self.part.split_whitespace().count()
       }
   }

   fn split_header(line: &str) -> Option<(&str, &str)> {
       let (name, value) = line.split_once(':')?;
       Some((name.trim(), value.trim()))
   }
   ```

   ```text
   [4]
   "Two Latte." has 2 words
   Some(("Host", "x.example")) None
   ```

   For the last one, none: there is only one input (rule 2).
7. No. A text that is created in the function cannot be given back as a view. `-> String`.
8. The text is freed before the list. Create the text before the list, or let the list hold `String`.
9. By rule 3, the result hangs on `&mut self`, so the loan for changing goes on. If the text comes from outside, write `-> &'text str`, as in the parser above. If the struct owns the text, use `&self` if nothing changes.
10. `String`. The job lives longer than the handler. Views would not survive.
11. Must it borrow at all? Do the three really have different lengths, or would one do? Do they have speaking names?
12. Right: owning is simpler, and in most places the cost cannot be measured. Wrong: in hot paths (parsers, protocols), it costs much, and one must be able to **read** the lifetimes of libraries in any case.

</details>

## Break-fix scenario

Time limit: 15 minutes. `./12-lifetimes/break.sh`, then `~/rust-labs/12-lifetimes-broken`.

**The message:** "I have a cache for names. The compiler complained about lifetimes, so I tried everything that it proposed: `'a`, then `'static`. Now it is complaining about things that are not even wrong."

<details>
<summary>Solution</summary>

1. The struct is `Cache { names: Vec<&'static str> }`, and names are pushed that are read at run time. They are not `'static`. The messages say `argument requires that name is borrowed for 'static`.
2. Ask the question of the design: how long does the cache live? Longer than any single name. **So it must own them.** `names: Vec<String>`, and in `add`: `self.names.push(name.to_string())`.
3. `longest(&self) -> &str` then needs no lifetimes: rule 3.
4. Now one line in `add` complains: `contains` wants a `&String`, and you have a `&str`. Ask instead whether there is one that is equal: `self.names.iter().any(|known| known == name)`. `any` goes through the list, and is `true` as soon as the condition fits once. And the parameter of `add` becomes `name: &str`.
5. All errors had the same cause. Each proposal of the compiler had been right in its place. But no local repair can answer who should own something.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does writing `'a` change about how long a value lives?
+ Nothing
- It lives until the end of `'a`
- It is never freed
! It describes a relation, so that the compiler can check it.

? `fn f(text: &str) -> &str` compiles without `'a`. Why?
- Because `&str` is always `'static`
+ Because with one input, the relation is clear
- Because the compiler does not check it
! Rule 2 of the elision.

? `fn longer<'a>(a: &'a str, b: &'a str) -> &'a str`. How long is the result valid?
- As long as `a`
- As long as the longer-living one
+ As long as both are valid
! So as long as the shorter-living one.

? Which lifetime do texts in quotes have? Type it with the tick.
~ 'static
~ static
! They stand in the program file.

? A struct has a field `&str`. What is missing in `struct Entry { name: &str }`?
+ A lifetime: `struct Entry<'a> { name: &'a str }`
- `pub`
- `#[derive(Copy)]`
! Error E0106.

? A function builds a text with `format!`. What should it give back?
- `&str`
- `&'static str`
+ `String`
! The text belongs to the function and would be gone.

? What does the condition `T: 'static` mean?
- T lives until the end of the program
+ T contains no borrowed parts that can expire
- T is a constant
! A `String` fulfils it.

? The result comes only from the first of two parameters. Where do you write `'a`?
- On both parameters and the result
+ On the first parameter and the result
- Only on the result
! The fewer connections, the freer the caller.

? You are not sure whether a struct should hold `&str` or `String`. What do you take?
- `&str`, because it is faster
+ `String`
- Both
! Owning is simple. Optimise when you have measured.

? `fn name(&self) -> &str`. On what does the result hang?
+ On `self`
- On nothing
- On the caller
! Rule 3.
```

## Common mistakes

- **Sprinkling `'a` until it compiles.** Ask instead: into which input does the result look?
- **`'static` as a repair.** It hides the question of the owner and makes the function unusable for normal values.
- **`&'a mut self` with the `'a` of the struct.** Then the thing stays borrowed for its whole life, and can be used exactly once. If you see this, remove the `'a` from the `self`.
- **Views in structs that live long.**
- **Believing that you have to master lifetimes in order to use Rust.** With `String`, `Vec`, IDs and `clone` at the edges, people write large services with a handful of `'a`.

## In production

- **Zero-copy with serde:** `#[derive(Deserialize)] struct Event<'a> { name: &'a str }` reads JSON without copying the texts. It is much faster for large amounts, but the buffer must live as long as the events.
- **`Cow<'a, str>`** ("clone on write") is either a view or an owner. Useful for functions that rarely need to change something: `String::from_utf8_lossy` gives one.
- **`bytes::Bytes` and `Arc<str>`:** shared ownership instead of lifetimes, very common in network services.
- **Async tasks** (`tokio::spawn`) demand `'static`. This is why you see so many `clone` before a `spawn`. They are cheap if there is an `Arc` inside.

## The same idea in other languages

Python, Go and Java have no lifetimes, because their garbage collector keeps everything alive to which a sign still points. This is comfortable, and it can surprise you: in Go, a tiny slice of 10 bytes keeps the whole file of 1 GB in memory, because it looks into it. In C and C++, the same relations exist as in Rust, but only in the documentation: "the returned pointer is valid until the next call". Whoever does not read it has a use after free.

| | Rust | Go, Python | C |
| --- | --- | --- | --- |
| How long is a view valid? | Stands in the type | As long as you have it | Stands in the manual, perhaps |
| Who checks? | The compiler | The garbage collector, by keeping it alive | Nobody |

## Oral questions

1. *Explain `'a` without using the words "how long something lives".* Strong answer: it connects an output with the input from which it is borrowed. ([Mental model](#mental-model))
2. *Why does `longer` need a lifetime, and `first_word` does not?* ([Why you have not needed it](#why-you-have-not-needed-it-until-now))
3. *When do you put a reference in a struct?* ([Own or borrow](#own-or-borrow-in-structs))
4. *What does `'static` mean in `&'static str` and in `T: 'static`?* ([static](#static))
5. *Why can a struct not hold views into its own field?* ([The struct that contains itself](#the-struct-that-contains-itself))

## Cheat sheet

| Situation | Write |
| --- | --- |
| One input, output looks into it | `fn f(x: &str) -> &str` |
| Method, output looks into `self` | `fn f(&self) -> &str` |
| Output from one of two | `fn f<'a>(a: &'a str, b: &'a str) -> &'a str` |
| Only from the first | `fn f<'a>(a: &'a str, b: &str) -> &'a str` |
| Struct with a view | `struct S<'a> { x: &'a str }`, `impl<'a> S<'a>` |
| Output looks into the text, not into the struct | `fn next(&mut self) -> &'a str` |
| Fixed text | `&'static str` |
| New text | `String` |

| Error | Question |
| --- | --- |
| E0106 | Into which input does the output look? |
| E0597 | Who goes before the view? |
| E0621, "may not live long enough" | Is the connection written down wrongly? |
| "borrowed for `'static`" | Should you give an owned value? |

## Primary sources

- [The Rust Programming Language, chapter 10.3: lifetimes](https://doc.rust-lang.org/book/ch10-03-lifetime-syntax.html)
- [The Rust Reference: lifetime elision](https://doc.rust-lang.org/reference/lifetime-elision.html)
- [The Rustonomicon: lifetimes](https://doc.rust-lang.org/nomicon/lifetimes.html)

```next
You can read the remark on the ticket, and you know the best trick: if in doubt, own.
You have all the tools now. But tools are not yet a craft. What do you do when the compiler refuses a program for the third time and each proposal makes it worse? There is a method for this. It fits on one page, and it takes the fear away.
/programming/rust/13-borrow-checker/ | Working with the borrow checker
```
