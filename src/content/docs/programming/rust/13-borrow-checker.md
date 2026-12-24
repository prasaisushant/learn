---
title: Working with the borrow checker
description: A method for borrow errors, the ten most common ones with several solutions each, and designs in which they do not appear at all.
sidebar:
  label: Working with the borrow checker
  order: 13
---

*Tested with Rust 1.100.1 (edition 2024). Time: about 90 minutes with the lab.*

```story
Lena has begun to learn Rust, too. On her screen are seven errors. An hour ago, it was one.
"I did everything it told me. A `clone` here, a `mut` there, a tick, an ampersand. Then I took the ampersand away again." She looks at you. "Does it hate me?"
You sit down next to her. "Press undo until there is only one error left. Now take your hands off the keyboard, and tell me: **who owns the list?**"
Lena thinks for a long time. "Nobody," she says in the end. "Everybody." There it is.
```

```guess
? What do experienced Rust programmers do first with a difficult borrow error?
- They add a `clone`
- They write `unsafe`
+ They take their hands off the keyboard and ask who owns what
! Most borrow errors that do not go away in two minutes are not mistakes in a line. They are an open question of the design. The compiler was only the first one to ask it.
```

## The basics first

### Four steps

```cards
eye | **1. Read** | Only the first error. Find the three places: who borrows, who disturbs, where is the first one still needed?
letter | **2. Say it aloud** | One sentence in words of the subject: "`first` looks into the queue while I add an order."
question | **3. Ask who owns it** | Who creates it, who keeps it, who only looks? For how long?
tool | **4. Choose the repair** | From cheap to expensive: order of the lines, smaller loan, number instead of sign, other parameter, copy, other design.
```

Lena did only a fourth step, five times, without the first three.

### The repairs, from cheap to expensive

```bash
cargo new checker -q
cd checker
```

Take this error:

```rust fails
fn main() {
    let mut queue = vec![String::from("Latte"), String::from("Tea")];
    let last = queue.last();
    queue.push(String::from("Mocha"));
    println!("{last:?}");
}
```

```text
error[E0502]: cannot borrow `queue` as mutable because it is also borrowed as immutable
 --> src/main.rs:4:5
  |
3 |     let last = queue.last();
  |                ----- immutable borrow occurs here
4 |     queue.push(String::from("Mocha"));
  |     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ mutable borrow occurs here
5 |     println!("{last:?}");
  |                ---- immutable borrow later used here

For more information about this error, try `rustc --explain E0502`.
error: could not compile `checker` (bin "checker") due to 1 previous error
```

*In words:* "`last` looks into the queue. I add something. Then I still want to use `last`." Now the ladder:

```rust
fn main() {
    let mut queue = vec![String::from("Latte"), String::from("Tea")];

    // Rung 1: other order. Look, use, then change.
    println!("{:?}", queue.last());
    queue.push(String::from("Mocha"));

    // Rung 2: keep a number, not a sign.
    let position = queue.len() - 1;
    queue.push(String::from("Juice"));
    println!("{}", queue[position]);

    // Rung 3: keep a copy.
    let last = queue.last().cloned();
    queue.push(String::from("Water"));
    println!("{last:?}");
}
```

```text
Some("Tea")
Mocha
Some("Juice")
```

(`.cloned()` turns an `Option<&String>` into an `Option<String>`.) All three are right. Take the lowest rung that means what you want. "The last order **at that time**" is a copy. "The order at place 3" is a number.

