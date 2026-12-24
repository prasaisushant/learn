---
title: Collections
description: Vec, HashMap, BTreeMap, HashSet, VecDeque and BinaryHeap. How they work inside, what they cost, and how to choose the right one.
sidebar:
  label: Collections
  order: 16
---

*Tested with Rust 1.100.1 (edition 2024). Time: about 75 minutes with the lab.*

```story
"Which drink did we sell most often this month?" asks Mira. Lena has all 40,000 orders in a `Vec`. For each order, her program walks through all 40,000 orders and counts how often this drink occurs. It works. Lena starts it, gets herself a coffee, drinks it, and comes back. It is still running.
Zoë looks over her shoulder. "You have a cloakroom without numbers", she says. "For each coat, you walk past all the others."
Two lines later, the answer is there before Lena has lifted her finger from the key.
```

```guess
? You look for one name among a million. In an unsorted list, it takes a million looks in the worst case. How many does a hash map need?
- About 1,000
- About 20
+ About 1, no matter how many names there are
! It calculates from the name **where** it must lie, and looks there. This sounds like magic. After this page, it is only a cloakroom with numbers.
```

## The basics first

### A row: Vec

You know `Vec` well. Here are its daily movements again, in one place:

```bash
cargo new collections -q
cd collections
```

```rust
fn main() {
    let mut queue = vec!["Ada", "Ben"];
    queue.push("Zoë");
    queue.insert(1, "Mira");
    println!("{queue:?} {}", queue.len());

    let last = queue.pop();
    let first = queue.remove(0);
    println!("{last:?} {first} {queue:?}");

    println!("{:?} {:?}", queue.first(), queue.get(9));
    println!("{}", queue.contains(&"Ben"));
}
```

```text
["Ada", "Mira", "Ben", "Zoë"] 4
Some("Zoë") Ada ["Mira", "Ben"]
Some("Mira") None
true
```

- `push` and `pop` work at the **end**. That is cheap.
- `insert(1, x)` and `remove(0)` work somewhere else. Then all elements behind it have to move by one place. With a million elements, this is a lot of work.

### A cloakroom: HashMap

A **map** connects a **key** with a **value**: a name with a number, an address with a server, a drink with a price. In Python it is called a dictionary.

```rust
use std::collections::HashMap;

fn main() {
    let mut prices = HashMap::new();
    prices.insert("Latte", 420);
    prices.insert("Tea", 280);

    println!("{:?}", prices.get("Latte"));
    println!("{:?}", prices.get("Mocha"));

    if let Some(cents) = prices.get("Tea") {
        println!("a tea costs {cents}");
    }
    println!("{:?}", prices.insert("Tea", 300));
    println!("{}", prices["Tea"]);
}
```

```text
Some(420)
None
a tea costs 280
Some(280)
300
```

1. `use std::collections::HashMap;` fetches the type. Unlike `Vec`, it is not there automatically.
2. `insert(key, value)` puts something in. If the key was already there, the value is replaced, and you get the **old** one: `Some(280)`.
3. `get(key)` gives an `Option`, because the key may be missing.
4. `prices["Tea"]` gives the value directly and **panics** if it is missing. It is only for looking. You cannot assign with it.

### Counting: the most useful line of this page

```rust
use std::collections::HashMap;

fn main() {
    let orders = ["Latte", "Tea", "Latte", "Espresso", "Latte", "Tea"];
    let mut sold = HashMap::new();
    for drink in orders {
        *sold.entry(drink).or_insert(0) += 1;
    }
    println!("{} {} {}", sold["Latte"], sold["Tea"], sold["Espresso"]);
}
```

```text
3 2 1
```

Slowly, from left to right:

1. `sold.entry(drink)`: "show me the place for this drink, no matter whether it is empty or taken".
2. `.or_insert(0)`: "if it is empty, put a 0 in". You get a `&mut` to the value in the place.
3. `* ... += 1`: follow the reference and count.

```scene
title Counting with entry
c person 0,1 "Your code" "Latte"
h key 50,1 "Hash" "Latte -> place 5"
a box 100,0 "Place 5" "Latte: 2"
b box 100,1 "Place 6" "empty"
d box 100,2 "Place 2" "Tea: 1"
c -- h
h -- a
h -- b
h -- d
step From the key, a number is calculated: the **hash**. It says in which place to look. | c>h "Latte" blue | hi h
step So the program looks only there, not in all the others. The place is taken: `Latte` is already there. | h>a "place 5" blue | hi a
step The value in the place grows by 1. Nothing was searched. | h>a "+1 = 3" green | hi a
```

:::tip[First visit?]
`Vec`, `HashMap` and the line with `entry`: with these, you solve nine of ten tasks. Then read "Which one do I take?" and do the lab. The parts about hashing are for a second visit.
:::

## Why this matters

In December 2011, two researchers showed that they could bring a web server to its knees with one single request of some megabytes. No password, no gap in the code. They sent a form with many thousands of field names that were chosen so that all landed in the **same place** of the hash map. The quick cloakroom became one long queue. Almost all languages were affected: PHP, Java, Python, Ruby, .NET.

Whoever knows how a map works inside understands this attack in one sentence. And knows why Rust takes a different hash function from the beginning.

## Objectives

After this page you can:

