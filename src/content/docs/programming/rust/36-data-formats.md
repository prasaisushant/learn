---
title: Data formats
description: From structs to JSON, YAML, TOML, CSV and binary, and back. How serde works, how to check foreign data, and which traps wait in large numbers, missing fields and the word no.
sidebar:
  label: Data formats
  order: 36
---

*Tested with Rust 1.100.1 (edition 2024), serde 1.0 and serde_json 1.0. Time: about 90 minutes with the lab.*

```story
A new customer can't order. Their name is Null. Jennifer Null. The website says: "Please enter your name."
"Somewhere, somebody writes the word `null` when there is nothing", says Ada, "and somebody else reads the word, and does not know whether it is a name or nothing."
Zoë laughs so loudly that Emil comes over. "And what is it like with the country Norway?", he asks. "In our delivery list, it is called `false`."
Now nobody is laughing any more.
```

```guess
? A shop gives each order a number: 9007199254740993. The page in the browser shows 9007199254740992. Whose fault is it?
- The database has rounded
+ JavaScript reads every JSON number as a floating-point number, and this one does not fit
- JSON only allows 15 digits
! Up to 2 to the power of 53, whole numbers fit exactly into an `f64`. Above it, there are gaps. Twitter ran into this in 2010, and since then has sent each number a second time, as text: `id_str`. You will see it below.
```

## The basics first

### Why formats at all?

A struct lives in the memory of **one** program. As soon as it goes into a file, over the network, or to another program, it must become a row of bytes that both sides understand.

- **Serialising**: from the value to the bytes.
- **Deserialising**: from the bytes to the value. This can fail, since anything could be in there.

```boxes
title The same order in three forms
row In memory
seg pointer, length, capacity | text on the heap | blue | 3
seg 2 | one byte | green | 1
row As JSON, 26 bytes
seg {"drink":"Latte","cups":2} | readable, with names | orange | 4
row Binary, 7 bytes
seg 5 L a t t e 2 | length, letters, number, without names | purple | 4
```

### One line, both directions

In Rust, nearly everybody uses `serde` for this (from **ser**ialise and **de**serialise). `serde` knows your types. A second crate knows the format, here `serde_json`.

```bash
cargo new orders -q
cd orders
cargo add serde --features derive -q
cargo add serde_json -q
printf '\n[lints.cargo]\nunused_dependencies = "allow"\n' >> Cargo.toml
```

```rust title="src/main.rs"
use serde::{Deserialize, Serialize};

#[derive(Debug, Serialize, Deserialize)]
struct Order {
    drink: String,
    cups: u8,
    note: Option<String>,
}

fn main() -> Result<(), serde_json::Error> {
    let order = Order { drink: "Latte".into(), cups: 2, note: None };
    let text = serde_json::to_string(&order)?;
    println!("{text}");

    let back: Order = serde_json::from_str(r#"{"cups": 1, "drink": "Tea"}"#)?;
    println!("{back:?}");
    Ok(())
}
```

```bash
cargo run -q
```

```text
{"drink":"Latte","cups":2,"note":null}
Order { drink: "Tea", cups: 1, note: None }
```

- `Serialize` allows writing, `Deserialize` allows reading. You may take only one of them.
- `r#"..."#` is a *raw* text: the quotation marks in it need no `\`.
- The order of the fields in JSON does not matter.
- `Option`: `None` is written as `null`. When reading, `null` **and** a missing field both become `None`.

### Bad data do not come in

```rust title="src/main.rs"
use serde::Deserialize;

#[derive(Debug, Deserialize)]
#[expect(dead_code, reason = "only shown with Debug")]
struct Order {
    drink: String,
    cups: u8,
}

