---
title: Code tools
description: Let machines read your code. gofmt, go vet, staticcheck, golangci-lint, go fix, govulncheck, build tags and a pipeline that runs all of them.
sidebar:
  label: Code tools
  order: 18
---

*Tested with Go 1.27.5 on Linux (x86-64), staticcheck 2026.2, golangci-lint 2.14. Time: about 75 minutes with the exercises.*

```story
Lena's first pull request: 400 lines. You take an hour, a pencil and two cups of coffee, and find three small things. You are proud of your eyes.
Then Tom calls: "Have you let the machine read it?" He types one word. Two seconds later, eleven findings stand on the screen. One of them: an old library with a hole, through which any stranger can stop the shop.
"Eyes are for ideas," says Tom. "Commas are for machines."
```

```guess
? This line compiles without a complaint: `Drink string` with the tag `json: "drink"`. What is wrong with it?
- Nothing
+ The space after the colon. The tag is ignored without a word
- `json` must be written in capital letters
! For the compiler, a tag is only some text. So the field is called `Drink` in the JSON, and the other side finds no `drink`. People search for such things for hours. `go vet` says it at once.
```

## The basics first

Your code goes through several readers. Each one looks for something else:

```cards
file | gofmt | The form: spaces, indents. There is only one style, and nobody argues any more
question | go vet | Clear mistakes: things that compile and are nearly surely wrong
eye | staticcheck | Finer eyes: useless code, old functions, strange conditions
shield | govulncheck | Known security holes in foreign code that you really use
```

Let's give them something to read. This program compiles, and it is full of traps:

```bash
mkdir -p ~/code/review && cd ~/code/review
go mod init example.com/review
cat > main.go <<'END'
package main

import (
	"encoding/json"
	"fmt"
	"os"
	"strings"
)

type order struct {
	Table int
	Drink string `json: "drink"`
}

func save(o order) error {
	f, err := os.Create("order.txt")
	if err != nil {
		return err
	}
	fmt.Fprintf(f, "table %d: %d\n", o.Table, o.Drink)
	f.Close()
	return nil
}

func isBig(o order) bool {
	if o.Table > 100 {
		return true
	}
	return false
}

func main() {
	o := order{4, "latte"}
	save(o)
	data, _ := json.Marshal(o)
	fmt.Println(string(data), isBig(o))
	name := "  Lena "
	strings.TrimSpace(name)
	fmt.Println(name)
}
END
gofmt -l .
go run .
cat order.txt
```

```text
go: creating new go.mod: module example.com/review
{"Table":4,"Drink":"latte"} false
  Lena 
table 4: %!d(string=latte)
```

It runs. But look at the results: `Drink` with a capital letter in the JSON, a strange `%!d(string=latte)` in the file, and Lena still has her spaces.

```bash
go vet .; echo "exit code $?"
```

```text title="Example run"
main.go:12:2: struct field tag `json: "drink"` not compatible with reflect.StructTag.Get: bad syntax for struct tag value
main.go:20:28: fmt.Fprintf format %d has arg o.Drink of wrong type string
exit code 1
```

Two hits, two real mistakes: the bad tag, and the `%d` for a text. `vet` is part of Go. You need to install nothing. It is quiet if it is not sure, so **take everything it says seriously**. That Lena keeps her spaces is seen only by the next reader.

`go test` runs a part of `vet` by itself before the tests: only the checks that are practically never wrong, such as `printf` and `stringintconv`. If one of them finds something, you see `[build failed]`, and no test runs. The copied lock (`copylocks`) and the forgotten `cancel` (`lostcancel`) are **not** among them. `go help test` has the list.

:::tip[First visit?]
Three habits are enough at the beginning: the editor formats when you save, `go vet ./...` before each commit, `staticcheck ./...` once a day. The rest comes when several people work on the same code.
:::

## Why this matters

A reader has perhaps an hour of good attention per day. If it goes into spaces and forgotten errors, nothing is left for the real question: *is this the right way at all?* Machines are not cleverer than people. But they are not tired at line 400.

And the earlier a mistake is found, the cheaper it is: in the editor, it costs ten seconds, in the review half an hour, in production a night.

## Objectives

After this page you can:

