---
title: Command-line tools
description: Programs that others like to use. Options, commands, settings from three places, exit codes, clean output, version, and Cobra.
sidebar:
  label: Command-line tools
  order: 27
---

*Tested with Go 1.27.5 and Cobra 1.10 on Linux (x86-64). Time: about 90 minutes with the exercises.*

```story
Your small tools now run in all four branches. On Saturday at 23:50, the harbour calls. "It says `error`," says a tired voice. "What did you type?" "What was written on the note. With the milk at the end."
You look at your own program and see what the voice sees: a tool that says `error`, that ignores an option because it stood in the wrong place, and that reports success to the timer although it did nothing.
The program is correct. It is only not kind. Kindness has rules, and they are 50 years old.
```

```guess
? You type `check harbour -timeout 5s`. Your program uses the package `flag`. What happens to the timeout?
- It is 5 seconds
+ It is ignored without a word
- The program stops with an error
! The package `flag` stops at the first word that is not an option. `-timeout` and `5s` count as two more branches. Many people have searched for this for an hour. On this page, you teach your program to say something.
```

## The basics first

A tool gets its orders as **arguments**: the words after its name. `os.Args` contains them all. The package `flag` sorts them for you:

```go title="hello27/main.go"
package main

import (
	"flag"
	"fmt"
	"time"
)

func main() {
	timeout := flag.Duration("timeout", 2*time.Second, "how long to wait for each branch")
	quiet := flag.Bool("quiet", false, "print only problems")
	flag.Parse()

	fmt.Println("timeout:", *timeout)
	fmt.Println("quiet:", *quiet)
	fmt.Println("branches:", flag.Args())
}
```

```bash
cd ~/code/hello27 && go build -o check main.go
./check -timeout 500ms -quiet harbour market
echo "--- help"
./check -h
echo "--- nonsense"
./check -timeout soon
echo "exit code $?"
```

```text
timeout: 500ms
quiet: true
branches: [harbour market]
--- help
Usage of ./check:
  -quiet
    	print only problems
  -timeout duration
    	how long to wait for each branch (default 2s)
--- nonsense
invalid value "soon" for flag -timeout: parse error
Usage of ./check:
  -quiet
    	print only problems
  -timeout duration
    	how long to wait for each branch (default 2s)
exit code 2
```

What happened:

1. **`flag.Duration(name, default, help)`** makes an option and gives you a [pointer](/programming/go/08-pointers/) to its value. There are `String`, `Int`, `Bool`, `Float64` too.
2. **`flag.Parse()`** reads the arguments. Before it, all values are the defaults.
3. **`flag.Args()`** is what is left: the words without options.
4. The help, the check of the values and the exit code 2 come for free.

```boxes
title What the person types
row ./check -timeout 500ms -quiet harbour market
seg ./check | the name, os.Args[0] | gray
seg -timeout 500ms | option with a value | blue
seg -quiet | switch, no value | green
seg harbour market | arguments, flag.Args() | orange
```

