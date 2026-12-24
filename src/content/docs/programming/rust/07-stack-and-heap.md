---
title: Stack and heap
description: Where values live in memory, what a pointer is, what a String and a Vec look like inside, and why somebody must give memory back.
sidebar:
  label: Stack and heap
  order: 7
---

*Tested with Rust 1.100.1 (edition 2024) on 64-bit Linux. Time: about 75 minutes with the lab.*

```story
Two faults are explained. The third one is still there: about every second Tuesday, Bruna simply stops. Not on every Tuesday. Never on a Monday.
Lena has an observation. "On Tuesday mornings comes the school class. Thirty special orders, each with a name on the cup." On the other days, hardly anybody wants a name.
A name can be short or long. "Ada" has 3 letters, "Maximiliane-Charlotte" has 21. R. did not know in advance how much room he needed. So where did he put the names? And, more interesting: **what did he do with them afterwards?**
```

```guess
? A function creates a text, for example a name. The function ends. Who gives the memory of this text back in the language C?
- The operating system, immediately
- The compiler
+ The programmer, by hand, with a line of code
! And if this line is forgotten, the memory stays taken until the program ends. If it is there twice, something worse happens. On this page, you learn what "giving back" means, and on the next one how Rust does it without you.
```

## The basics first

### The memory is a very long street

The main memory (RAM) of a computer is a street with houses. In each house lives exactly **one byte**. Each house has a number, its **address**. The first is 0, then 1, 2, 3, up to many billions.

```boxes
title A small piece of the memory. Above the content of the houses, below their addresses
row
seg 65 | 1000 | blue
seg 100 | 1001 | blue
seg 97 | 1002 | blue
seg 0 | 1003 | gray
seg 26 | 1004 | green
seg 0 | 1005 | green
seg 0 | 1006 | green
seg 0 | 1007 | green
seg ? | 1008 | gray
```

In the houses 1000 to 1002 stands the text `Ada` (the letters have the numbers 65, 100 and 97). In 1004 to 1007 stands a 26 as an `i32`, which takes 4 houses. The memory itself does not know this. It knows only bytes. **The type says how they are to be read.**

A program uses two areas of this street in very different ways: the **stack** and the **heap**.

### The stack: a pile of trays

You know it already from the page about functions: each call puts a tray on the pile, with the parameters and variables of the function. At the end of the function, the tray is taken away.

```cards
yes | **Very fast** | To put on a tray, the program only moves one mark, the *stack pointer*.
yes | **Cleans itself** | The function ends, the tray is gone. Nobody can forget it.
no | **Fixed size** | When the program is built, the compiler must know how large everything on the tray is.
no | **Dies with the function** | Nothing on the tray survives the end of the function.
```

An `i32`, a `bool`, an array of seven numbers: their size is known, so they live on the stack.

### The heap: a storage hall

What about a text that somebody will type in? Nobody knows its length. And a list that grows? For this, there is the second area, the **heap**. Think of a large storage hall with a person at the entrance, the **allocator**:

```scene
title Renting a place in the storage hall
p person 0,0.6 "Program" "on the stack"
a office 48,0.6 "Allocator" "knows the free places"
h box 100,0 "Heap" "a place of 3 bytes"
p -- a
a -- h
step "I need a place for 3 bytes, please." This is called **allocating**. | p>a "3 bytes?" blue | hi a
step The allocator looks for a free place that is large enough, and notes that it is taken. | a>h "taken" orange | hi h
step It does not bring the place to you. It gives you a note with the **address**. | a>p "address 5000" green | hi p
step Whenever the program needs the text, it goes to the address on the note. | p>a>h "" blue | hi h
step When it is no longer needed, somebody must say so. This is called **freeing**. | p>a "5000 is free" red | hi a
```

The note with the address is a **pointer**. It is itself a small value with a fixed size, 8 bytes on a 64-bit computer. So the note fits on the tray, even if the thing in the hall is gigantic.

| | Stack | Heap |
| --- | --- | --- |
| Like | A pile of trays | A storage hall |
| Size | Known when building | Known only when running, may change |
| Taking a place | Move a mark | Search, note, give an address |
| Speed | Extremely fast | 10 to 100 times slower, but still billionths of a second |
| Giving back | By itself, at the end of the function | Somebody must do it |
| Limit | 8 MB for the main thread | Almost the whole RAM |

