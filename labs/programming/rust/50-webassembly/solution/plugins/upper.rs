//! An honest filter: capital letters.
#![no_std]

static mut BUFFER: [u8; 4096] = [0; 4096];

/// Where the host may put the text.
#[unsafe(no_mangle)]
pub extern "C" fn buffer() -> *mut u8 {
    (&raw mut BUFFER).cast()
}

/// Changes the text. The answer: the position in the upper 32 bits, the length in the lower ones.
#[unsafe(no_mangle)]
pub extern "C" fn filter(length: usize) -> u64 {
    // SAFETY: a module has only one thread, and the host is not running at the same time.
    let text = unsafe { core::slice::from_raw_parts_mut(buffer(), length.min(4096)) };
    text.make_ascii_uppercase();
    (text.as_ptr() as u64) << 32 | text.len() as u64
}

#[panic_handler]
fn panic(_info: &core::panic::PanicInfo) -> ! {
    core::arch::wasm32::unreachable()
}
