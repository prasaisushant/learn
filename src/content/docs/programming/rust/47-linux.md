---
title: Linux from Rust
description: Speaking to the kernel directly. System calls, file descriptors, memory mapping, processes, signals, epoll, namespaces and cgroups, and a small init program for containers.
sidebar:
  label: Linux from Rust
  order: 47
---

*Tested with Rust 1.100.1 (edition 2024) and nix 0.32 on Ubuntu 24.04, kernel 6.18. Time: about 120 minutes with the lab.*

```story
Behind the counter of the Blue Cup there is a window to the kitchen. No guest goes into the kitchen. You write a slip of paper, ring the bell, and wait. The cook takes the slip, looks whether you are allowed to have that, and puts the plate into the window. Or the slip comes back, with a number on it: "2, we don't have that" or "13, not for you".
Zoë has always thought that her programs open files, start others and send data. "None of them does that", says Emil. "They write slips of paper."
"All of them?" "All of them. In every language. Shall we look at the slips?"
```

```guess
? How many slips (system calls) does a Rust program write that only prints "Hello"?
- Exactly one
- About 5
+ About 60 to 100
! Most of them belong to the start: load libraries, prepare memory, prepare the stack of the main thread. The greeting itself is a single `write`. You will count them right away.
```

## The basics first

### Two worlds

The processor knows two operating modes. In **user mode**, a program can only calculate and use its own memory. In **kernel mode**, everything is allowed. Files, network, other processes: everything lies in the kernel's world.

The only regular way over is the **system call** (*syscall*): put a number and up to six arguments into registers, execute one special instruction, wait. The kernel looks at it, checks the rights, does it, and gives back a number. A negative one is an error.

```bash
cargo new kitchen -q
cd kitchen
cargo add nix -q --features fs,process,signal,mount,sched,hostname,event,time,feature,resource,poll
cargo add memmap2 signal-hook libc -q
printf '\n[lints.cargo]\nunused_dependencies = "allow"\n' >> Cargo.toml
cargo build -q
```

`strace` shows every slip that goes through the window (`sudo apt install strace`):

```bash
strace -f -o slips.txt ./target/debug/kitchen
grep -c '' slips.txt
grep write slips.txt
```

```text title="Example run"
Hello, world!
63
14012 write(1, "Hello, world!\n", 14)   = 14
```

Read the line: a process number, the name, in brackets the arguments (1 is the standard output, then the data, then 14 bytes), and after the `=` the answer: 14 bytes written.

### Who writes the slips?

```boxes
title From println! to the kernel
row Layers
seg println! | Rust, formatted and safe | green | 2
seg std::io | buffer, Result | green | 2
seg libc: write | C, a number as the error | orange | 2
seg syscall | one instruction | red | 2
seg Kernel | does it | gray | 2
```

For most things, `std` is enough. For the rest, there are crates:

| Crate | What it is |
| --- | --- |
| `libc` | The bare C declarations. Everything `unsafe` |
| `nix` | A safe wrapper with `Result`, types and enums. We use this one |
| `rustix` | Like nix, but goes directly to the kernel on Linux, without the C library |

### Without anybody in between

Just once in your life, you should write a slip by hand:

```rust title="src/main.rs"
use std::arch::asm;

/// The system call `write` on x86-64: number 1, three arguments.
fn write(descriptor: u64, data: &[u8]) -> i64 {
    let answer: i64;
    // SAFETY: `data` is valid for `data.len()` bytes, and `write` only reads it.
    // The instruction `syscall` overwrites rcx and r11, and the compiler knows this.
    unsafe {
        asm!(
            "syscall",
            inlateout("rax") 1_i64 => answer,
            in("rdi") descriptor,
            in("rsi") data.as_ptr(),
            in("rdx") data.len(),
            lateout("rcx") _,
            lateout("r11") _,
        );
    }
    answer
}

fn main() {
    let answer = write(1, b"Hello, kitchen!\n");
    println!("answer: {answer}");
    let answer = write(99, b"Nobody reads this");
    println!("answer: {answer}, that means: {}", std::io::Error::from_raw_os_error(-answer as i32));
}
```

```bash
cargo run -q
```

```text
Hello, kitchen!
answer: 16
answer: -9, that means: Bad file descriptor (os error 9)
```

