---
title: Working with C
description: Calling C from Rust and Rust from C. Build scripts, bindgen, safe wrappers, strings, callbacks, who frees what, and replacing an old C program step by step.
sidebar:
  label: Working with C
  order: 45
---

*Tested with Rust 1.100.1 (edition 2024), GCC 13, bindgen 0.73 and cbindgen 0.29 on Ubuntu 24.04. Time: about 110 minutes with the lab.*

```story
In the program by "R." there is a function with the name `pressure_curve`. Two hundred lines, no comment, eleven numbers with seven decimal places. Nobody knows where they come from. But the coffee is excellent.
"Can we write it again in Rust?" asks Mira. "We can", says Lena. "And then drink bad coffee for half a year, until we have found all eleven numbers."
"And what do we do instead?" "We leave it as it is, build a wall around it, and call it through a small window. And then we replace the rest, one piece at a time. Bruna will not even notice."
```

```guess
? A Rust program calls a C function that has a memory error. What does Rust do about it?
- It catches the error and returns `Err`
- The compiler finds it while translating
+ Nothing. The error happens in the same memory, and hits the Rust part as well
! Behind the window, the rules of C apply. Rust can't look inside. So the wall has to be well built, and for foreign data, sometimes a separate process is the better wall.
```

## The basics first

### Why do the two get on so well?

C is the common language of nearly all systems. Linux, Python, databases, drivers: whoever wants to talk with others offers functions "as in C". That means a fixed agreement: in which register is the first argument? Who cleans up? This agreement is called an **ABI** (*application binary interface*).

Rust can speak this agreement, without a translator in between. A call costs just as much as in C: about one nanosecond. No garbage collector, no runtime that has to be started.

### The first call

Every Rust program on Linux is linked with the standard library of C anyway. So we can call one of its functions right away:

```bash
cargo new window -q
cd window
```

```rust title="src/main.rs"
use std::ffi::{CStr, c_char, c_int};

unsafe extern "C" {
    /// The absolute value of a number.
    safe fn abs(number: c_int) -> c_int;
    /// The value of an environment variable, or null.
    fn getenv(name: *const c_char) -> *const c_char;
}

fn main() {
    println!("{}", abs(-42));

    // SAFETY: the name ends with a zero byte, and nobody changes the environment meanwhile.
    let value = unsafe { getenv(c"HOME".as_ptr()) };
    if value.is_null() {
        println!("HOME is not set");
    } else {
        // SAFETY: not null, and `getenv` gives back a C string that ends with a zero byte.
        let text = unsafe { CStr::from_ptr(value) };
        println!("{}", text.to_string_lossy());
    }
}
```

```bash
cargo run -q
```

```text title="Example run"
42
/home/mira
```

- `unsafe extern "C" { ... }`: "These functions exist somewhere else, and they follow the agreement of C." The `unsafe` in front of it is **your** signature that the types are right. Nobody checks it!
- `safe fn abs`: nothing can go wrong with this one, so it may be called without `unsafe`.
- `c_int`, `c_char`: the types of C. An `int` has 4 bytes nearly everywhere, but `long` has 8 on Linux and 4 on Windows. So use `c_long`, not `i64`.
- `c"HOME"` is a C string: text with a zero byte at the end.

### Two kinds of strings

```boxes
title The word "Tea"
row Rust: &str
seg T e a | 3 bytes, must be UTF-8 | green | 3
seg length 3 | stored beside the pointer | blue | 2
row C: char *
seg T e a | 3 bytes, any encoding | green | 3
seg 0 | here it ends | red | 1
```

C goes on reading until a zero comes. If there is none, it reads into the neighbour's data. And Rust strings have **no** zero at the end. That is why you always have to convert:

| From, to | With |
| --- | --- |
| Rust to C, fixed text | `c"text"` |
| Rust to C, calculated | `CString::new(text)?`, then `.as_ptr()` |
| C to Rust, only reading | `CStr::from_ptr(p)`, then `.to_str()?` or `.to_string_lossy()` |

:::tip[First visit?]
Learn the first call and "A wall with a window". If you only want to **use** a C library: look first whether there is a finished crate. For nearly every well-known one, somebody has already built the wall.
:::

## Why this matters

In September 2023, a single picture was enough to take over a telephone. Nobody had to click anything. The cause was a memory error in `libwebp`, a small library in C that unpacks WebP pictures. It sat in Chrome, Firefox, iOS, Android, in hundreds of apps. Also programs in Python, Go **and Rust** were affected, if they called this library. The crate `libwebp-sys` got its own warning in the Rust security database.

