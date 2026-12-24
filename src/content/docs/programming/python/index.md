---
title: Python
description: The complete Python course, from the first line to concurrency, packaging, internals and production services.
sidebar:
  label: Overview
  order: 0
---

Python is easy to begin and takes long to master. A first useful script needs an
hour. Knowing why it leaks memory, why threads do not make it faster, or how to
ship it to 300 servers needs much more. This course covers both ends, and goes on to
systems that must survive crashes, slow networks and many workers at once.

You need no programming experience. You need the
[shell](/linux/01-shell/) and a Linux machine.

```mermaid
flowchart LR
  a[First programs] --> b[The language] --> c[Reliable code] --> d[Automation] --> e[Concurrency] --> f[Internals] --> g[Production] --> h[Complex systems]
```

## Course contents

A lesson with a link is ready to read. The others follow in this order.

### Stage 1: First programs

| Lesson | What you learn |
| --- | --- |
| [What is programming?](/programming/python/01-what-is-programming/) | Program, interpreter, compiler, kinds of mistakes, how to split a problem |
| [Running Python](/programming/python/02-running-python/) | The interpreter, scripts, the `#!` line, reading an error message |
| [Values and variables](/programming/python/03-values-and-variables/) | Numbers, text, `True` and `False`, `None`, names that point to values |
| [Text](/programming/python/04-text/) | Slicing, methods, f-strings, Unicode and bytes |
| [Decisions and loops](/programming/python/05-decisions-and-loops/) | `if`, `for`, `while`, `match`, what counts as true |
| [Lists and tuples](/programming/python/06-lists-and-tuples/) | Indexes, slices, sorting, changing a list while others use it |
| [Dictionaries and sets](/programming/python/07-dictionaries-and-sets/) | Lookup by key, counting, grouping, removing duplicates |
| [Functions](/programming/python/08-functions/) | Parameters, defaults, return values, scope, the trap of a mutable default |

### Stage 2: The language in depth

| Lesson | What you learn |
| --- | --- |
| [Files and paths](/programming/python/09-files-and-paths/) | `pathlib`, text and binary files, `with`, large files |
| [Errors](/programming/python/10-errors/) | `try`, `except`, `finally`, raising, your own exception types |
| [Modules and packages](/programming/python/11-modules-and-packages/) | Imports, the search path, `__main__`, project layout |
| [Comprehensions and generators](/programming/python/12-generators/) | Compact loops, `yield`, working on data that does not fit in memory |
| [Classes](/programming/python/13-classes/) | Attributes, methods, inheritance, composition, data classes |
| [The data model](/programming/python/14-data-model/) | Special methods, iterators, context managers, properties |
| [Decorators and closures](/programming/python/15-decorators/) | Functions that change functions: retry, cache, timing |
| [Type hints](/programming/python/16-type-hints/) | Generics, protocols, checking with mypy or Pyright |
| [Regular expressions](/programming/python/56-regular-expressions/) | Search patterns, groups with names, replacing, patterns that hang |

### Stage 3: Code that others can trust

| Lesson | What you learn |
| --- | --- |
| [Environments and dependencies](/programming/python/17-environments/) | `venv`, pip, uv, lock files, hashes |
| [Testing](/programming/python/18-testing/) | pytest, fixtures, parameters, fakes, coverage |
| [Debugging](/programming/python/19-debugging/) | `pdb`, reading long tracebacks, finding the smallest example |
| [Style and checks](/programming/python/20-style-and-checks/) | Ruff, formatting, checks before each commit |
| [Logging](/programming/python/21-logging/) | Levels, structured logs, what never to log |

### Stage 4: Automation for infrastructure

| Lesson | What you learn |
| --- | --- |
| [Command-line tools](/programming/python/22-command-line-tools/) | Arguments, exit codes, standard input and output, `argparse` |
| [Running other programs](/programming/python/23-other-programs/) | `subprocess`, timeouts, output, why `shell=True` is dangerous |
| [JSON, YAML, TOML and CSV](/programming/python/24-data-formats/) | Safe loading, validation, large files |
| [HTTP and APIs](/programming/python/25-http-and-apis/) | Requests, authentication, paging, retries with growing pauses |
| [Servers, cloud and Kubernetes](/programming/python/26-servers-and-cloud/) | SSH, the AWS SDK, the Kubernetes client |
| [Databases](/programming/python/27-databases/) | Connections, parameters against SQL injection, transactions |

### Stage 5: Doing many things at once

