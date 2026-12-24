---
title: Decisions and loops
description: if and match, loop, while and for, ranges, break and continue, and the match that does not let you forget a case.
sidebar:
  label: Decisions and loops
  order: 5
---

*Tested with Rust 1.100.1 (edition 2024). Time: about 90 minutes with the lab.*

```story
Bruna has seven states: off, heating, ready, brewing, cleaning, no water, no beans. R. has written the states as numbers from 0 to 6, and after each number, the program does something else.
You read the code and count. 0, 1, 2, 3, 5, 6. Again: 0, 1, 2, 3, 5, 6.
There is no line for 4. What does Bruna do when she is cleaning? "Then you must not press the button," says Lena at once. "Everybody knows that." Nobody had written it down, and nobody had noticed that the program knew nothing of it.
```

```guess
? Rust has a word that compares a value with many cases. What does it do if you forget a case?
- It does nothing for this case
- It panics when the case happens
+ It does not compile
! `match` wants an answer for **every** possible value. This is one of the things that people miss most when they go back to another language.
```

## The basics first

```bash
cargo new loops -q
cd loops
```

### Decide: if

```rust
fn main() {
    let water = 120;
    if water < 200 {
        println!("Please fill the tank.");
    } else {
        println!("Ready.");
    }
    println!("Water: {water} ml");
}
```

```text
Please fill the tank.
Water: 120 ml
```

After `if` stands a question with the answer `true` or `false`. If it is true, the first block runs, otherwise the block after `else`. The last line stands outside and always runs.

- No round brackets around the question. The curly brackets of the blocks are a duty, even for one line.
- The question must be a real `bool`. `if water { ... }` is an error, even if `water` is a number.

More than two ways: `else if`. The questions are asked from top to bottom, and the **first** true one wins:

```rust
fn main() {
    let water = 650;
    if water < 200 {
        println!("empty");
    } else if water < 1000 {
        println!("half");
    } else {
        println!("full");
    }
}
```

```text
half
```

### Repeat: for

```rust
fn main() {
    for cup in 1..4 {
        println!("Brewing cup {cup}");
    }
    println!("Enjoy!");
}
```

```text
Brewing cup 1
Brewing cup 2
Brewing cup 3
Enjoy!
```

"For each number from 1 up to, but **not including**, 4." This is a **range**. If you want the end included, write `1..=3`. Then the variable `cup` gets one value after the other, and for each the block runs once.

```boxes
title With and without the equals sign
row 1..4
seg 1 | | green
seg 2 | | green
seg 3 | | green
seg 4 | not included | red
row 1..=4
seg 1 | | green
seg 2 | | green
seg 3 | | green
seg 4 | included | green
```

`for` also goes over the elements of an array:

```rust
fn main() {
    let drinks = ["Espresso", "Latte", "Tea"];
    for drink in drinks {
        println!("- {drink}");
    }
}
```

```text
- Espresso
- Latte
- Tea
```

```scene
title The name drink moves from value to value
l list 0,0.6 "drinks" "three texts"
b letter 50,0.6 "drink" "a new variable each round"
p gear 100,0.6 "The block" "println!"
step First round: `drink` is "Espresso", and the block runs. | l>b "Espresso" blue ; b>p "" green | hi b
step The block is finished. The next value, please. | l>b "Latte" blue ; b>p "" green | hi b
step Again. | l>b "Tea" blue ; b>p "" green | hi b
step The list is empty. The loop is finished, and the program goes on below. | | hi l
```

### Repeat as long as: while

```rust
fn main() {
    let mut degrees = 20;
    while degrees < 90 {
        degrees += 30;
        println!("{degrees} degrees");
    }
    println!("Hot!");
}
```

```text
50 degrees
80 degrees
110 degrees
Hot!
```

Before **each** round, the question is asked again. If nothing in the block ever changes the answer, the loop runs for ever, and you stop the program with Ctrl+C.

