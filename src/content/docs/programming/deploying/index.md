---
title: Deploying other languages
description: What you need to know to build, run and repair applications in Java, .NET, Node.js, React, Next.js, PHP, Ruby and other languages.
sidebar:
  label: Overview
  order: 0
---

You do not have to write an application to run it well. But you must know what it
needs: how it is built, what must be on the server, how it takes its settings, how
much memory it wants, how it stops, and what its error messages mean.

This course teaches exactly that, for the languages that you will meet in companies.
You will not learn to program in them. You will learn to take an unknown repository,
build it, put it into a good image, run it, and find out why it does not start.

```story
Mira's Blue Cup buys other cafés. Each of them brings its own software: a stock system in Java, a cash desk in .NET, an order page in React, a table booking in Ruby. The people who wrote it are gone.
"You do the computers," says Mira. "Make them all run."
```

## The way through the course

```mermaid
flowchart LR
  a[What every service needs] --> b[Java and .NET]
  a --> c[JavaScript and the web]
  a --> d[PHP, Ruby, C and others]
  b --> e[Pipelines, Kubernetes, repair]
  c --> e
  d --> e
```

Read the first part completely. After it, each language stands on its own, so you can
begin with the one that is on your desk today.

## Course contents

### What every service needs

| Lesson | What you learn |
| --- | --- |
| [From code to a running service](/programming/deploying/01-from-code-to-service/) | Build, artifact, runtime, settings. Read an unknown repository in five minutes |
| [Container images](/programming/deploying/02-container-images/) | Multi-stage builds, cache, base images, glibc and musl, secrets |
| [Memory, CPU and a clean stop](/programming/deploying/03-running-well/) | Limits, exit codes, signals, health checks, logs |

### Java and .NET

| Lesson | What you learn |
| --- | --- |
| [Java basics](/programming/deploying/04-java-basics/) | JDK and JRE, `.jar` files, the class path, Maven and Gradle |
| [Java applications](/programming/deploying/05-java-applications/) | Spring Boot, `.war` files and Tomcat, Quarkus, native images |
| [Java troubleshooting](/programming/deploying/06-java-troubleshooting/) | Heap, garbage collection, thread dumps, heap dumps |
| [.NET basics](/programming/deploying/07-dotnet-basics/) | The .NET family, old Framework and modern .NET, build and publish |
| [ASP.NET Core in production](/programming/deploying/08-dotnet-production/) | Kestrel, settings, reverse proxy, keys, diagnosis |

### JavaScript and the web

| Lesson | What you learn |
| --- | --- |
| [Node.js basics](/programming/deploying/09-nodejs-basics/) | The event loop, npm, pnpm and Yarn, TypeScript, install scripts |
| [Node.js in production](/programming/deploying/10-nodejs-production/) | Blocked event loop, memory, several processes, diagnosis |
| [React and other frontends](/programming/deploying/11-react/) | Vue, Angular and Svelte too: static files, caching, routing, settings |
| [Next.js and other full-stack frameworks](/programming/deploying/12-nextjs/) | Rendering, the standalone server, caches, several copies |

### PHP, Ruby, C and others

| Lesson | What you learn |
| --- | --- |
| [PHP](/programming/deploying/13-php/) | PHP-FPM and nginx, Composer, OPcache, Laravel, WordPress |
| [Ruby](/programming/deploying/14-ruby/) | Bundler, Puma, Rails, assets, background jobs |
| [C and C++](/programming/deploying/15-c-and-cpp/) | `make`, CMake, shared libraries, core dumps |
| [Field guide to more languages](/programming/deploying/16-more-languages/) | Kotlin, Scala, Elixir, Deno, Bun, Perl and others |

### Delivery and repair

| Lesson | What you learn |
| --- | --- |
| [Pipelines](/programming/deploying/17-pipelines/) | Caches, tests, scans, private registries, one build for all stages |
| [Kubernetes for applications](/programming/deploying/18-kubernetes/) | Requests, probes, updates without lost requests, database changes |
| [Repair an unknown service](/programming/deploying/19-unknown-service/) | A method for faults in programs that you have never seen |

### Reference and interview preparation

| Page | What you find |
| --- | --- |
| [Cheat sheet](/programming/deploying/99-cheat-sheet/) | All languages on one page: files, build, start, memory, errors |
| [Interview questions](/programming/deploying/95-interview-questions/) | 47 questions with a short answer, the details, and the next question |
| [Interview tasks](/programming/deploying/96-interview-tasks/) | Ten practical tasks with solutions, six of them with an automatic test |

## What you need

- The [shell](/linux/01-shell/), [processes](/linux/05-processes/) and [signals](/linux/06-signals/)
- Basic networking: ports, HTTP and what a reverse proxy is
- Docker on a Linux machine, with about 20 GB of free disk space

You do not need Java, .NET or any other language on your computer. Everything is built and run in containers.

## Related pages

- [Programming languages compared](/programming/01-languages/) is the short version, with one paragraph per language.
- [Python](/programming/python/), [Go](/programming/go/) and [Rust](/programming/rust/) have complete courses of their own, including how to deploy them.