fn main() {
    let inputs = [
        r#"{"drink": "Latte", "cups": 2}"#,
        r#"{"drink": "Latte"}"#,
        r#"{"drink": "Latte", "cups": "2"}"#,
        r#"{"drink": "Latte", "cups": 300}"#,
        r#"{"drink": "Latte", "cups": 2"#,
    ];
    for text in inputs {
        match serde_json::from_str::<Order>(text) {
            Ok(order) => println!("good: {order:?}"),
            Err(problem) => println!("bad:  {problem}"),
        }
    }
}
```

```bash
cargo run -q
```

```text
good: Order { drink: "Latte", cups: 2 }
bad:  missing field `cups` at line 1 column 18
bad:  invalid type: string "2", expected u8 at line 1 column 30
bad:  invalid value: integer `300`, expected u8 at line 1 column 30
bad:  EOF while parsing an object at line 1 column 28
```

Your type is the check. In Python or JavaScript, you would now have a dictionary in which `cups` might be a text, or missing, or 300. You would notice it later, somewhere else, at night. Here, after `from_str`, the value is good, or there is an error with line and column.

:::tip[First visit?]
`derive`, `to_string`, `from_str` and `Option` are enough for most programs. Read "Attributes" as soon as somebody else decides how the fields are called, and "Traps" before you exchange data with others.
:::

## Why this matters

In 2016, a security researcher in California chose "NULL" for the licence plate of their car. They hoped that computers might have trouble with it. They did: a company for traffic fines wrote `NULL` into its data whenever a plate was missing. Since then, all of these fines have come to this one car, more than 12,000 dollars. The story was told at the DEF CON conference in 2019.

The fault was not in the word. It was in a format that could not tell apart "nothing" and "a text that looks like nothing". In Rust, these are two different things: `None` and `Some("NULL")`.

## Objectives

After this page you can:

- read and write JSON, TOML, YAML and CSV with the same types
- adapt names, missing fields and different kinds of messages
- check values while reading, so that no bad value exists afterwards
- avoid the traps: large numbers, money, dates, unknown fields
- read very large files piece by piece
- choose between a readable and a binary format
- change a format without breaking old readers

## Prerequisites

- [Structs](/programming/rust/11-structs/), [Enums](/programming/rust/14-enums/), [Errors](/programming/rust/15-errors/)
- [Designing an interface](/programming/rust/26-interface-design/), for "check once, at the edge"

## Mental model

```scene
title serde stands in the middle
t box 0,0.8 "Your types" "derive"
s gear 40,0.8 "serde" "the common language"
j file 85,0 "JSON" "serde_json"
m file 85,0.8 "TOML, YAML" "toml, serde-saphyr"
b disk 85,1.6 "Binary" "postcard"
t -- s
s -- j
s -- m
s -- b
step derive teaches your type to describe itself: "I am a struct with 2 fields, the first is called drink". | t>s "I have 2 fields" | s
step A format knows only this description, not your type. It turns it into its own bytes. | s>j "text" blue; s>m "text" orange; s>b "bytes" purple | j,m,b
step So each type works with each format. Ten formats and a hundred types need 110 pieces of code, not a thousand. | j>s>t "and back" green | t
```

All of this happens during compiling. No list of fields is searched at run time. So `serde_json` is among the quickest JSON libraries there are.

## In depth

### Attributes: when the names are given

Others write `cupCount`, leave fields out, or call something `type`, which is a keyword in Rust:

```rust title="src/main.rs"
use serde::{Deserialize, Serialize};

#[derive(Debug, Serialize, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
#[expect(dead_code, reason = "already_printed is only shown with Debug")]
struct Order {
    drink_name: String,
    #[serde(rename = "type")]
    kind: String,
    #[serde(default = "one")]
    cup_count: u8,
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    extras: Vec<String>,
    #[serde(skip)]
    already_printed: bool,
}

fn one() -> u8 {
    1
}

