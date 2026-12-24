#![no_std]
#![no_main]

use aya_ebpf::macros::{map, raw_tracepoint};
use aya_ebpf::maps::{PerCpuHashMap, RingBuf};
use aya_ebpf::programs::RawTracePointContext;

/// A message for each start.
#[map]
static STARTS: RingBuf = RingBuf::with_byte_size(256 * 1024, 0);

/// How often was each name started? One value per core.
#[map]
static COUNTS: PerCpuHashMap<[u8; 16], u64> = PerCpuHashMap::with_max_entries(1024, 0);

/// Runs in the new program, just before its first instruction. The name is already the new one.
#[raw_tracepoint(tracepoint = "sched_process_exec")]
pub fn started(_ctx: RawTracePointContext) -> i32 {
    // TODO: count the name in COUNTS, and send a `starts_common::Start` through STARTS.
    let _ = (&STARTS, &COUNTS);
    0
}

#[panic_handler]
fn panic(_info: &core::panic::PanicInfo) -> ! {
    loop {}
}

#[unsafe(link_section = "license")]
#[unsafe(no_mangle)]
static LICENSE: [u8; 13] = *b"Dual MIT/GPL\0";