- use the six important collections, and choose one with reasons
- count, group and look up with `entry`
- sort by any rule
- explain what a hash is, what a collision is, and what O(1), O(log n) and O(n) mean
- say what a key must be able to do
- avoid the typical ownership problems with maps
- measure whether your choice was right

## Prerequisites

- [Enums and pattern matching](/programming/rust/14-enums/)
- [Stack and heap](/programming/rust/07-stack-and-heap/)

## Mental model

```cards
chart | Vec | A row of houses. You know the number, you go there | blue
key | HashMap | A cloakroom with numbers. Quick, but without any order | green
book | BTreeMap | A dictionary. Sorted, you can also ask "from K to M" | purple
yes | HashSet | A guest list. Only: is the name on it or not? | orange
pipe | VecDeque | A queue. In at the back, out at the front | blue
bell | BinaryHeap | The emergency room. The most urgent one is next | red
```

## In depth

### Which one do I take?

```mermaid
flowchart TD
  A{"Do you look for things<br/>by a key?"} -->|no| B{"Taken out<br/>where?"}
  B -->|"at the end, or only read"| V["Vec"]
  B -->|"at the front"| D["VecDeque"]
  B -->|"the largest first"| H["BinaryHeap"]
  A -->|yes| C{"Is there a value<br/>for the key?"}
  C -->|"no, only yes or no"| S["HashSet / BTreeSet"]
  C -->|yes| E{"Do you need<br/>an order?"}
  E -->|no| M["HashMap"]
  E -->|yes| T["BTreeMap"]
```

If in doubt: `Vec`. It is the simplest and lies in one piece in memory. For **small** amounts, up to some dozens, searching in a `Vec` is often even quicker than a map.

### What does it cost? The O words

Programmers describe the cost of an action by how it **grows** with the number of elements `n`:

| Spelled | Read | Means | With 1,000 | With 1,000,000 |
| --- | --- | --- | --- | --- |
| O(1) | constant | Always the same | 1 | 1 |
| O(log n) | logarithmic | One step more for each doubling | 10 | 20 |
| O(n) | linear | Look at all | 1,000 | 1,000,000 |
| O(n log n) | | Sorting | 10,000 | 20,000,000 |
| O(n²) | quadratic | For each one, look at all | 1,000,000 | 1,000,000,000,000 |

| Action | `Vec` | `VecDeque` | `HashMap` | `BTreeMap` |
| --- | --- | --- | --- | --- |
| Element number i | O(1) | O(1) | not possible | not possible |
| Add at the end | O(1) | O(1) | O(1) | O(log n) |
| Add or remove at the front | **O(n)** | O(1) | O(1) | O(log n) |
| Look for a value or key | **O(n)** | O(n) | O(1) | O(log n) |
| All in sorted order | sort first, O(n log n) | same | sort first | **O(n)** |

Lena's program walked through all orders for **each** order: O(n) for each of n. 40,000 × 40,000 makes 1.6 billion comparisons of texts. That is the quadratic row, and it is where most slow programs come from.

Let us measure it. 100,000 numbers, and for 20,000 of them we ask: "is it there?"

```rust
use std::collections::{BTreeSet, HashSet};
use std::time::Instant;

fn main() {
    let list: Vec<u64> = (0..100_000).map(|n| n * 7).collect();
    let hash: HashSet<u64> = list.iter().copied().collect();
    let tree: BTreeSet<u64> = list.iter().copied().collect();

    let start = Instant::now();
    let found = (0..20_000).filter(|n| list.contains(n)).count();
    println!("Vec       {found} in {:?}", start.elapsed());

    let start = Instant::now();
    let found = (0..20_000).filter(|n| tree.contains(n)).count();
    println!("BTreeSet  {found} in {:?}", start.elapsed());

    let start = Instant::now();
    let found = (0..20_000).filter(|n| hash.contains(n)).count();
    println!("HashSet   {found} in {:?}", start.elapsed());
}
```

```bash
cargo run -q --release
```

```text title="Example run"
Vec       2858 in 472.271144ms
BTreeSet  2858 in 870.258µs
HashSet   2858 in 902.979µs
```

The list needs about 500 times as long. The tree and the hash set are close together here, because we ask for the numbers in order, and the tree likes that. With random questions and more elements, the hash set wins.

The chains of dots are read from left to right: `(0..100_000).map(|n| n * 7)` makes the numbers 0, 7, 14 and so on. `copied()` makes plain numbers out of references. `collect()` puts everything into the collection whose type stands on the left. `filter` lets through only those for which the answer is yes, and `count()` counts them. They get their own page: [Iterators](/programming/rust/20-iterators/).

`Instant::now()` starts a stopwatch, and `elapsed()` reads it. Always measure with `--release`: the normal build is made for searching errors, not for speed.

### Vec: more tools

```rust
fn main() {
    let mut cups = vec![5, 3, 8, 3, 1, 8, 9];

    cups.retain(|n| *n != 1);
    println!("{cups:?}");
    cups.sort();
    cups.dedup();
    println!("{cups:?} {:?} {:?}", cups.binary_search(&8), cups.binary_search(&4));

    cups.extend([20, 10]);
    cups.truncate(5);
    let tail: Vec<i32> = cups.drain(3..).collect();
    println!("{cups:?} {tail:?}");

    cups.swap_remove(0);
    println!("{cups:?}");

    for pair in [1, 2, 3, 4, 5].chunks(2) {
        print!("{pair:?} ");
    }
    for pair in [1, 2, 3, 4].windows(2) {
        print!("{pair:?} ");
    }
    println!("{:?}", [vec![1, 2], vec![3]].concat());
}
```