### Repeat until I say stop: loop

```rust
fn main() {
    let mut tries = 0;
    loop {
        tries += 1;
        println!("Calling the harbour branch, try {tries}");
        if tries == 3 {
            println!("Nobody answers.");
            break;
        }
    }
}
```

```text
Calling the harbour branch, try 1
Calling the harbour branch, try 2
Calling the harbour branch, try 3
Nobody answers.
```

`loop` has no question at all. It runs until a `break` ends it.

```cards
list | `for` | You know the things: each drink, the numbers from 1 to 10. **The normal case.**
question | `while` | As long as a condition is true: the water is cold.
clock | `loop` | For ever, or until something happens in the middle: a server, trying again.
```

:::tip[First visit?]
Now read [match](#match-every-case-gets-an-answer), the most important part of this page, then [Elements with their number](#elements-with-their-number) and [break and continue](#break-and-continue). Then do the lab. Labels, `let ... else` and patterns with `@` are for later.
:::

## Why this matters

On 15 January 1990, half of the long-distance calls in the USA did not get through, for nine hours. The reason was a `break` in a C program for telephone switches. The programmer wanted to leave an `if`. But `break` left the `switch` around it, and an important line was jumped over. The new program had been installed on all 114 switches of the network. Each one that crashed took down its neighbours.

Cases that are forgotten, and jumps that go to another place than one thinks: in Rust, the first is an error, and against the second there are names for loops.

## Objectives

After this page you can:

- decide with `if`, `else if`, `else` and `match`
- use ranges, several values, conditions and `_` in a `match`
- choose between `for`, `while` and `loop`
- leave and shorten loops with `break` and `continue`, also nested ones with a label
- get a value out of a `loop`
- find a mistake by one at the end of a range
- write a loop that tries again, with a limit

## Prerequisites

- [Functions and expressions](/programming/rust/04-functions/), above all: a block has a value

## Mental model

```mermaid
flowchart LR
  V["value"] --> M{match}
  M -->|"0"| A["answer A"]
  M -->|"1 or 2"| B["answer B"]
  M -->|"3 to 9"| C["answer C"]
  M -->|"_ everything else"| D["answer D"]
  A --> R["one result"]
  B --> R
  C --> R
  D --> R
```

A `match` is like the sorting machine for letters. The value falls in at the top, passes the slots one after the other, and falls into the **first** one that fits. In the end, all ways come together again, with one result. And the inspector (the compiler) checks before the opening that no letter can fall past all slots.

## In depth

### match: every case gets an answer

```rust
fn main() {
    println!("{}", state_name(2));
    println!("{}", state_name(5));
    println!("{}", state_name(9));
}

fn state_name(state: u8) -> &'static str {
    match state {
        0 => "off",
        1 => "heating",
        2 => "ready",
        3 => "brewing",
        4 => "cleaning",
        5 | 6 => "something is empty",
        _ => "unknown",
    }
}
```

```text
ready
something is empty
unknown
```

- After `match` stands the value.
- Each line is an **arm**: on the left a **pattern**, then `=>`, then what comes out, then a comma.
- `5 | 6`: 5 **or** 6.
- `_`: everything else. The underscore fits always.
- The whole `match` is an expression. Its value is the value of the arm that fits. So all arms must have the same type.

Now remove the last line:

```rust fails
fn main() {
    println!("{}", state_name(2));
}

fn state_name(state: u8) -> &'static str {
    match state {
        0 => "off",
        1 => "heating",
        2 => "ready",
        3 => "brewing",
        5 | 6 => "something is empty",
    }
}
```

```text
error[E0004]: non-exhaustive patterns: `4_u8` and `7_u8..=u8::MAX` not covered
  --> src/main.rs:6:11
   |
 6 |     match state {
   |           ^^^^^ patterns `4_u8` and `7_u8..=u8::MAX` not covered
   |
   = note: the matched value is of type `u8`
help: ensure that all possible cases are being handled by adding a match arm with a wildcard pattern, a match arm with multiple or-patterns as shown, or multiple match arms
   |
11 ~         5 | 6 => "something is empty",
12 ~         4_u8 | 7_u8..=u8::MAX => todo!(),
   |

For more information about this error, try `rustc --explain E0004`.
error: could not compile `loops` (bin "loops") due to 1 previous error
```

Read the message: `patterns 4_u8 and 7_u8..=u8::MAX not covered`. The compiler has done exactly what you did in the story: it has counted and found the missing **4**, "cleaning". R.'s program has had this hole for twelve years.

If the arm needs more than one line, it gets a block:

```rust
fn main() {
    let state = 5;
    match state {
        2 => println!("Ready"),
        5 => {
            println!("No water!");
            println!("Please fill the tank.");
        }
        _ => {}
    }
}
```

```text
No water!
Please fill the tank.
```

`_ => {}` means: "in all other cases, nothing, and I have thought about it".

### Ranges, conditions and names in patterns

```rust
fn main() {
    for degrees in [-3, 15, 90, 93, 97, 150] {
        println!("{degrees:>4}: {}", judge(degrees));
    }
}

fn judge(degrees: i32) -> &'static str {
    match degrees {
        ..0 => "frost, sensor broken?",
        0..=79 => "too cold",
        80..=95 if degrees % 2 == 0 => "good, and even",
        80..=95 => "good",
        96..=100 => "too hot",
        _ => "impossible",
    }
}
```

```text
  -3: frost, sensor broken?
  15: too cold
  90: good, and even
  93: good
  97: too hot
 150: impossible
```

- `..0` is everything below 0. `0..=79` includes the 79.
- `if degrees % 2 == 0` after the pattern is a **guard**: an additional condition. Only if both fit is the arm taken.

For the check "is everything covered?", the compiler does not count arms with a guard. It cannot know when the condition is true. So the arm without a guard is needed as well.

If you need the value itself in the arm, give it a name:

```rust
fn main() {
    for n in [3, 14, 700] {
        let text = match n {
            0..10 => String::from("few"),
            cups @ 10..100 => format!("{cups} cups, a normal hour"),
            cups => format!("{cups}?! Call Mira"),
        };
        println!("{text}");
    }
}
```

```text
few
14 cups, a normal hour
700?! Call Mira
```

- A simple name such as `cups` fits **everything**, like `_`, but keeps the value under this name.
- `cups @ 10..100` means: "if it is in this range, call it `cups`".
- `String::from("few")` makes a `String` out of a fixed text, because all arms must have the same type and `format!` gives a `String`.

:::caution[A name in a pattern does not compare]
`match n { limit => ... }` does **not** ask whether `n` is equal to a variable `limit` that you have already. It creates a new variable and fits always. The compiler warns: `unreachable pattern` for the arms below. If you want to compare, use a `const` or a guard: `x if x == limit`.
:::

### match with tuples

Two questions at the same time:

```rust
fn main() {
    println!("{}", start(true, true));
    println!("{}", start(true, false));
    println!("{}", start(false, false));
}

fn start(water: bool, beans: bool) -> &'static str {
    match (water, beans) {
        (true, true) => "Brewing",
        (true, false) => "No beans",
        (false, true) => "No water",
        (false, false) => "Nothing at all. Holidays?",
    }
}
```

```text
Brewing
No beans
Nothing at all. Holidays?
```

Such a table is easier to check than three nested `if`. And here, too, the compiler counts: four combinations, four arms.

`match` can do much more. Its full strength comes with your own types, in the page about [enums](/programming/rust/14-enums/).

### if or match?

| Take `if` | Take `match` |
| --- | --- |
| One question with yes or no | One value with several cases |
| Different things are compared: `water < 200`, then `beans == 0` | Always the same value is looked at |
| | All cases should be covered |

### if let and let else

Often, only one single pattern is interesting. Remember `checked_add`, which gives `Some(result)` or `None`:

```rust
fn main() {
    let cups: u8 = 250;

    if let Some(sum) = cups.checked_add(3) {
        println!("Now {sum} cups");
    }

    if let Some(sum) = cups.checked_add(10) {
        println!("Now {sum} cups");
    } else {
        println!("The counter is full");
    }

    let Some(sum) = cups.checked_add(1) else {
        println!("The counter is full");
        return;
    };
    println!("{sum}");
}
```

```text
Now 253 cups
The counter is full
251
```

- `if let Some(sum) = ...` asks: "does the value have the form `Some(something)`? If yes, call the content `sum`."
- `let Some(sum) = ... else { ... };` turns it round: if the form does **not** fit, the block runs, and it must leave the function (`return`, `break`, a panic). After it, `sum` exists for the rest of the function, without nesting.

Conditions can be connected with `&&`, also with a `let` in them: `if let Some(sum) = cups.checked_add(1) && sum < 200 { ... }`.

### Ranges

```rust
fn main() {
    for n in (0..10).step_by(4) {
        print!("{n} ");
    }
    println!();
    for n in (1..=3).rev() {
        print!("{n} ");
    }
    println!("Go!");
    println!("{} {}", (1..=6).contains(&6), (1..6).contains(&6));
    for letter in 'a'..='e' {
        print!("{letter}");
    }
    println!();
}
```

```text
0 4 8 
3 2 1 Go!
true false
abcde
```

- `print!` without `ln` stays on the line.
- `.step_by(4)`: every fourth.
- `.rev()`: backwards. (`5..1` does **not** count backwards. It is an empty range, and the loop does nothing, without a message.)
- `.contains(&6)`: is 6 in it? The `&` belongs to the next stage.

If the number of the round is not interesting, call it `_`: `for _ in 0..3 { ... }`.

### Elements with their number

```rust
fn main() {
    let drinks = ["Espresso", "Latte", "Tea"];
    for (i, drink) in drinks.iter().enumerate() {
        println!("{}. {drink}", i + 1);
    }
}
```

```text
1. Espresso
2. Latte
3. Tea
```

`.iter()` goes over the elements, `.enumerate()` puts a number in front of each, and `(i, drink)` opens the pair.

In other languages, people write `for i in 0..drinks.len()` and then `drinks[i]`. It works in Rust, but it is worse for two reasons: each `drinks[i]` is checked, and you can make a mistake at the end. If you go over the elements themselves, a wrong position is impossible. Clippy will tell you.

### Collect in a loop

```rust
fn main() {
    let week = [310, 295, 402, 388, 510, 620, 180];

    let mut total = 0;
    let mut best = 0;
    let mut quiet_days = 0;
    for cups in week {
        total += cups;
        if cups > best {
            best = cups;
        }
        if cups < 300 {
            quiet_days += 1;
        }
    }
    println!("total {total}, best {best}, quiet days {quiet_days}");
}
```

```text
total 2705, best 620, quiet days 2
```

The pattern is always the same: **before** the loop, a variable with a start value, **in** the loop, change it, **after** the loop, use it. A good question for the start value of `best`: what if all numbers are negative, such as temperatures in winter? Then 0 is wrong. Take the first element, or `i32::MIN`.

(In stage 3, you will learn the short form with iterators: `week.iter().sum::<i32>()`.)

### break and continue

```scene
title A loop is a track
in tool 0,1 "One round" "work on x"
top clock 45,0 "Next round" "x = next one"
out yes 100,1 "Behind the loop" "the program goes on"
top -- in
in -- out
step Without anything special, each round goes to its end, and the next one begins. | in>top "end" blue; top>in "next x" blue | in
step continue: "I'm finished with this x." The rest of the round is skipped, and the next one begins. | in>top "continue" orange; top>in "next x" blue | top
step break: "I've seen enough." The whole loop ends, even if there were more. | in>out "break" red | out
```

```rust
fn main() {
    let orders = [2, 0, 5, 1, 999, 3];
    let mut cups = 0;
    for order in orders {
        if order == 0 {
            continue;
        }
        if order > 100 {
            println!("{order} looks wrong, I stop here.");
            break;
        }
        cups += order;
    }
    println!("{cups} cups");
}
```

```text
999 looks wrong, I stop here.
8 cups
```

- `continue`: this round is finished, go on with the next one.
- `break`: the whole loop is finished.

### A loop with a result

`loop` can give a value: `break` takes it along.

```rust
fn main() {
    let mut amount = 1000;
    let mut years = 0;
    let result = loop {
        amount += amount * 5 / 100;
        years += 1;
        if amount >= 2000 {
            break years;
        }
    };
    println!("With 5 percent, 1000 has doubled after {result} years");
}
```

```text
With 5 percent, 1000 has doubled after 15 years
```

This works only with `loop`. `for` and `while` can also end without a `break`, and then there would be no value.

### Loops in loops, and labels

```rust
fn main() {
    let shelves = [[7, 3, 9], [4, 0, 8], [6, 2, 5]];

    'search: for (row, shelf) in shelves.iter().enumerate() {
        for (place, bags) in shelf.iter().enumerate() {
            println!("shelf {row}, place {place}: {bags}");
            if *bags == 0 {
                println!("Empty place found!");
                break 'search;
            }
        }
    }
}
```

```text
shelf 0, place 0: 7
shelf 0, place 1: 3
shelf 0, place 2: 9
shelf 1, place 0: 4
shelf 1, place 1: 0
Empty place found!
```

`shelves` is an array of arrays. A plain `break` leaves only the **inner** loop. With the label `'search`, you say which one you mean. Here, the telephone company would have been happy.

The `*` in `*bags`: `.iter()` does not give the number itself but a way to it, a reference. `*` goes to the number. The next stage explains it in peace. If the compiler says `can't compare &{integer} with {integer}`, a `*` is missing.

### Wait and try again

The most frequent loop in our work: a service is not ready yet.

```rust
use std::thread::sleep;
use std::time::Duration;

fn main() {
    let max_tries = 5;
    let mut pause_ms = 100;

    for number in 1..=max_tries {
        if is_ready(number) {
            println!("Ready after {number} tries.");
            return;
        }
        println!("Not ready. Waiting {pause_ms} ms.");
        sleep(Duration::from_millis(pause_ms));
        pause_ms *= 2;
    }
    println!("Giving up after {max_tries} tries.");
}

// Stands for a real question over the network.
fn is_ready(number: u32) -> bool {
    number == 4
}
```

```text
Not ready. Waiting 100 ms.
Not ready. Waiting 200 ms.
Not ready. Waiting 400 ms.
Ready after 4 tries.
```

Three things make this a **good** loop. They are more important than any syntax:

1. **A limit.** `loop` without a limit waits until the next power cut.
2. **A pause.** Without it, the program asks a million times per second, burns one processor core and gives the poor service no chance to get up.
3. **A pause that grows** (here it doubles). It is called *exponential backoff*. If a hundred clients wait for the same service, they do not all knock at its door every moment.

`Duration::from_millis(100)` is a type of its own for spans of time. So nobody can confuse seconds and milliseconds.

## Worked example

Which coins does Bruna give back? The change should have as few coins as possible.

**1. The idea,** as a person does it: take the largest coin that still fits, as often as it fits. Then the next smaller one.

**2. As a program:**

```rust
const COINS: [u32; 6] = [200, 100, 50, 20, 10, 5];

fn main() {
    for amount in [385, 40, 0, 3] {
        print_change(amount);
    }
}

fn print_change(amount: u32) {
    print!("{amount:>4}:");
    let mut rest = amount;
    for coin in COINS {
        let count = rest / coin;
        rest %= coin;
        match count {
            0 => {}
            1 => print!(" {coin}"),
            n => print!(" {n}x{coin}"),
        }
    }
    if rest > 0 {
        print!(" (cannot give back {rest})");
    }
    println!();
}
```

```text
 385: 200 100 50 20 10 5
  40: 2x20
   0:
   3: (cannot give back 3)
```

**3. Be the finger.** Go through it with 385, and write down the values in each round:

| coin | rest before | count | rest after | prints |
| --- | --- | --- | --- | --- |
| 200 | 385 | 1 | 185 | ` 200` |
| 100 | 185 | 1 | 85 | ` 100` |
| 50 | 85 | 1 | 35 | ` 50` |
| 20 | 35 | 1 | 15 | ` 20` |
| 10 | 15 | 1 | 5 | ` 10` |
| 5 | 5 | 1 | 0 | ` 5` |

This table is the oldest tool of all programmers. If you do not understand a loop, make it. It never fails.

**4. The edges.** 0 gives an empty line, as it should. 3 cannot be paid with these coins, and the program says so instead of keeping the money silently.

**What you should remember:** for each loop, ask three questions. What if there are **zero** rounds? What happens in the **first** one? What in the **last** one?

## Demo lab

1. `./05-decisions-and-loops/setup.sh`, then `cd ~/rust-labs/05-decisions-and-loops`.
2. `TASK.md` describes a washing program for Bruna: she goes through a list of steps, each with a number for the state, and prints what she does.
3. First write `state_name` with `match`, **without** `_`, and let the compiler tell you which numbers are missing.
4. Then the loop over the steps. State 0 ends the program, state 9 is skipped.
5. Then the drying: the temperature begins at 20 and grows by 15 per round until it has reached at least 80. How many rounds?
6. `cargo run -q | diff - expected.txt && echo "Same!"`
7. Change the range `1..=3` to `1..3`. Which line is missing now? This is the most frequent mistake with loops, and it even has a name: *off by one*.
8. `./05-decisions-and-loops/teardown.sh`

## Exercises

**Recall**

1. How many rounds have `0..5`, `0..=5` and `5..0`?
2. What does `_` mean in a `match`?
3. Which loop can give a value back, and with which word?

**Apply**

4. The classic: print the numbers from 1 to 15, but `Fizz` instead of each multiple of 3, `Buzz` for each multiple of 5, and `FizzBuzz` for both. Use `match` with a tuple `(n % 3, n % 5)`.
5. Print a triangle of `*` with 4 lines: 1, 2, 3, 4 stars.
6. Find the smallest number above 100 that can be divided by 7 and by 11, with `loop` and `break`.

**Troubleshoot**

7. A loop should count down: `for n in 10..=1`. It prints nothing. Why?
8. `while tank < 100 { println!("filling"); }` never ends. What is missing?
9. A `match` with `limit => ...` as its first arm always takes this arm. `limit` is a variable that was defined before. Why?

**Design**

10. A program waits until a database answers. Which three things do you build in, and what does the program do in the end if nobody has answered?
11. You have a `match` over the seven states and take `_ => {}` for the last three. A colleague adds an eighth state. What happens, and what would have been better?
12. When do you prefer `for` over the elements to `for` over the positions? Name a case in which you need the positions.

<details>
<summary>Solutions</summary>

1. 5, 6 and 0.
2. Everything that no arm above has taken.
3. `loop`, with `break value`.
4. and 5. and 6.

   ```rust
   fn main() {
       for n in 1..=15 {
           match (n % 3, n % 5) {
               (0, 0) => print!("FizzBuzz "),
               (0, _) => print!("Fizz "),
               (_, 0) => print!("Buzz "),
               _ => print!("{n} "),
           }
       }
       println!();

       for line in 1..=4 {
           for _ in 0..line {
               print!("*");
           }
           println!();
       }

       let mut n = 101;
       let found = loop {
           if n % 7 == 0 && n % 11 == 0 {
               break n;
           }
           n += 1;
       };
       println!("{found}");
   }
   ```

   ```text
   1 2 Fizz 4 Buzz Fizz 7 8 Fizz Buzz 11 Fizz 13 14 FizzBuzz 
   *
   **
   ***
   ****
   154
   ```

7. A range with a start above its end is empty. Write `(1..=10).rev()`.
8. Nothing in the block changes `tank`.
9. A name in a pattern is a new variable and fits everything. Use a guard, `x if x == limit`, or a `const`.
10. A limit for the tries, a pause that grows, a line in the log at each failure. In the end: an error message and an exit code other than 0, so that the one who started the program notices it.
11. The new state falls silently into `_`, and nobody notices it. If all states are named, the compiler reports each place that has to be thought about. Use `_` only if you really mean "all others, now and in the future".
12. Nearly always. You need positions, for example, to compare each element with its neighbour, or to change two lists at the same place.

</details>

## Break-fix scenario

Time limit: 15 minutes. `./05-decisions-and-loops/break.sh`, then `~/rust-labs/05-decisions-and-loops-broken`.

**Three messages:** "The last drink is missing in the list." "A guest with 5 stamps gets nothing, but the card says: from 5 on, a cookie." "And on Sundays, the program hangs." (To stop it, press Ctrl+C.)

<details>
<summary>Solution</summary>

1. The missing drink: `for i in 0..DRINKS.len() - 1`. The author thought that `..` includes its end. Best repair: go over the elements themselves, `for drink in DRINKS`.
2. The stamps: `6..=9 => "cookie"`. The card says "from 5 on". So `5..=9`. The 5 had fallen into `_`, and because of `_`, the compiler had no reason to complain.
3. The hanging: in the `while` loop, `continue` stands **before** `day += 1`. On Sunday (day 7), the round is skipped, and so is the line that would go on to the next day. With `for day in 1..=7`, this mistake cannot happen at all.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What is the last number of `for n in 1..10`? Type it.
= 9
! The end is not included. With `1..=10` it would be 10.

? A `match` over a `u8` has arms for 0, 1 and 2, and nothing else. What happens?
- For other values, nothing is done
+ It does not compile
- It panics for other values
! `non-exhaustive patterns`. Every value needs an answer.

? Which sign fits everything in a pattern? Type it.
= _
! It throws the value away. A name would keep it.

? Which loop is right for "each element of an array"?
+ `for`
- `while`
- `loop`
! No position, no mistake at the end.

? What does `continue` do?
- It ends the loop
+ It goes on with the next round
- It starts the loop from the beginning
! `break` ends it.

? `let x = loop { break 7; };` What is `x`?
= 7
! `break` can give the loop a value.

? How do you leave two nested loops at once?
- With two `break` in one line
- With `return 2`
+ With a label, such as `break 'outer`
! A plain `break` leaves only the inner loop.

? Which pattern means 3, 4 or 5?
+ `3..=5`
- `3..5`
- `3 & 5`
! `3..5` is only 3 and 4. `3 | 4 | 5` would also be right.

? `if count { ... }`, where `count` is an `i32`. What happens?
- It is true if count is not 0
- It is always true
+ It does not compile
! Rust wants a real `bool`: `count != 0`.

? What is missing in a good loop that waits for a service, if it only has a pause?
- A second pause
+ A limit for the number of tries or the time
- A `continue`
! Otherwise it waits for ever if the service never comes.
```

## Common mistakes

- **Off by one:** `..` instead of `..=`, or `<` instead of `<=`. Test the first and the last value.
- **`_ =>` out of laziness.** It switches off the best helper that you have.
- **A `while` with a counter by hand,** where a `for` would do.
- **`continue` before the line that changes the counter.**
- **`5..1` for counting down.** Use `.rev()`.
- **A semicolon after an arm's block** or missing commas between arms. `cargo fmt` shows quickly where the structure breaks.

## In production

- **Every loop that waits needs a limit,** and in the log should stand how often it has tried. Kubernetes waits between restarts of a container with the same growing pause, up to five minutes (`CrashLoopBackOff`).
- **A little chance in the pause** (*jitter*): if a thousand clients have lost the connection at the same moment, they also come back at the same moment, again and again. If each waits for a random piece longer, the wave becomes flat.
- **Loops over data from outside** need an upper limit, too. "Do this for each element" is harmless with 10 elements and an outage with 10 million.
- **State machines with `match`:** the states of an order, a connection, a deployment. Whoever adds a state gets a list of all places from the compiler. In large projects, this is worth more than many tests.

## The same idea in other languages

| | Rust | Python | Go |
| --- | --- | --- | --- |
| Blocks | `{ }` | Four spaces | `{ }` |
| 0 as a condition | Error | Counts as false | Error |
| Loops | `for`, `while`, `loop` | `for`, `while` | Only `for`, in several forms |
| Numbers 0 to 4 | `0..5` | `range(5)` | `range 5` |
| Many cases | `match`, must be complete | `match`, may have holes | `switch`, may have holes |
| Value of a decision | `let x = if a { 1 } else { 2 };` | `x = 1 if a else 2` | Not possible |

See also [Decisions and loops](/programming/python/05-decisions-and-loops/) in the Python course.

## Oral questions

1. *What does "match must be exhaustive" mean, and what is it good for?* Strong answer: every value needs an arm; new cases are found by the compiler; why `_` weakens this. ([match](#match-every-case-gets-an-answer))
2. *`for`, `while`, `loop`: when do you use which?* ([The basics first](#repeat-until-i-say-stop-loop))
3. *Why is `for x in list` better than `for i in 0..list.len()`?* ([Elements with their number](#elements-with-their-number))
4. *How do you build a loop that waits for a service?* Strong answer: limit, pause, growing pause, clear failure in the end. ([Wait and try again](#wait-and-try-again))
5. *What are `if let` and `let else` for?* ([if let and let else](#if-let-and-let-else))

## Cheat sheet

| Want | Write |
| --- | --- |
| Decide | `if a { } else if b { } else { }` |
| Many cases | `match x { 0 => ..., 1 \| 2 => ..., 3..=9 => ..., _ => ... }` |
| With a condition | `n if n % 2 == 0 => ...` |
| Keep the value | `n @ 1..=9 => ...` |
| Only one pattern | `if let Some(x) = value { }` |
| Or leave | `let Some(x) = value else { return; };` |
| 0 to 9, 0 to 10 | `for i in 0..10`, `for i in 0..=10` |
| Backwards, in steps | `(0..10).rev()`, `(0..10).step_by(2)` |
| With a number | `for (i, x) in list.iter().enumerate()` |
| Next round, end | `continue`, `break` |
| Outer loop | `'outer: for ...` and `break 'outer` |
| Value of a loop | `let x = loop { break 5; };` |

## Primary sources

- [The Rust Programming Language, chapter 3.5: control flow](https://doc.rust-lang.org/book/ch03-05-control-flow.html), [chapter 6.2: match](https://doc.rust-lang.org/book/ch06-02-match.html)
- [The Rust Reference: patterns](https://doc.rust-lang.org/reference/patterns.html)
- [AWS Builders' Library: timeouts, retries and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/)

```next
Your programs decide and repeat, and the compiler counts your cases. R.'s forgotten state 4 cannot happen to you.
All numbers still stand in the source code. A real machine must listen: a guest types something, and guests type the strangest things. What does your program do with "two cappuccinos plz"?
/programming/rust/06-input-and-programs/ | A complete small program
```
