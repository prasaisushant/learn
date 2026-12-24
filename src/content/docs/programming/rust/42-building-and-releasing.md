---
title: Building and releasing
description: From cargo build to forty cafés. Small and quick programs, one file for every Linux, other processors, tiny containers, short build times, and releases that do not break everything at once.
sidebar:
  label: Building and releasing
  order: 42
---

*Tested with Rust 1.100.1 (edition 2024) on Ubuntu 24.04 (x86-64) with Docker. Time: about 90 minutes with the lab.*

```story
Lena copies the new program to the café at the old mill. The server there has been running since 2014. Nobody has ever touched it, out of respect.
She starts the program. `version GLIBC_2.34 not found`.
"But you said that Rust gives **one file**, without anything else!", she says on the phone.
"Nearly", says Ada. "One small thing it does fetch from the house where it is a guest. Come over, then we'll build one that brings its own cutlery."
```

```guess
? How large can a complete container image with a Rust web server be?
- About 150 MB, an operating system must be in it
- About 30 MB
+ Less than 1 MB
! The image can contain a single file, and nothing else. No shell, no tools, no package manager. You will build it below, and print its size.
```

## The basics first

### Debug and release

```bash
cargo new till -q
cd till
cargo add regex -q
```

```rust title="src/main.rs"
use regex::Regex;
use std::time::Instant;

fn main() {
    let price = Regex::new(r"(\d+)\.(\d{2}) EUR").expect("the pattern is fixed");
    let text = "Latte 4.50 EUR, Tea 2.80 EUR; ".repeat(20_000);
    let start = Instant::now();
    let cents: u64 = price
        .captures_iter(&text)
        .map(|c| c[1].parse::<u64>().unwrap() * 100 + c[2].parse::<u64>().unwrap())
        .sum();
    println!("{cents} cents in {} ms", start.elapsed().as_millis());
}
```

```bash
cargo run -q
cargo run -q --release
```

```text title="Example run"
14600000 cents in 160 ms
14600000 cents in 5 ms
```

| | `cargo build` | `cargo build --release` |
| --- | --- | --- |
| For | Developing | Everything else |
| Building | Quick | Slow, the compiler thinks for longer |
| Running | Often 10 to 50 times slower | Quick |
| Overflow in calculations | Panic | Wraps around silently |
| Lies in | `target/debug/` | `target/release/` |

So never measure a debug build, and never deliver one.

### The knobs

How a release is built is said in `Cargo.toml`, in the section `[profile.release]`. We try out what each knob does to the size:

```bash
size() { stat -c %s target/release/till | numfmt --to=si; }
cargo build -q --release
echo "default:              $(size)"
printf '\n[profile.release]\nstrip = true\n' >> Cargo.toml
cargo build -q --release
echo "strip:                $(size)"
printf 'lto = true\ncodegen-units = 1\n' >> Cargo.toml
cargo build -q --release
echo "+ lto, one unit:      $(size)"
printf 'panic = "abort"\n' >> Cargo.toml
cargo build -q --release
echo "+ panic = abort:      $(size)"
printf 'opt-level = "s"\n' >> Cargo.toml
cargo build -q --release
echo "+ opt-level s:        $(size)"
./target/release/till
```

```text title="Example run"
default:              2.8M
strip:                2.1M
+ lto, one unit:      1.8M
+ panic = abort:      1.8M
+ opt-level s:        1.5M
14600000 cents in 10 ms
```

| Knob | What it does | Price |
| --- | --- | --- |
| `strip = true` | Removes the names of the functions | Panics show no function names any more in a backtrace |
| `lto = true` | *Link time optimisation*: all crates are optimised together at the end | Building takes clearly longer |
| `codegen-units = 1` | The crate is not cut into 16 pieces that are built in parallel | Building takes longer, the result is a little quicker |
| `panic = "abort"` | A panic ends the program at once, without cleaning up | No `catch_unwind`, and in a server, **one** panic takes all guests with it |
| `opt-level = "s"` | Small instead of quick (`"z"`: even smaller) | Slower, see the last line |

For a **server**, take this:

```toml
[profile.release]
lto = "thin"
codegen-units = 1
debug = "line-tables-only"
```

`"thin"` gives nearly as much as `true`, in a shorter time. And `debug = "line-tables-only"` keeps the line numbers. A few megabytes more, but a panic at night then says **where**.