`rax`, `rdi` and so on are the names of registers. That is all. Every language, every program, every container ends at this one instruction.

:::tip[First visit?]
Learn "File descriptors", "Processes" and "Signals". You need this for everything that runs as a service. Namespaces and cgroups return in the [container project](/programming/rust/51-project-container-starter/), step by step.
:::

## Why this matters

In April 2021, a customer of the hosting company CM4all complained: a compressed log file could not be unpacked. The checksum at the end was wrong. In the following months, there were more of them. Max Kellermann, who looked after it, had checked everything of their own: no error. The files were written by a program that could not have written these bytes.

After months he recognised the wrong eight bytes: they were the beginning of a ZIP file. And another process had just written one. He now looked at the kernel itself, wrote two tiny programs with a few system calls, and could prove it: a single forgotten variable, never set to its starting value, in the code for pipes. Whoever knew the right order of the calls could write into **any** file that they could read. Also into `/etc/passwd`. "Dirty Pipe", March 2022, one of the most serious holes in Linux for years.

He did not find it with a tool for security. He found it because he did not stop asking which slip led to which byte.

## Objectives

After this page you can:

- read an `strace` output, and say what a program is doing
- work with file descriptors safely
- start processes, wait for them, and interpret their end
- handle signals correctly
- wait for many sources at once with epoll
- explain with an example what namespaces and cgroups do

## Prerequisites

- [Unsafe Rust](/programming/rust/44-unsafe-rust/), [Smart pointers](/programming/rust/21-smart-pointers/)
- [How async works](/programming/rust/31-how-async-works/), for epoll
- Helpful: the Linux lessons on [processes](/linux/05-processes/) and [signals](/linux/06-signals/), if you have them

## Mental model

```scene
title A slip of paper goes to the kitchen
app person 5,0.8 "Program" "user mode"
win shield 40,0.8 "Window" "syscall"
k gear 72,0.8 "Kernel" "kernel mode"
disk disk 100,0 "Disk" ""
net cloud 100,1.8 "Network" ""
app -- win
win -- k
k -- disk
k -- net
step The program writes number and arguments into registers, and rings: openat, "menu.txt", only reading. | app>win>k "openat" blue | app
step The kernel checks: does the file exist? May this process do that? Then it gets it from the disk. | k>disk>k "read" orange | k
step The program does not get the file, but a **number**: the file descriptor 3. It is like a cloakroom ticket. | k>win>app "3" green | app
step If something is not all right, a negative number comes back. Rust makes an Err out of it. | k>win>app "-13" red | app
step Each trip costs 100 to 500 nanoseconds, even if the kernel has hardly anything to do. That is why one uses buffers. | app>win>k>win>app "0.2 µs" gray | win
```

## In depth

### File descriptors

"Everything is a file" means: for nearly everything, you get a small number. Files, pipes, sockets, timers, even processes. You can read, write, wait for it and close it in the same way.

In Rust, `OwnedFd` is the owner. It closes the number when it is dropped. `BorrowedFd` is a loan. So the oldest errors are impossible: closing twice, using after closing, forgetting to close.

```rust title="src/main.rs"
use std::fs::File;
use std::io::{PipeReader, Read, Write};
use std::os::fd::{AsRawFd, OwnedFd};

fn open_numbers() -> Vec<String> {
    let mut list: Vec<String> = std::fs::read_dir("/proc/self/fd")
        .unwrap()
        .flatten()
        .filter_map(|e| {
            let target = std::fs::read_link(e.path()).ok()?;
            let target = target.to_string_lossy().into_owned();
            // Leave out the terminal, and the folder that we are just reading.
            (target.contains("menu") || target.starts_with("pipe")).then(|| {
                format!("{} -> {}", e.file_name().display(), target.rsplit('/').next().unwrap())
            })
        })
        .filter(|line| !line.starts_with(['0', '1', '2']))
        .collect();
    list.sort();
    list
}

fn main() -> std::io::Result<()> {
    std::fs::write("menu.txt", "Tea\n")?;
    let file = File::open("menu.txt")?;
    println!("the file has the number {}", file.as_raw_fd());

    let (mut reader, mut writer): (PipeReader, _) = std::io::pipe()?;
    println!("{} open", open_numbers().len());

    writer.write_all(b"Latte")?;
    drop(writer); // Only now does the reader notice that nothing more will come.
    let mut text = String::new();
    reader.read_to_string(&mut text)?;
    println!("through the pipe: {text}");

    let number: OwnedFd = file.into(); // The ownership moves.
    drop(number); // close(3)
    drop(reader);
    println!("{} open", open_numbers().len());
    Ok(())
}
```

