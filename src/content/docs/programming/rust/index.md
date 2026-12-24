---
title: Rust
description: The complete Rust course, from the first program to ownership, async, unsafe code and complex systems.
sidebar:
  label: Overview
  order: 0
---

Rust gives you the speed of C, and its compiler refuses many of the mistakes that
make C dangerous. The price is a steep start: most beginners argue with the
compiler for some weeks. Then the same rules begin to help.

```story
In every branch of the Blue Cup stands a coffee machine called Bruna, with a very small computer inside. Her old program was written in C by somebody who signed only as "R.". It counts wrong, it shows the names of old drinks, and about every second Tuesday it simply stops.
You write her a new one. The first lessons need only a few lines. At the end of the course, all machines of all branches talk to a system that you have built yourself, from the network protocol to the storage engine, and it survives when a branch loses power.
```

You need the [shell](/linux/01-shell/) and no other programming language. If you
know one already, the first stage will be quick. The course goes slowly where
Rust is hard: ownership, borrowing and lifetimes have their own stage.

```mermaid
flowchart LR
  a[First programs] --> b[Ownership] --> c[Types and traits] --> d[Code to trust] --> e[Concurrency and async] --> f[Tools and services] --> g[Systems] --> h[Complex systems]
```

## How a lesson works

```cards
question | **Guess first** | A small riddle before the answer. Being wrong is allowed, and helps you to remember.
book | **The basics first** | Small examples that you run yourself. Every output on these pages is real.
tool | **Then the depth** | How it works inside, and what experts must know. You may come back for it later.
run | **Lab, break-fix, quiz** | A project to build, a broken one to repair, and ten questions.
```