"Our program is written in Rust" is true only up to the first window. A program is as safe as everything that runs in its memory.

## Objectives

After this page you can:

- declare and call C functions
- build C code along with cargo, and generate the declarations
- wrap a C library into a safe Rust type
- say for each pointer who frees it
- offer functions in Rust for C, and for Python
- replace an old C program step by step

## Prerequisites

- [Unsafe Rust](/programming/rust/44-unsafe-rust/)
- [Building and releasing](/programming/rust/42-building-and-releasing/), for the linker
- You need to **read** C a little here. Everything is explained beside it.

## Mental model

```scene
title Three layers
app person 5,0.8 "Your program" "ordinary Rust"
safe shield 38,0.8 "bruna" "safe wrapper"
sys file 70,0.8 "bruna-sys" "declarations"
c gear 100,0.8 "bruna.c" "the old program"
app -- safe
safe -- sys
sys -- c
step The lowest layer contains only declarations, one to one as in C. By custom, its crate has a name with -sys at the end. Everything in it is unsafe. | sys>c "as in C" gray | sys
step The middle layer makes something out of it that feels like Rust: String, Result, Drop. It contains all of the unsafe. | safe>sys>c "pointers" orange | safe
step Your program sees only the middle one. It can't do anything wrong, no matter how it calls it. | app>safe "brew Latte" green | app
step And back: a number from C becomes a Result, a pointer becomes a type that cleans up by itself. | c>sys>safe "-2" red; safe>app "Err" orange | safe
```

## In depth

### Building C code along with it

Our old program, shortened. First the header, the list of what others may call:

```c title="old/bruna.h"
#include <stddef.h>
#include <stdint.h>

/* The machine. What is in it is nobody's business. */
struct bruna;

#define BRUNA_OK 0
#define BRUNA_NO_WATER -1
#define BRUNA_UNKNOWN_DRINK -2

typedef void (*bruna_callback)(const char *message, void *data);

/* Free it with bruna_free. NULL if there is no memory. */
struct bruna *bruna_new(uint32_t water_ml);
void bruna_free(struct bruna *machine);

/* Writes the receipt into `receipt` (at most `size` bytes, with a zero at the end). */
int bruna_brew(struct bruna *machine, const char *drink, char *receipt, size_t size);

/* Calls `callback` for each step. `data` is passed on unchanged. */
void bruna_on_step(struct bruna *machine, bruna_callback callback, void *data);
```

```c title="old/bruna.c"
#include "bruna.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct bruna {
    uint32_t water_ml;
    uint32_t cups;
    bruna_callback callback;
    void *data;
};

struct bruna *bruna_new(uint32_t water_ml) {
    struct bruna *machine = calloc(1, sizeof *machine);
    if (machine) machine->water_ml = water_ml;
    return machine;
}

void bruna_free(struct bruna *machine) {
    printf("(C cleans up after %u cups)\n", machine->cups);
    fflush(stdout);
    free(machine);
}

static void step(struct bruna *machine, const char *message) {
    if (machine->callback) machine->callback(message, machine->data);
}

int bruna_brew(struct bruna *machine, const char *drink, char *receipt, size_t size) {
    uint32_t need;
    if (strcmp(drink, "Latte") == 0) need = 60;
    else if (strcmp(drink, "Tea") == 0) need = 250;
    else return BRUNA_UNKNOWN_DRINK;
    if (machine->water_ml < need) return BRUNA_NO_WATER;
    step(machine, "heating");
    step(machine, "brewing");
    machine->water_ml -= need;
    machine->cups++;
    snprintf(receipt, size, "cup %u: %s", machine->cups, drink);
    return BRUNA_OK;
}

void bruna_on_step(struct bruna *machine, bruna_callback callback, void *data) {
    machine->callback = callback;
    machine->data = data;
}
```

`struct bruna;` in the header without contents is an **opaque type**: others only get a pointer to it, a *handle*. They can't look inside. This is C's kind of `private`.

So that cargo translates it as well, there is a **build script**: `build.rs` beside `Cargo.toml`. Cargo builds and runs it **before** the actual program.

```bash
cargo add --build cc bindgen -q
```

