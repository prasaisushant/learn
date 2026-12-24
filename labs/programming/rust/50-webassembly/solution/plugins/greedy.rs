//! Wants more and more memory. If it does not get any, it says so in its answer.
#![no_std]

#[unsafe(no_mangle)]
pub extern "C" fn buffer() -> usize {
    1024
}

#[unsafe(no_mangle)]
pub extern "C" fn filter(_length: usize) -> u64 {
    // One page has 64 KB.
    while core::arch::wasm32::memory_grow(0, 16) != usize::MAX {}
    let pages = core::arch::wasm32::memory_size(0);
    let text: &[u8] = if pages <= 32 { b"stopped" } else { b"I have got it all" };
    (text.as_ptr() as u64) << 32 | text.len() as u64
}

#[panic_handler]
fn panic(_info: &core::panic::PanicInfo) -> ! {
    core::arch::wasm32::unreachable()
}
