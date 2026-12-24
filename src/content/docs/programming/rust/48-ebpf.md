---
title: eBPF
description: Small, checked programs inside the running kernel, written in Rust with Aya. Counting system calls, watching opened files, measuring latency, dropping packets with XDP, and understanding the verifier.
sidebar:
  label: eBPF
  order: 48
---

*Tested with Rust 1.100.1 and the nightly toolchain, aya 0.16, aya-ebpf 0.3 and bpf-linker 0.13 on Ubuntu 24.04, kernel 6.18. Time: about 120 minutes with the lab.*

```story
Friday, 7:40 pm. Everything is slow, and nobody knows why. `strace` would show it, but it holds up every slip, and then the kitchen stands still completely.
Emil knows somebody from the health office. She may go into the kitchen at any time. "But they have strict rules for her", he says. "Before she goes in, somebody checks every single step that she is going to take. She may count, look and write into her notebook. She may never stand in the way. And she must come out again, guaranteed."
"And if somebody does not believe that she will come out again?" "Then she does not get in at all."
```

```guess
? You load a program into the kernel that contains an error: it reads behind the end of a buffer. What happens?
- The computer crashes
- The kernel ends the program as soon as it happens
+ The kernel refuses to load it, before a single line has run
! The kernel contains a checker, the **verifier**. It goes through every path of the program in advance. What it can't prove to be harmless does not get in. You already know such a strict colleague.
```

## The basics first

### Why into the kernel at all?

On the page before, you have seen: everything important goes through the kernel. Every file, every packet, every start of a program. So whoever could write down there "count this" would see everything, of **all** programs, without changing any of them.

Until 2014, there were two ways: change the kernel (takes years), or write a kernel module (one error, and the machine stands still). **eBPF** is the third:

```cards
file | A small program | You write it in Rust or C. It is translated into *bytecode*, a simple language of its own with 11 registers.
shield | The verifier | The kernel checks it: does it always end? Does it only read permitted memory? Otherwise it is refused.
gear | A hook | It is hung onto an event: a system call, a packet, a function of the kernel, a timer.
box | A map | Its notebook. The kernel side writes into it, your ordinary program reads it.
```

Technology of this kind is behind Cilium (network in Kubernetes), Falco and Tetragon (security), Pixie and Parca (observation), and Cloudflare's protection against attacks.

### Two programs, one project

An eBPF project always consists of two parts:

- the **kernel part**: `no_std`, without memory allocation, translated for the target `bpfel-unknown-none`
- the **ordinary part**: loads the kernel part, hangs it onto a hook, reads the maps

We use **Aya**. It is written completely in Rust, and needs neither C nor kernel headers. The tools that are needed once:

```bash norun
rustup toolchain install nightly --component rust-src
cargo install bpf-linker
```

(If `bpf-linker` does not want to be built, take the finished file from the releases of the project.)

The skeleton. There is also a template (`cargo generate aya-rs/aya-template`), but by hand you see what belongs to what:

```bash
mkdir kitchen
cd kitchen
cargo new watch -q
cargo new watch-ebpf -q
cat > Cargo.toml << 'END'
[workspace]
members = ["watch", "watch-ebpf"]
default-members = ["watch"]
resolver = "3"
END
cat >> watch-ebpf/Cargo.toml << 'END'
aya-ebpf = "0.3"

[[bin]]
name = "watch"
path = "src/main.rs"
END
cd watch
cargo add aya anyhow libc -q
cargo add --build aya-build anyhow -q
printf '\n[lints.cargo]\nunused_dependencies = "allow"\n' >> Cargo.toml
cd ..
```

```rust title="watch/build.rs"
//! Translates the kernel part and puts it into OUT_DIR.
use aya_build::{Package, Toolchain, build_ebpf};

fn main() -> anyhow::Result<()> {
    let root_dir = concat!(env!("CARGO_MANIFEST_DIR"), "/../watch-ebpf");
    build_ebpf([Package { name: "watch-ebpf", root_dir, ..Default::default() }], Toolchain::default())
}
```

### The first one: who rings most often?

The kernel part. It runs at **every** system call of **every** process:

```rust title="watch-ebpf/src/main.rs"
#![no_std]
#![no_main]

use aya_ebpf::helpers::bpf_get_current_pid_tgid;
use aya_ebpf::macros::{map, raw_tracepoint};
use aya_ebpf::maps::HashMap;
use aya_ebpf::programs::RawTracePointContext;

/// Process number and number of its system calls.
#[map]
static CALLS: HashMap<u32, u64> = HashMap::with_max_entries(10_240, 0);

#[raw_tracepoint(tracepoint = "sys_enter")]
pub fn count(_ctx: RawTracePointContext) -> i32 {
    let pid = (bpf_get_current_pid_tgid() >> 32) as u32;
    match CALLS.get_ptr_mut(&pid) {
        // SAFETY: the pointer comes from the map and is not null. At worst, two cores that
        // count for the same process at the same moment lose one count.
        Some(calls) => unsafe { *calls += 1 },
        None => {
            let _ = CALLS.insert(&pid, &1, 0);
        }
    }
    0
}

/// The verifier makes sure that nobody ever gets here. But the compiler wants to have it.
#[panic_handler]
fn panic(_info: &core::panic::PanicInfo) -> ! {
    loop {}
}

#[unsafe(link_section = "license")]
#[unsafe(no_mangle)]
static LICENSE: [u8; 13] = *b"Dual MIT/GPL\0";
```