:::tip[First visit?]
`--release`, and the difference between glibc and musl in the next section: with that, you can deliver programs. Come back for containers, build times and other processors when you need them.
:::

## Why this matters

On 19 July 2024, about 8.5 million Windows computers crashed, and crashed again at each start: at airports, in hospitals, in banks. The security company CrowdStrike had sent out a small file for its program. The file had one entry fewer than the program expected, and the program read beyond the end. The faulty file was sent to **everybody at once**. It was called back after 78 minutes, and that was too late.

Two things of this course would have helped: a language that checks the border of an array. And, above all, the last section of this page: first to a few, then look, then to the others.

## Objectives

After this page you can:

- choose a profile that fits a server, a tool or a small device
- explain why a program does not start on an older Linux, and build one that starts everywhere
- build for another processor
- build a container image of about one megabyte
- find out where the build time goes, and shorten it
- say of every running program which version it is
- release in steps, with a way back

## Prerequisites

- [The first program and Cargo](/programming/rust/01-first-program/), [Tools and the supply chain](/programming/rust/25-tools/)
- Docker, for the examples

## Mental model

```scene
title What comes from where?
s file 0,0.8 "Your code" ".rs"
c gear 35,0.8 "rustc" "machine code"
l gear 65,0.8 "Linker" "puts together"
p star 100,0 "One file" "Rust code, all crates"
g folder 100,1.6 "libc of the system" "at the start"
s -- c
c -- l
l -- p
l .. g
step The compiler turns each crate into machine code. | s>c "code" blue | c
step The linker puts everything together: your code, all crates, the standard library of Rust. | c>l>p "pieces" green | p
step One thing remains outside: the C library of the system, libc. Through it, the program talks to the kernel. It is only looked for at the start. | l>g "I need glibc 2.34 or newer" orange | g
step If the system is older, the program does not start. With musl, this library is built in, too. Then nothing is missing any more. | l>p "musl inside" green | p
```

## In depth

### One file for every Linux

```bash
cargo build -q --release
echo "needs from the system:"
ldd target/release/till | awk '{print "  " $1}'
echo "newest version of glibc that it asks for:"
objdump -T target/release/till | grep -o 'GLIBC_[0-9.]*' | sort -Vu | tail -n 1
docker run --rm -v "$PWD/target/release/till:/till:ro" ubuntu:14.04 /till
```

```text title="Example run"
needs from the system:
  linux-vdso.so.1
  libgcc_s.so.1
  libc.so.6
  /lib64/ld-linux-x86-64.so.2
newest version of glibc that it asks for:
GLIBC_2.34
/till: /lib/x86_64-linux-gnu/libc.so.6: weak version `GLIBC_2.25' not found (required by /till)
/till: /lib/x86_64-linux-gnu/libc.so.6: weak version `GLIBC_2.28' not found (required by /till)
/till: /lib/x86_64-linux-gnu/libc.so.6: weak version `GLIBC_2.30' not found (required by /till)
/till: /lib/x86_64-linux-gnu/libc.so.6: version `GLIBC_2.32' not found (required by /till)
/till: /lib/x86_64-linux-gnu/libc.so.6: version `GLIBC_2.33' not found (required by /till)
/till: /lib/x86_64-linux-gnu/libc.so.6: version `GLIBC_2.34' not found (required by /till)
```

- `ldd` lists the libraries that a program needs at the start.
- `objdump -T` shows each single function that it wants from there, with the version. The program was built on Ubuntu 24.04, so it asks for new versions.
- `docker run -v FILE:/till:ro` puts our file into an old Ubuntu, read-only.

Rule: a program with **glibc** runs on systems that are as new as the one on which it was built, or newer. Two ways out:

1. Build on an old system (for example in a container with an old distribution).
2. Take **musl**, another, small libc, and build it in completely (*statically*):

```bash
rustup target add x86_64-unknown-linux-musl > /dev/null 2>&1
cargo build -q --release --target x86_64-unknown-linux-musl
file target/x86_64-unknown-linux-musl/release/till | grep -o 'static[^,]*'
docker run --rm -v "$PWD/target/x86_64-unknown-linux-musl/release/till:/till:ro" ubuntu:14.04 /till
```

```text title="Example run"
static-pie linked
14600000 cents in 13 ms
```

`x86_64-unknown-linux-musl` is a **target**: processor, manufacturer, system, C library. `rustup target add` fetches the standard library for it. This file runs on every Linux with this processor from the last 15 years.

