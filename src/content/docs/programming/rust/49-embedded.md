---
title: Without an operating system
description: Embedded Rust on a small chip, without an operating system and without a heap. no_std, registers, interrupts, portable drivers, async with Embassy, and Bruna's new program, all on an emulated board.
sidebar:
  label: Without an operating system
  order: 49
---

*Tested with Rust 1.100.1 (edition 2024) for a Cortex-M3, emulated with QEMU 8.2 on Ubuntu 24.04. You need no hardware. Time: about 120 minutes with the lab.*

```story
Sunday, six in the morning, station branch. Before the first train there are no guests. Mira unscrews the back of the red machine. Inside there is a board as large as a playing card. One chip. No disk, no screen, no Linux.
"Where is the operating system?" asks Zoë. "There is none", says Lena. "There is only our program. When the power comes on, it begins. When it ends, there is nothing left."
"And who prints an error message?" "Nobody." "And who cleans up the memory?" "There is nothing to clean up. There are 64 kilobytes, and they are all ours."
Mira strokes the red metal. "Twelve years", she says. "Be nice to her."
```

```guess
? How many bytes does a finished Rust program for such a chip need that greets over the serial line?
+ About 1,000
- About 100,000
- About 3 million, like on the PC
! What is not there needs no place: no heap, no threads, no file system, no unwinding after a panic. You will count the bytes below.
```

## The basics first

### What is missing?

On the PC, there were three layers below your program: the standard library, the C library, the kernel. On a **microcontroller**, nothing is there. Your program is the only one.

| | PC | Microcontroller |
| --- | --- | --- |
| Memory | 16 GB | 8 to 512 KB |
| Clock | 4 GHz | 16 to 200 MHz |
| Price | 500 euros | 1 to 5 euros |
| Power | 50 watts | 0.01 watts and less |
| Error | A message | A coffee machine that stands still |

They are everywhere: in keyboards, washing machines, door locks, cars (over 50 in each).

So `std` is not possible: it needs files, threads, a heap. Rust has a smaller core that needs nothing: **`core`**. With `#![no_std]`, you say: only this one.

```boxes
title What is in which library?
row Library
seg core | Option, Result, iterators, slices, traits, atomics | green | 4
seg alloc | Box, Vec, String. Needs a heap | orange | 2
seg std | files, network, threads, HashMap. Needs an operating system | red | 3
```

Nearly everything that you have learned is in `core`: ownership, enums, traits, iterators, `async`. That is the reason why this page is possible at all.

### The board

We take a board that QEMU can emulate: an LM3S6965 with an ARM Cortex-M3, 256 KB of flash memory (program, stays) and 64 KB of RAM (data, gone without power). You need once:

```bash norun
rustup target add thumbv7m-none-eabi
sudo apt install qemu-system-arm binutils-arm-none-eabi
```

Read the name of the target like this: `thumbv7m` is the language of the chip, `none` stands for "no operating system", `eabi` for the agreement on function calls.

```bash
cargo new bruna -q
cd bruna
cargo add cortex-m-rt -q
cargo add cortex-m --features critical-section-single-core -q
cargo add cortex-m-semihosting critical-section heapless -q
mkdir .cargo
cat > .cargo/config.toml << 'END'
[build]
target = "thumbv7m-none-eabi"

[target.thumbv7m-none-eabi]
runner = "qemu-system-arm -machine lm3s6965evb -nographic -semihosting -kernel"
rustflags = ["-C", "link-arg=-Tlink.x"]
END
cat > memory.x << 'END'
MEMORY
{
  FLASH : ORIGIN = 0x00000000, LENGTH = 256K
  RAM   : ORIGIN = 0x20000000, LENGTH = 64K
}
END
cat >> Cargo.toml << 'END'

[profile.release]
opt-level = "s"
lto = true
debug = true

[lints.cargo]
unused_dependencies = "allow"
END
```

- `runner`: with this, `cargo run` starts the emulator with our program.
- `memory.x` tells the linker where on this chip the memory is. The numbers come from the data sheet.
- `link.x` comes from the crate `cortex-m-rt`. It puts everything in the right place: at the beginning of the flash there must be a table with the start address.

### The first sign of life

```rust title="src/main.rs"
#![no_std]
#![no_main]

use core::panic::PanicInfo;
use cortex_m_rt::entry;
use cortex_m_semihosting::debug;

/// The data register of the first serial port. From the data sheet.
const UART0: *mut u32 = 0x4000_C000 as *mut u32;

#[entry]
fn main() -> ! {
    for &byte in b"Hello, I am Bruna.\n" {
        // SAFETY: at this address there is the data register, and it may be written at any time.
        unsafe { UART0.write_volatile(u32::from(byte)) };
    }
    debug::exit(debug::EXIT_SUCCESS); // Ends the emulator. A real chip has no end.
    loop {}
}

#[panic_handler]
fn panic(_info: &PanicInfo) -> ! {
    loop {}
}
```

```bash
cargo run -q --release < /dev/null
arm-none-eabi-size target/thumbv7m-none-eabi/release/bruna
```