And the ordinary part:

```rust title="watch/src/main.rs"
use aya::maps::HashMap;
use aya::programs::RawTracePoint;
use aya::{Ebpf, include_bytes_aligned};
use std::time::Duration;

fn main() -> anyhow::Result<()> {
    // The kernel part is inside our file, like a picture.
    let mut ebpf = Ebpf::load(include_bytes_aligned!(concat!(env!("OUT_DIR"), "/watch")))?;
    let program: &mut RawTracePoint = ebpf.program_mut("count").expect("it is there").try_into()?;
    program.load()?; // Here, the verifier checks it.
    program.attach("sys_enter")?;

    std::thread::sleep(Duration::from_secs(1));

    let calls: HashMap<_, u32, u64> = HashMap::try_from(ebpf.map("CALLS").expect("it is there"))?;
    let mut list: Vec<(u32, u64)> = calls.iter().collect::<Result<_, _>>()?;
    list.sort_by_key(|&(_, count)| std::cmp::Reverse(count));
    println!("processes that have rung: {}", list.len());
    let (pid, count) = list[0];
    print!("the most: {count} times, {}", std::fs::read_to_string(format!("/proc/{pid}/comm"))?);
    Ok(())
} // `ebpf` is dropped: the program is taken out of the kernel again.
```

So that there is something to see, `dd` copies single bytes meanwhile, with two calls for each one:

```bash
cargo build -q
dd if=/dev/zero of=/dev/null bs=1 count=20000000 2> /dev/null &
sudo ./target/debug/watch
kill %1
```

```text title="Example run"
processes that have rung: 7
the most: 6364864 times, dd
```

Millions of calls in one second, and each one was counted **in the kernel**. `dd` has hardly noticed it. With `strace`, it would have become about a hundred times slower.

:::tip[First visit?]
This first program shows the whole principle. After that, read "The verifier" and look at the pictures. Often, somebody has already written what you need: `bpftrace`, `bcc-tools`. Your own program is worth it if it is to run permanently, or to be built into something.
:::

## Why this matters

In May 2025, somebody attacked a customer of Cloudflare, with 7.3 terabits per second. In 45 seconds, 37.4 terabytes arrived: about 9,000 films in high resolution. On an ordinary server, the kernel would have been occupied with unpacking the packets alone. None would have reached a program.

It was defended without a person doing anything. On each server, small eBPF programs hang right behind the network card (**XDP**). They look at the first bytes of every packet, and throw it away before the kernel has even created an object for it. Which pattern is to be thrown away was found by another program, from samples. It had written itself a new eBPF program, and loaded it, while everything was running.

## Objectives

After this page you can:

- explain what eBPF is, and why it is safe
- write a kernel part and an ordinary part with Aya
- exchange data through maps and ring buffers
- understand the messages of the verifier
- measure latency in the kernel
- filter packets with XDP

## Prerequisites

- [Linux from Rust](/programming/rust/47-linux/), [Unsafe Rust](/programming/rust/44-unsafe-rust/)
- Root rights on a Linux machine, kernel 5.15 or later. Best is a virtual machine

## Mental model

```scene
title From your code to an event in the kernel
src file 5,0.8 "watch-ebpf" "Rust"
byte parcel 30,0.8 "Bytecode" "for bpf"
ver shield 55,0.8 "Verifier" "checks every path"
hook gear 80,0.8 "Hook" "sys_enter"
map box 80,2.2 "Map" "the notebook"
user person 30,2.2 "watch" "ordinary program"
src -- byte
byte -- ver
ver -- hook
hook -- map
map -- user
user .. byte
step The compiler makes bytecode out of the kernel part. It is not made for a processor, but for the kernel. | src>byte "bpf-linker" blue | byte
step Your ordinary program hands it over to the kernel with the system call bpf. | user>byte>ver "load" orange | user
step The verifier plays through all paths. Only then is it translated into real machine code (JIT), so that it is quick. | ver>hook "allowed" green | ver
step From now on it runs at every event, no matter who triggers it. It writes into the map. | hook>map "+1" red | hook
step Your program reads the map from time to time. The two never talk directly. | map>user "all counts" green | user
```

## In depth

### The hooks