```bash
cargo run -q
```

```text title="Example run"
the file has the number 3
3 open
through the pipe: Latte
0 open
```

Two things that you should know in operation:

- There is a limit for each process (`ulimit -n`, often 1,024). "Too many open files" (error 24) nearly always means: somebody forgets to close. `ls /proc/PID/fd` shows what.
- With a new program (`exec`), the child would inherit all open numbers. Rust sets `O_CLOEXEC` everywhere, so that this does not happen. If you create descriptors with `libc` yourself, you have to think of it.

### A file as memory: mmap

`read` copies the data from the kernel into your memory. With `mmap`, you ask: "Show me the file as if it were memory." The kernel only fetches a page (4 KB) when you look at it.

```rust title="src/main.rs"
use memmap2::Mmap;
use std::fs::File;
use std::time::Instant;

fn main() -> std::io::Result<()> {
    std::fs::write("big.log", "a line in the log\n".repeat(5_000_000))?;

    let start = Instant::now();
    let lines = std::fs::read("big.log")?.iter().filter(|&&b| b == b'\n').count();
    println!("read:  {lines} lines, {} ms", start.elapsed().as_millis());

    let start = Instant::now();
    let file = File::open("big.log")?;
    // SAFETY: nobody else changes or shortens the file while we are looking at it.
    let map = unsafe { Mmap::map(&file)? };
    let lines = map.iter().filter(|&&b| b == b'\n').count();
    println!("mmap:  {lines} lines, {} ms", start.elapsed().as_millis());

    let start = Instant::now();
    let last = map[..map.len() - 1].rsplit(|&b| b == b'\n').next().unwrap();
    println!("only the last line: {:?}, {} ns", String::from_utf8_lossy(last), start.elapsed().as_nanos());
    std::fs::remove_file("big.log")
}
```

```bash
cargo run -q --release
```

```text title="Example run"
read:  5000000 lines, 77 ms
mmap:  5000000 lines, 45 ms
only the last line: "a line in the log", 1004 ns
```

Why `unsafe`? Because the promise "`&[u8]` does not change" can be broken by **another program**. If somebody shortens the file, reading behind the new end leads to the signal SIGBUS, and your program is dead. So use `mmap` only for files that you control. Databases and search programs do it like this.

### Processes: fork, exec, wait

On Linux, a new program is started in two steps: `fork` makes a copy of the process. `exec` replaces the contents of the copy with another program. `std::process::Command` does both for you, and does it right. You should take it wherever possible.

What is left over of a finished process is an entry with its **exit status**, until the parent asks for it. An entry that nobody asks for is called a **zombie**.

```rust title="src/main.rs"
use std::os::unix::process::ExitStatusExt;
use std::process::{Command, Stdio};

fn state(pid: u32) -> String {
    let text = std::fs::read_to_string(format!("/proc/{pid}/status")).unwrap_or_default();
    text.lines().find(|l| l.starts_with("State")).unwrap_or("State:\tgone").replace('\t', " ")
}

fn main() -> std::io::Result<()> {
    let mut child = Command::new("sh").args(["-c", "exit 3"]).stdin(Stdio::null()).spawn()?;
    std::thread::sleep(std::time::Duration::from_millis(100));
    println!("before wait: {}", state(child.id()));
    let status = child.wait()?;
    println!("after wait:  {}", state(child.id()));
    println!("code {:?}, signal {:?}", status.code(), status.signal());

    let status = Command::new("sh").args(["-c", "kill -9 $$"]).status()?;
    println!("code {:?}, signal {:?}", status.code(), status.signal());
    Ok(())
}
```

```bash
cargo run -q
```

```text
before wait: State: Z (zombie)
after wait:  State: gone
code Some(3), signal None
code None, signal Some(9)
```

Two kinds of ending: by itself with a **code**, or killed by a **signal**. In the shell, both become one number: 128 plus the signal. 137 = 128 + 9: killed. You know it from containers that have used too much memory.