:::tip[First visit?]
Read the four steps again and do the [lab](#demo-lab): it is a hospital with ten patients. The list of the ten errors is for looking things up, whenever you meet one of them. Nobody learns it by heart.
:::

## Why this matters

Many people give up Rust in the third or fourth week. They are not stupid, and it is not the syntax. They try to write programs in the way they know from other languages: objects that point to each other in all directions, lists that everybody changes, a "manager" that knows everything. In Python or Java, this works, or seems to work. Rust refuses it.

Those who stay report something remarkable: after some months, the errors become rare. Not because they have learned tricks, but because they **draw their programs differently**. And they keep this habit in other languages. This page is a shortcut to it.

## Objectives

After this page you can:

- go through a borrow error in four steps
- recognise the ten most common patterns
- offer at least two repairs for each, with their price
- split a struct so that conflicts disappear
- design programs in which data flows in one direction
- decide when `clone`, `Rc`, `RefCell` or IDs are right

## Prerequisites

- All pages of stage 2, above all [Borrowing](/programming/rust/09-borrowing/) and [Structs and methods](/programming/rust/11-structs/)

## Mental model

```mermaid
flowchart TB
  M["main: owns the state"] -->|"&mut, for a short time"| A["change something"]
  M -->|"&"| B["calculate something"]
  B -->|"result, own value"| M
  M -->|"&"| C["show something"]
```

Think of a **tree**. At the top stands one owner. It lends parts downwards, for a short time, and gets back results as values of their own. Loans never run sideways and never upwards.

Programs that look like this have practically no borrow errors. Programs in which everybody holds a sign to everybody have nothing else. So the real question is not "how do I satisfy the compiler?" but "**how do I make a tree out of this net?**"

## In depth: the ten most common errors

```boxes
title Error 1 and error 3 as a picture
row a method with &mut self borrows
seg the whole chest | all drawers are locked for the others | red | 4
row self.orders borrows
seg orders | locked | red | 1
seg prices | free | green | 1
seg guests | free | green | 2
row take() leaves
seg the letter | is yours now | green | 2
seg an empty envelope | None, stays in its place | gray | 2
```

### 1. A method borrows everything

You want to change one field and read another. The compiler says no, though they are different fields:

```rust fails
struct Bar {
    queue: Vec<String>,
    done: u32,
}

impl Bar {
    fn first(&self) -> &str {
        &self.queue[0]
    }

    fn finish(&mut self) {
        let order = self.first();
        self.done += 1;
        println!("{order} done, {} in total", self.done);
    }
}

fn main() {
    let mut bar = Bar { queue: vec![String::from("Latte")], done: 0 };
    bar.finish();
}
```

```text
error[E0506]: cannot assign to `self.done` because it is borrowed
  --> src/main.rs:13:9
   |
12 |         let order = self.first();
   |                     ---- `self.done` is borrowed here
13 |         self.done += 1;
   |         ^^^^^^^^^^^^^^ `self.done` is assigned to here but it was already borrowed
14 |         println!("{order} done, {} in total", self.done);
   |                    ----- borrow later used here

For more information about this error, try `rustc --explain E0506`.
error: could not compile `checker` (bin "checker") due to 1 previous error
```

*In words:* `first(&self)` borrows the **whole** bar. From its signature, the compiler cannot see that it looks only at `queue`. Repairs:

```rust
struct Bar {
    queue: Vec<String>,
    done: u32,
}

impl Bar {
    // a) Use the field directly: now the compiler sees that they are different.
    fn finish_a(&mut self) {
        let order = &self.queue[0];
        self.done += 1;
        println!("{order} done, {} in total", self.done);
    }

    // b) A function that gets only what it needs.
    fn finish_b(&mut self) {
        let order = first(&self.queue);
        self.done += 1;
        println!("{order} done, {} in total", self.done);
    }
}

fn first(queue: &[String]) -> &str {
    &queue[0]
}

fn main() {
    let mut bar = Bar { queue: vec![String::from("Latte")], done: 0 };
    bar.finish_a();
    bar.finish_b();
}
```

```text
Latte done, 1 in total
Latte done, 2 in total
```

c) If this happens again and again, the struct is two things in one. Split it: `struct Bar { queue: Queue, counter: Counter }`. Then a method of `queue` borrows only the queue.

### 2. Changing the list during the loop

```rust fails
fn main() {
    let mut orders = vec![1, 2, 3];
    for n in &orders {
        if *n == 2 {
            orders.push(20);
        }
    }
}
```