The labs are in [labs/programming/rust](https://github.com/prasaisushant/learn/tree/main/labs/programming/rust)
in the repository of this site. All examples were run with Rust 1.100.

## Course contents

Every stage builds on the one before. At the end, you find questions and tasks for interviews, and a cheat sheet.

### Stage 1: First programs

Small programs that read, decide, calculate and print. You learn to use the compiler as a helper.

| Lesson | What you learn |
| --- | --- |
| [The first program and Cargo](/programming/rust/01-first-program/) | Installing Rust, creating, building and running a project, reading error messages |
| [Values and types](/programming/rust/02-values-and-types/) | Numbers and their sizes, overflow, text, tuples, arrays, printing |
| [Variables](/programming/rust/03-variables/) | `let`, `mut`, shadowing, constants, scope |
| [Functions and expressions](/programming/rust/04-functions/) | Parameters, results, what the semicolon does, pure functions |
| [Decisions and loops](/programming/rust/05-decisions-and-loops/) | `if`, `match`, `for`, `while`, `loop`, trying again with a limit |
| [A complete small program](/programming/rust/06-input-and-programs/) | Input, arguments, exit codes, a first library |

### Stage 2: Ownership, the heart of Rust

The idea that makes Rust different. Slowly, with pictures of the memory.

| Lesson | What you learn |
| --- | --- |
| [Stack and heap](/programming/rust/07-stack-and-heap/) | Where values live, and why it matters here |
| [Ownership and moves](/programming/rust/08-ownership/) | One owner, moving, `Clone` and `Copy`, when memory is freed |
| [Borrowing](/programming/rust/09-borrowing/) | Shared and mutable references, one writer or many readers |
| [Strings and slices](/programming/rust/10-strings-and-slices/) | `String` and `&str`, UTF-8, parts of a list |
| [Structs and methods](/programming/rust/11-structs/) | Your own types with named parts, `impl`, constructors |
| [Lifetimes](/programming/rust/12-lifetimes/) | What the compiler asks, reading `'a`, common solutions |
| [Working with the borrow checker](/programming/rust/13-borrow-checker/) | The most common errors, and how to change the design |

### Stage 3: Types and traits

Types that can hold only good values, and code that works for many types.

| Lesson | What you learn |
| --- | --- |
| [Enums and pattern matching](/programming/rust/14-enums/) | States that cannot be wrong, `Option`, matching deeply |
| [Errors](/programming/rust/15-errors/) | `Result`, the `?` operator, your own errors, when to panic |
| [Collections](/programming/rust/16-collections/) | `Vec`, `HashMap`, `BTreeMap`, `HashSet`, `VecDeque`, choosing one |
| [Traits and generics](/programming/rust/17-traits/) | Shared behaviour, bounds, associated types |
| [Trait objects and conversions](/programming/rust/18-trait-objects/) | `dyn`, static and dynamic calls, `From`, `Deref`, operators |
| [Closures](/programming/rust/19-closures/) | Functions that remember, `Fn`, `FnMut`, `FnOnce` |
| [Iterators](/programming/rust/20-iterators/) | Lazy chains, your own iterators, speed |
| [Smart pointers](/programming/rust/21-smart-pointers/) | `Box`, `Rc`, `RefCell`, `Weak`, `Drop` |
| [Project: a small grep](/programming/rust/22-project-grep/) | A tool with files, errors, options and tests |

### Stage 4: Code that others can trust

From "it works" to "it can be maintained for years".

| Lesson | What you learn |
| --- | --- |
| [Modules, crates and workspaces](/programming/rust/23-modules/) | Structure, visibility, features, versions |
| [Testing](/programming/rust/24-testing/) | Unit, integration and documentation tests, property tests, fuzzing |
| [Tools and the supply chain](/programming/rust/25-tools/) | Clippy, documentation, `cargo audit`, `cargo deny`, CI |
| [Designing an interface](/programming/rust/26-interface-design/) | Newtypes, builders, states in types, versions that do not break |
| [Project: a log analyser](/programming/rust/27-project-log-analyser/) | Gigabytes of logs without loading them into memory |

### Stage 5: Concurrency and async

Many things at the same time, without data races.

| Lesson | What you learn |
| --- | --- |
| [Threads and channels](/programming/rust/28-threads-and-channels/) | Starting, joining, scoped threads, sending values |
| [Shared state](/programming/rust/29-shared-state/) | `Arc`, `Mutex`, `RwLock`, `Condvar`, `Send` and `Sync`, deadlocks |
| [Atomics and memory ordering](/programming/rust/30-atomics/) | Counters without locks, orderings, building a lock |
| [How async works](/programming/rust/31-how-async-works/) | Futures, polling, wakers, your own small executor |
| [Tokio](/programming/rust/32-tokio/) | Tasks, timers, `select!`, channels, limits, blocking work |
| [Async in depth](/programming/rust/33-async-in-depth/) | Cancellation, `Pin`, streams, typical faults |
| [Project: a health checker](/programming/rust/34-project-health-checker/) | An async service that tests many addresses |

### Stage 6: Tools and services

What you need for daily work with infrastructure.

| Lesson | What you learn |
| --- | --- |
| [Command-line tools](/programming/rust/35-command-line-tools/) | clap, configuration, signals, output for people and machines |
| [Data formats](/programming/rust/36-data-formats/) | serde with JSON, YAML and TOML, binary formats |
| [HTTP clients](/programming/rust/37-http-clients/) | reqwest, timeouts, trying again, limits |
| [Web services](/programming/rust/38-web-services/) | axum, shared state, middleware, errors, graceful stop |
| [Databases](/programming/rust/39-databases/) | sqlx, pools, transactions, migrations |
| [Logs, metrics and traces](/programming/rust/40-observability/) | `tracing`, Prometheus, OpenTelemetry |
| [gRPC and message queues](/programming/rust/41-grpc-and-queues/) | Protocol buffers, tonic, workers that do not lose jobs |
| [Building and releasing](/programming/rust/42-building-and-releasing/) | Static programs, other platforms, small images, faster builds |

### Stage 7: Systems programming

Below the comfortable surface.

| Lesson | What you learn |
| --- | --- |
| [Performance](/programming/rust/43-performance/) | Benchmarks, flame graphs, memory layout, avoiding copies |
| [Unsafe Rust](/programming/rust/44-unsafe-rust/) | What it allows, the promises you must keep, Miri |
| [Working with C](/programming/rust/45-working-with-c/) | Calling C from Rust and Rust from C |
| [Macros](/programming/rust/46-macros/) | Reading them, `macro_rules!`, derive macros |
| [Linux from Rust](/programming/rust/47-linux/) | System calls, signals, namespaces, cgroups |
| [eBPF](/programming/rust/48-ebpf/) | Small programs in the kernel with Aya |
| [Without an operating system](/programming/rust/49-embedded/) | `no_std`, embedded programs, Bruna's own chip |
| [WebAssembly](/programming/rust/50-webassembly/) | Small, isolated programs for proxies and plugins |
| [Project: a container starter](/programming/rust/51-project-container-starter/) | Namespaces, limits and a root file system of its own |

### Stage 8: Complex systems

Each lesson builds one real system, with its faults, tests and measurements.

| Lesson | What you learn |
| --- | --- |
| [A load balancer](/programming/rust/52-load-balancer/) | An async proxy with health checks, limits and graceful reload |
| [A storage engine](/programming/rust/53-storage-engine/) | A key-value store with a write-ahead log, compaction and recovery after a crash |
| [A database server](/programming/rust/54-database-server/) | Your own network protocol, pipelining, backpressure |
| [A replicated store](/programming/rust/55-replicated-store/) | Raft: leader election, a replicated log, tests with broken networks |
| [A job system](/programming/rust/56-job-system/) | Queues, schedules, idempotency, workers that crash |
| [A Kubernetes operator](/programming/rust/57-kubernetes-operator/) | Custom resources and a control loop with kube-rs |
| [Large systems](/programming/rust/58-large-systems/) | Architecture, overload, deterministic simulation, evolution over years |

### Interview preparation

The last part of the course.

| Lesson | What you learn |
| --- | --- |
| [Interview questions](/programming/rust/95-interview-questions/) | From basic to expert, with short and deep answers |
| [Interview tasks](/programming/rust/96-interview-tasks/) | Practical tasks with solutions |
| [Cheat sheet](/programming/rust/99-cheat-sheet/) | The whole language on one page |

## When you have finished

You can design a program around ownership instead of fighting the compiler, write
and release a tool with tests, explain what an async runtime does, judge whether
a piece of `unsafe` code keeps its promises, and build a system of several
machines that loses no data when one of them dies.

## Primary sources

- [The Rust Programming Language](https://doc.rust-lang.org/book/)
- [Rust by Example](https://doc.rust-lang.org/rust-by-example/)
- [The reference](https://doc.rust-lang.org/reference/)
- [The Rustonomicon, on unsafe code](https://doc.rust-lang.org/nomicon/)