:::tip[First visit?]
Learn [the four agreements](#the-four-agreements) and [the testable `run`](#a-main-that-can-be-tested). With these two, your tools are already better than many. Cobra can wait until you have a tool with several commands.
:::

## Why this matters

A tool is used by people in a hurry, and by other programs. Both depend on small agreements: where the result goes, what the exit code means, that `-h` helps. A tool that keeps to them fits into every script and every timer. One that does not makes a backup job "green" for months, although no backup was ever made.

## Objectives

After this page you can:

- read options, switches and arguments, and make your own kinds of options
- give a program several commands, like `git add` and `git push`
- take settings from options, environment and file, in the right order
- separate results from messages and return honest exit codes
- test a whole tool without starting it
- decide between the package `flag` and Cobra

## Prerequisites

- [Project: disk report](/programming/go/15-project-disk-report/): the function `run`
- [Errors](/programming/go/11-errors/)
- [Context](/programming/go/23-context/): stopping with Ctrl+C

## Mental model

```mermaid
flowchart LR
  A["arguments"] --> T["your tool"]
  E["environment"] --> T
  I["stdin: data"] --> T
  T --> O["stdout: only the result"]
  T --> R["stderr: messages for people"]
  T --> X["exit code: did it work?"]
```

Three things go in, three come out. Each of them has its own reader. The **result** is read by the next program. The **messages** are read by a person. The **exit code** is read by the shell, the timer, systemd or the pipeline.

## In depth

### The four agreements

| Agreement | Why |
| --- | --- |
| **Result to stdout, all else to stderr** | `tool > file` contains no "please wait..." |
| **0 if it worked, 1 if not, 2 if it was called wrongly** | `tool && next`, timers, CI |
| **`-h` explains, and that's no error** | people try it first |
| **Say what was wrong, where, and what to do** | the person at 23:50 |

Compare two messages for the same mistake:

```text
error
cup: read settings /etc/cup.json: permission denied (try sudo, or -config FILE)
```

The second one contains the name of the program (important in a log of many), what it tried, with which file, the reason and a way out.

### A `main` that can be tested

`main` has no parameters and no result. `os.Exit` ends the test too. So keep it tiny and do everything in `run`:

```bash
mkdir -p ~/code/milk && cd ~/code/milk
go mod init example.com/milk
cat > main.go <<'END'
package main

import (
	"context"
	"errors"
	"flag"
	"fmt"
	"io"
	"os"
	"os/signal"
	"strings"
	"syscall"
)

// errUsage means: called wrongly. It has already been explained to the user.
var errUsage = errors.New("wrong usage")

func main() {
	ctx, stop := signal.NotifyContext(context.Background(), syscall.SIGINT, syscall.SIGTERM)
	defer stop()
	os.Exit(code(run(ctx, os.Args[1:], os.Stdout, os.Stderr), os.Stderr))
}

// code turns an error into a message and an exit code.
func code(err error, errOut io.Writer) int {
	switch {
	case err == nil, errors.Is(err, flag.ErrHelp):
		return 0
	case errors.Is(err, errUsage):
		return 2
	}
	fmt.Fprintln(errOut, "milk:", err)
	return 1
}

func run(ctx context.Context, args []string, out, errOut io.Writer) error {
	fl := flag.NewFlagSet("milk", flag.ContinueOnError)
	fl.SetOutput(errOut)
	need := fl.Int("need", 10, "litres that each branch must have")
	fl.Usage = func() {
		fmt.Fprintln(errOut, "Usage: milk [options] BRANCH...\n\nSays which branches need milk.\n\nOptions:")
		fl.PrintDefaults()
	}
	if err := fl.Parse(args); errors.Is(err, flag.ErrHelp) {
		return err
	} else if err != nil {
		return errUsage
	}
	if fl.NArg() == 0 {
		fmt.Fprintln(errOut, "milk: which branch? For example: milk harbour")
		return errUsage
	}
	for _, a := range fl.Args() {
		if strings.HasPrefix(a, "-") {
			fmt.Fprintf(errOut, "milk: option %s must stand before the branches\n", a)
			return errUsage
		}
	}

	stock := map[string]int{"harbour": 4, "market": 25}
	for _, b := range fl.Args() {
		if ctx.Err() != nil {
			return ctx.Err()
		}
		have, ok := stock[b]
		if !ok {
			return fmt.Errorf("branch %q is not in the list", b)
		}
		if have < *need {
			fmt.Fprintf(out, "%s\t%d\n", b, *need-have)
		}
	}
	return nil
}
END
go build -o milk .
./milk harbour market;        echo "exit code $?"
./milk harbour -need 30;      echo "exit code $?"
./milk moon 2> problems.txt;  echo "exit code $?"
cat problems.txt
```

```text
go: creating new go.mod: module example.com/milk
harbour	6
exit code 0
milk: option -need must stand before the branches
exit code 2
exit code 1
milk: branch "moon" is not in the list
```

- **`flag.NewFlagSet(name, flag.ContinueOnError)`** gives you the mistake back as an error, instead of ending the program.
- **`fl.SetOutput(errOut)`** sends the messages of the package to our `errOut`.
- **`signal.NotifyContext`** makes Ctrl+C stoppable for everything below.
- **The check for `-`** is what the package forgets: the guess from above.

The test calls the whole tool like a function:

```bash
cd ~/code/milk
cat > main_test.go <<'END'
package main

import (
	"bytes"
	"strings"
	"testing"
)

func TestTool(t *testing.T) {
	tests := []struct {
		args    string
		code    int
		out     string
		message string // must be a part of stderr
	}{
		{"harbour market", 0, "harbour\t6\n", ""},
		{"-need 30 market", 0, "market\t5\n", ""},
		{"-h", 0, "", "Usage: milk"},
		{"", 2, "", "which branch?"},
		{"harbour -need 30", 2, "", "must stand before"},
		{"-need much harbour", 2, "", "invalid value"},
		{"moon", 1, "", `branch "moon"`},
	}
	for _, tt := range tests {
		t.Run(tt.args, func(t *testing.T) {
			var out, errOut bytes.Buffer
			got := code(run(t.Context(), strings.Fields(tt.args), &out, &errOut), &errOut)
			if got != tt.code || out.String() != tt.out || !strings.Contains(errOut.String(), tt.message) {
				t.Errorf("code %d, out %q, stderr %q", got, out.String(), errOut.String())
			}
		})
	}
}
END
go test -cover
```

```text title="Example run"
PASS
coverage: 88.6% of statements
ok  	example.com/milk	0.002s
```

No process was started, and still every message and every exit code is checked.

### How `flag` reads

| Typed | Works? |
| --- | --- |
| `-need 30`, `-need=30`, `--need 30`, `--need=30` | all the same |
| `-quiet`, `-quiet=false` | yes |
| `-quiet false` | **no:** `false` becomes an argument, and quiet is **on** |
| `-qv` for `-q -v` | no, it searches for an option called `qv` |
| `-- -strange-name` | after `--`, everything is an argument |

### Your own kinds of options

Text that must fit a pattern, a list, an address: check it while reading. Then the message comes with the name of the option.

```go title="kinds/main.go"
package main

import (
	"errors"
	"flag"
	"fmt"
	"log/slog"
	"net/netip"
	"os"
	"slices"
	"strings"
)

func main() {
	fl := flag.NewFlagSet("kinds", flag.ContinueOnError)
	fl.SetOutput(os.Stdout)
	fl.Usage = func() {}

	var branches []string
	fl.Func("branch", "a branch, may be given several times", func(s string) error {
		if s == "" || strings.ContainsAny(s, " /") {
			return errors.New("a name without spaces, please")
		}
		if !slices.Contains(branches, s) {
			branches = append(branches, s)
		}
		return nil
	})
	var level slog.Level
	fl.TextVar(&level, "log", slog.LevelInfo, "debug, info, warn or error")
	var addr netip.AddrPort
	fl.TextVar(&addr, "listen", netip.MustParseAddrPort("127.0.0.1:8080"), "address and port")

	for _, args := range [][]string{
		{"-branch", "harbour", "-branch", "market", "-log", "debug", "-listen", "[::1]:9000"},
		{"-branch", "har bour"},
		{"-listen", "8080"},
	} {
		if err := fl.Parse(args); err != nil {
			continue
		}
		fmt.Println(branches, level, addr)
	}
}
```

```text
[harbour market] DEBUG [::1]:9000
invalid value "har bour" for flag -branch: a name without spaces, please
invalid value "8080" for flag -listen: not an ip:port
```

- **`fl.Func`** calls your function each time the option appears. So one option can collect a list.
- **`fl.TextVar`** works with every type that can read itself from text (`encoding.TextUnmarshaler`): `slog.Level`, `netip.Addr`, `time.Time`, and your own types with a method `UnmarshalText`.

- **`fl.Var`** is the general form behind both. It takes every type with the two methods `String() string` and `Set(string) error`, the interface `flag.Value`.

### Several commands in one tool

`git add`, `git push`: one program, several commands, each with options of its own. That's only a `switch` and one `FlagSet` for each:

```go title="cup/main.go"
package main

import (
	"errors"
	"flag"
	"fmt"
	"io"
	"os"
)

type command struct {
	name, help string
	run        func(args []string, out io.Writer) error
}

var commands = []command{
	{"stock", "show the stock of a branch", stock},
	{"order", "order something for a branch", order},
}

func stock(args []string, out io.Writer) error {
	fl := flag.NewFlagSet("cup stock", flag.ContinueOnError)
	all := fl.Bool("all", false, "also things that are not running out")
	if err := fl.Parse(args); err != nil {
		return err
	}
	fmt.Fprintln(out, "stock of", fl.Arg(0), "all:", *all)
	return nil
}

func order(args []string, out io.Writer) error {
	fl := flag.NewFlagSet("cup order", flag.ContinueOnError)
	n := fl.Int("n", 1, "how many")
	if err := fl.Parse(args); err != nil {
		return err
	}
	if fl.NArg() != 2 {
		return errors.New("usage: cup order [-n N] BRANCH THING")
	}
	fmt.Fprintf(out, "%d x %s for %s\n", *n, fl.Arg(1), fl.Arg(0))
	return nil
}

func run(args []string, out io.Writer) error {
	if len(args) > 0 {
		for _, c := range commands {
			if c.name == args[0] {
				return c.run(args[1:], out)
			}
		}
		fmt.Fprintf(out, "cup: no command %q\n", args[0])
	}
	fmt.Fprintln(out, "Commands:")
	for _, c := range commands {
		fmt.Fprintf(out, "  %-8s %s\n", c.name, c.help)
	}
	return nil
}

func main() {
	run([]string{"stock", "-all", "harbour"}, os.Stdout)
	run([]string{"order", "-n", "3", "market", "milk"}, os.Stdout)
	run([]string{"odrer"}, os.Stdout)
}
```

```text
stock of harbour all: true
3 x milk for market
cup: no command "odrer"
Commands:
  stock    show the stock of a branch
  order    order something for a branch
```

(In a real tool, the last case goes to stderr with exit code 2.)

### Settings from three places

The same setting can come from an option, from the environment or from a file. Which one wins? The one that is closest to the person:

```mermaid
flowchart LR
  D["default in the program"] --> F["file: for this computer"] --> E["environment: for this session, this container"] --> O["option: for this one call"]
```

Each one overwrites those on its left. The trick in Go: read the weaker ones first, and use them as the **defaults** of the options. Then the option wins by itself:

```go title="settings/main.go"
package main

import (
	"flag"
	"fmt"
	"os"
	"time"
)

type settings struct {
	Server  string
	Timeout time.Duration
}

// load fills the settings: default, then environment, then options.
func load(args []string, getenv func(string) string) (settings, error) {
	s := settings{Server: "http://localhost:8080", Timeout: 2 * time.Second}

	if v := getenv("CUP_SERVER"); v != "" {
		s.Server = v
	}
	if v := getenv("CUP_TIMEOUT"); v != "" {
		d, err := time.ParseDuration(v)
		if err != nil {
			return s, fmt.Errorf("environment CUP_TIMEOUT: %w", err)
		}
		s.Timeout = d
	}

	fl := flag.NewFlagSet("cup", flag.ContinueOnError)
	fl.StringVar(&s.Server, "server", s.Server, "address of the shop ($CUP_SERVER)")
	fl.DurationVar(&s.Timeout, "timeout", s.Timeout, "patience ($CUP_TIMEOUT)")
	return s, fl.Parse(args)
}

func main() {
	env := map[string]string{"CUP_SERVER": "http://harbour:8080", "CUP_TIMEOUT": "9s"}
	getenv := func(k string) string { return env[k] }

	fmt.Println(load(nil, func(string) string { return "" }))
	fmt.Println(load(nil, getenv))
	fmt.Println(load([]string{"-timeout", "1s"}, getenv))

	env["CUP_TIMEOUT"] = "9"
	_, err := load(nil, getenv)
	fmt.Println(err)
	_ = os.Getenv // in main: load(os.Args[1:], os.Getenv)
}
```

```text
{http://localhost:8080 2s} <nil>
{http://harbour:8080 9s} <nil>
{http://harbour:8080 1s} <nil>
environment CUP_TIMEOUT: time: missing unit in duration "9"
```

Something is wrong in this example, and you can see it if you look closely: `return s, fl.Parse(args)`. Which one is evaluated first? Go does not promise that `s` is read after `Parse`. Here it went well, but nothing guarantees it. Write two lines:

```go norun
	err := fl.Parse(args)
	return s, err
```

- **`getenv` is a parameter**, so the test needs no real environment.
- **Missing or empty?** `os.Getenv` gives `""` for both. If "set to empty" means something of its own (`HTTP_PROXY=` as "no proxy, please"), take `v, ok := os.LookupEnv("HTTP_PROXY")`. `ok` is true even for an empty value.
- **Name the variable in the help.** Otherwise nobody knows about it.
- **A file** belongs in between. You read it in [Files, JSON and YAML](/programming/go/28-files-and-json/). `os.UserConfigDir()` gives the right directory for each system (on Linux `$XDG_CONFIG_HOME` or `~/.config`). For things that may be deleted at any time, there is `os.UserCacheDir()` (`$XDG_CACHE_HOME` or `~/.cache`). In both, make a directory with the name of your tool.

**Never take a password as an option.** Every user of the computer can see it with `ps aux`, and it stays in the history of the shell. Take a file (`-password-file`) or the environment, best of all what the platform offers, like a mounted secret.

### Read from a pipe

A tool that reads from stdin fits between others. The agreement: without a file, or with `-`, read stdin:

```bash
mkdir -p ~/code/count && cd ~/code/count
cat > main.go <<'END'
package main

import (
	"bufio"
	"fmt"
	"io"
	"os"
)

func open(name string) (io.ReadCloser, error) {
	if name == "" || name == "-" {
		return io.NopCloser(os.Stdin), nil
	}
	return os.Open(name)
}

func main() {
	name := ""
	if len(os.Args) > 1 {
		name = os.Args[1]
	}
	f, err := open(name)
	if err != nil {
		fmt.Fprintln(os.Stderr, "count:", err)
		os.Exit(1)
	}
	defer f.Close()
	n := 0
	for s := bufio.NewScanner(f); s.Scan(); {
		n++
	}
	fmt.Println(n)
}
END
go build -o count main.go
printf 'latte\ntea\n' | ./count
printf 'latte\ntea\ncake\n' > orders.txt && ./count orders.txt
./count nothing.txt
```

```text
2
3
count: open nothing.txt: no such file or directory
```

`io.NopCloser` gives a reader a `Close` that does nothing. So both cases have the same type, and nobody closes the standard input by mistake.

(The scanner stops at lines over 64 KB, and here nobody asks it. Lesson [Strings](/programming/go/07-strings/) and exercise 6 know what is missing.)

### When the reader goes away

`milk report.txt | head -3`: after three lines, `head` leaves, and the pipe has nobody at the other end. What happens to your program at the next `Println`?

```bash
mkdir -p ~/code/gone && cd ~/code/gone
cat > main.go <<'END'
package main

import (
	"fmt"
	"os"
)

func main() {
	defer fmt.Fprintln(os.Stderr, "tidied up")
	for i := range 1_000_000 {
		fmt.Println("line", i)
	}
}
END
go build -o gone main.go
./gone | head -2
echo "codes: ${PIPESTATUS[*]}"
```

```text
line 0
line 1
codes: 141 0
```

The system sends the signal `SIGPIPE`, and the program ends silently, like `cat` or `grep`. That's what one wants here. 141 is 128 + 13, the number of this signal. "Tidied up" never came: **`defer` doesn't run** then.

This holds only for the standard output and the error output. If the other end of a **network connection** or of another pipe is gone, Go ignores the signal, and `Write` returns an error, `broken pipe` (`syscall.EPIPE`). Otherwise, one guest who closes the browser could kill a whole server.

### Tidy columns

If you print a table with `\t`, the columns jump as soon as one name is long. `text/tabwriter` waits for all rows and then calculates how wide each column must be:

```go title="columns/main.go"
package main

import (
	"fmt"
	"os"
	"text/tabwriter"
)

func main() {
	w := tabwriter.NewWriter(os.Stdout, 0, 0, 2, ' ', 0)
	fmt.Fprintln(w, "BRANCH\tMILK\tDAYS")
	fmt.Fprintln(w, "harbour\t12\t3")
	fmt.Fprintln(w, "reykjavik airport\t4\t1")
	w.Flush() // without this, nothing appears
}
```

```text
BRANCH             MILK  DAYS
harbour            12    3
reykjavik airport  4     1
```

The numbers: least width of a column, width of a tab, **space between the columns**, the sign to fill with, and special wishes (`tabwriter.AlignRight`). Mostly, only the third one matters. `kubectl get` prints its tables like this.

### A person or a program?

Colours, progress and questions like "Really delete?" are for people. In a file, they are rubbish: `^[[31merror^[[0m`. So ask first whether the output is a terminal:

```bash
mkdir -p ~/code/tty && cd ~/code/tty
go mod init example.com/tty
cat > main.go <<'END'
package main

import (
	"fmt"
	"os"

	"golang.org/x/term"
)

func main() {
	color := term.IsTerminal(int(os.Stdout.Fd())) && os.Getenv("NO_COLOR") == ""
	if color {
		fmt.Println("\x1b[31mmilk is running out\x1b[0m")
	} else {
		fmt.Println("milk is running out")
	}
}
END
go mod tidy 2>/dev/null && go build -o tty .
unset NO_COLOR
./tty | cat -v
script -qc ./tty /dev/null | cat -v
```

```text
go: creating new go.mod: module example.com/tty
milk is running out
^[[31mmilk is running out^[[0m^M
```

`os.Stdout.Fd()` is the number under which the system knows the open file (1 for the output), and `IsTerminal` asks whether a terminal is behind it.

`\x1b[31m` is a command to the terminal: the invisible character Escape, then `[31m`, "from now on red". `\x1b[0m` means "back to normal". `cat -v` makes invisible characters visible: Escape becomes `^[`, and `^M` is the return to the start of the line that a terminal adds. The command `script` pretends to be a terminal, therefore the second line has colours. (`-q` means quiet, `-c` means "run this command".) `NO_COLOR` is an agreement of many tools: if this variable is set, no colours.

For programs as readers, offer `-json` (or `-output json`). Tables for people may change with each version. JSON fields are a promise.

### Which version is that?

The first question in every problem report. Go writes the answer into each program by itself:

```bash
cd ~/code/milk
cat > version.go <<'END'
package main

import (
	"fmt"
	"runtime/debug"
)

func version() string {
	info, ok := debug.ReadBuildInfo()
	if !ok {
		return "unknown"
	}
	v := info.Main.Version + " " + info.GoVersion
	for _, s := range info.Settings {
		if s.Key == "vcs.revision" || s.Key == "vcs.modified" {
			v += fmt.Sprintf(" %s=%.12s", s.Key, s.Value)
		}
	}
	return v
}
END
cat > version_test.go <<'END'
package main

import "testing"

func TestVersion(t *testing.T) { t.Log(version()) }
END
go test -run Version -v | grep version_test
go build -o milk . && go version -m milk | head -5
```

```text title="Example run"
    version_test.go:5: (devel) go1.27.5
milk: go1.27.5
	path	example.com/milk
	mod	example.com/milk	(devel)	
	build	-buildmode=exe
	build	-compiler=gc
```

In a Git repository, `Main.Version` is the tag, for example `v1.4.0`, or a name made of time and commit. `vcs.modified=true` says: somebody had changes that were not in Git. `go version -m FILE` reads all of this from **any** Go program, even from one that you didn't write. (`info.Deps` contains the modules that were built in, with path and version. If one was exchanged with [`replace`](/programming/go/13-packages-and-modules/), its field `Replace` isn't `nil`, and there stands what is **really** in the program. A list without this shows the wrong version.)