```text
error[E0502]: cannot borrow `orders` as mutable because it is also borrowed as immutable
 --> src/main.rs:5:13
  |
3 |       for n in &orders {
  |       -        -------
  |       |        |
  |       |        immutable borrow occurs here
  |  _____|        immutable borrow later used here
  | |
4 | |         if *n == 2 {
5 | |             orders.push(20);
  | |             ^^^^^^^^^^^^^^^ mutable borrow occurs here
6 | |         }
7 | |     }
  | |_____- this for loop borrows `orders` immutably, preventing mutation within its body
  |
  = help: consider using an index-based loop instead, or collecting modifications into a separate collection

For more information about this error, try `rustc --explain E0502`.
error: could not compile `checker` (bin "checker") due to 1 previous error
```

Repairs: collect first, change afterwards.

```rust
fn main() {
    let mut orders = vec![1, 2, 3];

    let mut extra = Vec::new();
    for n in &orders {
        if *n == 2 {
            extra.push(n * 10);
        }
    }
    orders.extend(extra);
    println!("{orders:?}");

    orders.retain(|n| n % 2 == 0);
    println!("{orders:?}");
}
```

```text
[1, 2, 3, 20]
[2, 20]
```

If new work appears during the work (a crawler finds new links), take a queue: `while let Some(item) = queue.pop() { ... queue.push(new) ... }`. (`while let` is `if let` as a loop: as long as `pop` gives a `Some`, the block runs. With `None`, it ends.) In each round, `item` belongs to you, and the list is free.

### 3. Taking a field out of a borrowed struct

```rust fails
struct Job {
    name: String,
    result: Option<String>,
}

fn collect(job: &mut Job) -> Option<String> {
    println!("{}", job.name);
    let result = job.result;
    result
}

fn main() {
    let mut job = Job { name: String::from("a"), result: Some(String::from("ok")) };
    println!("{:?}", collect(&mut job));
}
```

```text
error[E0507]: cannot move out of `job.result` which is behind a mutable reference
 --> src/main.rs:8:18
  |
8 |     let result = job.result;
  |                  ^^^^^^^^^^ move occurs because `job.result` has type `Option<String>`, which does not implement the `Copy` trait
  |
help: consider borrowing here
  |
8 |     let result = &job.result;
  |                  +
help: consider cloning the value if the performance cost is acceptable
  |
8 |     let result = job.result.clone();
  |                            ++++++++

For more information about this error, try `rustc --explain E0507`.
error: could not compile `checker` (bin "checker") due to 1 previous error
```

*In words:* "I have only borrowed the job, but I want to take its result home with me." There would be a hole. Leave something in its place:

```rust
struct Job {
    name: String,
    result: Option<String>,
}

fn collect(job: &mut Job) -> Option<String> {
    println!("{}", job.name);
    job.result.take()
}

fn main() {
    let mut job = Job { name: String::from("a"), result: Some(String::from("ok")) };
    println!("{:?} {:?}", collect(&mut job), job.result);
}
```

```text
a
Some("ok") None
```

`Option::take()` gives you the content and leaves `None`. For other types: `std::mem::take(&mut x)` (leaves the empty form) and `std::mem::replace(&mut x, new)`.

### 4. The value is already gone

E0382, "value used after move". You know it from the page about ownership. The ladder: borrow, move the use to an earlier line, `clone`. A frequent special case is `Option`:

```rust
fn main() {
    let name = Some(String::from("Ada"));

    if let Some(n) = &name {
        println!("{}", n.len());
    }
    let length = name.as_ref().map(|n| n.len());
    println!("{length:?} {name:?}");
}
```

```text
3
Some(3) Some("Ada")
```

`if let Some(n) = name` would take the text out of `name`. With `&name`, you only look in. `as_ref()` does the same in a chain: it turns `Option<String>` into `Option<&String>`.

### 5. A view of something temporary

```rust fails
fn main() {
    let word = String::from("  Latte ").trim();
    println!("{word}");
}
```