```text
[5, 3, 8, 3, 8, 9]
[3, 5, 8, 9] Ok(2) Err(1)
[3, 5, 8] [9, 20]
[8, 5]
[1, 2] [3, 4] [5] [1, 2] [2, 3] [3, 4] [1, 2, 3]
```

| Method | Does |
| --- | --- |
| `retain(f)` | Keeps only elements for which `f` says yes |
| `dedup()` | Removes equal **neighbours**. So sort first |
| `binary_search(&x)` | Finds quickly, only in a **sorted** list. `Ok(place)`, or `Err(place where it would belong)` |
| `extend(others)` | Adds several |
| `truncate(n)` | Cuts off after n elements |
| `drain(range)` | Takes a part out, and gives it to you |
| `swap_remove(i)` | Removes in O(1): the last element jumps into the gap. The order changes |
| `chunks(n)` | Pieces of n elements |
| `windows(n)` | A window of n neighbours that moves on by one |

### Sort by any rule

```rust
#[derive(Debug, Clone)]
struct Drink {
    name: &'static str,
    cents: u32,
    rating: f64,
}

fn main() {
    let mut menu = vec![
        Drink { name: "Tea", cents: 280, rating: 4.1 },
        Drink { name: "Latte", cents: 420, rating: 4.8 },
        Drink { name: "Mocha", cents: 420, rating: 4.4 },
    ];
    menu.sort_by_key(|d| d.name);
    print_names(&menu);
    menu.sort_by_key(|d| std::cmp::Reverse(d.cents));
    print_names(&menu);
    menu.sort_by(|a, b| b.cents.cmp(&a.cents).then(a.rating.total_cmp(&b.rating)));
    print_names(&menu);

    let best = menu.iter().max_by(|a, b| a.rating.total_cmp(&b.rating));
    println!("{best:?}");
}

fn print_names(menu: &[Drink]) {
    let names: Vec<_> = menu.iter().map(|d| d.name).collect();
    println!("{names:?}");
}
```

```text
["Latte", "Mocha", "Tea"]
["Latte", "Mocha", "Tea"]
["Mocha", "Latte", "Tea"]
Some(Drink { name: "Latte", cents: 420, rating: 4.8 })
```

- `sort_by_key(f)`: `f` gives the thing by which to sort. `Reverse(...)` turns it round.
- `sort_by(f)`: `f` gets two elements and says which one comes first. `b.cmp(&a)` is descending. `.then(...)` is the second rule for equals.
- Decimal numbers have no complete order because of `NaN`. So you take `total_cmp`, which puts `NaN` at a fixed place.
- `sort` keeps equal elements in their old order (it is **stable**). `sort_unstable` does not, and is a bit quicker.

### HashMap: more tools

```rust
use std::collections::HashMap;

fn main() {
    let orders = [("Ada", "Latte"), ("Ben", "Tea"), ("Ada", "Mocha"), ("Zoë", "Tea")];

    let mut by_guest: HashMap<&str, Vec<&str>> = HashMap::new();
    for (guest, drink) in orders {
        by_guest.entry(guest).or_default().push(drink);
    }
    println!("{:?}", by_guest["Ada"]);

    let mut names: Vec<_> = by_guest.keys().copied().collect();
    names.sort();
    println!("{names:?}");

    if let Some(list) = by_guest.get_mut("Ben") {
        list.push("Cake");
    }
    println!("{:?} {:?}", by_guest.remove("Ben"), by_guest.contains_key("Ben"));
    by_guest.retain(|_, list| list.len() > 1);
    println!("{by_guest:?}");

    let prices = HashMap::from([("Tea", 280), ("Latte", 420)]);
    let total: u32 = prices.values().sum();
    let list: HashMap<&str, usize> = ["Tea", "Latte"].iter().map(|n| (*n, n.len())).collect();
    println!("{total} {}", list["Latte"]);
}
```

```text
["Latte", "Mocha"]
["Ada", "Ben", "Zoë"]
Some(["Tea", "Cake"]) false
{"Ada": ["Latte", "Mocha"]}
700 5
```

- `or_default()` puts the start value of the type in: 0, an empty text, an empty list. The line with `push` is the pattern for **grouping**.
- `for (key, value) in &map` walks through all. `for (key, value) in &mut map` lets you change the values.
- `collect()` builds a map from pairs, and `HashMap::from([...])` does it from a fixed list.

| Method | Does |
| --- | --- |
| `keys()`, `values()` | Walk only through the keys, or only through the values. `sum()` adds them up |
| `get(k)`, `get_mut(k)` | Perhaps the value, for looking or for changing |
| `contains_key(k)` | Is it there? |
| `remove(k)` | Takes the entry out, and gives you the value as `Some` |
| `retain(\|key, value\| ...)` | Keeps only the entries for which the answer is yes. `_` stands for "I don't need the key" |

**A `HashMap` has no order.** And not only that: it is a **different** one at each start of the program:

