---
title: cgo and unsafe
description: The two doors with a warning sign. Calling C from Go, reaching past the type system, what both cost, and how to do without them.
sidebar:
  label: cgo and unsafe
  order: 39
---

*Tested with Go 1.27.5 and gcc on Linux (x86-64). Time: about 75 minutes with the exercises.*

```story
For the old card reader at the station, there is a library. In C, from 2009, without source code, only a file and a header. The manufacturer's support says: "We recommend not changing anything."
Go can talk to it. One line is enough: `import "C"`. It works at the first attempt. Your program sells tickets.
And then small strange things begin. The container is suddenly ten times as large. The build for the ARM computer at the market fails. Once a week, the program disappears without a stack trace. Without any message at all.
You have opened a door, and behind it, other rules apply.
```

```guess
? A Go program is built with `CGO_ENABLED=0`. What gets better?
- It gets faster
+ It runs in an empty container, and you can build it for any system
- Nothing
! Without C, there is no dependency on a C library in the system. One file, finished. That is one of the main reasons why Kubernetes, Terraform and Prometheus are written in Go. With the first `import "C"`, you give away a part of it.
```

## The basics first

You need a C compiler (`sudo apt install gcc`). The C code stands in a comment directly above `import "C"`:

```bash
mkdir -p ~/code/reader && cd ~/code/reader
go mod init example.com/reader
cat > main.go <<'END'
package main

/*
#include <stdlib.h>
#include <string.h>

// from 2009
static int read_card(const char *who, char *out, int size) {
	if (strlen(who) + 8 > (size_t)size) return -1;
	strcpy(out, "ticket:");
	strcat(out, who);
	return (int)strlen(out);
}
*/
import "C"

import (
	"errors"
	"fmt"
	"unsafe"
)

// ReadCard hides C completely. The caller sees only Go.
func ReadCard(who string) (string, error) {
	cwho := C.CString(who) // a copy, on the heap of C
	defer C.free(unsafe.Pointer(cwho))

	buf := make([]byte, 64)
	n := C.read_card(cwho, (*C.char)(unsafe.Pointer(&buf[0])), C.int(len(buf)))
	if n < 0 {
		return "", errors.New("reader: name too long")
	}
	return string(buf[:n]), nil
}

func main() {
	fmt.Println(ReadCard("lena"))
	fmt.Println(ReadCard("a very long name that does not fit into the buffer of the reader from 2009"))
}
END
go run .
```

```text
go: creating new go.mod: module example.com/reader
ticket:lena <nil>
 reader: name too long
```

You don't have to learn C for this, but the seven lines should not stay a riddle. A text in C is a pointer to its first byte (`char *`), and it ends where a byte 0 stands. Nobody knows the length, one must count. `strlen` counts, `strcpy` copies a text, `strcat` appends one. And `+ 8` are the 7 letters of `ticket:` plus the byte 0 at the end. Without this check, C would simply write on behind the end of the buffer.

How do you read `(*C.char)(unsafe.Pointer(&buf[0]))`? From the inside to the outside:

1. `&buf[0]` is the address of the first byte of our slice, a `*byte`.
2. `unsafe.Pointer(...)` forgets the type. Only the address is left.
3. `(*C.char)(...)` gives it a new type: the one that C wants.

- **There must be no empty line** between the comment and `import "C"`.
- **`C.read_card`, `C.int`, `C.char`**: everything from C has the prefix `C.`. A `C.int` is no `int`, you must convert. And look at the size: on Linux, a `C.int` has only **4** bytes, a Go `int` has 8. So `C.int(3_000_000_000)` cuts something off without a word, and you get a negative number. Check before, or use `C.long` or `C.size_t` (8 bytes) if the function takes one. A `C.char` is one byte.
- **`C.CString`** makes a copy with a zero byte at the end, **on the heap of C**. The [garbage collector](/programming/go/37-garbage-collector/) doesn't know it. Forget `C.free`, and it's a leak that no Go tool shows.
- **`C.GoString`** is the way back. It **copies** the text into the memory of Go. So your string stays right, even if C frees or overwrites its own one afterwards.
- **A library that lies elsewhere:** two lines in the comment say where. `#cgo CFLAGS: -I${SRCDIR}/lib` is for the header files, `#cgo LDFLAGS: -L${SRCDIR}/lib -lfoo` for the library `libfoo` itself. If the second one is missing, you read `undefined reference to 'read_card'`.
- **`unsafe.Pointer`** is the pass between the two worlds.