```text
error[E0716]: temporary value dropped while borrowed
 --> src/main.rs:2:16
  |
2 |     let word = String::from("  Latte ").trim();
  |                ^^^^^^^^^^^^^^^^^^^^^^^^       - temporary value is freed at the end of this statement
  |                |
  |                creates a temporary value which is freed while still in use
3 |     println!("{word}");
  |                ---- borrow later used here
  |
help: consider using a `let` binding to create a longer lived value
  |
2 ~     let binding = String::from("  Latte ");
3 ~     let word = binding.trim();
  |

For more information about this error, try `rustc --explain E0716`.
error: could not compile `checker` (bin "checker") due to 1 previous error
```

*In words:* "I create a text, look into it, and throw the text away at the semicolon." Nobody owns it. Give it an owner with its own `let`: `let text = String::from("  Latte "); let word = text.trim();`. The help says the same.

### 6. Giving back a view of one's own variable

E0515. Give back the value itself, `String` instead of `&str`, `Vec<T>` instead of `&[T]`.

### 7. Two elements for changing

`swap`, `split_at_mut`, `get_disjoint_mut`, or work with positions. For moving something from one place to another, take it out first, then put it in:

```rust
fn main() {
    let mut stock = vec![10, 4, 7];
    let bags = std::mem::take(&mut stock[1]);
    stock[0] += bags;
    println!("{stock:?}");

    if let Ok([a, b]) = stock.get_disjoint_mut([0, 2]) {
        std::mem::swap(a, b);
    }
    println!("{stock:?}");
}
```

```text
[14, 0, 7]
[7, 0, 14]
```

For numbers, `stock[0] += stock[1];` works directly, because the number is copied.

### 8. Look it up, or else insert it

With a map, a dictionary with keys and values (it has its own page), people write: look up; if it is not there, insert it; then change it. This is two or three searches, and often a conflict. There is a form for it:

```rust
use std::collections::HashMap;

fn main() {
    let mut cups: HashMap<String, u32> = HashMap::new();
    for guest in ["Ada", "Ben", "Ada"] {
        *cups.entry(guest.to_string()).or_insert(0) += 1;
    }
    println!("{:?} {:?}", cups.get("Ada"), cups.get("Ben"));
}
```

```text
Some(2) Some(1)
```

`entry` borrows the place for this key once. `or_insert(0)` puts a 0 there if it is empty and gives you a `&mut` to the value.

### 9. A closure holds a loan

```rust fails
fn main() {
    let mut total = 0;
    let mut add = |n: u32| total += n;
    add(3);
    println!("{total}");
    add(4);
}
```

```text
error[E0502]: cannot borrow `total` as immutable because it is also borrowed as mutable
 --> src/main.rs:5:16
  |
3 |     let mut add = |n: u32| total += n;
  |                   -------- ----- first borrow occurs due to use of `total` in closure
  |                   |
  |                   mutable borrow occurs here
4 |     add(3);
5 |     println!("{total}");
  |                ^^^^^ immutable borrow occurs here
6 |     add(4);
  |     --- mutable borrow later used here

For more information about this error, try `rustc --explain E0502`.
error: could not compile `checker` (bin "checker") due to 1 previous error
```

*In words:* the small function `add` holds a `&mut total` as long as it is used. Move the last `add` before the `println!`, or let the function get and give back values instead of holding something.

### 10. Everybody holds everybody

The queen of all borrow errors: a tree in which the children know their parents, a graph, a list with signs in both directions, objects that inform each other. You notice it because each repair creates a new error in another place. There is **no** local solution, because the question "who owns it?" has no answer.

The solution is nearly always the same: **one owner for all, and IDs instead of signs.**

