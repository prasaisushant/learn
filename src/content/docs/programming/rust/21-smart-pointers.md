---
title: Smart pointers
description: Box, Rc, RefCell, Weak, Cell, Cow and Drop. Several owners, changes behind a shared reference, and cycles that leak.
sidebar:
  label: Smart pointers
  order: 21
---

*Tested with Rust 1.100.1 (edition 2024). Time: about 75 minutes with the lab.*

```story
Mira founds a company. Now there is a head office, and four branches belong to it. The head office has a list of its branches. And each branch must know who its head office is, to send the bills there.
Lena writes the types, and the compiler says no. Then no again. After the seventh message, she pushes the keyboard away. "Who **owns** whom?" asks Ada. Lena thinks. "Everybody belongs to everybody."
"Exactly that is the problem", says Ada. "Draw me the arrows. And think about which of them really holds something tight, and which is only a telephone number."
```

```guess
? Three parts of a program use the same large value, and nobody knows who will need it longest. Who should clean it up?
- The first one
- Nobody, one just leaves it lying there
+ Whoever is the last to leave: a counter knows how many are still there
! That is the idea of reference counting. The last one turns the light off. In Rust, this type is called `Rc`.
```

## The basics first

### Box: one value in the heap

You already know the first smart pointer. A `Box` is an address, and behind it lies one value in the heap:

```bash
cargo new pointers -q
cd pointers
```

```rust
fn main() {
    let number = Box::new(41);
    println!("{} {}", number, *number + 1);

    let mut order = Box::new(String::from("Latte"));
    order.push_str(" to go");
    println!("{order}");
}
```

```text
41 42
Latte to go
```

It behaves nearly like the value itself. `*` goes through to the inside, and methods work directly. If the `Box` goes, the value in the heap goes, too.

What is it good for? For example, for types that **contain themselves**. A comment has answers, each answer is a comment. How large is that? Without a `Box`, infinitely large:

```rust fails
enum Task {
    Do(&'static str),
    Twice(Task),
}

fn main() {
    let t = Task::Twice(Task::Do("stir"));
    if let Task::Do(x) = t {
        println!("{x}");
    }
}
```

```text
error[E0072]: recursive type `Task` has infinite size
 --> src/main.rs:1:1
  |
1 | enum Task {
  | ^^^^^^^^^
2 |     Do(&'static str),
3 |     Twice(Task),
  |           ---- recursive without indirection
  |
help: insert some indirection (e.g., a `Box`, `Rc`, or `&`) to break the cycle
  |
3 |     Twice(Box<Task>),
  |           ++++    +

For more information about this error, try `rustc --explain E0072`.
error: could not compile `pointers` (bin "pointers") due to 1 previous error
```

The compiler asks for a `Box`: an address always has 8 bytes, no matter how much hangs behind it. In a `Vec<Task>`, no `Box` is needed, because a `Vec` is itself an address.

### Rc: several owners

Two orders use the same recipe. Who is the owner? **Both.** For this, there is `Rc`, *reference counted*:

```rust
use std::rc::Rc;

fn main() {
    let recipe = Rc::new(String::from("7 g beans, 92 degrees"));
    println!("owners: {}", Rc::strong_count(&recipe));

    let for_ada = Rc::clone(&recipe);
    let for_ben = Rc::clone(&recipe);
    println!("owners: {}", Rc::strong_count(&recipe));

    drop(for_ada);
    println!("owners: {}", Rc::strong_count(&recipe));
    println!("{for_ben}");
}
```

```text
owners: 1
owners: 3
owners: 2
7 g beans, 92 degrees
```

- `Rc::clone(&recipe)` does **not** copy the text. It makes a second note with the same address, and counts up by one.
- If an `Rc` disappears, the counter goes down by one. At 0, the value is cleaned up.