```rust
use std::collections::HashMap;

fn main() {
    let map: HashMap<u32, char> = (1..=6).zip('a'..).collect();
    println!("{:?}", map.keys().collect::<Vec<_>>());
}
```

```text title="Example run"
[&4, &6, &2, &3, &1, &5]
```

```text title="Example run"
[&6, &3, &2, &5, &1, &4]
```

If you compare outputs, in tests or with `diff`, sort first or take a `BTreeMap`. Forgetting this gives you tests that fail "sometimes".

### What happens inside

How does the cloakroom know the place? Three steps:

1. A **hash function** turns the key into a large number. The same key always gives the same number, and a similar key gives a completely different one.
2. This number is cut down to the number of places, for example with "remainder of the division by 8".
3. In the place lie the key **and** the value. The key is compared, to be sure.

```boxes
title Eight places. "Tea" and "Mocha" would like to have the same one
row
seg 0 | free | gray
seg 1 | Tea, 280 | blue
seg 2 | Mocha, 450 | orange
seg 3 | free | gray
seg 4 | free | gray
seg 5 | Latte, 420 | blue
seg 6 | free | gray
seg 7 | free | gray
```

Two keys can land in the same place. This is a **collision**. Then the second one takes the next free place, and on searching, one or two places more are looked at. As long as enough places are empty, this happens seldom. When about seven eighths are taken, the map gets a room of double size, and everything moves. That is the same trick as with `Vec`.

And the attack from the beginning? Whoever knows the hash function can calculate a million keys for the same place. So Rust's `HashMap` uses **SipHash with a random secret** for each map. An attacker cannot calculate it. That is also the reason for the changing order. The price: it is a bit slower than simpler functions. If the keys do not come from outside and speed is important, there are the crates `rustc-hash` and `ahash`, with the same use.

### What a key must be able to do

```rust fails
use std::collections::HashMap;

struct Table {
    room: String,
    number: u32,
}

fn main() {
    let mut guests = HashMap::new();
    let table = Table { room: String::from("garden"), number: 4 };
    println!("{} {}", table.room, table.number);
    guests.insert(table, "Ada");
}
```