### A String has two parts

Now you can understand a type that you have been using for a while:

```bash
cargo new memory -q
cd memory
```

```rust
fn main() {
    let name = String::from("Ada");
    println!("text:     {name}");
    println!("length:   {}", name.len());
    println!("capacity: {}", name.capacity());
    println!("on the stack: {} bytes", size_of_val(&name));
}
```

```text
text:     Ada
length:   3
capacity: 3
on the stack: 24 bytes
```

24 bytes on the stack, although the text has only 3? (`size_of_val(&name)` measures how large a value is on the stack.) Change the text to a long novel: it stays 24. The `String` on the stack is not the text. It is the **note**, with three pieces of information:

```boxes
title A String: 24 bytes on the stack, and the letters in the heap
row Stack: name
seg pointer | address 5000 | blue
seg length | 3 | green
seg capacity | 3 | orange
row Heap: from 5000
seg A | 5000 | purple
seg d | 5001 | purple
seg a | 5002 | purple
```

- **Pointer:** where the letters begin.
- **Length:** how many bytes are used.
- **Capacity:** how many bytes were rented. It can be more than the length. Then there is room to grow.

A `Vec` is built in exactly the same way. In fact, a `String` **is** a `Vec<u8>` inside, with the promise that the bytes are correct text.

:::tip[First visit?]
If you can draw the picture of the `String` with a pencil, stack above and heap below, you have the most important thing of this page. It returns on each of the next six pages. Do the lab, and go on. How a list grows and how to look at real addresses comes now.
:::

## Why this matters

In almost every long outage story with programs in C or C++, there is one of these four sentences:

- "We forgot to give the memory back." The program grows and grows, until the system kills it. (**memory leak**)
- "We gave it back too early, and then went on using it." (**use after free**)
- "We gave it back twice." (**double free**)
- "We read further than the end." (**buffer overflow**)

The first one costs you sleep. The other three open the door for attackers. Most of the serious security holes in browsers and operating systems over the last twenty years belong to this list.

Other languages, such as Python, Go and Java, employ a cleaner, the **garbage collector**. It walks through the memory from time to time and looks for what nobody uses any more. This works well. It costs time and memory, and now and then a short pause. For a web page, no problem. For a tiny chip in a coffee machine, for a kernel or for a system that must answer in microseconds, it is one.

Rust found a third way. To understand it, you need this page.

## Objectives

After this page you can:

- explain what the stack and the heap are, and what is on each
- draw a `String` and a `Vec` with pointer, length and capacity
- say what happens when a list grows, and how to avoid unnecessary work
- explain what a pointer is, and look at real addresses
- describe leak, use after free and double free
- decide whether a value is on the stack or on the heap

## Prerequisites

