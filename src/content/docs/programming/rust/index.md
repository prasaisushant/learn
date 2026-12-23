---
title: Rust
description: The complete Rust course, from the first program to ownership, async, unsafe code and systems tools.
sidebar:
  label: Overview
  order: 0
---

Rust gives you the speed of C, and its compiler refuses many of the mistakes that
make C dangerous. The price is a steep start. Most beginners argue with the
compiler for some weeks. Then the same rules begin to help.

This course goes slowly where Rust is hard: ownership, borrowing and lifetimes
have their own stage. If this is your first language, learn
[Python](/programming/python/) or [Go](/programming/go/) first. You also need
the [shell](/linux/01-shell/).

```mermaid
flowchart LR
  a[First programs] --> b[Ownership] --> c[Types and traits] --> d[Reliable code] --> e[Concurrency and async] --> f[Tools and services] --> g[Systems]
```

## Course contents

### Stage 1: First programs

| Lesson | What you learn |
| --- | --- |
| Cargo and the compiler | Creating, building, running, reading Rust's error messages |
| Values and types | Numbers, `bool`, `char`, tuples, arrays, overflow |
| Variables | `let`, `mut`, shadowing, constants |
| Functions and expressions | Return values, blocks that give a value |
| Decisions and loops | `if`, `match`, `loop`, `while`, `for`, ranges |

### Stage 2: Ownership, the heart of Rust

| Lesson | What you learn |
| --- | --- |
| Stack and heap | Where values live, and why it matters here |
| Ownership and moves | One owner, moving, `Clone` and `Copy`, when memory is freed |
| Borrowing | Shared and mutable references, the rule of one writer or many readers |
| Slices and strings | `String` and `&str`, parts of a list |
| Lifetimes | What the compiler asks, reading `'a`, common solutions |
| Working with the borrow checker | The ten most common errors, and how to change the design |

### Stage 3: Types and traits

| Lesson | What you learn |
| --- | --- |
| Structs and methods | Your own types, `impl`, constructors |
| Enums and pattern matching | `Option`, states that cannot be wrong |
| Errors | `Result`, the `?` operator, your own errors, when to `panic` |
| Collections | `Vec`, `HashMap`, `HashSet`, choosing one |
| Traits and generics | Shared behaviour, bounds, static and dynamic calls |
| Closures and iterators | Lazy chains, capturing values, speed |
| Smart pointers | `Box`, `Rc`, `Arc`, `RefCell`, `Drop` |

### Stage 4: Code that others can trust

| Lesson | What you learn |
| --- | --- |
| Modules, crates and workspaces | Structure, visibility, features, versions |
| Testing | Unit, integration and documentation tests, property tests |
| Tools | rustfmt, Clippy, `cargo audit`, `cargo deny` |
| Documentation | Comments that become web pages, tested examples |

### Stage 5: Concurrency and async

| Lesson | What you learn |
| --- | --- |
| Threads and channels | Starting, joining, sending values |
| Shared state | `Mutex`, `RwLock`, atomics, `Send` and `Sync` |
| How async works | Futures, polling, executors, why nothing happens without `.await` |
| Tokio | Tasks, timers, `select!`, limits, blocking work |
| Typical async faults | A lock held across `.await`, cancelled tasks, blocked executors |

### Stage 6: Tools and services

| Lesson | What you learn |
| --- | --- |
| Command-line tools | clap, exit codes, configuration, coloured output |
| Data formats | serde with JSON, YAML and TOML |
| HTTP clients and servers | reqwest, axum, timeouts, graceful stop |
| Databases | sqlx, pools, queries checked at build time |
| Logs, metrics and traces | The `tracing` crate, OpenTelemetry |
| Building and releasing | Static programs with musl, other platforms, small images, faster builds |

### Stage 7: Systems programming

| Lesson | What you learn |
| --- | --- |
| Performance | Benchmarks, flame graphs, avoiding copies |
| Unsafe Rust | What it allows, the promises you must keep, Miri |
| Working with C | Calling C from Rust and Rust from C |
| Macros | Reading them, writing small ones, derive macros |
| Linux from Rust | System calls, signals, namespaces, eBPF with Aya |
| WebAssembly | Small, isolated programs for proxies and plugins |

## Projects

Each project uses only what the course has taught up to that point.

1. **Small grep:** search files for text, with clear errors and tests.
2. **Log analyser:** read gigabytes quickly without loading them into memory.
3. **Health checker:** an async service that tests many addresses and exports metrics.
4. **Tiny container starter:** start a process in its own namespaces and limit its memory.

## When you have finished

You can design a program around ownership instead of fighting the compiler, write
and release a tool with tests, explain what an async runtime does, and judge
whether a piece of `unsafe` code keeps its promises.

## Primary sources

- [The Rust Programming Language](https://doc.rust-lang.org/book/)
- [Rust by Example](https://doc.rust-lang.org/rust-by-example/)
- [The reference](https://doc.rust-lang.org/reference/)
- [The Rustonomicon, on unsafe code](https://doc.rust-lang.org/nomicon/)