```rust title="build.rs"
fn main() -> Result<(), Box<dyn std::error::Error>> {
    // Only run again if the old program has changed.
    println!("cargo::rerun-if-changed=old");

    cc::Build::new().file("old/bruna.c").warnings(true).compile("bruna");

    let out = std::path::PathBuf::from(std::env::var("OUT_DIR")?);
    bindgen::Builder::default()
        .header("old/bruna.h")
        .allowlist_item("bruna.*|BRUNA.*")
        .generate()?
        .write_to_file(out.join("bindings.rs"))?;
    Ok(())
}
```

- `cc` calls the C compiler, and links the result.
- **bindgen** reads the header and writes the Rust declarations. By hand you would make mistakes, and the header changes. (It needs `libclang`: `sudo apt install libclang-dev`.)
- `allowlist_item`: only the names with `bruna`, in small or large letters. Otherwise you also get the half of `stdint.h`.
- `OUT_DIR` is a folder below `target`. What is generated belongs there, not into `src`.

What does bindgen produce?

```bash
cat > src/main.rs << 'END'
fn main() {}
END
cargo build -q
cat target/debug/build/window-*/out/bindings.rs 2>/dev/null || find target -name bindings.rs -exec cat {} +
```

```text
/* automatically generated by rust-bindgen 0.73.2 */

pub const BRUNA_OK: u32 = 0;
pub const BRUNA_NO_WATER: i32 = -1;
pub const BRUNA_UNKNOWN_DRINK: i32 = -2;
#[repr(C)]
#[derive(Debug)]
pub struct bruna {
    _unused: [u8; 0],
}
pub type bruna_callback = ::std::option::Option<
    unsafe extern "C" fn(message: *const ::std::os::raw::c_char, data: *mut ::std::os::raw::c_void),
>;
unsafe extern "C" {
    pub fn bruna_new(water_ml: u32) -> *mut bruna;
}
unsafe extern "C" {
    pub fn bruna_free(machine: *mut bruna);
}
unsafe extern "C" {
    pub fn bruna_brew(
        machine: *mut bruna,
        drink: *const ::std::os::raw::c_char,
        receipt: *mut ::std::os::raw::c_char,
        size: usize,
    ) -> ::std::os::raw::c_int;
}
unsafe extern "C" {
    pub fn bruna_on_step(
        machine: *mut bruna,
        callback: bruna_callback,
        data: *mut ::std::os::raw::c_void,
    );
}
```

### A wall with a window

Now the safe layer. Go through it slowly: each line answers a question that C leaves open.

```rust title="src/bruna.rs"
//! Safe access to the old program by "R.".

mod sys {
    #![allow(non_camel_case_types, dead_code)]
    include!(concat!(env!("OUT_DIR"), "/bindings.rs"));
}

use std::ffi::{CStr, CString, c_char};
use std::ptr::NonNull;

#[derive(Debug, PartialEq, thiserror::Error)]
pub enum BrewError {
    #[error("there is not enough water")]
    NoWater,
    #[error("this drink is unknown")]
    UnknownDrink,
    #[error("the name contains a zero byte")]
    BadName,
    #[error("the machine answered with the unknown code {0}")]
    Other(i32),
}

/// The machine. Invariant: the pointer comes from `bruna_new`, and nobody has freed it yet.
pub struct Bruna {
    machine: NonNull<sys::bruna>,
}

impl Bruna {
    /// # Panics
    /// If there is no memory left.
    pub fn new(water_ml: u32) -> Self {
        // SAFETY: `bruna_new` has no conditions.
        let machine = unsafe { sys::bruna_new(water_ml) };
        Bruna { machine: NonNull::new(machine).expect("no memory for the machine") }
    }

    pub fn brew(&mut self, drink: &str) -> Result<String, BrewError> {
        let drink = CString::new(drink).map_err(|_| BrewError::BadName)?;
        let mut receipt = [0 as c_char; 64];
        // SAFETY: the machine is alive (invariant). `drink` lives until after the call and ends
        // with a zero. C writes at most `receipt.len()` bytes into `receipt`.
        let code = unsafe {
            sys::bruna_brew(self.machine.as_ptr(), drink.as_ptr(), receipt.as_mut_ptr(), receipt.len())
        };
        match code {
            0 => {
                // SAFETY: after success, there is a text with a zero at the end (`snprintf`).
                let text = unsafe { CStr::from_ptr(receipt.as_ptr()) };
                Ok(text.to_string_lossy().into_owned())
            }
            sys::BRUNA_NO_WATER => Err(BrewError::NoWater),
            sys::BRUNA_UNKNOWN_DRINK => Err(BrewError::UnknownDrink),
            other => Err(BrewError::Other(other)),
        }
    }
}

impl Drop for Bruna {
    fn drop(&mut self) {
        // SAFETY: the pointer comes from `bruna_new`, and `drop` runs only once.
        unsafe { sys::bruna_free(self.machine.as_ptr()) }
    }
}
```

