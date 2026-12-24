---
title: Testing
description: Unit, integration and documentation tests, good test design, test doubles, property tests, fuzzing, coverage and flaky tests.
sidebar:
  label: Testing
  order: 24
---

*Tested with Rust 1.100.1 (edition 2024), proptest 1 and cargo-fuzz 0.13. Time: about 90 minutes with the lab.*

```story
Lena changes one line in the price calculation. Then she clicks through the program: Latte, right. Tea, right. Ten cups, right. An hour. She publishes it.
On Saturday, a wedding party orders 48 cups. The bill says 0.00. Mira laughs, but only for a short time.
"You have tested 3 of 43 cases", says Zoë. "And tomorrow, after the next change, you'd have to do it all again." She puts a small bell on the counter. "A test is a bell. You build it once, and it rings for ever."
```

```guess
? A test writes a random list of numbers, sorts it, and checks the result, 256 times with other values. What can such a test find that ten tests by hand do not find?
- Nothing, it is only more of the same
+ Cases that nobody thought of: empty lists, equal numbers, the largest number of the type
- Only errors in the sorting of the standard library
! You write down **what must always be true**, and the computer looks for a counterexample. When it finds one, it makes it as small as possible. You will see it find a real mistake in a moment.
```

## The basics first

### A bell for each promise

You have seen this form on the page about traits:

```bash
cargo new --lib till -q
cd till
```

```rust title="src/lib.rs"
/// Price in cents. From 10 cups on, there is 10 % off.
pub fn total(cups: u32, cents: u32) -> u32 {
    let sum = cups * cents;
    if cups >= 10 { sum * 90 / 100 } else { sum }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn small_orders_cost_the_full_price() {
        assert_eq!(total(2, 420), 840);
    }

    #[test]
    fn from_ten_cups_on_there_is_a_discount() {
        assert_eq!(total(9, 100), 900);
        assert_eq!(total(10, 100), 900);
    }
}
```

```bash
cargo test
```

```text title="Example run"
   Compiling till v0.1.0 (/home/mira/rust/till)
    Finished `test` profile [unoptimized + debuginfo] target(s) in 0.44s
     Running unittests src/lib.rs (target/debug/build/till/04b635bb21785975/out/till-04b635bb21785975)

running 2 tests
test tests::from_ten_cups_on_there_is_a_discount ... ok
test tests::small_orders_cost_the_full_price ... ok

test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s

   Doc-tests till

running 0 tests

test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
```

How to read this:

1. `running 2 tests`: these two functions had `#[test]` above them.
2. `test tests::small_orders... ok`: the path of the function and its result.
3. `test result: ok. 2 passed; 0 failed; ...`: the summary. `ignored` are tests that you switched off, and `filtered out` those that you did not select.
4. `Doc-tests till`: a second run for examples in the documentation. More about it below.

### When the bell rings

Let us break something on purpose. Somebody "simplifies" `>=` to `>`:

```bash
sed -i 's/cups >= 10/cups > 10/' src/lib.rs
cargo test -q
sed -i 's/cups > 10/cups >= 10/' src/lib.rs
```

```text

running 2 tests
. 1/2
tests::from_ten_cups_on_there_is_a_discount --- FAILED

failures:

---- tests::from_ten_cups_on_there_is_a_discount stdout ----

thread 'tests::from_ten_cups_on_there_is_a_discount' (744) panicked at src/lib.rs:19:9:
assertion `left == right` failed
  left: 1000
 right: 900
note: run with `RUST_BACKTRACE=1` environment variable to display a backtrace


failures:
    tests::from_ten_cups_on_there_is_a_discount

test result: FAILED. 1 passed; 1 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s

error: test failed, to rerun pass `--lib`
```

The message contains everything you need: the name of the test (so give it a **sentence** as a name), the line, `left` (what came out), and `right` (what was expected).

Always see a test fail **once**. A bell that nobody has ever heard may be broken.

### The shape of a good test

```rust title="src/lib.rs"
/// Price in cents. From 10 cups on, there is 10 % off.
pub fn total(cups: u32, cents: u32) -> u32 {
    let sum = cups * cents;
    if cups >= 10 { sum * 90 / 100 } else { sum }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_wedding_pays() {
        // Arrange: what is given?
        let guests = 48;
        let price = 450;

        // Act: the one thing that is tested.
        let bill = total(guests, price);

        // Assert: what must be true?
        assert_eq!(bill, 19_440, "48 cups with 10 % off");
    }

    #[test]
    fn table_of_borders() {
        for (cups, expected) in [(0, 0), (1, 100), (9, 900), (10, 900), (11, 990)] {
            assert_eq!(total(cups, 100), expected, "for {cups} cups");
        }
    }
}
```