```rust
struct Branch {
    name: String,
    neighbours: Vec<usize>,
}

struct Company {
    branches: Vec<Branch>,
}

impl Company {
    fn new() -> Self {
        Self { branches: Vec::new() }
    }

    fn add(&mut self, name: &str) -> usize {
        self.branches.push(Branch { name: name.to_string(), neighbours: Vec::new() });
        self.branches.len() - 1
    }

    fn connect(&mut self, a: usize, b: usize) {
        self.branches[a].neighbours.push(b);
        self.branches[b].neighbours.push(a);
    }

    fn print(&self) {
        for branch in &self.branches {
            print!("{}:", branch.name);
            for id in &branch.neighbours {
                print!(" {}", self.branches[*id].name);
            }
            println!();
        }
    }
}

fn main() {
    let mut company = Company::new();
    let station = company.add("station");
    let harbour = company.add("harbour");
    let market = company.add("market");
    company.connect(station, harbour);
    company.connect(station, market);
    company.print();
}
```

```text
station: harbour market
harbour: station
market: station
```

```scene
title From the net to one owner with numbers
c crown 50,0 "Company" "owns all branches"
a cafe 0,1.2 "0" "neighbours 1, 2"
b cafe 50,1.2 "1" "neighbours 0"
d cafe 100,1.2 "2" "neighbours 0"
c -- a
c -- b
c -- d
step There is exactly one owner. It holds all branches in one list. | c>a "owns" green ; c>b "" green ; c>d "" green | hi c
step The station does not hold a sign to its neighbours, only their numbers. | | hi a
step Whoever wants to know more asks the owner: "Who is number 2?" | a>c>d "2?" blue | hi c
```

This pattern is called an **arena**. The Rust compiler itself is built this way, and so are most game engines. If branches can also disappear, a number could suddenly mean another branch. For this, the crate `slotmap` gives numbers with a version, so that an old one is recognised.

The alternatives are `Rc<RefCell<T>>` (several owners, rule checked at run time) and `Arc<Mutex<T>>` (the same for threads). They have their pages. Both are legitimate tools. As the **first** reflex, they carry the net from the other language into Rust, together with its problems.

### And when is clone right?

- The value is small, or the code runs rarely: do not think, clone.
- At borders: into a thread, into a message, into a cache.
- To get on. Write `// TODO: clone` next to it. Later, a measurement tells you whether it matters. Usually, it does not.

It is wrong if the copy hides a mistake: you change the copy, and the original stays as it is.

## Worked example

Lena's program. A bar with orders and staff. Each order knows who makes it, and each person knows their orders:

```rust fails
struct Person<'a> {
    name: String,
    orders: Vec<&'a Order<'a>>,
}

struct Order<'a> {
    drink: String,
    maker: &'a Person<'a>,
}

fn main() {
    let mut lena = Person { name: String::from("Lena"), orders: Vec::new() };
    let latte = Order { drink: String::from("Latte"), maker: &lena };
    lena.orders.push(&latte);
    println!("{} {}", latte.drink, latte.maker.name);
}
```

```text
error[E0502]: cannot borrow `lena.orders` as mutable because it is also borrowed as immutable
  --> src/main.rs:14:5
   |
13 |     let latte = Order { drink: String::from("Latte"), maker: &lena };
   |                                                              ----- immutable borrow occurs here
14 |     lena.orders.push(&latte);
   |     ^^^^^^^^^^^^^^^^^^^^^^^^ mutable borrow occurs here
15 |     println!("{} {}", latte.drink, latte.maker.name);
   |                       ----------- immutable borrow later used here

For more information about this error, try `rustc --explain E0502`.
error: could not compile `checker` (bin "checker") due to 1 previous error
```

**Step 1, read:** `latte` holds a sign to `lena`. Then `lena` should be changed. `latte` is still used.

**Step 2, say it aloud:** "The order looks at the person, and the person at the order." A circle.

**Step 3, who owns it?** The bar. Not one of the two. A person who leaves does not take the orders home.

**Step 4, repair.** On which question is the program built? "Who makes this order?" and "Which orders does Lena have?" The second can be **calculated** from the first. So one direction is enough, and the circle disappears:

```rust
struct Order {
    drink: String,
    maker: usize,
}

struct Bar {
    staff: Vec<String>,
    orders: Vec<Order>,
}

impl Bar {
    fn orders_of(&self, person: usize) -> Vec<&str> {
        let mut drinks = Vec::new();
        for order in &self.orders {
            if order.maker == person {
                drinks.push(order.drink.as_str());
            }
        }
        drinks
    }
}

fn main() {
    let mut bar = Bar {
        staff: vec![String::from("Lena"), String::from("Ben")],
        orders: Vec::new(),
    };
    bar.orders.push(Order { drink: String::from("Latte"), maker: 0 });
    bar.orders.push(Order { drink: String::from("Tea"), maker: 1 });
    bar.orders.push(Order { drink: String::from("Mocha"), maker: 0 });

    println!("{}: {:?}", bar.staff[0], bar.orders_of(0));
}
```

```text
Lena: ["Latte", "Mocha"]
```

Look at it for a moment. No `<'a>`, no conflict, and it looks like two tables of a database, with a foreign key. This is no accident. Databases solved the same problem fifty years ago.

And one more advantage: in the old design, both lists could contradict each other. In the new one, there is only **one** truth.

**What you should remember:** store each relation only once. Calculate the other direction.

## Demo lab

1. `./13-borrow-checker/setup.sh`, then `cd ~/rust-labs/13-borrow-checker`.
2. In `src/` lie ten small files, `patient01.rs` to `patient10.rs`. Each has exactly one borrow error. `src/main.rs` calls all of them. At the beginning, nine are switched off with `//`. (`mod patient01;` with a semicolon means: the content of this module is in the file `patient01.rs`.)
3. For each patient, write three lines into the file before you change something:

   ```rust norun
   // Story: ... looks at ..., while ...
   // Owner: ...
   // Repair: ..., because ...
   ```

4. Repair it. Rules: at most two `clone` in the whole hospital, no `unsafe`, no `Rc`.
5. Switch on the next patient (remove `//` in `main.rs` in two places).
6. `cargo run -q | diff - expected.txt && echo "Same!"`
7. Look at your stories again. Which pattern do you find hardest? This is the one to look at again tomorrow.
8. `./13-borrow-checker/teardown.sh`

## Exercises

**Recall**

1. What are the four steps?
2. Why does a method with `&self` block more than a direct access to a field?
3. What does `Option::take()` do?

**Apply**

4. Write a `struct Playlist { songs: Vec<String>, current: usize }` with `fn skip(&mut self) -> &str`, which goes to the next song (after the last, the first) and gives back its title.
5. Write a work queue: begin with the number 3. In each round, take one number out, print it, and if it is larger than 1, add it twice with one less. Use `while let Some(n) = queue.pop()`.
6. A `Vec<Option<String>>` holds seats. Write `fn move_guest(seats: &mut [Option<String>], from: usize, to: usize) -> bool`, which moves a guest if there is one and the target is free.

**Troubleshoot**

7. You repair one error, and two new ones appear in other places. What does this tell you, and what do you do?
8. After a `.clone()`, everything compiles, but changes "disappear". What has happened?
9. `temporary value dropped while borrowed`. What does the repair look like?

**Design**

10. A file system tree: directories contain files and directories, and each knows its parent. Design it without `Rc`.
11. A window should react when the stock changes. In other languages, the stock holds a list of listeners. How do you do it as a tree?
12. When would you choose `Rc<RefCell<T>>` nevertheless?

<details>
<summary>Solutions</summary>