- format and check code with the tools that come with Go
- install `staticcheck` and `golangci-lint`, and understand their findings
- let `go fix` modernize old code
- check your program for known security holes
- silence a finding with a reason
- write a pipeline that runs all of this for each change

## Prerequisites

- [Packages and modules](/programming/go/13-packages-and-modules/)
- [Testing](/programming/go/16-testing/)

## Mental model

```mermaid
flowchart LR
  E["editor: gofmt, gopls"] --> C["before the commit: vet, tests"] --> P["pipeline: everything, for everybody"] --> R["people: ideas, names, design"] --> M["merge"]
```

What a machine can decide must be decided **before** a person looks at it.

## In depth

### `gofmt` and `goimports`

- `gofmt -l .` lists files that are not in form. `gofmt -d .` shows the difference. `gofmt -w .` repairs them.
- `gofmt -s` also makes some things simpler, for example `s[a:len(s)]` becomes `s[a:]`.
- `goimports` does the same and adds missing imports. Each editor with Go support does it when you save.

There are no settings. A famous sentence of the Go people: *"Gofmt's style is no one's favorite, yet gofmt is everyone's favorite."*

### `go vet` finds more than you think

Some of the most useful checks:

| Name | Finds |
| --- | --- |
| `printf` | `%d` for a text, too few arguments, a `String` method that calls itself |
| `stringintconv` | `string(65)` gives `A` and not `65` |
| `structtag` | broken tags |
| `copylocks` | a lock that is copied, so it protects nothing |
| `lostcancel` | a `cancel` that is never called, a leak |
| `httpresponse` | `resp.Body.Close()` before the check of the error |
| `unusedresult` | the thrown away result of some well-known functions, such as `fmt.Sprintf` |
| `loopclosure`, `waitgroup` | classic mistakes with goroutines |
| `stdversion` | functions that are newer than the Go version in `go.mod` |

`go tool vet help` lists all of them, `go tool vet help printf` explains one.

### `staticcheck`: finer eyes

```bash
go install honnef.co/go/tools/cmd/staticcheck@latest 2>/dev/null
staticcheck . || true
```

```text
main.go:20:17: Printf format %d has arg #2 of wrong type string (SA5009)
main.go:26:2: should use 'return o.Table > 100' instead of 'if o.Table > 100 { return true }; return false' (S1008)
main.go:38:2: TrimSpace doesn't have side effects and its return value is ignored (SA4017)
```

There are Lena's spaces: `TrimSpace` returns a new text, and nobody takes it. Each finding has a number in brackets. The letters say what kind it is:

- **SA**: probably wrong ("static analysis").
- **S1**: can be simpler. `if x { return true }; return false` is `return x`.
- **ST1**: style.
- **U1000**: never used.

`staticcheck -explain SA4017` explains one of them. If a command is not found after `go install`, `~/go/bin` is missing in your [`PATH`](/linux/01-shell/).

Who sees what? The same small program, read by three tools:

```boxes
title Which tool sees which mistake?
row go vet
seg wrong tag | json: "drink" | blue
seg wrong pattern | %d for a text | blue
row staticcheck
seg result unused | SA4017 | orange
seg too complicated | S1008 | orange
row errcheck
seg error ignored | Close, save | purple
```

### `golangci-lint`: many readers at once