| Kind | Runs at | Used for |
| --- | --- | --- |
| Tracepoint | Fixed places that the kernel offers | System calls, starts of processes, disk. Stable over versions |
| kprobe, fentry | Nearly any function in the kernel | Details. Can change with each kernel |
| uprobe | A function in an ordinary program | For example, look into OpenSSL before it is encrypted |
| perf event | A timer | Profilers |
| XDP | A packet arrives, before everything else | Protection, load balancer |
| TC | A packet arrives or leaves | Cilium |
| cgroup | A process of a cgroup opens a connection | Rules per container |
| LSM | A decision about rights | Security: can also **prohibit** |

### Events instead of numbers: the ring buffer

A map answers "how many?". For "which ones?", you need a stream of messages. That is what the **ring buffer** is for. Our second program reports each opened file.

Both sides must agree about how a message looks. `#[repr(C)]` fixes the order in memory. We need a third, tiny crate for it that both use:

```bash
cargo new --lib watch-common -q
sed -i 's/"watch-ebpf"\]/"watch-ebpf", "watch-common"]/' Cargo.toml
cat > watch-common/src/lib.rs << 'END'
#![no_std]

/// Somebody opens a file.
#[repr(C)]
pub struct Open {
    pub pid: u32,
    /// How many bytes of `path` are used, with the zero at the end.
    pub length: u32,
    pub program: [u8; 16],
    pub path: [u8; 128],
}
END
(cd watch && cargo add watch-common --path ../watch-common -q)
(cd watch-ebpf && cargo add watch-common --path ../watch-common -q)
```

```rust title="watch-ebpf/src/main.rs"
#![no_std]
#![no_main]

use aya_ebpf::bindings::pt_regs;
use aya_ebpf::helpers::{
    bpf_get_current_comm, bpf_get_current_pid_tgid, bpf_probe_read_kernel, bpf_probe_read_user_str_bytes,
};
use aya_ebpf::macros::{map, raw_tracepoint};
use aya_ebpf::maps::RingBuf;
use aya_ebpf::programs::RawTracePointContext;
use watch_common::Open;

const OPENAT: u64 = 257; // The number of the system call on x86-64

#[map]
static OPENS: RingBuf = RingBuf::with_byte_size(256 * 1024, 0);

#[raw_tracepoint(tracepoint = "sys_enter")]
pub fn opens(ctx: RawTracePointContext) -> i32 {
    // The two arguments of this hook: the saved registers, and the number of the call.
    if ctx.arg::<u64>(1) != OPENAT {
        return 0;
    }
    let _ = report(&ctx);
    0
}

fn report(ctx: &RawTracePointContext) -> Result<(), i32> {
    let registers: *const pt_regs = ctx.arg(0);
    // The second argument of openat is in rsi: a pointer to the name, in the memory of the program.
    // SAFETY: the helper checks the address itself, and gives back an error if it is not valid.
    let name = unsafe { bpf_probe_read_kernel(&raw const (*registers).rsi)? } as *const u8;

    // A place in the ring. If it is full, the message is lost.
    let Some(mut place) = OPENS.reserve::<Open>(0) else { return Ok(()) };
    let open = place.as_mut_ptr();
    // SAFETY: the place belongs to us until `submit`. We fill in all fields that are read later.
    let result = unsafe {
        (*open).pid = (bpf_get_current_pid_tgid() >> 32) as u32;
        (*open).program = bpf_get_current_comm().unwrap_or_default();
        bpf_probe_read_user_str_bytes(name, &mut (*open).path).map(|text| text.len() as u32)
    };
    match result {
        Ok(length) => {
            // SAFETY: as above.
            unsafe { (*open).length = length };
            place.submit(0);
        }
        // Every path must give the place back. The verifier checks this!
        Err(_) => place.discard(0),
    }
    Ok(())
}

#[panic_handler]
fn panic(_info: &core::panic::PanicInfo) -> ! {
    loop {}
}

#[unsafe(link_section = "license")]
#[unsafe(no_mangle)]
static LICENSE: [u8; 13] = *b"Dual MIT/GPL\0";
```

```rust title="watch/src/main.rs"
use aya::maps::RingBuf;
use aya::programs::RawTracePoint;
use aya::{Ebpf, include_bytes_aligned};
use std::time::{Duration, Instant};
use watch_common::Open;

fn main() -> anyhow::Result<()> {
    let mut ebpf = Ebpf::load(include_bytes_aligned!(concat!(env!("OUT_DIR"), "/watch")))?;
    let program: &mut RawTracePoint = ebpf.program_mut("opens").expect("it is there").try_into()?;
    program.load()?;
    program.attach("sys_enter")?;
    println!("watching");

    let mut ring = RingBuf::try_from(ebpf.map_mut("OPENS").expect("it is there"))?;
    let end = Instant::now() + Duration::from_secs(1);
    while Instant::now() < end {
        while let Some(bytes) = ring.next() {
            // SAFETY: the kernel part writes exactly this type, and the ring aligns it to 8 bytes.
            let open = unsafe { &*bytes.as_ptr().cast::<Open>() };
            println!("{:<6} {}", text(&open.program), text(&open.path));
        }
        std::thread::sleep(Duration::from_millis(20));
    }
    Ok(())
}

/// Everything up to the first zero.
fn text(bytes: &[u8]) -> String {
    let end = bytes.iter().position(|&b| b == 0).unwrap_or(bytes.len());
    String::from_utf8_lossy(&bytes[..end]).into_owned()
}
```