```text
Timer with period zero, disabling
Hello, I am Bruna.
   text	   data	    bss	    dec	    hex	filename
   1176	      0	      0	   1176	    498	target/thumbv7m-none-eabi/release/bruna
```

It lives. (The first line comes from the emulator, because our program has not set its timer. It means nothing.) Line by line:

- `#![no_main]`: there is nobody who calls `main`. `#[entry]` marks the function that is called after switching on.
- `fn main() -> !`: the `!` means "never comes back". Where to?
- `#[panic_handler]`: `std` would print a message. Here, **you** decide: blink, restart, stand still.
- `text` is the program, `data` are variables with a starting value, `bss` those that start with zero. Together, they fit a thousand times into a photo.

### Hardware is memory

How does the program "speak" with the serial port? It writes a number to a certain address. There is no memory there, but a wire to a component. Such an address is called a **register**.

`write_volatile` means: "Really do it, exactly as often and in exactly this order." The compiler would otherwise optimise: 19 times to the same address, only the last one counts, away with the others! For memory, this would be right. For a serial port, only the line break would be left.

:::tip[First visit?]
Run the examples, and enjoy that it works. Then read the worked example: Bruna's new program. If you have a real board (a micro:bit or a Raspberry Pi Pico costs 5 to 20 euros), the same knowledge applies. Only `memory.x`, the runner and the crate for the chip are different.
:::

## Why this matters

On 4 July 1997, Pathfinder landed on Mars. After a few days, its computer began to restart itself, again and again. Each time, the data of the day was lost.

The engineers in California let the exact twin run with the same tasks, and after some hours it did the same. An unimportant task (collecting weather data) had just taken a lock. The most important one (the data bus) was waiting for it. And a third one of medium importance prevented the unimportant one from ever finishing. A clock noticed that the important task was not getting anywhere, and pressed the reset button: the **watchdog**.

The repair was a single setting in the lock, sent by radio over 190 million kilometres. Two things saved the mission: the watchdog, and the fact that the program could be changed from afar. Your coffee machine deserves both as well.

## Objectives

After this page you can:

- write a program with `no_std` and `no_main`, and explain its start
- use registers, and say why they must be volatile
- share data safely between the main program and interrupts
- work without a heap
- write drivers that run on every chip, and test them on the PC
- build a small device with a state machine, step by step

## Prerequisites

- [Unsafe Rust](/programming/rust/44-unsafe-rust/), [Atomics](/programming/rust/30-atomics/)
- [How async works](/programming/rust/31-how-async-works/), for Embassy
- [Building and releasing](/programming/rust/42-building-and-releasing/), for targets

## Mental model

```scene
title A chip from the inside
flash disk 5,0.3 "Flash 256 KB" "the program"
core gear 40,0.8 "Core" "Cortex-M3"
ram chip 5,1.8 "RAM 64 KB" "data, stack"
uart cable 78,0 "Serial port" "0x4000_C000"
timer clock 78,1.2 "Timer" "SysTick"
pin tool 78,2.4 "Pins" "pump, heating"
flash -- core
ram -- core
core -- uart
core -- timer
core -- pin
step Power on. The core reads the first two entries of the flash: where is the stack, and where does it begin? | flash>core "start" blue | flash
step A little preparation: copy the starting values into the RAM, set the rest to zero. Then main begins. | flash>core>ram "copy" gray | ram
step Everything to the outside goes through addresses. A write to 0x4000_C000 sends a letter. | core>uart "H" green | uart
step Now and then, a component reports by itself: an **interrupt**. The core drops everything, and runs into the function for it. | timer>core "tick!" red | timer
step Afterwards, it continues in main exactly where it was. main has not noticed anything. | core>pin "pump on" orange | core
```

## In depth

### Printing comfortably

Writing single bytes is tedious. We implement the trait `core::fmt::Write` for the port. Then `writeln!` works, with all the formatting:

```rust title="src/main.rs"
#![no_std]
#![no_main]

use core::fmt::Write;
use core::panic::PanicInfo;
use cortex_m_rt::entry;
use cortex_m_semihosting::debug;

struct Uart;

impl Uart {
    const DATA: *mut u32 = 0x4000_C000 as *mut u32;
    const FLAGS: *const u32 = 0x4000_C018 as *const u32;
    const FULL: u32 = 1 << 5; // Bit 5: the send buffer is full
}

impl Write for Uart {
    fn write_str(&mut self, text: &str) -> core::fmt::Result {
        for byte in text.bytes() {
            // SAFETY: the registers exist on this chip. Reading the flags changes nothing.
            unsafe {
                while Self::FLAGS.read_volatile() & Self::FULL != 0 {}
                Self::DATA.write_volatile(u32::from(byte));
            }
        }
        Ok(())
    }
}

#[entry]
fn main() -> ! {
    let mut uart = Uart;
    let temperatures = [88_u8, 91, 93];
    let sum: u32 = temperatures.iter().map(|&t| u32::from(t)).sum();
    writeln!(uart, "on average {} degrees", sum / temperatures.len() as u32).unwrap();

    // On purpose: more than there are.
    let index = core::hint::black_box(7);
    writeln!(uart, "{}", temperatures[index]).unwrap();
    loop {}
}

/// Prints the message, and reports the failure to the emulator.
#[panic_handler]
fn panic(info: &PanicInfo) -> ! {
    let _ = writeln!(Uart, "{info}");
    debug::exit(debug::EXIT_FAILURE);
    loop {}
}
```

