---
title: Strings and slices
description: String and &str, views of parts of lists, what UTF-8 is, why you cannot write text[0], and the methods for daily work with text.
sidebar:
  label: Strings and slices
  order: 10
---

*Tested with Rust 1.100.1 (edition 2024). Time: about 90 minutes with the lab.*

```story
The airport branch has guests from all over the world. This morning, `Zoë` ordered a tea, and `José`, `李雷` and somebody whose name is just `🙂`.
The old Bruna prints "ZoÃ«" on the cups. Zoë is polite about it. She is used to it.
"The label has room for eight characters," says Lena. "Simply cut off after eight." You are about to say "easy". Then you ask yourself: eight **what**?
```

```guess
? What does `"Zoë".len()` give in Rust?
- 3
+ 4
- 5
! `len` counts **bytes**, not letters. Z and o need one byte each, ë needs two. The question "how long is this text?" has at least three correct answers. On this page, you learn which one you want.
```

## The basics first

### A view of a part: the slice

Do you want to pass on only a part of a list? Then you need not copy it. You can show a **window** into it:

```bash
cargo new text -q
cd text
```

```rust
fn main() {
    let week = [310, 295, 402, 388, 510, 620, 180];
    let weekend = &week[5..7];
    println!("{weekend:?}, {} days", weekend.len());
    println!("{:?}", &week[..2]);
    println!("{:?}", &week[4..]);
    println!("{}", total(&week));
    println!("{}", total(&week[5..]));
}

fn total(days: &[i32]) -> i32 {
    let mut sum = 0;
    for cups in days {
        sum += cups; // without *: a borrowed number can be added, too
    }
    sum
}
```

```text
[620, 180], 2 days
[310, 295]
[510, 620, 180]
2705
800
```

Such a window is called a **slice**. Its type is `&[i32]`: "a view of some `i32` in a row".

```boxes
title &week[5..7] is a window: where it begins, and how long it is
row week
seg 310 | 0 | gray
seg 295 | 1 | gray
seg 402 | 2 | gray
seg 388 | 3 | gray
seg 510 | 4 | gray
seg 620 | 5 | green
seg 180 | 6 | green
row weekend
seg pointer | to number 5 | blue
seg length | 2 | blue
```

- The numbers in the brackets are a range, as with loops: `5..7` is 5 and 6. If you leave out one side, it means "from the beginning" or "to the end". `[..]` is everything.
- A slice consists of an address and a length, 16 bytes. It **borrows**. So all rules of the last page are valid for it.
- The function `total` takes a whole list or a part of it, from an array or from a `Vec`. That is why `&[i32]` is a better parameter than `&Vec<i32>`.
- If the window goes beyond the end, the program panics.

### The same for text: `&str`

Now you can understand why there are two types for text:

```cards
box | `String` | The **owner** of a text in the heap. It can grow and shrink. Pointer, length, capacity.
eye | `&str` | A **view** of a text that belongs to somebody else. Pointer and length. It cannot grow.
```

```rust
fn main() {
    let order = String::from("Latte with sugar");
    let drink: &str = &order[0..5];
    let extra: &str = &order[11..];
    let fixed: &str = "Espresso";
    println!("{drink} / {extra} / {fixed}");
}
```

```text
Latte / sugar / Espresso
```

```scene
title Three views, two different owners
a eye 0,0 "drink" "start 0, length 5"
b eye 0,1.2 "extra" "start 11, length 5"
c eye 0,2.4 "fixed" "length 8"
h box 100,0.6 "Heap" "Latte with sugar"
f file 100,2.4 "Program file" "Espresso"
a>h "" blue
b>h "" blue
c>f "" green
```

A `&str` can look into a `String`, into a part of it, or into the program file, where all texts in quotes stand. The function that gets it need not care. So the rule for daily work is:

> **Parameters: `&str`. Own fields and results that you create: `String`.**

```rust
fn main() {
    let owned = String::from("Ada");
    println!("{}", greet(&owned));
    println!("{}", greet("Ben"));
    println!("{}", greet(&owned[..1]));
}

fn greet(name: &str) -> String {
    format!("Hello {name}")
}
```

```text
Hello Ada
Hello Ben
Hello A
```