```scene
title The last one turns the light off
r file 50,0 "recipe" "7 g beans, 92 degrees"
a person 0,1.5 "recipe" "Rc"
b person 50,1.5 "for_ada" "Rc"
c person 100,1.5 "for_ben" "Rc"
a -- r
b -- r
c -- r
step One owner. The counter next to the value stands at 1. | a>r "1" green | hi a,r
step Two more hold the same recipe. Only the counter changes, not the recipe. | b>r "2" green ; c>r "3" green | hi b,c
step Ada is done: 3 becomes 2. The recipe stays, because others still need it. | b>r "3 - 1 = 2" orange | hi b
step When the last one goes, the counter is at 0, and now it is cleaned up. | | hi r
```

One condition: with an `Rc`, you may only **look** at the value. Many readers, no writer, as always.

:::tip[First visit?]
`Box` and `Rc` are enough to begin with, and "Which one do I take?" as a map. `RefCell` and `Weak` belong together: read them when you do the lab. The rest is for looking up.
:::

## Why this matters

Until iOS 5 in 2011, the programmers of iPhone apps counted the owners by hand: `retain`, `release`. One too many, and the memory ran full. One too few, and the app crashed. Then the compiler took over the counting, and a whole class of crashes disappeared.

But one fault stayed, and it is still there in Swift, in C++ and also in Rust: **two values that hold each other tight**. Each counter stands at 1, nobody ever leaves, and nobody ever cleans up. It is the only common way to lose memory in safe Rust. After this page, you see it coming.

## Objectives

After this page you can:

- say when you need `Box`, `Rc`, `RefCell`, `Weak`, `Cell` or `Cow`
- build types that contain themselves
- share a value between several owners
- change something behind a shared reference, and say what you pay for it
- find cycles and break them with `Weak`
- write your own tidying up with `Drop`

## Prerequisites

- [Stack and heap](/programming/rust/07-stack-and-heap/) and [Ownership and moves](/programming/rust/08-ownership/)
- [Working with the borrow checker](/programming/rust/13-borrow-checker/)
- [Trait objects and conversions](/programming/rust/18-trait-objects/), for `Deref`

## Mental model

```cards
box | Box | A locker with **one** key. Whoever has the key owns the content | blue
person | Rc | A shared flat. The last one who moves out hands over the keys | green
lock | RefCell | A lending library with a list. It checks at run time: read by many, or changed by one | orange
phone | Weak | A telephone number. You can call, but perhaps nobody lives there any more | purple
```

## In depth

### Which one do I take?

```mermaid
flowchart TD
  A{"How many owners?"} -->|one| B{"Is a plain value<br/>enough?"}
  B -->|yes| V["T, no pointer at all"]
  B -->|"no: contains itself,<br/>dyn, very large"| BX["Box"]
  A -->|several| C{"Must it be<br/>changed?"}
  C -->|no| RC["Rc"]
  C -->|yes| RR["Rc + RefCell"]
  RR --> D{"Do two point<br/>at each other?"}
  D -->|yes| W["one direction as Weak"]
```

And before all this, the question from page 13: **does it work with one owner and numbers instead of arrows?** A `Vec` of all branches, and `usize` as the "arrow". It is nearly always simpler and quicker. The types of this page are for the cases in which it does not work.

With threads, take `Arc` instead of `Rc`, and `Mutex` instead of `RefCell`. Same idea, next stage.

### Change behind a shared reference: RefCell

`Rc` allows only looking. What if the shared value must be changed? Then the check "one writer or many readers" has to move, from the compiler to the **run time**:

```rust
use std::cell::RefCell;
use std::rc::Rc;

fn main() {
    let stock = Rc::new(RefCell::new(vec!["beans"]));
    let kitchen = Rc::clone(&stock);
    let office = Rc::clone(&stock);

    kitchen.borrow_mut().push("milk");
    println!("{} {:?}", office.borrow().len(), office.borrow());
    office.borrow_mut().clear();
    println!("{:?}", stock.borrow());
}
```