fn main() -> Result<(), serde_json::Error> {
    let order: Order = serde_json::from_str(r#"{"drinkName": "Latte", "type": "hot"}"#)?;
    println!("{order:?}");
    println!("{}", serde_json::to_string_pretty(&order)?);

    let mistake = serde_json::from_str::<Order>(r#"{"drinkName": "Latte", "type": "hot", "cupCuont": 3}"#);
    println!("{}", mistake.unwrap_err());
    Ok(())
}
```

```bash
cargo run -q
```

```text
Order { drink_name: "Latte", kind: "hot", cup_count: 1, extras: [], already_printed: false }
{
  "drinkName": "Latte",
  "type": "hot",
  "cupCount": 1
}
unknown field `cupCuont`, expected one of `drinkName`, `type`, `cupCount`, `extras` at line 1 column 48
```

| Attribute | Effect |
| --- | --- |
| `rename_all = "camelCase"` | All fields: `drink_name` becomes `drinkName`. Also `"kebab-case"`, `"SCREAMING_SNAKE_CASE"` ... |
| `rename = "type"` | This one field |
| `alias = "old_name"` | Also accept this name when reading |
| `default`, `default = "one"` | Missing? Then `Default::default()`, or the result of this function |
| `skip_serializing_if = "Vec::is_empty"` | Leave it out if this function says `true` |
| `skip` | Neither read nor write |
| `deny_unknown_fields` | An unknown field is an error |
| `flatten` | The fields of an inner struct lie directly in the outer one |

**Unknown fields: ignore or refuse?** By default, serde ignores them. For **messages between programs**, this is right: the other side may add a field without breaking you. For **settings files**, take `deny_unknown_fields`: a typing mistake there must be noticed.

### Enums: several kinds of messages

```rust title="src/main.rs"
use serde::{Deserialize, Serialize};

#[derive(Debug, Serialize, Deserialize)]
#[serde(tag = "event", rename_all = "snake_case")]
enum Event {
    Ordered { drink: String, table: u8 },
    Paid { cents: u32 },
    Closed,
}

fn main() -> Result<(), serde_json::Error> {
    for event in [Event::Ordered { drink: "Tea".into(), table: 4 }, Event::Paid { cents: 280 }, Event::Closed] {
        println!("{}", serde_json::to_string(&event)?);
    }
    let event: Event = serde_json::from_str(r#"{"event": "paid", "cents": 450}"#)?;
    println!("{event:?}");
    println!("{}", serde_json::from_str::<Event>(r#"{"event": "exploded"}"#).unwrap_err());
    Ok(())
}
```

```bash
cargo run -q
```

```text
{"event":"ordered","drink":"Tea","table":4}
{"event":"paid","cents":280}
{"event":"closed"}
Paid { cents: 450 }
unknown variant `exploded`, expected one of `ordered`, `paid`, `closed` at line 1 column 20
```

There are four ways to write an enum:

| Attribute | `Paid { cents: 280 }` becomes | For |
| --- | --- | --- |
| (nothing) | `{"Paid":{"cents":280}}` | Rust with Rust |
| `tag = "event"` | `{"event":"paid","cents":280}` | Most web interfaces |
| `tag = "t", content = "c"` | `{"t":"paid","c":{"cents":280}}` | When the content is not a struct |
| `untagged` | `{"cents":280}` | Foreign formats without a mark. serde tries one variant after the other |

If the other side may invent new events, add a variant `#[serde(other)] Unknown`. It catches everything that you do not know, and nothing breaks.

Avoid `untagged` where you can: if nothing fits, you only learn "data did not match any variant", and not why.

### Checking while reading

`cups: 0` is a good `u8`, but not a good order. With `try_from`, serde reads a simple type first, and then runs your check:

```rust title="src/main.rs"
use serde::Deserialize;

#[derive(Debug, Clone, Copy, Deserialize)]
#[serde(try_from = "u8")]
struct Cups(u8);

impl TryFrom<u8> for Cups {
    type Error = String;
    fn try_from(number: u8) -> Result<Self, String> {
        match number {
            1..=20 => Ok(Cups(number)),
            _ => Err(format!("{number} cups? 1 to 20 are possible")),
        }
    }
}

#[derive(Debug, Deserialize)]
struct Order {
    cups: Cups,
}

fn main() {
    let good: Order = serde_json::from_str(r#"{"cups": 3}"#).unwrap();
    println!("{} cups", good.cups.0);
    println!("{}", serde_json::from_str::<Order>(r#"{"cups": 0}"#).unwrap_err());
}
```

```bash
cargo run -q
```

```text
3 cups
0 cups? 1 to 20 are possible at line 1 column 11
```

So a `Cups` with 0 cannot exist, whether it comes from a form, a file or the network. It is the newtype from [Designing an interface](/programming/rust/26-interface-design/), and `serde` respects its door.

### When you do not know the form

`serde_json::Value` is an enum for any JSON at all: `Null`, `Bool`, `Number`, `String`, `Array`, `Object`.

```rust title="src/main.rs"
use serde_json::{Value, json};

fn main() -> Result<(), serde_json::Error> {
    let answer: Value = serde_json::from_str(r#"{"shop": {"open": true, "tables": [4, 2]}}"#)?;
    println!("{}", answer["shop"]["tables"][1]);
    println!("{}", answer["shop"]["nothing"]["here"]);
    println!("{:?}", answer.pointer("/shop/open").and_then(Value::as_bool));

    let question = json!({ "drink": "Latte", "cups": 1 + 1, "extras": ["oat milk"] });
    println!("{question}");
    Ok(())
}
```

```bash
cargo run -q
```

```text
2
null
Some(true)
{"cups":2,"drink":"Latte","extras":["oat milk"]}
```

With `[...]`, a missing entry gives `Null`, without a panic, but also without a warning. So use `Value` only for looking around and for passing things on. As soon as you know which fields you need, write a struct with **only these** fields. The rest is ignored.

### The traps

**1. Large numbers.** In Rust, it works. On the other side, perhaps not:

```rust title="src/main.rs"
use serde::{Serialize, Serializer};

fn as_text<S: Serializer>(number: &u64, s: S) -> Result<S::Ok, S::Error> {
    s.collect_str(number)
}

#[derive(Serialize)]
struct Order {
    id: u64,
    #[serde(serialize_with = "as_text")]
    id_text: u64,
}

fn main() {
    let id = 9_007_199_254_740_993;
    println!("as f64:  {}", id as f64);
    println!("{}", serde_json::to_string(&Order { id, id_text: id }).unwrap());
    println!("0.1 + 0.2 = {}", 0.1 + 0.2);
    println!("{:?}", serde_json::to_string(&f64::NAN));
}
```

```bash
cargo run -q
```

```text
as f64:  9007199254740992
{"id":9007199254740993,"id_text":"9007199254740993"}
0.1 + 0.2 = 0.30000000000000004
Ok("null")
```

An `f64` has 53 bits for the digits. Above 2 to the power of 53, only every second whole number fits, then only every fourth. JavaScript, and tools such as `jq` in older versions, read every JSON number like this. So send long identification numbers **as text**.

**2. Money.** Never as `4.5`. As a whole number in the smallest unit (`"cents": 450`), or as text with a decimal type (crate `rust_decimal`).

**3. `NaN` silently becomes `null`.** JSON has no form for "not a number".

**4. Times.** Always with a time zone, in the form of RFC 3339: `2026-12-24T18:30:00Z`. The crate `jiff` (or `chrono`) has types that serde can read. A time without a zone is a guess.

**5. The same field twice.** `{"role":"guest","role":"admin"}`: many readers take the last one, some the first one. If one program checks and another one acts, this is a security hole. serde refuses it for structs:

```rust title="src/main.rs"
#[derive(Debug, serde::Deserialize)]
struct User {
    role: String,
}

fn main() {
    let text = r#"{"role": "guest", "role": "admin"}"#;
    println!("struct: {:?}", serde_json::from_str::<User>(text).map(|u| u.role).map_err(|e| e.to_string()));
    println!("Value:  {}", serde_json::from_str::<serde_json::Value>(text).unwrap());
}
```

```bash
cargo run -q
```

```text
struct: Err("duplicate field `role` at line 1 column 24")
Value:  {"role":"admin"}
```

**6. Too much of a good thing.** Whoever sends you JSON decides how much memory you need. Limit the size **before** parsing. (`serde_json` itself limits the depth to 128, so that `[[[[[...` cannot blow up the stack.)

### TOML and YAML: files that people write

Same types, other crate:

```bash
cargo add toml serde-saphyr -q
```

```rust title="src/main.rs"
use serde::Deserialize;
use std::collections::BTreeMap;

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
struct Settings {
    server: Server,
    #[serde(default)]
    prices: BTreeMap<String, u32>,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
struct Server {
    port: u16,
    countries: Vec<String>,
}

const TOML: &str = r#"
[server]
port = 8080
countries = ["no", "se"]

[prices]
latte = 450
"#;

const YAML: &str = "
server:
  port: 8080
  countries: [no, se]
prices:
  latte: 450
";

fn main() {
    let a: Settings = toml::from_str(TOML).unwrap();
    let b: Settings = serde_saphyr::from_str(YAML).unwrap();
    println!("{} {:?} {:?}", a.server.port, a.server.countries, a.prices);
    println!("{} {:?} {:?}", b.server.port, b.server.countries, b.prices);

    let bad = TOML.replace("port = 8080", "prot = 8080");
    println!("{}", toml::from_str::<Settings>(&bad).unwrap_err());
}
```

```bash
cargo run -q
```

```text
8080 ["no", "se"] {"latte": 450}
8080 ["no", "se"] {"latte": 450}
TOML parse error at line 3, column 1
  |
3 | prot = 8080
  | ^^^^
unknown field `prot`, expected `port` or `countries`
```

Look at the error message of `toml`: line, column, and a small arrow. For settings that people write, this is worth gold.

And Norway? In YAML 1.1, the words `no`, `off`, `n` are another way of writing `false`. Many programs still read it like this. So a list of countries `[se, no]` became `["se", false]`. This is known as the **Norway problem**. In YAML 1.2, only `true` and `false` count. Here, the type helps in addition: the field wants a `String`, so it gets the text. If you write YAML for others, put quotation marks around anything that could be misunderstood: `"no"`, `"1.10"`, `"12:30"`.

A note on the crates: the well-known `serde_yaml` has not been maintained since 2024. Take `serde-saphyr` for new projects. In foreign code, you will often still meet the old one, and copies of it under similar names. Look at a crate's page before you use it.

### CSV: tables

```bash
cargo add csv -q
```

```rust title="src/main.rs"
use serde::Deserialize;

#[derive(Debug, Deserialize)]
struct Row {
    branch: String,
    cups: u32,
}

const TABLE: &str = "branch,cups\n\"Harbour, east\",120\nStation,lots\nMarket,80\n";

fn main() {
    let mut reader = csv::Reader::from_reader(TABLE.as_bytes());
    let mut sum = 0;
    for row in reader.deserialize::<Row>() {
        match row {
            Ok(Row { branch, cups }) => {
                println!("{branch}: {cups}");
                sum += cups;
            }
            Err(problem) => eprintln!("skipped: {problem}"),
        }
    }
    println!("sum {sum}");
}
```

```bash
cargo run -q
```

```text
Harbour, east: 120
skipped: CSV deserialize error: record 2 (line: 3, byte: 32): field 1: invalid digit found in string
Market: 80
sum 200
```

Never take CSV apart with `split(',')`: a comma may stand inside quotation marks, and so may a line break. The reader works row by row, so a file with 100 GB is no problem.

### Large files: piece by piece

`from_str` needs the whole text in memory, and builds the whole value beside it. For large amounts, there is **JSON Lines** (also called NDJSON): one JSON value per line. Then one line is enough at a time:

```rust title="src/main.rs"
use serde::Deserialize;
use std::io::{BufRead, BufReader};

#[derive(Deserialize)]
struct Event<'a> {
    #[serde(borrow)]
    drink: &'a str,
    cents: u32,
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let file = "{\"drink\":\"Tea\",\"cents\":280}\n{\"drink\":\"Latte\",\"cents\":450}\n".repeat(500_000);
    let mut lines = BufReader::new(file.as_bytes());
    let (mut line, mut count, mut sum) = (String::new(), 0, 0_u64);
    while lines.read_line(&mut line)? > 0 {
        let event: Event = serde_json::from_str(&line)?;
        if event.drink == "Latte" {
            count += 1;
            sum += u64::from(event.cents);
        }
        line.clear();
    }
    println!("{count} Lattes, {} euros", sum / 100);
    Ok(())
}
```

```bash
cargo run -q --release
```

```text
500000 Lattes, 2250000 euros
```

- One buffer, `line`, is used again and again. `clear` empties it and keeps the memory.
- `drink: &'a str` with `#[serde(borrow)]` is a window into `line`. No text is copied. This is the lifetime from page 12, with a real benefit. It only works if the text has no escape signs such as `\n` in it. If it can have them, take `Cow<'a, str>`.

### Binary formats

If only programs read it, names and digits are a waste:

```bash
cargo add postcard --features alloc -q
```

```rust title="src/main.rs"
use serde::{Deserialize, Serialize};
use std::time::Instant;

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
struct Order {
    id: u64,
    drink: String,
    cups: u8,
    paid: bool,
}

fn main() {
    let order = |id| Order { id, drink: "Latte".into(), cups: 2, paid: true };
    println!("one order as JSON: {}", serde_json::to_string(&order(1)).unwrap());
    println!("binary:            {:?}", postcard::to_allocvec(&order(1)).unwrap());

    let orders: Vec<Order> = (0..200_000).map(order).collect();
    let json = serde_json::to_vec(&orders).unwrap();
    let binary = postcard::to_allocvec(&orders).unwrap();
    println!("200,000 orders: {} KB and {} KB", json.len() / 1000, binary.len() / 1000);

    let start = Instant::now();
    let a: Vec<Order> = serde_json::from_slice(&json).unwrap();
    let json_time = start.elapsed();
    let start = Instant::now();
    let b: Vec<Order> = postcard::from_bytes(&binary).unwrap();
    println!("reading: {} ms and {} ms", json_time.as_millis(), start.elapsed().as_millis());
    assert_eq!(a, b);
}
```

```bash
cargo run -q --release
```

```text title="Example run"
one order as JSON: {"id":1,"drink":"Latte","cups":2,"paid":true}
binary:            [1, 5, 76, 97, 116, 116, 101, 2, 1]
200,000 orders: 10088 KB and 2183 KB
reading: 49 ms and 13 ms
```

- `postcard` writes the values in the order of the fields, without names. Small numbers take one byte, large ones more (a *varint*).
- The price: without exactly this struct, nobody can read the bytes. If you add a field, **old data cannot be read any more**.

| Format | Names in it | Can it change? | Good for |
| --- | --- | --- | --- |
| JSON | yes | Easily | Web, between teams, logs |
| TOML, YAML | yes | Easily | Settings written by people |
| CSV | only at the top | Hardly | Tables, spreadsheets |
| MessagePack, CBOR | yes, or as numbers | Easily | Like JSON, but smaller |
| Protocol Buffers | numbers instead of names | Yes, according to fixed rules | Between services. See the page about gRPC |
| postcard and similar | no | No | A cache, the same program on both sides, tiny devices |

## Worked example

The settings file from last year must still work. But in the new version, there is not one server, but several:

- old: `server = "a.example"`
- new: `servers = ["a.example", "b.example"]`

**1. One type for reading, which knows both. Another one for working, which only knows the new form.** Then the rest of the program has nothing to do with the past.

**2. The step in between checks:** both at the same time? None at all?

```rust title="src/main.rs"
use serde::Deserialize;

/// What may stand in the file, in any version.
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct OnDisk {
    server: Option<String>,
    servers: Option<Vec<String>>,
}

/// What the program works with. At least one server.
#[derive(Debug, Deserialize)]
#[serde(try_from = "OnDisk")]
struct Settings {
    servers: Vec<String>,
}

impl TryFrom<OnDisk> for Settings {
    type Error = &'static str;
    fn try_from(file: OnDisk) -> Result<Self, Self::Error> {
        let servers = match (file.server, file.servers) {
            (Some(one), None) => vec![one],
            (None, Some(many)) if !many.is_empty() => many,
            (Some(_), Some(_)) => return Err("`server` is the old form of `servers`, please use only one"),
            _ => return Err("no server given"),
        };
        Ok(Settings { servers })
    }
}

fn main() {
    let files = [
        r#"server = "a.example""#,
        r#"servers = ["a.example", "b.example"]"#,
        r#"servers = []"#,
        "server = \"a\"\nservers = [\"b\"]",
    ];
    for text in files {
        match toml::from_str::<Settings>(text) {
            Ok(settings) => println!("{:?}", settings.servers),
            Err(problem) => println!("refused: {}", problem.message()),
        }
    }
}
```

```bash
cargo run -q
cd ..
```

```text
["a.example"]
["a.example", "b.example"]
refused: no server given
refused: `server` is the old form of `servers`, please use only one
```

**What you should remember:** Keep the form outside and the form inside apart. The outer one is a promise to others and grows slowly. The inner one is yours, and you may change it every day.

## Demo lab

1. `./36-data-formats/setup.sh`, then `cd ~/rust-labs/36-data-formats`.
2. Three foreign systems send the café their orders: one JSON with strange names, one JSON Lines file with events, one CSV. `TASK.md` shows an example of each. You write types and three functions that all give the same inner type `Order`.
3. The tests also contain bad data: numbers as text, unknown events, amounts such as 4.5, the customer Null.
4. `cargo test`, then compare with the solution, then `./36-data-formats/teardown.sh`.

## Exercises

**Recall**

1. What do `Serialize` and `Deserialize` allow?
2. What happens with an unknown field by default?
3. Why should you send long numbers as text?

**Apply**

4. A field is called `created-at` in JSON. Write the attribute.
5. Field `retries` may be missing, then it is 3. Write it.
6. An interface answers with either `{"ok": true, "price": 450}` or `{"ok": false, "error": "closed"}`. Describe a good type and how you get there.

**Troubleshoot**

7. `missing field 'note' at line 1 column 20`, although `note` may be missing. What is wrong in the struct?
8. "invalid type: string "2", expected u8". The other side can't be changed. What do you do?
9. After an update, the program can't read its own cache file. It was written with a binary format. Explain, and name two solutions.

**Design**

10. Which format for: settings of a service? Messages between 30 services? A list of measurements, 50 GB per day?
11. You offer a web interface. Which changes to the JSON may you make without telling anybody?
12. A partner sends dates as `03/04/2026`. What do you ask, and how do you store it?

<details>
<summary>Solutions</summary>

1. Writing the type into a format, and reading it from one.
2. It is ignored, unless there is `deny_unknown_fields`.
3. JavaScript and others read numbers as `f64`. Above 2 to the power of 53, they are rounded.
4. `#[serde(rename = "created-at")] created_at: ...`, or `rename_all = "kebab-case"` for the whole struct.
5. `#[serde(default = "three")] retries: u32` with `fn three() -> u32 { 3 }`.
6. Inside: `Result<u32, String>` or an enum `Answer { Price(u32), Refused(String) }`. Read into a struct with `ok: bool, price: Option<u32>, error: Option<String>`, and turn it into the enum with `try_from`. So combinations such as "ok without a price" are refused.
7. The field has the type `String` instead of `Option<String>`, and has no `#[serde(default)]`.
8. A function for `#[serde(deserialize_with = "...")]` that takes a text and calls `parse`. Or `try_from = "String"` on a newtype. If both forms occur: an `untagged` enum with a number and a text.
9. Binary formats without names depend on the exact fields and their order. A new field shifts everything. Solutions: write a version number in front and throw away a cache with an old one; or take a format with names or numbers (CBOR, Protocol Buffers).
10. TOML or YAML. JSON or Protocol Buffers. A binary format by columns such as Parquet, or at least compressed JSON Lines.
11. Adding a field that nobody has to know. Not: renaming, removing, changing a type or a unit, or using new values in an enum if old readers refuse them.
12. Whether it is 3 April or 4 March, and in which time zone. Store it as a date type, and in the format as `2026-04-03`.

</details>

## Break-fix scenario

Time limit: 20 minutes. `./36-data-formats/break.sh`, then `~/rust-labs/36-data-formats-broken`.

**The message:** "Since the partner has added a field, we don't get orders any more. And the total of the day is wrong by a few cents."

<details>
<summary>Solution</summary>

1. `cargo test` shows two failures: an order with an additional field is refused, and 19.99 becomes 1998 cents.
2. The first one: `deny_unknown_fields` on a type for **foreign messages**. It belongs on settings files. For messages, others must be able to add something. Repair: take it away.
3. The second one: the price comes as the number `19.99`, and the code calculates `(price * 100.0) as u32`. `19.99 * 100.0` is 1998.9999999999998, and `as` cuts off. Repair: `(price * 100.0).round()`, and check that it is not negative and not too large. Better still: agree with the partner on whole cents, or on text.
4. Lesson: decide for each format who may change it. And never cut off money.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 8 of 10. Explain any wrong answer to yourself before you continue.

```quiz
? What does serde do itself?
- It reads JSON files
+ It connects your types with formats that live in other crates
- It compresses data
! serde_json, toml and postcard each know one format.

? Which derive do you need in order to read a type from JSON?
= Deserialize | serde::Deserialize
! Serialize is for writing.

? A field is Option<String>. In the JSON, it is missing. What happens?
- An error
+ It becomes None
- It becomes an empty text
! null also gives None.

? Up to which power of two do whole numbers fit exactly into an f64? Type the exponent.
= 53
! Beyond it, there are gaps. JavaScript reads all JSON numbers like this.

? Where does deny_unknown_fields belong?
+ On settings files, so that typing mistakes are noticed
- On all messages from other services
- Nowhere
! Services must be able to add fields without breaking the others.

? How do you send an amount of money?
- As the number 4.5
+ As whole cents, 450
- As f32, to save space
! Floating-point numbers cannot hold 0.1 exactly.

? Which attribute gives an enum in the form {"event":"paid", ...}?
= tag | tag = "event" | #[serde(tag = "event")]
! Without it, the variant is put around as an outer name.

? What is the Norway problem?
- Letters such as å are lost
+ YAML 1.1 reads the word no as false
- Time zones in the north are wrong
! Quotation marks help, and types that expect a text.

? What is the price of a binary format without field names?
- It is slower
- It can only hold numbers
+ Old data can no longer be read once the struct has changed
! Good for caches, bad for anything that must last for years.

? How do you process 100 GB of JSON?
+ As JSON Lines, one value per line
- With Value instead of a struct
- With more memory
! Then only one line at a time must be in memory.
```

## Common mistakes

| Mistake | Effect | Better |
| --- | --- | --- |
| `Value` everywhere | Errors only appear deep inside | A struct with the fields you need |
| One struct for the database, the interface and the logic | No change is possible without breaking others | Types for outside, types for inside, `From` in between |
| `split(',')` for CSV | Wrong as soon as there is a comma in a name | The crate `csv` |
| Building JSON with `format!` | A quotation mark in a name breaks it, or worse | `json!` or a struct |
| Floating-point numbers for money | Cents are missing | Whole numbers |
| Reading without a size limit | One request fills the memory | Limit before parsing |

## In production

- Test with **real** foreign data. Save examples as files in `tests/data/`, and read all of them in a test.
- Test old versions too: a file from last year must stay in the test for ever.
- If a message cannot be read, do not throw it away. Put it aside with the reason, and count it.
- Do not log complete messages. Names, addresses and tokens are in them.
- If JSON really is the bottleneck (measure it first): borrowed fields, then `simd-json` or `sonic-rs`, then another format.

## The same idea in other languages

| | Rust | Python | Go |
| --- | --- | --- | --- |
| JSON to type | `serde` derive, checked | `json` gives dictionaries. [pydantic](/programming/python/24-data-formats/) checks | [`encoding/json`](/programming/go/28-files-and-json/) with field tags |
| Missing field | Error, or `Option`, `default` | `KeyError`, or an error from pydantic | Silently the zero value |
| Unknown field | Ignored, can be refused | Ignored, can be refused | Ignored, can be refused |
| When does the code for it arise? | During compiling | At run time | At run time, through reflection |

The largest difference is the missing field. In Go, `cups` is then simply 0, and you cannot see whether the other side said 0 or nothing.

## Oral questions

1. Explain why ten formats and a hundred types need so little code with serde. (See [Mental model](#mental-model).)
2. Name five traps of JSON, and what you do about them. ([The traps](#the-traps))
3. How do you make sure that no invalid order can exist in your program? ([Checking while reading](#checking-while-reading))
4. How does a format change over years without breaking anybody? ([Worked example](#worked-example))
5. When do you choose a binary format, and what do you pay for it? ([Binary formats](#binary-formats))

## Cheat sheet

```rust norun
#[derive(Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]          // deny_unknown_fields for settings
struct T {
    #[serde(rename = "type")] kind: String,
    #[serde(default)] list: Vec<String>,
    #[serde(skip_serializing_if = "Option::is_none")] note: Option<String>,
    #[serde(alias = "old")] new: u8,
    #[serde(flatten)] rest: Inner,
}
#[serde(tag = "type", rename_all = "snake_case")] enum Event { .. }
#[serde(try_from = "u8")] struct Checked(u8);

serde_json::from_str::<T>(s)?      from_slice(bytes)?    from_reader(r)?
serde_json::to_string(&t)?         to_string_pretty(&t)? to_writer(w, &t)?
json!({ "a": 1 })                  value["a"]            value.pointer("/a/0")
toml::from_str::<T>(s)?            serde_saphyr::from_str::<T>(s)?
csv::Reader::from_path(p)?.deserialize::<Row>()
```

## Primary sources

- [serde.rs](https://serde.rs/): the whole guide, especially attributes and enum forms
- [serde_json](https://docs.rs/serde_json), [toml](https://docs.rs/toml), [csv](https://docs.rs/csv), [postcard](https://docs.rs/postcard)
- [RFC 8259: JSON](https://www.rfc-editor.org/rfc/rfc8259), section 6 about numbers
- [RFC 3339: times on the internet](https://www.rfc-editor.org/rfc/rfc3339)
- [YAML 1.2.2](https://yaml.org/spec/1.2.2/)
- [JSON Lines](https://jsonlines.org/)

```next
win Data come in checked, and go out in the form that the other side needs. Jennifer Null has ordered a cappuccino, and Norway is a country again.
hook The orders now have to go to the supplier, over the internet. The supplier's server answers in 40 milliseconds. Mostly. Sometimes in 40 seconds, and sometimes it says yes, but you don't hear it. Did you order now, or not?
/programming/rust/37-http-clients/ | HTTP clients
```