### Cobra

For a tool with many commands, most people take **Cobra**. kubectl, Helm, Hugo and the GitHub tool `gh` are built with it. It gives you:

- options **after** the arguments, `--long` and `-s` short ones, `-qv`
- commands in commands: `cup branch list`
- help for each command, suggestions for typing mistakes
- completion with the Tab key for Bash, Zsh, Fish and PowerShell

```bash
mkdir -p ~/code/cobracup && cd ~/code/cobracup
go mod init example.com/cobracup
cat > main.go <<'END'
package main

import (
	"fmt"
	"os"
	"time"

	"github.com/spf13/cobra"
)

func newRoot() *cobra.Command {
	var timeout time.Duration
	root := &cobra.Command{
		Use:           "cup",
		Short:         "Look after the branches of the Blue Cup",
		SilenceUsage:  true, // no page of help after a normal error
		SilenceErrors: true, // main prints it
	}
	root.PersistentFlags().DurationVar(&timeout, "timeout", 2*time.Second, "patience for each branch")

	var count int
	order := &cobra.Command{
		Use:     "order BRANCH THING",
		Short:   "Order something for a branch",
		Example: "  cup order harbour milk --count 3",
		Args:    cobra.ExactArgs(2),
		RunE: func(cmd *cobra.Command, args []string) error {
			if count < 1 {
				return fmt.Errorf("count is %d, must be 1 or more", count)
			}
			fmt.Fprintf(cmd.OutOrStdout(), "%d x %s for %s (timeout %v)\n", count, args[1], args[0], timeout)
			return nil
		},
	}
	order.Flags().IntVarP(&count, "count", "n", 1, "how many") // where to, long name, short name, default, help
	root.AddCommand(order)
	return root
}

func main() {
	if err := newRoot().Execute(); err != nil {
		fmt.Fprintln(os.Stderr, "cup:", err)
		os.Exit(1) // Cobra does not tell a wrong call (2) from a failure (1)
	}
}
END
go mod tidy 2>/dev/null && go build -o cup .
./cup order harbour milk -n 3 --timeout 5s
./cup order harbour
./cup order harbour milk -n 0
./cup ordre
./cup order --help
```