```text
2 ["beans", "milk"]
[]
```

- `.borrow()` lends for reading, `.borrow_mut()` for changing. Both give a small guard. When it disappears, the loan is over, usually at the end of the line.
- `RefCell` keeps a list of who has borrowed. The rules are the same as always. But if you break them, there is no compiler error, but a **panic**:

```rust panics
use std::cell::RefCell;

fn main() {
    let list = RefCell::new(vec![1, 2, 3]);
    for n in list.borrow().iter() {
        if *n == 2 {
            list.borrow_mut().push(4);
        }
    }
    println!("{}", list.borrow().len());
}
```

```text

thread 'main' (20783) panicked at src/main.rs:7:18:
RefCell already borrowed
note: run with `RUST_BACKTRACE=1` environment variable to display a backtrace
```

This is the mistake you know from the collections: changing while walking. Because of the `RefCell`, the compiler no longer sees it. That is the price. `try_borrow_mut()` gives a `Result` instead of the panic.

This ability is called **interior mutability**: from outside unchangeable (`&`), inside changeable. Use it with care, and keep the guards short.

### Cell: for small things

For `Copy` types, there is something simpler, without guards and without a panic:

```rust
use std::cell::Cell;

struct Sensor {
    reads: Cell<u32>,
}

impl Sensor {
    fn value(&self) -> f64 {
        self.reads.set(self.reads.get() + 1);
        92.0
    }
}

fn main() {
    let sensor = Sensor { reads: Cell::new(0) };
    let sum = sensor.value() + sensor.value();
    println!("{sum} after {} reads", sensor.reads.get());
}
```

```text
184 after 2 reads
```

`value` only has `&self`, because reading a sensor does not change it, from the point of view of the user. The counter is an internal detail. Typical uses: counters, a remembered result, a test double that notes the calls.

### Weak: the telephone number

Now the company of Mira. First, what goes wrong:

```rust
use std::cell::RefCell;
use std::rc::Rc;

struct Office {
    name: &'static str,
    partner: RefCell<Option<Rc<Office>>>,
}

impl Drop for Office {
    fn drop(&mut self) {
        println!("{} closed", self.name);
    }
}

fn main() {
    let a = Rc::new(Office { name: "A", partner: RefCell::new(None) });
    let b = Rc::new(Office { name: "B", partner: RefCell::new(None) });
    let c = Rc::new(Office { name: "C", partner: RefCell::new(None) });

    *a.partner.borrow_mut() = Some(Rc::clone(&b));
    *b.partner.borrow_mut() = Some(Rc::clone(&a));
    println!("{} {} {}", Rc::strong_count(&a), Rc::strong_count(&b), Rc::strong_count(&c));
}
```

```text
2 2 1
C closed
```

Only C is cleaned up. A and B hold each other: at the end of `main`, the counters go from 2 to 1, and there they stay. Nobody has a way to them any more, and still they live. **That is a memory leak**, in safe Rust, without any warning.

The solution is an arrow that does **not count**: `Weak`.

```rust
use std::cell::RefCell;
use std::rc::{Rc, Weak};

struct Office {
    name: String,
    branches: RefCell<Vec<Rc<Branch>>>,
}

struct Branch {
    name: String,
    office: Weak<Office>,
}

impl Office {
    fn open(self: &Rc<Self>, name: &str) -> Rc<Branch> {
        let branch = Rc::new(Branch { name: name.to_string(), office: Rc::downgrade(self) });
        self.branches.borrow_mut().push(Rc::clone(&branch));
        branch
    }
}

impl Branch {
    fn bill_to(&self) -> String {
        match self.office.upgrade() {
            Some(office) => format!("{} pays through {}", self.name, office.name),
            None => format!("{} has to pay itself", self.name),
        }
    }
}

impl Drop for Office {
    fn drop(&mut self) {
        println!("{} closed, {} branches", self.name, self.branches.borrow().len());
    }
}

fn main() {
    let office = Rc::new(Office { name: "Blue Cup".into(), branches: RefCell::default() });
    let station = office.open("station");
    office.open("harbour");

    println!("{}", station.bill_to());
    println!("strong {}, weak {}", Rc::strong_count(&office), Rc::weak_count(&office));
    drop(office);
    println!("{}", station.bill_to());
}
```