```rust title="src/main.rs"
mod bruna;
use bruna::Bruna;

fn main() -> Result<(), bruna::BrewError> {
    let mut machine = Bruna::new(300);
    println!("{}", machine.brew("Latte")?);
    println!("{:?}", machine.brew("Soup"));
    println!("{:?}", machine.brew("Tea\0 or something else"));
    println!("{:?}", machine.brew("Tea"));
    Ok(())
}
```

```bash
cargo add thiserror -q
cargo run -q
```

```text
cup 1: Latte
Err(UnknownDrink)
Err(BadName)
Err(NoWater)
(C cleans up after 1 cups)
```

| Question that C leaves open | Answer in Rust |
| --- | --- |
| Who frees the machine? | `Drop` |
| Can I use it after `free`? | No, the borrow checker |
| Can it be null? | `NonNull`, checked once in `new` |
| What does -2 mean? | `BrewError::UnknownDrink` |
| How large must the buffer be? | Does not concern the caller |
| May two threads use it? | No: raw pointers are neither `Send` nor `Sync`. That stays so until somebody has read the C code |
| May two parts call `brew` at the same time? | No, because of `&mut self` |

### Traps with pointers and time

The most frequent error in this whole area is one line:

```rust norun
let name = CString::new(drink)?.as_ptr();   // Wrong!
unsafe { bruna_brew(machine, name, ...) };
```

The `CString` is a temporary value. At the end of the first line it is gone, and `name` points into the void. The compiler warns (`dangling_pointers_from_temporaries`), but only in the simple cases. So: give the `CString` a name, and take `.as_ptr()` only in the call.

And the rule for memory: **whoever fetches it gives it back, with the matching tool.**

| Fetched with | Give back with |
| --- | --- |
| `malloc`, or a function of the library | `free`, or the matching function of the library |
| `Box::into_raw` | `Box::from_raw` in Rust |
| `CString::into_raw` | `CString::from_raw` in Rust, **not** `free` |

### Callbacks: C calls back

C should tell us about each step. For this, C passes on a pointer to "anything", `void *data`. We send our Rust closure through it:

```bash
cat >> src/bruna.rs << 'END'

impl Bruna {
    /// Brews, and calls `on_step` for each step.
    pub fn brew_with_steps<F: FnMut(&str)>(&mut self, drink: &str, mut on_step: F) -> Result<String, BrewError> {
        // This function exists once for each type of closure. C sees an ordinary function.
        unsafe extern "C" fn window<F: FnMut(&str)>(message: *const c_char, data: *mut std::ffi::c_void) {
            // SAFETY: `data` is the pointer to `on_step` from below, and it is still alive.
            let on_step = unsafe { &mut *data.cast::<F>() };
            // SAFETY: C passes on a fixed text with a zero at the end.
            let message = unsafe { CStr::from_ptr(message) };
            on_step(&message.to_string_lossy());
        }

        let data = (&raw mut on_step).cast();
        // SAFETY: `window::<F>` fits to `data`. Below, we take both away again.
        unsafe { sys::bruna_on_step(self.machine.as_ptr(), Some(window::<F>), data) };
        let result = self.brew(drink);
        // SAFETY: a null function is allowed. After this, C no longer knows our closure.
        unsafe { sys::bruna_on_step(self.machine.as_ptr(), None, std::ptr::null_mut()) };
        result
    }
}
END
```

```rust title="src/main.rs"
mod bruna;
use bruna::Bruna;

fn main() -> Result<(), bruna::BrewError> {
    let mut machine = Bruna::new(300);
    let mut steps = Vec::new();
    let receipt = machine.brew_with_steps("Latte", |step| steps.push(step.to_string()))?;
    println!("{receipt}, steps: {steps:?}");
    Ok(())
}
```

```bash
cargo run -q
```

```text
cup 1: Latte, steps: ["heating", "brewing"]
(C cleans up after 1 cups)
```

And if the closure panics? A panic must not run through C code. Since Rust 1.81, the program is ended (`abort`) as soon as a panic would leave an `extern "C"` function. This is safe, but hard. If you want it softer, catch it inside the window with `std::panic::catch_unwind`, and give C an error code.