`fork` by itself exists in `nix`, but it is `unsafe`. The reason: only **one** thread is copied. If another one was just holding a lock (for example the one of the memory allocator), this lock stays closed in the child for ever. That is why between `fork` and `exec`, only very few things are allowed. In a program with Tokio: never call it directly.

### Signals

A signal is a tap on the shoulder: at any time, in the middle of any instruction. The kernel interrupts your program, and calls your *handler*.

That is just what makes it difficult. If the main program is just inside `malloc` and the handler also calls `malloc`, both wait for the same lock. So inside a handler, hardly anything is allowed: no `println!`, no `String`, no `Mutex`. What is allowed: setting an atomic number.

The clean solution: the handler only makes a note, and an ordinary thread does the work. The crate `signal-hook` has built it for you:

```rust title="src/main.rs"
use signal_hook::consts::{SIGCHLD, SIGHUP, SIGTERM, SIGUSR1};
use signal_hook::iterator::Signals;
use std::process::Command;

fn main() -> std::io::Result<()> {
    let mut signals = Signals::new([SIGTERM, SIGHUP, SIGUSR1, SIGCHLD])?;
    // Somebody taps on our shoulder a few times.
    let me = std::process::id();
    let script = format!("kill -HUP {me}; sleep 0.1; kill -USR1 {me}; sleep 0.1; kill -TERM {me}; sleep 0.1");
    let mut helper = Command::new("sh").args(["-c", &script]).spawn()?;

    for signal in &mut signals {
        // Here we are in an ordinary thread, and everything is allowed.
        match signal {
            SIGHUP => println!("HUP: reading the settings again"),
            SIGUSR1 => println!("USR1: here are my statistics"),
            SIGTERM => println!("TERM: accepting no more orders, finishing the last ones"),
            SIGCHLD => {
                println!("CHLD: a child has ended: {}", helper.wait()?);
                break;
            }
            _ => unreachable!(),
        }
    }
    Ok(())
}
```

```bash
cargo run -q
```

```text
HUP: reading the settings again
USR1: here are my statistics
TERM: accepting no more orders, finishing the last ones
CHLD: a child has ended: exit status: 0
```

| Signal | Number | Meaning by custom | Can be caught? |
| --- | --- | --- | --- |
| SIGHUP | 1 | Read the settings again | Yes |
| SIGINT | 2 | Ctrl+C | Yes |
| SIGKILL | 9 | Dead at once | **No** |
| SIGPIPE | 13 | Nobody reads any more | Yes. Rust ignores it, and gives an error when writing |
| SIGTERM | 15 | Please end. Kubernetes and systemd send this | Yes |
| SIGCHLD | 17 | A child has ended | Yes |

Signals of the same kind are not counted: if two children end at almost the same time, perhaps only **one** SIGCHLD arrives. So always ask in a loop for all finished ones.

In Tokio, you take `tokio::signal::unix::signal`. That does the same.

### Waiting for many things at once: epoll

How does one single thread wait for 10,000 connections? With `epoll`: you give the kernel a list of descriptors, and one call sleeps until something happens with **any** of them. This is the heart of Tokio, of nginx, of Node.js.

```rust title="src/main.rs"
use nix::sys::epoll::{Epoll, EpollCreateFlags, EpollEvent, EpollFlags, EpollTimeout};
use nix::sys::time::TimeSpec;
use nix::sys::timerfd::{ClockId, Expiration, TimerFd, TimerFlags, TimerSetTimeFlags};
use std::io::{Read, Write};
use std::time::Duration;

const PIPE: u64 = 1;
const CLOCK: u64 = 2;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let (mut reader, mut writer) = std::io::pipe()?;
    let clock = TimerFd::new(ClockId::CLOCK_MONOTONIC, TimerFlags::empty())?;
    clock.set(Expiration::Interval(TimeSpec::from_duration(Duration::from_millis(50))), TimerSetTimeFlags::empty())?;

    std::thread::spawn(move || {
        std::thread::sleep(Duration::from_millis(125));
        let _ = writer.write_all(b"one Latte, please");
        // `writer` is dropped here: the pipe is closed.
    });

    let epoll = Epoll::new(EpollCreateFlags::EPOLL_CLOEXEC)?;
    epoll.add(&reader, EpollEvent::new(EpollFlags::EPOLLIN, PIPE))?;
    epoll.add(&clock, EpollEvent::new(EpollFlags::EPOLLIN, CLOCK))?;

    let mut events = [EpollEvent::empty(); 8];
    'open: loop {
        let count = epoll.wait(&mut events, EpollTimeout::NONE)?; // Here we sleep.
        for event in &events[..count] {
            match event.data() {
                CLOCK => {
                    clock.wait()?;
                    println!("tick");
                }
                PIPE => {
                    let mut buffer = [0; 64];
                    match reader.read(&mut buffer)? {
                        0 => break 'open,
                        n => println!("order: {}", String::from_utf8_lossy(&buffer[..n])),
                    }
                }
                _ => unreachable!(),
            }
        }
    }
    println!("the pipe is closed");
    Ok(())
}
```

