---
title: Go
description: The complete Go course, from the first program to concurrency, services, Kubernetes controllers and the runtime.
sidebar:
  label: Overview
  order: 0
---

Docker, Kubernetes, Terraform and Prometheus are written in Go. If you know the
language, you can read those tools when their documentation ends, and you can
write your own.

The language is small. You can learn its rules quickly. Writing correct programs
that do many things at once takes practice, and that is where this course spends
most of its time.

You need no programming experience, only the [shell](/linux/01-shell/). If Go is
your first language, take more time for stage 1.

```mermaid
flowchart LR
  a[First programs] --> b[The language] --> c[Reliable code] --> d[Concurrency] --> e[Tools and services] --> f[Runtime] --> g[Cloud native]
```

## Course contents

### Stage 1: First programs

| Lesson | What you learn |
| --- | --- |
| Building and running | `go run`, `go build`, modules, reading compiler errors |
| Values and types | Numbers, strings, `bool`, constants, zero values |
| Decisions and loops | `if`, `switch`, the only loop: `for` |
| Functions | Several return values, closures, `defer` |
| Arrays and slices | Length, capacity, `append`, slices that share memory |
| Maps | Lookup, missing keys, the nil map, random order |
| Strings, bytes and runes | UTF-8, building text, conversions |

### Stage 2: The language in depth

| Lesson | What you learn |
| --- | --- |
| Pointers | Addresses, `nil`, copying or sharing a value |
| Structs and methods | Your own types, embedding, value and pointer receivers |
| Interfaces | Small interfaces, `io.Reader` and `io.Writer`, the nil interface trap |
| Errors | Returning, wrapping, `errors.Is`, `errors.As`, when to `panic` |
| Generics | Type parameters, constraints, when not to use them |
| Packages and modules | Names, exported parts, `internal`, versions, `go.sum` |
| Iterators | `range` over functions, the `slices` and `maps` packages |

### Stage 3: Code that others can trust

| Lesson | What you learn |
| --- | --- |
| Testing | Table tests, subtests, fakes, test files |
| Benchmarks and fuzzing | Measuring correctly, random input that finds bugs |
| Tools | `gofmt`, `go vet`, Staticcheck, `govulncheck` |
| Debugging | Delve, stack traces, logs with `log/slog` |

### Stage 4: Doing many things at once

| Lesson | What you learn |
| --- | --- |
| Goroutines | Starting, waiting, `sync.WaitGroup`, leaks |
| Channels | Sending, closing, buffers, `select` |
| Shared memory | Mutexes, atomics, the race detector |
| Context | Timeouts, cancelling, passing it through a program |
| Patterns | Worker pools, pipelines, limits, `errgroup` |
| Typical faults | Deadlocks, leaks, races, and how each looks in production |

### Stage 5: Tools and services

| Lesson | What you learn |
| --- | --- |
| Command-line tools | Flags, exit codes, Cobra, configuration |
| Files, JSON and YAML | Streams, struct tags, unknown fields |
| HTTP clients | Timeouts, reused connections, retries, closing the body |
| HTTP servers | Routing, middleware, limits, graceful stop |
| gRPC | Protocol buffers, streaming, deadlines |
| Databases | `database/sql`, connection pools, transactions |
| Metrics and traces | Prometheus client, OpenTelemetry |

### Stage 6: How Go works inside

| Lesson | What you learn |
| --- | --- |
| The scheduler | Goroutines, threads, processors, `GOMAXPROCS` in containers |
| Memory | Stack and heap, escape analysis, struct layout |
| The garbage collector | `GOGC`, `GOMEMLIMIT`, pauses |
| Profiling | pprof, execution traces, finding the real cause |
| cgo and unsafe | What they cost, and how to avoid them |

### Stage 7: Cloud native Go

| Lesson | What you learn |
| --- | --- |
| Building and releasing | Static programs, other platforms, small images, signed releases |
| The Kubernetes client | `client-go`, watches, informers |
| Controllers | Reconcile loops, custom resources, Kubebuilder |
| Terraform providers | Resources, state, acceptance tests |
| Reading large projects | Finding your way through the Kubernetes source code |

## Projects

Each project uses only what the course has taught up to that point.

1. **Disk report:** walk through directories and print the largest ones.
2. **Port checker:** test many hosts at once with a limit, timeouts and tests.
3. **Metrics exporter:** a service that Prometheus can read, with graceful stop.
4. **Small controller:** watch a custom resource in Kubernetes and keep the cluster as described.

## When you have finished

You can write a 150-line tool with tests from an empty file and without
autocomplete, find a goroutine leak with pprof, explain the scheduler, and follow
a bug into the source code of Kubernetes.

## Primary sources

- [A Tour of Go](https://go.dev/tour/)
- [Effective Go](https://go.dev/doc/effective_go)
- [The language specification](https://go.dev/ref/spec)
- [The memory model](https://go.dev/ref/mem)
