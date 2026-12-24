---
title: Go
description: The complete Go course, from the first program to concurrency, services, distributed systems, Kubernetes controllers and the runtime.
sidebar:
  label: Overview
  order: 0
---

Docker, Kubernetes, Terraform and Prometheus are written in Go. If you know the
language, you can read those tools when their documentation ends, and you can
write your own.

The language is small. You can learn its rules quickly. Writing correct programs
that do many things at once takes practice, and that is where this course spends
most of its time. It ends with systems that most people only use: a storage engine,
a message queue, and five machines that agree on one truth.

```story
Mira's small café, the Blue Cup, has four branches now and a web shop. Lena runs the daily business, and you are the friend who does the computers.
The web shop needs small programs that run all day and never sleep: one greets the guests, one watches the branches, one takes the orders.
Every page solves one problem of the shop. At the beginning, it is one line on a screen. At the end, a whole data centre may fail, and no order gets lost.
```

You need no programming experience, only the [shell](/linux/01-shell/). If Go is
your first language, take more time for the first stage.

## Your route

Open a stage and look at the questions. When you finish a page, press **Mark this page as done** at its end. Your ticks then appear here. They stay in your own browser and are sent to nobody.

```route
stage run | First programs | You need no programming experience. Store values, decide, repeat, and keep lists
page /programming/go/01-first-program/ | First program | Which program runs on four computers without installing anything?
page /programming/go/02-values-and-types/ | Values and types | A thousand times 0.10 is not 100. Where is the rest?
page /programming/go/03-decisions-and-loops/ | Decisions and loops | How do you wait for something without waiting forever?
page /programming/go/04-functions/ | Functions | Who cleans the table if the guest runs away?
page /programming/go/05-slices/ | Slices | You change one list, and another one changes too. When?
page /programming/go/06-maps/ | Maps | Why does nobody search in a cloakroom?
page /programming/go/07-strings/ | Strings, bytes and runes | Why does the cup say `ÃžÃ³rdÃ­s`?
stage gear | The language in depth | Your own types, and how they fit together
page /programming/go/08-pointers/ | Pointers | How do two people change the same order?
page /programming/go/09-structs-and-methods/ | Structs and methods | What if an order knew its own price?
page /programming/go/10-interfaces/ | Interfaces | How can one function print to a screen, a file and a network?
page /programming/go/11-errors/ | Errors | How does a message tell the whole story in one line?
page /programming/go/12-generics/ | Generics | One function for all types: a gift or a trap?
page /programming/go/13-packages-and-modules/ | Packages and modules | Whose code runs in your program?
page /programming/go/14-iterators/ | Iterators | How do you walk through something that has no end?
page /programming/go/15-project-disk-report/ | Project: disk report | Which directory eats the disk?
stage shield | Code that others can trust | Tests, measurements and the way to a bug
page /programming/go/16-testing/ | Testing | How do you change old code without fear?
page /programming/go/17-benchmarks-and-fuzzing/ | Benchmarks and fuzzing | Which input did nobody think of?
page /programming/go/18-code-tools/ | Tools for your code | Who reads your code before your colleagues do?
page /programming/go/19-debugging/ | Debugging and logs | What was the program thinking when it died?
stage bolt | Doing many things at once | The part for which Go is famous
page /programming/go/20-goroutines/ | Goroutines | Can one waiter serve ten thousand tables?
page /programming/go/21-channels/ | Channels | How do two goroutines talk without shouting?
page /programming/go/22-shared-memory/ | Shared memory | 1 + 1 = 1. How?
page /programming/go/23-context/ | Context | The guest has left. Who tells the kitchen?
page /programming/go/24-patterns/ | Patterns | How many workers are enough?
page /programming/go/25-concurrency-faults/ | Typical faults | Everybody waits for everybody. Who began?
page /programming/go/26-project-port-checker/ | Project: port checker | Are 1,000 doors open? You have three seconds
stage server | Tools and services | Programs that others use, all day long
page /programming/go/27-command-line-tools/ | Command-line tools | What makes a tool pleasant at 3 in the morning?
page /programming/go/28-files-and-json/ | Files, JSON and YAML | How do you read 50 GB with 64 KB?
page /programming/go/29-http-clients/ | HTTP clients | The other side is slow. What do you do?
page /programming/go/30-http-servers/ | HTTP servers | How does a shop close without throwing guests out?
page /programming/go/31-grpc/ | gRPC | Two programs, one contract. Who writes it?
page /programming/go/32-databases/ | Databases | Two guests, one last cake. Who gets it?
page /programming/go/33-metrics-and-traces/ | Metrics and traces | Is it slow, or does it only feel slow?
page /programming/go/34-project-exporter/ | Project: metrics exporter | What would the coffee machine say?
stage chip | How Go works inside | Lift the floor and look
page /programming/go/35-scheduler/ | The scheduler | 100,000 goroutines, 4 processors. Who decides?
page /programming/go/36-memory/ | Memory | Who decides if a value lives for long?
page /programming/go/37-garbage-collector/ | The garbage collector | Who takes the rubbish out while the shop is open?
page /programming/go/38-profiling/ | Profiling | Which one of 20,000 lines is the slow one?
page /programming/go/39-cgo-and-unsafe/ | cgo and unsafe | What is behind the door with the warning sign?
stage tower | Complex systems | Build the kind of software that you only know from outside
page /programming/go/40-network-protocols/ | Network protocols | How do you talk to a server without HTTP?
page /programming/go/41-storage-engine/ | A storage engine | The power fails in the middle of a write. What is left?
page /programming/go/42-message-queue/ | A message queue | Is it worse to lose an order, or to cook it twice?
page /programming/go/43-load-balancer/ | A load balancer | One of three servers is dying. Who notices first?
page /programming/go/44-consensus/ | Consensus | Five machines, one truth. Who has it?
page /programming/go/45-job-scheduler/ | A distributed scheduler | Who does the work of a dead worker?
stage cloud | Cloud native Go | The world for which Go was made
page /programming/go/46-releasing/ | Building and releasing | How small can a container be?
page /programming/go/47-kubernetes-client/ | The Kubernetes client | How do you listen to a whole cluster?
page /programming/go/48-controllers/ | Controllers | How do you teach Kubernetes a new word?
page /programming/go/49-terraform-providers/ | Terraform providers | Can Terraform order coffee?
page /programming/go/50-reading-large-projects/ | Reading large projects | Two million lines. Where do you begin?
stage star | Interview preparation | Show what you know | extra
page /programming/go/95-interview-questions/ | Interview questions | "What happens if you append to a slice?" What do you say?
page /programming/go/96-interview-tasks/ | Interview tasks | "Here is a program with a leak. Find it."
stage book | To look things up | When you know what you are looking for | extra
page /programming/go/99-cheat-sheet/ | Go cheat sheet | The most useful lines of all pages
```

## How to use these notes

The lessons build on each other. Read them in order, unless you know Go already.
Each one has explanations, a worked example, a lab, exercises, a broken program to
repair, and a quiz. Solutions are hidden until you open them.

**Type the examples, do not copy them.** Your fingers learn too, and the typing
mistakes teach you the error messages. The file name above each example is a path
inside the directory `~/code`. Go there, and run it with `go run NAME/main.go`.

Everything was run with Go 1.27.5 on Linux. The outputs on the pages are real.

## When you have finished

You can write a tool with tests from an empty file and without autocomplete, find a
goroutine leak with pprof, explain the scheduler, build a service that survives the
death of a machine, and follow a bug into the source code of Kubernetes.

## Primary sources

- [A Tour of Go](https://go.dev/tour/)
- [Effective Go](https://go.dev/doc/effective_go)
- [The language specification](https://go.dev/ref/spec)
- [The memory model](https://go.dev/ref/mem)
