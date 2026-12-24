---
title: Your first Go program
description: What a program is, how to install Go, and how to write, run, build and repair your first programs.
sidebar:
  label: First program
  order: 1
---

*Tested with Go 1.27.5 on Linux (x86-64). The installation is for Ubuntu 26.04 LTS.*

```story
The Blue Cup has four branches now, and a web shop. Every branch has a computer: an old Linux box at the station, a Windows PC at the market, a tiny ARM machine at the harbour, and beans, the good old server.
You wrote a small script that greets the guests on a screen. On beans it works. At the station, the interpreter is too old. At the market, there is none. At the harbour, a package is missing. "Four computers, four different problems," says Lena.
"Is there a program that you can simply **copy**?" asks Mira. There is. This page builds it, even if you have never written a program.
```

```guess
? Docker, Kubernetes and Terraform are three famous tools. What do they have in common?
- They are written in Python
+ They are written in Go
- They need a special server
! All three are Go programs. Each one is mostly a single file that you copy to a machine and start. By the end of this page, you will have built such a file yourself, and you will know why it needs nothing else.
```

## The basics first

A **program** is a list of instructions for a computer. It is like a recipe. A recipe says: take a cup, add coffee, add milk. The cook follows the lines from top to bottom.

But there is a difficulty. The processor, the part of the computer that does the work, understands only numbers. Each number stands for a very small step, such as "add these two values". Nobody wants to write that. So we write in a language that people can read, and a translator turns it into numbers.

```scene
title From your text to a running program
y person 0,0.6 "You"
s file 33,0.6 "main.go" "text"
c gear 67,0.6 "Compiler" "translator"
p chip 100,0.6 "Program" "numbers"
step You write text in the language Go. A person can read it. The processor cannot. | y>s "write" blue | hi s
step The compiler reads your text and checks it. A mistake? Then it stops here and tells you the line. | s>c "read" orange | hi c
step If all is well, it writes a new file, full of numbers for the processor. | c>p "translate" green | hi p
step Now the computer can run it. The translator is not needed any more. | | hi p
```

Four words that you need today:

```cards
file | Source code | The text that you write. For Go, the file name ends in `.go`
gear | Compiler | The translator. It turns source code into a program. To **compile** or to **build** means to translate
chip | Binary | The finished program. A file with instructions for the processor
bell | Compile error | The translator does not understand a line. It says where, and makes no program
```

**Two ways to translate.** Some languages, such as Python and Bash, have an **interpreter**. It sits next to the program each time and translates while the program runs. Go has a **compiler**. It translates everything once, before the start.

| | Compiler (Go, Rust, C) | Interpreter (Python, Bash) |
| --- | --- | --- |
| Like | A translated book: the work is done once, then anybody can read it | An interpreter in a meeting, who must be there every time |
| You give to others | One finished program | Your text, and they need the interpreter too |
| Many mistakes show up | Before the program starts | When the program reaches the line |
| Speed | High | Lower |