```bash
cargo run -q --release < /dev/null
arm-none-eabi-size target/thumbv7m-none-eabi/release/bruna | awk '{print $1}'
```

```text
Timer with period zero, disabling
on average 90 degrees
panicked at src/main.rs:39:26:
index out of bounds: the len is 3 but the index is 7
text
3996
```

No overwritten memory, but a message with file and line, on a chip for two euros. This is exactly the fault that in the old program showed "names of old drinks".

But look at the size as well: the formatting has multiplied it. That is why there is **`defmt`** for real projects: the texts stay on the PC, and the chip only sends a number and the values.

For every known chip, somebody has generated the registers from the manufacturer's description (**PAC**, *peripheral access crate*), and on top of it comfortable types (**HAL**, *hardware abstraction layer*): `rp235x-hal`, `stm32f4xx-hal`, `esp-hal`, `embassy-stm32`. Then nobody types addresses any more. And the pins become **types**: a pin that is set as an input has no method `set_high`. That is the [typestate pattern](/programming/rust/26-interface-design/), in its natural home.

### Interrupts: somebody rings

An interrupt breaks in at any time, between any two instructions. So it is like a second thread. And Rust treats it exactly like that: what both want to use must be `Sync`.

```rust title="src/main.rs"
#![no_std]
#![no_main]

use core::cell::RefCell;
use core::fmt::Write;
use core::sync::atomic::{AtomicU32, Ordering};
use cortex_m::peripheral::syst::SystClkSource;
use cortex_m_rt::{entry, exception};
use cortex_m_semihosting::{debug, hio};
use critical_section::Mutex;
use panic_halt as _;

/// A simple number: an atomic is enough.
static TICKS: AtomicU32 = AtomicU32::new(0);
/// Something larger: only with interrupts switched off.
static LAST: Mutex<RefCell<heapless::Vec<u32, 3>>> = Mutex::new(RefCell::new(heapless::Vec::new()));

/// Runs at each tick of the timer. As short as possible!
#[exception]
fn SysTick() {
    let tick = TICKS.fetch_add(1, Ordering::Relaxed) + 1;
    critical_section::with(|cs| {
        let mut last = LAST.borrow_ref_mut(cs);
        if last.is_full() {
            last.remove(0);
        }
        let _ = last.push(tick);
    });
}

#[entry]
fn main() -> ! {
    let peripherals = cortex_m::Peripherals::take().unwrap(); // Exists only once.
    let mut timer = peripherals.SYST;
    timer.set_clock_source(SystClkSource::Core);
    timer.set_reload(12_000_000 / 100 - 1); // 12 MHz: 100 ticks per second
    timer.enable_counter();
    timer.enable_interrupt();

    while TICKS.load(Ordering::Relaxed) < 5 {
        cortex_m::asm::wfi(); // Wait for interrupt: the core sleeps, and needs hardly any power.
    }
    let mut out = hio::hstdout().unwrap();
    critical_section::with(|cs| writeln!(out, "the last ones: {:?}", LAST.borrow_ref(cs))).unwrap();
    debug::exit(debug::EXIT_SUCCESS);
    loop {}
}
```

```bash
cargo add panic-halt -q
cargo run -q --release < /dev/null
```

```text
Timer with period zero, disabling
the last ones: [3, 4, 5]
```

- `critical_section::with` switches the interrupts off for a moment. In exchange, you get the token `cs`. Only with it does `Mutex` give out its contents. So it is impossible to forget it.
- `Peripherals::take()` gives the hardware only once. The second call gives `None`. So there are never two parts of the program that both believe that the timer belongs to them.
- `hio` prints through the debugger (*semihosting*). Practical for trying out, slow on real hardware.
- `heapless::Vec<u32, 3>`: a list with a fixed capacity. `push` gives an `Err` when it is full.

### No heap: a virtue

Without a heap, there is no fragmentation, no "out of memory" after three months, no unexpected waiting. Everything that the program will ever need is known when linking. If it does not fit, **the linker** complains, not the customer.

For the stack, there is a danger: it grows from top to bottom, and at some point into the variables. The linker `flip-link` turns the arrangement round. Then a stack overflow runs against the end of the memory, and leads to a clean stop.

### Drivers for all chips: embedded-hal

A temperature sensor hangs on two wires (I²C). Its driver should run on every chip. For this, there are the traits of `embedded-hal`: "something that can speak I²C". The driver only demands the trait, and the HAL of the chip fulfils it.

And there is a wonderful consequence: you can test the driver on the **PC**, with a played-in conversation.