```bash
cargo build -q
echo "secret: cinnamon" > recipe.txt
(sleep 0.4; cat recipe.txt; head -c 5 /etc/hostname > /dev/null) > /dev/null &
sudo ./target/debug/watch | grep -E 'watching|^cat .*recipe|^head .*hostname'
```

```text title="Example run"
watching
cat    recipe.txt
head   /etc/hostname
```

`cat` and `head` know nothing about it. With exactly this trick, security programs find out that somebody reads `/etc/shadow`.

A real program would not sleep and look, but wait with `epoll` until something is in the ring. `RingBuf` has a file descriptor for it, and with Tokio you take `AsyncFd`.

### The verifier

The verifier is stricter than the borrow checker. It works at the level of the machine, and must see for **each** access that it is harmless. A classic: a pointer from a map that could be null. We ignore the check:

```bash
cp watch-ebpf/src/main.rs good.rs
cat > watch-ebpf/src/main.rs << 'END'
#![no_std]
#![no_main]
use aya_ebpf::macros::{map, raw_tracepoint};
use aya_ebpf::maps::HashMap;
use aya_ebpf::programs::RawTracePointContext;

#[map]
static CALLS: HashMap<u32, u64> = HashMap::with_max_entries(1024, 0);

#[raw_tracepoint(tracepoint = "sys_enter")]
pub fn opens(_ctx: RawTracePointContext) -> i32 {
    // "Process 1 is always in the map, I don't need to check that."
    let pointer = CALLS.get_ptr_mut(&1).map_or(core::ptr::null_mut(), |p| p);
    // SAFETY: wrong!
    unsafe { *pointer += 1 };
    0
}

#[panic_handler]
fn panic(_info: &core::panic::PanicInfo) -> ! {
    loop {}
}

#[unsafe(link_section = "license")]
#[unsafe(no_mangle)]
static LICENSE: [u8; 13] = *b"Dual MIT/GPL\0";
END
cargo build -q
sudo ./target/debug/watch 2>&1 | grep -vE '^$|verification time|stack depth' | head -20
mv good.rs watch-ebpf/src/main.rs
```

```text title="Example run"
Error: the BPF_PROG_LOAD syscall returned Permission denied (os error 13). Verifier output: arg#0 reference type('UNKNOWN ') size cannot be determined: -22
0: R1=ctx() R10=fp0
; fun(map, key) @ helpers.rs:10
0: (18) r1 = 0xffff8a9f0780ec00       ; R1=map_ptr(map=CALLS,ks=4,vs=8)
2: (18) r2 = 0xffff8a9f30660738       ; R2=map_value(map=.rodata.cst4,ks=4,vs=4)
4: (85) call bpf_map_lookup_elem#1    ; R0=map_value_or_null(id=1,map=CALLS,ks=4,vs=8)
; unsafe { *pointer += 1 }; @ main.rs:15
5: (79) r1 = *(u64 *)(r0 +0)
R0 invalid mem access 'map_value_or_null'
processed 4 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
Caused by:
    Permission denied (os error 13)
```

Read such a message **from the bottom up**. The last line before the statistics is the reason: a register contains `map_value_or_null`, and somebody wants to go into the memory with it. "or_null" means: the check is missing. Perhaps you are right that this entry is always there. But the verifier does not take your word for it. It wants to see it.

The rules that you will run into:

| Rule | What helps |
| --- | --- |
| Every pointer from a map must be checked for null | `if let Some(...)` |
| Every access to a packet must be checked against its end | A small function `ptr_at`, see below |
| Loops need a visible upper limit | `for i in 0..16`, with a constant |
| At most 512 bytes of stack | Large things into a `PerCpuArray` as a scratch pad |
| At most 1 million checked instructions | Fewer branches, tail calls |
| Foreign memory only through helpers | `bpf_probe_read_user`, `bpf_probe_read_kernel` |

The unpleasant thing: the compiler may optimise your check away because it "knows" that it is not needed. Then the bytecode is right and is refused nevertheless. Then it helps to write it a little differently, and patience.

### Every core for itself

`*calls += 1` consists of three steps: read, add, write. If two cores do this at the same time, one count is lost ([Atomics](/programming/rust/30-atomics/)). For counters, there is a better way than locking: **a separate notebook for each core**. The maps `PerCpuArray` and `PerCpuHashMap` do this. The ordinary program adds everything up at the end. We use it right away.