```text
station pays through Blue Cup
strong 1, weak 2
Blue Cup closed, 2 branches
station has to pay itself
```

- `Rc::downgrade(&rc)` makes a `Weak`: an address that does not hold anything tight.
- `weak.upgrade()` asks: "are you still there?" It gives an `Option<Rc<T>>`. As long as you hold this `Rc`, the value cannot disappear.
- The rule for trees: **from parent to child `Rc`** (holds tight), **from child to parent `Weak`** (telephone number).

```scene
title Tight arrows down, telephone numbers up
o office 50,0 "Office" "strong 1, weak 2"
a cafe 0,1.6 "station" "Branch"
b cafe 100,1.6 "harbour" "Branch"
o -- a
o -- b
step The office holds its branches tight. As long as it lives, they live. | o>a "Rc" green ; o>b "Rc" green | hi o
step The branches know the office, but do not hold it. | a>o "Weak" purple ; b>o "Weak" purple | hi a,b
step The office closes. Its strong counter is 0, so it is cleaned up. No circle holds it back. | | hi o
step A branch calls the number: `upgrade()` gives `None`. It has to think of something. And exactly this is demanded by the type. | a>o "None" red | hi a
```

### Drop: tidy up at the end

`Drop` is the trait behind all the tidying up. You can use it for your own types:

```rust
struct Valve(&'static str);

impl Valve {
    fn open(name: &'static str) -> Self {
        println!("open  {name}");
        Valve(name)
    }
}

impl Drop for Valve {
    fn drop(&mut self) {
        println!("close {}", self.0);
    }
}

fn brew(ok: bool) -> Result<(), String> {
    let _water = Valve::open("water");
    let _steam = Valve::open("steam");
    if !ok {
        return Err(String::from("no beans"));
    }
    println!("brewing");
    Ok(())
}

fn main() {
    println!("{:?}", brew(true));
    println!("{:?}", brew(false));
    let _ = Valve::open("test");
    println!("end");
}
```

```text
open  water
open  steam
brewing
close steam
close water
Ok(())
open  water
open  steam
close steam
close water
Err("no beans")
open  test
close test
end
```

- The valves close on **every** way out: at the end, with `return`, with `?`, and with a panic. In reverse order of opening.
- This pattern is called **RAII** (*resource acquisition is initialization*): having the value **means** having the resource. Files, locks and network connections in Rust work like this. In Python, you need `with` for it, and in Go `defer`.
- Attention, a trap: `let _ = ...` closes **at once**, `let _name = ...` only at the end of the block. Look at the valve "test".
- You cannot call `x.drop()` yourself, otherwise it would happen twice. `drop(x)` moves the value into an empty function, and that is enough.

### Cow: copy only if necessary

Often a function changes nothing: a text that is already clean. Then a copy would be a waste. `Cow` means *clone on write*:

```rust
use std::borrow::Cow;

fn clean(text: &str) -> Cow<'_, str> {
    if text.contains('\t') {
        Cow::Owned(text.replace('\t', " "))
    } else {
        Cow::Borrowed(text)
    }
}

fn main() {
    for text in ["Latte 420", "Tea\t280"] {
        let result = clean(text);
        let kind = match &result {
            Cow::Borrowed(_) => "borrowed",
            Cow::Owned(_) => "new",
        };
        println!("{result} ({kind})");
    }
    let mut price = clean("Mocha 450");
    price.to_mut().push_str(" cents");
    println!("{price}");
}
```