What is the catch?

```rust title="src/main.rs"
use std::hint::black_box;
use std::time::Instant;

fn main() {
    let start = Instant::now();
    std::thread::scope(|s| {
        for _ in 0..4 {
            s.spawn(|| {
                for size in 0..2_000_000_usize {
                    black_box(Vec::<u8>::with_capacity(16 + size % 200));
                }
            });
        }
    });
    println!("8 million allocations: {} ms", start.elapsed().as_millis());
}
```

```bash
cargo run -q --release 2> /dev/null
cargo run -q --release --target x86_64-unknown-linux-musl 2> /dev/null
```

```text title="Example run"
8 million allocations: 40 ms
8 million allocations: 6093 ms
```

More than a hundred times slower! musl's memory management is made for being small, not for many threads: they queue up at a lock. For a small tool, this does not matter. For a server with many threads, build in another one:

```bash
cargo remove regex -q
cargo add mimalloc -q
```

```rust title="src/main.rs"
use std::hint::black_box;
use std::time::Instant;

#[global_allocator]
static ALLOCATOR: mimalloc::MiMalloc = mimalloc::MiMalloc;

fn main() {
    let start = Instant::now();
    std::thread::scope(|s| {
        for _ in 0..4 {
            s.spawn(|| {
                for size in 0..2_000_000_usize {
                    black_box(Vec::<u8>::with_capacity(16 + size % 200));
                }
            });
        }
    });
    println!("8 million allocations: {} ms", start.elapsed().as_millis());
}
```

```bash
cargo run -q --release --target x86_64-unknown-linux-musl
```

```text title="Example run"
8 million allocations: 35 ms
```

```bars
title 8 million allocations with 4 threads
glibc | 1 | 40 ms | blue
musl | 100 | 6093 ms | red
musl with mimalloc | 1 | 35 ms | green
```

`#[global_allocator]` replaces the memory management of the whole program, with two lines. `mimalloc` contains C code. So for musl, you need a C compiler for musl: `sudo apt install musl-tools`.

### Other processors

The Raspberry Pi and many cheap cloud servers have an ARM processor. Building for it on your own computer is called *cross-compiling*:

```bash
cargo remove mimalloc -q
cat > src/main.rs << 'END'
fn main() {
    println!("hello from {} on {}", std::env::consts::ARCH, std::env::consts::OS);
}
END
rustup target add aarch64-unknown-linux-musl > /dev/null 2>&1
mkdir -p .cargo
printf '[target.aarch64-unknown-linux-musl]\nlinker = "rust-lld"\n' > .cargo/config.toml
cargo build -q --release --target aarch64-unknown-linux-musl
file target/aarch64-unknown-linux-musl/release/till | grep -o 'ARM aarch64'
qemu-aarch64-static target/aarch64-unknown-linux-musl/release/till
```

```text
ARM aarch64
hello from aarch64 on linux
```

- The compiler can do all processors by itself. What is missing is a **linker** that can handle ARM. Rust brings one along, `rust-lld`. The file `.cargo/config.toml` in the project says when to use it.
- `qemu-aarch64-static` imitates an ARM processor, so that we can try it out here (`sudo apt install qemu-user-static`).
- If a crate contains C code (`openssl-sys`, `ring`), you also need a C compiler for ARM. Then the tools `cross` (builds in a container) or `cargo-zigbuild` make life easier. That is one more reason to prefer `rustls` to OpenSSL.

### A container of one megabyte

A small web server, for once only with the standard library:

```bash
cat > src/main.rs << 'END'
use std::io::{BufRead, BufReader, Write};
use std::net::TcpListener;

fn main() -> std::io::Result<()> {
    let version = concat!(env!("CARGO_PKG_NAME"), " ", env!("CARGO_PKG_VERSION"));
    let commit = option_env!("GIT_COMMIT").unwrap_or("unknown");
    let listener = TcpListener::bind("0.0.0.0:8080")?;
    println!("{version}, commit {commit}, ready");
    for stream in listener.incoming() {
        let mut stream = stream?;
        let mut line = String::new();
        BufReader::new(&stream).read_line(&mut line)?;
        let body = format!("{version} {commit}\n");
        write!(stream, "HTTP/1.1 200 OK\r\nContent-Length: {}\r\n\r\n{body}", body.len())?;
    }
    Ok(())
}
END
cat > .dockerignore << 'END'
target
.git
END
cat > Dockerfile << 'END'
# Stage 1: the workshop
FROM rust:1.100-alpine AS build
WORKDIR /src
COPY . .
ARG GIT_COMMIT=unknown
RUN --mount=type=cache,target=/usr/local/cargo/registry \
    --mount=type=cache,target=/src/target \
    GIT_COMMIT=$GIT_COMMIT cargo build --release --locked && \
    cp target/release/till /till

# Stage 2: what is delivered
FROM scratch
COPY --from=build /till /till
USER 1000
EXPOSE 8080
ENTRYPOINT ["/till"]
END
cargo generate-lockfile -q
docker build -q --build-arg GIT_COMMIT=4f2c9ab -t till . > build.txt
docker image inspect till --format '{{len .RootFS.Layers}} layer'
docker save till | wc -c | numfmt --to=si
docker run --rm -d --name till -p 127.0.0.1:8480:8080 till > container.txt
sleep 0.5
curl -s http://127.0.0.1:8480/
docker logs till
```

```text title="Example run"
1 layer
231K
till 0.1.0 4f2c9ab
till 0.1.0, commit 4f2c9ab, ready
```

- **Two stages:** the first has the compiler, more than a gigabyte. The second takes only the finished file out of it. Only the second one is delivered.
- `rust:1.100-alpine` builds with musl by itself, because Alpine Linux uses musl.
- `FROM scratch`: an **empty** image. Really empty.
- `--mount=type=cache` keeps the loaded crates and the finished parts between two builds. Without it, each change of a line in your code builds all crates anew.
- `--locked`: exactly the versions out of `Cargo.lock`, or an error.
- `USER 1000`: not as root.
- The first output line has only one layer: our file.

Where nothing is, nothing can be attacked, and no scanner finds old packages. But also: no shell for having a look inside.

```bash
docker exec till sh
docker stop -t 1 till > container.txt
docker image rm till > container.txt
```

```text title="Example run"
OCI runtime exec failed: exec failed: unable to start container process: exec: "sh": executable file not found in $PATH
```

What a program often needs, and what is missing in `scratch`:

| Missing | You notice it by | Solution |
| --- | --- | --- |
| Certificates of the authorities | HTTPS fails | `gcr.io/distroless/static`, or build them in (`webpki-roots`) |
| Time zones | Local times are wrong | `distroless`, or a crate that contains them (`jiff` can do this) |
| `/tmp`, user names | Strange errors with files | `distroless` |

`gcr.io/distroless/static-debian13:nonroot` has exactly these things and is about 2 MB large. For most services, this is the best basis. With glibc: `distroless/cc`.

