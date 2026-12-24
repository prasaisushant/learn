//! Claims that its answer lies far outside of its memory.
#![no_std]

#[unsafe(no_mangle)]
pub extern "C" fn buffer() -> usize {
    1024
}

#[unsafe(no_mangle)]
pub extern "C" fn filter(_length: usize) -> u64 {
    0xffff_fff0 << 32 | 1000
}

#[panic_handler]
fn panic(_info: &core::panic::PanicInfo) -> ! {
    core::arch::wasm32::unreachable()
}