In teams, you often meet `golangci-lint`. It is a frame that starts dozens of such tools together, with one configuration for all. Install it first (this builds it, which takes some minutes; the [project page](https://golangci-lint.run/docs/welcome/install/) also has finished programs):

```bash norun
go install github.com/golangci/golangci-lint/v2/cmd/golangci-lint@latest
golangci-lint version
```

Then write the configuration:

```bash
cat > .golangci.yml <<'END'
version: "2"
linters:
  default: standard
  enable:
    - bodyclose
    - errorlint
    - gosec
END
golangci-lint run ./... || true
```

```text
main.go:20:13: Error return value of `fmt.Fprintf` is not checked (errcheck)
	fmt.Fprintf(f, "table %d: %d\n", o.Table, o.Drink)
	           ^
main.go:21:9: Error return value of `f.Close` is not checked (errcheck)
	f.Close()
	       ^
main.go:34:6: Error return value is not checked (errcheck)
	save(o)
	    ^
main.go:12:2: structtag: struct field tag `json: "drink"` not compatible with reflect.StructTag.Get: bad syntax for struct tag value (govet)
	Drink string `json: "drink"`
	^
main.go:26:2: S1008: should use 'return o.Table > 100' instead of 'if o.Table > 100 { return true }; return false' (staticcheck)
	if o.Table > 100 {
	^
main.go:38:2: SA4017: TrimSpace doesn't have side effects and its return value is ignored (staticcheck)
	strings.TrimSpace(name)
	^
6 issues:
* errcheck: 3
* govet: 1
* staticcheck: 2
```

In the configuration, `version: "2"` is the format of this file. `default: standard` turns on the five checks that nobody should be without: `errcheck`, `govet`, `ineffassign`, `staticcheck` and `unused`. `enable` adds more.

- **`errcheck`**: an error that nobody looks at. This is the most important one that is missing in `vet`.
- **`errorlint`**: `==` with errors in place of `errors.Is`.
- **`bodyclose`**: HTTP answers that are never closed.
- **`gosec`**: security, for example open file permissions or weak random numbers.

Turn on **few** and take them seriously. A project with 60 checks and 900 open findings is worse than one with 5 and none. Nobody looks at it any more.

### A check of your own

Your team has a rule that no tool knows: "nobody calls `time.Sleep` in a handler". With `grep`, you would also find it in comments. But Go can read Go. The package `go/parser` turns a file into a tree, and `go/ast` walks through it:

```go title="nosleep/main.go"
package main

import (
	"fmt"
	"go/ast"
	"go/parser"
	"go/token"
)

const src = `package shop

import "time"

// Never call time.Sleep here!
func Order() {
	time.Sleep(time.Second)
}

func (s *Shop) Close() {}
`

func main() {
	fset := token.NewFileSet() // remembers lines and columns
	file, err := parser.ParseFile(fset, "shop.go", src, 0)
	if err != nil {
		fmt.Println(err)
		return
	}
	for _, d := range file.Decls {
		if fn, ok := d.(*ast.FuncDecl); ok {
			fmt.Println(fset.Position(fn.Pos()), fn.Name.Name, "method:", fn.Recv != nil)
		}
	}
	ast.Inspect(file, func(n ast.Node) bool { // called for each part of the tree
		call, ok := n.(*ast.CallExpr)
		if !ok {
			return true // go on, look deeper
		}
		if f, ok := call.Fun.(*ast.SelectorExpr); ok && f.Sel.Name == "Sleep" {
			if pkg, ok := f.X.(*ast.Ident); ok && pkg.Name == "time" {
				fmt.Println(fset.Position(call.Pos()), "don't sleep here")
			}
		}
		return true
	})
}
```

```text
shop.go:6:1 Order method: false
shop.go:10:1 Close method: true
shop.go:7:2 don't sleep here
```

- The tree consists of small types: `file.Name.Name` is the package, `file.Decls` are the things at the top level. `FuncDecl` is a function, `GenDecl` a `type`, `var`, `const` or `import` (a struct lies in there as `TypeSpec`, then `StructType`, and its `Fields.List`), `CallExpr` a call, `SelectorExpr` something with a dot (`time` and `Sleep`), `Ident` a single name. The comment was not found, only the real call. (To read a file from the disk, pass `nil` instead of `src`.)
- What it overlooks: `import t "time"` and then `t.Sleep`. It only sees names, not meanings. For meanings, there is the package `golang.org/x/tools/go/analysis`. All checks of `staticcheck` are built with it. The same rule again, this time with meanings:

```bash
mkdir -p ~/code/nosleep2 && cd ~/code/nosleep2
go mod init example.com/nosleep2 2> /dev/null
cat > main.go <<'END'
package main

import (
	"go/ast"
	"go/types"

	"golang.org/x/tools/go/analysis"
	"golang.org/x/tools/go/analysis/singlechecker"
)

var check = &analysis.Analyzer{
	Name: "nosleep",
	Doc:  "reports calls of time.Sleep",
	Run: func(pass *analysis.Pass) (any, error) {
		for _, file := range pass.Files {
			ast.Inspect(file, func(n ast.Node) bool {
				sel, ok := n.(*ast.SelectorExpr)
				if !ok {
					return true
				}
				// What is this name really?
				if f, ok := pass.TypesInfo.Uses[sel.Sel].(*types.Func); ok && f.FullName() == "time.Sleep" {
					pass.Reportf(sel.Pos(), "don't sleep here")
				}
				return true
			})
		}
		return nil, nil
	},
}

func main() { singlechecker.Main(check) }
END
go mod tidy 2> /dev/null && go build -o nosleep .
mkdir -p demo && cat > demo/demo.go <<'END'
package demo

import t "time"

func Order() { t.Sleep(t.Second) }
END
./nosleep ./demo 2>&1 | sed "s#$PWD/##"
```

```text
demo/demo.go:5:16: don't sleep here
```

It isn't deceived by the other name. With `go vet -vettool=$PWD/nosleep ./...`, it runs like a normal check of `vet`.

### When the machine is wrong

```bash
cat > note.go <<'END'
package main

import "os"

func cleanup(name string) {
	os.Remove(name) //nolint:errcheck,gosec // Best effort: the file may already be gone.
}

var _ = cleanup
END
golangci-lint run ./... | grep note.go || echo "nothing about note.go"
```

```text
nothing about note.go
```

(`var _ = cleanup` only counts as a use of the function. Otherwise another check would complain that nobody calls it.)

`//nolint:NAME // reason` silences one finding on one line. For `staticcheck` alone, it is `//lint:ignore SA1019 reason`. **Always with a reason.** In a year, somebody will ask, and it will be you.

Often it is nicer to say in the code what you mean: `_ = os.Remove(name)`.

### `go fix`: old code becomes modern

Go gets better, but old code stays old. `go fix` knows many rewritings:

```bash
mkdir -p ~/code/oldcode && cd ~/code/oldcode
go mod init example.com/oldcode
cat > main.go <<'END'
package main

import (
	"fmt"
	"sort"
	"strings"
)

func has(list []string, want string) bool {
	for _, v := range list {
		if v == want {
			return true
		}
	}
	return false
}

func main() {
	names := []string{"tea", "cake", "latte"}
	sort.Slice(names, func(i, j int) bool { return names[i] < names[j] })
	for i := 0; i < len(names); i++ {
		fmt.Println(i, names[i])
	}
	var x interface{} = has(names, "tea")
	fmt.Println(x)
	line := "port=80"
	if i := strings.Index(line, "="); i >= 0 {
		fmt.Println(line[:i], line[i+1:])
	}
}
END
go fix -diff ./...
```

```text
go: creating new go.mod: module example.com/oldcode
--- /home/mira/code/oldcode/main.go (old)
+++ /home/mira/code/oldcode/main.go (new)
@@ -2,29 +2,24 @@
 
 import (
 	"fmt"
-	"sort"
+	"slices"
 	"strings"
 )
 
 func has(list []string, want string) bool {
-	for _, v := range list {
-		if v == want {
-			return true
-		}
-	}
-	return false
+	return slices.Contains(list, want)
 }
 
 func main() {
 	names := []string{"tea", "cake", "latte"}
-	sort.Slice(names, func(i, j int) bool { return names[i] < names[j] })
-	for i := 0; i < len(names); i++ {
+	slices.Sort(names)
+	for i := range names {
 		fmt.Println(i, names[i])
 	}
-	var x interface{} = has(names, "tea")
+	var x any = has(names, "tea")
 	fmt.Println(x)
 	line := "port=80"
-	if i := strings.Index(line, "="); i >= 0 {
-		fmt.Println(line[:i], line[i+1:])
+	if before, after, ok := strings.Cut(line, "="); ok {
+		fmt.Println(before, after)
 	}
 }
```

`-diff` only shows the changes. Without it, they are made. The rewritings do not change what the program does, and only use what your version in `go.mod` allows. So after each update of Go: `go fix ./...`, look at the diff, run the tests, commit. **On its own**, not mixed with other changes.

### `govulncheck`: known holes

```bash norun
go install golang.org/x/vuln/cmd/govulncheck@latest
govulncheck ./...
```

This is the result for a program that uses `golang.org/x/text v0.3.5`:

```text norun
=== Symbol Results ===

Vulnerability #1: GO-2021-0113
    Out-of-bounds read in golang.org/x/text/language
  More info: https://pkg.go.dev/vuln/GO-2021-0113
  Module: golang.org/x/text
    Found in: golang.org/x/text@v0.3.5
    Fixed in: golang.org/x/text@v0.3.7
    Example traces found:
      #1: main.go:34:28: shop.main calls language.Parse

Your code is affected by 1 vulnerability from 1 module.
This scan also found 1 vulnerability in packages you import and 2
vulnerabilities in modules you require, but your code doesn't appear to call
these vulnerabilities.
```

- **`Found in`**, **`Fixed in`**: which version you have, and which one is good. The cure is nearly always `go get golang.org/x/text@v0.3.7` or newer.
- **`Example traces`**: the way from your code to the bad function.
- **The last lines** are the special thing: three more holes are in your modules, but your code never reaches them.

Other scanners only compare lists of versions, and shout at each hole. `govulncheck` follows the calls. So what it reports is really urgent. It also works on finished programs: `govulncheck -mode=binary ./shop`.

It gets its list of holes from `vuln.go.dev`. On a server without internet, copy this database there **regularly** (an old copy doesn't know the new holes) and name it: `govulncheck -db file:///srv/vulndb ./...`.

And "nothing found" is no proof. It doesn't see calls through `reflect`, it looks only at the system for which you build, and it knows nothing about the other things in your container image, such as OpenSSL. So also raise the versions with holes that your code "doesn't reach", just not at three in the morning.

Holes in the standard library count too. Then the cure is a newer Go version. That's why you should not stay behind with it.

### Generated code

Some files are written by programs: from [protocol files](/programming/go/31-grpc/), from SQL, from lists. The first line says so: `// Code generated by ... DO NOT EDIT.` The command that makes them stands in a comment:

```go norun
//go:generate stringer -type=State
```

`go generate ./...` runs all these comments. The results are committed. A good pipeline runs it again and checks with `git diff --exit-code` that nothing has changed. `go build` and `go get` **never** do. So the results must be committed, otherwise your library doesn't compile for others.

### Different files for different systems

`disk_linux.go` is only built for Linux, `disk_windows.go` only for Windows, `disk_linux_arm64.go` only for Linux on ARM, `conn_amd64.go` for Intel and AMD on each system. For everything else, there is a line at the very top of the file:

```go norun
//go:build linux && !arm64

package disk
```

With your own words, you turn things on and off: a test file with `//go:build integration` runs only with `go test -tags integration ./...`. Besides `!` for "not" there are `&&`, `||` and brackets. The other half needs the opposite line, `!pro` beside `pro`. Otherwise both files are built, and the same name exists twice. `go list -tags pro -f '{{.GoFiles}}' .` shows which files are chosen.

Three details. **No space** after `//`: `// go:build integration` is a normal comment, and the file is always built, without a warning. The line must stand **above** `package`. And there are words for the Go version: `//go:build go1.27` means "this version or newer", with `//go:build !go1.27` in the file for the older ones.

If a file has such a name **and** such a line, both must be true. So `disk_linux.go` with `//go:build darwin` is never built, anywhere.

Attention: files that are not built are not checked either. Run `GOOS=windows go vet ./...` if you promise Windows.

The same goes for changes on purpose. If you change the parameters of a function, let the compiler find all places: `go vet ./...` is better for this than `go build ./...`, because it also looks at the test files. Neither of them finds files for other systems, and code in other repositories.

And three kinds of places that no compiler finds at all: names in templates and settings, calls through `reflect`, and calls that still **fit** although they are wrong now. If `move(from, to string)` becomes `move(to, from string)`, everything compiles. So change the name of the function too in such a case, then each place must be looked at.

For a new **name**, take the language server that your editor uses anyway: "Rename Symbol" (F2 in VS Code), or on the command line `gopls rename -w main.go:12:6 NewName`, with line and column. It changes all uses by **meaning**: a variable with the same name in another function stays as it is, and so does the word in a text. "Search and replace" can't do that.

## Worked example: a pipeline for every change

**Step 1: what should block a change?** Form, clear mistakes, tests with race detection. Known holes get a run of their own every night: a new hole can appear although nobody changed the code. **Step 2: what is the order?** Fast things first, so that a mistake is reported after ten seconds.

**Step 3:** all of it goes into one script, so that everybody can run the same on their own computer. The race detector (`-race`) needs a C compiler: `sudo apt install gcc`. Without it, you read `-race requires cgo`.

```bash
cd ~/code/oldcode && go fix ./...
cat > check.sh <<'END'
#!/usr/bin/env bash
# Everything that must be fine before a merge.
set -euo pipefail

step() { printf '== %s\n' "$1"; }

step "format"
bad=$(gofmt -l .)
if [ -n "$bad" ]; then
  echo "not formatted: $bad"
  exit 1
fi

step "modules"
go mod tidy -diff

step "vet"
go vet ./...

step "staticcheck"
staticcheck ./...

step "tests"
go test -race ./...

echo "all good"
END
bash check.sh
```

```text
== format
== modules
== vet
== staticcheck
== tests
?   	example.com/oldcode	[no test files]
all good
```

**Step 4:** the pipeline only calls this script. For GitHub Actions:

```yaml
name: check
on:
  pull_request:
  push:
    branches: [main]
permissions:
  contents: read
concurrency:
  group: check-${{ github.ref }}
  cancel-in-progress: true
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-go@v7
        with:
          go-version-file: go.mod
      - run: go install honnef.co/go/tools/cmd/staticcheck@2026.2
      - run: bash check.sh
```

The file lies in `.github/workflows/`, and its name is free. Read it from top to bottom:

- **`permissions`**: this job may only read. **`concurrency`**: if you push again while the old check is still running, the old one is stopped. Nobody needs its answer any more.
- **`on`**: when does it run? For each pull request, and for what lands on `main`. **`runs-on`**: on which kind of computer?
- **`steps`**: one after the other. If one fails, the rest is skipped and the change turns red.
- **`uses`**: a ready step of somebody else, here "get the code" and "install Go". **`with`** are its settings.
- **`run`**: a command, as in your terminal.

`go-version-file: go.mod` takes the version from your project, so it stands in only one place. And `staticcheck` has a **fixed** version. With `@latest`, your build could turn red over night, although nobody changed anything.

**Or with a `Makefile`.** Many Go projects have one: a list of short names for long commands. `make` alone runs the first one:

```makefile norun
VERSION := $(shell git describe --tags --always --dirty)

.PHONY: check build
check:
	go vet ./...
	go test -race ./...

build:
	go build -ldflags "-X main.version=$(VERSION)" -o bin/ ./cmd/...
```

Three traps: the commands begin with a real **tab**. A command whose output you need is called `$(shell ...)`; `$(git ...)` is simply empty. And `.PHONY` says "these are no files". Without it, `make build` does nothing as soon as a directory called `build` exists.

## Demo lab: clean up the review

Time: 25 minutes.

1. Go back to `~/code/review`. Repair everything that the tools have found, one after the other. After each step, run `go vet ./... && staticcheck ./... && golangci-lint run ./...`.

2. For `save`, write the error handling with `errors.Join` from the [lesson on errors](/programming/go/11-errors/#close-can-fail-too).

3. Compare with this version:

   ```bash
   cd ~/code/review && rm -f note.go
   cat > main.go <<'END'
   package main

   import (
   	"encoding/json"
   	"errors"
   	"fmt"
   	"os"
   	"strings"
   )

   type order struct {
   	Table int    `json:"table"`
   	Drink string `json:"drink"`
   }

   func save(o order) (err error) {
   	f, err := os.Create("order.txt")
   	if err != nil {
   		return err
   	}
   	defer func() { err = errors.Join(err, f.Close()) }()
   	_, err = fmt.Fprintf(f, "table %d: %s\n", o.Table, o.Drink)
   	return err
   }

   func isBig(o order) bool { return o.Table > 100 }

   func run() error {
   	o := order{4, "latte"}
   	if err := save(o); err != nil {
   		return err
   	}
   	data, err := json.Marshal(o)
   	if err != nil {
   		return err
   	}
   	fmt.Println(string(data), isBig(o))
   	fmt.Println(strings.TrimSpace("  Lena "))
   	return nil
   }

   func main() {
   	if err := run(); err != nil {
   		fmt.Fprintln(os.Stderr, "review:", err)
   		os.Exit(1)
   	}
   }
   END
   go vet ./... && staticcheck ./... && golangci-lint run ./... && go run .
   ```

   ```text
   0 issues.
   {"table":4,"drink":"latte"} false
   Lena
   ```

4. Now set a trap yourself. Which of these does a tool find: a division by zero with a variable, a wrong tax rate, an endless loop, an unused parameter? Try it. **What the tools do not find is your real work.**

## Exercises

**Recall**

1. What does `go vet` find that the compiler does not?
2. What is special about `govulncheck` compared with a list of versions?
3. What does `//go:build integration` do?

**Apply**

4. Run `staticcheck ./...` and `go fix -diff ./...` over all your programs in `~/code/dr`. What do you find?
5. Write a script `check.sh` for the disk report, and break it on purpose in each step.
6. Give a file an ending, so that it is built only on macOS. How do you check from Linux that it compiles?

**Troubleshoot**

7. `staticcheck: command not found`, directly after `go install`. Why?
8. The pipeline is red, "module requires newer Go version". On your laptop, everything works. What is the reason?
9. `go vet` complains about a file that "a program has written". What do you do?

**Design**

10. An old project has 700 findings. How do you introduce the tools without stopping everybody's work?
11. A colleague wants all 100 checks of `golangci-lint` turned on. What do you say?
12. `govulncheck` reports a hole, but the fixed version of the library breaks your code. What now?

<details>
<summary>Solutions</summary>

1. Things that are allowed but nearly surely wrong: wrong format verbs, broken tags, copied locks, thrown away results.
2. It follows the calls from your code. It tells apart "your code uses the hole" and "the hole lies somewhere in a module".
3. The file is only built if you give `-tags integration`.
4. It depends on your code. Typical finds: loops that could be `for range n`, unused functions.
5. For example: destroy the indent, add an unused `require`, write `%d` for a text, let a test fail.
6. `disk_darwin.go`. Check: `GOOS=darwin go vet ./...`.
7. `~/go/bin` is not in the `PATH`: `export PATH="$PATH:$(go env GOPATH)/bin"`.
8. The pipeline installs an older Go than the one in `go.mod`. Use `go-version-file: go.mod`.
9. Not repair the file, because it will be written again. Repair the program or its input, or update the tool that writes it.
10. Check only new and changed code: `golangci-lint run --new-from-rev=origin/main`. Clean up the old part piece by piece, one kind of finding per change.
11. Begin with a few that find real mistakes. Each check must be worth the time of the people. Some of the 100 even contradict each other.
12. Look if there is a fixed version of the old line (`v1.4.9` in place of `v2`). If not: is the bad function really reached with data from strangers? Can you avoid the call? Write down what you decided and until when, and do the update as a planned task.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `bash ~/learn/labs/programming/go/18-code-tools/break.sh`. It makes `~/code/broken18`.

**What Lena reports:** "It compiles, it runs, and the numbers are wrong. I have read it three times and see nothing."

It should print `{"table":4,"total":800} <nil>`, then `harbour,station`. Use `go vet` and `staticcheck` before you read the code yourself.

<details>
<summary>Solution</summary>

1. `vet`, `structtag`: `json:total` has no quotes. Write `json:"total"`.
2. `vet`, `assign`: `sum = sum` does nothing. It should be `sum += p`.
3. `vet`, `unusedresult`: `slices.Sorted(...)` returns a new slice, and the result is thrown away. Write `branches = slices.Sorted(slices.Values(branches))`, or `slices.Sort(branches)`, which sorts in place.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which tool belongs to Go and finds a `%d` for a text? Type the command.
= go vet
! It is quiet if it is not sure.

? What can you configure in `gofmt`?
- The width of the indent
- The position of the brackets
+ Nothing about the style
! That's why all Go code looks the same.

? What does the finding `SA...` of staticcheck mean?
+ This is probably a mistake
- This can be written shorter
- This is only style
! S1 is "simpler", ST1 is "style".

? Which tool rewrites old code into newer forms? Type the command.
= go fix
! `-diff` only shows what it would do.

? What does `govulncheck` do that a list of versions cannot?
- It repairs the hole
+ It checks if your code really reaches the bad function
- It works without a network
! So you know what is urgent.

? You want to ignore one finding. What belongs to it?
- The date
+ A reason
- Nothing
! In a year, somebody will ask.

? Why does a pipeline use a fixed version of a tool?
+ Otherwise it could fail over night without any change
- Fixed versions are faster
- `@latest` is forbidden
! Update it on purpose, in its own change.

? How do you call a file that is built only for Linux?
- `linux/disk.go`
+ `disk_linux.go`
- `disk.go.linux`
! The ending of the name is a build rule.

? The first line says `Code generated ... DO NOT EDIT.` What do you do if something is wrong in it?
- Repair the file
+ Repair the input or the program that wrote it
- Delete the line
! Your change would be lost next time.

? What should people look at in a review?
- Spaces and forgotten errors
+ Is it the right way, are the names clear, what is missing
- Nothing, the tools are enough
! Machines find commas, people find ideas.
```

## Common mistakes

- **Running tools only in the pipeline.** Then each comma costs ten minutes of waiting.
- **Hundreds of old warnings.** The new and important one drowns.
- **`//nolint` without a name and a reason.** It silences everything on this line, forever.
- **`_ =` in front of every call**, only to make `errcheck` quiet.
- **Big changes by `go fix` together with new functions** in one commit.

## In production

- **`govulncheck` every night**, not only on changes. New holes are found in old code.
- **Renew Go twice a month** if there is a small release, for example 1.27.5 to 1.27.6. They contain almost only repairs.
- **Protected main branch:** nobody can merge if `check` is red, not even you at three in the morning.

## The same idea in other languages

- **[Python](/programming/python/20-style-and-checks/):** `ruff` formats and checks in one tool, `mypy` or `pyright` check the types, `pip-audit` looks for holes.
- **[Rust](/programming/rust/25-tools/):** `cargo fmt`, `cargo clippy`, `cargo audit`. The compiler itself does much of what `vet` does.
- **Shell:** `shellcheck`. If you write scripts, install it today.

## Oral questions

1. *Which checks would you put into a pipeline for Go, and in which order?* Strong answer: format, modules, vet, linter, tests with race, holes, fast first, fixed versions. ([Worked example](#worked-example-a-pipeline-for-every-change))
2. *What does `go vet` do, compared with a linter?* Strong answer: few sure mistakes, part of Go, linters go further into style and simplicity. ([Vet](#go-vet-finds-more-than-you-think))
3. *How do you deal with a reported security hole?* Strong answer: reached or not, fixed version, way of the call, nightly run. ([Known holes](#govulncheck-known-holes))
4. *How do you introduce a linter into an old project?* Strong answer: only new code first, few rules, one kind per change. ([golangci-lint](#golangci-lint-many-readers-at-once))
5. *Why does Go have only one code style?* Strong answer: no discussions, small diffs, every code looks familiar. ([gofmt](#gofmt-and-goimports))

## Cheat sheet

| Task | Command |
| --- | --- |
| Not formatted files | `gofmt -l .` |
| Format, with imports | `goimports -w .` |
| Clear mistakes | `go vet ./...` |
| Finer check | `staticcheck ./...` |
| Explain a finding | `staticcheck -explain SA4006` |
| Many tools at once | `golangci-lint run ./...` |
| Only new code | `golangci-lint run --new-from-rev=origin/main` |
| Modernize | `go fix -diff ./...`, `go fix ./...` |
| Security holes | `govulncheck ./...` |
| Is `go.mod` clean? | `go mod tidy -diff` |
| Run generators | `go generate ./...` |
| Check for another system | `GOOS=windows go vet ./...` |

## Primary sources

- [`go vet`](https://pkg.go.dev/cmd/vet)
- [Staticcheck: list of checks](https://staticcheck.dev/docs/checks/)
- [Govulncheck](https://go.dev/doc/security/vuln/)
- [The Go blog: using go fix to modernize Go code](https://go.dev/blog/gofix)

```next
Two seconds, eleven findings, and Lena learned more from them than from your pencil.
But one thing no tool can read: a program that is completely fine, according to all tests and all tools, and still says 26 guests where there are 25. It is running right now. How do you look into a running program?
/programming/go/19-debugging/ | Debugging
```