And did you notice that `docker stop` needed the `-t 1`? Our program does not react to SIGTERM. As process number 1 in a container, a program does not end by itself on it. So use a graceful stop, as in [Web services](/programming/rust/38-web-services/#stopping-gracefully).

### Which version is running there?

At night, the first question is: "Which version is that?" In the example, you have seen the way:

- `env!("CARGO_PKG_VERSION")` is the number from `Cargo.toml`, put in while compiling.
- `option_env!("GIT_COMMIT")` is a variable **while building**. If it is not there: `None`.
- Print both with `--version`, in the start message, and as a metric.

### Building more quickly

Rust builds slowly. Why? It makes a separate version of each generic function for each type, and optimises very thoroughly. What helps, sorted by effect:

1. **`cargo check` instead of `cargo build`** while writing. It checks everything, and makes no machine code.
2. **Fewer dependencies**, and only the features that you need. `cargo tree` shows them all. `cargo build --timings` draws a picture of what takes how long.
3. **Large projects as a workspace** with several crates. Only what has changed, and what depends on it, is built anew.
4. **In CI:** keep `~/.cargo/registry` and `target` between runs. For GitHub Actions, the action `Swatinem/rust-cache` does it. For several machines together: `sccache`.
5. **Dependencies optimised, own code not:** for programs that are unbearably slow in debug:

```toml
[profile.dev.package."*"]
opt-level = 2
```

The linker used to be a well-known brake. Since Rust 1.90, the quick `lld` is the default on Linux with x86-64.

### Making a release

What should run in CI at each release, in this order?

```mermaid
flowchart TD
  T["Tag v1.4.0"] --> C["fmt, clippy,<br/>tests, audit"]
  C --> B["Build for<br/>all targets"]
  B --> S["Checksums,<br/>SBOM, signature"]
  S --> P["Publish"]
  P --> R["1 café"]
  R -->|"one day, all quiet"| M["5 cafés"]
  M -->|"all quiet"| A["40 cafés"]
```

- **SBOM** (*software bill of materials*): a list of all crates that are in it. `cargo cyclonedx` makes one. `cargo auditable` puts the list **into the program itself**. Then you can ask a file that has been running for two years: "Do you contain the crate with the gap?"
- **Signature:** `cosign` for images, the "attestations" of GitHub for files. They prove that the file comes from this build.
- For command-line tools, `cargo-dist` makes the whole process: files for all systems, an installer, the page with the release.
- **Libraries** go to crates.io with `cargo publish`. This is final: a version can be blocked (`cargo yank`), but not deleted. `cargo-semver-checks` finds changes that break others.

### Out into the world, in steps

A release is not "copy the file". It is a series of questions:

1. **Can both versions run at the same time?** Database, messages, interfaces. You know the pattern *expand and contract* from [Databases](/programming/rust/39-databases/#changing-tables-migrations).
2. **First to a few** (*canary*). One café, one server, one percent.
3. **What do you look at, and for how long?** Decide it **before**: errors, p99, orders per minute. A comparison with the old version at the same time, not with yesterday.
4. **How do you get back?** The old file is still there, and somebody has tried out the way back.
5. **Settings are releases, too.** CrowdStrike's file was not a program, but "only data". It had the same effect.

## Worked example

Now for the 40 cafés. Lena makes a list of what is out there:

| Café | System | Processor |
| --- | --- | --- |
| 31 | Ubuntu 24.04 | x86-64 |
| 1, the old mill | something from 2014 | x86-64 |
| 8 | Raspberry Pi | ARM, 64 bits |

**1. How many different files?** Two processors, so two files. With musl, the age of the system no longer matters.

**2. Is musl quick enough?** A till has one user. Yes, even without another allocator.

**3. How does the café know that the file has arrived in one piece?** Checksums.

**4. How do you get back?** The version is in the name of the file. A link called `till` points to the current one. Going back means turning the link round.

```bash
cat > src/main.rs << 'END'
fn main() {
    println!("till {} for {}", env!("CARGO_PKG_VERSION"), std::env::consts::ARCH);
}
END
cat > release.sh << 'END'
#!/usr/bin/env bash
set -euo pipefail
version=$(cargo pkgid | cut -d'#' -f2 | cut -d@ -f2)
rm -rf dist && mkdir dist
for target in x86_64-unknown-linux-musl aarch64-unknown-linux-musl; do
  cargo build -q --release --locked --target "$target"
  cp "target/$target/release/till" "dist/till-$version-${target%%-*}"
done
cd dist && sha256sum till-* > SHA256SUMS
END
bash release.sh
ls dist

echo "--- in the café:"
mkdir -p cafe && cp dist/* cafe/ && cd cafe
sha256sum --check SHA256SUMS
ln -sfn till-0.1.0-x86_64 till
./till
cd ../..
```

```text title="Example run"
SHA256SUMS
till-0.1.0-aarch64
till-0.1.0-x86_64
--- in the café:
till-0.1.0-aarch64: OK
till-0.1.0-x86_64: OK
till 0.1.0 for x86_64
```

- `set -euo pipefail`: the script stops at the first error, at unknown variables, and at errors in the middle of a pipe.
- `ln -sfn`: makes the link, even if there is already one with this name.
- The old mill gets its new file first, by the way. Not out of trust, but because there, the owner is Mira's aunt, and she calls at once if something is strange.

**What you should remember:** Build once, check, and deliver **the same** file everywhere. First to a few. And only what has a way back is a release. Everything else is a bet.

## Demo lab

1. `./42-building-and-releasing/setup.sh`, then `cd ~/rust-labs/42-building-and-releasing`.
2. You build an `updater`: it checks the checksum of a new version, tries it out with `--version`, switches over to it in a single step, and goes back by itself if the new one does not start.
3. The tests make small "programs" out of shell scripts: good ones, damaged ones, some that crash, and some that hang.
4. `cargo test`, then compare with the solution, then `./42-building-and-releasing/teardown.sh`.

## Exercises

**Recall**

1. Name three differences between a debug and a release build.
2. What is a target? Take `aarch64-unknown-linux-musl` apart.
3. What is in an image `FROM scratch`?

**Apply**

4. Write the profile for a tool that should be as small as possible.
5. Your program should print `till 1.4.0 (4f2c9ab)` with `--version`. Which two macros do you need?
6. Which command shows why the crate `syn` is in your project?

**Troubleshoot**

7. `version 'GLIBC_2.38' not found`. What has happened, and what are two solutions?
8. In the container, `docker stop` always takes 10 seconds. Why?
9. In `FROM scratch`, the program reports "invalid peer certificate: UnknownIssuer" at each HTTPS request. On the laptop, it works.

**Design**

10. `panic = "abort"` for a web server: yes or no?
11. CI needs 14 minutes. How do you proceed?
12. 2,000 devices are to get an update at night. Plan it.

<details>
<summary>Solutions</summary>

1. Speed of the program, duration of the building, checks for overflow (panic or wrapping), `debug_assert!`, size.
2. The description of the machine for which one builds: ARM with 64 bits, no particular manufacturer, Linux, with the C library musl.
3. Nothing, except for what you copy into it.
4. `opt-level = "z"`, `lto = true`, `codegen-units = 1`, `panic = "abort"`, `strip = true`.
5. `env!("CARGO_PKG_VERSION")` and `option_env!("GIT_COMMIT")`.
6. `cargo tree --invert syn`, short `-i`.
7. It was built on a newer system than the one on which it runs. Build with musl, or on an older system.
8. The program does not react to SIGTERM, so Docker waits for 10 seconds and then sends SIGKILL. Catch the signal and stop gracefully.
9. The list of the certificate authorities is missing in the empty image. Take `distroless/static`, or build the list in.
10. No. One panic in one request would end the process, and with it all the others. With `"unwind"`, only this one task fails.
11. Measure first: `cargo build --timings`, and the times of the single steps. Then: a cache for `target` and the registry, tests and Clippy in parallel jobs, remove unnecessary features, split the workspace.
12. First 5 devices of your own, then 1 percent, 10, 50, 100, with a pause and fixed numbers to look at in between. It stops by itself if something is wrong. Each device keeps the old version and goes back if the new one does not report within some minutes. Spread the time by chance, so that not all of them load at the same moment.

</details>

## Break-fix scenario

Time limit: 20 minutes. `./42-building-and-releasing/break.sh`, then `~/rust-labs/42-building-and-releasing-broken`.

**The message:** "The power went out during the update. Now the till has no program at all. And in another café, the updater has been hanging for two days."

<details>
<summary>Solution</summary>

1. `cargo test` shows `there_is_always_a_current_version` and `a_hanging_version_is_refused`.
2. **No program:** the switch first deletes the link and then makes a new one. In between, there is none. If the power goes out exactly there, it stays like that. Repair: make a new link under another name (`current.new`), then `rename` it over the old one. For the kernel, renaming is one single step.
3. **The hanging:** the trial with `--version` waits without a time limit (`output()`). A version that hangs also stops the updater. Repair: `spawn`, then ask regularly with `try_wait`, and `kill` after the time limit. And after `kill`, also `wait`, otherwise a zombie remains.
4. Lesson: think at each line: "what if the power goes out **now**?" And a trial without a time limit is not a trial.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 8 of 10. Explain any wrong answer to yourself before you continue.

```quiz
? Which option belongs to cargo build before you measure or deliver?
= --release | -r
! Debug builds are often 10 to 50 times slower.

? A program built on Ubuntu 24.04 with glibc is to run on a system from 2014. What happens?
+ It does not start, because the glibc there is too old
- It runs, but more slowly
- It asks for an update
! glibc works in one direction only: newer is fine, older is not.

? Which C library is built in completely, so that one file runs on every Linux?
= musl
! The target is called x86_64-unknown-linux-musl.

? What does strip = true remove?
- Unused functions
+ The names of functions and other information for debugging
- Comments
! The program gets smaller, but backtraces lose their names.

? Why does a Dockerfile for Rust have two stages?
- Because Cargo needs two passes
+ So that the compiler and the sources do not end up in the delivered image
- So that it builds more quickly
! Only the finished file is copied into the second stage.

? Which base image is completely empty?
= scratch
! Certificates and time zones are also missing there.

? What does the option --locked do?
- It locks the target directory
+ It builds with exactly the versions from Cargo.lock, or stops with an error
- It forbids unsafe code
! So a release is built from what has been tested.

? What is a canary release?
- A release at night
- A release without tests
+ A release that first goes to a few, and is watched
! If something is wrong, only a few are affected.

? You are writing code and want to know quickly whether it is correct. Which command?
= cargo check | cargo c
! It leaves out making the machine code.

? How do you switch to a new version so that there is always a valid one?
+ Make the new link beside it, then rename it over the old one
- Delete the old link, then make the new one
- Copy the new file over the running one
! Renaming is a single step for the kernel.
```

## Common mistakes

| Mistake | Effect | Better |
| --- | --- | --- |
| Measuring or delivering a debug build | "Rust is slow" | `--release` |
| `Cargo.lock` not in Git | Each build has other versions | Check it in, `--locked` |
| `COPY . .` without a cache | Each build loads everything anew | `--mount=type=cache`, or `cargo-chef` |
| `target` copied into the image context | Gigabytes, slow | `.dockerignore` |
| musl for a server with many threads, unmeasured | Unexpectedly slow | Another allocator, or glibc |
| To everybody at once | One mistake hits everybody | In steps |

## In production

- Build the file **once**, and let the same one go through test, trial and operation. Whoever builds anew for each step delivers something untested.
- Keep the debug information of each release (`split-debuginfo`), so that you can read a crash months later.
- Pin the version of Rust in `rust-toolchain.toml`. Update it on purpose, not by chance.
- Pin base images with their checksum (`@sha256:...`), and let a robot suggest new ones.
- Practise the way back. A rollback that has never been tried out does not exist.

## The same idea in other languages

| | Rust | Go | Python | Java |
| --- | --- | --- | --- | --- |
| What is delivered | One file | One file | Interpreter, packages, code | JVM and jar |
| Really without a libc? | With the musl target | With `CGO_ENABLED=0` | No | No |
| Other processor | `--target`, linker needed | `GOARCH=arm64`, that is all | Packages for this processor | Runs anywhere with a JVM |
| Smallest image | About 1 MB | About 5 MB | About 50 MB | About 80 MB |
| Build time | Long | Short | None | Medium |

Go is clearly more convenient here: it has no libc to think about, and its compiler is quick. Rust pays with build time for speed at run time. For the general rules on images, see [Container images](/programming/deploying/02-container-images/).

## Oral questions

1. What do you set in the release profile of a server, and why? (See [The knobs](#the-knobs).)
2. Why does a program not start on an older Linux, and what are the ways out? ([One file for every Linux](#one-file-for-every-linux))
3. Explain the Dockerfile of this page line by line. ([A container of one megabyte](#a-container-of-one-megabyte))
4. Rust builds slowly. What do you do about it? ([Building more quickly](#building-more-quickly))
5. How do you bring a new version to 2,000 devices? ([Out into the world](#out-into-the-world-in-steps))

## Cheat sheet

```toml
[profile.release]              # server
lto = "thin"
codegen-units = 1
debug = "line-tables-only"

[profile.small]                # cargo build --profile small
inherits = "release"
opt-level = "z"
lto = true
panic = "abort"
strip = true
```

```bash norun
rustup target add x86_64-unknown-linux-musl
cargo build --release --locked --target x86_64-unknown-linux-musl
cargo build --timings                  # where does the time go?
cargo tree -i syn                      # who needs this crate?
ldd FILE; file FILE                    # what does it need, what is it?
docker build --build-arg GIT_COMMIT=$(git rev-parse --short HEAD) -t till .
```

## Primary sources

- [The Cargo Book: profiles](https://doc.rust-lang.org/cargo/reference/profiles.html) and [build cache](https://doc.rust-lang.org/cargo/reference/build-cache.html)
- [rustc: platform support](https://doc.rust-lang.org/rustc/platform-support.html), all targets
- [min-sized-rust](https://github.com/johnthagen/min-sized-rust), every trick for small files
- [Distroless images](https://github.com/GoogleContainerTools/distroless)
- [CrowdStrike: root cause analysis of August 2024](https://www.crowdstrike.com/wp-content/uploads/2024/08/Channel-File-291-Incident-Root-Cause-Analysis-08.06.2024.pdf)

```next
win One command, two files, forty cafés, and a way back. Even the old mill has the new till, and Mira's aunt has not called.
hook Stage 7 goes down, below the comfortable surface. It begins with a bet. Zoë says that she can make the evaluation of the year ten times quicker, without understanding what it calculates. What does she know about memory that Lena does not?
/programming/rust/#stage-7-systems-programming | Stage 7: Systems programming
```