```bash
cargo test -q
```

```text

running 2 tests
..
test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s


running 0 tests

test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
```

- **Arrange, act, assert:** given, when, then. One test, one reason to fail.
- `assert_eq!` can have a text at the end, which appears with a failure. In a table such as the second test, it is necessary, else you don't know which row it was.
- Test the **borders**: 0, 1, the last one before, the first one after. That is where the mistakes live.

:::tip[First visit?]
`#[test]`, `assert_eq!`, tests at the borders: this is 80 percent of the benefit. Do the lab with it. Then come back for "Tests from outside" and for property tests, which are worth it.
:::

## Why this matters

On 1 August 2012, the trading company Knight Capital put a new program on its eight servers. On one of them, the old version had been forgotten, and a switch with a new meaning woke up code that had not been used for years. In 45 minutes, the program bought and sold shares for billions. The loss: about 460 million dollars, more than the company could bear.

No single test would have prevented everything. But each layer that you build on this page asks one question that nobody asked there: does the old behaviour still hold? What happens with an unknown value? Does the finished program do the same as the function in the test?

## Objectives

After this page you can:

- write tests for the good way, the borders and the errors
- choose between unit, integration and documentation tests
- select tests, see their output, and find slow ones
- make code testable, and use doubles instead of real services
- write property tests, and read a counterexample
- know when fuzzing is worth it
- judge coverage correctly, and repair tests that fail "sometimes"

## Prerequisites

- [Modules, crates and workspaces](/programming/rust/23-modules/)
- [Errors](/programming/rust/15-errors/), [Traits and generics](/programming/rust/17-traits/)

## Mental model

```scene
title Four nets, one below the other
a bell 50,0 "Compiler" "types, ownership"
b bell 50,1 "Unit tests" "one function, milliseconds"
c bell 50,2 "Integration tests" "the library or program from outside"
d bell 50,3 "Property tests, fuzzing" "values that nobody thought of"
u person 100,3 "Users" "the last net"
x bad 0,0 "Mistake" ""
x -- a
a -- b
b -- c
c -- d
d -- u
step Most mistakes are caught by the first net, for free: wrong types, forgotten cases, two writers. | x>a "type error" red | a
step What is right as a type can still be wrong as a calculation. The second net is fine-meshed and quick. | a>b "`>` instead of `>=`" red | b
step All parts are right, but they do not fit together. The third net uses the program as a stranger. | b>c "wrong exit code" red | c
step Something nobody thought of. The fourth net throws thousands of values. | c>d "an empty name" red | d
step What passes through here is found by a guest on a Saturday. | d>u "0.00" red | u
```

## In depth

### More than assert_eq

```rust title="src/lib.rs"
#[derive(Debug, PartialEq)]
pub enum OrderError {
    Empty,
    NotANumber(String),
}

/// Reads `3 Latte`.
pub fn parse(line: &str) -> Result<(u32, String), OrderError> {
    let (count, drink) = line.trim().split_once(' ').ok_or(OrderError::Empty)?;
    let count = count.parse().map_err(|_| OrderError::NotANumber(count.to_string()))?;
    Ok((count, drink.to_string()))
}

pub fn share(total: u32, guests: u32) -> u32 {
    assert!(guests > 0, "a bill needs at least one guest");
    total.div_ceil(guests)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_good_line() -> Result<(), OrderError> {
        let (count, drink) = parse("3 Latte")?;
        assert_eq!((count, drink.as_str()), (3, "Latte"));
        Ok(())
    }

    #[test]
    fn bad_lines_say_why() {
        assert_eq!(parse(""), Err(OrderError::Empty));
        assert_eq!(parse("x Latte"), Err(OrderError::NotANumber("x".into())));
        assert!(matches!(parse("-1 Tea"), Err(OrderError::NotANumber(_))));
    }

    #[test]
    #[should_panic(expected = "at least one guest")]
    fn nobody_cannot_pay() {
        share(100, 0);
    }

    #[test]
    #[ignore = "takes a minute, run it at night"]
    fn all_combinations() {
        for total in 0..5_000 {
            for guests in 1..5_000 {
                assert!(share(total, guests) * guests >= total);
            }
        }
    }
}
```

