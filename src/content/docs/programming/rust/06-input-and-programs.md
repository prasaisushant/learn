---
title: A complete small program
description: Read input, turn text into numbers without crashing, use arguments, exit codes and a first library, and build a till step by step.
sidebar:
  label: A complete small program
  order: 6
---

*Tested with Rust 1.100.1 (edition 2024) and rand 0.10. Time: about 90 minutes with the lab.*

```story
The first real test. Lena stands in front of the laptop with your new order program and types `two cappuccinos plz`.
The program panics. A page full of English text, with the word `unwrap` in it.
"I have broken it," says Lena, frightened. No. She has done exactly what guests do. **You** have broken it, when you believed that people type numbers if you ask for numbers.
```

```guess
? Your program asks: "How many cups?" Somebody types 3 and presses Enter. What arrives in your program?
- The number 3
- The text `3`
+ The text `3` and a line break
! From outside comes always **text**, never a number. And the Enter key is a character, too. Both facts will cost you ten minutes once in your life. With this page, only today.
```

## The basics first

```bash
cargo new till -q
cd till
```

### Read a line

```rust
use std::io;

fn main() {
    println!("What would you like?");
    let mut line = String::new();
    io::stdin().read_line(&mut line).unwrap();
    println!("You typed: {line:?}");
}
```

Start it with `cargo run -q`, type `Latte` and press Enter. Here, we let `echo` do the typing, so that you can see the result on this page:

```bash
echo "Latte" | cargo run -q
```

```text
What would you like?
You typed: "Latte\n"
```

Line by line:

1. `use std::io;` brings the part `io` (input and output) of the standard library.
2. `String::new()` makes an empty text that can **grow**. A `String` is different from the fixed texts in quotes, which are `&str`. It must be `mut`, because it will be filled.
3. `io::stdin()` is the standard input, usually the keyboard. (The three pipes of each program: [the shell](/linux/01-shell/).)
4. `.read_line(&mut line)` waits for a line and puts it into `line`. The `&mut` means: "I lend you my text, and you may change it". Lending is the great subject of stage 2. Today, take it as a fixed form.
5. `.unwrap()`: if reading fails, panic. We will improve on this.

In the output, you see the `\n` at the end of the text: the Enter key. `trim()` cuts it off, together with all spaces at both ends.

### Text to number, without a crash

You know `parse().unwrap()`. This is the place where Lena's program died. `parse` gives an answer in one of two forms:

```rust
fn main() {
    println!("{:?}", "3".parse::<u32>());
    println!("{:?}", "two".parse::<u32>());
    println!("{:?}", "".parse::<u32>());
    println!("{:?}", "-3".parse::<u32>());
    println!("{:?}", "99999999999".parse::<u32>());
    println!("{:?}", "3\n".parse::<u32>());
}
```

```text
Ok(3)
Err(ParseIntError { kind: InvalidDigit })
Err(ParseIntError { kind: Empty })
Err(ParseIntError { kind: InvalidDigit })
Err(ParseIntError { kind: PosOverflow })
Err(ParseIntError { kind: InvalidDigit })
```

```cards
yes | `Ok(3)` | It worked, and here is the number.
no | `Err(...)` | It did not work, and here is the reason.
```

This type is called `Result`. It is the way in which Rust says that something can fail. `unwrap` opens the box and panics if an `Err` is in it. With `match`, you can look into it in peace:

```rust
fn main() {
    for text in ["3", "two", "-1"] {
        match text.parse::<u32>() {
            Ok(cups) => println!("{cups} cups, coming up"),
            Err(reason) => println!("I do not understand {text:?}: {reason}"),
        }
    }
}
```

```text
3 cups, coming up
I do not understand "two": invalid digit found in string
I do not understand "-1": invalid digit found in string
```

Now a wrong input is no accident any more. It is simply the second case.

### Ask until it fits

Put both together with a `loop`, and you have the form that every program with questions needs:

```rust
use std::io;

fn main() {
    let cups = ask_number("How many cups?");
    println!("{cups} cups, that makes {} cents", cups * 350);
}

fn ask_number(question: &str) -> u32 {
    loop {
        println!("{question}");
        let mut line = String::new();
        io::stdin().read_line(&mut line).unwrap();
        match line.trim().parse() {
            Ok(number) => return number,
            Err(_) => println!("Please type a number, for example 2."),
        }
    }
}
```