```bash
cd ..
cargo new --lib tmp102 -q
cd tmp102
cargo add embedded-hal -q
cargo add --dev embedded-hal-mock --features eh1 -q
```

```rust title="src/lib.rs"
//! A driver for the temperature sensor TMP102.
#![no_std]
#![forbid(unsafe_code)]

use embedded_hal::i2c::I2c;

const ADDRESS: u8 = 0x48;
const TEMPERATURE: u8 = 0x00;

pub struct Tmp102<B> {
    bus: B,
}

impl<B: I2c> Tmp102<B> {
    pub fn new(bus: B) -> Self {
        Tmp102 { bus }
    }

    /// The temperature in thousandths of a degree. No decimal numbers: the chip has no unit for them.
    pub fn millidegrees(&mut self) -> Result<i32, B::Error> {
        let mut answer = [0; 2];
        self.bus.write_read(ADDRESS, &[TEMPERATURE], &mut answer)?;
        // 12 bits, left-aligned, in steps of 0.0625 degrees. The shift keeps the sign.
        let steps = i32::from(i16::from_be_bytes(answer) >> 4);
        Ok(steps * 625 / 10)
    }

    /// Gives the bus back.
    pub fn release(self) -> B {
        self.bus
    }
}

#[cfg(test)]
mod tests {
    use super::Tmp102;
    use embedded_hal_mock::eh1::i2c::{Mock, Transaction};

    #[test]
    fn reads_warm_and_cold() {
        let mut bus = Mock::new(&[
            Transaction::write_read(0x48, [0].into(), [0x5b, 0x00].into()),
            Transaction::write_read(0x48, [0].into(), [0xe7, 0x00].into()),
        ]);
        let mut sensor = Tmp102::new(bus.clone());
        assert_eq!(sensor.millidegrees().unwrap(), 91_000);
        assert_eq!(sensor.millidegrees().unwrap(), -25_000);
        bus.done();
    }
}
```

```bash
cargo test -q 2>/dev/null | grep 'test result' | head -1
cargo build -q --target thumbv7m-none-eabi && echo "also builds for the chip"
cd ../bruna
```

```text title="Example run"
test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
also builds for the chip
```

On crates.io there are drivers for hundreds of components, written once, usable everywhere. In C, there is one per manufacturer and chip.

### async without an operating system: Embassy

A device often waits for many things at the same time: button, timer, sensor. In C, people take a small real-time operating system for it. In Rust, `async` is enough: the state machines from [stage 5](/programming/rust/31-how-async-works/) need no heap, and the executor of **Embassy** sleeps when nobody has anything to do.

We build the only thing that is missing ourselves: a `Future` that waits for ticks.

```bash
cargo add embassy-executor --features platform-cortex-m,executor-thread -q
```

```rust title="src/main.rs"
#![no_std]
#![no_main]

use core::cell::RefCell;
use core::fmt::Write;
use core::future::poll_fn;
use core::sync::atomic::{AtomicU32, Ordering::Relaxed};
use core::task::{Poll, Waker};
use cortex_m_rt::exception;
use cortex_m_semihosting::{debug, hio};
use critical_section::Mutex;
use embassy_executor::Spawner;
use panic_halt as _;

static TICKS: AtomicU32 = AtomicU32::new(0);
static SLEEPERS: Mutex<RefCell<heapless::Vec<Waker, 4>>> = Mutex::new(RefCell::new(heapless::Vec::new()));

#[exception]
fn SysTick() {
    TICKS.fetch_add(1, Relaxed);
    // Wake everybody. Whoever is not ready yet lies down again.
    critical_section::with(|cs| SLEEPERS.borrow_ref_mut(cs).drain(..).for_each(Waker::wake));
}

async fn wait(ticks: u32) {
    let end = TICKS.load(Relaxed) + ticks;
    poll_fn(|context| {
        // Register first, then look. Otherwise a tick in between would be lost.
        critical_section::with(|cs| {
            let _ = SLEEPERS.borrow_ref_mut(cs).push(context.waker().clone());
        });
        if TICKS.load(Relaxed) >= end { Poll::Ready(()) } else { Poll::Pending }
    })
    .await
}

fn say(text: &str) {
    let mut out = hio::hstdout().unwrap();
    writeln!(out, "{:>3}: {text}", TICKS.load(Relaxed)).unwrap();
}

#[embassy_executor::task]
async fn lamp() {
    loop {
        say("lamp blinks");
        wait(20).await;
    }
}

#[embassy_executor::main]
async fn main(spawner: Spawner) {
    let mut timer = cortex_m::Peripherals::take().unwrap().SYST;
    timer.set_clock_source(cortex_m::peripheral::syst::SystClkSource::Core);
    timer.set_reload(12_000_000 / 100 - 1);
    timer.enable_counter();
    timer.enable_interrupt();

    spawner.spawn(lamp().unwrap());
    wait(10).await;
    say("pump on");
    wait(25).await;
    say("pump off");
    debug::exit(debug::EXIT_SUCCESS);
}
```

