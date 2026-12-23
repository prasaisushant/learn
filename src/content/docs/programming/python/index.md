---
title: Python
description: The complete Python course, from the first line to concurrency, packaging, internals and production services.
sidebar:
  label: Overview
  order: 0
---

Python is easy to begin and takes long to master. A first useful script needs an
hour. Knowing why it leaks memory, why threads do not make it faster, or how to
ship it to 300 servers needs much more. This course covers both ends.

You need no programming experience. You need the
[shell](/linux/01-shell/) and a Linux machine.

```mermaid
flowchart LR
  a[First programs] --> b[The language] --> c[Reliable code] --> d[Automation] --> e[Concurrency] --> f[Internals] --> g[Production]
```

## Course contents

### Stage 1: First programs

| Lesson | What you learn |
| --- | --- |
| Running Python | The interpreter, scripts, the `#!` line, reading an error message |
| Values and variables | Numbers, text, `True` and `False`, `None`, names that point to values |
| Text | Slicing, methods, f-strings, Unicode and bytes |
| Decisions and loops | `if`, `for`, `while`, `match`, what counts as true |
| Lists and tuples | Indexes, slices, sorting, changing a list while others use it |
| Dictionaries and sets | Lookup by key, counting, grouping, removing duplicates |
| Functions | Parameters, defaults, return values, scope, the trap of a mutable default |

### Stage 2: The language in depth

| Lesson | What you learn |
| --- | --- |
| Files and paths | `pathlib`, text and binary files, `with`, large files |
| Errors | `try`, `except`, `finally`, raising, your own exception types |
| Modules and packages | Imports, the search path, `__main__`, project layout |
| Comprehensions and generators | Compact loops, `yield`, working on data that does not fit in memory |
| Classes | Attributes, methods, inheritance, composition, data classes |
| The data model | Special methods, iterators, context managers, properties |
| Decorators and closures | Functions that change functions: retry, cache, timing |
| Type hints | Generics, protocols, checking with mypy or Pyright |

### Stage 3: Code that others can trust

| Lesson | What you learn |
| --- | --- |
| Environments and dependencies | `venv`, pip, uv, lock files, hashes |
| Testing | pytest, fixtures, parameters, fakes, coverage |
| Debugging | `pdb`, reading long tracebacks, finding the smallest example |
| Style and checks | Ruff, formatting, checks before each commit |
| Logging | Levels, structured logs, what never to log |

### Stage 4: Automation for infrastructure

| Lesson | What you learn |
| --- | --- |
| Command-line tools | Arguments, exit codes, standard input and output, `argparse` |
| Running other programs | `subprocess`, timeouts, output, why `shell=True` is dangerous |
| JSON, YAML, TOML and CSV | Safe loading, validation, large files |
| HTTP and APIs | Requests, authentication, paging, retries with growing pauses |
| Servers, cloud and Kubernetes | SSH, the AWS SDK, the Kubernetes client |
| Databases | Connections, parameters against SQL injection, transactions |

### Stage 5: Doing many things at once

| Lesson | What you learn |
| --- | --- |
| Threads and the GIL | When threads help, races, locks, queues |
| Processes | Using several CPUs, pools, passing data |
| asyncio | The event loop, tasks, timeouts, cancelling, limits |
| Choosing between them | Waiting work against calculating work, free-threaded Python |

### Stage 6: How Python works inside

| Lesson | What you learn |
| --- | --- |
| Objects and memory | Reference counts, the garbage collector, finding a leak |
| Bytecode and the interpreter | `dis`, the adaptive interpreter, the JIT compiler |
| Performance | Measuring first, `cProfile`, py-spy, choosing better data structures |
| Beyond Python | C extensions, extensions in Rust with PyO3 |

### Stage 7: Production

| Lesson | What you learn |
| --- | --- |
| Web services | FastAPI, workers, health checks, graceful stop |
| Packaging | `pyproject.toml`, wheels, a private package index |
| Containers | Small images, memory limits, signals, non-root users |
| Security | Unsafe input, `pickle`, secrets, dependency scans |

## Projects

Each project uses only what the course has taught up to that point.

1. **Log report:** read a large access log and print the busiest addresses and slowest pages.
2. **Backup checker:** a tested command-line tool that finds missing or old backups and returns the right exit code.
3. **Cloud inventory:** ask several APIs at the same time, handle limits and failures, write one report.
4. **Small service:** an API with a database, tests, metrics, a container image and a pipeline.

## When you have finished

You can write, test and publish a tool without help, read unknown Python code,
find a slow or leaking part with a profiler, and explain why you chose threads,
processes or asyncio.

## Primary sources

- [The Python tutorial](https://docs.python.org/3/tutorial/)
- [The language reference](https://docs.python.org/3/reference/)
- [The standard library](https://docs.python.org/3/library/)