```text
go: creating new go.mod: module example.com/cobracup
3 x milk for harbour (timeout 5s)
cup: accepts 2 arg(s), received 1
cup: count is 0, must be 1 or more
cup: unknown command "ordre" for "cup"

Did you mean this?
	order

Order something for a branch

Usage:
  cup order BRANCH THING [flags]

Examples:
  cup order harbour milk --count 3

Flags:
  -n, --count int   how many (default 1)
  -h, --help        help for order

Global Flags:
      --timeout duration   patience for each branch (default 2s)
```

- **`RunE`** returns an error. (`Run` does not. Then you are tempted to call `os.Exit` in the middle.)
- **`PersistentFlags`** also apply to all commands below. **`Flags`** only to this one.
- **`Args`** checks the number: `ExactArgs(2)`, `MinimumNArgs(1)`, `NoArgs`.
- **`cmd.OutOrStdout()`** instead of `fmt.Println`, so that tests can catch the output with `root.SetOut(&buf)` and `root.SetArgs(...)`.
- **`newRoot()` is a function**, not a pile of global variables. So each test gets a fresh tool.

| Take `flag` | Take Cobra |
| --- | --- |
| one command, few options | several commands |
| tool only for you and your team | tool for many people |
| no foreign code wanted | completion and typing help wanted |

