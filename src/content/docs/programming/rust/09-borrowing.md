---
title: Borrowing
description: References with & and &mut, many readers or one writer, why the compiler refuses certain combinations, and how to solve the typical conflicts.
sidebar:
  label: Borrowing
  order: 9
---

*Tested with Rust 1.100.1 (edition 2024). Time: about 90 minutes with the lab.*

```story
On the wall behind the counter hangs the price list. Everybody may read it: Lena, the guests, the student who helps on Saturdays. All at the same time, no problem.
One day, Mira takes a cloth and a pen to change the prices. In the middle of it, a guest reads: "Latte 4". The 20 behind it is not written yet. He insists on his four euros.
Since then, there is a sign: **"Many may read. Or one may write. Never both."** While Mira writes, the list is turned to the wall. This sign is the second great rule of Rust. It has only this one sentence.
```

```guess
? In a program, one part goes through a list and reads each element. At the same time, another part adds something at the end. What can happen in C++?
- Nothing, it only adds something behind
+ The reader suddenly reads foreign memory
- The reader gets the new element twice
! Do you remember? A list that is full moves to another place. The reader still has the old address. In Rust, this program is not built. You will see the message on this page.
```

## The basics first

### Lend instead of give away

On the last page, giving a value to a function took it away from you. This is not practical if somebody only wants to look:

```bash
cargo new borrowing -q
cd borrowing
```

```rust
fn main() {
    let name = String::from("Ada");
    let n = count_letters(&name);
    println!("{name} has {n} letters");
}

fn count_letters(text: &String) -> usize {
    text.chars().count()
}
```

```text
Ada has 3 letters
```

Two new signs, and both are an `&`:

- In the call, `&name` means: "a **reference** to `name`". I show you where it is. I keep the key.
- In the parameter, `&String` means: "I expect a reference to a `String`".

Creating a reference is called **borrowing**. As in real life: what you have borrowed, you give back, and it still belongs to the other one. At the end of `count_letters`, nothing is freed, because `text` is not the owner.

```scene
title A reference is a sign to the owner, not a second owner
t eye 0,0.7 "text" "only an address"
n letter 48,0.7 "name" "ptr, len 3, cap 3"
h box 100,0.7 "Heap" "Ada"
n -- h
step `name` is the owner. Its note points to the letters. | n>h "owns" green | hi n
step `&name` makes a small sign: "look over there". 8 bytes, nothing more. | t>n "borrows" blue | hi t
step The function follows the sign and reads. | t>n>h "reads" blue | hi h
step The function is finished. The sign is thrown away. The owner still has everything. | n>h "owns" green | hi n
```

### Lend for changing

With `&`, you may only look. If the other one should change something, you need `&mut`:

```rust
fn main() {
    let mut order = String::from("Latte");
    add_sugar(&mut order);
    println!("{order}");
}

fn add_sugar(text: &mut String) {
    text.push_str(" with sugar");
}
```

```text
Latte with sugar
```

(`push_str` adds a text at the end.) The word `mut` stands in **three** places, and each has its sense:

1. `let mut order`: the owner allows changes at all.
2. `&mut order`: here, in the call, I allow **you** to change it. Whoever reads the call sees it at once.
3. `text: &mut String`: the function says that it wants to change something.

### The sign on the wall

> At any time, you may have **either** any number of `&` references **or** exactly one `&mut` reference to a value.

Many readers: fine.

```rust
fn main() {
    let price = String::from("Latte 4.20");
    let lena = &price;
    let guest = &price;
    println!("{lena} / {guest} / {price}");
}
```

```text
Latte 4.20 / Latte 4.20 / Latte 4.20
```

A reader and a writer: not possible.

```rust fails
fn main() {
    let mut price = String::from("Latte 4.20");
    let guest = &price;
    price.push_str(" (new)");
    println!("{guest}");
}
```

