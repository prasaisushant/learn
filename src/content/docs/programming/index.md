---
title: Programming and Git
description: Git, Bash, Python, Go, Rust and APIs for people who run systems, and what to know about every language you deploy.
sidebar:
  label: Overview
  order: 0
---

Infrastructure work involves code in two ways. You write some yourself: scripts,
small tools and automation. And you run code that other people wrote, in many
languages. The second part needs less writing, but you must know how each
language builds, starts, uses memory and fails.

## Topics

| Topic | What it covers | Common tools |
| --- | --- | --- |
| [Git](/programming/git/) | Commits, branches, merge and rebase, conflicts, undoing mistakes, hooks | Git, GitHub, GitLab |
| [Bash](/programming/bash/) | Quoting, exit codes, pipelines, functions, traps, safe scripts | Bash, ShellCheck |
| APIs | HTTP methods, status codes, authentication, paging, retries, webhooks | REST, gRPC, OpenAPI, `curl`, `jq` |
| Data formats | JSON, YAML, TOML, schemas and their traps | `jq`, `yq`, JSON Schema |
| Testing | Unit and integration tests, test doubles, tests in the pipeline | pytest, `go test`, Bats |
| [Data structures and algorithms](/programming/dsa/) | Lists, maps, trees, graphs, what makes a program slow, coding interviews | Python, a judge for your solutions |

## Languages to learn completely

Three languages have a full course, from the first program to expert topics:

| Course | Why learn it | Good to know before |
| --- | --- | --- |
| [Python](/programming/python/) | The quickest way from an idea to working automation | The shell |
| [Go](/programming/go/) | The language of Kubernetes, Docker and Terraform | The shell |
| [Rust](/programming/rust/) | Highest speed, with memory errors stopped by the compiler | Python or Go |

If you are new to programming, take them in this order. Python teaches the ideas
that all languages share. Go adds types, pointers and concurrency. Rust then adds
strict control over memory, which is much easier when the rest is familiar.

[Algorithms and coding problems](/programming/dsa/) is a course beside these three. It
needs only the first stage of Python, and teaches how to solve problems as they appear
on LeetCode and in interviews.

## The languages you will run

A DevOps engineer does not write every language, but meets nearly all of them.
[Programming languages compared](/programming/01-languages/) explains C, C++,
Rust, Go, Java, C#, Python, JavaScript, TypeScript, React, Next.js, PHP and Ruby
from the operations side: how they work, how they differ, and best practices for
building and running them.

[Deploying other languages](/programming/deploying/) then goes through Java, .NET,
Node.js, React, Next.js, PHP, Ruby and more, one by one: build, configure, run and
repair them, without becoming a developer in each.

## Which language for which job

| Job | Good choice | Why |
| --- | --- | --- |
| Join a few commands together | Bash | It is on nearly every server and made for starting programs |
| More than about 100 lines, JSON, or an API | Python | Real data types, clear errors, easy tests |
| A command-line tool or service for many machines | Go | One file to copy, no runtime to install |
| Highest speed or strict memory use | Rust | No garbage collector, and the compiler finds memory errors |
| A Kubernetes controller | Go | Kubernetes and its main libraries are written in Go |

## Habits that apply to every language

- **Keep everything in Git**, scripts too, and review changes before they run.
- **Fail loudly:** return a non-zero exit code and say what went wrong.
- **Make scripts safe to run twice.** The second run should change nothing.
- **Never put secrets in code.** Git keeps them in its history after you delete them.
- **Set a timeout on every network call**, and limit how often you retry.
- **Pin versions** of dependencies, so today's build is the same as tomorrow's.