For settings from files and environment, Cobra is often combined with Viper. It can do much and brings much with it. For two or three variables, the 10 lines from above are clearer.

### Start other programs

Tom's scripts do nothing else all day: call `git`, call `tar`, look whether it worked. In Go, the package `os/exec` does this:

```go title="execute/main.go"
package main

import (
	"context"
	"errors"
	"fmt"
	"os"
	"os/exec"
	"strings"
	"time"
)

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()

	// 1. The output as a value.
	out, err := exec.CommandContext(ctx, "echo", "two", "words; ls $HOME").Output()
	fmt.Printf("1. %q %v\n", out, err)

	// 2. The program runs, but is not content.
	out, err = exec.CommandContext(ctx, "ls", "/nowhere").Output()
	if exit, ok := errors.AsType[*exec.ExitError](err); ok {
		fmt.Printf("2. %q, code %d, it says: %s", out, exit.ExitCode(), exit.Stderr)
	}

	// 3. There is no such program.
	err = exec.CommandContext(ctx, "coffee-machine").Run()
	fmt.Println("3.", err, errors.Is(err, exec.ErrNotFound))

	// 4. With input, one more variable, and the output passed on.
	cmd := exec.CommandContext(ctx, "sh", "-c", "sort; echo $SHOP")
	cmd.Stdin = strings.NewReader("tea\ncake\n")
	cmd.Env = append(os.Environ(), "SHOP=harbour")
	cmd.Stdout, cmd.Stderr = os.Stdout, os.Stderr
	fmt.Println("4.", cmd.Run())
}
```

```text
1. "two words; ls $HOME\n" <nil>
2. "", code 2, it says: ls: cannot access '/nowhere': No such file or directory
3. exec: "coffee-machine": executable file not found in $PATH true
cake
tea
harbour
4. <nil>
```

**1. There is no shell.** The program gets exactly the words that you give, one by one. `;`, `*`, `$HOME` and quotes mean nothing here, they are just signs. That's a great protection: whatever a stranger types into your form, it stays **one** argument. So never build a line for `sh -c` out of foreign text.

But **one trap remains.** If the foreign text begins with `-`, the program takes it for an **option**, and some options of `git` or `tar` start other programs. So refuse names that begin with `-`, or put `--` in front of them, if the program knows this sign for "no more options": `exec.Command("grep", "-r", "--", word, dir)`.