:::tip[First visit?]
Do [Install Go](#install-go), [The first program](#the-first-program), [Every line explained](#every-line-explained) and [When the compiler complains](#when-the-compiler-complains). You can read the rest later.
:::

## Why this matters

A team has a check script on 300 servers. It needs a certain interpreter and two extra packages. One day, the operating system on 40 servers is updated, the interpreter changes, and the check stops working on exactly those 40. Nobody notices for a week, because a check that does not run also does not complain.

The same check as a Go program is one file. It needs no interpreter and no packages. This is the reason why so many infrastructure tools are written in Go.

## Objectives

After this page you can:

- explain what a compiler does, and how it differs from an interpreter
- install Go and check the installation
- write, run and build a program from an empty file, without help
- say what each line of the smallest program means
- read a compiler error and find the right line
- explain what a module and the file `go.mod` are for

## Prerequisites

- [The shell](/linux/01-shell/): change directory, make a directory, edit a file. You need no programming experience.

## Mental model

```mermaid
flowchart LR
  A[main.go<br/>your text] --> B{Compiler<br/>checks it}
  B -->|mistake| C[Error with<br/>file and line]
  C -->|you repair it| A
  B -->|all fine| D[Binary<br/>one file]
  D --> E[Runs on any machine<br/>of the same kind]
```

You will go around the left circle very often: write, error, repair. This is normal. Experienced people do it all day. An error message is not a bad mark. It is a free helper that has found something before your users did.

## In depth

:::note[How to use the examples on these pages]
Each example shows its file name on top, for example `hello/main.go`. This is a path inside `~/code`. Make the directory, type the file, go to `~/code`, and run it with `go run hello/main.go`. The box below it shows what you should see.
:::

### Install Go

Ubuntu has a package named `golang-go`. It works, but it is often older than the current version. So we take the version from the makers of Go.

1. Look which kind of processor you have:

   ```bash norun
   uname -m
   ```

   `x86_64` means that you need the file with `amd64` in its name. This is the name of the same processor family, for historical reasons. `aarch64` means `arm64`.

2. Download it. Look at [go.dev/dl](https://go.dev/dl/) for the newest number and use it in place of `1.27.5`:

   ```bash norun
   cd /tmp
   curl -LO https://go.dev/dl/go1.27.5.linux-amd64.tar.gz
   ```

   `-L` follows the link if the file has moved. `-O` keeps the name of the file.

3. Compare the file with the checksum on the download page. If the long number is the same, the file is complete and nobody has changed it:

   ```bash norun
   sha256sum go1.27.5.linux-amd64.tar.gz
   ```

4. Unpack it into `/usr/local`. If an old version is there, remove it first. Two versions in one directory do not work:

   ```bash norun
   sudo rm -rf /usr/local/go
   sudo tar -C /usr/local -xzf go1.27.5.linux-amd64.tar.gz
   ```

   `-C` says where to unpack, `-x` unpacks, `-z` is for the compression (`.gz`), and `-f` is followed by the name of the file.

5. Tell the shell where the command `go` is. The first line adds the setting for all future logins, the second one sets it for now:

   ```bash norun
   echo 'export PATH="$PATH:/usr/local/go/bin:$HOME/go/bin"' >> ~/.profile
   export PATH="$PATH:/usr/local/go/bin:$HOME/go/bin"
   ```

   The first directory holds the command `go`. The second one, `~/go/bin`, is for tools that you will install later.

6. Check it:

   ```bash
   go version
   ```

   ```text
   go version go1.27.5 linux/amd64
   ```

   You see the version, the operating system and the processor. `go: command not found` means that step 5 is missing in this terminal.

You also need an editor. `nano` is enough for this page. For longer work, Visual Studio Code with the Go extension is a good choice, because it shows mistakes while you type.

### The first program

Make a directory for the course and one for this program:

```bash
mkdir -p ~/code/hello
cd ~/code/hello
```

Open a new file, for example with `nano main.go`, and type these lines. Type them, don't copy them. Your fingers learn too.

```go title="hello/main.go"
package main

import "fmt"

func main() {
	fmt.Println("Welcome to the Blue Cup")
}
```

The line in the middle starts with one press of the **Tab** key. Save the file. Now run it:

```bash
go run main.go
```

```text
Welcome to the Blue Cup
```

That's it. You have written a program, and the computer did what you said.

What happened:

1. `go run` gave your file to the compiler.
2. The compiler translated it into a binary, in a temporary directory.
3. `go run` started this binary. Your sentence appeared.
4. The binary was thrown away.

### Every line explained

```boxes
title The four parts of the program
row
seg package main | "this is a program that can start" | blue
row
seg import "fmt" | "I need the tool box for text output" | purple
row
seg func main() { ... } | "start here" | green
row
seg fmt.Println(...) | "print this and end the line" | orange
```

**`package main`**. Go code is divided into **packages**. A package is a group of code that belongs together. The name `main` is special: it says "this is a program that can be started". Other names are for collections of code that other programs use.

**`import "fmt"`**. Go brings many ready packages with it. Together, they are called the **standard library**. One of them is `fmt`, short for "format". It can print text. `import` means: I want to use this one. Most people say "fumpt".

**`func main() {`**. `func` is short for function. A **function** is a named block of instructions. The name `main` is special again: when the program starts, Go looks for the function `main` and runs it. The curly bracket `{` opens the block, and `}` closes it. Everything between them belongs to `main`. The round brackets `()` have a purpose that you will learn in the lesson [Functions](/programming/go/04-functions/). For now, they are simply part of the line.

**`fmt.Println("Welcome to the Blue Cup")`**. Read it from the left:

| Part | Meaning |
| --- | --- |
| `fmt` | Look in the package `fmt` |
| `.` | and take from it |
| `Println` | the function with this name. It is short for "print line" |
| `( )` | Here is what you should work with |
| `"Welcome ..."` | a piece of text. The quotes show where it starts and ends. They are not printed |

To use a function in this way is called to **call** it. The value in the brackets is called an **argument**. You know the word from the shell: in `mkdir hello`, the argument is `hello`.

```guess
? The instructions are followed from top to bottom. What prints a program with `Println("B")` in the first line of `main` and `Println("A")` in the second one?
- A, then B
+ B, then A
- Both in one line
! The computer does not sort and does not think about what you mean. It does line one, then line two. This sounds simple, and it is the most important rule for finding mistakes: read what is there, not what you wanted to write.
```

### More lines, and notes for people

Change the file:

```go title="hello/main.go"
package main

import "fmt"

// This program greets the guests of the café.
func main() {
	fmt.Println("Welcome to the Blue Cup")
	fmt.Println("Cups today:", 3+4) // the calculation happens first
	fmt.Println()
	fmt.Print("No new line here. ")
	fmt.Print("Same line.\n")
}
```

```text
Welcome to the Blue Cup
Cups today: 7

No new line here. Same line.
```

New things:

- **`//` starts a comment.** The compiler ignores the rest of the line. A comment is for people. Say *why* something is there. What it does, the code already says.
- **`3+4` has no quotes**, so it is a calculation and not text. With quotes, `"3+4"` would be printed as it is.
- **The comma** gives two arguments to `Println`. It prints both, with a space between them.
- **`Println()` with nothing** prints an empty line.
- **`Print` without `ln`** does not end the line. In the text, `\n` means "new line here". The backslash `\` gives the next letter a special meaning. (Between two values, `Println` always puts a space. `Print` does it only if neither of the two is a text.)

### Build a program that you can give away

`go run` is good while you work. To keep the program, build it:

```bash
go build -o hello main.go
ls -l hello | awk '{print $1, $5}'
./hello
```

```text title="Example run"
-rwxr-xr-x 2350990
Welcome to the Blue Cup
Cups today: 7

No new line here. Same line.
```

- `go build` translates and keeps the result. `-o hello` is the name of the output file.
- The file has the right `x`, so you may start it. `./` means "in this directory", as you know from the shell.
- It has more than two million bytes for a few lines of text. That is a lot, and there is a reason for it.

```scene
title Why a small Go program is so large
p box 50,0 "hello" "one file"
a file 10,1.3 "Your code" "tiny"
b book 50,1.3 "Library code" "fmt and friends"
c gear 90,1.3 "Runtime" "helper of Go"
a>p "" blue
b>p "" green
c>p "" orange
```

The file contains **everything that the program needs**: your code, the parts of the library that you use, and the **runtime**. The runtime is a helper that travels inside each Go program. For example, it cleans up memory that is no longer needed. You will meet it properly in the lesson [The scheduler](/programming/go/35-scheduler/).

Prove it. `ldd` shows which other files a program needs from the system:

```bash fails
ldd hello
```

```text
	not a dynamic executable
```

It needs none. You can copy this one file to another Linux machine with the same kind of processor, and it runs, even if Go is not installed there. This is called a **static** binary.

**A different machine?** Two settings are enough. `GOOS` is the operating system, and `GOARCH` is the processor:

```bash
GOOS=windows GOARCH=amd64 go build -o hello.exe main.go
GOOS=linux GOARCH=arm64 go build -o hello-arm main.go
file hello hello.exe hello-arm | cut -d, -f1-2
```

```text title="Example run"
hello:     ELF 64-bit LSB executable, x86-64
hello.exe: PE32+ executable (console) x86-64, for MS Windows
hello-arm: ELF 64-bit LSB executable, ARM aarch64
```

You have just built a program for Windows and one for a small ARM computer, on your Linux machine. This is called **cross-compiling**. In many languages, it needs a day of preparation.

`file` names the format of each program: **ELF** is the one of Linux, **PE32+** the one of Windows. `LSB` is the order of the bytes in a number. You can ignore it.

### When the compiler complains

Now make mistakes on purpose. Do it now, while nothing is at stake. Then you will know the messages when it matters.

**Mistake 1: a forgotten quote.** Make a directory `~/code/oops` and in it a new file `main.go`. Then go to `~/code` and run it with `go run oops/main.go`:

```go title="oops/main.go" fails
package main

import "fmt"

func main() {
	fmt.Println("Welcome)
}
```

```text
# command-line-arguments
oops/main.go:6:23: newline in string
oops/main.go:6:23: syntax error: unexpected newline in argument list; possibly missing comma or )
```

The line with `#` names the package in which the mistake is. A single file has no real name for its package, so Go writes `command-line-arguments`. You can ignore it.

Read the message in this order:

```boxes
title How to read a compiler error
row
seg oops/main.go | which file | gray | 2
seg :6 | line 6 | blue | 1
seg :23 | position 23 in the line | green | 1
seg newline in string | what is wrong | red | 3
```

"String" is the word for a piece of text. "Newline in string" means: the line has ended, but the text has not. The compiler was still waiting for the closing quote. So look to the left of position 23: there is a quote at the beginning of the text, and none at the end.

The second message comes from the same mistake. The compiler was confused after the first one, and now it also misses the round bracket.

**Rule: always repair the first error first.** Then run it again. Often the others disappear.

Two things that surprise beginners. After ten errors, the compiler says `too many errors` and stops: there are more. (`go build -gcflags=-e .` shows all.) And sometimes, after a repair, **new** errors appear. You have not made it worse. The compiler first checks whether the sentences are built correctly. Only if all of them are, it checks whether the names and types make sense.

**Mistake 2: something that you don't use.**

```go title="oops/main.go" fails
package main

import (
	"fmt"
	"os"
)

func main() {
	fmt.Println("Welcome")
}
```

```text
# command-line-arguments
oops/main.go:5:2: "os" imported and not used
```

The program is correct, and still Go refuses it. An import that nobody uses is not a warning, it is an error. It feels strict on the first day. After a year, you will be glad that no Go program carries such rubbish.

By the way: with more than one import, you write them in round brackets, one in each line.

**Mistake 3: a wrong name.**

```go title="oops/main.go" fails
package main

import "fmt"

func main() {
	fmt.println("Welcome")
}
```

```text
# command-line-arguments
oops/main.go:6:6: undefined: fmt.println (but have Println)
```

Large and small letters are different in Go. `Println` exists. The compiler even guesses what you meant: "but have Println". In Go, a name in a package that starts with a **capital letter** may be used from outside. A small letter means "only for this package".

**Mistake 4: the bracket on its own line.**

```go title="oops/main.go" fails nofmt
package main

import "fmt"

func main()
{
	fmt.Println("Welcome")
}
```

```text
# command-line-arguments
oops/main.go:6:1: syntax error: unexpected semicolon or newline before {
```

In many languages this is fine. In Go, the `{` must stand at the end of the line. The reason: at the end of a line, Go adds an invisible semicolon `;`, which means "this instruction is complete". After `func main()`, that is too early.

| Message | What to look for |
| --- | --- |
| `newline in string` | A quote `"` is missing at the end |
| `imported and not used` | Remove the import, or use it |
| `non-declaration statement outside function body` | A command such as `fmt.Println(...)` stands outside of `main`. Out there, only `import`, `const`, `var`, `type` and `func` are allowed |
| `undefined: something` | A typing mistake in a name, or a missing import |
| `syntax error: unexpected ...` | A bracket or comma is missing, often in the line **before** |
| `expected 'package'` | The file is empty or does not start with `package` |

**A missing `}` is reported in the wrong place.** The compiler reads on and only wonders later:

- `unexpected EOF, expected }`: the file ended (EOF means *end of file*), and a block is still open.
- `unexpected name main, expected (`: the function **before** this one was never closed. So for the compiler, `func main` stands inside of it, and there a function has no name.

The line in the message is where it noticed. The mistake is further **up**. Go to the brace that has no partner: put the cursor on a `{`, and your editor marks the `}` that belongs to it.

### Let `gofmt` make it tidy

Go has one official way to format code. You don't have to learn it, because a tool does it:

```go title="messy/main.go" nofmt
package main
import "fmt"
func main() {
fmt.Println("one")
      fmt.Println( "two" )
}
```

```bash
cd ~/code/messy
gofmt -d main.go | tail -n +4
gofmt -w main.go
cat main.go
```

```text
@@ -1,6 +1,8 @@
 package main
+
 import "fmt"
+
 func main() {
-fmt.Println("one")
-      fmt.Println( "two" )
+	fmt.Println("one")
+	fmt.Println("two")
 }
package main

import "fmt"

func main() {
	fmt.Println("one")
	fmt.Println("two")
}
```

- `-d` ("diff") shows what would change: `-` for old lines, `+` for new ones. `tail -n +4` only cuts off the first three lines, which contain the file names.
- `-w` ("write") changes the file.

Nearly all Go code in the world is formatted like this. So foreign code looks familiar, and nobody discusses spaces in a review. Most editors run it each time you save.

### A module: your project gets a name

So far, each program was a single file. As soon as a project has several files, or uses code from other people, it needs a **module**. A module is a directory with a file `go.mod` in it. This file is the identity card of the project.

```bash
mkdir -p ~/code/greeter
cd ~/code/greeter
go mod init example.com/greeter
cat go.mod
```

```text
go: creating new go.mod: module example.com/greeter
module example.com/greeter

go 1.27.5
```

- `go mod init` makes the file. After it comes the name of the module.
- The name looks like a web address, because it later tells others where the code can be found, for example `github.com/yourname/greeter`. For practice, `example.com/...` is right. Nobody else can own that address.
- `go 1.27.5` is the oldest Go version that may build this module. The command wrote your own version. If others with an older Go should be able to build it, choose a lower one, for example with `go mod edit -go=1.26.0`.

Now you can use a dot in place of the file name. It means "the program in this directory", with all its files. Here are two of them. The shell writes everything between `<<'END'` and `END` into the file, as you know from the shell pages. You can also use your editor:

```bash
cat > main.go <<'END'
package main

import "fmt"

func main() {
	fmt.Println(greeting())
}
END
cat > text.go <<'END'
package main

func greeting() string {
	return "Welcome to the Blue Cup"
}
END
go run .
```

```text
Welcome to the Blue Cup
```

Two files, one program: both say `package main` and lie in the same directory, so they see each other's functions. (`string` and `return` are explained in the lesson about functions.)

If you had typed `go run main.go` here, you would see `undefined: greeting`, because you gave the compiler only one of the two files. This is a common trap. **In a module, use `go run .`**

### The commands of `go`

| Command | What it does |
| --- | --- |
| `go run .` | Build into a temporary place and start |
| `go build` | Build and keep the binary. Without `-o`, the file gets the last part of the package's address: module `example.com/hello` gives `hello`, and `go build ./cmd/agent` gives `agent`. An ending such as `/v2` is skipped |
| `go build -o NAME .` | The same, with your own name |
| `go vet .` | Look for code that is allowed, but probably wrong |
| `gofmt -w .` | Format all files here |
| `go fmt ./...` | The same for all packages of the module. It prints the names of the changed files |
| `go mod init NAME` | Make a new module |
| `go doc fmt.Println` | Show the documentation, without internet |
| `go env GOOS GOARCH` | Show settings |
| `go version` | Show the version |
| `go install PACKAGE@latest` | Build a tool of somebody else and put it into `~/go/bin` (or into the directory in the variable `GOBIN`). `go install .` does it with your own program |

`go doc` is worth a try right now:

```bash
go doc fmt.Println
```

```text
package fmt // import "fmt"

func Println(a ...any) (n int, err error)
    Println formats using the default formats for its operands and writes to
    standard output. Spaces are always added between operands and a newline
    is appended. It returns the number of bytes written and any write error
    encountered.
```

The first lines describe how the function is used, the text below says what it does. You don't understand every word yet, and that is fine. Look again after lesson 4.

`go vet` finds mistakes that the compiler accepts:

```bash fails
mkdir -p ~/code/vetme && cd ~/code/vetme
cat > main.go <<'END'
package main

import "fmt"

func main() {
	fmt.Println("Cups: %d", 7)
}
END
go run main.go
go vet main.go
```

```text
Cups: %d 7
main.go:6:2: fmt.Println call has possible Printf formatting directive %d
```

The program runs, but the output looks strange. `%d` is a placeholder for a number, and `Println` does not know placeholders. The function with placeholders is `Printf`, and it comes in the next lesson. `go vet` saw the mistake at once.

### What happens at the start and at the end

```scene
title The life of your program
s terminal 0,0.6 "Shell"
r gear 38,0.6 "Runtime" "of Go"
m run 76,0.6 "main"
x yes 100,0.6 "Exit" "code 0"
step You type `./hello`. The kernel loads the file and starts it. | s>r "start" blue | hi r
step First, the runtime gets everything ready. This takes about a millisecond. | | hi r
step Then it calls your function `main`. | r>m "call" green | hi m
step When `main` has done its last line, the program is over, with exit code 0. | m>x "" green | hi x
```

When `main` ends, the whole program ends. It does not matter if something else is still busy. This becomes important in the lesson about [goroutines](/programming/go/20-goroutines/).

As every program, yours has an **exit code**. The shell keeps it in `$?`. 0 means success. If something went wrong, end the program with another number:

```bash
mkdir -p ~/code/closed && cd ~/code/closed
cat > main.go <<'END'
package main

import (
	"fmt"
	"os"
)

func main() {
	fmt.Fprintln(os.Stderr, "The café is closed")
	os.Exit(1)
}
END
go build -o closed main.go
./closed
echo "exit code: $?"
./closed 2>/dev/null
echo "the text went to the error output, so it is gone here"
```

```text
The café is closed
exit code: 1
the text went to the error output, so it is gone here
```

- The package `os` is the connection to the operating system.
- `fmt.Fprintln` prints to a place that you choose. The `F` stands for "file". `os.Stderr` is the error output, number 2 in the shell. Messages about problems belong there, so that a pipe gets only the real result.
- `os.Exit(1)` ends the program at once with code 1.

Note that `go run` prints the exit code of your program, for example `exit status 3`, but itself always ends with code 1 if your program ended with any code other than 0. If you want to test exit codes, build the program first.

## Worked example: a sign for the door

Mira wants a sign on the screen at the door. It should have a frame, the name, and the number of free seats. There are 24 seats and 17 guests.

**Step 1: the smallest thing that works.** Never begin with the whole sign. Begin with one line, and run it:

```go title="sign/main.go"
package main

import "fmt"

func main() {
	fmt.Println("The Blue Cup")
}
```

```text
The Blue Cup
```

**Step 2: add one thing, run again.** Now the frame and the calculation:

```go title="sign/main.go"
package main

import (
	"fmt"
	"strings"
)

func main() {
	// 24 seats, 17 of them taken
	fmt.Println(strings.Repeat("=", 24))
	fmt.Println("  The Blue Cup")
	fmt.Println("  Free seats:", 24-17)
	fmt.Println(strings.Repeat("=", 24))
}
```

```text
========================
  The Blue Cup
  Free seats: 7
========================
```

`strings` is the package for work with text. `strings.Repeat("=", 24)` makes a text that repeats `=` 24 times. So `Println` gets the finished line. You could also type 24 signs by hand. But the number is easier to change.

**Why these small steps?** If you write 40 lines and then run them, you have 40 places for a mistake. If you write one line, you have one. Professionals work like this too.

## Demo lab: build, move, start

You will prove that a Go program needs nothing but itself. Time: 15 minutes.

1. Make a module and a program:

   ```bash
   mkdir -p ~/code/lab01 && cd ~/code/lab01
   go mod init example.com/lab01
   cat > main.go <<'END'
   package main

   import (
   	"fmt"
   	"runtime"
   )

   func main() {
   	fmt.Println("I was built for", runtime.GOOS, runtime.GOARCH)
   	fmt.Println("with", runtime.Version())
   }
   END
   go run .
   ```

   ```text title="Example run"
   go: creating new go.mod: module example.com/lab01
   I was built for linux amd64
   with go1.27.5
   ```

   The package `runtime` knows things about the running program itself.

2. Build it twice, once normally and once without the information for debuggers:

   ```bash
   go build -o big .
   go build -ldflags="-s -w" -o small .
   ls -l big small | awk '{print $5, $9}'
   ```

   ```text title="Example run"
   2342185 big
   1511584 small
   ```

   `-ldflags` passes options to the last step of the build, the **linker**, which puts all parts together. `-s` leaves out the table of names, `-w` the information for debuggers. The file is about a third smaller and does the same. Who speaks to you in an error message? `go: ...` is the `go` command (files and modules). `./main.go:5:2: ...` is the compiler. Something with `link:` or `function main is undeclared in the main package` is the linker: everything was compiled, but the start is missing.

3. Run it in an almost empty world. `env -i` starts a program without any environment, so without `PATH` too:

   ```bash
   mkdir -p /tmp/empty && cp small /tmp/empty/ && cd /tmp/empty
   env -i ./small
   ```

   ```text title="Example run"
   I was built for linux amd64
   with go1.27.5
   ```

4. Ask a binary where it comes from. This works for every Go program, also for `docker` or `kubectl`:

   ```bash
   go version -m ./small | head -4
   ```

   ```text title="Example run"
   ./small: go1.27.5
   	path	example.com/lab01
   	mod	example.com/lab01	(devel)	
   	build	-buildmode=exe
   ```

   `path` is the package, `mod` the module with its version. `(devel)` means: built from your own folder, not from a published version. `build` lines are the settings of the build; `exe` is a normal program. In a security incident, this answers the question "which version of the library is in this program?" in a second.

5. Clean up:

   ```bash
   rm -r /tmp/empty ~/code/lab01
   ```

## Exercises

**Recall**

1. What does a compiler do, in one sentence?
2. Which two names must be `main` in a program that can start?
3. What is the difference between `go run` and `go build`?

**Apply**

4. Write a program from an empty file that prints your name in one line and the result of 365 times 24 in the next. (Multiplication is `*`.) Do not look at this page.
5. Build it for a Raspberry Pi with a 64-bit system.
6. Write a program that prints `ok` to the normal output and `low on milk` to the error output, and ends with exit code 3. Check all three in the shell.

**Troubleshoot**

7. A colleague gets `undefined: greeting` with `go run main.go`, but the function exists in the file `text.go`. What do you say?
8. The compiler reports six errors. Where do you begin?
9. You build a program on your laptop and copy it to a server. There, you see `cannot execute binary file: Exec format error`. What is wrong?

**Design**

10. Your team wants a small check on 300 servers with different systems. Name two reasons for Go and one reason against it.
11. Should the binary be committed to Git? Why?
12. Which information should every one of your tools print to the error output, and which to the normal output?

<details>
<summary>Solutions</summary>

1. It translates source code into a program for the processor, and checks it while doing so.
2. The package (`package main`) and the function (`func main()`).
3. `go run` builds into a temporary place, starts the program and throws it away. `go build` keeps it.
4. For example:

    ```go
    package main

    import "fmt"

    func main() {
    	fmt.Println("Lena")
    	fmt.Println(365 * 24)
    }
    ```

    ```text
    Lena
    8760
    ```

5. `GOOS=linux GOARCH=arm64 go build -o hello .`
6. `fmt.Println("ok")`, then `fmt.Fprintln(os.Stderr, "low on milk")`, then `os.Exit(3)`. Import `fmt` and `os`. Check with `./prog 2>/dev/null`, `./prog >/dev/null` and `./prog; echo $?`. With `go run`, you would see 1 in place of 3.
7. `go run main.go` compiles only this one file. Use `go run .` in the module.
8. With the first one. The others may only be its results.
9. The binary was built for another processor or system. Check with `uname -m` on the server and `file` on the binary, then build again with the right `GOOS` and `GOARCH`.
10. For: one file without dependencies, and builds for all systems from one machine. Against: a change needs a new build and a new copy, whereas a script can be changed on the spot. Also possible: the team doesn't know Go yet.
11. No. It can be made from the source at any time, it is large, and Git cannot show its changes. Publish it as a release instead.
12. Error output: problems, warnings and progress. Normal output: only the result, so that others can use it in a pipe.

</details>

## Break-fix scenario

Time limit: 10 minutes. Get the course files once, if you don't have them:

```bash norun
git clone https://github.com/prasaisushant/learn.git ~/learn
```

Then run `bash ~/learn/labs/programming/go/01-first-program/break.sh`. It makes the directory `~/code/broken01`.

**What Lena reports:** "I wanted to change the greeting. Now nothing works. Each time I repair an error, the next one appears."

Repair the program so that `go run .` prints exactly:

```text
Welcome to the Blue Cup
Seats: 24
```

Do not start again from an empty file. Use the messages.

<details>
<summary>Solution</summary>

One error at a time, always the first one:

1. `newline in string`: the closing `"` is missing after `Blue Cup`.
2. `"os" imported and not used`: remove the line with `"os"`.
3. `undefined: fmt.Printline`: the function is called `Println`.
4. The program runs, but prints `Seats: 20+4`. Now there is no error message at all. The calculation stands in quotes, so it is text. Write `20+4` without quotes.

The fourth one is the most interesting. The compiler checks if the program makes sense as Go. It cannot know what you wanted. For that, you need to look at the result, and later, [tests](/programming/go/16-testing/).

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does the Go compiler produce?
+ A file with instructions for the processor
- A shorter version of your text
- A script for the shell
! This file is called a binary. The source code is not needed to run it.

? Which command translates and starts the program in the current directory, without keeping the binary? Type it.
= go run .
= go run main.go
! `go run .` takes all files of the package. `go run main.go` takes only that one.

? Which function does Go call when a program starts?
- `start`
+ `main`
- The first function in the file
! In the package `main`, the function `main`. Its position in the file does not matter.

? What does `fmt.Println("2+2")` print?
- 4
+ 2+2
- An error
! Quotes make it a text, so nothing is calculated.

? The message says `./main.go:12:5: undefined: count`. In which line is the problem? Type the number.
~ 12
~ line 12
! File, line, position in the line, message.

? Your file imports `os` and does not use it. What happens?
- Nothing
- A warning, and the program runs
+ The build fails
! Unused imports are errors in Go.

? Which file makes a directory a module? Type its name.
= go.mod
! `go mod init NAME` makes it.

? Why does a Go binary run on a machine without Go?
- The machine downloads Go
+ It contains the library code and the runtime
- Every Linux has Go
! That is why it is large, and why it is easy to install.

? You build on a PC (`amd64`) for a server with an ARM processor. Which setting do you need? Type the name of the variable.
= GOARCH
~ GOARCH=arm64
! `GOARCH=arm64 go build`. `GOOS` is for the operating system.

? What does `gofmt -w main.go` do?
- It finds wrong calculations
- It starts the program
+ It writes the file in the official format
! For suspicious code, use `go vet`.
```

## Common mistakes

- **`go run main.go` in a project with several files.** Use `go run .`
- **Repairing the last error first.** The list on the screen ends with it, but the first one is usually the cause.
- **Writing 50 lines before the first run.** Run after each small step.
- **Unpacking a new Go over the old one.** Remove `/usr/local/go` first. A mix of two versions gives strange errors.
- **Testing exit codes with `go run`.** It turns every code except 0 into 1.

## In production

- **Containers:** because the binary needs nothing, an image can be nearly empty. The lesson [Building and releasing](/programming/go/46-releasing/) builds one of a few megabytes.
- **Version in the binary:** `go version -m FILE` shows the version and all modules inside. Tools such as `govulncheck` read the same information.
- **A fixed version of Go:** the build server should use the same Go version as you. The line `go` in `go.mod` helps, because a Go command that is too old downloads a newer one by itself. This is the setting `GOTOOLCHAIN=auto`, the normal one. With `GOTOOLCHAIN=local`, which many build servers and Docker images use, it stops instead: `go.mod requires go >= 1.27.5 (running go 1.26.0; GOTOOLCHAIN=local)`. Then install a newer Go.

## Compared with other languages

If you know only Go, read this as a preview. You need nothing of it here.

| | Go | [Python](/programming/python/02-running-python/) | [Rust](/programming/rust/01-first-program/) |
| --- | --- | --- | --- |
| Start a file | `go run main.go` | `python3 main.py` | `cargo run` in a project |
| Project file | `go.mod` | `pyproject.toml` | `Cargo.toml` |
| What you deliver | One binary | Source text, and an interpreter | One binary |
| Unused import | Error | Nothing happens | Warning |
| Formatting tool | `gofmt`, included | `ruff` or `black`, extra | `rustfmt`, included |

## Oral questions

1. *What happens between `go run main.go` and the text on the screen?* Strong answer: check, translate, link with library and runtime, start, `main`, exit code. ([The first program](#the-first-program))
2. *Why is a "hello world" in Go two megabytes?* Strong answer: static, contains the runtime and library, needs nothing on the target. ([Build a program](#build-a-program-that-you-can-give-away))
3. *Compiler or interpreter: what does it mean for operations?* Strong answer: what must be installed, when errors appear, one file against many. ([The basics first](#the-basics-first))
4. *What is `go.mod` for?* Strong answer: name of the module, oldest Go version, later the dependencies. ([A module](#a-module-your-project-gets-a-name))
5. *How do you read a list of compiler errors?* Strong answer: first one first, file, line, position, look at the line before too. ([When the compiler complains](#when-the-compiler-complains))

## Cheat sheet

| Task | Command or code |
| --- | --- |
| New project | `mkdir x && cd x && go mod init example.com/x` |
| Smallest program | `package main`, then `func main() { }` |
| Print a line | `fmt.Println("text", 42)` |
| Print to the error output | `fmt.Fprintln(os.Stderr, "text")` |
| End with a code | `os.Exit(1)` |
| Run, build | `go run .`, `go build -o NAME .` |
| Other system | `GOOS=linux GOARCH=arm64 go build` |
| Format, check | `gofmt -w .`, `go vet .` |
| What is in a binary? | `go version -m FILE` |

## Primary sources

- [Download and install](https://go.dev/doc/install)
- [Tutorial: Get started with Go](https://go.dev/doc/tutorial/getting-started)
- [Documentation of `fmt`](https://pkg.go.dev/fmt)
- [The command `go`](https://pkg.go.dev/cmd/go)

```next
You can write, build and repair a program, and carry it to another machine in one file.
The sign at the door says "Free seats: 7". Then two guests come in, and it still says 7. Your program has no memory. It needs a place to keep a number that changes.
/programming/go/02-values-and-types/ | Values and types
```