- **Errors of C:** `n, err := C.f(x)` also gives you `errno` as `err`. But C often leaves something in there although all went well. So first look at `n` (for most functions, -1 means failure), and only then at `err`.

```boxes
title Two worlds in one program
row Go
seg goroutines | stacks grow and move | blue | 4
seg heap | the GC cleans up | green | 4
seg types | checked | green | 3
row The door
seg cgo: change the stack, tell the scheduler, convert | about 40 ns | orange | 11
row C
seg threads | stack fixed | red | 4
seg malloc | you must call free | red | 4
seg types | trust me | red | 3
```

:::tip[First visit?]
Read [the price](#the-price-of-cgo) and [how to do without it](#before-you-open-the-door). It is quite enough to know when to leave the door shut. Most Go programmers never write `import "C"` in their lives.
:::

## Why this matters

You will meet both, even if you never use them: SQLite in the usual driver, graphics cards, encryption hardware, eBPF. You must be able to judge what a dependency costs you that brings cgo along. And `unsafe` is in the source of almost everything that is fast. Whoever wants to read [large projects](/programming/go/50-reading-large-projects/) must be able to read it.

## Objectives

After this page you can:

- call a C function and hide it behind a Go function
- name the costs of cgo: time, threads, building, debugging
- build programs without cgo and recognise whether some is in there
- read and judge the usual patterns with `unsafe`
- find the four classic mistakes with it

## Prerequisites

- [Memory](/programming/go/36-memory/), [The scheduler](/programming/go/35-scheduler/)
- A little C helps for reading, but isn't necessary

## Mental model

```mermaid
flowchart TD
  N["I need something that only exists in C"] --> A{"Is there a pure Go version?"}
  A -->|yes| P["take it, even if it's a bit slower"]
  A -->|no| B{"Can it be a process of its own?"}
  B -->|yes| S["os/exec, or a small service: a crash stays there"]
  B -->|no| C["cgo, in one small package, with one Go function around it"]
```

Go's safety consists of promises: types are right, indexes are checked, memory lives as long as somebody needs it. `unsafe` and cgo mean: **now you make the promise.** The compiler nods and believes you.

## In depth

### The price of cgo

**One: time per call.** A Go call costs 1 to 2 nanoseconds, often none at all. A call to C must change the stack and tell the scheduler:

```bash
cd ~/code/reader && mkdir -p price
cat > price/price.go <<'END'
package price

// static int add(int a, int b) { return a + b; }
import "C"

func addC(a, b int) int { return int(C.add(C.int(a), C.int(b))) }

//go:noinline
func addGo(a, b int) int { return a + b }
END
cat > price/price_test.go <<'END'
package price

import "testing"

func BenchmarkGo(b *testing.B) {
	for b.Loop() {
		addGo(1, 2)
	}
}

func BenchmarkC(b *testing.B) {
	for b.Loop() {
		addC(1, 2)
	}
}
END
go test -bench . ./price | grep Benchmark
```

```text title="Example run"
BenchmarkGo-4   	1000000000	         0.8020 ns/op
BenchmarkC-4    	32174773	        31.95 ns/op
```

Whoever hands over a whole picture doesn't notice this. Whoever calls it for each pixel does. So: **few large calls instead of many small ones.**

**Two: threads.** While C is running, the [thread](/programming/go/35-scheduler/#system-calls-a-cook-goes-to-the-cellar) is occupied. 1000 goroutines in C are 1000 threads. And no context can stop a C function.

**Three: building.** You need a C compiler, for each target its own. `GOOS=linux GOARCH=arm64 go build` was a line. Now it is a project. Go even switches cgo **off** by itself as soon as the target is another one. If you need C, you say so and name the right compiler: `CGO_ENABLED=1 GOARCH=arm64 CC=aarch64-linux-gnu-gcc go build .`, and the C libraries must be there for ARM too.

**Four: it's no longer one file.** See for yourself:

```bash
mkdir -p ~/code/static && cd ~/code/static
cat > main.go <<'END'
package main

import (
	"fmt"
	"net"
	"os/user"
)

func main() {
	_, err := net.LookupHost("localhost")
	u, err2 := user.Current()
	fmt.Println(err, u != nil, err2)
}
END
CGO_ENABLED=1 go build -o with main.go
CGO_ENABLED=0 go build -o without main.go
ldd with | sed 's/ (0x.*//'
echo "---"
ldd without 2>&1
```

```text
	linux-vdso.so.1
	libc.so.6 => /lib/x86_64-linux-gnu/libc.so.6
	/lib64/ld-linux-x86-64.so.2
---
	not a dynamic executable
```

A program without a single `import "C"`, and still it needs `libc.so.6`! `net` and `os/user` use C for looking up names, **if** a C compiler is there. In an Alpine or empty image, `with` ends with `no such file or directory`, although the file is there: the **loader** is missing. That's one of the most puzzling messages with containers. The cure for nearly all services: `CGO_ENABLED=0`.

**Five: crashes.** A mistake in C is no panic. `recover` doesn't help. The process is gone, or, worse, it goes on with destroyed data. The race detector, coverage and most profiles end at the border.

### The rules for pointers

C may keep neither Go pointers nor get values that contain other Go pointers. The reason: the garbage collector doesn't see that C still needs something, and stacks may move.

- **Hand over during the call: allowed**, if the memory itself contains no Go pointers. (`buf` above.)
- **Keep it after the call: forbidden**, except with `runtime.Pinner`, as long as it is pinned.
- **Back from C into Go code** (callbacks): `//export` in front of a Go function makes it visible for C. `cgo.NewHandle(v)` turns a Go value into a number that C may keep, and `h.Value()` turns it back. When C no longer needs it, `h.Delete()`, or the value is never freed.

A check runs along and stops with `argument of cgo function has Go pointer to unpinned Go pointer`. For more thorough checks: `GOEXPERIMENT=cgocheck2`.

### C calls back

The reader from 2009 can report messages: you give it a function, and it calls this one. Here is the whole way once, with C code of our own instead of the library:

```bash
mkdir -p ~/code/callback && cd ~/code/callback
go mod init example.com/callback 2> /dev/null
cat > reader.c <<'END'
#include "_cgo_export.h"

static void (*logger)(int, char *);              // the library remembers a function

static void set_logger(void (*f)(int, char *)) { logger = f; }

void use_go_logger(void) { set_logger(goLog); }  // hand over the Go function
void work(void) { logger(2, "card is dirty"); }  // later, the library calls it
END
cat > main.go <<'END'
package main

/*
void use_go_logger(void);
void work(void);
*/
import "C"
import "fmt"

//export goLog
func goLog(level C.int, text *C.char) {
	fmt.Println("from C:", int(level), C.GoString(text))
}

func main() {
	C.use_go_logger()
	C.work()
}
END
go run .
```

```text
from C: 2 card is dirty
```

- `//export goLog` makes the function visible for C. Cgo writes its declaration into the file `_cgo_export.h`, and `reader.c` reads it.
- You can't hand over a Go function to C directly. A small helper in C (`use_go_logger`) does it.
- In a Go file with `//export`, the comment above `import "C"` may contain only **declarations**, no functions with a body. Otherwise they exist twice, and the linker complains. That's why the C code has its own file.
- If the callback needs to know **whose** message this is, give the library a `cgo.Handle` as a number (see above).

### `unsafe`: eight functions and a type

`unsafe.Pointer` can be made from any pointer and turned into any pointer. This switches off the type check. You have already met the harmless ones: `Sizeof` and `Offsetof`. (`Alignof` says by which number the address of a value must be divisible.) The others:

```go title="views/main.go"
package main

import (
	"fmt"
	"unsafe"
)

func main() {
	// 1. See the same bits as another type. For this, there is math.Float64bits.
	f := 1.5
	fmt.Printf("%#x\n", *(*uint64)(unsafe.Pointer(&f)))

	// 2. Bytes as text, without a copy.
	b := []byte("latte")
	s := unsafe.String(&b[0], len(b))
	fmt.Println(s)
	b[0] = 'm' // and now?
	fmt.Println(s)

	// 3. What is a slice really? A header of three words.
	type header struct {
		data     unsafe.Pointer
		len, cap int
	}
	list := make([]int, 3, 10)
	h := (*header)(unsafe.Pointer(&list))
	fmt.Println(h.len, h.cap)
}
```

```text
0x3ff8000000000000
latte
matte
3 10
```

Look at the second one. **A string has changed.** In Go, that is impossible: the whole language relies on it. Maps, for example, calculate the place of a key from its content. If the key changes afterwards, the entry is there, but nobody finds it any more. No error, no panic.

The other direction, `unsafe.Slice(unsafe.StringData(s), len(s))`, is even worse if you write into it. A text from your source code lies in a part of the memory that is write-protected. `unexpected fault address`, and the program is gone. No `recover` catches that.

And there is hardly a reason to do it: the compiler avoids the copy by itself where it is safe: `m[string(b)]`, `string(b) == "x"`, `for range []byte(s)`.

### The four classics

1. **A `string` out of a buffer that is used again.** As above. It works in the test, and fails under load.
2. **`uintptr` stored.** `uintptr` is a number, no pointer. The GC doesn't see it. `p := uintptr(unsafe.Pointer(&x))`, then something else, then back: `x` may already be somewhere else. Calculate and convert back **in one single expression**, or take `unsafe.Add(ptr, n)`. And stay inside: unlike in C, not even the place right **behind** the end is allowed.
3. **Byte order and gaps.** Laying a struct over network bytes: it goes well on x86, until [padding](/programming/go/36-memory/#the-order-of-the-fields) or another byte order comes in. Use `encoding/binary`. (`binary.Size(v)` is the size without gaps, `unsafe.Sizeof(v)` the one with them.)
4. **Relying on the inside of the library.** Reading `map` or `sync.Mutex` with `unsafe`: the next version arranges it differently. `//go:linkname`, the pull at private functions of the runtime, has been restricted since 1.23 for this reason.

`go vet` finds a part (`possible misuse of unsafe.Pointer`). While testing, `go test -race` or `-gcflags=all=-d=checkptr` helps, which checks conversions while running.

### Read binary data, without `unsafe`

The honest way for number 3, from the header of a picture file:

```go title="png/main.go"
package main

import (
	"encoding/binary"
	"fmt"
)

func main() {
	head := []byte("\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x02\x80\x00\x00\x01\xe0")
	width := binary.BigEndian.Uint32(head[16:20])
	height := binary.BigEndian.Uint32(head[20:24])
	fmt.Println(width, height)
}
```

```text
640 480
```

```boxes
title The first 24 bytes of a PNG picture
row place
seg 0 to 7 | signature | gray | 6
seg 8 to 11 | length | gray | 4
seg 12 to 15 | "IHDR" | purple | 4
seg 16 to 19 | width | blue | 4
seg 20 to 23 | height | green | 4
```

The width is `00 00 02 80`. Read with the large part first, this is 2 × 256 + 128 = 640. That order is called **big endian**, and most formats and protocols use it. Your processor stores numbers the other way round, `80 02 00 00` (**little endian**). If you mix them up, you get 2,147,614,720. So `encoding/binary` wants you to say which one it is.

The compiler makes one load and one byte swap out of `binary.BigEndian.Uint32`, plus a check of the length. It's practically as fast as the dangerous version, and right on every computer.

### Before you open the door

| You need | Instead of cgo |
| --- | --- |
| SQLite | `modernc.org/sqlite`: translated from C to Go. You used it in [Databases](/programming/go/32-databases/) |
| a tool that exists | start it with `os/exec`. If it crashes, only it crashes |
| a library without source | a tiny program in C around it, which talks over stdin or a socket |
| plugins from strangers | WebAssembly, for example with `wazero`: walled in and written in pure Go |
| a function of the system | `golang.org/x/sys`: hundreds of finished calls without C |
| calling a `.so` without a C compiler | `purego`. The dangers stay, the build gets simple again |
| more speed | look at the [profile](/programming/go/38-profiling/) first. C is seldom the answer |

And if it must be: **one package, one Go function per C function, no C type to the outside, one test for each.** Then the next one can replace it.

**Two versions in one package.** A file with `import "C"` is left out by itself if cgo is switched off. Write a second file beside it with the first line `//go:build !cgo` and the same functions in pure Go. Then your package works everywhere, and is faster where C is available. Test both: `CGO_ENABLED=1 go test ./...` and `CGO_ENABLED=0 go test ./...`.

## Worked example: find the hidden C

A service should go into an empty image and doesn't start. **Step 1: is there C in it?** Ask the file:

```bash
cd ~/code/static
for f in with without; do
  echo "$f: $(go version -m $f | grep -o 'CGO_ENABLED=.')"
done
```

```text
with: CGO_ENABLED=1
without: CGO_ENABLED=0
```

**Step 2: which packages bring it?**

(`-deps` lists all dependencies as well. `-f` prints for each package what the template says, here only those that contain C files.)

```bash
cd ~/code/reader
CGO_ENABLED=1 go list -deps -f '{{if .CgoFiles}}{{.ImportPath}} {{.CgoFiles}}{{end}}' ./...
```

```text
runtime/cgo [cgo.go]
example.com/reader [main.go]
example.com/reader/price [price.go]
```

`runtime/cgo` is always there with it. `example.com/reader` is ours. In a real service, you will find the culprit here, often a database driver. **Step 3: what happens without?**

```bash
cd ~/code/reader
CGO_ENABLED=0 go build . 2>&1
```

```text
package example.com/reader: build constraints exclude all Go files in /home/mira/code/reader
```

This message means: all files of this package need C, and C is switched off. So the file simply doesn't exist. **Step 4: decide.** Another driver, or an image with the right C library (`debian:stable-slim` instead of `scratch`), or a fully static build with musl. (Static with the normal C library, `-extldflags "-static"`, is only half static: when looking up names and users, glibc still loads parts of itself from the disk. In an image without them, this fails or crashes. The build tags `netgo,osusergo` take the versions written in Go for these two.)

## Demo lab: break a map

Time: 15 minutes. You see how a program gets wrong without a word.

1. ```bash
   mkdir -p ~/code/brokenmap && cd ~/code/brokenmap
   cat > main.go <<'END'
   package main

   import (
   	"fmt"
   	"unsafe"
   )

   func main() {
   	stock := map[string]int{}
   	buf := make([]byte, 5)
   	for i, name := range []string{"latte", "mocha", "toast"} {
   		copy(buf, name)
   		key := unsafe.String(&buf[0], len(buf)) // "saves an allocation"
   		stock[key] = i + 1
   	}
   	fmt.Println("entries:", len(stock))
   	fmt.Println(`stock["toast"] =`, stock["toast"])
   	fmt.Println(`stock["latte"] =`, stock["latte"])
   	for k := range stock {
   		fmt.Print(k, " ")
   	}
   	fmt.Println()
   }
   END
   go run main.go
   go vet main.go && echo "vet: all fine"
   ```

   ```text title="Example run"
   entries: 3
   stock["toast"] = 3
   stock["latte"] = 0
   toast toast toast 
   vet: all fine
   ```

   (Run it often enough, and about every fiftieth time there are only 2 entries. It depends on the random start value that each map gets.)

2. Three entries, all called "toast", and "latte" is lost. No message, not even from `go vet`. Repair it with `string(buf)`.

3. Think about it: how long would you search for this in 20,000 lines? And what would the saved allocation have been worth? 20 nanoseconds.

## Exercises

**Recall**

1. Who frees the memory of `C.CString`?
2. What does `CGO_ENABLED=0` do?
3. Why must one never store a `uintptr` as a pointer?

**Apply**

4. Find out whether your last service contains cgo, and through which package.
5. Call `getpid()` from C, and compare with `os.Getpid()`.
6. Read from a WAV header with `encoding/binary` the sample rate (4 bytes, little endian, at position 24).

**Troubleshoot**

7. In the container: `exec /shop: no such file or directory`. The file is there, with the right permissions. What is missing?
8. `SIGSEGV: segmentation violation ... signal arrived during cgo execution`. `recover` doesn't catch it. Why?
9. The memory of the process grows, the Go heap profile stays at 20 MB. Where do you search?

**Design**

10. A library offers a faster version with cgo and a pure one. The faster one is 30 percent faster. Which do you take?
11. How do you protect a service against a C library that sometimes crashes?
12. When is `unsafe` justified?

<details>
<summary>Solutions</summary>

1. You, with `C.free`. The GC of Go does not know it.
2. No C code is compiled. Packages with C files are left out, `net` and `os/user` take their Go versions, and the program is one static file.
3. It is only a number. The GC doesn't count it as a reference and doesn't correct it when a stack moves.
4. `go version -m FILE` and `go list -deps -f '{{if .CgoFiles}}{{.ImportPath}}{{end}}' .`.
5. `// #include <unistd.h>` above `import "C"`, `int(C.getpid())`. The same number.
6. `binary.LittleEndian.Uint32(head[24:28])`, for example 44100.
7. The loader of the C library, `/lib64/ld-linux-x86-64.so.2` (or on Alpine: musl instead of glibc). Build with `CGO_ENABLED=0`.
8. It is not a Go panic but a real access violation in foreign code. Afterwards nothing is certain any more, so Go ends the process.
9. In the memory of C: `C.CString` without `free`, `malloc` in the library. Tools: `valgrind`, the address sanitizer (`go build -asan`), and counting the calls.
10. The pure one, unless the profile shows that these 30 percent decide. The simple build is worth more in most cases.
11. A process of its own that talks over a socket, and a supervisor that restarts it. The service itself lives on.
12. In few, small, well-tested places which a profile has shown, or at the border to the system. Never as a habit.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run `bash ~/learn/labs/programming/go/39-cgo-and-unsafe/break.sh`. It makes `~/code/broken39`. You don't need a C compiler. Run the tests as it says.

**What Tom reports:** "Somebody has made the word counter faster. Since then, it counts nonsense. And the prices from the card reader are gigantic."

All tests must be green, without `unsafe`.

<details>
<summary>Solution</summary>

1. `Count` makes strings without a copy out of the buffer of the scanner. The scanner reads 4096 bytes at a time, and the next portion lands in the same buffer. Then the keys in the map change. This is why the small test stays green. In the large one, `cocoa` is missing. And if you print the whole map, you see that the other counts are wrong too, with torn words as keys. That's typical of `unsafe`. `counts[string(s.Bytes())]++`: the compiler copies only for a new word.
2. `Price` lays an `*uint32` over the bytes. The reader sends in big endian, your computer reads little endian. `binary.BigEndian.Uint32(b)`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What must stand directly above `import "C"`?
- An empty line
+ The comment with the C code, without an empty line in between
- `package C`
! Otherwise the comment is only a comment.

? What do you call for each `C.CString`? Type the C function.
= free
= C.free
! With `defer`, directly after it.

? How much slower is a call to C than one within Go, roughly?
- The same
+ 10 to 40 times
- A million times
! Some dozens of nanoseconds. Many small calls hurt.

? With which setting do you build without C? Type it with its value.
= CGO_ENABLED=0
! Then the program is one static file.

? `exec /shop: no such file or directory`, but the file is there. What is most likely missing?
+ The loader of the C library
- The permission to execute
- The port
! The file was built with cgo, the image is empty.

? A C function crashes. Does `recover` help?
- Yes
+ No, the process ends
! There is no panic in C.

? What is `uintptr`?
- A safe pointer
+ A number that the GC does not follow
- A pointer to C
! Never store it and turn it back later.

? You change the bytes behind a string made with `unsafe.String`. What happens?
- A panic
+ The string changes, and maps with it as a key get broken
- Nothing, strings are protected
! Without any message.

? With what do you read a 4-byte number from network data? Type the package.
= encoding/binary
= binary
! Fast and right on every computer.

? A C library crashes once a week. What protects your service best?
- `recover` in every goroutine
+ A process of its own for the library
- More memory
! Then only this one dies, and is restarted.
```

## Common mistakes

- **`C.free` forgotten.** Or worse: `free` called twice.
- **C types in public functions.** Then every user needs cgo as well.
- **`unsafe` for speed without a benchmark.**
- **`CGO_ENABLED` not set in the pipeline.** On your laptop with gcc, something else comes out than in the build container without it. (And on Linux, `go test -race` needs cgo and a C compiler: `go: -race requires cgo`.)
- **Large `import "C"` packages.** Each change costs a slow compilation.

## In production

- **`CGO_ENABLED=0` as a default** in all builds of the company. Whoever needs C must say so.
- **Name resolution:** with cgo, the C library asks (`/etc/nsswitch.conf`, special setups), without it Go's own resolver (`/etc/resolv.conf`). If a name is found only in one of the two variants, compare with `GODEBUG=netdns=go+1` and `netdns=cgo+1`.
- **Security holes in C parts** are not found by `govulncheck`. Whoever links a C library must watch its advisories themselves.

## The same idea in other languages

- **Python:** lives on C underneath: NumPy, for example. `ctypes` and `cffi` are the doors, and "wheels" the answer to the build problem.
- **Rust:** has `unsafe` blocks and `extern "C"`, without the costs per call, because Rust has the same stack as C.
- **Java:** the Foreign Function & Memory API, before that JNI.

## Oral questions

1. *What does cgo cost?* Strong answer: time per call, thread, building, no static file, crashes, tools end at the border. ([The price](#the-price-of-cgo))
2. *Why do many build with `CGO_ENABLED=0`?* Strong answer: static, empty image, cross compilation, own resolver, reproducible. ([The price](#the-price-of-cgo))
3. *What is `unsafe.Pointer`, and what is it dangerous for?* Strong answer: turns off the type check, you promise, strings that change, `uintptr`, layout. ([`unsafe`](#unsafe-eight-functions-and-a-type))
4. *Which rules apply for pointers between Go and C?* Strong answer: only during the call, no nested Go pointers, pinning, handles, who frees. ([Rules](#the-rules-for-pointers))
5. *You need a C library. What do you do first?* Strong answer: pure Go version, own process, WebAssembly, only then cgo in a small package. ([Before you open](#before-you-open-the-door))

## Cheat sheet

| Task | How |
| --- | --- |
| C in Go | comment, then `import "C"`, call with `C.name(...)` |
| Text to C | `cs := C.CString(s); defer C.free(unsafe.Pointer(cs))` |
| Text from C | `C.GoString(cs)`, `C.GoStringN(p, n)`, `C.GoBytes(p, n)` |
| Without C | `CGO_ENABLED=0 go build` |
| Is there C in it? | `go version -m FILE`, `ldd FILE` |
| Who brings it? | `go list -deps -f '{{if .CgoFiles}}{{.ImportPath}}{{end}}' ./...` |
| Hold a pointer | `var p runtime.Pinner; p.Pin(x); defer p.Unpin()` |
| Numbers from bytes | `binary.BigEndian.Uint32(b)` |
| Check while testing | `go test -race`, `-gcflags=all=-d=checkptr` |

## Primary sources

- [Command cgo](https://pkg.go.dev/cmd/cgo), with the rules for pointers
- [Package `unsafe`](https://pkg.go.dev/unsafe): the six valid patterns
- [The Go blog: C? Go? Cgo!](https://go.dev/blog/cgo)
- [Go Proverbs](https://go-proverbs.github.io/): "Cgo is not Go." and "With the unsafe package there are no guarantees."

```next
The card reader from 2009 now lives in a small process of its own. Once a week it crashes, is restarted, and nobody except the log knows.
You have seen how Go is built inside. Enough looked under the floor. Up to now, you have used the big things: a database, a queue, a load balancer. Others have built them, and they seemed like magic. In the next stage, you build them yourself. We begin at the very bottom, with two programs, a wire, and the question of where one message ends and the next begins.
/programming/go/40-network-protocols/ | Network protocols
```