| Lesson | What you learn |
| --- | --- |
| [Threads and the GIL](/programming/python/28-threads/) | When threads help, races, locks, queues |
| [Processes](/programming/python/29-processes/) | Using several CPUs, pools, passing data |
| [asyncio](/programming/python/30-asyncio/) | The event loop, tasks, timeouts, cancelling, limits |
| [Choosing between them](/programming/python/31-choosing/) | Waiting work against calculating work, free-threaded Python |

### Stage 6: How Python works inside

| Lesson | What you learn |
| --- | --- |
| [Objects and memory](/programming/python/32-memory/) | Reference counts, the garbage collector, finding a leak |
| [Bytecode and the interpreter](/programming/python/33-bytecode/) | `dis`, the adaptive interpreter, the JIT compiler |
| [Performance](/programming/python/34-performance/) | Measuring first, `cProfile`, py-spy, choosing better data structures |
| [Beyond Python](/programming/python/35-extensions/) | C extensions, extensions in Rust with PyO3 |

### Stage 7: Production

| Lesson | What you learn |
| --- | --- |
| [Web services](/programming/python/36-web-services/) | FastAPI, workers, health checks, graceful stop |
| [Packaging](/programming/python/37-packaging/) | `pyproject.toml`, wheels, a private package index |
| [Containers](/programming/python/38-containers/) | Small images, memory limits, signals, non-root users |
| [Security](/programming/python/39-security/) | Unsafe input, `pickle`, secrets, dependency scans |

### Stage 8: Complex systems

Up to here, you build programs that do one thing. Real systems have many parts, and
some of them are always broken. In this stage, you build such systems yourself, in
small steps.

| Lesson | What you learn |
| --- | --- |
| [Designing a larger program](/programming/python/40-larger-programs/) | Layers, dependencies in one direction, parts that can be exchanged, decisions written down |
| [Living with failure](/programming/python/41-failure/) | Timeouts, retries, operations that are safe to repeat, circuit breakers |
| [A job queue, step by step](/programming/python/42-job-queue/) | Workers, leases, jobs that survive a crash, dead letters |
| [Events and streams](/programming/python/43-streams/) | Producers and consumers, order, back pressure, delivery at least once |
| [Several machines](/programming/python/44-several-machines/) | Locks with an expiry, choosing a leader, what "consistent" means |
| [State and changes](/programming/python/45-changes/) | Migrations, versions of an API, changing a running system without a stop |
| [Plugins and extensions](/programming/python/46-plugins/) | Entry points, clear contracts, code that others can extend |
| [Observing the whole](/programming/python/47-observing/) | Metrics, traces and logs that belong together, finding a slow part |
| [Load and limits](/programming/python/48-load/) | Load tests, caches, pools, where the bottleneck is |

## Projects

The projects use what the lessons have taught, and go from small to large. Each one is a page of its own, with steps, solutions and a check in the lab.

1. **[Log report](/programming/python/49-project-log-report/):** read a large access log and print the busiest addresses and slowest pages.
2. **[Backup checker](/programming/python/50-project-backup-checker/):** a tested command-line tool that finds missing or old backups and returns the right exit code.
3. **[Cloud inventory](/programming/python/51-project-cloud-inventory/):** ask several APIs at the same time, handle limits and failures, write one report.
4. **[Small service](/programming/python/52-project-small-service/):** an API with a database, tests, metrics, a container image and a pipeline.
5. **[Job system](/programming/python/53-project-job-system/):** a queue with several workers. You may kill any part at any time, and no job is lost.
6. **[Configuration tool](/programming/python/54-project-configuration-tool/):** a small Ansible. It describes how servers should look, connects with SSH, and changes only what differs.
7. **[Monitoring system](/programming/python/55-project-monitoring-system/):** agents, storage for measurements, rules, and alarms that do not wake people without need.

## Interview preparation

- **[Interview questions](/programming/python/95-interview-questions/):** 112 questions from basic to advanced, with a short answer, the details, and what they may ask next.
- **[Interview tasks](/programming/python/96-interview-tasks/):** 13 programs to write or repair, with an automatic check and full solutions.
- **[Python cheat sheet](/programming/python/99-cheat-sheet/):** the most useful lines of all pages, for daily work.

## When you have finished

You can write, test and publish a tool without help, read unknown Python code,
find a slow or leaking part with a profiler, and explain why you chose threads,
processes or asyncio. You can also design a system of several parts, say what
happens when each of them fails, and prove it by switching them off.

## Primary sources

- [The Python tutorial](https://docs.python.org/3/tutorial/)
- [The language reference](https://docs.python.org/3/reference/)
- [The standard library](https://docs.python.org/3/library/)