```bash
cargo run -q --release < /dev/null
arm-none-eabi-size target/thumbv7m-none-eabi/release/bruna | awk 'NR == 2 {print "program " $1 ", variables " $2 + $3 " bytes"}'
```

```text title="Example run"
Timer with period zero, disabling
  0: lamp blinks
 10: pump on
 20: lamp blinks
 35: pump off
program 4556, variables 140 bytes
```

Two tasks run "at the same time", on one core, without an operating system. In a real project, you would take `embassy-time` instead of our `wait`. It is made for the timers of the known chips.

## Worked example

Bruna's new program. We separate two things strictly: **deciding** and **doing**. The deciding is an ordinary library without hardware. So it can be tested on the PC, quickly and completely.

```bash
cd ..
cargo new --lib brain -q
```

```rust title="brain/src/lib.rs"
//! What Bruna decides. No hardware, no time, no text.
#![no_std]
#![forbid(unsafe_code)]

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Drink {
    Latte,
    Tea,
}

impl Drink {
    pub fn water_ml(self) -> u32 {
        match self {
            Drink::Latte => 60,
            Drink::Tea => 250,
        }
    }
}

/// What happens outside.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Event {
    Button(Drink),
    /// Ten times per second.
    Tick { degrees: u32 },
    WaterRefilled,
}

/// What Bruna is to do.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Action {
    Nothing,
    HeatingOn,
    /// Heating off, pump on.
    PumpOn,
    PumpOff { cups: u32 },
    ReportNoWater,
    ReportBroken,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum State {
    Ready,
    Heating { drink: Drink, ticks: u32 },
    Pumping { left_ml: u32 },
    Broken,
}

pub struct Bruna {
    state: State,
    water_ml: u32,
    cups: u32,
}

const TANK_ML: u32 = 2_000;
const HOT: u32 = 91;
const ML_PER_TICK: u32 = 20;
/// Whoever is not hot after 60 seconds has a broken heating.
const LONGEST_HEATING: u32 = 600;

impl Bruna {
    pub const fn new() -> Self {
        Bruna { state: State::Ready, water_ml: TANK_ML, cups: 0 }
    }

    pub fn handle(&mut self, event: Event) -> Action {
        let (state, action) = match (self.state, event) {
            (State::Broken, _) => (State::Broken, Action::Nothing),
            (state, Event::WaterRefilled) => {
                self.water_ml = TANK_ML;
                (state, Action::Nothing)
            }
            (State::Ready, Event::Button(drink)) if self.water_ml < drink.water_ml() => {
                (State::Ready, Action::ReportNoWater)
            }
            (State::Ready, Event::Button(drink)) => (State::Heating { drink, ticks: 0 }, Action::HeatingOn),
            (State::Heating { drink, .. }, Event::Tick { degrees }) if degrees >= HOT => {
                (State::Pumping { left_ml: drink.water_ml() }, Action::PumpOn)
            }
            (State::Heating { ticks: LONGEST_HEATING, .. }, Event::Tick { .. }) => {
                (State::Broken, Action::ReportBroken)
            }
            (State::Heating { drink, ticks }, Event::Tick { .. }) => {
                (State::Heating { drink, ticks: ticks + 1 }, Action::Nothing)
            }
            (State::Pumping { left_ml }, Event::Tick { .. }) => {
                let now = left_ml.min(ML_PER_TICK);
                self.water_ml = self.water_ml.saturating_sub(now);
                if left_ml == now {
                    self.cups = self.cups.saturating_add(1);
                    (State::Ready, Action::PumpOff { cups: self.cups })
                } else {
                    (State::Pumping { left_ml: left_ml - now }, Action::Nothing)
                }
            }
            // Impatient people press several times. One cup is enough.
            (state, Event::Button(_)) | (state @ State::Ready, Event::Tick { .. }) => (state, Action::Nothing),
        };
        self.state = state;
        action
    }
}

impl Default for Bruna {
    fn default() -> Self {
        Self::new()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn make(bruna: &mut Bruna, drink: Drink) -> Action {
        assert_eq!(bruna.handle(Event::Button(drink)), Action::HeatingOn);
        assert_eq!(bruna.handle(Event::Tick { degrees: 91 }), Action::PumpOn);
        loop {
            match bruna.handle(Event::Tick { degrees: 91 }) {
                Action::Nothing => {}
                action => return action,
            }
        }
    }

    #[test]
    fn counts_beyond_255() {
        let mut bruna = Bruna::new();
        for cups in 1..=300 {
            bruna.handle(Event::WaterRefilled);
            assert_eq!(make(&mut bruna, Drink::Latte), Action::PumpOff { cups });
        }
    }

    #[test]
    fn eight_teas_and_then_the_tank_is_empty() {
        let mut bruna = Bruna::new();
        for cups in 1..=8 {
            assert_eq!(make(&mut bruna, Drink::Tea), Action::PumpOff { cups });
        }
        assert_eq!(bruna.handle(Event::Button(Drink::Latte)), Action::ReportNoWater);
    }

    #[test]
    fn a_broken_heating_does_not_heat_for_ever() {
        let mut bruna = Bruna::new();
        bruna.handle(Event::Button(Drink::Tea));
        let ticks = (1..).find(|_| bruna.handle(Event::Tick { degrees: 20 }) == Action::ReportBroken);
        assert_eq!(ticks, Some(601));
        assert_eq!(bruna.handle(Event::Button(Drink::Tea)), Action::Nothing);
    }
}
```