### The other direction: Rust for C

Now Lena replaces the first piece: the counting. The C program shall call a Rust function.

```bash
cd ..
cargo new --lib counter -q
cd counter
cat >> Cargo.toml << 'END'

[lib]
crate-type = ["staticlib", "cdylib"]
END
```

- `staticlib` makes `libcounter.a`, which is linked **into** a C program.
- `cdylib` makes `libcounter.so`, which is loaded at the start. Python can use this one, too.

```rust title="src/lib.rs"
//! Counts cups. No longer from 255 to 0.
use std::ffi::{CStr, c_char};

/// How often each drink was made.
#[derive(Default)]
pub struct Counter {
    cups: std::collections::BTreeMap<String, u64>,
}

/// Makes a counter. Free it with `counter_free`.
#[unsafe(no_mangle)]
pub extern "C" fn counter_new() -> *mut Counter {
    Box::into_raw(Box::default())
}

/// Frees a counter. NULL is allowed.
///
/// # Safety
/// `counter` comes from `counter_new` and was not freed yet.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn counter_free(counter: *mut Counter) {
    if !counter.is_null() {
        // SAFETY: the caller promises that it comes from `Box::into_raw`.
        drop(unsafe { Box::from_raw(counter) });
    }
}

/// Counts one cup. Gives back how many there are of this drink, or 0 if something is wrong.
///
/// # Safety
/// `counter` is NULL or comes from `counter_new`. `drink` is NULL or a C string.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn counter_add(counter: *mut Counter, drink: *const c_char) -> u64 {
    // SAFETY: the caller promises a valid pointer. `as_mut` turns NULL into `None`.
    let Some(counter) = (unsafe { counter.as_mut() }) else { return 0 };
    if drink.is_null() {
        return 0;
    }
    // SAFETY: not null, and the caller promises a C string.
    let Ok(drink) = unsafe { CStr::from_ptr(drink) }.to_str() else { return 0 };
    let cups = counter.cups.entry(drink.to_string()).or_default();
    *cups += 1;
    *cups
}
```

- `extern "C" fn`: this function follows the agreement of C.
- `#[unsafe(no_mangle)]`: keep the name. Usually, Rust packs the path and the type into the name (you have seen `_RNvCs...` in the profile). It is `unsafe` because two functions with the same name in one program would be a disaster.
- `Box::into_raw`: we give away the box, and get a bare pointer. From now on, nobody cleans up, until `counter_free` puts it back into a box.

The header for it is made by **cbindgen**, the counterpart of bindgen:

```bash
cbindgen --lang c --cpp-compat -o counter.h 2> /dev/null
cargo build -q --release
cat > main.c << 'END'
#include "counter.h"
#include <stdio.h>

int main(void) {
    Counter *counter = counter_new();
    for (int i = 0; i < 299; i++) counter_add(counter, "Latte");
    printf("%lu cups of Latte\n", counter_add(counter, "Latte"));
    printf("without a name: %lu\n", counter_add(counter, NULL));
    counter_free(counter);
}
END
grep -B7 'counter_add' counter.h
gcc -Wall main.c target/release/libcounter.a -o main && ./main
```

```text

/**
 * Counts one cup. Gives back how many there are of this drink, or 0 if something is wrong.
 *
 * # Safety
 * `counter` is NULL or comes from `counter_new`. `drink` is NULL or a C string.
 */
uint64_t counter_add(struct Counter *counter, const char *drink);
300 cups of Latte
without a name: 0
```

300 cups, and not 44. Bruna's first fault is history.

And the same library from Python, without anything additional:

```bash
python3 -c '
import ctypes
lib = ctypes.CDLL("target/release/libcounter.so")
lib.counter_new.restype = ctypes.c_void_p
lib.counter_add.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
lib.counter_add.restype = ctypes.c_uint64
counter = lib.counter_new()
print(lib.counter_add(counter, b"Tea"), lib.counter_add(counter, b"Tea"))
'
```

```text
1 2
```

For real Python modules, there is something more comfortable: PyO3 with `maturin`. See [Fast extensions](/programming/python/35-extensions/) in the Python course.

### When the declaration is wrong

Nobody checks whether your declaration fits to the C function. What happens if it does not?