```text
Latte 420 (borrowed)
Tea 280 (new)
Mocha 450 cents
```

It is an ordinary enum with two variants: borrowed or owned. Thanks to `Deref`, you use it as a `&str`. `to_mut()` makes a copy only if it is still borrowed.

### Rc with slices and texts

`Rc<str>` is a shared, unchangeable text without the detour through a `String`: `let name: Rc<str> = Rc::from("Bruna");`. Cloning costs one addition. It is good for names that appear a hundred thousand times. And with `Rc::make_mut(&mut rc)`, you change a shared value in this way: if you are the only owner, directly; otherwise a copy is made first.

```rust
use std::rc::Rc;

fn main() {
    let mut a = Rc::new(vec![1, 2]);
    Rc::make_mut(&mut a).push(3);
    let b = Rc::clone(&a);
    Rc::make_mut(&mut a).push(4);
    println!("{a:?} {b:?} {}", Rc::ptr_eq(&a, &b));

    let name: Rc<str> = Rc::from("Bruna");
    println!("{} {}", name.len(), size_of_val(&name));
}
```

```text
[1, 2, 3, 4] [1, 2, 3] false
5 16
```

The first `push` works in place. Before the second one, `b` also looks at the list, so `a` gets its own copy. `Rc::ptr_eq` asks whether two point at the **same** place, not only at equal values.

### What does it cost?

| Type | Size of the pointer | In addition in the heap | Costs |
| --- | --- | --- | --- |
| `Box<T>` | 8 bytes | Nothing | One request for memory |
| `Rc<T>` | 8 bytes | 16 bytes, two counters | One request; `clone` is one addition |
| `Weak<T>` | 8 bytes | Uses those of the `Rc` | `upgrade` is a check and an addition |
| `Cell<T>` | Like `T` | Nothing | Nothing |
| `RefCell<T>` | Like `T` and 8 bytes | Nothing | Counting at each loan |

## Worked example

The office wants to undo and redo changes to the menu. Many versions of the menu exist at once, but nearly all drinks are the same in all of them. Copying everything each time would be a waste.

**1. What is shared?** The drinks. They never change; a new price is a **new** drink. So `Rc<Drink>`, without a `RefCell`.

**2. What is a version?** A list of `Rc<Drink>`. Copying it copies addresses only.

**3. Undo** is a stack of old versions, redo a second one.

```rust
use std::rc::Rc;

#[derive(Debug)]
struct Drink {
    name: String,
    cents: u32,
}

type Menu = Vec<Rc<Drink>>;

#[derive(Default)]
struct Editor {
    now: Menu,
    undo: Vec<Menu>,
    redo: Vec<Menu>,
}

impl Editor {
    fn set(&mut self, name: &str, cents: u32) {
        self.undo.push(self.now.clone());
        self.redo.clear();
        let drink = Rc::new(Drink { name: name.to_string(), cents });
        match self.now.iter_mut().find(|d| d.name == name) {
            Some(place) => *place = drink,
            None => self.now.push(drink),
        }
    }

    fn undo(&mut self) -> bool {
        let Some(old) = self.undo.pop() else { return false };
        self.redo.push(std::mem::replace(&mut self.now, old));
        true
    }

    fn redo(&mut self) -> bool {
        let Some(next) = self.redo.pop() else { return false };
        self.undo.push(std::mem::replace(&mut self.now, next));
        true
    }

    fn show(&self) -> String {
        let items: Vec<String> = self.now.iter().map(|d| format!("{} {}", d.name, d.cents)).collect();
        items.join(", ")
    }
}

fn main() {
    let mut editor = Editor::default();
    editor.set("Latte", 420);
    editor.set("Tea", 280);
    editor.set("Latte", 450);
    println!("{}", editor.show());
    editor.undo();
    println!("{}", editor.show());
    println!("owners of Tea: {}", Rc::strong_count(&editor.now[1]));
    editor.redo();
    println!("{}", editor.show());
    println!("{} {} {} {}", editor.undo(), editor.undo(), editor.undo(), editor.undo());
}
```