1. Read (three places), say it aloud, ask for the owner, choose the repair.
2. The signature says only "borrows `self`", so the whole struct counts as borrowed. With a direct access, the compiler sees the single field.
3. It takes the content out and leaves `None`.
4. and 5. and 6.

   ```rust
   struct Playlist {
       songs: Vec<String>,
       current: usize,
   }

   impl Playlist {
       fn skip(&mut self) -> &str {
           self.current = (self.current + 1) % self.songs.len();
           &self.songs[self.current]
       }
   }

   fn move_guest(seats: &mut [Option<String>], from: usize, to: usize) -> bool {
       if seats[from].is_none() || seats[to].is_some() {
           return false;
       }
       seats[to] = seats[from].take();
       true
   }

   fn main() {
       let mut list = Playlist {
           songs: vec![String::from("Blue"), String::from("Cup")],
           current: 0,
       };
       print!("{} ", list.skip());
       println!("{}", list.skip());

       let mut queue = vec![3];
       while let Some(n) = queue.pop() {
           print!("{n} ");
           if n > 1 {
               queue.push(n - 1);
               queue.push(n - 1);
           }
       }
       println!();

       let mut seats = vec![Some(String::from("Ada")), None, Some(String::from("Ben"))];
       print!("{} ", move_guest(&mut seats, 0, 1));
       println!("{} {seats:?}", move_guest(&mut seats, 1, 2));
   }
   ```

   ```text
   Cup Blue
   3 2 1 1 2 1 1 
   true false [None, Some("Ada"), Some("Ben")]
   ```

7. The question of the owner is open. Undo until there is one error, draw who holds whom, look for circles.
8. The copy is changed, not the original.
9. Give the temporary value a name with its own `let`, so that it has an owner.
10. One `Vec<Node>` for everything. `Node { name, parent: Option<usize>, children: Vec<usize> }`. The methods belong to the tree, not to the node.
11. The change gives back a description of what has happened (`enum Event`), and the one at the top passes it on to the window. Or a channel (stage 5). Data flows down, results flow up.
12. If there really are several owners whose life cannot be foreseen, for example nodes of a user interface or a shared cache within one thread, and if an arena would be more complicated.

</details>

## Break-fix scenario

Time limit: 20 minutes. `./13-borrow-checker/break.sh`, then `~/rust-labs/13-borrow-checker-broken`.

**The message:** "My game for the waiting guests compiles at last, after two evenings. But the monsters do not lose any life." It is a small game with players and monsters. It has eight `clone`.

<details>
<summary>Solution</summary>

1. `fn fight(game: &mut Game)` does `let mut monster = game.monsters[i].clone();` and then `monster.life -= ...`. The copy bleeds, the original laughs.
2. The original reason for the `clone`: `let monster = &mut game.monsters[i]; monster.life -= game.strength();`. `game.strength()` is a method with `&self` and borrows the whole game (pattern 1).
3. The repair: calculate the number **before**: `let strength = game.strength();`. Then `game.monsters[i].life -= strength;`. No loan overlaps with another.
4. The function `strongest` gives back a copy of the monster, and the caller changes it. It should give the position: `Option<usize>`.
5. In the end, all eight `clone` can go. The program is shorter than before.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What do you do first with several borrow errors at once?
- Repair all of them at the same time
+ Look only at the first one
- Add `clone` everywhere
! The others are often consequences.

? `self.first()` borrows more than `&self.queue[0]`. Why?
+ The signature `&self` stands for the whole struct
- Methods are slower
- `first` is private
! The compiler checks calls only by the signature.

? Which method takes the content out of an `Option` and leaves `None`? Type its name.
~ take
~ take()
~ .take()
! It works through a `&mut`.

? You want to add elements while going through a list. What is a clean way?
- `unsafe`
+ Collect the new ones in a second list, then `extend`
- Two loops at the same time
! Or a work queue with `pop` and `push`.

? What is an arena?
- A list with only one element
+ One owner for all objects, and numbers instead of references between them
- A faster `clone`
! It turns a net into a tree.

? `let w = String::from(" x ").trim();` What is wrong?
- `trim` needs `mut`
+ Nobody owns the `String` after the semicolon
- `String::from` gives a `&str`
! Give it its own `let`.

? After a `clone`, your changes have no effect. Why?
+ You changed the copy
- `clone` makes values unchangeable
- The compiler removed the line
! The most expensive kind of silent mistake with `clone`.