### Dropping packets: XDP

An XDP program sees each packet as a row of bytes, and says what is to happen to it: `XDP_PASS` (go on), `XDP_DROP` (away with it), `XDP_TX` (back to where it came from), `XDP_REDIRECT` (to another card).

Ours throws away everything that goes to UDP port 9999:

```rust title="watch-ebpf/src/main.rs"
#![no_std]
#![no_main]

use aya_ebpf::bindings::xdp_action::{XDP_DROP, XDP_PASS};
use aya_ebpf::macros::{map, xdp};
use aya_ebpf::maps::PerCpuArray;
use aya_ebpf::programs::XdpContext;

#[map]
static DROPPED: PerCpuArray<u64> = PerCpuArray::with_max_entries(1, 0);

/// A value of type `T` at the place `offset` of the packet. `None` if the packet is too short.
#[inline(always)]
fn read<T: Copy>(ctx: &XdpContext, offset: usize) -> Option<T> {
    let start = ctx.data() + offset;
    if start + size_of::<T>() > ctx.data_end() {
        return None; // The verifier looks for exactly this comparison.
    }
    // SAFETY: the comparison shows that all bytes of `T` are inside the packet.
    Some(unsafe { (start as *const T).read_unaligned() })
}

#[xdp]
pub fn guard(ctx: XdpContext) -> u32 {
    match unwanted(&ctx) {
        Some(true) => {
            if let Some(count) = DROPPED.get_ptr_mut(0) {
                // SAFETY: not null, and only this core uses this entry.
                unsafe { *count += 1 };
            }
            XDP_DROP
        }
        // Too short or something else: not our business.
        _ => XDP_PASS,
    }
}

/// Ethernet (14 bytes), IPv4 (20 bytes and more), UDP (8 bytes).
fn unwanted(ctx: &XdpContext) -> Option<bool> {
    let kind = u16::from_be_bytes(read(ctx, 12)?);
    if kind != 0x0800 {
        return Some(false); // Not IPv4
    }
    let header = usize::from(read::<u8>(ctx, 14)? & 0x0f) * 4;
    let protocol: u8 = read(ctx, 14 + 9)?;
    if protocol != 17 {
        return Some(false); // Not UDP
    }
    let port = u16::from_be_bytes(read(ctx, 14 + header + 2)?);
    Some(port == 9999)
}

#[panic_handler]
fn panic(_info: &core::panic::PanicInfo) -> ! {
    loop {}
}

#[unsafe(link_section = "license")]
#[unsafe(no_mangle)]
static LICENSE: [u8; 13] = *b"Dual MIT/GPL\0";
```

```rust title="watch/src/main.rs"
use aya::maps::PerCpuArray;
use aya::programs::{Xdp, XdpMode};
use aya::{Ebpf, include_bytes_aligned};
use std::net::UdpSocket;
use std::time::Duration;

fn main() -> anyhow::Result<()> {
    let mut ebpf = Ebpf::load(include_bytes_aligned!(concat!(env!("OUT_DIR"), "/watch")))?;
    let program: &mut Xdp = ebpf.program_mut("guard").expect("it is there").try_into()?;
    program.load()?;
    // "lo" is the network card inside the computer. It has no driver for XDP, so the slower mode.
    program.attach(c"lo", XdpMode::Skb)?;

    for port in [9998, 9999] {
        let receiver = UdpSocket::bind(("127.0.0.1", port))?;
        receiver.set_read_timeout(Some(Duration::from_millis(100)))?;
        let sender = UdpSocket::bind("127.0.0.1:0")?;
        for _ in 0..5 {
            sender.send_to(b"one Latte", ("127.0.0.1", port))?;
        }
        let mut buffer = [0; 64];
        let arrived = (0..5).filter(|_| receiver.recv(&mut buffer).is_ok()).count();
        println!("port {port}: {arrived} of 5 have arrived");
    }

    let dropped: PerCpuArray<_, u64> = PerCpuArray::try_from(ebpf.map("DROPPED").expect("it is there"))?;
    println!("dropped, all cores together: {}", dropped.get(&0, 0)?.iter().sum::<u64>());
    Ok(())
}
```

```bash
cargo build -q
sudo ./target/debug/watch
```

```text
port 9998: 5 of 5 have arrived
port 9999: 0 of 5 have arrived
dropped, all cores together: 5
```

If you want to protect a real machine like this: first try it out in a virtual one, and never block the port through which you are connected yourself.

## Worked example

Back to Friday evening: "Everything is slow". Which system calls take long? We measure the time between entry (`sys_enter`) and exit (`sys_exit`), and sort it into a **histogram**. Its buckets double: 1, 2, 4, 8 microseconds and so on. So the whole distribution fits into 32 numbers, and only these numbers leave the kernel.