```text
error[E0502]: cannot borrow `price` as mutable because it is also borrowed as immutable
 --> src/main.rs:4:5
  |
3 |     let guest = &price;
  |                 ------ immutable borrow occurs here
4 |     price.push_str(" (new)");
  |     ^^^^^^^^^^^^^^^^^^^^^^^^ mutable borrow occurs here
5 |     println!("{guest}");
  |                ----- immutable borrow later used here

For more information about this error, try `rustc --explain E0502`.
error: could not compile `borrowing` (bin "borrowing") due to 1 previous error
```

Read the three marked places as a small story:

1. **`immutable borrow occurs here`**: the guest begins to read.
2. **`mutable borrow occurs here`**: somebody wants to write.
3. **`immutable borrow later used here`**: and the guest is not finished yet!

The third line is the key. **The conflict needs all three.** If the guest is not reading any more, there is no problem:

```rust
fn main() {
    let mut price = String::from("Latte 4.20");
    let guest = &price;
    println!("{guest}");
    price.push_str(" (new)");
    println!("{price}");
}
```

```text
Latte 4.20
Latte 4.20 (new)
```

A reference does not live until the end of the block, but only until its **last use**. So very often, the solution is simply to change the order of two lines.

:::tip[First visit?]
`&` to look, `&mut` to change, many readers or one writer. Do the lab with this. The typical conflicts [further down](#typical-conflicts-and-their-solutions) are your reference for later: come back when you meet one of them.
:::

## Why this matters

Many faults that are hard to find have the same form: **two parts of a program look at the same thing, and one of them changes it.**

- A list grows while somebody goes through it. (*iterator invalidation*)
- Two threads change the same counter at the same moment. (*data race*)
- A function changes an object that somebody else regarded as fixed.

These faults are so nasty because each part alone is correct. Only together do they fail, and often only one time in a thousand. For a **data race**, you need three things: two at the same time, the same place, and at least one is writing. The rule on the wall takes away exactly this combination. Therefore, one single rule solves two problems that look completely different: the moving list and the threads.

The makers of the browser Chrome have looked at 912 of their serious security bugs since 2015. About 70 percent were memory faults, and half of these were "use after free", very often in this form: somebody holds a pointer to a thing while somebody else frees or moves it.

## Objectives

After this page you can:

- pass values with `&` and `&mut`, and choose the right one
- state the rule of borrowing and explain why it exists
- read `E0502`, `E0499`, `E0505`, `E0506` and `E0597` as a story with three places
- say how long a reference lives
- solve the five typical conflicts
- explain what `*` does, and when Rust does it for you

## Prerequisites

- [Ownership and moves](/programming/rust/08-ownership/)

## Mental model

```mermaid
flowchart TB
  O["Owner"] -->|"&"| R1["reader"]
  O -->|"&"| R2["reader"]
  O -->|"&"| R3["reader"]
  P["Owner"] ==>|"&mut"| W["one writer<br/>the owner itself has to wait, too"]
```

Think of a document in a shared folder:

- `&T`: **shared** reference. Everybody has it open to read. As long as somebody is reading, nobody may change it.
- `&mut T`: **exclusive** reference. One person has it locked. Not even the owner may look in the meantime.

In fact, "shared" and "exclusive" are the better names. The important question is not "may I change?" but **"am I alone?"** Who is alone may change without surprising anybody.

## In depth

### Follow the reference: `*`

A reference is an address. The sign `*` goes to the value:

```rust
fn main() {
    let mut cups = 26;
    let r = &mut cups;
    *r += 1;
    println!("{r}");

    let limit = 30;
    let l = &limit;
    println!("{} {}", *l == 30, l == &30);
}
```

```text
27
true true
```

- `*r += 1`: the value **to which** `r` points becomes one larger.
- `*l == 30` compares two numbers. `l == &30` compares two references, and Rust then compares the values behind them. `l == 30` is an error: a sign is not a number.

Two small errors belong here, because everybody meets them. If you want to lend for changing, but the variable itself is not `mut`:

```rust fails
fn main() {
    let cups = 26;
    let r = &mut cups;
    *r += 1;
    println!("{cups}");
}
```

```text
error[E0596]: cannot borrow `cups` as mutable, as it is not declared as mutable
 --> src/main.rs:3:13
  |
3 |     let r = &mut cups;
  |             ^^^^^^^^^ cannot borrow as mutable
  |
help: consider changing this to be mutable
  |
2 |     let mut cups = 26;
  |         +++

For more information about this error, try `rustc --explain E0596`.
error: could not compile `borrowing` (bin "borrowing") due to 1 previous error
```

And if you change the variable itself while somebody is still looking at it:

```rust fails
fn main() {
    let mut cups = 26;
    let r = &cups;
    cups = 30;
    println!("{r} {cups}");
}
```

```text
error[E0506]: cannot assign to `cups` because it is borrowed
 --> src/main.rs:4:5
  |
3 |     let r = &cups;
  |             ----- `cups` is borrowed here
4 |     cups = 30;
  |     ^^^^^^^^^ `cups` is assigned to here but it was already borrowed
5 |     println!("{r} {cups}");
  |                - borrow later used here

For more information about this error, try `rustc --explain E0506`.
error: could not compile `borrowing` (bin "borrowing") due to 1 previous error
```

At a **dot**, Rust follows by itself: `text.len()` instead of `(*text).len()`. Also in `println!`. That is why you rarely see the `*`. You need it when you assign (`*l = 5`) or compare with a plain number (`*l == 30`). For `+`, `-`, `*` and `/`, the library also has versions for references: `l + 1` works without a star. So don't learn a list. If the types don't fit, the compiler says so, and mostly proposes the `*` itself.

### Two writers

```rust fails
fn main() {
    let mut order = String::from("Latte");
    let lena = &mut order;
    let ben = &mut order;
    lena.push_str(" with sugar");
    ben.push_str(" without sugar");
}
```

```text
error[E0499]: cannot borrow `order` as mutable more than once at a time
 --> src/main.rs:4:15
  |
3 |     let lena = &mut order;
  |                ---------- first mutable borrow occurs here
4 |     let ben = &mut order;
  |               ^^^^^^^^^^ second mutable borrow occurs here
5 |     lena.push_str(" with sugar");
  |     ---- first borrow later used here

For more information about this error, try `rustc --explain E0499`.
error: could not compile `borrowing` (bin "borrowing") due to 1 previous error
```

Again three places: first loan, second loan, later use of the first. Two writers at the same time are as bad as a reader and a writer.

But one **after** the other is allowed:

```rust
fn main() {
    let mut order = String::from("Latte");
    let lena = &mut order;
    lena.push_str(" with sugar");
    let ben = &mut order;
    ben.push_str(", to go");
    println!("{order}");
}
```

```text
Latte with sugar, to go
```

### The list that moves

Now the example from the riddle, the most important of all:

```rust fails
fn main() {
    let mut queue = vec![String::from("Latte"), String::from("Tea")];
    let first = &queue[0];
    queue.push(String::from("Mocha"));
    println!("{first}");
}
```

```text
error[E0502]: cannot borrow `queue` as mutable because it is also borrowed as immutable
 --> src/main.rs:4:5
  |
3 |     let first = &queue[0];
  |                  ----- immutable borrow occurs here
4 |     queue.push(String::from("Mocha"));
  |     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ mutable borrow occurs here
5 |     println!("{first}");
  |                ----- immutable borrow later used here

For more information about this error, try `rustc --explain E0502`.
error: could not compile `borrowing` (bin "borrowing") due to 1 previous error
```

A beginner says: "But I only add something **behind** it! The first one is not touched." You know better, since the page about the heap: `push` may move the whole row to another place. Then `first` would point to a place that no longer belongs to us.

The compiler does not know whether the list will really move today. It knows that `push` needs `&mut`, and that `first` is still in use. That is enough.

### No sign to a house that is gone

```rust fails
fn main() {
    let longest;
    {
        let name = String::from("Maximiliane");
        longest = &name;
    }
    println!("{longest}");
}
```

```text
error[E0597]: `name` does not live long enough
 --> src/main.rs:5:19
  |
4 |         let name = String::from("Maximiliane");
  |             ---- binding `name` declared here
5 |         longest = &name;
  |                   ^^^^^ borrowed value does not live long enough
6 |     }
  |     - `name` dropped here while still borrowed
7 |     println!("{longest}");
  |                ------- borrow later used here

For more information about this error, try `rustc --explain E0597`.
error: could not compile `borrowing` (bin "borrowing") due to 1 previous error
```

`name` is freed at the inner bracket, but `longest` still points there. Such a sign to nowhere is called a **dangling reference**. The rule: **a reference never lives longer than its owner.**

The same happens if a function wants to give back a reference to something of its own:

```rust fails
fn make_label(name: &str) -> &String {
    let text = format!("*** {name} ***");
    &text
}

fn main() {
    println!("{}", make_label("Ada"));
}
```

```text
error[E0515]: cannot return reference to local variable `text`
 --> src/main.rs:3:5
  |
3 |     &text
  |     ^^^^^ returns a reference to data owned by the current function

For more information about this error, try `rustc --explain E0515`.
error: could not compile `borrowing` (bin "borrowing") due to 1 previous error
```

`text` belongs to the function and dies with it. So give away the thing itself, not a sign to it: `-> String` and `text`. If you see `returns a reference to data owned by the current function`, this is nearly always the solution.

### Giving away what is borrowed

As long as somebody is reading, the owner may not give the value away either:

```rust fails
fn main() {
    let name = String::from("Ada");
    let look = &name;
    drop(name);
    println!("{look}");
}
```

```text
error[E0505]: cannot move out of `name` because it is borrowed
 --> src/main.rs:4:10
  |
2 |     let name = String::from("Ada");
  |         ---- binding `name` declared here
3 |     let look = &name;
  |                ----- borrow of `name` occurs here
4 |     drop(name);
  |          ^^^^ move out of `name` occurs here
5 |     println!("{look}");
  |                ---- borrow later used here
  |
help: consider cloning the value if the performance cost is acceptable
  |
3 |     let look = &name.clone();
  |                     ++++++++

For more information about this error, try `rustc --explain E0505`.
error: could not compile `borrowing` (bin "borrowing") due to 1 previous error
```

And the other direction: who has only borrowed cannot give away. You cannot sell a borrowed book:

```rust fails
fn main() {
    let name = String::from("Ada");
    keep(&name);
}

fn keep(text: &String) {
    let mine: String = *text;
    println!("{mine}");
}
```

```text
error[E0507]: cannot move out of `*text` which is behind a shared reference
 --> src/main.rs:7:24
  |
7 |     let mine: String = *text;
  |                        ^^^^^ move occurs because `*text` has type `String`, which does not implement the `Copy` trait
  |
help: consider removing the dereference here
  |
7 -     let mine: String = *text;
7 +     let mine: String = text;
  |
help: consider cloning the value if the performance cost is acceptable
  |
7 -     let mine: String = *text;
7 +     let mine: String = text.clone();
  |

For more information about this error, try `rustc --explain E0507`.
error: could not compile `borrowing` (bin "borrowing") due to 1 previous error
```

If you need your own one, make a copy: `text.clone()`.

### Typical conflicts and their solutions

**1. Look into the list, then change the list.** Take out what you need before:

```rust
fn main() {
    let mut queue = vec![String::from("Latte"), String::from("Tea")];

    let first = queue[0].clone();
    queue.push(format!("{first} again"));

    let length = queue.len();
    queue.push(format!("order number {}", length + 1));

    println!("{queue:?}");
}
```

```text
["Latte", "Tea", "Latte again", "order number 4"]
```

A number such as `length` is a copy. It does not hold a loan on the list any more.

**2. Change elements while going through.** Borrow the list for changing, and you get each element for changing:

```rust
fn main() {
    let mut prices = vec![220, 350, 420];
    for price in &mut prices {
        *price += 10;
    }
    println!("{prices:?}");
}
```

```text
[230, 360, 430]
```

**3. Remove elements while going through.** You cannot shorten the list under the feet of the loop. There is a method that does both:

```rust
fn main() {
    let mut orders = vec![2, 0, 5, 0, 3];
    orders.retain(|cups| *cups > 0);
    println!("{orders:?}");
}
```

```text
[2, 5, 3]
```

`retain` keeps all elements for which the answer is yes. `|cups| *cups > 0` is a small function without a name, a **closure**. Between the lines stands the parameter. Closures have their own page.

**4. Two elements of the same list at once.** The compiler does not look at the numbers. For it, `list[0]` and `list[1]` are both "the list":

```rust
fn main() {
    let mut stock = vec![10, 0, 5];

    stock.swap(0, 1);
    println!("{stock:?}");

    let (left, right) = stock.split_at_mut(1);
    left[0] += right[1];
    right[1] = 0;
    println!("{stock:?}");
}
```

```text
[0, 10, 5]
[5, 10, 0]
```

`split_at_mut(1)` cuts the list into two parts that do not overlap. Now each part has its own writer, and everybody can see that they do not get in each other's way. There is also `get_disjoint_mut([0, 2])` for single positions.

**5. Loan too long.** End it earlier: use the value for the last time before the change, or put it into an inner block, or into a function of its own.

And what if none of this fits? Then the design perhaps wants several owners. For this, there are `Rc` and `RefCell` (the page about smart pointers) and `Arc` and `Mutex` (threads). Do not take them as the first choice. Most conflicts of beginners belong to the five above.

### `&mut` is passed on, not copied

A `&T` is `Copy`: signs can be multiplied at will. A `&mut T` is not, because then there would be two writers. Still, this works:

```rust
fn main() {
    let mut order = String::from("Latte");
    let r = &mut order;
    add(r, " with sugar");
    add(r, ", to go");
    println!("{order}");
}

fn add(text: &mut String, more: &str) {
    text.push_str(more);
}
```

```text
Latte with sugar, to go
```

Should `r` not be gone after the first call, as with a move? Rust lends it on for the time of the call (**reborrow**), as if you had written `&mut *r`. While `add` runs, `r` sleeps. Afterwards, it is awake again.

### Which parameter type should I take?

```mermaid
flowchart TD
  Q1{"Does the function keep the value<br/>or use it up?"} -->|yes| T["T"]
  Q1 -->|no| Q2{"Does it change it<br/>for the caller?"}
  Q2 -->|yes| M["&mut T"]
  Q2 -->|no| Q3{"Small and Copy?"}
  Q3 -->|yes| T2["T, for example u32"]
  Q3 -->|no| R["&T"]
```

For texts, take `&str` rather than `&String`, and for lists `&[T]` rather than `&Vec<T>`. The next page explains why.

### Does it cost anything?

A reference is an address, 8 bytes. All rules are checked while building. While the program runs, nothing of them is left. On the contrary: because the compiler **knows** that nobody else changes a value behind a `&mut`, it may optimise more than a C compiler dares to.

## Worked example

Mira wants a function that finds the drink with the highest sales in the list and marks it with a star.

**1. The first idea:**

```rust fails
fn main() {
    let mut names = vec![String::from("Espresso"), String::from("Latte"), String::from("Tea")];
    let sales = vec![212, 340, 96];
    let best = find_best(&names, &sales);
    mark(&mut names, best);
    println!("{names:?}");
}

fn find_best<'a>(names: &'a Vec<String>, sales: &Vec<u32>) -> &'a String {
    let mut best = 0;
    for i in 0..sales.len() {
        if sales[i] > sales[best] {
            best = i;
        }
    }
    &names[best]
}

fn mark(names: &mut Vec<String>, best: &String) {
    for name in names {
        if name == best {
            name.push('*');
        }
    }
}
```

```text
error[E0502]: cannot borrow `names` as mutable because it is also borrowed as immutable
 --> src/main.rs:5:10
  |
4 |     let best = find_best(&names, &sales);
  |                          ------ immutable borrow occurs here
5 |     mark(&mut names, best);
  |          ^^^^^^^^^^  ---- immutable borrow later used here
  |          |
  |          mutable borrow occurs here

For more information about this error, try `rustc --explain E0502`.
error: could not compile `borrowing` (bin "borrowing") due to 1 previous error
```

(`'a` says from which of the two parameters the result is borrowed. This belongs to the page about lifetimes. Here, look only at the error.)

**2. Read the story.** `best` is a sign into the list `names`. And `mark` wants to change exactly this list, while it still holds the sign. If `name.push('*')` rents a new place for the text, `best` points into nothing.

**3. Ask what we really need.** We do not need the name. We need to know **which one** it is. A position is a number, and a number is a copy without a loan:

```rust
fn main() {
    let mut names = vec![String::from("Espresso"), String::from("Latte"), String::from("Tea")];
    let sales = vec![212, 340, 96];

    if let Some(best) = position_of_best(&sales) {
        names[best].push('*');
    }
    println!("{names:?}");
}

fn position_of_best(sales: &[u32]) -> Option<usize> {
    let mut best = None;
    let mut most = 0;
    for (i, amount) in sales.iter().enumerate() {
        if *amount > most {
            most = *amount;
            best = Some(i);
        }
    }
    best
}
```

```text
["Espresso", "Latte*", "Tea"]
```

**4. Look what has happened.** The new version is shorter, compares no texts, and has an answer for the empty list. The compiler did not know a better design. But its "no" made us think about it.

**What you should remember:** if a sign is in the way, take a **number or a name** instead: a position, an ID, a key. Large Rust programs do this everywhere.

## Demo lab

1. `./09-borrowing/setup.sh`, then `cd ~/rust-labs/09-borrowing`.
2. The program manages the queue of the station branch. It has five faults: four of them are conflicts from the list above, the fifth one is from "No sign to a house that is gone". `TASK.md` says what each part should do.
3. Take them one after the other. For each error: write the story with the three places in one sentence as a comment, for example: `// first looks into the queue, push wants to change it, first is still used in line 12`.
4. Only then repair it. Never more than one `clone` in the whole program.
5. `cargo run -q | diff - expected.txt && echo "Same!"`
6. Experiment: in part 1, move the `println!` with `first` one line up. Why is there no error now?
7. `./09-borrowing/teardown.sh`

## Exercises

**Recall**

1. What is the rule of borrowing, in one sentence?
2. How long does a loan last?
3. Which three places does the compiler show with a conflict?

**Apply**

4. Write `fn double_all(numbers: &mut Vec<i32>)` that doubles every number in place.
5. Write `fn exchange(a: &mut i32, b: &mut i32)` that exchanges the two values. (Then look for `std::mem::swap`.)
6. Remove all empty texts from a `Vec<String>`, and add `!` to all others.

**Troubleshoot**

7. `cannot borrow list as mutable because it is also borrowed as immutable`. Which three questions do you ask?
8. `cannot return reference to local variable`. What is the usual solution?
9. A colleague writes `fn total(prices: Vec<u32>) -> u32` and then complains that he must `clone` the list for each call. What do you tell him?

**Design**

10. A function should change a text. Compare `fn f(t: &mut String)` with `fn f(t: &str) -> String`. When do you prefer which?
11. In a program, three parts must hold a sign to the same element of a list for a long time, while the list grows. What do you propose?
12. Why can the compiler promise with this one rule that there are no data races between threads?

<details>
<summary>Solutions</summary>

1. Either any number of shared references or exactly one exclusive one.
2. From its creation to its last use.
3. Where the first loan begins, where the conflict begins, where the first loan is used later.
4. and 5. and 6.

   ```rust
   fn main() {
       let mut numbers = vec![1, 2, 3];
       double_all(&mut numbers);
       println!("{numbers:?}");

       let (mut x, mut y) = (1, 2);
       exchange(&mut x, &mut y);
       println!("{x} {y}");

       let mut words = vec![String::from("hi"), String::new(), String::from("bye")];
       words.retain(|word| !word.is_empty());
       for word in &mut words {
           word.push('!');
       }
       println!("{words:?}");
   }

   fn double_all(numbers: &mut Vec<i32>) {
       for n in numbers {
           *n *= 2;
       }
   }

   fn exchange(a: &mut i32, b: &mut i32) {
       let old = *a;
       *a = *b;
       *b = old;
   }
   ```

   ```text
   [2, 4, 6]
   2 1
   ["hi!", "bye!"]
   ```

7. Who is reading? Where is it used for the last time? Can the change come after it (or can I take out a number or a copy before)?
8. Give back the value itself, not a reference: `-> String`.
9. The function only looks. `fn total(prices: &[u32]) -> u32`, and then `total(&prices)`.
10. The second is easier to understand and to test, and works with every text. The first saves a rental, if the text is large or if this happens very often.
11. Positions (as long as nothing is removed) or fixed IDs with a `HashMap`. Then there are no loans, only numbers.
12. A data race needs two at the same time at the same place, one of them writing. Exactly this combination is what the rule forbids. For threads, the types must also say what may be passed on (`Send` and `Sync`, stage 5).

</details>

## Break-fix scenario

Time limit: 15 minutes. `./09-borrowing/break.sh`, then `~/rust-labs/09-borrowing-broken`.

**The message:** "I have a function that should give a discount on all orders above 10 euros. It compiles, there is no error, but the prices do not change. I have already put `mut` everywhere."

<details>
<summary>Solution</summary>

1. In `discount` stands `for mut price in prices.clone()`. The loop goes over a **copy** of the list, and `mut price` is a copy of the number, too. The original is never touched. The author had fought with the compiler until it was quiet.
2. Repair: the parameter is `&mut Vec<u32>`, and the loop is `for price in prices` (or `prices.iter_mut()`). Then `price` is a `&mut u32`, and the change is `*price -= *price / 10;`. In the call: `discount(&mut prices)`.
3. The second fault becomes visible only now: `if *price >= 1000` gives the discount from 10 euros on, but the task says **above** 10 euros. `>`.
4. Remember the difference: `mut price: u32` is a changeable **copy**. `price: &mut u32` is a way to the **original**.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? How many `&mut` references to the same value may be in use at the same time? Type the number.
= 1
~ one
! And no `&` next to it.

? Three `&` references to the same value are in use. Is this allowed?
+ Yes
- No, at most two
- Only if the value is `mut`
! Any number of readers.

? When does a loan end?
- At the end of the block
+ After the last use of the reference
- With `drop`
! Therefore, changing the order of lines often helps.

? `let first = &list[0]; list.push(x); println!("{first}");` Why does it not compile?
- `first` was moved
+ `push` could move the list, and `first` would point into nothing
- `list[0]` is always an error
! Error E0502.

? Which sign goes from a reference to the value? Type it.
= *
! `*r += 1`. At a dot, Rust does it by itself.

? A function should add something to the caller's text. Which parameter?
- `text: String`
- `text: &String`
+ `text: &mut String`
! And in the call `&mut text`.

? What is a dangling reference?
+ One that points to something that no longer exists
- One that nobody uses
- One to another reference
! Rust does not let it be created.

? Which method keeps only certain elements of a `Vec`? Type its name.
~ retain
~ retain()
~ .retain()
! It solves "remove while going through".

? `for x in &mut list { ... }` What is `x`?
- A copy of the element
- The position
+ A way to the original element, for changing
! Change it with `*x = ...`.

? What does all this checking cost while the program runs?
- About 5 percent
+ Nothing
- One comparison per access
! It is done while building.
```

## Common mistakes

- **Reading only the first line of the error.** The solution stands in the third place: *later used here*.
- **`&mut` everywhere, "so that it works".** Then almost nothing can happen at the same time any more. Take `&` where it is enough.
- **`&String` and `&Vec<T>` as parameters.** `&str` and `&[T]` accept more.
- **`mut x: &T` mixed up with `x: &mut T`.** The first is a sign that can be turned to another value. The second is a sign that allows changes.
- **Holding a reference for a long time.** The shorter a loan, the fewer conflicts.

## In production

- **Request handlers** borrow the shared state for a short time (`&State`) and own their request. This is the basic form of all web frameworks in Rust.
- **Long loans across `.await`** are the most frequent conflict in async programs. The solution is the same as here: copy out what you need, and end the loan before.
- **IDs instead of references:** large systems (game engines, compilers, databases) keep all objects in one list or map and pass on only small numbers. This is not a trick because of the compiler. It is also fast and easy to save.
- **Reviews:** a `clone` because of a borrow conflict is often fine. An `unsafe` for the same reason is almost never fine.

## The same idea in other languages

| | Rust | Python | Go | C++ |
| --- | --- | --- | --- | --- |
| Pass without copying | `&x` | Always | Pointer `&x`, slices and maps | `const T&` |
| May the function change it? | You see it in the call: `&mut` | You do not see it | You do not see it with slices and maps | You do not see it in the call |
| List grows during a loop | Does not compile | Undefined surprises, endless loop | The loop sees the old length | Undefined behaviour |
| Two threads, one variable | Does not compile | The GIL protects a little, not your logic | Race detector finds some at run time | Undefined behaviour |

## Oral questions

1. *What is the rule of borrowing, and which two kinds of faults does it prevent?* ([The sign on the wall](#the-sign-on-the-wall), [Why this matters](#why-this-matters))
2. *Why may I not hold a reference to the first element while I add one at the end?* ([The list that moves](#the-list-that-moves))
3. *How do you go about a borrow conflict?* Strong answer: the three places, shorten the loan, change the order, take out a number, copy. ([Typical conflicts](#typical-conflicts-and-their-solutions))
4. *`T`, `&T`, `&mut T` as a parameter: how do you choose?* ([Which parameter type](#which-parameter-type-should-i-take))
5. *Why does a function not give back a reference to its own variable?* ([No sign to a house that is gone](#no-sign-to-a-house-that-is-gone))

## Cheat sheet

| Want | Write |
| --- | --- |
| Lend for looking | `f(&x)`, `fn f(x: &T)` |
| Lend for changing | `f(&mut x)`, `fn f(x: &mut T)` |
| Value behind it | `*r` |
| Change all elements | `for x in &mut list { *x += 1; }` |
| Remove some | `list.retain(\|x\| ...)` |
| Two parts at once | `list.split_at_mut(n)`, `list.swap(a, b)` |
| Take out before changing | `let n = list.len();`, `let s = list[0].clone();` |

| Error | The story |
| --- | --- |
| E0502 | Somebody reads, and somebody else wants to write (or the reverse) |
| E0499 | Two writers |
| E0505 | Given away while somebody is still looking |
| E0506 | Overwritten while somebody is still looking |
| E0597, E0515 | The owner is gone, the sign is still there |
| E0507 | Something borrowed should be given away |
| E0596 | Changing without `mut` or `&mut` |

## Primary sources

- [The Rust Programming Language, chapter 4.2: references and borrowing](https://doc.rust-lang.org/book/ch04-02-references-and-borrowing.html)
- [The Rust Reference: borrow operators](https://doc.rust-lang.org/reference/expressions/operator-expr.html#borrow-operators)
- [Chromium: memory safety](https://www.chromium.org/Home/chromium-security/memory-safety/)
- [Manish Goregaokar: The Problem With Single-threaded Shared Mutability](https://manishearth.github.io/blog/2015/05/17/the-problem-with-shared-mutability/)

```next
You know the sign on the wall, and you read a borrow error as a small story with three places. The hardest part of Rust is behind you.
There is still something odd. `&String` and `&str` both seem to be "a view of a text". Why are there two? And why does a coffee cup emoji have the length 3?
/programming/rust/10-strings-and-slices/ | Strings and slices
```