```text
error[E0277]: the trait bound `Table: Eq` is not satisfied
    --> src/main.rs:12:12
     |
  12 |     guests.insert(table, "Ada");
     |            ^^^^^^ ----- `Table` doesn't satisfy the trait bound
     |            |
     |            the trait `Eq` is not implemented for `Table`
     |
note: required by a bound in `HashMap::<K, V, S, A>::insert`
    --> /home/mira/.rustup/toolchains/stable-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/std/src/collections/hash/map.rs:891:8
     |
 889 | impl<K, V, S, A> HashMap<K, V, S, A>
 890 | where
 891 |     K: Eq + Hash,
     |        ^^ required by this bound in `HashMap::<K, V, S, A>::insert`
...
1332 |     pub fn insert(&mut self, k: K, v: V) -> Option<V> {
     |
help: consider annotating `Table` with `#[derive(Eq)]`
     |
   3 + #[derive(Eq)]
   4 | struct Table {
     |

error[E0277]: the trait bound `Table: Hash` is not satisfied
    --> src/main.rs:12:12
     |
  12 |     guests.insert(table, "Ada");
     |            ^^^^^^ ----- `Table` doesn't satisfy the trait bound
     |            |
     |            the trait `Hash` is not implemented for `Table`
     |
note: required by a bound in `HashMap::<K, V, S, A>::insert`
    --> /home/mira/.rustup/toolchains/stable-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/std/src/collections/hash/map.rs:891:13
     |
 889 | impl<K, V, S, A> HashMap<K, V, S, A>
 890 | where
 891 |     K: Eq + Hash,
     |             ^^^^ required by this bound in `HashMap::<K, V, S, A>::insert`
...
1332 |     pub fn insert(&mut self, k: K, v: V) -> Option<V> {
     |
help: consider annotating `Table` with `#[derive(Hash)]`
     |
   3 + #[derive(Hash)]
   4 | struct Table {
     |

For more information about this error, try `rustc --explain E0277`.
error: could not compile `collections` (bin "collections") due to 2 previous errors
```

A key needs `Hash` (calculate the number) and `Eq` (compare). The compiler tells you the line to write: `#[derive(PartialEq, Eq, Hash)]`. For a `BTreeMap`, it is `Ord` instead, together with `PartialOrd`, `Eq` and `PartialEq`.

- Decimal numbers cannot be keys, because `NaN` is not equal to itself. Take cents instead of euros, or a text.
- Several values together are simply a tuple: `HashMap<(String, u32), Guest>`.
- A key in a map cannot be changed, because its place would then be wrong. Rust gives you no `&mut` to a key. In Python, one has to know this. Here, the compiler does.

### Ownership in collections

A collection **owns** what you put in:

```rust
use std::collections::HashMap;

fn main() {
    let mut ages: HashMap<String, u32> = HashMap::new();
    let name = String::from("Ada");
    ages.insert(name, 36);

    println!("{:?}", ages.get("Ada"));
    let copy = ages.get("Ada").copied().unwrap_or(0);
    ages.insert(String::from("Ben"), copy + 1);
    println!("{}", ages["Ben"]);
}
```

```text
Some(36)
37
```

- After `insert`, `name` belongs to the map. With a map of `&str`, the texts must live elsewhere, longer than the map.
- To look up in a `HashMap<String, _>`, a `&str` is enough. You need not build a `String` for it.
- `.copied()` turns an `Option<&u32>` into an `Option<u32>`. Then nothing in the map is borrowed any more, and you may change it. (`.cloned()` does the same for types with `Clone`.)

This is the most common conflict of this page:

```rust fails
use std::collections::HashMap;

fn main() {
    let mut stock: HashMap<&str, u32> = HashMap::from([("beans", 5), ("milk", 0)]);
    for (name, amount) in &stock {
        if *amount == 0 {
            stock.remove(name);
        }
    }
    println!("{}", stock.len());
}
```

```text
error[E0502]: cannot borrow `stock` as mutable because it is also borrowed as immutable
 --> src/main.rs:7:13
  |
5 |       for (name, amount) in &stock {
  |       -                     ------
  |       |                     |
  |       |                     immutable borrow occurs here
  |  _____|                     immutable borrow later used here
  | |
6 | |         if *amount == 0 {
7 | |             stock.remove(name);
  | |             ^^^^^^^^^^^^^^^^^^ mutable borrow occurs here
8 | |         }
9 | |     }
  | |_____- this for loop borrows `stock` immutably, preventing mutation within its body
  |
  = help: consider using an index-based loop instead, or collecting modifications into a separate collection

For more information about this error, try `rustc --explain E0502`.
error: could not compile `collections` (bin "collections") due to 1 previous error
```

Whoever walks through a collection must not remove anything from it at the same time. In C++, this is a memory error. In Python, a `RuntimeError` at run time. Here, it is a message, and the solution is `stock.retain(|_, amount| *amount > 0);`.

### BTreeMap: with order

```rust
use std::collections::BTreeMap;

fn main() {
    let mut log = BTreeMap::new();
    log.insert(930, "Bruna on");
    log.insert(1215, "queue to the door");
    log.insert(1040, "milk is empty");
    log.insert(1700, "closed");

    for (time, text) in &log {
        println!("{time:04} {text}");
    }
    println!("{:?}", log.range(1000..1300).map(|(time, _)| time).collect::<Vec<_>>());
    println!("{:?}", log.first_key_value());
    println!("{:?}", log.range(..1200).next_back());
}
```

```text
0930 Bruna on
1040 milk is empty
1215 queue to the door
1700 closed
[1040, 1215]
Some((930, "Bruna on"))
Some((1040, "milk is empty"))
```

(`next_back()` takes the last one of the range instead of the first.)

It is always sorted by the key, and it can answer **questions about ranges**: "everything between ten and one", "the last entry before noon". A `HashMap` cannot do that.

Inside, it is a tree whose nodes hold up to eleven keys each. At every node, you see which way to go on, as in a library: letters K to M, this shelf, this row. 20 decisions are enough for a million entries, and thanks to the thick nodes, there are only about six jumps in memory.

### Sets

A set is a map without values. The question is only: is it in there?

```rust
use std::collections::BTreeSet;

fn main() {
    let yesterday = BTreeSet::from(["Ada", "Ben", "Zoë"]);
    let today = BTreeSet::from(["Ada", "Mira", "Zoë"]);

    println!("both:      {:?}", yesterday.intersection(&today).collect::<Vec<_>>());
    println!("only new:  {:?}", today.difference(&yesterday).collect::<Vec<_>>());
    println!("all:       {:?}", yesterday.union(&today).collect::<Vec<_>>());

    let mut seen = std::collections::HashSet::new();
    for name in ["Ada", "Ben", "Ada"] {
        if !seen.insert(name) {
            println!("{name} was here already");
        }
    }
}
```

```text
both:      ["Ada", "Zoë"]
only new:  ["Mira"]
all:       ["Ada", "Ben", "Mira", "Zoë"]
Ada was here already
```

`insert` of a set gives `false` if it was already there. With this, you find duplicates in one line. And `difference` is the heart of many tools for infrastructure: "which servers **should** exist, which ones **do** exist, what must I create?"

### Queues

```rust
use std::cmp::Reverse;
use std::collections::{BinaryHeap, VecDeque};

fn main() {
    let mut queue = VecDeque::from(["Ada", "Ben"]);
    queue.push_back("Zoë");
    println!("{:?} {queue:?}", queue.pop_front());

    let mut last_three = VecDeque::with_capacity(3);
    for degrees in [91, 92, 95, 93, 90] {
        if last_three.len() == 3 {
            last_three.pop_front();
        }
        last_three.push_back(degrees);
    }
    println!("{last_three:?}");

    let mut urgent = BinaryHeap::from([(2, "clean"), (9, "fire"), (5, "milk")]);
    println!("{:?} {:?}", urgent.pop(), urgent.peek());

    let mut next = BinaryHeap::from([Reverse(1215), Reverse(930)]);
    println!("{:?}", next.pop().map(|Reverse(time)| time));
}
```

```text
Some("Ada") ["Ben", "Zoë"]
[95, 93, 90]
Some((9, "fire")) Some((5, "milk"))
Some(930)
```

- A `VecDeque` (say "vec-deck") is a **ring**: the end is followed by the beginning. So nobody has to move when the first one leaves. Good for queues and for "the last n values".
- A `BinaryHeap` always gives the **largest** first. With `Reverse`, you get the smallest: the next appointment, for example. Half of all schedulers work like this.

```scene
title A VecDeque is a ring
a box 0,0 "0" "Zoë"
b box 50,0 "1" "empty"
c box 100,0 "2" "empty"
d box 100,1.4 "3" "empty"
e box 50,1.4 "4" "Ada"
f box 0,1.4 "5" "Ben"
a -- b
b -- c
c -- d
d -- e
e -- f
f -- a
step The queue begins at place 4 with Ada, goes on to 5 with Ben, and from there to place 0 with Zoë. | e>f "" blue ; f>a "" blue | hi e
step Ada is served. Only the sign "begin" moves on to place 5. Nobody has to move up. | | hi f
step Mira comes. She gets place 1, the next free one behind Zoë. | a>b "Mira" green | hi b
```

### Say how much is coming

```rust
use std::collections::HashMap;

fn main() {
    let mut a: Vec<u32> = Vec::new();
    let mut moves = 0;
    let mut capacity = a.capacity();
    for n in 0..100_000 {
        a.push(n);
        if a.capacity() != capacity {
            capacity = a.capacity();
            moves += 1;
        }
    }
    println!("{moves} moves, capacity {capacity}");

    let b: Vec<u32> = Vec::with_capacity(100_000);
    let map: HashMap<u32, u32> = HashMap::with_capacity(100);
    println!("{} {}", b.capacity(), map.capacity() >= 100);
}
```

```text
16 moves, capacity 131072
100000 true
```

If you know the number, `with_capacity` saves all moves. A collection never becomes smaller by itself: a `Vec` that once held a million elements keeps the place after `clear()`. `shrink_to_fit()` gives it back.

## Worked example

Mira's question: the three best-selling drinks of the month, each with the number, the share, and the busiest hour.

**1. What do we have, what do we want?** Lines such as `09 Latte`. Wanted: for each drink a counter, and for each drink a counter for each hour.

**2. Which collection for what?**

- Drink to numbers: look up by key, order unimportant. `HashMap`.
- Hours: 24 of them, numbers from 0 to 23. That is a plain array! `[u32; 24]`. The hour is the place.
- The best three: sort at the end. A `Vec`.

**3. Equal numbers?** Then the output must still always be the same. So a second rule: by name.

```rust
use std::collections::HashMap;

#[derive(Default)]
struct Sales {
    count: u32,
    hours: [u32; 24],
}

fn main() {
    let log = "09 Latte\n09 Espresso\n10 Tea\n10 Latte\n10 Latte\n13 Tea\n14 Mocha\n\
               14 Tea\n14 Espresso\n25 Tea\n17 Latte\nxx\n";

    let mut sales: HashMap<&str, Sales> = HashMap::new();
    let mut skipped = 0;
    for line in log.lines() {
        let entry = line
            .split_once(' ')
            .and_then(|(hour, drink)| Some((hour.parse::<usize>().ok()?, drink)))
            .filter(|(hour, _)| *hour < 24);
        let Some((hour, drink)) = entry else {
            skipped += 1;
            continue;
        };
        let s = sales.entry(drink).or_default();
        s.count += 1;
        s.hours[hour] += 1;
    }

    let total: u32 = sales.values().map(|s| s.count).sum();
    let mut list: Vec<(&str, Sales)> = sales.into_iter().collect();
    list.sort_by(|a, b| b.1.count.cmp(&a.1.count).then(a.0.cmp(b.0)));

    println!("{:<10}{:>5}{:>8}  busiest", "drink", "sold", "share");
    for (name, s) in list.iter().take(3) {
        let share = f64::from(s.count) * 100.0 / f64::from(total);
        let busiest = (0..24).max_by_key(|h| (s.hours[*h], std::cmp::Reverse(*h))).unwrap_or(0);
        println!("{name:<10}{:>5}{share:>7.1}%  {busiest:02}:00", s.count);
    }
    println!("{total} sales, {skipped} lines skipped");
}
```

```text
drink      sold   share  busiest
Latte         4   40.0%  10:00
Tea           3   30.0%  10:00
Espresso      2   20.0%  09:00
10 sales, 2 lines skipped
```

**4. The key `(s.hours[*h], Reverse(*h))`** is a tuple: first the number counts, and among equals, the earlier hour. Tuples are compared from left to right, so they are the simplest way for several rules.

**5. How much work is it?** Each line once: O(n). The sorting only concerns the **different** drinks, so a few dozen. With 40,000 lines, it is done in some milliseconds.

**What you should remember:** describe first what you will **ask** the data. The question chooses the collection. And say in the output what you left out.

## Demo lab

1. `./16-collections/setup.sh`, then `cd ~/rust-labs/16-collections`.
2. You compare what should be with what is: two lists of servers, `want.txt` and `have.txt`, with a name and a version in each line. This is the core of every tool such as Terraform or Kubernetes.
3. `TASK.md` describes the output: which servers to create, which to change, which to delete.
4. Decide first: which collection for `want` and `have`? The output must be the same at each start.
5. `cargo run -q | diff - expected.txt && echo "Same!"`. Run it **ten times**: `for i in $(seq 10); do cargo run -q | diff -q - expected.txt; done`. Silence is good.
6. `./16-collections/teardown.sh`

## Exercises

**Recall**

1. What does `insert` of a `HashMap` give back?
2. Which two traits does the key of a `HashMap` need, and what for?
3. Why is `remove(0)` of a large `Vec` slow, and `pop_front()` of a `VecDeque` not?

**Apply**

4. Write `fn count_words(text: &str) -> BTreeMap<String, usize>` which ignores capital letters.
5. Write `fn has_duplicates(list: &[i32]) -> bool` in O(n).
6. Write `fn two_sum(list: &[i32], target: i32) -> Option<(usize, usize)>`: the places of two numbers whose sum is `target`, with one single walk through the list.

**Troubleshoot**

7. A test fails about every second time, and nobody changes anything. It compares the text of a printed map. Why, and what do you do?
8. `error[E0502]: cannot borrow map as mutable because it is also borrowed as immutable`. Above it stands `let x = map.get("a");`, below it `map.insert(...)`, then `x` is used. What helps?
9. A service needs more and more memory, although `list.clear()` runs every minute. Why does the memory not go down?

**Design**

10. You store when a user was last seen, and you must often delete all who have not been there for an hour. Which collection or collections?
11. Which collection for a menu with 12 drinks that is searched by name?
12. The keys of your map come from requests on the internet. Which two dangers are there, and what do you do?

<details>
<summary>Solutions</summary>

1. The old value as `Some(old)`, or `None` if the key is new.
2. `Hash` to calculate the place, and `Eq` to be sure that it is really this key.
3. All others have to move up by one place. The ring of a `VecDeque` only moves its beginning.
4. and 5. and 6.

   ```rust
   use std::collections::{BTreeMap, HashMap, HashSet};

   fn count_words(text: &str) -> BTreeMap<String, usize> {
       let mut counts = BTreeMap::new();
       for word in text.split_whitespace() {
           *counts.entry(word.to_lowercase()).or_insert(0) += 1;
       }
       counts
   }

   fn has_duplicates(list: &[i32]) -> bool {
       let mut seen = HashSet::new();
       list.iter().any(|n| !seen.insert(n))
   }

   fn two_sum(list: &[i32], target: i32) -> Option<(usize, usize)> {
       let mut places = HashMap::new();
       for (i, n) in list.iter().enumerate() {
           if let Some(j) = places.get(&(target - n)) {
               return Some((*j, i));
           }
           places.insert(*n, i);
       }
       None
   }

   fn main() {
       println!("{:?}", count_words("Tea and Latte and tea"));
       println!("{} {}", has_duplicates(&[1, 2, 3]), has_duplicates(&[1, 2, 1]));
       println!("{:?} {:?}", two_sum(&[3, 9, 4, 1], 13), two_sum(&[1, 2], 9));
   }
   ```

   ```text
   {"and": 2, "latte": 1, "tea": 2}
   false true
   Some((1, 2)) None
   ```

7. The order of a `HashMap` changes with each start. Take a `BTreeMap`, or sort before printing, or compare the maps themselves with `==`.
8. End the borrowing earlier: `.copied()` or `.cloned()`, or use `x` before you insert.
9. `clear()` keeps the capacity for reuse. `shrink_to_fit()` or a new `Vec` gives it back.
10. A `HashMap` from user to time for the look-up, and a `BTreeMap` (or `BinaryHeap`) by time for deleting. Simpler, if it need not be often: only the `HashMap` and `retain` once a minute.
11. A `Vec` or an array. With 12 elements, everything is quick, and the order of the menu stays.
12. Collisions on purpose: keep the standard hash function. Endless growth: limit the number and the length of the keys.

</details>

## Break-fix scenario

Time limit: 20 minutes. `./16-collections/break.sh`, then `~/rust-labs/16-collections-broken`.

**The message:** "The report of the visitors was fine with the test data. With the real data of one day it takes half a minute, and two runs give different orders for guests with the same number of visits."

<details>
<summary>Solution</summary>

1. Measure: `time cargo run -q --release`. Then look for a loop in a loop. `visits.iter().filter(...).count()` stands inside of the loop over all visits. For each of n visits, all n are looked at: O(n²).
2. `if !names.contains(&name)` on a `Vec` in the loop is the same fault once more.
3. Repair: one single walk with `*counts.entry(name).or_insert(0) += 1`.
4. The order: it sorts only by the number. The elements come out of a `HashMap`, so equals have a random order. Add a second rule: `.then(a.0.cmp(b.0))`.
5. Measure again. From about half a minute to less than a tenth of a second.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which method shows the place for a key, taken or empty, for counting? Type its name.
~ entry
~ entry()
! `*map.entry(key).or_insert(0) += 1;`

? What does `map.get("Mocha")` give if there is no such key?
- 0
+ `None`
- A panic
! `map["Mocha"]` would panic.

? You need all entries sorted by the key, always. Which collection?
- `HashMap`
+ `BTreeMap`
- `VecDeque`
! It is sorted at every moment and can also answer questions about ranges.

? What is a collision in a hash map?
- Two maps have the same name
+ Two keys would like to have the same place
- A key is inserted twice
! Then the second one takes another free place, and it takes a little longer to find it.

? Which action is slow for a very long `Vec`?
- `push`
- `list[5]`
+ `insert(0, x)`
! All elements must move.

? Which collection gives the largest element first, each time? Type its name.
= BinaryHeap
! With `Reverse`, it gives the smallest.

? Why is the order in a `HashMap` different at each start?
- Because of a bug
+ Because of a random secret, which protects against chosen collisions
- Because of the clock
! So an attacker cannot calculate the places.

? How many steps does a search in a sorted list with 1,000,000 elements need with `binary_search`?
+ About 20
- About 1,000
- 500,000 on average
! Each step halves the rest. 2 to the power of 20 is about a million.

? What must you do before `dedup()` so that all duplicates disappear?
- Nothing
+ Sort
- Reverse the list
! It only compares neighbours.

? Which method of a map removes all entries that do not fulfil a condition? Type its name.
~ retain
~ retain()
! It keeps those for which the closure gives `true`.
```

## Common mistakes

- **`contains` on a `Vec` in a loop.** The classic of quadratic programs. Take a `HashSet`.
- **Look up twice:** `if map.contains_key(k) { map.get_mut(k).unwrap()... } else { map.insert(...) }`. That is `entry`.
- **Trusting the order of a `HashMap`.** It is never the same.
- **`map[key]` with keys from outside.** It panics. Take `get`.
- **`HashMap<String, String>` for data with fixed fields.** That is a struct.
- **`LinkedList`.** The standard library has one, but you almost never want it: every element lies somewhere else in memory. `Vec` or `VecDeque` is quicker nearly always.

## In production

- **Limits:** a map that is filled by requests grows until the memory is full. Each cache needs an upper limit and a rule for throwing away. The crates `lru`, `moka` and `quick_cache` do this.
- **Many threads:** a `HashMap` alone is not made for it. The compiler prevents it. Solutions in stage 5.
- **Order as inserted:** the crate `indexmap`. Good for configurations that are written back.
- **Memory:** a `HashMap<u64, u64>` needs, depending on how full it is, about 19 to 39 bytes for each entry instead of 16. With a hundred million entries, you should calculate this before.

## The same idea in other languages

| | Rust | [Python](/programming/python/07-dictionaries-and-sets/) | [Go](/programming/go/06-maps/) |
| --- | --- | --- | --- |
| Row | `Vec<T>` | `list` | `[]T` (slice) |
| Map | `HashMap<K, V>` | `dict` | `map[K]V` |
| Order of the map | Random, different each start | As inserted | Random, different for each loop |
| Missing key | `None` | `KeyError`, or `None` with `.get()` | The zero value, and a second value `ok` |
| Sorted map | `BTreeMap` | Not included | Not included |
| Set | `HashSet`, `BTreeSet` | `set` | `map[K]struct{}` |
| Queue | `VecDeque` | `collections.deque` | A slice or a channel |
| Change during the walk | Does not compile | Error at run time | Allowed, with surprising rules |

## Oral questions

1. *How does a hash map find a value without searching?* ([What happens inside](#what-happens-inside))
2. *What does O(n²) mean, and how do you recognise it in code?* ([What does it cost? The O words](#what-does-it-cost-the-o-words))
3. *When do you take a `BTreeMap` instead of a `HashMap`?* ([BTreeMap: with order](#btreemap-with-order))
4. *Why is Rust's hash function slower than others, and why is that good?* ([What happens inside](#what-happens-inside))
5. *Explain the line `*map.entry(k).or_insert(0) += 1`.* ([Counting](#counting-the-most-useful-line-of-this-page))

## Cheat sheet

| Want | Write |
| --- | --- |
| Count | `*m.entry(k).or_insert(0) += 1;` |
| Group | `m.entry(k).or_default().push(x);` |
| Look up | `m.get(k)`, `m.get(k).copied().unwrap_or(0)` |
| Change | `if let Some(v) = m.get_mut(k) { *v += 1 }` |
| Walk | `for (k, v) in &m`, `for (k, v) in &mut m` |
| Throw out | `m.retain(\|_, v\| *v > 0)` |
| Seen already? | `if !seen.insert(x) { ... }` |
| Differences | `a.difference(&b)`, `a.intersection(&b)` |
| Range of keys | `btree.range(10..20)` |
| Sort | `v.sort_by_key(\|x\| Reverse(x.count))` |
| Two rules | `v.sort_by(\|a, b\| b.n.cmp(&a.n).then(a.name.cmp(&b.name)))` |
| Queue | `q.push_back(x)`, `q.pop_front()` |

## Primary sources

- [The Rust Programming Language, chapter 8: common collections](https://doc.rust-lang.org/book/ch08-00-common-collections.html)
- [Standard library: `std::collections`](https://doc.rust-lang.org/std/collections/), with "When should you use which collection?" and the table of costs
- [28C3: Effective Denial of Service attacks against web application platforms](https://media.ccc.de/v/28c3-4680-en-effective_dos_attacks_against_web_application_platforms), the talk of 2011
- [hashbrown](https://github.com/rust-lang/hashbrown), the code of Rust's hash map

```next
win You choose a container by the question you will ask it, and you see a quadratic loop from far away.
hook `HashMap` works with texts, numbers and your own types. `sort` can sort everything. But who wrote a version for each type? Nobody. There is **one** code for all of them, and still, it is as quick as if it had been written only for you.
/programming/rust/17-traits/ | Traits and generics
```