```rust title="watch-ebpf/src/main.rs"
#![no_std]
#![no_main]

use aya_ebpf::helpers::{bpf_get_current_pid_tgid, bpf_ktime_get_ns};
use aya_ebpf::macros::{map, raw_tracepoint};
use aya_ebpf::maps::{HashMap, PerCpuArray};
use aya_ebpf::programs::RawTracePointContext;

/// Set by the ordinary program before loading: whom do we watch?
#[unsafe(no_mangle)]
static WATCHED: u32 = 0;

/// Thread number and the time of its entry.
#[map]
static STARTED: HashMap<u32, u64> = HashMap::with_max_entries(10_240, 0);
#[map]
static BUCKETS: PerCpuArray<u64> = PerCpuArray::with_max_entries(32, 0);

#[raw_tracepoint(tracepoint = "sys_enter")]
pub fn enter(_ctx: RawTracePointContext) -> i32 {
    let both = bpf_get_current_pid_tgid();
    // SAFETY: a fixed value. `read_volatile` keeps the compiler from assuming the 0 from above.
    if (both >> 32) as u32 == unsafe { core::ptr::read_volatile(&WATCHED) } {
        // SAFETY: the helper has no conditions.
        let _ = STARTED.insert(&(both as u32), &unsafe { bpf_ktime_get_ns() }, 0);
    }
    0
}

#[raw_tracepoint(tracepoint = "sys_exit")]
pub fn exit(_ctx: RawTracePointContext) -> i32 {
    let thread = bpf_get_current_pid_tgid() as u32;
    // SAFETY: the value is copied at once, and only this thread changes it.
    let Some(started) = (unsafe { STARTED.get(&thread).copied() }) else { return 0 };
    let _ = STARTED.remove(&thread);
    // SAFETY: the helper has no conditions.
    let micros = (unsafe { bpf_ktime_get_ns() } - started) / 1000;
    // How many binary digits has the number? 0 to 31.
    let bucket = (64 - micros.leading_zeros()).min(31);
    if let Some(count) = BUCKETS.get_ptr_mut(bucket) {
        // SAFETY: not null, and it belongs to this core alone.
        unsafe { *count += 1 };
    }
    0
}

#[panic_handler]
fn panic(_info: &core::panic::PanicInfo) -> ! {
    loop {}
}

#[unsafe(link_section = "license")]
#[unsafe(no_mangle)]
static LICENSE: [u8; 13] = *b"Dual MIT/GPL\0";
```

```rust title="watch/src/main.rs"
use aya::maps::PerCpuArray;
use aya::programs::RawTracePoint;
use aya::{EbpfLoader, include_bytes_aligned};
use std::fs::File;
use std::io::Write;
use std::time::Duration;

fn main() -> anyhow::Result<()> {
    let me = std::process::id();
    let mut ebpf = EbpfLoader::new()
        .override_global("WATCHED", &me, true)
        .load(include_bytes_aligned!(concat!(env!("OUT_DIR"), "/watch")))?;
    for (name, hook) in [("enter", "sys_enter"), ("exit", "sys_exit")] {
        let program: &mut RawTracePoint = ebpf.program_mut(name).expect("it is there").try_into()?;
        program.load()?;
        program.attach(hook)?;
    }

    // The suspicious program. Here we play it ourselves: many quick writes, and a few slow waits.
    let mut file = File::create("/tmp/orders.log")?;
    for n in 0..5_000 {
        writeln!(file, "order {n}")?;
        if n % 100 == 0 {
            std::thread::sleep(Duration::from_millis(3)); // "Waiting for the printer"
        }
    }

    let buckets: PerCpuArray<_, u64> = PerCpuArray::try_from(ebpf.map("BUCKETS").expect("it is there"))?;
    println!("{:>17}   calls", "microseconds");
    for bucket in 0..16 {
        let count: u64 = buckets.get(&bucket, 0)?.iter().sum();
        if count > 0 {
            let (from, to) = (if bucket == 0 { 0 } else { 1 << (bucket - 1) }, 1_u32 << bucket);
            println!("{from:>7} to {to:>6}   {count:>5} {}", "#".repeat((count as f64).log2() as usize));
        }
    }
    std::fs::remove_file("/tmp/orders.log")?;
    Ok(())
}
```

```bash
cargo build -q
sudo ./target/debug/watch
cd ..
```

```text title="Example run"
     microseconds   calls
      0 to      1   14886 #############
      1 to      2      14 ###
      2 to      4      14 ###
      4 to      8      70 ######
      8 to     16       8 ###
     16 to     32      13 ###
     32 to     64       2 #
     64 to    128       1 
    128 to    256       1 
   2048 to   4096      50 #####
```

The picture has two hills: thousands of quick calls below 1 microsecond, and 50 around 3 milliseconds. An average would have said: "about 10 microseconds, everything is all right". The second hill is the printer.