```bash
(cd brain && cargo clippy -q --all-targets && cargo test -q 2>/dev/null | grep 'test result' | head -1)
```

```text title="Example run"
test result: ok. 3 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
```

Now the doing. The board has no buttons, so the letters `l` and `t` on the serial line play the buttons, and `q` ends the emulator. The heating we simulate: one degree per tick.

```bash
cd bruna
cargo add brain --path ../brain -q
```

```rust title="src/main.rs"
#![no_std]
#![no_main]

use brain::{Action, Bruna, Drink, Event};
use core::fmt::Write;
use core::panic::PanicInfo;
use core::sync::atomic::{AtomicBool, Ordering::Relaxed};
use cortex_m_rt::{entry, exception};
use cortex_m_semihosting::debug;

static TICK: AtomicBool = AtomicBool::new(false);

#[exception]
fn SysTick() {
    TICK.store(true, Relaxed);
}

/// The serial port. From here on, nobody else touches the registers.
struct Uart;

impl Uart {
    const DATA: *mut u32 = 0x4000_C000 as *mut u32;
    const FLAGS: *const u32 = 0x4000_C018 as *const u32;

    fn read(&mut self) -> Option<u8> {
        // SAFETY: the registers exist on this chip. Bit 4: nothing has arrived.
        unsafe { (Self::FLAGS.read_volatile() & 1 << 4 == 0).then(|| Self::DATA.read_volatile() as u8) }
    }
}

impl Write for Uart {
    fn write_str(&mut self, text: &str) -> core::fmt::Result {
        for byte in text.bytes() {
            // SAFETY: as above. Bit 5: the send buffer is full.
            unsafe {
                while Self::FLAGS.read_volatile() & 1 << 5 != 0 {}
                Self::DATA.write_volatile(u32::from(byte));
            }
        }
        Ok(())
    }
}

#[entry]
fn main() -> ! {
    let mut timer = cortex_m::Peripherals::take().unwrap().SYST;
    timer.set_clock_source(cortex_m::peripheral::syst::SystClkSource::Core);
    timer.set_reload(12_000_000 / 100 - 1); // Ten times faster than in reality, so that we need not wait.
    timer.enable_counter();
    timer.enable_interrupt();

    let mut uart = Uart;
    let mut bruna = Bruna::new();
    let (mut degrees, mut heating) = (80, false);
    let _ = writeln!(uart, "ready");

    loop {
        cortex_m::asm::wfi();
        if !TICK.swap(false, Relaxed) {
            continue;
        }
        degrees = if heating { degrees + 1 } else { degrees.max(81) - 1 };

        let button = match uart.read() {
            Some(b'l') => Some(Drink::Latte),
            Some(b't') => Some(Drink::Tea),
            Some(b'q') => {
                debug::exit(debug::EXIT_SUCCESS);
                None
            }
            _ => None,
        };
        let events = [button.map(Event::Button), Some(Event::Tick { degrees })];
        for event in events.into_iter().flatten() {
            let _ = match bruna.handle(event) {
                Action::Nothing => Ok(()),
                Action::HeatingOn => {
                    heating = true;
                    writeln!(uart, "heating")
                }
                Action::PumpOn => {
                    heating = false;
                    writeln!(uart, "{degrees} degrees, pump on")
                }
                Action::PumpOff { cups } => writeln!(uart, "cup number {cups}, enjoy it"),
                Action::ReportNoWater => writeln!(uart, "please refill the water"),
                Action::ReportBroken => {
                    heating = false;
                    writeln!(uart, "please call Lena")
                }
            };
        }
        // Here, on a real board: feed the watchdog. If we ever get stuck, it restarts the chip.
    }
}

#[panic_handler]
fn panic(info: &PanicInfo) -> ! {
    // On a real board, the most important thing comes first: heating off, pump off.
    let _ = writeln!(Uart, "{info}");
    debug::exit(debug::EXIT_FAILURE);
    loop {}
}
```

We press the buttons: Latte, impatiently Latte once more, then Tea.

```bash
cargo build -q --release
(sleep 0.5; printf l; sleep 0.05; printf l; sleep 0.6; printf t; sleep 0.8; printf q) | cargo run -q --release
arm-none-eabi-size target/thumbv7m-none-eabi/release/bruna | awk 'NR == 2 {print "program " $1 ", variables " $2 + $3 " bytes"}'
cd ..
```

```text title="Example run"
Timer with period zero, disabling
ready
heating
91 degrees, pump on
cup number 1, enjoy it
heating
91 degrees, pump on
cup number 2, enjoy it
program 4248, variables 4 bytes
```

