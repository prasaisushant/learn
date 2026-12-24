//! Remembers the last grinding times, and shows them.
#![no_std]
#![no_main]

use core::cell::RefCell;
use core::fmt::Write;
use core::panic::PanicInfo;
use core::sync::atomic::{AtomicU32, Ordering::Relaxed};
use cortex_m::peripheral::syst::SystClkSource;
use cortex_m_rt::{entry, exception};
use cortex_m_semihosting::debug;
use critical_section::Mutex;
use heapless::Vec;

static TICKS: AtomicU32 = AtomicU32::new(0);
static TIMES: Mutex<RefCell<Vec<u16, 8>>> = Mutex::new(RefCell::new(Vec::new()));

/// In this test version, a grinding ends at every tick, and each one takes a little longer.
#[exception]
fn SysTick() {
    let tick = TICKS.fetch_add(1, Relaxed) as u16 + 1;
    let time = clock::elapsed(1000, 1000 + 10 * tick);
    critical_section::with(|cs| {
        let mut times = TIMES.borrow_ref_mut(cs);
        if times.is_full() {
            times.remove(0);
        }
        let _ = times.push(time);
    });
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

#[entry]
fn main() -> ! {
    let mut timer = cortex_m::Peripherals::take().unwrap().SYST;
    timer.set_clock_source(SystClkSource::Core);
    timer.set_reload(12_000_000 / 100 - 1);
    timer.clear_current();
    timer.enable_counter();
    timer.enable_interrupt();

    // The display is renewed at every second tick.
    let mut shown = 0;
    while shown < 12 {
        cortex_m::asm::wfi();
        let tick = TICKS.load(Relaxed);
        if tick >= shown + 2 {
            shown = tick;
            let last = critical_section::with(|cs| TIMES.borrow_ref(cs).last().copied());
            let _ = writeln!(Uart, "grinding {shown}: {last:?}");
        }
    }
    debug::exit(debug::EXIT_SUCCESS);
    loop {}
}

#[panic_handler]
fn panic(info: &PanicInfo) -> ! {
    let _ = writeln!(Uart, "{info}");
    cortex_m::peripheral::SCB::sys_reset()
}