```text
Latte 450, Tea 280
Latte 420, Tea 280
owners of Tea: 2
Latte 450, Tea 280
true true true false
```

**4. "Tea" exists once,** although it appears in two versions: the present one and the one waiting for `redo`. An old drink that no version needs any more disappears by itself.

**5. No `RefCell`, no cycle.** Because nothing is changed, only replaced. Such structures are called **persistent**. Git stores its versions in the same way.

**What you should remember:** share what does not change. If you need `Rc<RefCell<...>>`, ask first whether a new value would do instead of a changed one.

## Demo lab

1. `./21-smart-pointers/setup.sh`, then `cd ~/rust-labs/21-smart-pointers`.
2. You build a tree of directories: each has a name, a size of its own, children, and knows its parent.
3. `TASK.md` lists the methods. `total` walks down, `path` walks up.
4. Decide for each arrow: `Rc` or `Weak`? Write the reason next to it as a comment.
5. The program prints a line in `Drop`. At the end, **all** directories must have been cleaned up. If lines are missing, you have a cycle.
6. For testing, make the arrow to the parent an `Rc`, and count the lines again.
7. `cargo run -q | diff - expected.txt && echo "Same!"`
8. `./21-smart-pointers/teardown.sh`

## Exercises

**Recall**

1. What does `Rc::clone` copy?
2. What happens with a second `borrow_mut()` while the first one is still active?
3. What does `Weak::upgrade` give, and why?

**Apply**

4. Write an enum `Expr` for calculations: a number, `Add` and `Mul` of two `Expr`. Write a function `eval`. Calculate `(2 + 3) * 4`.
5. Write a struct `Timer` that prints its name when it is dropped, and shows with it that values disappear in reverse order.
6. Write `fn shout(text: &str) -> Cow<'_, str>` that makes a new text only if there is a small letter in it.

**Troubleshoot**

7. `error[E0072]: recursive type Node has infinite size`. What do you do?
8. A panic with `RefCell already borrowed`, in a function that is called by another one, which holds a `borrow()`. What are the ways out?
9. A service leaks memory slowly. It has a tree with arrows in both directions, all `Rc`. How do you confirm the suspicion?

**Design**

10. A game has 5,000 figures that know each other. `Rc<RefCell<Figure>>` or a `Vec` with numbers? Why?
11. Should a configuration that is read at the start and used in ten places be cloned, put into an `Rc`, or handed on as `&Config`?
12. When is `Cell` better than `&mut self`?

<details>
<summary>Solutions</summary>

1. Only the address, and it adds 1 to the counter.
2. A panic. With `try_borrow_mut` an `Err`.
3. `Option<Rc<T>>`, because the value may already be gone.
4. and 5. and 6.

   ```rust
   use std::borrow::Cow;

   enum Expr {
       Num(i64),
       Add(Box<Expr>, Box<Expr>),
       Mul(Box<Expr>, Box<Expr>),
   }

   fn eval(e: &Expr) -> i64 {
       match e {
           Expr::Num(n) => *n,
           Expr::Add(a, b) => eval(a) + eval(b),
           Expr::Mul(a, b) => eval(a) * eval(b),
       }
   }

   struct Timer(&'static str);

   impl Drop for Timer {
       fn drop(&mut self) {
           println!("{} is over", self.0);
       }
   }

   fn shout(text: &str) -> Cow<'_, str> {
       if text.chars().any(|c| c.is_lowercase()) {
           Cow::Owned(text.to_uppercase())
       } else {
           Cow::Borrowed(text)
       }
   }

   fn main() {
       let sum = Expr::Add(Box::new(Expr::Num(2)), Box::new(Expr::Num(3)));
       println!("{}", eval(&Expr::Mul(Box::new(sum), Box::new(Expr::Num(4)))));
       let _first = Timer("first");
       let _second = Timer("second");
       println!("{} {}", shout("ok"), shout("OK"));
   }
   ```

   ```text
   20
   OK OK
   second is over
   first is over
   ```

