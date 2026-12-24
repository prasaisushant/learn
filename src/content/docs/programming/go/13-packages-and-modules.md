---
title: Packages and modules
description: Split a program into packages, share code between programs, use foreign modules safely, and understand go.mod, go.sum, versions, workspaces and vendoring.
sidebar:
  label: Packages and modules
  order: 13
---

*Tested with Go 1.27.5 on Linux (x86-64). Time: about 2 hours with the exercises.*

```story
Lena's program has a file `cache.go`. It is yours, copied in March. In April you found a mistake and repaired it. In your copy.
"I also use something from the internet," she says. "A package for QR codes. I copied it from a forum." Who wrote it? "Somebody called `x_dev_99`."
You put down your cup. In this lesson, code gets an address, a version number and a seal.
```

```guess
? You write `go get example.org/qr`. How do you know that you get the same code today, next year and on the server?
- You don't, you must trust the internet
- Go stores a copy of the code in your project
+ Go writes down the version, and a fingerprint of the content
! The file `go.mod` says which version. The file `go.sum` holds a fingerprint of each one. If somebody changes even one comma in a published version, the build stops. This is one of the best protected package systems there is.
```

## The basics first

Three words, from small to big:

```boxes
title File, package, module
row file
seg price.go | some functions | gray
row package = one directory
seg price.go | | gray
seg discount.go | all files here belong together | green
row module = a tree of packages with one go.mod
seg go.mod | name and versions | orange
seg price/ | a package | green
seg stock/ | a package | green
seg main.go | the program | blue
```

- A **file** is only a piece of paper. Files in the same directory share all functions, types and variables. Only the **imports** are not shared: each file must name what it uses itself, or you get `undefined: strings`.
- A **package** is a directory. Whoever uses it sees only names with a **capital letter**.
- A **module** is a directory with a `go.mod`. It has a name and versions, and is what others can download.

Since the files share everything, a name may exist only **once** in the whole package. If `a.go` and `b.go` both have a function `parse`, the compiler says:

```text norun
./b.go:3:6: parse redeclared in this block
	./a.go:3:6: other declaration of parse
```

Other parameters don't help. Some languages allow two functions with the same name and choose by the arguments (*overloading*), Go doesn't. Give one of them another name (`parseDate`), make it a method, or move it into another package.

Let's take the shop apart. Make a module:

```bash
mkdir -p ~/code/bluecup/price && cd ~/code/bluecup
go mod init example.com/bluecup
```

A package `price`, in its own directory:

```go title="bluecup/price/price.go"
// Package price calculates and prints prices in cents.
package price

import "fmt"

// Cents is an amount of money.
type Cents int

// String returns the amount as 4.20.
func (c Cents) String() string { return fmt.Sprintf("%d.%02d", int(c)/100, int(c)%100) }

// WithTax adds the tax to c.
func WithTax(c Cents) Cents { return c + tax(c) }

func tax(c Cents) Cents { return c * 13 / 100 }
```

And the program that uses it:

```go title="bluecup/main.go"
package main

import (
	"fmt"

	"example.com/bluecup/price"
)

func main() {
	latte := price.Cents(420)
	fmt.Println(latte, price.WithTax(latte))
}
```

```bash
go run .
go build ./... && go vet ./...
```

```text
4.20 4.74
```

The import path is **name of the module + directory**: `example.com/bluecup` + `/price`. In the code, you then use the **name of the package**, from its line `package price`: `price.WithTax`. Usually, that is also the last part of the path. Two exceptions: `example.com/quote/v2` is still called `quote`, and a directory `go-queue` may contain the package `queue`.

**Read from the address where something comes from.** No dot in the first part (`net/http`): the standard library. A domain in the first part (`github.com/...`): a module that you must fetch with `go get`. `golang.org/x/...` belongs to the second kind: written by the Go team, but with versions of its own and not delivered with Go. So `package text/colour is not in std` means: no domain in the address, so Go looked only at home. Usually, it is a typing mistake.

And a **program** can't be imported: `import "example.com/bluecup/cmd/shop" is a program, not an importable package`. What two programs share goes into a normal package, for example `internal/version`.

`tax` begins with a small letter. From `main`, you can't reach it: `price.tax` is an error. So you may change it at any time.

`./...` means "this directory and everything below it". You will type it often. (With several packages, `go build ./...` only checks whether they compile, and stores no program. `go build -o bin/ ./cmd/...` puts all of them into `bin/`. The slash at the end matters. Without it, Go thinks of a file called `bin` and refuses.)