```bash
printf 'two cappuccinos plz\n\n2\n' | cargo run -q
```

```text
How many cups?
Please type a number, for example 2.
How many cups?
Please type a number, for example 2.
How many cups?
2 cups, that makes 700 cents
```

(`printf` types three lines here: nonsense, an empty line, and 2.) `parse()` needs no type this time: the function gives back a `u32`, so the compiler knows what is wanted.

:::tip[First visit?]
Read on up to [Cut a line into parts](#cut-a-line-into-parts), then [Errors belong to the other exit](#errors-belong-to-the-other-exit), and do the [lab](#demo-lab). With this, you can already write useful small programs. Arguments, exit codes and libraries are important as soon as you write tools for the shell. Come back for them.
:::

## Why this matters

A company had a small tool that deleted old customer data. It asked for the number of days: "Delete everything older than how many days?" An admin pressed Enter by mistake. The author had written: if the input is not a number, take 0. **Everything** is older than 0 days.

What a program does with a wrong input is not a detail for later. It is half of the program. A crash would have been better here than a "practical" default value.

## Objectives

After this page you can:

- read lines from the standard input, one or all
- turn text into numbers and treat both results
- read arguments from the command line
- report errors on the right exit and with the right exit code
- add a library from crates.io and use it
- build a program in small steps, each of which runs

## Prerequisites

- [Decisions and loops](/programming/rust/05-decisions-and-loops/) and all pages before it
- [The shell](/linux/01-shell/): pipes, exit codes

## Mental model

```mermaid
flowchart LR
  I["Input<br/>always text"] --> C{"check<br/>parse"}
  C -->|Ok| W["Work<br/>numbers, own types"]
  C -->|Err| E["Message for people<br/>stderr, exit code"]
  W --> O["Output<br/>stdout"]
```

A program is like a kitchen with a **door for deliveries**. At the door, every box is opened and checked. What is bad goes back at once. Inside, nobody checks again, because inside there is only good food. If you check at the door, the rest of the program becomes simple.

## In depth

### Read all lines

Many tools read until there is nothing more:

```rust
use std::io;

fn main() {
    let mut total = 0;
    let mut bad = 0;
    for line in io::stdin().lines() {
        let line = line.unwrap();
        match line.trim().parse::<u32>() {
            Ok(cups) => total += cups,
            Err(_) => bad += 1,
        }
    }
    println!("{total} cups, {bad} bad lines");
}
```

```bash
printf '12\n7\nhello\n30\n' | cargo run -q
```

```text
49 cups, 1 bad lines
```

- `io::stdin().lines()` gives one line after the other, **without** the line break.
- Each is a `Result`, because reading itself can fail (a broken disk, bytes that are no text). `line.unwrap()` opens it.
- At the keyboard, you end the input with **Ctrl+D** at the beginning of a line. It means "there is nothing more". `read_line` then gives `Ok(0)`, zero bytes read. If your loop does not look at this, it runs for ever at the end of a file. Our `ask_number` has this fault. We will repair it in the worked example.

### Cut a line into parts

```rust
fn main() {
    let line = "2 cappuccino  large";
    for word in line.split_whitespace() {
        println!("[{word}]");
    }

    let entry = "harbour;1240;open";
    let mut parts = entry.split(';');
    let branch = parts.next();
    let sales = parts.next();
    println!("{branch:?} {sales:?} {:?} {:?}", parts.next(), parts.next());

    if let Some((name, value)) = "max_cups=40".split_once('=') {
        println!("{name} is {value}");
    }
}
```

```text
[2]
[cappuccino]
[large]
Some("harbour") Some("1240") Some("open") None
max_cups is 40
```

- `split_whitespace()`: cut at spaces, however many there are.
- `split(';')`: cut at this sign. With `next()`, you take one part after the other, and `None` means that nothing is left.
- `split_once('=')`: cut at the first `=` only. `None` if there is none.

### Several values together: Vec

An array has a fixed length. If you do not know how many values will come, take a **`Vec`** (say "vector"), a list that grows:

```rust
fn main() {
    let mut orders = Vec::new();
    orders.push("Latte");
    orders.push("Tea");
    orders.push("Espresso");
    println!("{} orders, the first is {}", orders.len(), orders[0]);
    for order in &orders {
        println!("- {order}");
    }
    println!("{:?}", orders.pop());
    println!("{orders:?}");

    let prices = vec![220, 350, 280];
    println!("{prices:?}");
}
```

```text
3 orders, the first is Latte
- Latte
- Tea
- Espresso
Some("Espresso")
["Latte", "Tea"]
[220, 350, 280]
```

- `push` adds at the end, `pop` takes the last one away (`None` if the list is empty).
- `vec![...]` creates a list with content.
- `for order in &orders`: the `&` means "only look at them". Without it, the list would be used up by the loop. Why, you will learn in the page about [ownership](/programming/rust/08-ownership/). It is the reason why this course has a stage 2.

### Arguments

A tool for the shell does not ask. It gets what it needs at the start:

```rust
use std::env;

fn main() {
    let args: Vec<String> = env::args().collect();
    println!("{args:?}");
}
```

```bash
cargo run -q -- 3 latte "to go"
```

```text
["target/debug/till", "3", "latte", "to go"]
```

```boxes
title The shell cuts the line, and your program gets a list
row You type
seg till 3 latte "to go" | one line | gray
row args
seg target/debug/till | [0] the program | gray | 1.7
seg 3 | [1] a text! | blue
seg latte | [2] | blue
seg to go | [3] one argument | blue
```

- `env::args()` gives the arguments one after the other. `.collect()` gathers them. Into what? The type on the left says it: a `Vec<String>`, a list of texts.
- `args[0]` is the name of the program itself. Yours begin with `args[1]`.
- The shell has already cut the line and removed the quotation marks.
- `--` separates the arguments of Cargo from yours.

`args[1]` panics if there is none. Better: `args.get(1)` with `Some` or `None`, or a `match` on the whole list:

```rust
use std::env;

fn main() {
    let args: Vec<String> = env::args().skip(1).collect();
    match args.as_slice() {
        [] => println!("Usage: till <cups> <drink>"),
        [cups] => println!("{cups} of what?"),
        [cups, drink] => println!("{cups} x {drink}"),
        [_, _, rest @ ..] => println!("{} arguments too many", rest.len()),
    }
}
```

```bash
cargo run -q
cargo run -q -- 3
cargo run -q -- 3 latte
cargo run -q -- 3 latte to go
```

```text
Usage: till <cups> <drink>
3 of what?
3 x latte
2 arguments too many
```

`.skip(1)` leaves out the program name. The patterns in square brackets match lists of a certain length. `rest @ ..` is "all the others". (`as_slice()` gives a view of the list on which this works. The page about slices explains it.)

Large tools use the library `clap` for this. It has its own page.

### Errors belong to the other exit

A good tool writes results to the standard output, messages for people to the error output, and gives an exit code:

```rust
use std::env;
use std::process::ExitCode;

const PRICE: u32 = 350;

fn main() -> ExitCode {
    let Some(text) = env::args().nth(1) else {
        eprintln!("usage: till <cups>");
        return ExitCode::from(2);
    };
    let Ok(cups) = text.parse::<u32>() else {
        eprintln!("till: {text:?} is not a number of cups");
        return ExitCode::from(1);
    };
    println!("{}", cups * PRICE);
    ExitCode::SUCCESS
}
```

```bash
cargo build -q
./target/debug/till 3; echo "exit code $?"
./target/debug/till three; echo "exit code $?"
./target/debug/till 2> /dev/null; echo "exit code $?"
```

```text
1050
exit code 0
till: "three" is not a number of cups
exit code 1
exit code 2
```

- `main` may give back an `ExitCode`. 0 is success. Usual is 1 for "failed" and 2 for "called in a wrong way".
- `eprintln!` writes to the error output. In the third call, `2> /dev/null` throws it away, and nothing of it remains in the result.
- `.nth(1)` takes the element number 1.
- Two times `let ... else`: first the problems, then the normal way. This is the form of the kitchen door.

Now the tool fits into a pipe, a script or a CI job.

### Your first library

Rust's standard library is small on purpose. It has, for example, no random numbers. For that there are **crates**, libraries of other people, on [crates.io](https://crates.io):

```bash
cargo add rand -q
grep -A2 dependencies Cargo.toml
```

```text
[dependencies]
rand = "0.10.5"
```

`cargo add` writes the name and the version into `Cargo.toml`. (`-q`: without the list of details. `grep -A2` shows the line found and two lines **a**fter it.) At the next build, Cargo fetches it, and everything that it needs itself, from the internet.

```rust
use rand::RngExt;

fn main() {
    let mut rng = rand::rng();
    let lucky = rng.random_range(1..=6);
    println!("Lucky number of the hour: {lucky}");
}
```

```text title="Example run"
Lucky number of the hour: 5
```

Three names in this program are new:

- **`rand::rng()`** gives you a *generator*, a machine that makes one random number after the other. It changes with each number, so it must be `mut`.
- **`random_range(1..=6)`** takes the next number, somewhere in this range.
- **`use rand::RngExt;`** switches on this ability for the generator. Without the line, the compiler says that it doesn't know `random_range`, and proposes exactly this `use`. Why abilities have to be switched on: [Traits](/programming/rust/17-traits/).

`"0.10.5"` does not mean "exactly this version". It means "0.10.5 or newer, as long as it is compatible", so everything below 0.11. `Cargo.lock` notes what was really taken.

If a library is in `Cargo.toml` but no longer used, new versions of Cargo warn you: ``unused dependency `rand` ``. The till does not need it, so take it out again:

```bash
cargo remove rand -q
```

:::caution[Foreign code runs on your computer]
A library can do everything that your program can do, and even while building. Before you add one, look at its page: who maintains it, how many people use it, how many other crates does it bring? `cargo tree` shows the whole family. Beware of typing mistakes in the name. More about this in the page about tools.
:::

## Worked example

A till for the counter: Lena types orders, line by line, until `done`. Then comes the receipt. We build it in four steps, and after **each** step, the program runs. This is the real subject of this example.

**Step 1: read lines until the end.** Still without any sense:

```rust
use std::io;

fn main() {
    for line in io::stdin().lines() {
        let line = line.unwrap();
        let line = line.trim();
        if line == "done" {
            break;
        }
        println!("got {line:?}");
    }
}
```

```bash
printf '2 latte\ndone\n' | cargo run -q
```

```text
got "2 latte"
```

It works. And because `lines()` also ends at the end of the input, the fault of `ask_number` cannot happen.

**Step 2: a price for each drink.** A function of its own, so that it can be checked alone:

```rust norun
fn price(drink: &str) -> Option<u32> {
    match drink {
        "espresso" => Some(220),
        "latte" => Some(420),
        "tea" => Some(280),
        _ => None,
    }
}
```

`Option<u32>` means: "a `u32` or nothing". For an unknown drink, there is no price. 0 would be a lie that gives away coffee.

**Step 3: understand one line.** It can go wrong in three ways: not two words, no number, an unknown drink. We collect the three in one function that gives a `Result`: either the price of the line, or a text for Lena.

```rust norun
fn read_order(line: &str) -> Result<u32, String> {
    let Some((count, drink)) = line.split_once(' ') else {
        return Err(String::from("please type: <number> <drink>"));
    };
    let Ok(count) = count.parse::<u32>() else {
        return Err(format!("{count:?} is not a number"));
    };
    let Some(cents) = price(drink.trim()) else {
        return Err(format!("we have no {drink:?}"));
    };
    match count.checked_mul(cents) {
        Some(total) => Ok(total),
        None => Err(String::from("that is a lot of coffee")),
    }
}
```

`Result<u32, String>` reads: "good case a `u32`, bad case a `String`". Each problem leaves the function early. The last lines are the normal case.

**Step 4: put it together.**

```rust
use std::io;

fn main() {
    let mut total = 0;
    for line in io::stdin().lines() {
        let line = line.unwrap();
        let line = line.trim();
        match line {
            "" => continue,
            "done" => break,
            _ => {}
        }
        match read_order(line) {
            Ok(cents) => {
                println!("{line:<20}{:>8}", money(cents));
                total += cents;
            }
            Err(problem) => println!("  ? {problem}"),
        }
    }
    println!("{:<20}{:>8}", "Total", money(total));
}

fn read_order(line: &str) -> Result<u32, String> {
    let Some((count, drink)) = line.split_once(' ') else {
        return Err(String::from("please type: <number> <drink>"));
    };
    let Ok(count) = count.parse::<u32>() else {
        return Err(format!("{count:?} is not a number"));
    };
    let Some(cents) = price(drink.trim()) else {
        return Err(format!("we have no {drink:?}"));
    };
    match count.checked_mul(cents) {
        Some(total) => Ok(total),
        None => Err(String::from("that is a lot of coffee")),
    }
}

fn price(drink: &str) -> Option<u32> {
    match drink {
        "espresso" => Some(220),
        "latte" => Some(420),
        "tea" => Some(280),
        _ => None,
    }
}

fn money(cents: u32) -> String {
    format!("{}.{:02}", cents / 100, cents % 100)
}
```

```bash
printf '2 latte\ntwo cappuccinos plz\n1 espreso\n\ntea\n4000000000 tea\n3 tea\ndone\n' | cargo run -q
```

```text
2 latte                 8.40
  ? "two" is not a number
  ? we have no "espreso"
  ? please type: <number> <drink>
  ? that is a lot of coffee
3 tea                   8.40
Total                  16.80
```

```scene
title The way of one line through the till
l person 0,0.6 "Lena" "2 latte"
r eye 50,0.6 "read_order" "the kitchen door"
g yes 100,0 "Ok(840)" "to the sum"
e no 100,1.3 "Err(text)" "a message"
l -- r
r -- g
r -- e
step Lena types a line. `read_order` cuts it, reads the number and looks for the price. | l>r "2 latte" blue | hi r
step Everything fits: a price comes out, and `main` adds it. | r>g "840" green | hi g
step The next line is nonsense. The same function, the other exit. | l>r "two plz" blue ; r>e "not a number" red | hi e
step Nothing has crashed. Lena reads the message and types again. | e>r>l "try again" orange | hi l
```

Lena can type what she wants now. The program says what it did not understand, and goes on.

**What you should remember:** a large program is not written. It grows, from one that runs to the next one that runs. If something breaks, it was in the last ten lines.

## Demo lab

1. `./06-input-and-programs/setup.sh`, then `cd ~/rust-labs/06-input-and-programs`.
2. You write a tool that reads the evening reports of the branches from the standard input, `branch;cups;cents` in each line, and prints the sum. `TASK.md` has the details. `input.txt` is a real evening, with real mistakes in it.
3. Look at the input first: `cat input.txt`. How many lines are wrong, and in how many different ways? Always look at the data before you write the program.
4. Build in steps: print all lines, then cut them into parts, then numbers, then the sum, last the bad lines. After each step: `cargo run -q < input.txt`. (`<` lets the file do the typing.)
5. Bad lines go to the **error output**, with their line number. Check that they do: `cargo run -q < input.txt 2> /dev/null` must show only the result.
6. `cargo run -q < input.txt 2>&1 | diff - expected.txt && echo "Same!"` (`2>&1` puts both outputs together for the comparison.)
7. What does your program do with an empty input? `cargo run -q < /dev/null`
8. `./06-input-and-programs/teardown.sh`

## Exercises

**Recall**

1. What are the two forms of a `Result`, and what are those of an `Option`?
2. Why does `"3\n".parse::<u32>()` fail, and what helps?
3. What belongs to the standard output, what to the error output?

**Apply**

4. Write a program that reads lines and prints each with its number and its length.
5. Write a tool `add` that adds all its arguments: `add 3 4 5` prints 12. If one is not a number, it names it and ends with the exit code 1.
6. Write the guessing game: the program thinks of a number from 1 to 100 (`rand`), you guess, and it answers "higher" or "lower" until you have it.

**Troubleshoot**

7. A program with `read_line` in a loop reads the second input as `"3\n5\n"`. What was forgotten?
8. Your tool prints a wrong usage message in the middle of a file when somebody writes `tool > result.txt`. What is wrong?
9. `index out of bounds: the len is 1 but the index is 1` in a line with `args[1]`. What has the user done?

**Design**

10. Your tool gets a file with 10,000 lines, and line 7,000 is broken. Should it stop, skip the line, or collect all mistakes? What does it depend on?
11. When is a default value for a missing input a good idea, and when is it dangerous?
12. A colleague wants to add a library with 60 further dependencies in order to make a text red. What do you ask?

<details>
<summary>Solutions</summary>

1. `Ok(value)` and `Err(reason)`; `Some(value)` and `None`.
2. The line break does not belong to a number. `trim()` first.
3. Results to the standard output, messages and progress to the error output.
4. ```rust
   use std::io;

   fn main() {
       for (i, line) in io::stdin().lines().enumerate() {
           let line = line.unwrap();
           println!("{} ({}): {line}", i + 1, line.len());
       }
   }
   ```

   ```bash
   printf 'Latte\nTea\n' | cargo run -q
   ```

   ```text
   1 (5): Latte
   2 (3): Tea
   ```

5. ```rust
   use std::process::ExitCode;

   fn main() -> ExitCode {
       let mut sum: i64 = 0;
       for text in std::env::args().skip(1) {
           match text.parse::<i64>() {
               Ok(n) => sum += n,
               Err(reason) => {
                   eprintln!("add: {text:?}: {reason}");
                   return ExitCode::from(1);
               }
           }
       }
       println!("{sum}");
       ExitCode::SUCCESS
   }
   ```

   ```bash
   cargo run -q -- 3 4 5
   cargo run -q -- 3 four
   ```

   ```text
   12
   add: "four": invalid digit found in string
   ```

6. First add the library:

   ```bash
   cargo add rand -q
   ```

   ```rust
   use rand::RngExt;
   use std::io;

   fn main() {
       let secret = rand::rng().random_range(1..=100);
       println!("I think of a number from 1 to 100.");
       for line in io::stdin().lines() {
           let line = line.unwrap();
           let Ok(guess) = line.trim().parse::<u32>() else {
               println!("A number, please.");
               continue;
           };
           if guess < secret {
               println!("higher");
           } else if guess > secret {
               println!("lower");
           } else {
               println!("Yes!");
               break;
           }
       }
   }
   ```

   Do you find it in at most 7 tries? It is always possible: ask for the middle each time.

7. `read_line` **adds** to the text. Create a new `String` in each round, or empty it with `line.clear()`.
8. It is printed with `println!`. Use `eprintln!`.
9. Started the program without an argument. Use `args.get(1)`.
10. For money or a migration: stop, or check everything first and change nothing if there are mistakes. For statistics: skip and report how many. In every case: say it. Silently skipping is the only wrong answer.
11. Good if the value is harmless and is printed ("no port given, using 8080"). Dangerous if something is deleted, paid or sent. There, ask or stop.
12. What does it really save? Two short sequences of characters are enough for red text. Each dependency is code that you must trust and update.

</details>

## Break-fix scenario

Time limit: 15 minutes. `./06-input-and-programs/break.sh`, then `~/rust-labs/06-input-and-programs-broken`. The input is in `input.txt`: `cargo run -q < input.txt`.

**The message:** "The average temperature is always too low, and sometimes the program crashes. I can only see it in the branch by the harbour, where the sensor has a bad cable."

<details>
<summary>Solution</summary>

1. `cat input.txt` first. Between the numbers, there are lines such as `ERR` and an empty line.
2. In the code stands `line.trim().parse().unwrap_or(0)`. `unwrap_or(0)` means "if it fails, take 0". So each fault of the cable counts as 0 degrees, and the average falls. This is the practical default value of the story with the deleted data. Repair: `match`, and count only the good ones.
3. The number of values is counted for **every** line. It must be counted only for good ones.
4. The crash: if there is not a single line, `sum / count` divides by zero. Test it with an empty input: `cargo run -q < /dev/null`. And after repair 3, it also happens if all lines are bad: `echo ERR | cargo run -q`. Ask first: `if count == 0`, then print `no data`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What kind of value comes from the keyboard?
- A number, if a number was typed
+ Always a text
- A `char`
! You turn it into a number yourself, with `parse`.

? Which method removes the line break and spaces at both ends? Type its name.
~ trim
~ trim()
~ .trim()
! `line.trim()` gives a view without them.

? What does `"abc".parse::<u32>()` give?
- 0
- A panic
+ An `Err` with the reason
! The panic comes only if you call `unwrap` on it.

? How do you type "end of input" at the keyboard in Linux?
+ Ctrl+D
- Ctrl+C
- Enter
! Ctrl+C kills the program.

? Which macro prints to the error output? Type it with the exclamation mark.
~ eprintln!
~ eprint!
! So the messages do not get into the results.

? Which exit code means success?
= 0
! Everything else means a problem.

? `cargo run -q -- 3 latte`. What is the job of the `--`?
- It is a comment
+ It separates Cargo's options from the arguments of your program
- It makes the program quiet
! What stands behind it goes to your program.

? Which type is a list that can grow?
- An array
- A tuple
+ `Vec`
! `push` adds a value at the end.

? What does `Option<u32>` mean?
+ A `u32`, or nothing
- A `u32` that may change
- Several `u32`
! `Some(5)` or `None`.

? Which command adds a library to your project? Two words before the name.
= cargo add
! It writes it into `Cargo.toml`.
```

## Common mistakes

- **`unwrap()` on input from outside.** People, files and networks give you nonsense. Always.
- **Forgetting `trim()`.**
- **`unwrap_or(0)` as a quick repair.** A false value is worse than none.
- **Never looking at the real data.** Use `head` and `wc -l` on it before you write the first line.
- **Writing 200 lines and then building for the first time.** Build after each small step.
- **Error messages without the input:** `not a number`. Which one? In which line? Write `line 7: "abc" is not a number`.

## In production

- **Check at the edge.** In a service, the edge is the HTTP handler. Inside, use types that can only hold good values. Stage 3 shows how.
- **Limits for input:** `read_line` reads until a line break comes. An attacker sends 10 gigabytes without one, and the memory is full. Servers limit the length of every line and every request.
- **Never print secrets in an error message.** "Password \"hunter2\" is wrong" stands in the log for years.
- **Exit codes are read by machines:** systemd, Kubernetes, CI and `&&` in the shell decide only by them. A tool that prints "ERROR" and ends with 0 has told everybody that all is well.

## The same idea in other languages

| | Rust | Python | Go |
| --- | --- | --- | --- |
| Read a line | `io::stdin().read_line(&mut line)` | `input()` | `bufio.Scanner` |
| Text to number | `"3".parse::<u32>()` gives a `Result` | `int("3")` | `strconv.Atoi("3")` gives a value and an error |
| If it fails | A value that you must look at | An exception flies up | A second value that you should look at |
| Arguments | `std::env::args()` | `sys.argv` | `os.Args` |
| Add a library | `cargo add NAME` | `uv add NAME` or `pip install NAME` | `go get NAME` |

The large difference: in Python, you do not see from `int(text)` that it can fail. In Rust, the type tells you.

## Oral questions

1. *What can go wrong between the keyboard and the number in your program?* Strong answer: reading fails, end of input, line break, not a number, too large, negative. ([Text to number](#text-to-number-without-a-crash))
2. *Why two outputs and an exit code?* ([Errors belong to the other exit](#errors-belong-to-the-other-exit))
3. *When is `unwrap` all right?* Strong answer: in experiments and tests, or if it really cannot fail and a comment says why. Never on input. ([Common mistakes](#common-mistakes))
4. *How do you decide whether you use a library?* ([Your first library](#your-first-library))
5. *How do you begin a new program?* Strong answer: look at the data, the smallest thing that runs, small steps, a function for each decision. ([Worked example](#worked-example))

## Cheat sheet

| Want | Write |
| --- | --- |
| Read one line | `let mut s = String::new(); io::stdin().read_line(&mut s).unwrap();` |
| All lines | `for line in io::stdin().lines() { let line = line.unwrap(); }` |
| Clean and convert | `s.trim().parse::<u32>()` |
| Both cases | `match r { Ok(n) => ..., Err(e) => ... }` |
| Or leave | `let Ok(n) = r else { return; };` |
| Arguments | `env::args().skip(1)` |
| Error output | `eprintln!("tool: {problem}")` |
| Exit code | `fn main() -> ExitCode`, `ExitCode::from(1)` |
| List | `Vec::new()`, `vec![1, 2]`, `push`, `pop`, `len` |
| Cut | `split_whitespace()`, `split(';')`, `split_once('=')` |
| Library | `cargo add rand`, `cargo tree` |

## Primary sources

- [The Rust Programming Language, chapter 2: a guessing game](https://doc.rust-lang.org/book/ch02-00-guessing-game-tutorial.html)
- [Standard library: `std::io::Stdin`](https://doc.rust-lang.org/std/io/struct.Stdin.html), [`str::parse`](https://doc.rust-lang.org/std/primitive.str.html#method.parse), [`ExitCode`](https://doc.rust-lang.org/std/process/struct.ExitCode.html)
- [The Cargo Book: specifying dependencies](https://doc.rust-lang.org/cargo/reference/specifying-dependencies.html)

```next
You can write a complete tool: it reads, checks, calculates, reports, and it does not fall over when a person types like a person. Stage 1 is finished.
Three times, you met a strange little sign and had to believe us: `.contains(&6)`, `&mut line`, `for order in &orders`. It is the door to the idea that makes Rust different from every other language, and to Bruna's third fault, the Tuesday on which she simply stops.
/programming/rust/07-stack-and-heap/ | Stack and heap
```