```bash
cd ../window
cat > src/main.rs << 'END'
use std::ffi::c_double;

mod wrong {
    unsafe extern "C" {
        // In C, it is: double sqrt(double)
        pub safe fn sqrt(number: i64) -> i64;
    }
}
mod right {
    use super::c_double;
    #[allow(clashing_extern_declarations)]
    unsafe extern "C" {
        pub safe fn sqrt(number: c_double) -> c_double;
    }
}

fn main() {
    println!("right: {}", right::sqrt(9.0));
    println!("wrong: {}", wrong::sqrt(9));
}
END
cargo run -q 2> /dev/null
```

```text title="Example run"
right: 3
wrong: 0
```

No message, only nonsense: C fetched the number from the register for decimal numbers, and Rust had put it into the one for whole numbers. That is why you should **always** generate declarations.

## Worked example

How do you replace a whole C program, without half a year of standstill? With the **strangler pattern**, named after the strangler fig, a plant that grows around an old tree until it stands by itself.

```mermaid
flowchart TD
  A["1. The old program as it is, with tests around it"] --> B["2. Cargo builds it, and Rust calls it"]
  B --> C["3. Choose one function that others do not depend on"]
  C --> D["4. Write it in Rust, with the same C signature"]
  D --> E["5. Compare the old one with the new one, with random data"]
  E --> F["6. Delete the C version"]
  F --> C
  F --> G["7. When both sides are Rust: remove the C signature, make it real Rust"]
```

Step 5 is the heart of it. It has a name, too: *differential testing*. We do it with a function by "R." that calculates the time for grinding:

```bash
cd ..
cargo new --lib strangler -q
cd strangler
mkdir old
cat > old/grind.c << 'END'
#include <stdint.h>

/* Milliseconds for grinding. Do not ask. R. */
uint16_t grind_ms(uint8_t grams, uint8_t fineness) {
    int t = grams * 217;
    if (fineness > 7) t += (fineness - 7) * grams * 31;
    t = (t * 41) >> 5;
    return t;
}
END
cargo add --build cc -q
cargo add --dev proptest -q
cat > build.rs << 'END'
fn main() {
    println!("cargo::rerun-if-changed=old");
    cc::Build::new().file("old/grind.c").compile("grind");
}
END
```

```rust title="src/lib.rs"
/// Milliseconds for grinding.
pub fn grind_ms(grams: u8, fineness: u8) -> u32 {
    let grams = u32::from(grams);
    let mut time = grams * 217;
    if fineness > 7 {
        time += u32::from(fineness - 7) * grams * 31;
    }
    time * 41 / 32
}

#[cfg(test)]
mod tests {
    use proptest::prelude::*;

    mod old {
        unsafe extern "C" {
            pub safe fn grind_ms(grams: u8, fineness: u8) -> u16;
        }
    }

    proptest! {
        #[test]
        fn new_and_old_are_the_same(grams: u8, fineness: u8) {
            prop_assert_eq!(super::grind_ms(grams, fineness), u32::from(old::grind_ms(grams, fineness)));
        }
    }
}
```

```bash
cargo test -q 2>&1 | grep -E 'left|right|minimal|grams|fineness' | head -6
```

```text title="Example run"
Test failed: assertion failed: `(left == right)` 
  left: `65615`,
 right: `79` at src/lib.rs:24.
minimal failing input: grams = 7, fineness = 236
```

A difference! With a very high setting, the result in C no longer fits into 16 bits, and is cut off. (`minimal failing input`: proptest has looked for the smallest example that still fails.) Is the old one wrong, or the new one? This is exactly the question that you must ask now, **before** the change. Mira knows: "The wheel for the fineness ends at 20, and more than 20 grams never fit in." So the difference can never occur in the café. We write this knowledge down, as a limit in the test:

```bash
sed -i 's/fn new_and_old_are_the_same(grams: u8, fineness: u8)/fn new_and_old_are_the_same(grams in 0..=20_u8, fineness in 0..=20_u8)/' src/lib.rs
cargo test -q 2>&1 | grep 'test result' | head -1
rm -rf proptest-regressions
cd ..
```

```text title="Example run"
test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s
```

**What you should remember:** C knows no rules, so you write them down: who frees, how long it lives, what may be null. One thin layer contains all the `unsafe`. And old code is replaced one function at a time, with the old one as a judge.

## Demo lab