:::tip[First visit?]
Make the example, then read [Foreign code](#use-foreign-code) and [versions](#version-numbers-are-a-promise). Private modules, workspaces and vendoring you need when you work in a company.
:::

## Why this matters

In March 2016, one programmer deleted a small JavaScript package with 11 lines. Thousands of projects could no longer be built. In 2021, the logging library Log4j had a serious security hole, and companies searched for weeks: where do we use it, in which version?

Those who can answer "which foreign code runs in our service?" within a minute sleep better. In Go, the answer is one command.

## Objectives

After this page you can:

- split a program into packages, and choose what is public
- add, update and remove foreign modules
- read `go.mod` and `go.sum`, and explain how Go chooses versions
- find out why a module is there, and what is in a finished program
- work with private modules, workspaces and `vendor`
- find import cycles and solve them

## Prerequisites

- [Functions](/programming/go/04-functions/) and [structs](/programming/go/09-structs-and-methods/)
- [Your first program](/programming/go/01-first-program/): `go mod init`

## Mental model

```mermaid
flowchart LR
  P["your code: import rsc.io/quote"] --> M["go.mod: which version"]
  M --> X["proxy.golang.org: the code"]
  X --> S{"fingerprint = go.sum?"}
  S -->|yes| C["cache in ~/go/pkg/mod"] --> B["build"]
  S -->|no| STOP["error, nothing is built"]
```

Your code names only the address. `go.mod` holds the version. The code comes from a proxy, is compared with the fingerprint, and then lies in a cache for all your projects.

## In depth

### What belongs into a package?

- Name it after **what it offers**, not after what is inside: `price`, `stock`, `mail`. Not `utils`, `common` or `helpers`. Such names say nothing, and everything ends up in them.
- The name is read together with the content: `price.Cents` is good. `price.PriceCents` says it twice. For a constructor: `New` is enough if the package has one main type (`list.New`), otherwise `NewRequest`. If something is opened or connected, the verb is better: `os.Open`, `net.Dial`.
- Short, small letters, no underscores.
- Do not begin with ten packages. Begin with one, and cut when a part has its own subject.

### Closed to the outside: `internal`

A directory called `internal` has a special meaning. Only code from the directory above it (and everything below that) may import what is inside:

```bash
mkdir -p internal/secret ~/code/stranger
cat > internal/secret/secret.go <<'END'
// Package secret holds the recipe.
package secret

// Recipe is known only to Blue Cup.
const Recipe = "two shots, a pinch of salt"
END
cd ~/code/stranger
go mod init example.com/stranger
go mod edit -require=example.com/bluecup@v0.0.0 -replace=example.com/bluecup=../bluecup
cat > main.go <<'END'
package main

import "example.com/bluecup/internal/secret"

func main() { println(secret.Recipe) }
END
go build; echo "exit code $?"
```

```text
go: creating new go.mod: module example.com/stranger
package example.com/stranger
	main.go:3:8: use of internal package example.com/bluecup/internal/secret not allowed
exit code 1
```

`go mod edit` changes `go.mod` for you. `-require` writes "I need this module". It wants a version, and because `replace` makes the version meaningless, we take `v0.0.0`. `-replace` says "take it from this directory instead". Later, `-droprequire` and `-dropreplace` remove these lines again.

So you can cut your program into many packages without promising anything to the world. Large projects have most of their code in `internal`.

(`replace` says: "take this module from this directory, not from the internet". We come to it soon.)

### Use foreign code

`rsc.io/quote` is a tiny module, made for learning. It knows a few sayings:

```bash
mkdir -p ~/code/wise && cd ~/code/wise
go mod init example.com/wise
cat > main.go <<'END'
package main

import (
	"fmt"

	"rsc.io/quote"
)

func main() {
	fmt.Println(quote.Go())
}
END
go build
```

```text
go: creating new go.mod: module example.com/wise
main.go:6:2: no required module provides package rsc.io/quote; to add it:
	go get rsc.io/quote
```

Go says what is missing, and what to do:

```bash
go get rsc.io/quote@v1.5.1
go run .
cat go.mod
```

```text
go: added golang.org/x/text v0.0.0-20170915032832-14c0d48ead0c
go: added rsc.io/quote v1.5.1
go: added rsc.io/sampler v1.3.0
Don't communicate by sharing memory, share memory by communicating.
module example.com/wise

go 1.27.5

require (
	golang.org/x/text v0.0.0-20170915032832-14c0d48ead0c // indirect
	rsc.io/quote v1.5.1 // indirect
	rsc.io/sampler v1.3.0 // indirect
)
```

Line by line:

- **`module example.com/wise`**: the name of your module.
- **`go 1.27.5`**: the oldest Go version with which this can be built. An older Go downloads a newer one by itself, if that is allowed (`GOTOOLCHAIN=auto`, the normal setting). With `GOTOOLCHAIN=local`, it stops and says which version it needs. The line is catching: if you use a library with a newer `go` line, `go get` raises yours too. So whoever writes a library shouldn't set it higher than necessary. Sometimes there's a second line, **`toolchain go1.27.5`**: "when working in **this** module, take at least this version". It doesn't count for those who import you.
- **`require`**: which modules, in which version.
- **`// indirect`**: you don't import it yourself. Somebody whom you use needs it. (`quote` still says it here, because `go get` does not look at your code. `go mod tidy` cleans this up.) The list is long on purpose: with everything in one place, Go needn't fetch the `go.mod` files of all far relatives, and builds start faster.
- **`v0.0.0-20170915...`**: a version without a real number. It consists of the time of the commit (in UTC) and the first 12 signs of its hash. This is called a **pseudo-version**. If there is a tag before it, it looks like `v1.4.1-0.20260704101500-1a2b3c4d5e6f`: after `v1.4.0`, before `v1.4.1`, at this time, with this commit. You get one with `go get MODULE@main` or `MODULE@COMMIT`.

You wanted one module and got three. That's normal. Therefore, look before you take something.

```bash
go mod tidy
grep quote go.mod
```

```text
require rsc.io/quote v1.5.1
```

**`go mod tidy`** makes `go.mod` fit the code: it adds what is missing and removes what nobody uses. Run it before each commit.

### Version numbers are a promise

```boxes
title v1.5.2
row
seg v1 | major: something old may break | red
seg 5 | minor: something new was added | green
seg 2 | patch: something was repaired | blue
```

- `v1.5.1` to `v1.5.2`: only repairs. Take it.
- `v1.5` to `v1.6`: new functions, the old ones still work.
- `v1` to `v2`: old code may break. In Go, version 2 therefore has **a new address**: `rsc.io/quote/v2`. For Go, it is another module. So one program can contain `v1` and `v2` at the same time. But they are really **two** packages: variables exist twice, both `init` run, and an `ErrNotFound` of `v1` isn't the one of `v2`. If half of your metrics are missing, look whether they were registered with the other version.
- `v27.0.3+incompatible`: the authors have a tag with version 2 or higher, but no `go.mod`. So there's no `/v27` in the address, and Go lets you jump from v27 to v28 as if nothing could break. Read their list of changes first. If they add a `go.mod` one day, the address changes, and so do your imports.
- `v0.x`: "we are still trying". Everything may change.

```bash
go list -m -versions rsc.io/quote
go get rsc.io/quote@latest
go list -m all
```

```text
rsc.io/quote v0.9.9-pre1 v1.0.0 v1.1.0 v1.2.0 v1.2.1 v1.3.0 v1.4.0 v1.5.0 v1.5.1 v1.5.2 v1.5.3-pre1
go: upgraded rsc.io/quote v1.5.1 => v1.5.2
example.com/wise
golang.org/x/text v0.0.0-20170915032832-14c0d48ead0c
rsc.io/quote v1.5.2
rsc.io/sampler v1.3.0
```

`go list` shows information. `-m` means "about modules, not packages", also in other commands. `-versions` lists everything that was published, and `all` means every module in the build. `-pre1` marks a trial version: `@latest` skips it.

| Command | Effect |
| --- | --- |
| `go get x@latest` | the newest finished version |
| `go get x@v1.5.1` | exactly this one, older ones too |
| `go get x@none` | remove it |
| `go get -u ./...` | everything that we use, to the newest minor version |
| `go get -u=patch ./...` | only repairs |
| `go list -m -u all` | only look: what would be newer? |

**Going down can pull others with it.** If the module `web` v1.2.0 needs `kit` v1.5, and you write `go get kit@v1.4.0`, then `web` must go back too: `go: downgraded example.com/web v1.2.0 => v1.1.0`. So read the output and look at `git diff go.mod`. A repair may be gone that you wanted to keep.

### Which version wins?

```guess
? Your program needs `text` in version 1.2. A module that you use needs `text` 1.4. The newest one is 1.9. Which one does Go take?
- 1.2, because you are the boss
+ 1.4
- 1.9, the newest one
! Go takes the smallest version that is enough for everybody. That is the highest one of all those that are **asked for**. Nobody asked for 1.9, so it is not taken. The result does not change until somebody changes a `go.mod`.
```

```scene
title Minimal version selection
u person 5,1.2 "your go.mod" "text 1.2"
q box 5,0 "module A" "text 1.4"
g gear 50,0.6 "go build" "who asks for what?"
r yes 100,0.6 "text 1.4" "enough for all"
step You ask for 1.2, module A asks for 1.4. | u>g "at least 1.2" blue; q>g "at least 1.4" orange | hi g
step Go takes the highest one that was asked for. Version 1.9 exists, but nobody has tested with it. | g>r "1.4" green | hi r
```

This is called **minimal version selection**. In other languages, a new version can slip into the build over night. In Go, a build changes only if somebody changed a file.

To see who asks for what (the `grep` hides lines such as `go@1.27.5`, because the needed Go version is listed like a module):

```bash
go mod graph | grep -v 'go@'
go mod why -m golang.org/x/text
```

```text
example.com/wise golang.org/x/text@v0.0.0-20170915032832-14c0d48ead0c
example.com/wise rsc.io/quote@v1.5.2
example.com/wise rsc.io/sampler@v1.3.0
rsc.io/quote@v1.5.2 rsc.io/sampler@v1.3.0
rsc.io/sampler@v1.3.0 golang.org/x/text@v0.0.0-20170915032832-14c0d48ead0c
# golang.org/x/text
example.com/wise
rsc.io/quote
rsc.io/sampler
golang.org/x/text/language
```

`go mod graph` prints one line for each "X needs Y". `go mod why` shows the way from your code to a module. Each line imports the next one.

### `go.sum`: the seal

```bash
head -2 go.sum
go mod verify
```

```text
golang.org/x/text v0.0.0-20170915032832-14c0d48ead0c h1:qgOY6WgZOaTkIIMiVjBQcw93ERBE4m30iBm00nkL0i8=
golang.org/x/text v0.0.0-20170915032832-14c0d48ead0c/go.mod h1:NqM8EUOU14njkJ3fqMW+pc6Ldnwhi/IjpwHt7yyuwOQ=
all modules verified
```

Each line has: module, version, and a fingerprint (`h1:` and a SHA-256 value). One line is for the whole code, the other one (`/go.mod`) only for its `go.mod`.

You will find many modules with **only** the `/go.mod` line. To choose the versions, Go reads the `go.mod` of everybody who is mentioned anywhere, but it fetches the code only of those that it really needs. So twenty new lines after one new library are normal. A **changed** fingerprint in an old line is not.

When Go downloads something, it calculates the fingerprint and compares. For a module that is new to you, it asks a public book at `sum.golang.org`. Everybody in the world sees the same book. So nobody can give only **you** a changed version.

**Both files belong into Git.** `go.sum` is not a lock file (`go.mod` already fixes the versions), but the protection against changed code.

### Where does the code come from?

```bash
go env GOPROXY GOSUMDB GOMODCACHE
ls $(go env GOMODCACHE)/rsc.io
```

```text
https://proxy.golang.org,direct
sum.golang.org
/home/mira/go/pkg/mod
quote@v1.5.1
quote@v1.5.2
sampler@v1.3.0
```

- **`GOPROXY`**: first ask the proxy of Google, and if it does not know the module, go directly to the place itself. The proxy keeps copies. So a version that was once public does not disappear when somebody deletes the repository. (After a comma, the next one is asked only if the first says "not found". After a `|`, at every error. A company often puts its own proxy there and leaves out `direct`, so nothing gets past it.)
- **`GOMODCACHE`**: here lies the downloaded code, one directory per version, write-protected. `go clean -modcache` empties it.

### Private modules in a company

Your company has a module at `git.example.com/tools/log`. The public proxy cannot see it. And it should not even hear the name. So tell Go:

```bash
go env -w GOPRIVATE='git.example.com/*'
go env GOPRIVATE GONOPROXY GONOSUMDB
go env -u GOPRIVATE
```

```text
git.example.com/*
git.example.com/*
git.example.com/*
```

Why three equal lines? `GONOPROXY` means "don't ask the proxy", `GONOSUMDB` means "don't ask the public book of checksums". Both take over the value of `GOPRIVATE`. `go env -w` writes a setting for good, `-u` removes it. (We only clean up after the example. In your company, leave it.)

For addresses that fit this pattern, Go asks neither the proxy nor the public book. It goes directly to your Git server. For this, Git needs access, for example with SSH:

```bash norun
git config --global url."git@git.example.com:".insteadOf "https://git.example.com/"
```

In a CI job, the same is done with a token. The typical error message, if this is missing, is `fatal: could not read Username` or `404 Not Found` from `sum.golang.org`.

To publish a version, you only need a Git tag: `git tag v1.0.0 && git push origin v1.0.0`. There is no registration and no upload. The `v` must be there: for Go, a tag `1.0.0` is no version at all. (Never sort versions as text: `v1.9.0` would come after `v1.10.0`. The package `golang.org/x/mod/semver` has `Sort` and `Compare`.)

**You published a bad version?** You can't take it back, the proxy keeps it. But you can warn. Publish the next one, and write into its `go.mod`:

```text
retract v1.4.0 // calculates the tax twice
```

This is called **retract**. From now on, `@latest` skips `v1.4.0`, and `go list -m -u all` shows a warning to those who use it. Nothing is deleted. `go get` of exactly this version still works, but prints your reason. A plain `go build` says nothing.

**Several modules in one repository?** Then the tag carries the directory: `libs/tax/v1.4.0` for the module in `libs/tax`. A simple `v1.4.0` only counts for the one at the top.

### Work on two modules at once

Three ways to work with code that isn't simply downloaded. Two of them come now, the third one further down:

```boxes
title Where does the code come from?
row replace, in go.mod
seg one module | taken from a directory or a copy | blue
row workspace, in go.work
seg several modules | each one as it lies on your disk. Not committed | green
row vendor, a directory
seg all foreign code | copied into the project, and committed | orange
```

You repair `bluecup` and want to try it in `stranger` before you publish. Two ways:

- **`replace` in `go.mod`**, as above. It is easy to forget and to commit by mistake. It only counts in the module that you are building: if a library has a `replace` in its `go.mod`, everybody else ignores it. It has a second use: a repaired copy of somebody else's module, `replace github.com/orig/yaml => github.com/bluecup/yaml v1.2.1-fix.1`. The imports in the code stay as they are. Its sister `exclude MODULE VERSION` forbids one broken version, and also counts only in the module that you are building.
- **A workspace.** A file `go.work` names both modules, and is **not** committed. It works only if you stand in its directory or below it. Here it gets a directory of its own, so the last commands run there:

```bash
cd ~/code/stranger
go mod edit -dropreplace=example.com/bluecup -droprequire=example.com/bluecup
cat > main.go <<'END'
package main

import (
	"fmt"

	"example.com/bluecup/price"
)

func main() { fmt.Println(price.WithTax(1000)) }
END
mkdir -p ~/code/both && cd ~/code/both
go work init ../bluecup ../stranger
cat go.work
go run ../stranger
```

```text
go 1.27.5

use (
	../bluecup
	../stranger
)
11.30
```

Inside a workspace, all listed modules see each other's current state. `go env GOWORK` shows which file is active. If something builds on your machine but not in CI, look there first. **Check it before you push:** `GOWORK=off go build ./...` ignores the workspace for this one command. Then only `go.mod` counts, exactly as in CI. Do it in the directory of the module, here `~/code/stranger`. In our example, it says `no required module provides package example.com/bluecup/price`, because we took the line out of `go.mod`. If it says `undefined: price.WithTax`, the version in `go.mod` is too old, and your new function is not published yet: first give `bluecup` a new tag, then raise the version in `stranger`.

And one more surprise: a workspace chooses **one** version of each foreign module for all its members, the highest that any of them wants. So your tests in there may run with another version than the finished program. Another reason to test once with `GOWORK=off`.

### `vendor`: take everything with you

`go mod vendor` copies all foreign code into the directory `vendor/`. After that, a build needs no network and no proxy. The price: a big repository and long reviews. It is used where builds must run without internet, or where each foreign line has to be reviewed. Kubernetes does it.

### What is in this program?

This works with every Go program, even without its source code:

```bash
cd ~/code/wise && go build
go version -m ./wise | head -8
```

```text
./wise: go1.27.5
	path	example.com/wise
	mod	example.com/wise	(devel)	
	dep	golang.org/x/text	v0.0.0-20170915032832-14c0d48ead0c	h1:qgOY6WgZOaTkIIMiVjBQcw93ERBE4m30iBm00nkL0i8=
	dep	rsc.io/quote	v1.5.2	h1:w5fcysjrx7yqtD/aO+QwRjYZOKnaM9Uh2b40tElTs3Y=
	dep	rsc.io/sampler	v1.3.0	h1:7uVkIFmeBqHfdjD+gZwtXXI+RODJ2Wc4O7MPEh/QiW4=
	build	-buildmode=exe
	build	-compiler=gc
```

- **`path`** and **`mod`**: the main package and its module.
- **`(devel)`**: built from your own directory, not from a published version.
- **`build`**: the settings with which it was built.
- **`dep`**: each foreign module with version and fingerprint.

So "do we use library X in version Y?" is one command for each server. The tool `govulncheck` compares this list with the known security holes. You will use it in [Code tools](/programming/go/18-code-tools/).

### What happens at the start: `init`

```bash
mkdir -p ~/code/order/menu && cd ~/code/order
go mod init example.com/order
cat > menu/menu.go <<'END'
package menu

import "fmt"

var Size = load()

func load() int { fmt.Println("1 menu: variable"); return 3 }

func init() { fmt.Println("2 menu: init") }
END
cat > main.go <<'END'
package main

import (
	"fmt"

	"example.com/order/menu"
)

var name = first()

func first() string { fmt.Println("3 main: variable"); return "Blue Cup" }

func init() { fmt.Println("4 main: init") }

func main() { fmt.Println("5 main:", name, menu.Size) }
END
go run .
```

```text
go: creating new go.mod: module example.com/order
go: to add module requirements and sums:
	go mod tidy
1 menu: variable
2 menu: init
3 main: variable
4 main: init
5 main: Blue Cup 3
```

First the imported packages, then your own one. Each package gets its turn only once, no matter how many import it. In each: first the variables, then `init`, and at the end `main`. (With the variables, Go looks at who needs whom: with `var a = b + 1` above `var b = 2`, `b` is filled first.)

`init` runs by itself, cannot return an error, and cannot be switched off in tests. You can't call it either (`undefined: init`). A file may even have several, which run from top to bottom. **So avoid it.** An honest function `New(...)` that is called in `main` is better.

There is one use you will see: `import _ "github.com/lib/pq"`. The `_` means: "only for its `init`". The package registers itself there as a driver.

### Circles are forbidden

```bash
mkdir -p ~/code/circle/{order,guest} && cd ~/code/circle
go mod init example.com/circle
printf 'package order\n\nimport "example.com/circle/guest"\n\ntype Order struct{ By guest.Guest }\n' > order/order.go
printf 'package guest\n\nimport "example.com/circle/order"\n\ntype Guest struct{ Last *order.Order }\n' > guest/guest.go
go build ./...
```

```text
go: creating new go.mod: module example.com/circle
go: to add module requirements and sums:
	go mod tidy
package example.com/circle/guest
	imports example.com/circle/order from guest.go
	imports example.com/circle/guest from order.go: import cycle not allowed
```

(The reminder about `go mod tidy` comes because `go mod init` has found subdirectories, so it thinks that there is code already. We use nothing foreign, so there is nothing to do.)

`order` needs `guest`, and `guest` needs `order`. Go refuses, and it is good that it does, because such knots never get untied. There are three ways out:

1. **Put them together.** If two packages cannot live without each other, they are one.
2. **Move the shared part** into a third package that both import.
3. **An interface at the user's side.** `guest` defines what it needs, and does not import `order` any more.

### Files into the program: `embed`

```bash
mkdir -p ~/code/embed && cd ~/code/embed
go mod init example.com/embed
printf 'Latte 4.20\nCake 3.80\n' > menu.txt
cat > main.go <<'END'
package main

import (
	_ "embed"
	"fmt"
)

//go:embed menu.txt
var menu string

func main() { fmt.Print(menu) }
END
go build -o /tmp/menu-program && rm menu.txt && /tmp/menu-program
```

```text
go: creating new go.mod: module example.com/embed
Latte 4.20
Cake 3.80
```

The file was packed into the program while building. For web pages, SQL files and templates, this is wonderful: still only one file to copy. The line `//go:embed` is a comment for the compiler. There must be no space after `//`.

The rules:

- Only for variables **outside** of functions.
- Into a `string` or a `[]byte` goes exactly **one** file. `[]byte` is right for a picture or a certificate. For several files, you need `embed.FS`.
- Only files beside or **below** the Go file. `../menu.txt` is refused.
- Patterns are fine: `//go:embed templates/*.tmpl`.
- If nothing fits, the **build** stops: `pattern motd.txt: no matching files found`. So it can't be missing at the customer's.

With the type `embed.FS`, you can take whole directories:

```bash
mkdir -p ~/code/website/web && cd ~/code/website
go mod init example.com/website 2> /dev/null
echo '<h1>Blue Cup</h1>' > web/index.html
echo 'PASSWORD=latte' > web/.env
cat > main.go <<'END'
package main

import (
	"embed"
	"fmt"
	"io/fs"
)

//go:embed web
var files embed.FS

func main() {
	_, err := files.ReadFile("index.html")
	fmt.Println(err)
	b, _ := files.ReadFile("web/index.html")
	fmt.Print(string(b))

	site, _ := fs.Sub(files, "web") // web is the top now
	b, _ = fs.ReadFile(site, "index.html")
	fmt.Print(string(b))

	_, err = files.ReadFile("web/.env")
	fmt.Println(err)
}
END
go run .
```

```text
open index.html: file does not exist
<h1>Blue Cup</h1>
<h1>Blue Cup</h1>
open web/.env: file does not exist
```

- The directory **belongs to the name**: `web/index.html`, not `index.html`. This is the most frequent mistake.
- **`fs.Sub`** gives you the part below. A [web server](/programming/go/30-http-servers/) then needs only one line: `http.Handle("/", http.FileServerFS(site))`. While you work on the pages, `os.DirFS("web")` instead of `site` reads the real directory, and you see changes at once.
- Files that begin with `.` or `_` are **left out**. With `//go:embed all:web`, they come along, and a forgotten `.env` with a password would be in the program, readable for everybody.
- **Embedded files have no date.** So the file server can't tell the browser "nothing has changed", and everything is sent again each time. Either set a header `ETag` with a check sum of the content before you call the file server (then it answers 304 by itself), or put the check sum into the file name, `app.3f2a.js`, and allow the browser to keep it for ever.
- **Everything that fits the pattern is in the binary**, even if nobody ever reads it. Unused code gets thrown out, unused files don't: Go can't know which name you will ask for. A test film of 30 MB makes the program 30 MB larger. So name only what you need, and keep test data in `testdata/`. Large things belong next to the program, not into it.

### Change a package without breaking others

As soon as others import your package, each change can break their build. What is harmless, and what isn't?

| Change | For the others |
| --- | --- |
| a new function, a new type, a new field in a struct | harmless (if they name the fields when creating it) |
| another name, one parameter more, another result | breaks |
| a new method in an **interface** | breaks everyone who fulfils it |
| `func New(name string)` becomes `func New(name string, opts ...Option)` | normal calls still work, but the **type** of the function is another one. Whoever stores it in a variable or passes it on as a `func(string)` can't build any more |

The safe way is always the same: add a **new** name beside the old one, and write `// Deprecated: use NewName.` above the old one.

The standard library keeps the same promise: what exists in Go 1 stays, even if it is marked as deprecated (`strings.Title`, for example). It goes on working, only don't use it in new code. `staticcheck` reports such calls as `SA1019`, also for your own functions with this comment.

**Can you move a type to another package?** Yes, with a second name, an **alias**. Look at the small `=`:

```go title="alias/main.go"
package main

import (
	"fmt"
	"time"
)

type Wait = time.Duration // the SAME type, with a second name
type Pause time.Duration  // a NEW type, without the methods

func main() {
	var w Wait = 90 * time.Second
	var d time.Duration = w // fits without conversion
	fmt.Println(w, d)
	p := Pause(90 * time.Second)
	fmt.Println(p)
	fmt.Printf("%T %T\n", w, p)
}
```

```text
1m30s 1m30s
90000000000
time.Duration main.Pause
```

So if `Options` moves from the package `shop` to `config`, you leave `type Options = config.Options` in `shop`. Old and new code use the same type, and nobody has to hurry.

## Worked example: should we take this module?

Lena wants a package for coloured text in the terminal. **Step 1: do we need it?** Colour in the terminal is `"\033[31m" + text + "\033[0m"`. One line of our own is better than one more dependency. Go people say: "A little copying is better than a little dependency."

**Step 2: if it were bigger, what would we check?**

| Question | Where to look |
| --- | --- |
| Is it alive? | date of the last version, open problems |
| Who uses it? | "Imported by" on `pkg.go.dev` |
| What does it bring with it? | its `go.mod` |
| Which licence? | shown on `pkg.go.dev` |
| Known holes? | `govulncheck`, `pkg.go.dev/vuln` |
| Is the name right? | Type it carefully. Attackers register names with typing mistakes. |

**When does foreign code run on your computer?** Downloading and compiling run nothing of it. In some other languages, a package may bring an install script; in Go, there is none. But with the first `go test`, `go run` or start of your program, the `init` functions and package variables of **all** imported modules run, with your rights. So one test on your laptop is enough for a malicious module to read your SSH keys, and in CI, everything that is stored there as a secret. If it has happened, change these secrets, even if nothing seems to be missing.

**Step 3: how do we use it?** Behind one small package of our own. If it has to go one day, you change one place and not eighty.

## Demo lab: from one file to three packages

Time: 30 minutes. You have the stock from lesson 9 and the errors from lesson 11. Now they get a home.

1. Make the module and three directories:

   ```bash
   mkdir -p ~/code/cafe/{stock,internal/report} && cd ~/code/cafe
   go mod init example.com/cafe
   ```

2. The package `stock` knows nothing about printing:

   ```bash
   cat > stock/stock.go <<'END'
   // Package stock keeps track of the things in the storage room.
   package stock

   import (
   	"errors"
   	"fmt"
   	"maps"
   )

   // ErrUnknown is returned for an item that was never put in.
   var ErrUnknown = errors.New("unknown item")

   // Stock is a storage room. The zero value is empty and ready to use.
   type Stock struct{ items map[string]int }

   // Put adds n pieces.
   func (s *Stock) Put(name string, n int) {
   	if s.items == nil {
   		s.items = map[string]int{}
   	}
   	s.items[name] += n
   }

   // Take removes n pieces. On an error, nothing changes.
   func (s *Stock) Take(name string, n int) error {
   	have, ok := s.items[name]
   	if !ok {
   		return fmt.Errorf("take %q: %w", name, ErrUnknown)
   	}
   	if have < n {
   		return fmt.Errorf("take %q: want %d, have %d", name, n, have)
   	}
   	s.items[name] = have - n
   	return nil
   }

   // Snapshot returns a copy of the current state.
   func (s *Stock) Snapshot() map[string]int { return maps.Clone(s.items) }
   END
   ```

3. The report gets a map and a writer. It does not even know that a type `Stock` exists:

   ```bash
   cat > internal/report/report.go <<'END'
   // Package report prints lists for people.
   package report

   import (
   	"fmt"
   	"io"
   	"maps"
   	"slices"
   )

   // Low prints all items with fewer than limit pieces.
   func Low(w io.Writer, items map[string]int, limit int) {
   	for _, name := range slices.Sorted(maps.Keys(items)) {
   		if items[name] < limit {
   			fmt.Fprintf(w, "%-8s %3d\n", name, items[name])
   		}
   	}
   }
   END
   cat > main.go <<'END'
   package main

   import (
   	"errors"
   	"fmt"
   	"os"

   	"example.com/cafe/internal/report"
   	"example.com/cafe/stock"
   )

   func main() {
   	var s stock.Stock
   	s.Put("beans", 3)
   	s.Put("milk", 12)
   	s.Put("cake", 1)

   	if err := s.Take("mlik", 1); errors.Is(err, stock.ErrUnknown) {
   		fmt.Println("typing mistake?", err)
   	}
   	report.Low(os.Stdout, s.Snapshot(), 5)
   }
   END
   go vet ./... && go run .
   ```

   ```text
   typing mistake? take "mlik": unknown item
   beans      3
   cake       1
   ```

4. Read your own documentation, as others see it:

   ```bash
   go doc ./stock
   ```

   ```text
   package stock // import "example.com/cafe/stock"

   Package stock keeps track of the things in the storage room.

   var ErrUnknown = errors.New("unknown item")
   type Stock struct{ ... }
   ```

   The comments above the names have become a manual. So write them for a stranger.

5. Try to use `s.items` in `main.go`. What does the compiler say? Why is it good that `Snapshot` returns a copy?

## Exercises

**Recall**

1. What is the difference between a package and a module?
2. What decides if others can see a name?
3. What are `go.mod` and `go.sum` for?

**Apply**

4. Move `Cache` from the last lesson into its own package `cache`, and use it in a program.
5. Add `rsc.io/quote` in version 1.3.0 to a new module, then update it to the newest one. Which files change?
6. Find out which modules are in the program `~/go/bin/staticcheck`, or in another Go program on your computer.

**Troubleshoot**

7. `use of internal package example.com/x/internal/y not allowed`. What happened?
8. `no required module provides package github.com/a/b; to add it: go get github.com/a/b`. What do you do, and what do you check first?
9. `verifying example.org/m@v1.0.0: checksum mismatch ... SECURITY ERROR`. What could be the reasons? What do you **not** do?

**Design**

10. A colleague makes the package `utils` with 60 functions. What do you suggest?
11. Your module is used by five teams. You want to rename a public function. How?
12. Commit `vendor/`, yes or no? Name one reason for each side.

<details>
<summary>Solutions</summary>

1. A package is a directory with files that belong together. A module is a tree of packages with a `go.mod`, and it has versions.
2. The first letter: capital means visible. And `internal` in the path closes the whole package to others.
3. `go.mod`: which modules in which versions. `go.sum`: fingerprints of their content.
4. A directory `cache` with `cache.go` and `package cache`, then `import "example.com/yourmodule/cache"` and `cache.New(...)`.
5. `go get rsc.io/quote@v1.3.0`, then `go get rsc.io/quote@latest`. `go.mod` gets the new version, `go.sum` gets new lines. `go mod tidy` removes the old ones.
6. `go version -m ~/go/bin/staticcheck`.
7. Code outside of the tree imports something from `internal`. Ask the owner for a public function, or do not use it.
8. `go get`, but before that: is the address typed correctly, and do we want this module?
9. The content is not the one that others have seen: a tag was moved, a proxy delivers something else, or somebody changed the code. Do **not** delete `go.sum` to make it quiet. First find out why:

   - Has somebody changed the line in our own repository? `git log -p go.sum`.
   - What does the public book say? Open `https://sum.golang.org/lookup/MODULE@VERSION` and compare.
   - Is it the proxy? Fetch once past it, into an empty place: `GOMODCACHE=/tmp/fresh GOPROXY=direct go mod download MODULE@VERSION`. If this one fits, compare both directories with `diff -r`, and tell the owner of the proxy or the author.
10. Sort by subject: `price`, `text`, `retry`. Often, half of it is already in the standard library.
11. Add the new name, let the old function call the new one, and write `// Deprecated: use NewName.` above it. Remove it only in `v2`, which has a new address.
12. Yes: builds without a network, and reviews see each foreign line. No: large repository, and the proxy with `go.sum` already gives the same code.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `bash ~/learn/labs/programming/go/13-packages-and-modules/break.sh`. It makes `~/code/broken13`.

**What Lena reports:** "I have sorted everything nicely into directories. Now nothing works at all. First it can't find a package that is clearly there. I corrected something, and now it complains about a cycle."

It should print `table 4 pays 8.00`.

<details>
<summary>Solution</summary>

1. `main.go` imports `example.com/broken/order`, but the module is called `example.com/broken13`. The import path must begin with the name in `go.mod`.
2. `money` imports `order`, and `order` imports `money`. `money` needs it only for one function, `PrintOrder`, which belongs into `order` or `main` anyway. Remove this function and the import from `money`.
3. `order` calls `money.format`. With a small letter, it is private. Rename it to `Format` in both places.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What is a package?
+ All Go files of one directory
- One file
- Everything with a `go.mod`
! The last one is a module.

? The module is called `example.com/shop`, the directory is `price`. What do you import? Type the path.
= example.com/shop/price
! Name of the module plus directory.

? Who can import `example.com/shop/internal/mail`?
- Everybody
+ Only code below `example.com/shop`
- Only tests
! `internal` closes a package to strangers.

? Which command makes `go.mod` fit your code? Type it.
= go mod tidy
! It adds what is missing and removes what is unused.

? What does `// indirect` mean?
- The module is old
+ You don't import it yourself, but something you use needs it
- The module comes through a proxy
! `go mod why -m` shows the way.

? You need 1.2, another module needs 1.4, the newest one is 1.9. What does Go take?
- 1.2
+ 1.4
- 1.9
! The highest one that somebody asks for.

? What does `go.sum` protect against?
+ Changed content under the same version
- Security holes in the code
- Too old versions
! It contains fingerprints.

? Module `m` publishes version 2. What changes for you?
- Nothing
+ The import path ends with `/v2`
- The name of the package must be `m2`
! For Go, it is another module.

? Which variable tells Go not to ask public servers for your company's modules? Type it.
= GOPRIVATE
! It holds patterns such as `git.example.com/*`.

? How do you find out which modules are in a finished program?
- Not at all
+ `go version -m program`
- `go list program`
! The list is built into each Go program.
```

## Common mistakes

- **Packages called `utils`, `common`, `models`.**
- **Everything public.** A small letter costs nothing and keeps you free.
- **`go.sum` not in Git**, or deleted when it complains.
- **A `replace` with a local path**, committed. In CI, the directory does not exist.
- **`init` with work inside**, such as opening a database. Then no test can run without it.
- **A module for ten lines.** Copy them, with a note where they come from.

## In production

- **CI** checks that `go.mod` is clean: `go mod tidy -diff` prints a difference and fails if something is missing.
- **Docker:** first `COPY go.mod go.sum`, then `RUN go mod download`, then the code. So the download is only repeated when the versions change.
- **Automatic updates:** bots such as Dependabot and Renovate open a pull request for each new version. Your tests decide.
- **Tools** can be written into `go.mod` too: `go get -tool example.org/x/cmd/t`, then `go tool t`. So everybody uses the same version.

## The same idea in other languages

- **[Python](/programming/python/11-modules-and-packages/):** `pip` and `pyproject.toml`, with one environment for each project. Go needs no such environments, because versions lie side by side in the cache.
- **[Rust](/programming/rust/23-modules/):** `Cargo.toml` and `Cargo.lock`. Cargo takes the newest fitting version, and the lock file freezes it.
- **JavaScript:** `package.json` and `node_modules`, one copy for each project.
- **Linux:** `apt` checks signatures of the distribution. Go checks fingerprints in a public book.

## Oral questions

1. *How does Go choose versions?* Strong answer: minimal version selection, highest of the requested ones, no surprise over night. ([Which version wins](#which-version-wins))
2. *What is `go.sum`, and is it a lock file?* Strong answer: fingerprints, public book, versions are fixed by `go.mod`. ([The seal](#gosum-the-seal))
3. *How do you use a private module in CI?* Strong answer: `GOPRIVATE`, Git access with token or key, typical errors. ([Private modules](#private-modules-in-a-company))
4. *Two packages import each other. What do you do?* Strong answer: join, third package, interface at the user's side. ([Circles](#circles-are-forbidden))
5. *How do you find out if a running service contains a library with a security hole?* Strong answer: `go version -m`, `govulncheck`, `go mod why`. ([What is in this program](#what-is-in-this-program))

## Cheat sheet

| Task | Command |
| --- | --- |
| New module | `go mod init example.com/shop` |
| Add or change a version | `go get rsc.io/quote@v1.5.2` |
| Clean up | `go mod tidy` |
| Everything below | `go build ./...`, `go vet ./...` |
| All modules, newer ones | `go list -m all`, `go list -m -u all` |
| Why is it here? | `go mod why -m NAME` |
| Check the cache | `go mod verify` |
| Private addresses | `go env -w GOPRIVATE='git.example.com/*'` |
| Several modules at once | `go work init ./a ./b` |
| Content of a program | `go version -m ./program` |
| Copy foreign code | `go mod vendor` |

## Primary sources

- [Go Modules Reference](https://go.dev/ref/mod)
- [Tutorial: create a Go module](https://go.dev/doc/tutorial/create-module)
- [Organizing a Go module](https://go.dev/doc/modules/layout)
- [Russ Cox: Minimal Version Selection](https://research.swtch.com/vgo-mvs)

```next
Your code has an address, a version and a seal. Lena deletes her copy of `cache.go` and imports the real one.
One thing has been bothering you. `maps.Keys(m)` gives you something that is not a slice. You can use it in a `for`, and you can hand it to `slices.Sorted`. But if you print it, you see only an address. What **is** this thing?
/programming/go/14-iterators/ | Iterators
```