**2. Three kinds of result:**

| Result | Meaning |
| --- | --- |
| `nil` | it ran, with code 0 |
| `*exec.ExitError` | it ran and ended with another code: `ExitCode()`. (-1 means: killed by a signal.) After `Output()`, the field `Stderr` has what it complained about |
| another error | usually, it didn't even start. (Or it ran, but the time was up or its output could not be read: see below) |

**3. Which call for what?**

| Call | Gives you |
| --- | --- |
| `cmd.Run()` | only the error. The output goes to `cmd.Stdout` and `cmd.Stderr`, or nowhere |
| `cmd.Output()` | the output, without the complaints. It is there even if there was an error |
| `cmd.CombinedOutput()` | both mixed. Good for a log |
| `cmd.Start()`, later `cmd.Wait()` | goes on at once, and you wait later |

If you want to read while it is still running, `cmd.StdoutPipe()` gives you a reader. The order is: `Start`, read to the end, then `Wait`. Why not `Wait` first? Because `Wait` **closes** the pipe as soon as the program has ended. What you haven't read by then is lost, and you get `file already closed`. If nobody reads, the program gets stuck as soon as the pipe is full. And if you give it a `bytes.Buffer` as `cmd.Stdout`, read it only after `Wait`.

**4. `cmd.Env` replaces everything.** If you set it, the program has **only** these variables, not even `PATH`. So nearly always `append(os.Environ(), "SHOP=harbour")`.

**5. Where does it run?** In the current directory of your own program: the one from which it was **started**, not the one in which its file lies. With cron or systemd, that's often `/`. `cmd.Dir = "/srv/shop"` chooses another one. That's better than changing your own with `os.Chdir`, which would hit all goroutines.

**6. Each `Cmd` works only once.** A second `Run` returns `exec: already started`. If you want to try again, make a new `exec.Command` in each round.

(And if your tool only prepares something and then wants to **become** another program? `syscall.Exec(path, args, os.Environ())` replaces your process completely: the same number, the same terminal, and no line of yours runs afterwards, no `defer` either. If you stay the parent and start something interactive, hand over all three: `cmd.Stdin, cmd.Stdout, cmd.Stderr = os.Stdin, os.Stdout, os.Stderr`. Without `Stdin`, the child reads from an empty input.)

**And when the time is up?** With `CommandContext`, the program is shot at once, with `SIGKILL`, and the error only says `signal: killed`. So look at `ctx.Err()` to see whether it was you. Two fields make it more polite, and one trap comes with it:

```go title="polite/main.go"
package main

import (
	"context"
	"fmt"
	"os/exec"
	"syscall"
	"time"
)

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 200*time.Millisecond)
	defer cancel()
	cmd := exec.CommandContext(ctx, "sh", "-c", "trap 'echo tidying up; exit 0' TERM; while :; do sleep 0.05; done")
	cmd.Cancel = func() error { return cmd.Process.Signal(syscall.SIGTERM) } // first ask
	cmd.WaitDelay = 2 * time.Second                                          // then shoot
	out, err := cmd.CombinedOutput()
	fmt.Printf("%q %v %v\n", out, err, ctx.Err())
}
```

```text
"tidying up\n" context deadline exceeded context deadline exceeded
```

The trap: only the program itself is ended, **not its children**. If `sh` has started something, this goes on running and holds the output open, and `Output()` waits for it, without end. `WaitDelay` limits this waiting. If the whole family should go, put them into a group of their own and send the signal to the group:

```go norun
cmd.SysProcAttr = &syscall.SysProcAttr{Setpgid: true}
cmd.Cancel = func() error { return syscall.Kill(-cmd.Process.Pid, syscall.SIGKILL) } // minus: the whole group
```

## Worked example: a kind `delete`

`cup clean` deletes old reports. **Which questions does a careful person ask before writing it?**

**Step 1: what if somebody calls it by mistake?** By default, it should only show what it would do. **Step 2: should it ask "really?"** No. In a timer, nobody answers, and the tool would wait forever. So the switch `-yes` takes the place of the question. **Step 3: what does the script get?** An honest exit code, even if only one of many files could not be deleted.

```bash
mkdir -p ~/code/clean27 && cd ~/code/clean27
cat > main.go <<'END'
package main

import (
	"errors"
	"flag"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"time"
)

func clean(dir string, age time.Duration, really bool, out io.Writer) error {
	files, err := filepath.Glob(filepath.Join(dir, "*.report"))
	if err != nil {
		return err
	}
	var errs []error
	n := 0
	for _, f := range files {
		info, err := os.Stat(f)
		if err != nil {
			errs = append(errs, err)
			continue
		}
		if time.Since(info.ModTime()) < age {
			continue
		}
		if !really {
			fmt.Fprintln(out, "would delete", f)
			n++
			continue
		}
		if err := os.Remove(f); err != nil {
			errs = append(errs, err)
			continue
		}
		n++
	}
	if really {
		fmt.Fprintln(os.Stderr, n, "deleted")
	} else {
		fmt.Fprintln(os.Stderr, n, "would be deleted. Call it with -yes to do it.")
	}
	return errors.Join(errs...)
}

func main() {
	age := flag.Duration("older", 30*24*time.Hour, "delete reports older than this")
	yes := flag.Bool("yes", false, "really delete")
	flag.Parse()
	dir := flag.Arg(0)
	if dir == "" || flag.NArg() != 1 {
		fmt.Fprintln(os.Stderr, "usage: clean [-older 720h] [-yes] DIRECTORY")
		os.Exit(2)
	}
	if err := clean(dir, *age, *yes, os.Stdout); err != nil {
		fmt.Fprintln(os.Stderr, "clean:", err)
		os.Exit(1)
	}
}
END
go build -o clean main.go && mkdir -p r && cd r && touch new.report
touch -d '60 days ago' june.report july.report && cd ..
./clean r
./clean -yes r; ls r
./clean; echo "exit code $?"
```