? In a good design, in which direction do loans run?
- Sideways between equal objects
- From the bottom to the top
+ From the owner down, and results come back as values
! Then there are hardly any conflicts.

? Which call borrows the place in a map once, for "insert if missing, then change"? Type the method name.
~ entry
~ entry()
~ .entry()
! `*map.entry(key).or_insert(0) += 1;`

? A person knows their orders, and each order knows its person. What is the best repair?
- `'static` on both
- `unsafe` in one of the two
+ Store only one direction, and calculate the other
! Then there is only one truth, and no circle.
```

## Common mistakes

- **Trying out signs at random:** `&`, `*`, `mut`, `'a`. If you cannot say what a sign means, do not write it.
- **Going on although the design is unclear.** Ten minutes with a pencil save an evening.
- **`Rc<RefCell<...>>` in the first week,** because a forum said so.
- **`unsafe` because of a borrow error.** The rules are valid in `unsafe`, too. The compiler only stops telling you.
- **Large structs with everything in them.** Each `&mut self` then blocks the whole world.

## In production

- **State in services:** one owner (a task, an actor) that holds the state and gets messages. All others send wishes. This pattern from stage 5 is exactly the tree of this page, over threads.
- **Database IDs** are the arena of the business world. Load, change, save. No sign from one object into another.
- **Splitting large structs** along the question "what is changed together?" gives better modules, independent of the compiler.
- **In reviews,** look for `clone` near `mut`. Is the copy changed? Is this what was meant?

## The same idea in other languages

The compiler of Python, Go or Java accepts Lena's first version. There, the garbage collector looks after the circle. But the other problem remains: two lists that must say the same, and one day do not. Therefore, people recommend the same design there: one source of truth, data flows in one direction, IDs between large parts. In web development, whole frameworks were built around this sentence.

## Oral questions

1. *How do you deal with a borrow error?* ([Four steps](#four-steps))
2. *Name three typical patterns, and two repairs for each.* ([The ten most common errors](#in-depth-the-ten-most-common-errors))
3. *When is `clone` a good solution, and when does it hide a mistake?* ([And when is clone right?](#and-when-is-clone-right))
4. *How do you build a graph in Rust?* ([Everybody holds everybody](#10-everybody-holds-everybody))
5. *What has the borrow checker taught you for other languages?* Strong answer: one owner, short access, one truth, data in one direction.

## Cheat sheet

| Pattern | First repair |
| --- | --- |
| `&self` method blocks a field | Field directly, or a function with only this field |
| List changed in the loop | `retain`, collect and `extend`, `while let ... pop()` |
| Take out of `&mut` | `.take()`, `mem::take`, `mem::replace` |
| `Option` used up | `if let Some(x) = &opt`, `opt.as_ref()` |
| Temporary value | Its own `let` |
| View of one's own variable | Give back the value |
| Two elements at once | `swap`, `split_at_mut`, `get_disjoint_mut` |
| Look up or insert | `map.entry(k).or_insert(v)` |
| Closure holds a loan | Last use earlier, or pass values |
| A net of signs | One owner, IDs |

## Primary sources

- [The Rust Programming Language, chapter 4](https://doc.rust-lang.org/book/ch04-00-understanding-ownership.html)
- [Niko Matsakis: interprocedural conflicts](https://smallcultfollowing.com/babysteps/blog/2018/11/01/after-nll-interprocedural-conflicts/), the background of pattern 1
- [Standard library: `HashMap::entry`](https://doc.rust-lang.org/std/collections/struct.HashMap.html#method.entry), [`Option::take`](https://doc.rust-lang.org/std/option/enum.Option.html#method.take)

```next
The hardest stage lies behind you. You ask who owns what before you type, and this makes you better in every language.
Now comes the reward. In stage 3, you build types in which a wrong state cannot even be **written down**. Bruna can be heating or brewing, but never both at once, and never number 4 without a name.
/programming/rust/14-enums/ | Enums and pattern matching
```