(And did you notice something? 5,000 lines, but nearly 15,000 calls. `writeln!` into a bare `File` writes each piece separately: "order ", the number, the line break. A `BufWriter` would have done it with about ten calls. The kernel does not lie.)

What was important here:

1. **Filter early.** The kernel part lets everything go by that does not concern it. It runs at every call of every process, so each instruction counts.
2. **Summarise in the kernel.** Not 5,000 messages, but 32 numbers.
3. **Memory of what was started:** `STARTED` remembers the entry for each thread. And cleans up at the exit, otherwise the map becomes full.

**What you should remember:** eBPF is a small assistant inside the kernel. It is checked before it may go in. It writes into maps, and your ordinary program reads them. Count and filter in the kernel, evaluate outside.

## Demo lab

1. `./48-ebpf/setup.sh`, then `cd ~/rust-labs/48-ebpf`. You need root, nightly with `rust-src`, and `bpf-linker`. Best in a virtual machine.
2. You build `starts`: it reports every program that is started on the computer, with its process number and its name.
3. The ordinary part is finished. In `starts-ebpf/src/main.rs`, you write the kernel part for the tracepoint `sched_process_exec`.
4. A second map counts the starts for each name, one value per core.
5. `cargo test`. The settings in `.cargo/config.toml` run the tests with `sudo`. They start programs and look whether they are reported.
6. Compare with the solution, then `./48-ebpf/teardown.sh`.

## Exercises

**Recall**

1. What does the verifier check, and when?
2. What are maps for?
3. Which four things can an XDP program do with a packet?

**Apply**

4. You want to know which process sends the most data over the network. Which kind of hook, which map?
5. The program from the worked example is to watch only `fsync` (number 74). What do you change?
6. With which command do you see which eBPF programs are loaded on a machine?

**Troubleshoot**

7. `invalid access to packet, off=34 size=1`. What is missing?
8. On another machine: `the BPF_PROG_LOAD syscall failed. Operation not permitted`. What do you check?
9. After a day, `STARTED.insert` fails. The map has 10,240 entries. What has happened?

**Design**

10. When do you take `bpftrace` instead of a program of your own?
11. You want to block connections to forbidden addresses, for a certain container only. Which hook?
12. A colleague wants to send every single packet through a ring buffer to the ordinary program, and evaluate it there. What do you say?

<details>
<summary>Solutions</summary>

1. When loading, before the first run: every path ends, every memory access is allowed, every reserved place is given back, the helpers are called correctly.
2. They are the memory that survives between two runs, and the only connection between the kernel part and the ordinary part.
3. Pass, drop, send back, redirect. (And `XDP_ABORTED` for errors, which also drops.)
4. A kprobe or fentry on `tcp_sendmsg` and `udp_sendmsg`, or TC. A `PerCpuHashMap` from process number to bytes.
5. In `enter`: `if ctx.arg::<u64>(1) != 74 { return 0; }`.
6. `sudo bpftool prog list`, and `sudo bpftool map list`.
7. The comparison with `data_end()` before the access, for exactly this place and size.
8. Root or `CAP_BPF` (with `CAP_PERFMON` or `CAP_NET_ADMIN`)? Is it running in a container without these rights? Is Secure Boot with *lockdown* active?
9. Threads that end inside a call never reach `sys_exit`, so their entries stay. Take an `LruHashMap`: it throws out the oldest ones by itself.
10. For a question that you ask once. `bpftrace -e 'tracepoint:syscalls:sys_enter_openat { @[comm] = count(); }'` is one line.
11. A cgroup hook: `cgroup_connect4` and `cgroup_connect6`, hung onto the cgroup of the container.
12. That is far too much data, the ring overflows. Decide in the kernel, count in the kernel, and send only samples.

</details>

## Break-fix scenario

Time limit: 25 minutes. `./48-ebpf/break.sh`, then `~/rust-labs/48-ebpf-broken`.

**The message:** "I only wanted to count the length of the file names as well. Now it does not load any more. And before that, the colleague had already said that the numbers were too low."

<details>
<summary>Solution</summary>

1. `cargo test` shows the message of the verifier. From the bottom up: `R0 max value is outside of the allowed memory range`, and above it `invalid access to map value, value_size=512 off=2040 size=8`. The map entry has 64 places of 8 bytes, so 512 bytes. A name can have up to 255 characters, and the program writes into the place with the number of the length. In the worst case, that is byte 2,040.
2. Repair: limit the number directly before it is used, `.add(length.min(63))`. So the verifier sees the limit in the bytecode.
3. Now it loads, but `four_threads_at_the_same_time` stays red: of 200,000 opened files, a few hundred are missing, and each time a different number. `*opened += 1` in an ordinary `Array` is not one step. Repair: `PerCpuArray` in the kernel part, and add up in the ordinary part.
4. Lesson: the verifier guarantees that the kernel survives. It does not guarantee that your numbers are right.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 8 of 10. Explain any wrong answer to yourself before you continue.