1. `./45-working-with-c/setup.sh`, then `cd ~/rust-labs/45-working-with-c`. You need `gcc` and `libclang-dev`.
2. In `old/`, there is a C library for a **price list**: open, add, look up, remove, walk over all entries. `build.rs` is finished.
3. In `src/lib.rs`, you write the safe layer: `PriceList` with `add`, `price`, `len`, `for_each`, and `Drop`.
4. Look into the header for each function: who owns the text that comes back? How long is it valid?
5. The tests count the memory of the C side. At the end, everything must be given back. Then `./45-working-with-c/teardown.sh`.

## Exercises

**Recall**

1. What is an ABI?
2. What does `#[unsafe(no_mangle)]` do?
3. What is the difference between `CString` and `CStr`?

**Apply**

4. Declare and call the C function `size_t strlen(const char *s)`.
5. A C function gives back a `char *` that the caller must free with `free`. Write the wrapper that makes a `String` out of it.
6. How do you link with an installed library, for example `libz.so`? Name the line in `build.rs`.

**Troubleshoot**

7. The linker says: `undefined reference to 'counter_add'`. Name two causes.
8. With Rust 1.100, it works on Linux, but on Windows a number is wrong. In the declaration there is `i64` for a `long`. Explain.
9. After `counter_free`, the C program calls `counter_add` once more. What happens? Who should have prevented it?

**Design**

10. A C library unpacks pictures that strangers upload. How do you protect your service?
11. When do you write a function again in Rust, and when do you leave it in C?
12. The C library is not thread-safe, but your service has many threads. Name two ways.

<details>
<summary>Solutions</summary>

1. The agreement on machine level: where the arguments lie, who cleans up the stack, how structs are arranged.
2. The function keeps its name in the finished file, so that C finds it.
3. `CString` owns its memory (like `String`), `CStr` is only a look at foreign memory (like `&str`).
4. `unsafe extern "C" { fn strlen(s: *const c_char) -> usize; }`, then `unsafe { strlen(c"Latte".as_ptr()) }`. The result is 5: the zero is not counted.
5. Check for null. `let text = CStr::from_ptr(p).to_string_lossy().into_owned();`, then `free(p.cast())`, then return `text`. So copy **first**, then free.
6. `println!("cargo::rustc-link-lib=z");`. If the file lies somewhere unusual, additionally `cargo::rustc-link-search=/path`. More comfortable is the crate `pkg-config`.
7. The library was not passed to the linker (or in the wrong order: first `main.c`, then the library). Or `no_mangle` or `pub` is missing.
8. `long` has 8 bytes on Linux, but 4 on Windows. Use `c_long`.
9. A use after free: UB. Rust can't prevent it from the C side. That is why the condition stands in the header. Some libraries set the pointer to NULL themselves, by taking a pointer to the pointer.
10. In a separate process with few rights (its own user, seccomp, limited memory), or translated to WebAssembly. Best: a decoder in Rust. And install updates of the library quickly.
11. Again: it works with foreign data, it has errors, or it changes often. Leave: it is stable, well tested, or nobody understands it and it has no contact with foreign data.
12. A `Mutex` around it. Or a thread of its own that alone owns the library and gets orders through a channel.

</details>

## Break-fix scenario

Time limit: 25 minutes. `./45-working-with-c/break.sh`, then `~/rust-labs/45-working-with-c-broken`.

**The message:** "The wrapper for the price list was finished quickly. Now names sometimes change afterwards, and the memory grows and grows."

<details>
<summary>Solution</summary>

1. Two of the tests are red. Read the header `old/prices.h` line by line, and compare it with the wrapper.
2. **First fault:** `name` gives back a `&str` that is valid as long as the list lives. In the header: "valid only until the next call". The C side always writes into the same place. So the second call changes the text of the first. Repair: copy it immediately, and return a `String`.
3. **Second fault:** `summary` gives back a text that C has fetched with `malloc`. In the header: "free it with `prices_free_text`". Nobody does it. Repair: copy, then free.
4. The first one was visible neither in the compiler nor in the types: `CStr::from_ptr` believes any lifetime. That is why "How long is this valid?" is the first question for every pointer from C.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 8 of 10. Explain any wrong answer to yourself before you continue.

