//! Never ends.
#![no_std]

#[unsafe(no_mangle)]
pub extern "C" fn buffer() -> usize {
    1024
}

#[unsafe(no_mangle)]
pub extern "C" fn filter(length: usize) -> u64 {
    loop {
        core::hint::black_box(length);
    }
}

#[panic_handler]
fn panic(_info: &core::panic::PanicInfo) -> ! {
    core::arch::wasm32::unreachable()
}