All three old faults are gone. And not because somebody has been careful, but because of the way it is built:

1. **The counter:** `u32` and `saturating_add`. The test makes 300 cups.
2. **The names of old drinks:** there is no memory any more that somebody forgot to initialise. `Drink` is an enum, not a pointer into the past.
3. **Stopping every second Tuesday:** no heap, so no leak. And if something is stuck after all, the watchdog restarts it.

Mira presses the button. It hums. It smells of coffee.

**What you should remember:** Without an operating system, `core` is left, and that is most of Rust. Registers are addresses, always volatile. An interrupt is like a second thread. Separate deciding from doing, and test the deciding on the PC.

## Demo lab

1. `./49-embedded/setup.sh`, then `cd ~/rust-labs/49-embedded`. You need the target `thumbv7m-none-eabi` and `qemu-system-arm`.
2. You build the lamp of the machine: it shows by **Morse code** what is wrong. `morse/` is the library without hardware, `lamp/` the program for the chip.
3. In `morse`, you write an iterator that makes "on for so long, off for so long" out of a text. Without a heap, without `std`.
4. In `lamp`, you connect it with the timer interrupt. The "lamp" is a letter on the serial line.
5. `cargo test` in `morse/` on the PC, `cargo run` in `lamp/` on the emulated chip. `./check.sh` does both.
6. Compare with the solution, then `./49-embedded/teardown.sh`.

## Exercises

**Recall**

1. What is in `core`, what is in `alloc`, and what is only in `std`?
2. Why does `main` have the return type `!` here?
3. What does `volatile` mean?

**Apply**

4. Write a line that reads the register at 0x4000_4000, and sets bit 3 in it without changing the others.
5. How do you make a crate `no_std`, but nevertheless allow tests?
6. How do you find out which function needs the most space in the flash?

**Troubleshoot**

7. The linker says: `section '.bss' will not fit in region 'RAM'`. What do you do?
8. A program works in debug, but in release it hangs in `while !READY {}`. `READY` is changed in an interrupt with `static mut`. Why?
9. The chip restarts itself every two seconds. What do you suspect first?

**Design**

10. Which decisions of a heating controller do you put into the library without hardware, and which ones not?
11. How do you get a new program onto 40 coffee machines without endangering them? Name three protective measures.
12. When do you take Linux on a small computer instead of a microcontroller?

<details>
<summary>Solutions</summary>

1. `core`: types, traits, iterators, atomics, without any requirement. `alloc`: `Box`, `Vec`, `String`, needs a heap. `std`: files, network, threads, clock, `HashMap`, needs an operating system.
2. Nobody has called it, so there is nobody to whom it could return.
3. Every access is really carried out, exactly as often and in the order in which it is written.
4. `unsafe { let r = 0x4000_4000 as *mut u32; r.write_volatile(r.read_volatile() | 1 << 3); }`. If an interrupt changes the same register, put it into a critical section.
5. `#![no_std]` is enough. The test crate brings `std` along itself. If the tests in the crate need `std`: `#![cfg_attr(not(test), no_std)]`.
6. `cargo bloat --release` (`cargo install cargo-bloat`), or `arm-none-eabi-nm --size-sort -S`.
7. Too many or too large variables. Make buffers smaller. Move fixed tables with `static X: [..]` (without `mut`) into the flash. Look with `arm-none-eabi-nm -S --size-sort` for the largest one.
8. The compiler assumes that nobody else changes the variable, reads it once and loops for ever. It is a data race. Repair: `AtomicBool`.
9. The watchdog: the main loop does not feed it, because it is stuck somewhere. Or a panic with a restart. Read the register with the reason of the reset.
10. In: when it heats, limits, states, counting. Not in: reading registers, time, output.
11. A signature that the bootloader checks. Two places in the flash, and going back if the new one does not report "I am fine". First one machine, then five, then all.
12. If you need a network with TLS, a file system, a screen, or several independent programs. Not if it must start in milliseconds, react within microseconds, or run for years with one battery.

</details>

## Break-fix scenario

Time limit: 25 minutes. `./49-embedded/break.sh`, then `~/rust-labs/49-embedded-broken`.

**The message:** "The new program for the grinder runs on the board. About every eleven minutes, it shows a grinding time of 0. And after a while, the display stands still completely."

<details>
<summary>Solution</summary>

1. The first fault can be found on the PC: `cargo test` in `clock/`. The clock counts hundredths of a second in a `u16`, so it begins again at 0 after 655.35 seconds: eleven minutes. If the grinder starts before that and ends after it, `now` is smaller than `start`, and `saturating_sub` makes a 0 out of it. Repair: `now.wrapping_sub(start)`. It gives the right difference even across the overflow, as long as less than one full round lies in between.
2. The second one is seen only on the chip (`./check.sh`): it prints four values, and then nothing more. In the interrupt, there is an `.unwrap()` after `push` into a `heapless::Vec` with 8 places. At the ninth value: panic, and the panic handler does nothing but `loop {}`.
3. Repair: remove the oldest value when it is full. And the panic handler prints the reason, and then restarts the chip (`cortex_m::peripheral::SCB::sys_reset()`), instead of standing still for ever.
4. Lesson: on a device, "it stops with an error" is no solution. Think for every limit about what is to happen when it is reached.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 8 of 10. Explain any wrong answer to yourself before you continue.