7. Put the part that contains itself into a `Box` (or `Vec`).
8. End the `borrow()` before the call: copy out what is needed, or a block of its own. Hand the borrowed value on instead of borrowing again.
9. Implement `Drop` with a line of output, or print `Rc::strong_count`. If the counter does not go to 0 after the removal, there is a cycle.
10. A `Vec` with numbers. The figures lie next to each other in memory, there are no counters, no panics at run time, and saving and loading is simple.
11. `&Config`, if the lifetimes allow it. `Rc` (with threads `Arc`), if the parts live independently of each other. Cloning works, too, if it is small.
12. If a change is an internal detail that the caller should not notice, for example a counter, and `&mut self` would needlessly exclude all others.

</details>

## Break-fix scenario

Time limit: 20 minutes. `./21-smart-pointers/break.sh`, then `~/rust-labs/21-smart-pointers-broken`.

**The message:** "The display of the kitchen: after each guest, a line 'table is free' should appear. It never does. And when a waiter changes an order while the kitchen is reading the list, everything crashes."

<details>
<summary>Solution</summary>

1. `Table` has `Vec<Rc<Order>>`, and `Order` has `Rc<Table>`: a circle. The counter of the table never reaches 0, so `Drop` never runs. The back arrow becomes `Weak<Table>`, built with `Rc::downgrade`.
2. In `cook`, a loop walks over `table.orders.borrow().iter()`, and in it stands a call that uses `borrow_mut()`. The guard of the loop lives until its end. Repair: first collect what must be changed (`let new: Vec<_> = ...collect();`), then change.
3. Check: after each guest comes "table is free", and the program ends without a panic.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which type puts one value into the heap, with one owner? Type its name.
= Box
! `Box::new(x)`.

? What does `Rc::clone(&x)` do?
- Copies the whole content
+ Counts one owner more and copies the address
- Moves `x`
! The content exists only once.

? When is the value behind an `Rc` cleaned up?
- When the first owner goes
+ When the last owner goes
- At the end of the program
! When the counter reaches 0.

? You need several owners and also changes, without threads. Which combination?
- `Box<Rc<T>>`
+ `Rc<RefCell<T>>`
- `Weak<T>`
! `Rc` shares, `RefCell` allows the change.

? When does a `RefCell` check the rules of borrowing?
- When compiling
+ At run time
- Never
! If you break them, it panics.

? Two values hold each other with `Rc`. What happens at the end?
- The compiler reports an error
+ Neither is cleaned up, the memory stays occupied
- Both are cleaned up
! A cycle. One of the arrows must be `Weak`.

? Which method turns a `Weak` into an `Option<Rc<T>>`? Type its name.
~ upgrade
~ upgrade()
! It gives `None` if the value is gone.

? Which trait runs your code when a value disappears? Type its name.
= Drop
! It runs on every way out, also with `?` and a panic.

? What is the difference between `let _ = open();` and `let _guard = open();`?
- None
+ With `_`, the value is dropped at once, with `_guard` at the end of the block
- `_guard` is never dropped
! For locks and valves, this is a dangerous difference.