`&owned` is actually a `&String`. Rust turns it into a `&str` by itself (*deref coercion*). So the caller has no work.

### From one to the other

```rust
fn main() {
    let view: &str = "Latte";
    let a: String = view.to_string();
    let b: String = String::from(view);
    let c: String = view.to_owned();
    let d: &str = &a;
    let e: &str = a.as_str();
    println!("{a} {b} {c} {d} {e}");
}
```

```text
Latte Latte Latte Latte Latte
```

From `&str` to `String` always costs a rental and a copy. The three forms do the same. Take the one you like, and stay with it. From `String` to `&str` costs nothing.

:::tip[First visit?]
Window, owner, view: this is the core. Read [Letters are not bytes](#letters-are-not-bytes) as well, because it will bite you otherwise. The table of methods is for looking things up.
:::

## Why this matters

In 2015, a single text message with some Arabic characters made iPhones restart. When the text was too long for the notification, the system cut it in the middle of a character, and the program that should draw it could not deal with the rest. For days, people sent it to each other as a joke.

Names, addresses, search terms, file names: they come from people, and people live everywhere. A program that treats text as "a row of letters" works in the test with `Ada` and fails with `Zoë`. Rust does not make this easier. It makes it **visible**, and that is better.

## Objectives

After this page you can:

- take a part of a list or a text without copying
- choose between `String` and `&str`, `Vec<T>` and `&[T]`
- explain what UTF-8 is, and why `text[0]` does not exist
- count bytes, characters and what a person regards as a letter
- cut a text without a panic
- search, replace, split, join and clean text
- deal with bytes that are no valid text

## Prerequisites

- [Borrowing](/programming/rust/09-borrowing/)
- [Stack and heap](/programming/rust/07-stack-and-heap/): what a `String` looks like inside

## Mental model

```mermaid
flowchart LR
  subgraph own["Owner, can grow"]
    S["String"]
    V["Vec&lt;T&gt;"]
  end
  subgraph view["View, borrowed"]
    s["&str"]
    v["&[T]"]
  end
  S -->|"&s, &s[0..5]"| s
  V -->|"&v, &v[1..3]"| v
  A["array [T; N]"] -->|"&a"| v
  L["text in quotes"] --> s
  s -->|"to_string(), costs"| S
  v -->|"to_vec(), costs"| V
```

Two pairs with the same relation: `String` is to `&str` as `Vec<T>` is to `&[T]`. The owner is the **book**, the view is a **finger on a line** of the book. You can have many fingers, but the book must stay where it is as long as they point.

## In depth

### Letters are not bytes

A computer stores only numbers. So each character needs a number. **Unicode** is the table for it: `A` is 65, `ë` is 235, `李` is 26446, `🙂` is 128578. More than 150,000 characters are in it.

**UTF-8** is the way in which these numbers are written as bytes. Frequent characters are short, rare ones long:

```rust
fn main() {
    for text in ["A", "ë", "李", "🙂"] {
        println!("{text}  {} bytes  {:02x?}", text.len(), text.as_bytes());
    }
}
```

```text
A  1 bytes  [41]
ë  2 bytes  [c3, ab]
李  3 bytes  [e6, 9d, 8e]
🙂  4 bytes  [f0, 9f, 99, 82]
```

(`{:02x?}` prints a list in hexadecimal form with two digits each.)

```boxes
title The text Zoë in memory: 3 characters, 4 bytes
row Characters
seg Z | | blue | 1
seg o | | blue | 1
seg ë | | purple | 2
row Bytes
seg 5a | 0 | blue | 1
seg 6f | 1 | blue | 1
seg c3 | 2 | purple | 1
seg ab | 3 | purple | 1
```

And now you see what happens at the airport: if a program reads the bytes `c3 ab` as two single characters of an old table, `Ã` and `«` come out. "ZoÃ«". Whenever you see such signs somewhere, you know the reason: **written as UTF-8, read as something else.**

A `String` in Rust is always valid UTF-8. It is a promise of the type.

### Why there is no text[0]

```rust fails
fn main() {
    let name = "Zoë";
    println!("{}", name[2]);
}
```

```text
error[E0277]: the type `str` cannot be indexed by `{integer}`
   --> src/main.rs:3:25
    |
  3 |     println!("{}", name[2]);
    |                         ^ string indices are ranges of `usize`
    |
    = help: the trait `SliceIndex<str>` is not implemented for `{integer}`
    = note: you can use `.chars().nth()` or `.bytes().nth()`
            for more information, see chapter 8 in The Book: <https://doc.rust-lang.org/book/ch08-02-strings.html#indexing-into-strings>
help: `usize` implements trait `SliceIndex<T>`
   --> /home/mira/.rustup/toolchains/stable-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/slice/index.rs:179:1
    |
179 | const unsafe impl<T> SliceIndex<[T]> for usize {
    | ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ `SliceIndex<[T]>`
    |
   ::: /home/mira/.rustup/toolchains/stable-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/bstr/traits.rs:201:1
    |
201 | unsafe impl SliceIndex<ByteStr> for usize {
    | ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ `SliceIndex<ByteStr>`
    = note: required for `str` to implement `Index<{integer}>`

For more information about this error, try `rustc --explain E0277`.
error: could not compile `text` (bin "text") due to 1 previous error
```

What should come out? The byte `c3`? This is no character. The character `ë`? To find it, Rust would have to count from the beginning, because the characters have different lengths. A pair of brackets should be fast, and here it would not be. So Rust asks you to say what you mean:

```rust
fn main() {
    let name = "Zoë";
    println!("bytes:  {}", name.len());
    println!("chars:  {}", name.chars().count());
    println!("third char: {:?}", name.chars().nth(2));
    println!("third byte: {}", name.as_bytes()[2]);
    for (position, c) in name.char_indices() {
        print!("{position}:{c} ");
    }
    println!();
}
```

```text
bytes:  4
chars:  3
third char: Some('ë')
third byte: 195
0:Z 1:o 2:ë
```

- `.chars()` gives one `char` after the other.
- `.char_indices()` also gives the byte position at which each begins.

### Cutting can panic

```rust panics
fn main() {
    let name = "Zoë";
    println!("{}", &name[0..2]);
    println!("{}", &name[0..3]);
}
```

```text
Zo

thread 'main' (25132) panicked at src/main.rs:4:25:
end byte index 3 is not a char boundary; it is inside 'ë' (bytes 2..4 of string)
note: run with `RUST_BACKTRACE=1` environment variable to display a backtrace
```

Byte 3 is in the middle of `ë`. Rust refuses to create an invalid text. This panic has hit many programs in production, always at the first guest with an accent. **Never cut with fixed numbers a text that comes from people.** Safe ways:

```rust
fn main() {
    let name = "Zoë from the airport";

    println!("{:?} {:?}", name.get(0..2), name.get(0..3));

    let short: String = name.chars().take(3).collect();
    println!("{short}");

    let end = name.floor_char_boundary(3);
    println!("{}", &name[..end]);
}
```

```text
Some("Zo") None
Zoë
Zo
```

- `get(range)` gives `None` instead of a panic.
- `chars().take(3).collect()`: take three characters and gather them into a new `String`.
- `floor_char_boundary(3)`: the largest allowed cutting place that is not above byte 3. Good if a limit is given in bytes, for example in a database field.

### What people regard as one letter

It goes even further. Some letters consist of several `char`:

```rust
fn main() {
    let one = "é";
    let two = "e\u{301}";
    println!("{one} {two} equal: {}", one == two);
    println!("{} and {} chars", one.chars().count(), two.chars().count());

    let family = "👩‍👩‍👧";
    println!("{family} {} chars, {} bytes", family.chars().count(), family.len());
}
```

```text
é é equal: false
1 and 2 chars
👩‍👩‍👧 5 chars, 18 bytes
```

`\u{301}` is an accent that sits on the character before it. Both forms look the same and are both correct. The family consists of three people and two invisible signs that glue them together.

What a person sees as **one** sign is called a **grapheme cluster**. The standard library does not count them, because the tables for it are large and change every year. The crate `unicode-segmentation` does:

```bash
cargo add unicode-segmentation -q
```

```rust
use unicode_segmentation::UnicodeSegmentation;

fn main() {
    for text in ["Zoë", "e\u{301}", "👩‍👩‍👧"] {
        println!(
            "{} bytes, {} chars, {} as seen",
            text.len(),
            text.chars().count(),
            text.graphemes(true).count()
        );
    }
}
```

```text
4 bytes, 3 chars, 3 as seen
3 bytes, 2 chars, 1 as seen
18 bytes, 5 chars, 1 as seen
```

- In `use`, the minus in the name of a crate becomes `_`: `unicode_segmentation`.
- The `use` line switches on the additional method `graphemes` for texts.
- `true` stands for the extended rules of Unicode. They are the ones you nearly always want.

```bash
cargo remove unicode-segmentation -q
```

| Question | Answer |
| --- | --- |
| Does it fit into the file, the packet, the column? | `len()`, bytes |
| Simple counting, no emoji expected | `chars().count()` |
| Cursor, "at most 8 letters" for people | graphemes |
| How wide is it on the screen? | crate `unicode-width` (`李` is two places wide) |

### The methods for every day

```rust
fn main() {
    let line = "  Latte, with Sugar  ";
    let clean = line.trim();
    println!("{clean:?}");
    println!("{} {}", clean.to_lowercase(), clean.to_uppercase());
    println!("{} {}", clean.contains("with"), clean.starts_with("Latte"));
    println!("{:?} {:?}", clean.find(','), clean.find('#'));
    println!("{}", clean.replace("Sugar", "milk"));
    println!("{:?}", clean.strip_prefix("Latte, "));
    println!("{}", "-".repeat(20));

    let parts: Vec<&str> = "a, b,,c".split(',').map(|part| part.trim()).collect();
    println!("{parts:?}");
    println!("{}", parts.join("+"));
    println!("{:?}", "key=value=x".split_once('='));
    println!("{:?}", "one\ntwo\n".lines().collect::<Vec<_>>());
}
```

```text
"Latte, with Sugar"
latte, with sugar LATTE, WITH SUGAR
true true
Some(5) None
Latte, with milk
Some("with Sugar")
--------------------
["a", "b", "", "c"]
a+b++c
Some(("key", "value=x"))
["one", "two"]
```

Some words on it:

- `find` gives the **byte position** or `None`. This position is always a permitted cutting place, so you may cut there.
- `strip_prefix` takes something away from the beginning, if it is there. It is better than `&line[7..]`, which believes blindly. There is also `strip_suffix`.
- `.map(|part| part.trim())` does something with each part. This is an iterator, with its own page.
- `join` glues a list together.
- `Vec<_>`: the `_` means "find out the type inside by yourself".
- `trim`, `split`, `lines` and `strip_prefix` **copy nothing**. They give views into the original. That is why they are so fast.

### Build a text

```rust
fn main() {
    let mut label = String::new();
    label.push('*');
    label.push_str(" Ada ");
    label += "- Latte";
    label.insert(0, '#');
    println!("{label}");
    println!("{:?} {label:?}", label.pop());

    let first = String::from("Blue ");
    let both = first + "Cup";
    println!("{both}");

    let name = "Zoë";
    let cups = 2;
    println!("{}", format!("{name}: {cups} cups").to_uppercase());
}
```

```text
#* Ada - Latte
Some('e') "#* Ada - Latt"
Blue Cup
ZOË: 2 CUPS
```

- `push` appends one character, `push_str` or `+=` a text.
- `insert(0, '#')` puts a character in between. The number is a position in **bytes**.
- `pop` takes the last character away and gives it to you. If the text is empty, you get `None`.
- `to_uppercase()` and `to_lowercase()` make a new text. For a single `char`, they give **several** characters, because `ß` becomes `SS`. So there you go through them: `for small in c.to_lowercase() { text.push(small); }`.

`first + "Cup"` **uses up** `first`: its place in the heap is extended and belongs to `both` afterwards. For more than two parts, `format!` is easier to read. In a loop with many parts, create one `String` and use `push_str`. To write formatted text into an existing `String` without a detour, use `write!`:

```rust
use std::fmt::Write;

fn main() {
    let mut report = String::new();
    for (name, cups) in [("station", 212), ("harbour", 148)] {
        writeln!(report, "{name:<10}{cups:>5}").unwrap();
    }
    print!("{report}");
}
```

```text
station     212
harbour     148
```

(`writeln!` can fail in general, for example with files. With a `String`, it never does. So `unwrap` is fine here.)

### Texts over several lines

```rust
fn main() {
    let help = "\
usage: till <cups> <drink>
       till --help";
    println!("{help}");

    let long = "This is one \
                single line.";
    println!("{long}");

    let json = r#"{"drink": "latte"}"#;
    println!("{json}");
}
```

```text
usage: till <cups> <drink>
       till --help
This is one single line.
{"drink": "latte"}
```

- A backslash at the end of a line swallows the line break and all spaces at the beginning of the next one.
- `r#"..."#` is a raw text in which quotation marks may stand. If the text itself contains `"#`, take more `#` on both sides.

### Bytes that are no text

Files and the network give bytes. Whether they are text must be checked first:

```rust
fn main() {
    let good = vec![0x5a, 0x6f, 0xc3, 0xab];
    let bad = vec![0x5a, 0x6f, 0xeb];

    println!("{:?}", String::from_utf8(good));
    println!("{:?}", String::from_utf8(bad.clone()));
    println!("{}", String::from_utf8_lossy(&bad));
    println!("{:?}", b"raw bytes");
}
```

```text
Ok("Zoë")
Err(FromUtf8Error { bytes: [90, 111, 235], error: Utf8Error { valid_up_to: 2, error_len: None } })
Zo�
[114, 97, 119, 32, 98, 121, 116, 101, 115]
```

- `from_utf8` checks, and gives `Ok` or `Err`. The error tells you more: `bytes` are the bytes, you get them back. `valid_up_to: 2` means that the first two are good text. `error_len: None` means that the text ended in the middle of a character. (With a number, so many bytes are wrong.)
- `0xeb` is `ë` in the old table Latin-1, but not valid in UTF-8.
- `from_utf8_lossy` replaces what is invalid with `�`. Good for logs, bad for data.
- `b"..."` is a row of bytes, a `&[u8; 9]` here.

File names are a special case. Linux allows almost any bytes in them, also ones that are no UTF-8. Therefore, Rust has its own types `Path` and `OsStr` for them. See the project "a small grep".

### Lists: what slices can do

```rust
fn main() {
    let mut cups = [310, 295, 402, 388, 510, 620, 180];

    println!("{:?} {:?}", cups.first(), cups.last());
    println!("{}", cups.contains(&402));
    for pair in cups.windows(2) {
        print!("{:+} ", pair[1] - pair[0]);
    }
    println!();
    for group in cups.chunks(3) {
        print!("{group:?} ");
    }
    println!();

    let (work, weekend) = cups.split_at(5);
    println!("{work:?} {weekend:?}");

    cups.sort();
    println!("{cups:?} {:?}", cups.binary_search(&402));
    cups[..3].reverse();
    println!("{cups:?}");
}
```

```text
Some(310) Some(180)
true
-15 +107 -14 +122 +110 -440 
[310, 295, 402] [388, 510, 620] [180] 
[310, 295, 402, 388, 510] [620, 180]
[180, 295, 310, 388, 402, 510, 620] Ok(4)
[310, 295, 180, 388, 402, 510, 620]
```

- `windows(2)`: a window of width 2 that moves on by one. Perfect for "difference to the day before".
- `chunks(3)`: groups of three, the last may be shorter.
- `binary_search` looks in a **sorted** list by halving. `Ok(4)`: found at position 4. `Err(n)`: not there, but it would belong to position `n`.
- All of this works for arrays, `Vec` and parts of them, because the methods belong to the slice.

And lists can be taken apart with patterns, as you have seen with the arguments: `[first, .., last]`, `[head, rest @ ..]`, `[]`.

## Worked example

The label for the cup. At most 8 letters as people see them, in capitals, and if something is missing, a `…` at the end.

**1. The naive version:**

```rust panics
fn main() {
    for name in ["Ada", "Maximiliane", "Ana-Zoë-Maria"] {
        println!("{}", label(name));
    }
}

fn label(name: &str) -> String {
    if name.len() <= 8 {
        return name.to_uppercase();
    }
    format!("{}…", &name[..7].to_uppercase())
}
```

```text
ADA
MAXIMIL…

thread 'main' (32324) panicked at src/main.rs:11:25:
end byte index 7 is not a char boundary; it is inside 'ë' (bytes 6..8 of string)
note: run with `RUST_BACKTRACE=1` environment variable to display a backtrace
```

It works for two names. The third one crashes the machine.

**2. What do we want to count?** What people see. For this label, `char` is a good approximation, and we need no library. If families of emoji come, one could be cut in the middle. It would look strange, but nothing would crash.

**3. The safe version:**

```rust
fn main() {
    for name in ["Ada", "Maximiliane", "Ana-Zoë-Maria", "李雷", "  ", "straße"] {
        println!("[{}]", label(name));
    }
}

fn label(name: &str) -> String {
    const MAX: usize = 8;
    let name = name.trim().to_uppercase();
    if name.is_empty() {
        return String::from("GUEST");
    }
    if name.chars().count() <= MAX {
        return name;
    }
    let mut short: String = name.chars().take(MAX - 1).collect();
    short.push('…');
    short
}
```

```text
[ADA]
[MAXIMIL…]
[ANA-ZOË…]
[李雷]
[GUEST]
[STRASSE]
```

**4. Look at the last one.** `straße` has 6 letters, and `STRASSE` has 7! **A text can change its length when you change to capitals.** That is why the function first changes and then counts. In the other order, a name with eight letters could become too long.

**What you should remember:** test text functions always with the same small list: empty, only spaces, `Zoë`, `李雷`, an emoji, something very long.

## Demo lab

1. `./10-strings-and-slices/setup.sh`, then `cd ~/rust-labs/10-strings-and-slices`.
2. You write three functions for the web shop. `TASK.md` describes them: `slug` makes a web address out of a name (`"  Hot Chocolate, large "` becomes `hot-chocolate-large`), `mask` hides an e-mail address (`mira@bluecup.example` becomes `m***@bluecup.example`), and `rises` counts the days on which more cups were sold than the day before.
3. Before you write: which strange inputs do you expect? Write three of them down.
4. Look at the inputs in `src/main.rs`. Were yours there?
5. No function may panic, whatever comes in. And `slug` should make only **one** new `String`.
6. `cargo run -q | diff - expected.txt && echo "Same!"`
7. `./10-strings-and-slices/teardown.sh`

## Exercises

**Recall**

1. What is the difference between `String` and `&str`?
2. What does `len()` count for a text?
3. Why is `&[T]` a better parameter than `&Vec<T>`?

**Apply**

4. Write `fn is_palindrome(text: &str) -> bool`, which says whether a text is the same backwards. Ignore spaces and capitals. (`chars().rev()`, `is_alphanumeric()`.)
5. Write `fn first_word(text: &str) -> &str` without copying. What does it give for an empty text?
6. Count how many lines of a text contain the word `ERROR`.

**Troubleshoot**

7. `byte index 10 is not a char boundary`. What has happened, and what are two repairs?
8. In a CSV file from an old Windows program, `Zoë` reads as `Zo�`. What is the cause?
9. Two texts look the same on the screen, but `==` says `false`. Name three possible reasons, and how you find out.

**Design**

10. A database column allows 50 bytes. The form says "at most 50 letters". What can go wrong, and what do you change?
11. A function gets a line and gives back the three parts of it. `Vec<String>`, `Vec<&str>` or `Option<(&str, &str, &str)>`? Discuss.
12. When would you store a field as `Vec<u8>` and not as `String`?

<details>
<summary>Solutions</summary>

1. `String` owns the text and can change its length. `&str` is a borrowed view of address and length.
2. Bytes.
3. It accepts arrays, `Vec` and parts of both.
4. and 5. and 6.

   ```rust
   fn main() {
       println!("{} {}", is_palindrome("Never odd or even"), is_palindrome("Latte"));
       println!("{:?} {:?}", first_word("  hot chocolate"), first_word(""));
       let log = "INFO start\nERROR no water\nERROR no beans\n";
       println!("{}", log.lines().filter(|line| line.contains("ERROR")).count());
   }

   fn is_palindrome(text: &str) -> bool {
       let mut letters = Vec::new();
       for c in text.to_lowercase().chars() {
           if c.is_alphanumeric() {
               letters.push(c);
           }
       }
       let mut backwards = letters.clone();
       backwards.reverse();
       letters == backwards
   }

   fn first_word(text: &str) -> &str {
       text.split_whitespace().next().unwrap_or("")
   }
   ```

   ```text
   true false
   "hot" ""
   2
   ```

   (`filter` keeps the lines for which the answer is yes. A loop with a counter is just as good.)
7. A text was cut in the middle of a character. `floor_char_boundary`, `chars().take(n)` or `get(..)`.
8. The file is not UTF-8 but Latin-1 or Windows-1252. Convert it, for example with `iconv` or the crate `encoding_rs`.
9. A space or line break at the end; a composed and a single `é`; characters from another alphabet that look the same (Cyrillic `а`). Print with `{:?}` and look at `as_bytes()`.
10. 50 letters can have up to 200 bytes. Check the length in the form in bytes, or make the column larger. Most databases count characters if you tell them to.
11. `Vec<String>` copies everything. `Vec<&str>` does not say how many there are. The tuple says exactly: three, or it did not work. From stage 3 on, a type with names is even better.
12. If it is not text: pictures, keys, checksums, or foreign data that must be passed on unchanged.

</details>

## Break-fix scenario

Time limit: 15 minutes. `./10-strings-and-slices/break.sh`, then `~/rust-labs/10-strings-and-slices-broken`.

**The message:** "The tool that reads our log lines has been running for a year. Since the airport branch is there, it crashes about once a day. And the times in the table are not straight."

<details>
<summary>Solution</summary>

1. The panic: `end byte index 12 is not a char boundary; it is inside 'é'`. In `shorten` stands `&text[..12]`. Repair: `let end = text.floor_char_boundary(12);`, or count characters with `chars().take(12)`. The task wants 12 characters, so the second one.
2. After the repair, there is a second panic: `byte index out of bounds`, with a line that is too short. The function takes `&line[11..16]` for the time, believing that each line is long enough. One line has only `restart`. Use `line.get(11..16)` with `unwrap_or("--:--")`.
3. The columns: the message is filled up with spaces with `" ".repeat(15 - text.len())`. `len` counts bytes, so with `é` a space is missing. With texts of more than 15 bytes, the subtraction would even panic. The solution is already built in: `{text:<15}` counts characters.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does `"é".len()` give, if é is one character with two bytes? Type the number.
= 2
! `len` counts bytes.

? Which type should the parameter of a function have that only reads a text?
- `String`
- `&String`
+ `&str`
! It takes everything: owners, parts and fixed texts.

? What is in a slice `&[u8]`?
+ An address and a length
- A copy of the bytes
- Address, length and capacity
! The capacity belongs only to the owner.

? `let v = vec![5, 6, 7, 8]; &v[1..3]` What is it?
- 5, 6, 7
+ 6, 7
- 6, 7, 8
! From position 1 to before 3.

? Why is there no `text[0]`?
- Because a `String` may be empty
+ Because characters have different numbers of bytes
- Because Rust counts from 1
! You say what you want: bytes, chars or a range.

? Which method gives the characters of a text one after the other? Type its name.
~ chars
~ chars()
~ .chars()
! With `.char_indices()`, you also get the byte positions.

? You see "JosÃ©" on a web page. What has happened?
- The name was typed wrongly
+ UTF-8 bytes were read with another table
- The text was cut
! One character became two.

? What does `trim()` cost for a text of 1 MB?
+ Almost nothing. It gives a view
- A copy of 1 MB
- A new rental
! It only moves beginning and end.

? Which one can panic with a name from a form?
- `name.chars().take(5)`
- `name.get(..5)`
+ `&name[..5]`
! If byte 5 is in the middle of a character, or behind the end.

? Which method turns bytes into text and replaces everything invalid?
- `from_utf8`
+ `from_utf8_lossy`
- `to_string`
! For logs. For real data, treat the error.
```

## Common mistakes

- **`&text[..n]` with a fixed `n`.**
- **`len()` for "how many letters".**
- **`to_string()` on everything,** although a view is enough.
- **Comparing without a common form:** `"Latte " == "latte"`. First `trim` and `to_lowercase`, or `eq_ignore_ascii_case` for plain English words.
- **`+` in a loop** with `format!` around it: each round copies the whole text. Use `push_str` or `write!`.
- **Believing that text from outside is UTF-8.** Usually, it is. Then comes the one old file.

## In production

- **Zero-copy parsing:** fast programs read a block of data once, and then work only with views into it (`&str`, `&[u8]`). The project "a log analyser" lives from this.
- **Limits in bytes:** HTTP headers, Kubernetes names (63 characters), database fields, UDP packets. Check them where the data comes in.
- **Security:** two names that look the same but consist of different characters are used for fraud (`pаypal` with a Cyrillic а). For user names and domains, there are rules (IDNA, PRECIS) and crates.
- **Logs:** never print foreign text without `{:?}` or another protection. A line break in a user name can forge a whole log line.

## The same idea in other languages

| | Rust | Python | Go |
| --- | --- | --- | --- |
| Text | `String` and `&str`, always valid UTF-8 | `str`, a row of characters | `string`, a row of bytes, usually UTF-8 |
| `len("Zoë")` | 4 (bytes) | 3 (characters) | 4 (bytes) |
| One character | `text.chars().nth(2)` | `text[2]` | `[]rune(text)[2]` |
| Part of it | A view | A copy | A view |
| Bytes | `&[u8]`, `Vec<u8>` | `bytes` | `[]byte` |

[Text in the Python course](/programming/python/04-text/) explains characters and UTF-8 from the beginning, too.

## Oral questions

1. *`String` and `&str`: explain the difference to a colleague who comes from Python.* ([The same for text](#the-same-for-text-str))
2. *How long is a text?* Strong answer: bytes, `char`, graphemes, width, and when which one matters. ([What people regard as one letter](#what-people-regard-as-one-letter))
3. *How does "ZoÃ«" come about?* ([Letters are not bytes](#letters-are-not-bytes))
4. *What is a slice, and what does it cost?* ([A view of a part](#a-view-of-a-part-the-slice))
5. *How do you shorten a text safely?* ([Cutting can panic](#cutting-can-panic))

## Cheat sheet

| Want | Write |
| --- | --- |
| Owner from a view | `s.to_string()`, `v.to_vec()` |
| View from an owner | `&s`, `&v`, `&v[2..5]` |
| Bytes, characters | `s.len()`, `s.chars().count()` |
| First 8 characters | `s.chars().take(8).collect::<String>()` |
| Part without a panic | `s.get(0..5)`, `v.get(3)` |
| Clean | `s.trim()`, `s.strip_prefix("x")` |
| Search | `s.contains("x")`, `s.find('x')`, `s.starts_with("x")` |
| Split, join | `s.split(',')`, `s.lines()`, `parts.join(", ")` |
| Build | `push`, `push_str`, `format!`, `write!` |
| Bytes to text | `String::from_utf8(bytes)`, `String::from_utf8_lossy(&bytes)` |
| Lists | `first`, `last`, `windows(2)`, `chunks(3)`, `sort`, `contains(&x)` |

## Primary sources

- [The Rust Programming Language, chapter 4.3: slices](https://doc.rust-lang.org/book/ch04-03-slices.html), [chapter 8.2: strings](https://doc.rust-lang.org/book/ch08-02-strings.html)
- [Standard library: `str`](https://doc.rust-lang.org/std/primitive.str.html), [`slice`](https://doc.rust-lang.org/std/primitive.slice.html)
- [RFC 3629: UTF-8](https://www.rfc-editor.org/rfc/rfc3629)
- [Unicode Text Segmentation](https://www.unicode.org/reports/tr29/)

```next
Zoë, José, 李雷 and 🙂 get their correct names on the cup, and you pass on views instead of copies.
An order now consists of a name, a drink, a number and "to go", and all four fly around as single variables. In the next lesson, you put them in one box with labels, and give the box abilities of its own.
/programming/rust/11-structs/ | Structs and methods
```