```quiz
? What is the name of the part of the kernel that checks an eBPF program before loading?
= verifier | the verifier
! What it can't prove does not get in.

? How do the kernel part and the ordinary part exchange data?
- With global variables
+ With maps
- With files
! A ring buffer is a kind of map, too.

? Which map is best for a counter that many cores increase?
+ PerCpuArray
- Array
- RingBuf
! Each core has its own value, so none is lost, and nobody waits.

? What does an XDP program give back to throw a packet away?
= XDP_DROP
! XDP_PASS lets it through.

? How large may the stack of an eBPF program be at most, in bytes?
= 512
! For larger things, take a map as a scratch pad.

? "map_value_or_null" stands in the message of the verifier. What is missing?
+ The check whether the pointer is null
- An entry in the map
- Root rights
! It wants to see the check in the code.

? What happens to our program in the kernel when the ordinary part ends?
+ It is removed, because the link is dropped
- It keeps running until the next restart
- The kernel crashes
! If it is to stay, it must be pinned in /sys/fs/bpf.

? Where do you hang a program that shall see each packet as early as possible?
= XDP
! Right behind the network card, before the kernel creates its own structures.

? Why do you filter in the kernel part, and not outside?
- Because Rust does not work outside
+ Each message to the outside costs time and space
- Because the verifier demands it
! Summarise inside, evaluate outside.

? A program was accepted by the verifier. What do you know?
- That the results are right
+ That it does not harm the kernel and always ends
- That it is quick
! You must still check the logic yourself.
```

## Common mistakes

| Mistake | Effect | Better |
| --- | --- | --- |
| `+= 1` in a common map | Lost counts | `PerCpu...` |
| `HashMap` without cleaning up | Full, new entries fail | `LruHashMap`, or `remove` |
| kprobe on an internal function | Broken after the next kernel update | Tracepoints |
| One message for every event | Overflow, load | Count in the kernel, samples |
| Types without `#[repr(C)]` for both sides | Garbage | A common crate |

## In production

- Aya loads programs with **BTF**, a description of the kernel's types. That way, one file fits to many kernels (*CO-RE*, compile once, run everywhere).
- Rights: `CAP_BPF` and `CAP_PERFMON` instead of complete root. Whoever may load eBPF can see everything on the machine. So treat it like root.
- With `bpftool prog profile` and `sysctl kernel.bpf_stats_enabled=1`, you see how much time your program needs.
- Attackers know eBPF, too. Pay attention to unknown programs: `bpftool prog list` belongs into the monitoring.

## The same idea in other languages

| | Rust (Aya) | C (libbpf) | Go (cilium/ebpf) | bpftrace |
| --- | --- | --- | --- | --- |
| Kernel part | Rust | C | C | A small language of its own |
| Ordinary part | Rust | C | Go | None is needed |
| Common types | One crate | One header | Generated from C (`bpf2go`) | Not applicable |
| Good for | Programs from one mould | Closest to the kernel | Kubernetes tools | Quick questions |

See also [Tracing](/linux/17-tracing/) in the Linux course: there you find `bpftrace` and the finished tools.

## Oral questions

1. What is eBPF, and why may it run in the kernel without endangering it? (See [The basics first](#the-basics-first), [The verifier](#the-verifier).)
2. How does a number get from the kernel into your program? ([Two programs, one project](#two-programs-one-project), [Mental model](#mental-model))
3. How do you measure the duration of system calls? ([Worked example](#worked-example))
4. What is XDP, and why is it so quick? ([Dropping packets](#dropping-packets-xdp), [Why this matters](#why-this-matters))
5. When a map, when a ring buffer? ([Events instead of numbers](#events-instead-of-numbers-the-ring-buffer))

## Primary sources

- [The Aya Book](https://aya-rs.dev/book/) and [aya on docs.rs](https://docs.rs/aya)
- [The kernel documentation: BPF](https://docs.kernel.org/bpf/) and [the verifier](https://docs.kernel.org/bpf/verifier.html)
- [ebpf.io: What is eBPF?](https://ebpf.io/what-is-ebpf/)
- [Cloudflare: Defending the Internet, 7.3 Tbps](https://blog.cloudflare.com/defending-the-internet-how-cloudflare-blocked-a-monumental-7-3-tbps-ddos/)
- Brendan Gregg: *BPF Performance Tools*

```next
win You have had a program running inside the kernel. In Rust, checked, and without the machine even hiccuping.
hook `#![no_std]`, no heap, 512 bytes of stack: did that feel cramped? For somebody we know, this is everyday life. In the station branch she stands, red and beautiful, with 20 KB of memory, and still runs the program by "R.". The day has come.
/programming/rust/49-embedded/ | Without an operating system
```
