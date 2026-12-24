#![no_std]
#![no_main]

use aya_ebpf::bindings::pt_regs;
use aya_ebpf::helpers::{
    bpf_get_current_pid_tgid, bpf_probe_read_kernel, bpf_probe_read_user_str_bytes,
};
use aya_ebpf::macros::{map, raw_tracepoint};
use aya_ebpf::maps::PerCpuArray;
use aya_ebpf::programs::RawTracePointContext;

const OPENAT: u64 = 257;

/// Whom do we watch? Set by the ordinary program.
#[unsafe(no_mangle)]
static WATCHED: u32 = 0;

/// How many files were opened.
#[map]
static OPENED: PerCpuArray<u64> = PerCpuArray::with_max_entries(1, 0);
/// How long are their names? The last place is for everything from 63 characters on.
#[map]
static LENGTHS: PerCpuArray<[u64; 64]> = PerCpuArray::with_max_entries(1, 0);
/// Scratch pad: our stack has only 512 bytes.
#[map]
static NAME: PerCpuArray<[u8; 256]> = PerCpuArray::with_max_entries(1, 0);

#[raw_tracepoint(tracepoint = "sys_enter")]
pub fn opened(ctx: RawTracePointContext) -> i32 {
    // SAFETY: a fixed value. `read_volatile` keeps the compiler from assuming the 0 from above.
    let watched = unsafe { core::ptr::read_volatile(&WATCHED) };
    if ctx.arg::<u64>(1) == OPENAT && (bpf_get_current_pid_tgid() >> 32) as u32 == watched {
        let _ = count(&ctx);
    }
    0
}

fn count(ctx: &RawTracePointContext) -> Option<()> {
    let opened = OPENED.get_ptr_mut(0)?;
    // SAFETY: not null, and it belongs to this core alone.
    unsafe { *opened += 1 };

    let registers: *const pt_regs = ctx.arg(0);
    // SAFETY: the helper checks the address itself.
    let name = unsafe { bpf_probe_read_kernel(&raw const (*registers).rsi).ok()? } as *const u8;
    let buffer = NAME.get_ptr_mut(0)?;
    // SAFETY: the buffer is not null, and it belongs to this core alone.
    let length = unsafe {
        bpf_probe_read_user_str_bytes(name, &mut *buffer)
            .ok()?
            .len()
    };

    let lengths = LENGTHS.get_ptr_mut(0)?;
    // SAFETY: not null. `min` makes sure that the place is inside the array.
    unsafe { *lengths.cast::<u64>().add(length.min(63)) += 1 };
    Some(())
}

#[panic_handler]
fn panic(_info: &core::panic::PanicInfo) -> ! {
    loop {}
}

#[unsafe(link_section = "license")]
#[unsafe(no_mangle)]
static LICENSE: [u8; 13] = *b"Dual MIT/GPL\0";