```bash
cargo run -q
```

```text
tick
tick
order: one Latte, please
the pipe is closed
```

One thread, two sources, no waste of computing time. A clock is a file descriptor here, too. If you put a `Waker` into the place of the `match` arms, you have the [reactor](/programming/rust/31-how-async-works/) from stage 5.

There is a younger way: **io_uring**. Instead of ringing for every slip, you put many into a ring in shared memory, and the kernel works through them. Fewer trips, more throughput for disks. Because of many security holes, it is switched off in some environments (Google's servers, the default profile of Docker).

### Namespaces: a view of your own

A container is no special object in the kernel. It is an ordinary process that has a **different view** of the system. For each area, there is a **namespace**:

| Namespace | What is separate |
| --- | --- |
| `UTS` | The name of the computer |
| `PID` | The process numbers. The first one inside has the number 1 |
| `MNT` | The mounted file systems |
| `NET` | Network cards, addresses, ports |
| `USER` | User numbers. Root inside, nobody special outside |
| `IPC`, `CGROUP`, `TIME` | Shared memory, position in the cgroups, clocks |

A single system call moves the process into a new one: `unshare`. (You need `sudo` for this example.)

```rust title="src/main.rs"
use nix::sched::{CloneFlags, unshare};
use nix::unistd::{gethostname, sethostname};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let outside = gethostname()?;
    let world_before = std::fs::read_link("/proc/self/ns/uts")?;
    unshare(CloneFlags::CLONE_NEWUTS)?;
    sethostname("bruna")?;
    println!("inside:  {}", gethostname()?.display());

    // Every namespace has a number. Two processes with the same number see the same.
    let world = std::fs::read_link("/proc/self/ns/uts")?;
    println!("same world as before: {}", world == world_before);
    std::fs::write("outside.txt", outside.as_encoded_bytes())?;
    Ok(())
}
```

```bash
cargo build -q
sudo ./target/debug/kitchen
test "$(hostname)" = "$(cat outside.txt)" && echo "outside, nothing has changed"
```

```text
inside:  bruna
same world as before: false
outside, nothing has changed
```

### cgroups: a budget

Namespaces determine what a process **sees**. **cgroups** determine how much it may **use**: memory, processor time, number of processes. They are operated through files, no system call of their own is needed:

```bash norun
sudo mkdir /sys/fs/cgroup/bruna
echo "50M"          | sudo tee /sys/fs/cgroup/bruna/memory.max
echo "20000 100000" | sudo tee /sys/fs/cgroup/bruna/cpu.max     # 20 ms out of each 100 ms
echo "$$"           | sudo tee /sys/fs/cgroup/bruna/cgroup.procs # this shell belongs to it now
```

Whoever goes over `memory.max` is killed by the kernel with SIGKILL (OOM killer): exit code 137. Whoever uses up `cpu.max` must pause until the next section.

This is also interesting for your own program: `std::thread::available_parallelism()` in Rust looks at the cgroup. So in a container with 2 CPUs on a machine with 64, Tokio starts 2 workers and not 64.

## Worked example

In a container, your program often has the process number 1. This number has two special duties: it has to take in orphans (children whose parent has ended) and ask for their status, otherwise zombies pile up. And signals without a handler are **ignored** for number 1. So a program that does not think of SIGTERM is hanging for 10 seconds with every `docker stop`, until it is killed.

The usual solution is a tiny init program such as `tini`. We build one:

```bash
cat > src/main.rs << 'END'
//! init PROGRAM [ARGUMENTS]: starts a program, passes on signals, and clears away finished children.
use nix::errno::Errno;
use nix::sys::signal::{Signal, kill};
use nix::sys::wait::{WaitPidFlag, WaitStatus, waitpid};
use nix::unistd::Pid;
use signal_hook::consts::{SIGCHLD, SIGHUP, SIGINT, SIGQUIT, SIGTERM, SIGUSR1, SIGUSR2};
use signal_hook::iterator::Signals;
use std::process::{Command, ExitCode};

fn main() -> ExitCode {
    let mut arguments = std::env::args_os().skip(1);
    let Some(program) = arguments.next() else {
        eprintln!("usage: init PROGRAM [ARGUMENTS]");
        return ExitCode::from(2);
    };
    // First the signals, then the child. Otherwise one could get lost in between.
    let mut signals = match Signals::new([SIGCHLD, SIGTERM, SIGINT, SIGHUP, SIGQUIT, SIGUSR1, SIGUSR2]) {
        Ok(signals) => signals,
        Err(e) => {
            eprintln!("init: {e}");
            return ExitCode::FAILURE;
        }
    };
    let main_child = match Command::new(&program).args(arguments).spawn() {
        Ok(child) => Pid::from_raw(child.id().cast_signed()),
        Err(e) => {
            eprintln!("init: {}: {e}", program.display());
            return ExitCode::from(127);
        }
    };

    for signal in &mut signals {
        if signal == SIGCHLD {
            if let Some(code) = clear_away(main_child) {
                return ExitCode::from(code);
            }
        } else if let Ok(signal) = Signal::try_from(signal) {
            // The child may just have ended. Then there is nothing to do.
            let _ = kill(main_child, signal);
        }
    }
    ExitCode::FAILURE
}

/// Asks for all finished children. If the main child is among them: its exit code.
fn clear_away(main_child: Pid) -> Option<u8> {
    let mut result = None;
    loop {
        // -1 means: any child. WNOHANG: do not wait if none has finished.
        match waitpid(Pid::from_raw(-1), Some(WaitPidFlag::WNOHANG)) {
            Ok(WaitStatus::Exited(pid, code)) if pid == main_child => result = Some(code as u8),
            Ok(WaitStatus::Signaled(pid, signal, _)) if pid == main_child => result = Some(128 + signal as u8),
            Ok(WaitStatus::StillAlive) | Err(Errno::ECHILD) => return result,
            Ok(_) => eprintln!("init: cleared away an orphan"),
            Err(_) => return result,
        }
    }
}
END
cargo clippy -q && cargo build -q
```

We try it out in a PID namespace, so that it really has the number 1. The program inside leaves an orphan behind:

```bash
cat > service.sh << 'END'
trap 'echo "service: got TERM, tidying up"; exit 7' TERM
sh -c 'sleep 0.2 &'          # This sleep loses its parent at once.
echo "service: I am number $$"
sleep 0.5
echo "service: ready"
while true; do sleep 0.1; done
END
sudo timeout --foreground -s TERM 1.5 unshare --pid --fork --kill-child=TERM ./target/debug/kitchen sh service.sh &
sleep 1
sudo pkill -TERM -f '^./target/debug/kitchen sh service.sh'
wait $!
echo "exit code $?"
rm -f service.sh slips.txt menu.txt outside.txt
cd ..
```

```text title="Example run"
service: I am number 2
init: cleared away an orphan
service: ready
service: got TERM, tidying up
exit code 7
```

Go through the output: the service has the number 2 (init is 1). The orphaned `sleep` was cleared away. SIGTERM reached the service, it could tidy up, and its code 7 came all the way out.

**What you should remember:** Everything goes through system calls, and `strace` shows them. Descriptors belong to an owner. Children must be asked for, in a loop. A signal handler only makes a note. Namespaces are the view, cgroups the budget.

## Demo lab

1. `./47-linux/setup.sh`, then `cd ~/rust-labs/47-linux`.
2. You build `guard`: it starts a program with limits. `guard --time 2 --files 64 -- PROGRAM ...`
3. After the time: SIGTERM to the whole process group, and if that does not help, SIGKILL after a grace period. The exit code is 124, otherwise the one of the program, or 128 plus the signal.
4. `cargo test` starts real programs, also a stubborn one that ignores SIGTERM, and one that leaves children behind.
5. Compare with the solution, then `./47-linux/teardown.sh`.

## Exercises

**Recall**

1. What happens at a system call?
2. What is a zombie, and who removes it?
3. What do namespaces do, and what do cgroups do?

**Apply**

4. With which command do you see which files a program tries to open?
5. Write a line that sends SIGTERM to process 4711, with `nix`.
6. Let a thread wait for either a signal or a connection. Which mechanism do you take, without Tokio?

**Troubleshoot**

7. `strace` shows `openat(..., "/etc/app.toml", O_RDONLY) = -1 ENOENT`. What does the program lack?
8. A service dies after a few days with "Too many open files". How do you find the cause?
9. `docker stop` always needs exactly 10 seconds. Why?

**Design**

10. You want to read a 50 GB file that others keep appending to. `read` or `mmap`?
11. A service is to start foreign programs. What do you limit, and with what?
12. When do you use `nix`, when `std`, and when `libc`?

<details>
<summary>Solutions</summary>

1. The program puts a number and arguments into registers, and executes the instruction `syscall`. The processor changes into kernel mode. The kernel checks and carries it out, and gives back a number. Negative means an error.
2. A finished process whose exit status nobody has asked for yet. The parent removes it with `wait`. If the parent has ended, process 1 (or a *subreaper*) takes over.
3. Namespaces: what a process sees. cgroups: how much it may use.
4. `strace -f -e trace=openat PROGRAM`.
5. `nix::sys::signal::kill(Pid::from_raw(4711), Signal::SIGTERM)?;`
6. `epoll` with the socket and a `signalfd` (or the pipe that `signal-hook` offers).
7. The file does not exist at this place (error 2). It is not a problem of rights, that would be `EACCES`.
8. `ls -l /proc/PID/fd | awk '{print $NF}' | sort | uniq -c | sort -n` shows of which kind there are the most. Sockets in `CLOSE-WAIT` (`ss -tp`) mean: the other side has closed, we have not.
9. The program has the number 1 and no handler for SIGTERM. The signal is ignored. After 10 seconds, SIGKILL comes. Repair: handle SIGTERM, or put an init in front of it (`docker run --init`).
10. `read` with a large buffer. With `mmap`, you do not see the new part without mapping again, and if the file is shortened, SIGBUS kills you.
11. Time (SIGTERM, SIGKILL), memory and number of processes (cgroup), open files (rlimit), the view (namespaces), the allowed system calls (seccomp), a user of its own.
12. `std` first. `nix` (or `rustix`) if something is missing. `libc` only if both do not have it.

</details>

## Break-fix scenario

Time limit: 25 minutes. `./47-linux/break.sh`, then `~/rust-labs/47-linux-broken`.

**The message:** "Our supervisor starts the workers. After a few hours, `ps` is full of `<defunct>`, and sometimes a worker that has crashed is not restarted."

<details>
<summary>Solution</summary>

1. `<defunct>` is a zombie: nobody asks for the status. In the tests, three workers end at the same time, and only one is noticed.
2. In the code: for each SIGCHLD, `waitpid` is called exactly **once**. But signals of the same kind are not counted. Three ended children, perhaps one signal. Repair: a loop with `WNOHANG` until `StillAlive`.
3. The second test: a worker that is killed by a signal is not restarted. `match` knows only `Exited`, and throws away everything else. A crash (SIGSEGV, SIGKILL by the OOM killer) is `Signaled`. Repair: both.
4. Lesson: `_ => {}` in a `match` on a status hides exactly the cases that you would like to know about.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 8 of 10. Explain any wrong answer to yourself before you continue.

```quiz
? Which tool shows the system calls of a program?
= strace
! With -f also those of its children.

? What do you get when you open a file?
- A pointer to the contents
+ A small number that stands for it
- A copy of the file
! The file descriptor. The kernel keeps the rest.

? Which type in Rust closes a descriptor when it is dropped?
= OwnedFd | File
! BorrowedFd is only borrowed.

? The exit code of a container is 137. What has happened?
- The program has ended itself with 137
+ It was killed with signal 9, often because of too much memory
- The configuration is wrong
! 128 plus 9.

? What may you do inside a signal handler?
- Anything
- println, but no files
+ Hardly anything, for example set an atomic number
! The program can be interrupted in the middle of malloc.

? Three children end at the same time. How many SIGCHLD arrive at least?
- Three
+ One
- None
! So ask in a loop until none is left.

? Which signal can no program catch?
= SIGKILL | KILL | 9 | SIGSTOP
! SIGKILL and SIGSTOP are decided by the kernel alone.

? What separates a PID namespace?
- The memory
+ The process numbers
- The network
! The first process inside has the number 1.

? In which file of a cgroup (version 2) is the upper limit of the memory?
= memory.max
! Whoever goes over it is killed.

? Why is mmap marked unsafe?
+ Another program can change or shorten the file while you look at it
- Because it is slow
- Because it needs root
! That breaks the promise of a reference.
```

## Common mistakes

| Mistake | Effect | Better |
| --- | --- | --- |
| `fork` in a program with several threads | The child hangs at a lock | `Command` |
| `println!` in a signal handler | Rare deadlocks | `signal-hook`, Tokio |
| `waitpid` once per SIGCHLD | Zombies | Loop with `WNOHANG` |
| Ignoring SIGTERM as process 1 | Hard end after 10 seconds | Handler, or an init |
| `read` once, and the rest assumed | Half messages | `read_exact`, `read_to_end`, look at the number |

## In production

- `strace` slows a program down considerably. On a busy production machine, take eBPF instead. That is the next page.
- In the unit for systemd, you get much of this for free: `LimitNOFILE=`, `MemoryMax=`, `TasksMax=`, `SystemCallFilter=`, `PrivateTmp=`.
- Never react to a signal with work that takes long. Kubernetes gives you 30 seconds from SIGTERM on.

## The same idea in other languages

| | Rust | [Python](/programming/python/23-other-programs/) | Go |
| --- | --- | --- | --- |
| System calls | `nix`, `rustix`, `libc` | `os`, `ctypes` | `golang.org/x/sys/unix` |
| Descriptors | `OwnedFd`, closed by itself | `with open(...)` | `defer f.Close()` |
| Signals | `signal-hook`, a loop | `signal.signal`, runs between two instructions | `signal.Notify`, a channel |
| fork | Possible, rarely good | `os.fork`, dangerous with threads | Not possible, always several threads |

Docker, containerd and runc are written in Go. For namespaces, runc needs a piece of C that runs **before** the Go runtime starts, because this always has several threads. In Rust there is no such runtime. `youki`, a container runtime in Rust, needs no such trick.

## Oral questions

1. What happens between `println!` and the letters on the screen? (See [Who writes the slips?](#who-writes-the-slips))
2. What are zombies and orphans, and what does process 1 have to do with them? ([Processes](#processes-fork-exec-wait), [Worked example](#worked-example))
3. Why are signal handlers so restricted, and how do you handle signals properly? ([Signals](#signals))
4. How does one thread wait for thousands of connections? ([epoll](#waiting-for-many-things-at-once-epoll))
5. What is a container from the point of view of the kernel? ([Namespaces](#namespaces-a-view-of-your-own), [cgroups](#cgroups-a-budget))

## Cheat sheet

```bash norun
strace -f -e trace=openat,connect ./program    # only certain calls, with children
strace -c ./program                            # counts and times
ls -l /proc/PID/fd                             # open descriptors
cat /proc/PID/status /proc/PID/limits
lsns                                           # all namespaces
cat /proc/PID/cgroup
```

## Primary sources

- The manual pages: `man 2 intro`, `man 7 signal-safety`, `man 7 epoll`, `man 7 namespaces`, `man 7 cgroups`
- [nix](https://docs.rs/nix), [rustix](https://docs.rs/rustix), [signal-hook](https://docs.rs/signal-hook)
- Michael Kerrisk: *The Linux Programming Interface*
- [Max Kellermann: The Dirty Pipe vulnerability](https://dirtypipe.cm4all.com/)
- [Control Group v2](https://docs.kernel.org/admin-guide/cgroup-v2.html) in the kernel documentation

```next
win You can read the slips now. And a program that behaves strangely can no longer hide anything from you.
hook "Fine", says Emil. "But on Friday evening, with 400 guests, I can't hold every slip up to the light. Then the kitchen stands still." So what if one could put a small assistant **into** the kitchen itself, who only counts? Inside the kernel. While it is running. Without any danger. That sounds impossible.
/programming/rust/48-ebpf/ | eBPF
```