```bash
cargo test 2>&1 | grep '^test tests' | sort
```

```text
test tests::a_good_line ... ok
test tests::all_combinations ... ignored, takes a minute, run it at night
test tests::bad_lines_say_why ... ok
test tests::nobody_cannot_pay - should panic ... ok
```

| Tool | For |
| --- | --- |
| `assert!(condition)` | Something is true |
| `assert_eq!(a, b)`, `assert_ne!(a, b)` | Equal, not equal. Shows both values |
| `assert!(matches!(x, pattern))` | One certain variant, details unimportant |
| `-> Result<(), E>` and `?` | Tests with many steps that can fail |
| `#[should_panic(expected = "...")]` | The function must panic, and with this text |
| `#[ignore = "reason"]` | Runs only with `cargo test -- --ignored` |

For decimal numbers, do not use `assert_eq!`: `0.1 + 0.2` is not exactly `0.3`. Check the distance: `assert!((a - b).abs() < 1e-9)`.

### Running tests

| Command | Does |
| --- | --- |
| `cargo test` | All |
| `cargo test discount` | Only those with "discount" in their path |
| `cargo test -- --exact tests::a_good_line` | Exactly this one |
| `cargo test -- --show-output` | Also show the output of tests that pass |
| `cargo test -- --test-threads=1` | One after another |
| `cargo test --lib`, `--test cli`, `--doc` | Only one kind |
| `cargo test --release` | With the optimised program, for example for long tests |

What stands before `--` is for Cargo, what stands behind it is for the test program. Tests run **in parallel**, each in its own thread. So they must not share anything: no common file, no common port, no environment variable.

A popular replacement is `cargo nextest run` (install it with `cargo install cargo-nextest`): each test gets its own process, and the output is clearer.

### Tests from outside

Everything in the directory `tests/` is compiled as an **own crate** that uses your library like a stranger. It only sees what is `pub`:

```rust title="src/lib.rs"
/// Price in cents. From 10 cups on, there is 10 % off.
///
/// ```
/// assert_eq!(till::total(2, 420), 840);
/// assert_eq!(till::total(10, 420), 3780);
/// ```
pub fn total(cups: u32, cents: u32) -> u32 {
    let sum = cups * cents;
    if cups >= 10 { sum * 90 / 100 } else { sum }
}
```

```rust title="src/main.rs"
use std::process::ExitCode;

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let numbers: Result<Vec<u32>, _> = args.iter().map(|a| a.parse()).collect();
    match numbers.as_deref() {
        Ok([cups, cents]) => {
            println!("{}", till::total(*cups, *cents));
            ExitCode::SUCCESS
        }
        _ => {
            eprintln!("usage: till CUPS CENTS");
            ExitCode::from(2)
        }
    }
}
```

```rust title="tests/cli.rs"
use std::process::Command;

fn till(args: &[&str]) -> (i32, String, String) {
    let output = Command::new(env!("CARGO_BIN_EXE_till")).args(args).output().expect("starts");
    (
        output.status.code().expect("was not killed"),
        String::from_utf8_lossy(&output.stdout).to_string(),
        String::from_utf8_lossy(&output.stderr).to_string(),
    )
}

#[test]
fn prints_only_the_number() {
    assert_eq!(till(&["2", "420"]), (0, "840\n".into(), "".into()));
}

#[test]
fn wrong_use_goes_to_standard_error() {
    let (code, out, err) = till(&["two", "420"]);
    assert_eq!((code, out.as_str()), (2, ""));
    assert!(err.contains("usage"));
}
```

```bash
cargo test 2>&1 | grep -E '^(test .* ok|running [1-9]|   Doc)' | grep -v 'test result'
```

```text title="Example run"
running 2 tests
test prints_only_the_number ... ok
test wrong_use_goes_to_standard_error ... ok
   Doc-tests till
running 1 test
test src/lib.rs - total (line 3) ... ok
```

- `env!("CARGO_BIN_EXE_till")` is the path of the finished program. Cargo builds it before the test.
- So arguments, output and exit code are tested exactly as a shell sees them.
- Helpers for several test files go to `tests/common/mod.rs`. (A file directly in `tests/` would be taken as a test.)
- The third part comes from the comment above `total`: the example in the documentation was **compiled and run**. Examples in Rust documentation do not become outdated, because they would fail. In such an example, a line that begins with `# ` is executed, but not shown.