```text
would delete r/july.report
would delete r/june.report
2 would be deleted. Call it with -yes to do it.
2 deleted
new.report
usage: clean [-older 720h] [-yes] DIRECTORY
exit code 2
```

**Step 4: what did we leave out on purpose?** A default for the directory. A tool that deletes must never guess where.

## Demo lab: completion with the Tab key

Time: 15 minutes. You need the `cup` program from [Cobra](#cobra).

1. Let the tool write the completion for your shell and look at it. You need not understand it:

   ```bash
   cd ~/code/cobracup
   ./cup completion bash | head -3
   ./cup completion bash | wc -l
   ```

   ```text title="Example run"
   # bash completion V2 for cup                                  -*- shell-script -*-

   __cup_debug()
   426
   ```

2. Ask it yourself what it would suggest. This hidden command is what the shell calls when you press Tab:

   ```bash
   cd ~/code/cobracup
   ./cup __complete "o"
   ```

   ```text
   order	Order something for a branch
   :4
   Completion ended with directive: ShellCompDirectiveNoFileComp
   ```

   The number after the colon tells the shell what to do with it. 4 means: don't suggest file names.

3. Teach it the names of the branches. Add this line before `root.AddCommand(order)`, build it, and ask again:

   ```bash
   cd ~/code/cobracup
   sed -i 's|^\troot.AddCommand(order)|\torder.ValidArgs = []string{"station", "harbour", "market", "airport"}\n&|' main.go
   go build -o cup . && ./cup __complete order "h" 2>/dev/null
   ```

   ```text
   harbour
   :4
   ```

4. Try it for real, in Bash: `source <(./cup completion bash)`, `PATH=$PWD:$PATH`, then type `cup or`, press Tab, type `h`, press Tab.

## Exercises

**Recall**

1. What belongs on stdout, what on stderr?
2. What do the exit codes 0, 1 and 2 say by agreement?
3. Which source of a setting wins: file, option, default or environment?

**Apply**

4. Give `milk` a switch `-total` that prints only the sum of the missing litres.
5. Write an option `-size` that accepts `10k`, `5m` and `300`, and refuses all else.
6. Repair `count`, so that a line with more than 64 KB leads to an error and not to a wrong number.

**Troubleshoot**

7. A nightly job runs `backup && notify-ok`. The disk was full, and "ok" came anyway. Where do you look?
8. Somebody types `tool -verbose false file.txt`. It is verbose, and says `open false: no such file`. Why?
9. In the log file of a tool, there are lines like `^[[32mOK^[[0m`. What was forgotten?

**Design**

10. When do you print the whole help after an error, when only one line?
11. A tool changes 400 servers. Which options and messages do you plan?
12. Your tool gets a new default for `-timeout`. Who may be hurt by it?

<details>
<summary>Solutions</summary>

1. The result on stdout. Messages, progress, errors on stderr.
2. Success, failure, wrong usage.
3. The option, then environment, file, default.
4. In `run`: `total := fl.Bool("total", false, "print only the sum")`, add up in the loop, `if !*total { ... }`, and at the end `if *total { fmt.Fprintln(out, sum) }`. And a line in the test table.
5. For example:

   ```go
   package main

   import (
   	"flag"
   	"fmt"
   	"os"
   	"strconv"
   	"strings"
   )

   type size int64

   func (s *size) UnmarshalText(b []byte) error {
   	t, unit := string(b), int64(1)
   	if v, ok := strings.CutSuffix(t, "k"); ok {
   		t, unit = v, 1<<10
   	} else if v, ok := strings.CutSuffix(t, "m"); ok {
   		t, unit = v, 1<<20
   	}
   	n, err := strconv.ParseInt(t, 10, 40)
   	if err != nil || n < 0 {
   		return fmt.Errorf("want a size like 300, 10k or 5m")
   	}
   	*s = size(n * unit)
   	return nil
   }

   func (s size) MarshalText() ([]byte, error) { return []byte(strconv.Itoa(int(s))), nil }

   func main() {
   	fl := flag.NewFlagSet("x", flag.ContinueOnError)
   	fl.SetOutput(os.Stdout)
   	fl.Usage = func() {}
   	var s size
   	fl.TextVar(&s, "size", size(0), "size")
   	for _, a := range []string{"10k", "5m", "300", "lots"} {
   		if fl.Parse([]string{"-size", a}) == nil {
   			fmt.Println(a, int64(s))
   		}
   	}
   }
   ```

   ```text
   10k 10240
   5m 5242880
   300 300
   invalid value "lots" for flag -size: want a size like 300, 10k or 5m
   ```

   (`flag.Func` does it with less code. The type is worth it if you need it in several places. `TextVar` wants both directions, because it prints the default in the help.)

6. Make the scanner before the loop, and after it `if err := s.Err(); err != nil`: message to stderr, `os.Exit(1)`.
7. `backup` returned 0 in spite of the mistake. Perhaps the error is only printed, or a script around it ends with `echo`.
8. Switches take no value after a space. `false` is the first argument, and there, reading stops. Right: `-verbose=false`.
9. To ask whether the output is a terminal, and to respect `NO_COLOR`.
10. The help if it was called wrongly and is short. If the call was right and something failed, only the message: the help would push it off the screen.
11. By default only show, `-yes` or `-apply` to do it, a limit for how many at once, first a few and then the rest, stop after some errors, a list of the failed ones that can be used as input again.
12. All scripts and timers that rely on it. A default is a part of the promise, like the names of the options.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run `bash ~/learn/labs/programming/go/27-command-line-tools/break.sh`. It makes `~/code/broken27`. There is a tool that writes a price list, and a script `nightly.sh` that uses it.

**What Lena reports:** "Every night, the prices go into `prices.csv`. The script always says `published`. But this morning, the web shop showed a cake called `reading...` and another called `error: no price for`. And the option `-currency` does nothing."

`bash nightly.sh` should print `not published`, as long as a price is missing, and `prices.csv` should contain only lines with prices.

<details>
<summary>Solution</summary>

1. `reading...` and the error are written with `fmt.Println`, so they go to stdout and into the file. Messages belong to `os.Stderr`.
2. After the error, the program just returns: exit code 0. So `if` in the script believes it. It needs `os.Exit(1)`.
3. In the script, `-currency` stands **after** the file name. The package `flag` stops at the first argument. Put it first, and let the tool complain if `flag.NArg()` is not 1.
4. Even now, a half list would be in `prices.csv`. Better: write into a new file and rename it only if all went well. `nightly.sh` can do that with `> prices.new && mv prices.new prices.csv`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Where do messages like "please wait" belong?
- stdout
+ stderr
- Into a file in /tmp
! Then `tool > file` contains only the result.

? Which exit code says "called wrongly"? Type the number.
= 2
! 1 means: called correctly, but it did not work.

? What does `flag` do with `check harbour -v`?
- It switches v on
+ It treats `-v` as an argument
- It stops with an error
! Reading stops at the first word without a dash.

? An option, the environment and a file all give the timeout. Which one wins?
+ The option
- The environment
- The file
! The one closest to the person and to this one call.

? Why should `main` only call `run(...)`?
- It is faster
+ So that a test can call the whole tool like a function
- Go demands it
! `os.Exit` in the middle would also end the test.

? Why no password as an option?
- It is too long
+ Other users can see it in the list of processes
- `flag` cannot read it
! And it stays in the history of the shell.

? Which type of `flag.NewFlagSet` error handling returns the error to you? Type the name after `flag.`
= ContinueOnError
! `ExitOnError` ends the program with 2.

? When may a tool use colours?
- Always
+ If the output is a terminal and `NO_COLOR` is not set
- Only on Linux
! In a file or a pipe, colours are rubbish.

? Which command shows version and modules of any Go program file? Type the command without the file name.
= go version -m
! Go writes this information into each program.

? Which field of a Cobra command holds a function that returns an error?
- Run
+ RunE
- Args
! With `Run`, there is no way to report failure except `os.Exit`.
```

## Common mistakes

- **Print the error and return 0.** The most expensive one of all.
- **`log.Fatal` deep in the code.** It ends the program, no `defer` runs, no test survives.
- **Messages on stdout.**
- **Help that only explains what one sees anyway:** `-timeout: the timeout`. Say the unit, the default and what it is for. One example is worth more than ten lines.
- **Asking questions in a timer.** The tool waits until somebody restarts the server.

## In production

- **Options are an interface.** Scripts of strangers depend on them. Removing one is a breaking change. Announce it on stderr first, for some versions.
- **Every tool that changes something has a dry run.** Show by default, do with a switch.
- **Log at the start: version and effective settings** (without secrets). This answers half of all questions before they are asked.
- **Respect `SIGTERM`**, and don't leave half files behind, as in [Context](/programming/go/23-context/#demo-lab-a-stoppable-copy).

## The same idea in other languages

- **[Python](/programming/python/22-command-line-tools/):** `argparse` is on board and accepts options in any place. Typer and Click are the Cobra of Python.
- **[Rust](/programming/rust/35-command-line-tools/):** `clap` builds options, help and completion out of a struct.
- **Shell:** `getopts` for short options, `$?` for the exit code of the last command.

## Oral questions

1. *What makes a good command-line tool?* Strong answer: stdout and stderr, exit codes, help with an example, message with a way out, dry run. ([The four agreements](#the-four-agreements))
2. *How do you test a tool as a whole?* Strong answer: `run(ctx, args, out, errOut) error`, tiny `main`, table with code and output. ([Testable](#a-main-that-can-be-tested))
3. *In which order do settings count, and why?* Strong answer: default, file, environment, option, nearest to the person wins. ([Three places](#settings-from-three-places))
4. *`flag` or Cobra?* Strong answer: number of commands, options after arguments, completion, dependencies. ([Cobra](#cobra))
5. *How do you find out what version runs somewhere?* Strong answer: build info, `go version -m`, `vcs.revision`, `-version`. ([Version](#which-version-is-that))

## Cheat sheet

| Task | Code |
| --- | --- |
| Option | `n := fl.Int("n", 1, "how many")` |
| Into a field | `fl.StringVar(&s.Server, "server", s.Server, "...")` |
| Own set | `flag.NewFlagSet("cup", flag.ContinueOnError)` |
| Several times, checked | `fl.Func("branch", "...", func(s string) error {...})` |
| Any type from text | `fl.TextVar(&level, "log", slog.LevelInfo, "...")` |
| Rest | `fl.Args()`, `fl.NArg()`, `fl.Arg(0)` |
| Help was asked for | `errors.Is(err, flag.ErrHelp)` |
| Environment | `os.Getenv(k)`, `v, ok := os.LookupEnv(k)` |
| Is it a terminal? | `term.IsTerminal(int(os.Stdout.Fd()))` |
| Version | `debug.ReadBuildInfo()`, `go version -m FILE` |
| Cobra | `&cobra.Command{Use:, Short:, Args:, RunE:}` |

## Primary sources

- [Package `flag`](https://pkg.go.dev/flag)
- [Cobra](https://cobra.dev/) and [its user guide](https://github.com/spf13/cobra/blob/main/site/content/user_guide.md)
- [Command Line Interface Guidelines](https://clig.dev/)
- [NO_COLOR](https://no-color.org/)
- [Package `runtime/debug`: BuildInfo](https://pkg.go.dev/runtime/debug#BuildInfo)

```next
Saturday, 23:50, the harbour again. "It says: option -need must stand before the branches," reads the voice. A pause. "Ah. Works. Good night!" You were not even needed.
Your tool now takes its settings from options and environment. The third source, the file, is still missing. And while you write it, somebody trips over the power cable. The file has 0 bytes now. All settings gone. How do you write a file that is never half?
/programming/go/28-files-and-json/ | Files, JSON and YAML
```