```quiz
? Which library is left with no_std?
= core
! alloc can be added if you provide a heap.

? What does the return type ! mean?
+ The function never returns
- The function may fail
- The function is unsafe
! There is nobody to whom main could return.

? Why must registers be accessed with volatile?
+ Otherwise the compiler may leave out or combine accesses
- Because they are slow
- Because they are encrypted
! For ordinary memory, that would be allowed.

? A variable is used by main and by an interrupt. What do you need?
- static mut
+ An atomic, or a Mutex with a critical section
- Nothing, there is only one core
! An interrupt can break in between any two instructions.

? Which crate offers Vec and String with a fixed capacity?
= heapless
! push gives an error when it is full.

? What does a watchdog do?
- It checks the types
+ It restarts the chip if the program does not report in time
- It protects against thieves
! It saved Pathfinder on Mars.

? What does embedded-hal contain?
- Drivers for all sensors
+ Traits such as I2c, so that drivers run on every chip
- An operating system
! And you can test them on the PC with a mock.

? Which file tells the linker where flash and RAM are?
= memory.x
! The numbers come from the data sheet.

? How does the framework that brings async onto microcontrollers call itself?
= Embassy | embassy
! Its executor sleeps when nobody has anything to do.

? Where do you test the state machine of a device best?
- Only on the real device
+ As a library without hardware, on the PC
- Not at all
! Deciding and doing belong in separate places.
```

## Common mistakes

| Mistake | Effect | Better |
| --- | --- | --- |
| Long work in an interrupt | Others are lost | Only make a note, work in the main loop |
| `static mut` | Data race, hanging in release | Atomic, `Mutex` with `critical_section` |
| `unwrap()` in the main loop | The device stands still | Handle it, and a watchdog |
| Formatting everything | Flash is full | `defmt` |
| Calculating time with `now > end` | Error at the overflow | `now.wrapping_sub(start) >= duration` |
| Logic and registers mixed | Can be tested only on the device | Two crates |

## In production

- Onto a real chip: `probe-rs run --chip NAME` flashes, starts, and shows the output of `defmt`. Set it as the `runner`, and `cargo run` works as here.
- In the panic handler, first bring everything into a safe state (heating off), then report, then restart.
- Updates over the air: a bootloader with two places (`embassy-boot`), signed images, and a way back.
- For safety-critical devices (cars, medicine), there is **Ferrocene**, a certified Rust compiler.

## The same idea in other languages

| | Rust | C | MicroPython | Go (TinyGo) |
| --- | --- | --- | --- | --- |
| Smallest program | About 1 KB | About 0.5 KB | 300 KB with the interpreter | About 10 KB |
| Memory errors | Impossible, except in `unsafe` | Everyday life | Impossible | Impossible |
| Hardware as types | Yes, one owner | No | No | No |
| Waiting for several things | `async`, Embassy | RTOS or by hand | `asyncio` | Goroutines |
| Garbage collector | None | None | Yes | Yes |

## Oral questions

1. What happens between "power on" and the first line of `main`? (See [Mental model](#mental-model), [The board](#the-board).)
2. How do main program and interrupt share data safely? ([Interrupts](#interrupts-somebody-rings))
3. Why is it a good idea to do without a heap here? ([No heap](#no-heap-a-virtue))
4. How do you test embedded software without a device? ([Drivers for all chips](#drivers-for-all-chips-embedded-hal), [Worked example](#worked-example))
5. What did the engineers learn from the restarts of Pathfinder? ([Why this matters](#why-this-matters))

## Primary sources

- [The Embedded Rust Book](https://docs.rust-embedded.org/book/) and [Discovery](https://docs.rust-embedded.org/discovery-mb2/), for the micro:bit
- [Embassy](https://embassy.dev/)
- [cortex-m-rt](https://docs.rs/cortex-m-rt), [embedded-hal](https://docs.rs/embedded-hal), [heapless](https://docs.rs/heapless)
- [awesome-embedded-rust](https://github.com/rust-embedded/awesome-embedded-rust): lists of chips and drivers
- [Mike Jones: What really happened on Mars?](https://www.cs.unc.edu/~anderson/teach/comp790/papers/mars_pathfinder_long_version.html)

```next
win Bruna is running. With your program. She counts to 300 and further, she never shows old drinks again, and next Tuesday she will simply go on. Twelve years late, R. can go into retirement.
hook "Can one see that in the browser, too?" asks Ben. "Like, as an animation on our website? With the **same** program that is in the machine?" Lena wants to say no. Then she thinks of the crate `brain`, that needs no hardware, no operating system and no heap. And she begins to grin.
/programming/rust/50-webassembly/ | WebAssembly
```