```quiz
? What does a C string have at the end?
- Its length
+ A byte with the value 0
- A line break
! C reads until it finds it.

? Which tool writes the Rust declarations for a C header?
= bindgen
! cbindgen does it in the other direction.

? What is the name of the file that cargo runs before building?
= build.rs
! There, the crate cc translates C files along with it.

? let p = CString::new("Tea")?.as_ptr(); What is wrong?
+ The CString is dropped at the end of the line, and p points into the void
- Nothing
- as_ptr needs unsafe
! Give the CString a name that lives long enough.

? A pointer comes from Box::into_raw. How is it given back?
- With free in C
+ With Box::from_raw in Rust
- Not at all, Rust does it by itself
! Always with the matching counterpart.

? What must be in front of the C signature so that the name stays as it is?
= #[unsafe(no_mangle)] | no_mangle | unsafe(no_mangle) | #[no_mangle]
! Otherwise the compiler packs path and types into the name.

? What does the type of a crate have to be so that Python can load it as a .so?
= cdylib
! staticlib is for linking it in.

? The declaration in Rust does not fit to the function in C. Who notices it?
- The compiler
- The linker
+ Nobody
! The linker only compares the names. So always generate it.

? How do safe wrappers make sure that a C object is freed?
+ With Drop
- With a comment
- With a second thread
! And exactly once, since the type is not Copy.

? What happens if a panic would leave an extern "C" function?
- The C code goes on
+ The program is ended
- The panic is ignored
! Since Rust 1.81. Before, it was undefined.
```

## Common mistakes

| Mistake | Effect | Better |
| --- | --- | --- |
| Declarations written by hand | Wrong types, nonsense | bindgen |
| `CString` without a name | A pointer into the void | A variable |
| A lifetime invented for `CStr::from_ptr` | The text changes later | Copy immediately |
| `free` for memory from Rust | Crash | A function for freeing in the same library |
| `unsafe impl Send` "so that it compiles" | Data races in C | Read the C code, or a `Mutex` |
| Fine-grained calls in a loop | Small costs, many windows | One large call |

## In production

- `-sys` crates often bring the C code along (*vendored*), or link with the one of the system. For security updates, the second one is better: the distribution renews it. If you bring it along, **you** are responsible.
- Run the tests of the wrapper with the AddressSanitizer or Valgrind. Miri can't go into C.
- An SBOM (see [Building and releasing](/programming/rust/42-building-and-releasing/)) that knows only crates overlooks the C code inside them.
- For C++, there is the crate `cxx`: a common description, checked from both sides.

## The same idea in other languages

| | Rust | [Python](/programming/python/35-extensions/) | [Go](/programming/go/39-cgo-and-unsafe/) |
| --- | --- | --- | --- |
| Call C | `extern "C"`, bindgen | `ctypes`, `cffi` | cgo |
| Cost per call | About 1 ns | About 100 to 1,000 ns | About 30 to 50 ns |
| Be called by C | `extern "C" fn`, no runtime | Embed the interpreter | `//export`, brings its runtime along |
| Building | Needs a C compiler for foreign targets, too | Wheels for each platform | Loses the simple cross-compiling |

Because Rust brings no runtime along, it is suitable for **replacing** pieces of other programs. That is why it sits today in Firefox, in the Linux kernel, in curl (optional) and in many Python packages.

## Oral questions

1. How do you build a safe wrapper around a C library? Name the layers. (See [Mental model](#mental-model), [A wall with a window](#a-wall-with-a-window).)
2. Which questions do you ask for each pointer that comes from C? ([Traps with pointers and time](#traps-with-pointers-and-time))
3. How do you get a closure into a C callback? ([Callbacks](#callbacks-c-calls-back))
4. How do you make a Rust function that C can call, and what must you pay attention to? ([The other direction](#the-other-direction-rust-for-c))
5. How do you replace a large C program? ([Worked example](#worked-example))

## Primary sources

- [The Rust Reference: external blocks](https://doc.rust-lang.org/reference/items/external-blocks.html)
- [The bindgen User Guide](https://rust-lang.github.io/rust-bindgen/) and [cbindgen](https://github.com/mozilla/cbindgen)
- [The Rustonomicon: Foreign Function Interface](https://doc.rust-lang.org/nomicon/ffi.html)
- [The Cargo Book: build scripts](https://doc.rust-lang.org/cargo/reference/build-scripts.html)
- [RUSTSEC-2023-0061: libwebp in libwebp-sys](https://rustsec.org/advisories/RUSTSEC-2023-0061.html)

```next
win The old program is no longer a ghost. It stands behind a wall with a window, and one function after the other moves over to your side. Bruna counts to 300.
hook While writing, Lena has typed the same twelve lines for the ninth time, only with another name. "Is there nobody who writes that for me?" There is. In fact you have been using such writers since the first page: each one ends with an exclamation mark.
/programming/rust/46-macros/ | Macros
```