```tree
title Where the tests of one project live
folder till
  folder src
    file lib.rs | the code, `mod tests` below it, examples in `///` comments
    file main.rs | the program
  folder tests
    file cli.rs | starts the finished program like a stranger
    folder common
      file mod.rs | helpers for all files in tests
  folder fuzz | the targets of cargo-fuzz
```

| | Unit test | Integration test | Doc test |
| --- | --- | --- | --- |
| Where | `mod tests` in the same file | `tests/*.rs` | `///` comments |
| Sees private things | Yes | No | No |
| Answers | Is the calculation right? | Do the parts fit together? | Is the manual true? |
| Speed | Milliseconds | Somewhat slower, each file is a program | Slowest, use few |

### Code that can be tested

Not testable is what fetches its surroundings itself: the clock, the network, the environment. The cure is always the same: **hand it in from outside**.

```rust title="src/lib.rs"
use std::collections::HashMap;

pub trait PriceSource {
    fn cents(&self, drink: &str) -> Result<u32, String>;
}

pub fn bill(source: &impl PriceSource, drinks: &[&str]) -> Result<u32, String> {
    let mut sum = 0;
    for drink in drinks {
        sum += source.cents(drink).map_err(|e| format!("{drink}: {e}"))?;
    }
    Ok(sum)
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::RefCell;

    #[derive(Default)]
    struct Fake {
        prices: HashMap<&'static str, u32>,
        asked: RefCell<Vec<String>>,
    }

    impl PriceSource for Fake {
        fn cents(&self, drink: &str) -> Result<u32, String> {
            self.asked.borrow_mut().push(drink.to_string());
            self.prices.get(drink).copied().ok_or(String::from("no answer"))
        }
    }

    #[test]
    fn stops_at_the_first_problem() {
        let fake = Fake { prices: HashMap::from([("Tea", 280)]), ..Fake::default() };
        let result = bill(&fake, &["Tea", "Mocha", "Tea"]);
        assert_eq!(result, Err("Mocha: no answer".into()));
        assert_eq!(*fake.asked.borrow(), ["Tea", "Mocha"]);
    }
}
```

```bash
cargo test -q --lib
```

```text

running 1 test
.
test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
```

A double by hand (*fake*) is only a few lines, and you can switch on every error that the real service shows once a year. For large traits, the crate `mockall` writes such doubles by itself.

For **files**, use a real, temporary directory: the crate `tempfile` creates one and deletes it on `Drop`. For **databases**, take a real one in a container (stage 6). A double that behaves differently from the original gives you confidence that is not deserved.

### Property tests

Tests by hand ask: "is it right for **this** value?" A **property test** asks: "is it right for **all** values?" and tries hundreds.

```bash
cargo add --dev proptest -q
```

This function shortens a name for the small display. It has a mistake. Do you see it?

```rust title="src/lib.rs"
/// Shortens to at most `width` characters. Shortened names end with `.`
pub fn shorten(name: &str, width: usize) -> String {
    if name.len() <= width {
        return name.to_string();
    }
    name[..width - 1].to_string() + "."
}

#[cfg(test)]
mod tests {
    use super::*;
    use proptest::prelude::*;

    #[test]
    fn by_hand() {
        assert_eq!(shorten("Latte", 8), "Latte");
        assert_eq!(shorten("Cappuccino", 8), "Cappucc.");
    }

    proptest! {
        #[test]
        fn never_longer_than_the_display(name in ".*", width in 1usize..20) {
            prop_assert!(shorten(&name, width).chars().count() <= width);
        }
    }
}
```

```bash
cargo test -q --lib 2>&1 | grep -A 6 'Test failed'
```

```text title="Example run"
Test failed: end byte index 1 is not a char boundary; it is inside '𐀀' (bytes 0..4 of string).
minimal failing input: name = "𐀀𐀀", width = 2
	successes: 0
	local rejects: 0
	global rejects: 0
```

The test by hand passes. The property test finds in milliseconds: a cut in the middle of a character. The most valuable line is `minimal failing input`. Proptest had first found a long wild text, and then shortened it as long as the error stayed. What remains are two characters of four bytes each. (`grep -A 6` also shows the six lines after a hit.) This is called **shrinking**.

```boxes
title Shrinking: smaller and smaller, as long as the test still fails
row Found
seg `x7 Grüße 你好 %a` | width 17, fails | red | 5
row Try half
seg `ße 你好` | fails, too | red | 3
row Again
seg `你你` | width 2, fails | red | 1.4
row Again
seg `aa` | passes, so go back | green | 1
```

- `name in ".*"`: any text. The pattern is a regular expression. `width in 1usize..20`: any number in this range.
- The found case is saved in `proptest-regressions/`. Put it into Git: from now on, it is always tried first.

```rust title="src/lib.rs"
/// Shortens to at most `width` characters. Shortened names end with `.`
pub fn shorten(name: &str, width: usize) -> String {
    if name.chars().count() <= width {
        return name.to_string();
    }
    let mut text: String = name.chars().take(width.saturating_sub(1)).collect();
    text.push('.');
    text
}

#[cfg(test)]
mod tests {
    use super::*;
    use proptest::prelude::*;

    proptest! {
        #[test]
        fn never_longer_than_the_display(name in ".*", width in 1usize..20) {
            prop_assert!(shorten(&name, width).chars().count() <= width);
        }

        #[test]
        fn short_names_stay_as_they_are(name in "[a-zA-Zäöüß]{0,8}") {
            prop_assert_eq!(shorten(&name, 8), name);
        }
    }
}
```

```bash
cargo test -q --lib
```

```text

running 2 tests
..
test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.02s
```

How do you find properties? Four questions that nearly always help:

| Question | Example |
| --- | --- |
| **There and back:** is there an opposite? | `parse(print(x)) == x` |
| **Twice:** is the second time without effect? | `sort(sort(x)) == sort(x)` |
| **What always stays?** | After sorting, the same elements are there |
| **Is there a simple, slow version?** | `fast(x) == slow(x)`, also: new against old |

### Fuzzing: millions instead of hundreds

A **fuzzer** throws random bytes, too, but it **watches** which way the program takes. If an input reaches a new line of code, it is kept and changed further. So it digs itself deeper and deeper. It is the best tool for everything that reads foreign data: file formats, network protocols, parsers.

```bash norun
cargo install cargo-fuzz
cargo +nightly fuzz init
```

The function to be tested reads a tiny format: one byte for the length, then the text.

```rust norun
// src/lib.rs
pub fn name(data: &[u8]) -> Option<&str> {
    let length = *data.first()? as usize;
    std::str::from_utf8(&data[1..1 + length]).ok()
}

// fuzz/fuzz_targets/fuzz_target_1.rs
#![no_main]
use libfuzzer_sys::fuzz_target;

fuzz_target!(|data: &[u8]| {
    let _ = till::name(data);
});
```

```bash norun
cargo +nightly fuzz run fuzz_target_1
```

```text title="Example run"
thread '<unnamed>' (6911) panicked at src/lib.rs:3:30:
range end index 11 out of range for slice of length 1
...
Failing input:

	fuzz/artifacts/fuzz_target_1/crash-adc83b19e793491b1c6ea0fd8b46cd9f32e592fc

Output of `std::fmt::Debug`:

	[10]

Reproduce with:

	cargo fuzz run fuzz_target_1 fuzz/artifacts/fuzz_target_1/crash-adc83b19e793491b1c6ea0fd8b46cd9f32e592fc
```

Found in less than a second: a length byte that promises more than there is. In C, this would have been a read outside of the memory, the pattern of the *Heartbleed* bug of 2014. In Rust, it is a panic, which is better, but for a server still a failure. The repair is `data.get(1..1 + length)?`.

`fuzz/artifacts/` holds the input that triggered it. Make a normal test out of it.

### Coverage: what was never touched?

```bash norun
cargo install cargo-llvm-cov
cargo llvm-cov
```

```text title="Example run"
Filename    Regions  Missed Regions   Cover  Functions  Missed Functions  Executed  Lines  Missed Lines   Cover
--------------------------------------------------------------------------------------------------------------
lib.rs          138               3  97.83%         17                 1    94.12%     91             2  97.80%
main.rs          20               0 100.00%          1                 0   100.00%     14             0 100.00%
--------------------------------------------------------------------------------------------------------------
TOTAL           158               3  98.10%         18                 1    94.44%    105             2  98.10%
```

This is the solution of the lab of this page (with a few empty columns left out). The columns: how many regions (pieces of code), functions and lines there are, how many were **missed**, and the share that was executed. `cargo llvm-cov --html` colours the code.

Read it in the right direction. **Red lines are certain:** nobody has tested them. **Green lines say little:** they were executed, but perhaps nobody checked the result. A test without an `assert` gives 100 percent. So: use it to search for holes, and never as a target for a team.

`cargo-mutants` goes further: it breaks your code on purpose (`>=` to `>`) and looks whether a test notices.

### Tests that fail "sometimes"

A test that is red now and then is worse than none: after three weeks, nobody listens to the bell any more. The causes are nearly always the same:

```scene
title Two tests, one file
a gear 0,0 "Test A" "writes 3"
f file 50,0.6 "report.txt" "only one"
b gear 0,1.2 "Test B" "writes 7"
r question 100,0.6 "What does A read?" ""
a -- f
b -- f
f -- r
step Test A writes a 3 into the file. | a>f "3" blue | f
step At the same time, in another thread, test B writes a 7. | b>f "7" orange | f
step Test A reads, and gets the 7. Red! Tomorrow, B is a bit slower, and all is green. | f>r "7" red | r
```

| Cause | Cure |
| --- | --- |
| Order of a `HashMap` | Sort, or `BTreeMap` |
| `sleep(100ms)` and hoping | Wait for the event itself, with a time limit |
| The real clock | Hand the time in |
| Common file, port, environment variable | An own temporary directory. Port 0: the system picks a free one |
| Order of the tests | Each test builds its own world |
| Random values without a known start | Print the seed, and make it settable |

## Worked example

The harbour reports: "The program splits a bill among guests, and at the end, there are cents missing." `split(1000, 3)` gives 333 for each. 1 cent is gone.

**1. First a test that shows the mistake.** Before any repair. If it is green, you have not understood the problem.

**2. What must always be true?** (a) The sum of the parts is the total. (b) Nobody pays more than one cent more than somebody else. (c) There are as many parts as guests.

**3. Write these three sentences as properties.** Then the repair, until all are green.

```rust title="src/lib.rs"
/// Splits a bill. The first guests pay one cent more if it does not come out even.
pub fn split(total: u32, guests: u32) -> Vec<u32> {
    let Some(each) = total.checked_div(guests) else {
        return Vec::new();
    };
    let rest = total % guests;
    (0..guests).map(|i| each + u32::from(i < rest)).collect()
}

#[cfg(test)]
mod tests {
    use super::*;
    use proptest::prelude::*;

    /// Reported by the harbour branch: one cent was missing.
    #[test]
    fn ten_euros_for_three() {
        assert_eq!(split(1000, 3), [334, 333, 333]);
    }

    #[test]
    fn nobody_there() {
        assert_eq!(split(1000, 0), []);
    }

    proptest! {
        #[test]
        fn fair_and_complete(total in 0u32..1_000_000, guests in 1u32..200) {
            let parts = split(total, guests);
            prop_assert_eq!(parts.len(), guests as usize);
            prop_assert_eq!(parts.iter().sum::<u32>(), total);
            let (min, max) = (parts.iter().min(), parts.iter().max());
            prop_assert!(max.zip(min).is_some_and(|(a, b)| a - b <= 1));
        }
    }
}
```

```bash
cargo test -q --lib
```

```text

running 3 tests
...
test result: ok. 3 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s
```

**4. The test with the name of the branch stays.** In two years, it will tell somebody why this strange `u32::from(i < rest)` stands there.

**What you should remember:** a reported mistake becomes a red test first, then a repair. So it never comes back.

## Demo lab

1. `./24-testing/setup.sh`, then `cd ~/rust-labs/24-testing`.
2. The library calculates opening hours: is the café open at a certain minute of the week, and when does it open next? Its code has **no** tests.
3. `TASK.md` gives the rules in words. Write tests for them, **before** you read the code. Three of the rules are broken.
4. For each mistake: red test, repair, green test.
5. Add one property test. An idea: compare `next_opening` with a simple, slow loop over all minutes.
6. Write a test for the program from outside: `cargo run -q -- sun 10:00`, exit code 1 if closed.
7. `cargo test`, then compare with the solution: `diff -r . SOLUTION_DIRECTORY/src`, or simply read it.
8. `./24-testing/teardown.sh`

## Exercises

**Recall**

1. What is the difference between a test in `src/lib.rs` and one in `tests/`?
2. What does `#[should_panic(expected = "x")]` check?
3. What is shrinking?

**Apply**

4. Write tests for the borders of `fn grade(points: u32) -> char`: from 90 `A`, from 75 `B`, from 50 `C`, else `D`.
5. Name two properties for a function `reverse(text: &str) -> String`.
6. Write a doc test for `total` that shows the discount.

**Troubleshoot**

7. A test passes alone, and fails with all others. Name two possible causes, and one command that helps you to find out.
8. `cargo test` says `running 0 tests`, but there are functions with `#[test]`. Name two reasons.
9. The coverage is 95 percent, and still a customer finds a mistake in a covered line. How can this be?

**Design**

10. A function reads the time, asks the database, calculates, and writes a mail. How do you make it testable?
11. For which parts of a program are unit tests a waste of time?
12. A team wants a rule "at least 80 percent coverage, else the CI fails". What do you say?

<details>
<summary>Solutions</summary>

1. The first is inside the crate and also sees private things. The second is an own crate and only sees what is `pub`.
2. That the function panics, and that the message contains "x". Without `expected`, a completely different panic would also pass.
3. After a failure, the tool looks for a smaller input with the same failure, so that you understand it at once.
4. `(0, 'D'), (49, 'D'), (50, 'C'), (74, 'C'), (75, 'B'), (89, 'B'), (90, 'A'), (100, 'A')` as a table.
5. Twice gives the original. The number of characters stays the same. Also: the first character is the last one afterwards.
6. `/// assert_eq!(till::total(10, 100), 900);` between two lines with ```` ``` ````.
7. A shared file, port, environment variable, or global state. `cargo test -- --test-threads=1`: if it passes now, it is the simultaneous running.
8. The module does not belong to the program (missing `mod` line). A filter on the command line fits nothing. The `mod tests` is in `main.rs`, but only `--lib` runs.
9. The line was executed, but the result not checked. Or the value that breaks it was not among the tests.
10. Separate calculating from acting: a pure function gets time and data and gives back the text of the mail. A thin shell fetches and sends. The first is tested by many unit tests, the second by one integration test.
11. Code without decisions: handing on of values, generated code, simple getters. An integration test touches them on the way.
12. The number is easy to reach with useless tests. Better: look at the uncovered lines of each change, and demand a test for each repaired mistake.

</details>

## Break-fix scenario

Time limit: 20 minutes. `./24-testing/break.sh`, then `~/rust-labs/24-testing-broken`.

**The message:** "Our CI is red about every second time. If we press 'run again', it is green. We press it again and again."

<details>
<summary>Solution</summary>

1. Reproduce it: `for i in $(seq 20); do cargo test -q > /dev/null 2>&1 || echo red; done`.
2. Look at the message of a red run. Two tests write into the same file, `target/report.txt`, and read it again. When they run at the same time, one reads the content of the other.
3. Confirm: with `-- --test-threads=1`, it is always green for this pair. That is a diagnosis, **not** the repair.
4. Repair: each test gets its own directory, with a name from the test and the process number, or the crate `tempfile`.
5. The third test compares the text of a `HashMap`. It fails independently of threads. Repair: sort before writing. This was a real mistake in the program, not only in the test: the users got a report with a different order each day.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What stands above a test function? Type it.
= #[test]
! `cargo test` collects all functions with this mark.

? In `assert_eq!(total(2, 420), 800)`, the test fails. What is shown as `left`?
+ What came out: 840
- What was expected: 800
- The name of the test
! Left is the first argument, right the second one.

? Where do tests stand that use your library like a stranger?
- In `src/lib.rs`
+ In the directory `tests/`
- In `Cargo.toml`
! They only see what is `pub`.

? How do you run only the tests with `discount` in their name? Type the command.
= cargo test discount
! It is a filter on the path of the test.

? Why must tests not share a file?
- Files are too slow
+ They run at the same time
- Cargo forbids it
! Each one in an own thread.

? What does a property test find that you easily forget?
+ Unusual values, such as empty texts or characters with several bytes
- Slow functions
- Missing documentation
! And it makes the counterexample as small as possible.

? What is the first step when a mistake is reported?
- Repair it quickly
+ Write a test that shows it
- Increase the coverage
! Red, then green. So it never comes back.

? A line is green in the coverage report. What is certain?
- It is right
+ It was executed by a test
- Its result was checked
! Not more than this.

? What is a doc test?
- A test for typing errors
+ An example in a `///` comment that is compiled and run
- A test written by the documentation team
! So examples do not become outdated.

? How do you test code that needs the current time?
- Change the clock of the computer
- With `sleep`
+ Hand the time in from outside
! As a parameter or a trait.
```

## Common mistakes

- **Testing how, not what.** A test that checks each internal step breaks with every tidying up. Test the promise.
- **Never seen red.** Perhaps it tests nothing.
- **Names such as `test1`.** The name is the message at three in the morning.
- **Only the good way.** Errors, borders and empty inputs are more important.
- **`#[ignore]` as a waste bin** for flaky tests. Repair or delete.
- **A test that contains the same formula as the code.** Both are then wrong together. Write the expected **number**.

## In production

- **CI:** `cargo test --workspace --locked`, plus `cargo test --doc` if you use nextest, because it does not run doc tests.
- **Snapshot tests:** for long outputs, the crate `insta` compares with a saved version and shows the difference. `cargo insta review` accepts or rejects it.
- **Regular night runs:** `--ignored`, a long fuzzing, proptest with `PROPTEST_CASES=100000`.
- **Memory and threads:** Miri and loom check unsafe code and simultaneity. They come in stages 5 and 7.
- **OSS-Fuzz** by Google runs fuzzers for important open projects day and night, for free.

## The same idea in other languages

| | Rust | [Python](/programming/python/18-testing/) | [Go](/programming/go/16-testing/) |
| --- | --- | --- | --- |
| Tool | `cargo test`, built in | `pytest` | `go test`, built in |
| A test is | `#[test] fn` | `def test_...` | `func TestX(t *testing.T)` |
| Table of cases | A loop, or the crate `rstest` | `@pytest.mark.parametrize` | A loop with `t.Run` |
| Examples in the documentation | Run by default | `doctest`, optional | `func ExampleX` |
| Property tests | `proptest` | `hypothesis` | `testing/quick`, `rapid` |
| Fuzzing | `cargo fuzz` | `atheris` | [`go test -fuzz`](/programming/go/17-benchmarks-and-fuzzing/), built in |

## Oral questions

1. *Which kinds of tests does Cargo know, and what is each for?* ([Tests from outside](#tests-from-outside))
2. *What makes a good test? Name three features.* ([The shape of a good test](#the-shape-of-a-good-test))
3. *How do you find properties for a function?* ([Property tests](#property-tests))
4. *What does a fuzzer do differently from pure chance?* ([Fuzzing](#fuzzing-millions-instead-of-hundreds))
5. *Why are flaky tests dangerous, and where do they come from?* ([Tests that fail "sometimes"](#tests-that-fail-sometimes))

## Cheat sheet

| Want | Write |
| --- | --- |
| Test | `#[test] fn sentence_as_a_name() { assert_eq!(f(1), 2); }` |
| Only for tests | `#[cfg(test)] mod tests { use super::*; }` |
| Must panic | `#[should_panic(expected = "...")]` |
| One variant | `assert!(matches!(x, Err(E::Empty)))` |
| Selection | `cargo test NAME` |
| See output | `cargo test -- --show-output` |
| Path of the program | `env!("CARGO_BIN_EXE_name")` |
| Dependency for tests | `cargo add --dev proptest` |
| Property | `proptest! { #[test] fn f(x in 0..100) { prop_assert!(...); } }` |
| Fuzz | `cargo +nightly fuzz run TARGET` |
| Coverage | `cargo llvm-cov --html` |

## Primary sources

- [The Rust Programming Language, chapter 11: tests](https://doc.rust-lang.org/book/ch11-00-testing.html)
- [The rustdoc book: documentation tests](https://doc.rust-lang.org/rustdoc/write-documentation/documentation-tests.html)
- [Proptest book](https://proptest-rs.github.io/proptest/) and [Rust Fuzz Book](https://rust-fuzz.github.io/book/)
- [SEC: order against Knight Capital, 2013](https://www.sec.gov/litigation/admin/2013/34-70694.pdf), the events of 1 August 2012 minute by minute

```next
win Your code has bells. You change something, and in two seconds you know whether an old promise broke.
hook You have checked your own 500 lines. But your program also contains 80,000 lines that strangers have written. Who tests those? And who tells you when one of them turns out to be dangerous?
/programming/rust/25-tools/ | Tools and the supply chain
```
