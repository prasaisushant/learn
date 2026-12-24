//! The lamp of the machine: it says what is missing.
#![no_std]
#![no_main]

use core::fmt::Write;
use core::panic::PanicInfo;
use core::sync::atomic::{AtomicU32, Ordering::Relaxed};
use cortex_m::peripheral::syst::SystClkSource;
use cortex_m_rt::{entry, exception};
use cortex_m_semihosting::debug;

static TICKS: AtomicU32 = AtomicU32::new(0);

#[exception]
fn SysTick() {
    TICKS.fetch_add(1, Relaxed);
}

/// The serial port.
struct Uart;

impl Write for Uart {
    fn write_str(&mut self, text: &str) -> core::fmt::Result {
        const DATA: *mut u32 = 0x4000_C000 as *mut u32;
        const FLAGS: *const u32 = 0x4000_C018 as *const u32;
        for byte in text.bytes() {
            // SAFETY: the registers exist on this chip. Bit 5: the send buffer is full.
            unsafe {
                while FLAGS.read_volatile() & 1 << 5 != 0 {}
                DATA.write_volatile(u32::from(byte));
            }
        }
        Ok(())
    }
}

/// Sleeps for a number of ticks.
fn wait(ticks: u32) {
    let start = TICKS.load(Relaxed);
    while TICKS.load(Relaxed).wrapping_sub(start) < ticks {
        cortex_m::asm::wfi();
    }
}

/// The lamp shows `sign` for so many units, one letter for each tick.
fn show(sign: &str, units: u8) {
    for _ in 0..units {
        let _ = Uart.write_str(sign);
        wait(1);
    }
}

#[entry]
fn main() -> ! {
    let mut timer = cortex_m::Peripherals::take().unwrap().SYST;
    timer.set_clock_source(SystClkSource::Core);
    timer.set_reload(12_000_000 / 100 - 1); // 100 ticks per second
    timer.clear_current();
    timer.enable_counter();
    timer.enable_interrupt();

    for flash in morse::flashes("no h2o") {
        show("#", flash.on);
        show(".", flash.off);
    }
    let _ = writeln!(Uart);
    debug::exit(debug::EXIT_SUCCESS);
    loop {}
}

#[panic_handler]
fn panic(info: &PanicInfo) -> ! {
    let _ = writeln!(Uart, "{info}");
    debug::exit(debug::EXIT_FAILURE);
    loop {}
}