? What does `Cow` save?
+ Copies that are not necessary
- Type annotations
- Threads
! It is borrowed until somebody changes it.
```

## Common mistakes

- **`Rc<RefCell<T>>` for everything,** to have peace from the borrow checker. You only exchange compiler errors for panics. Think about the owners first.
- **Forgotten `Weak`** for the way back.
- **Long loans:** `let list = x.borrow_mut();` at the beginning of a long function. Keep them in small blocks.
- **`Box` around things that are already in the heap:** `Box<Vec<T>>`, `Box<String>`. Clippy: `box_collection`.
- **`Box` for small structs "for speed".** The stack is quicker.
- **`let _ = lock();`** instead of `let _guard = lock();`.

## In production

- **`Arc`** is the `Rc` for threads, and you will see it in every service. The difference: the counter is changed with an atomic instruction. `Rc` cannot be sent to other threads, the compiler takes care of that.
- **Finding leaks:** `valgrind --leak-check=full` or `heaptrack` show what was never given back. Stage 7 uses them.
- **Arenas:** crates such as `typed-arena`, `slotmap` and `bumpalo` hold many small values together. Compilers and games use them for trees and graphs.
- **Deep trees:** the automatic `drop` of a chain with a million `Box`es runs recursively and can overflow the stack. Then write a loop in your own `Drop`.

## The same idea in other languages

| | Rust | Python | Go |
| --- | --- | --- | --- |
| Shared values | `Rc`, on purpose | Every object, always counted | Every pointer, with a garbage collector |
| Cycles | Leak, use `Weak` | A second collector finds them | The collector finds them |
| When is it cleaned up? | At once, at a known place | Usually at once, not guaranteed | Some time later |
| Tidying up | `Drop`, automatically | `with`, `__exit__` | `defer`, by hand |
| Change while reading | Panic (`RefCell`) or compiler error | Allowed, sometimes `RuntimeError` | Allowed |
| Telephone number | `Weak` | `weakref` | `weak.Pointer` (from Go 1.24) |

C++ has the same three as Rust: `unique_ptr` (`Box`), `shared_ptr` (`Arc`), `weak_ptr` (`Weak`).

## Oral questions

1. *When do you need a `Box`? Name three cases.* ([Which one do I take?](#which-one-do-i-take))
2. *How does an `Rc` know when to clean up?* ([Rc: several owners](#rc-several-owners))
3. *What is interior mutability, and what does it cost?* ([RefCell](#change-behind-a-shared-reference-refcell))
4. *How does a memory leak happen in safe Rust, and how do you prevent it?* ([Weak](#weak-the-telephone-number))
5. *What is RAII? Give an example.* ([Drop](#drop-tidy-up-at-the-end))

## Cheat sheet

| Want | Write |
| --- | --- |
| Value in the heap | `Box::new(x)` |
| Type that contains itself | `enum Tree { Leaf, Node(Box<Tree>, Box<Tree>) }` |
| Share | `let b = Rc::clone(&a);` |
| Number of owners | `Rc::strong_count(&a)` |
| Share and change | `Rc::new(RefCell::new(x))`, `a.borrow()`, `a.borrow_mut()` |
| Small counter behind `&self` | `Cell<u32>`, `.get()`, `.set(n)` |
| Do not hold | `Rc::downgrade(&a)`, `w.upgrade()` |
| Tidy up | `impl Drop for T { fn drop(&mut self) { ... } }` |
| Tidy up now | `drop(x)` |
| Borrowed or new | `Cow<'_, str>` |
| Shared text | `Rc<str>`, `Rc::from("...")` |

## Primary sources

- [The Rust Programming Language, chapter 15: smart pointers](https://doc.rust-lang.org/book/ch15-00-smart-pointers.html)
- [Standard library: `std::rc`](https://doc.rust-lang.org/std/rc/), [`std::cell`](https://doc.rust-lang.org/std/cell/), and [`Cow`](https://doc.rust-lang.org/std/borrow/enum.Cow.html)
- [Learning Rust With Entirely Too Many Linked Lists](https://rust-unofficial.github.io/too-many-lists/), an entertaining book about exactly these types

```next
win You can answer the question "who owns it?" for every shape: one, several, or nobody holds tight.
hook Now all the parts lie on the table: enums, errors, collections, traits, closures, iterators. Time to build a tool that you will really use. It searches a whole directory for a word, and in the end you race against the real `grep`.
/programming/rust/22-project-grep/ | Project: a small grep
```