- [Functions: what happens in memory](/programming/rust/04-functions/#what-happens-in-memory)
- [A complete small program](/programming/rust/06-input-and-programs/): `String`, `Vec`
- For more background: [Memory in Linux](/linux/23-memory/)

## Mental model

```mermaid
flowchart LR
  subgraph S["Stack: main"]
    n["cups: 26"]
    s["name<br/>pointer, len 3, cap 3"]
    v["orders<br/>pointer, len 2, cap 4"]
  end
  subgraph H["Heap"]
    ada["A d a"]
    nums["7 | 9 | free | free"]
  end
  s -->|pointer| ada
  v -->|pointer| nums
```

Everything begins on the stack. If a value has a fixed, known size, it **is** there. If its size can change, the stack holds only a small note of fixed size, and the content is in the heap.

**Every note has one place in the heap that belongs to it.** Whoever has the note is responsible. Keep this sentence. The next page consists of it.

## In depth

### Watch a list grow

```rust
fn main() {
    let mut orders: Vec<u32> = Vec::new();
    println!("empty:   len {} capacity {}", orders.len(), orders.capacity());
    let mut last = orders.capacity();
    for n in 1..=100 {
        orders.push(n);
        if orders.capacity() != last {
            last = orders.capacity();
            println!("push {n:>3}: len {} capacity {last}", orders.len());
        }
    }
}
```

```text
empty:   len 0 capacity 0
push   1: len 1 capacity 4
push   5: len 5 capacity 8
push   9: len 9 capacity 16
push  17: len 17 capacity 32
push  33: len 33 capacity 64
push  65: len 65 capacity 128
```

1. An empty `Vec` rents nothing. It costs only its 24 bytes on the stack.
2. The first `push` rents a place for 4 numbers.
3. When all 4 are taken and a fifth comes, there is a problem. The house next door in the hall is perhaps already taken by somebody else. So the `Vec` rents a **new, twice as large** place, copies everything there, and gives the old place back.

```scene
title The fifth number does not fit
v list 0,0.7 "orders" "len 4, cap 4"
o box 60,0 "Old place" "7 9 3 5"
n box 60,1.5 "New place" "8 numbers"
v -- o
step All four places are taken. Number five is coming. | v>o "full" red | hi o
step The allocator gives a new place with room for eight. | v>n "8, please" blue | hi n
step The four old numbers are copied. | o>n "7 9 3 5" orange | hi n
step The new number is added. | v>n "8" green | hi n
step The old place is given back, and `orders` now has the new address. | v>n "" blue | hi v
```

**The address of the content has changed.** Whoever had noted down the old address "for later" would now look into a place that belongs to somebody else. In C, this happens easily, and it is one of the most famous faults. Remember it. On the page about borrowing, the compiler will stop you exactly here.

Why double and not simply one more each time? With "one more", 100,000 pushes would copy the whole list 100,000 times. With doubling, it is 16 times. On average, each number is copied less than twice.

If you know the number in advance, say so:

```rust
fn main() {
    let mut orders: Vec<u32> = Vec::with_capacity(100);
    for n in 1..=100 {
        orders.push(n);
    }
    println!("len {} capacity {}", orders.len(), orders.capacity());
    orders.truncate(10);
    println!("len {} capacity {}", orders.len(), orders.capacity());
    orders.shrink_to_fit();
    println!("len {} capacity {}", orders.len(), orders.capacity());
}
```

```text
len 100 capacity 100
len 10 capacity 100
len 10 capacity 10
```

- `with_capacity(100)`: one rental, no copying.
- `truncate(10)`: cut the list to 10 elements. The place stays rented. A list never gets smaller by itself.
- `shrink_to_fit()`: give back what is not needed.

### Look at the addresses

`{:p}` prints an address (p for *pointer*). `&x` is "the address of x":

```rust
fn main() {
    let cups = 26_u32;
    let beans = 40_u32;
    let name = String::from("Ada");
    println!("cups  on the stack: {:p}", &cups);
    println!("beans on the stack: {:p}", &beans);
    println!("name  on the stack: {:p}", &name);
    println!("Ada   on the heap:  {:p}", name.as_ptr());
}
```

```text title="Example run"
cups  on the stack: 0x7fffb90ce548
beans on the stack: 0x7fffb90ce54c
name  on the stack: 0x7fffb90ce550
Ada   on the heap:  0x5559508bfd60
```

`&name` is the address of the **note** with pointer, length and capacity. `name.as_ptr()` reads the address that is written **on** this note, so the place of the letters.

Addresses are written in hexadecimal form. Yours are different, and they change at each start, on purpose, because then an attacker cannot know them in advance (*ASLR*).

Look at the beginning of the numbers: the first three are neighbours (`0x7ff...`, the stack, near the upper end of the street). The text itself is in a completely different area. This is the heap.

### Which value lives where?

| Value | On the stack | In the heap |
| --- | --- | --- |
| `26_u32`, `3.5`, `true`, `'x'` | All of it | Nothing |
| `(1, 2)`, `[0; 100]` | All of it, however large | Nothing |
| `T` in the next lines | stands for **any type** | `Vec<T>` can be a `Vec<u32>`, a `Vec<String>` and so on |
| `String`, `Vec<T>` | 24 bytes: pointer, length, capacity | The content |
| `"Espresso"`, type `&str` | 16 bytes: pointer, length | Nothing. The letters are in the program file itself |
| `Vec<String>` | 24 bytes | A row of 24-byte notes, and for each a further place with letters |
| `Box<T>` | 8 bytes: only a pointer | One value |

Three things are worth a second look.

**The text in quotes** is part of the binary. When the program starts, it is loaded into the memory and stays there until the end. Nobody has to give it back. That is why a `&str` has no capacity: it cannot grow.

**A `Vec<String>`** is a row of notes, and each of them points on:

```mermaid
flowchart LR
  v["names<br/>ptr, len 3, cap 3"] --> row
  subgraph row["Heap: three notes"]
    a["ptr, 3, 3"]
    b["ptr, 5, 5"]
    c["ptr, 21, 21"]
  end
  a --> A["Ada"]
  b --> B["Bruno"]
  c --> C["Maximiliane-Charlotte"]
```

Four rentals for three names. This is good to know if you have ten million names.

**A `Box`** is the simplest note: "put this one value into the heap, please".

```rust
fn main() {
    let number = Box::new(26);
    println!("{} {}", number, *number + 1);
    println!("{} bytes on the stack", size_of_val(&number));
}
```

```text
26 27
8 bytes on the stack
```

`*number` follows the pointer to the value. (Often, Rust does this by itself, as in `println!`.) You rarely need a `Box` for a number. But a large value, or a value whose type is known only at run time, is a good reason. It has its own page.

### The stack has a limit

```rust panics warns
fn main() {
    let big = [0_u8; 20_000_000];
    println!("{}", big.len());
}
```

```text

thread 'main' (21083) has overflowed its stack
fatal runtime error: stack overflow, aborting
/bin/bash: line 1: 21083 Aborted                 cargo run -q
```

20 megabytes do not fit on a pile of 8 megabytes. In the heap, there is no problem: `let big = vec![0_u8; 20_000_000];`. The rule: **large or of unknown size belongs into the heap.** "Large" begins at about some ten thousand bytes.

### The four classic faults, seen from the hall

Imagine that you had to do the renting and giving back by hand, as in C. There, `malloc` rents and `free` gives back.

```cards
clock | **Leak** | You throw the note away without giving the place back. The place is taken for ever, and nobody knows its address any more. The hall slowly fills up.
bad | **Use after free** | You give the place back, but keep a copy of the note. Later, you go there. By now, it belongs to somebody else. You read their data, or overwrite it.
bolt | **Double free** | Two parts of the program both have the note, and both give the place back. The allocator's list is in disorder. What happens then can be anything.
eye | **Buffer overflow** | You rented 8 bytes and write 20. The other 12 land with your neighbour.
```

This was a piece of R.'s program, simplified. You need not know C to read it:

```c
void make_label(void) {
    char *name = malloc(24);   /* rent 24 bytes in the heap   */
    read_name(name);           /* the guest's name goes there */
    if (name[0] == 0) return;  /* no name? then we are done   */
    print_label(name);
    free(name);                /* give the place back         */
}
```

Do you see it? If the guest types no name, the function returns **before** `free`. 24 bytes are lost, each time. Bruna has 8 kilobytes for the heap. How many empty names can there be until nothing is left? 8192 / 24 = 341. The children press "with a name" and then nothing, five or six times each, because it is funny. Thirty children, that makes about 180 empty names per class. After the first class, the hall is half full. In the middle of the second one, a week later, it is full. That's why she stops **every second Tuesday**, and not each one: after the restart, everything begins again. **There is Bruna's third fault.**

Look again how small it is. It is not a stupid mistake. The function has one more exit than its author had in mind. And no test finds it, because a single run works perfectly.

### Does Rust also have a garbage collector?

No. Nobody walks through the memory while your program runs. The compiler works out, while it is **building**, at which point each value is no longer needed. There, it inserts the giving back, at **every** exit, also at an early `return`. How it can know this is the subject of the next page.

### How to measure

How much memory does a program really have? Linux tells you:

```rust
use std::fs;

fn main() {
    show("start");
    let big = vec![1_u8; 50_000_000];
    show("with 50 MB");
    drop(big);
    show("after drop");
}

fn show(when: &str) {
    let status = fs::read_to_string("/proc/self/status").unwrap();
    for line in status.lines() {
        if line.starts_with("VmRSS") {
            println!("{when:<12} {line}");
        }
    }
}
```

```text title="Example run"
start        VmRSS:	    2144 kB
with 50 MB   VmRSS:	   50980 kB
after drop   VmRSS:	    2148 kB
```

- `fs::read_to_string` reads a whole file into a `String`. `status.lines()` goes through its lines, and `starts_with` looks at the beginning of a text.
- `/proc/self/status` is a file in which the kernel describes the running program. `VmRSS` is the part of the memory that is really in the RAM at the moment.
- `drop(big)` gives the value back by hand, before the end of the function. You rarely need it.

After `drop`, the number falls at once, because such a large place is rented directly from the kernel. With many small places, the allocator often keeps them for the next request. Then the number stays high, although nothing is lost. This is a frequent false alarm: **not every program that does not shrink has a leak.** A leak is when it **grows without end** under the same load.

## Worked example

Bruna has 8 kilobytes of heap. The school class comes with 30 names. Will it fit? We want to know before it is brewing.

**1. What costs what?** One name: 24 bytes for the note, plus its letters. The notes lie in a `Vec`, in the heap too.

**2. Calculate it with the real capacities:**

```rust
fn main() {
    let mut names = Vec::new();
    for n in 1..=30 {
        names.push(format!("Child number {n}"));
    }

    let notes = names.capacity() * size_of::<String>();
    let mut letters = 0;
    for name in &names {
        letters += name.capacity();
    }
    println!("{} names", names.len());
    println!("notes:   {notes:>5} bytes ({} places)", names.capacity());
    println!("letters: {letters:>5} bytes");
    println!("total:   {:>5} bytes", notes + letters);
}
```

```text
30 names
notes:     768 bytes (32 places)
letters:   780 bytes
total:    1548 bytes
```

**3. Read the result.** The notes take more room than the letters! For 30 names, the `Vec` has rented 32 places, and each note has 24 bytes. The letters have some reserve, too, because `format!` cannot know the length in advance.

**4. Improve it.** With `Vec::with_capacity(30)`, two places are saved, and four rentals with copying. If a name can have at most 12 letters, there is a completely different idea: `[u8; 12]` for each name, directly in the row. Then a name costs 12 bytes, without a note and without a rental of its own. On small devices, people do it exactly like this.

**What you should remember:** ask of every data structure: how many rentals? They cost more than the calculating.

## Demo lab

1. `./07-stack-and-heap/setup.sh`, then `cd ~/rust-labs/07-stack-and-heap`.
2. The program collects 200,000 sensor values and works correctly, but it reports how often its list had to move. `TASK.md` tells you how it counts.
3. Run it: `cargo run -q --release`. How many moves? Calculate the number by hand before you believe it: 4, 8, 16, ...
4. Change **one** line, so that there is no move at all.
5. The program then keeps only the last 10 values, but its capacity stays high. Give the rest back.
6. `cargo run -q | diff - expected.txt && echo "Same!"`
7. Extra: watch the memory of a running program from outside. In a second terminal: `ps -o pid,rss,vsz,comm -C stack-and-heap`. `rss` is the memory in the RAM in kilobytes, `vsz` the address space that was reserved. With `-- wait` behind `cargo run -q`, the program waits for Enter at the end, so that you have time.
8. `./07-stack-and-heap/teardown.sh`

## Exercises

**Recall**

1. Which three pieces of information does a `String` have on the stack?
2. Why can a `Vec` not live completely on the stack?
3. What is a pointer?

**Apply**

4. Draw stack and heap for this line: `let v = vec![String::from("a"), String::from("bc")];`. How many rentals are there?
5. Write a program that shows at which lengths the capacity of a `String` changes, if you add one `'x'` after the other with `push`.
6. How many bytes are needed for `[u16; 1000]`, and for `vec![0_u16; 1000]`, on the stack and in the heap each?

**Troubleshoot**

7. A service uses 200 MB after the start and 2 GB after a busy hour. At night, it stays at 2 GB, and on the next busy day, it again has 2 GB. Is it a leak?
8. A program ends with `has overflowed its stack`, but there is no recursion. Where do you look?
9. A program that reads 10 million lines and pushes them into a `Vec` needs, for a short time, three times the expected memory. Why?

**Design**

10. You store ten million temperatures. `Vec<f64>`, `Vec<f32>` or `Vec<String>`? Calculate the bytes.
11. Your colleague suggests giving each thread a stack of 1 GB "to be safe". What do you answer?
12. When would you choose an array with a fixed length, although `Vec` is more comfortable?

<details>
<summary>Solutions</summary>

1. Pointer, length, capacity.
2. Its size can change while the program runs. A tray on the stack must have a fixed size.
3. A value that holds the address of another value.
4. On the stack `v` (24 bytes). In the heap a row of two notes (48 bytes), and one place each for `a` and `bc`. Three rentals.
5. ```rust
   fn main() {
       let mut text = String::new();
       let mut last = text.capacity();
       for _ in 0..100 {
           text.push('x');
           if text.capacity() != last {
               last = text.capacity();
               print!("{}:{last} ", text.len());
           }
       }
       println!();
   }
   ```

   ```text
   1:8 9:16 17:32 33:64 65:128
   ```

6. The array: 2000 bytes on the stack, nothing in the heap. The `Vec`: 24 on the stack, 2000 in the heap.
7. Probably not. It grows to the same value and not further: the allocator keeps the memory, or lists keep their capacity. A leak would have 4 GB on the second day.
8. At large arrays in local variables, also inside of your own types.
9. While growing, the old and the new, twice as large place exist at the same time: 1 + 2. `with_capacity`, or work line by line without keeping all of them.
10. 80 MB, 40 MB, and for `String` 240 MB of notes plus the letters and ten million rentals. `f32` is exact enough for temperatures.
11. Each thread reserves address space, and a program with 1000 threads would want 1 TB. Better find out why so much is on the stack.
12. The number is fixed and small, no allocation is wanted (small devices, very hot code), or the length is part of the meaning, as with an IPv4 address of 4 bytes.

</details>

## Break-fix scenario

Time limit: 15 minutes. `./07-stack-and-heap/break.sh`, then `~/rust-labs/07-stack-and-heap-broken`.

**Two messages:** "The program crashes at the start, and I have not changed anything, only made the buffer larger." "And afterwards, when it runs: it keeps every line of the log, for ever, although we need only the last five."

<details>
<summary>Solution</summary>

1. `has overflowed its stack`. In `main` stands `let buffer = [0_u8; 16 * 1024 * 1024];`. 16 MB do not fit on the stack. Repair: `vec![0_u8; 16 * 1024 * 1024]`, now it is in the heap.
2. The `history` list grows without a limit. (`history.remove(0)`, which you need here, takes out the element at the front.) This is no leak in the strict sense: the program still has the note. But for the operating system, it looks the same. After the `push`: if there are more than 5, `history.remove(0)` removes the oldest. (For large lists, this is slow, because all others move forward. The page about collections has something better, `VecDeque`.)
3. In real services, this is by far the most frequent "leak" in languages with safe memory: a list, a map or a cache without an upper limit.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Where are the letters of `String::from("Ada")`?
- On the stack
+ In the heap
- In the program file
! On the stack is only the note with pointer, length and capacity.

? How many bytes does a `String` take on the stack of a 64-bit computer? Type the number.
= 24
! Three times 8 bytes, however long the text is.

? A `Vec` has length 4 and capacity 4. You push one more value. What happens?
- An error
- The value is put into the next house
+ A larger place is rented, and everything is copied there
! The address of the content changes.

? What is freed by itself at the end of a function, in every language?
+ Its frame on the stack
- Everything that it rented in the heap
- The program file
! The heap needs somebody who feels responsible.

? You read a place that was already given back. What is this fault called?
- Memory leak
+ Use after free
- Stack overflow
! It belongs to the most dangerous security holes.

? What is a memory leak?
- Memory that is given back twice
+ Memory that nobody gives back any more
- Memory that is read by another program
! The program grows until the system stops it.

? Which method creates an empty `Vec` with room for 100 values, without copying later?
~ with_capacity
~ Vec::with_capacity
~ Vec::with_capacity(100)
~ with_capacity(100)
! `Vec::with_capacity(100)`. The length is still 0.

? Which of these is completely on the stack?
- `vec![1, 2, 3]`
- `String::from("x")`
+ `[1, 2, 3]`
! An array has a fixed length that is part of its type.

? `let big = [0_u8; 50_000_000];` in `main` crashes. Why?
+ The stack is too small for it
- The heap is full
- Arrays may have at most 65,535 elements
! 8 MB on Linux. Use a `Vec`.

? Where is the text of `let s = "Espresso";`?
- In the heap
+ In the program file, loaded at the start
- On the stack
! That is why it cannot grow, and nobody has to free it.
```

## Common mistakes

- **"The heap is slow, so I avoid it."** A single rental takes some 20 to 50 nanoseconds. It matters if you do it a million times in a loop.
- **Confusing length and capacity.** `with_capacity(10)` gives an **empty** list. `v[0]` panics.
- **Taking a growing cache for a leak of the language.** Give every cache a limit.
- **Large arrays as local variables.**
- **Judging memory by `VSZ`.** Look at `RSS`, and over a longer time.

## In production

- **Containers have a memory limit.** If a program exceeds it, the kernel kills it without asking (`OOMKilled`, exit code 137). A list that grows by doubling can suddenly need three times as much for a moment. A `with_capacity` or working in pieces prevents it.
- **Another allocator:** Rust uses the one of the system. Services with many threads sometimes gain a lot with `jemalloc` or `mimalloc`. Two lines of code. In small images with musl, whose allocator is slow with many threads, the effect is especially large.
- **Reusing buffers:** `buffer.clear()` empties a `Vec` or `String`, but keeps its capacity. A server that uses the same buffer for a thousand requests rents only once.
- **Finding leaks:** `valgrind`, `heaptrack`, or a graph of the RSS over a week. The staircase that never goes down is the sign.

## The same idea in other languages

| | Rust | Python | Go | C |
| --- | --- | --- | --- | --- |
| Who frees the heap? | The compiler inserts it | Reference counting and a garbage collector | A garbage collector | You, with `free` |
| When? | At a known point | Usually at once, sometimes later | Later, in the background | When you remember |
| Stack or heap? | You decide by the type | Practically everything is in the heap | The compiler decides | You decide |
| An integer needs | 4 bytes, for example | About 28 bytes | 8 bytes | 4 bytes |
| Use after free | Does not compile | Not possible | Not possible | Possible |

## Oral questions

1. *Stack and heap: explain them to somebody who does not program.* ([The basics first](#the-stack-a-pile-of-trays))
2. *What happens in memory during `v.push(x)`?* Strong answer: room there, just write; otherwise rent double, copy, free the old; the address changes. ([Watch a list grow](#watch-a-list-grow))
3. *What are leak, use after free and double free?* ([The four classic faults](#the-four-classic-faults-seen-from-the-hall))
4. *How does one find out whether a service has a leak?* Strong answer: RSS over a long time with the same load; staircase against plateau. ([How to measure](#how-to-measure))
5. *What are the advantages and the price of a garbage collector?* ([Why this matters](#why-this-matters))

## Cheat sheet

| Want | Write |
| --- | --- |
| Growing text, growing list | `String::new()`, `Vec::new()` |
| With room from the beginning | `String::with_capacity(n)`, `Vec::with_capacity(n)` |
| Used, rented | `v.len()`, `v.capacity()` |
| Empty, but keep the room | `v.clear()` |
| Give back what is too much | `v.shrink_to_fit()` |
| One value into the heap | `Box::new(x)` |
| Size of a type, of a value | `size_of::<T>()`, `size_of_val(&x)` |
| Address | `println!("{:p}", &x)` |
| Free now | `drop(x)` |

## Primary sources

- [The Rust Programming Language, chapter 4.1](https://doc.rust-lang.org/book/ch04-01-what-is-ownership.html), the part about stack and heap
- [Standard library: `Vec`, capacity and reallocation](https://doc.rust-lang.org/std/vec/struct.Vec.html#capacity-and-reallocation)
- [malloc(3)](https://man7.org/linux/man-pages/man3/malloc.3.html), [proc_pid_status(5)](https://man7.org/linux/man-pages/man5/proc_pid_status.5.html)

```next
You can draw where a value lives, and you have found all three faults of the old program. The last one was a missing line before a `return`.
Rust inserts this line for you, at every exit. But how can a compiler know that nobody needs a value any more? It has only one simple rule. It fits into five words, and it will change how you think about programs.
/programming/rust/08-ownership/ | Ownership and moves
```
