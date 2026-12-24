---
title: Testing
description: Write tests that find mistakes before the guests do. Table tests, subtests, helpers, fakes, golden files, coverage, and what a good test looks like.
sidebar:
  label: Testing
  order: 16
---

*Tested with Go 1.27.5 on Linux (x86-64). Time: about 2 hours with the exercises.*

```story
"I only improved the rounding," says Lena. Since Monday, the disk report says `1024.0 KB`. A script of Tom looks for the word `MB` and has found nothing for a week.
"I tried it!" she says. "With 1500 bytes. It was right." You believe her. It is always right with the number that one tries.
On the wall in the kitchen hangs a list: oven off, windows shut, till counted. Every evening somebody goes through it, although "it was fine yesterday". Your code needs such a list.
```

```guess
? How long does it take to check 40 special cases of a function again after each change?
- About half an hour
- It is not possible for a single person
+ A few milliseconds
! You write down each case once, with the expected answer. From then on, the computer checks all of them, on each change, for years. It is never tired, and it never thinks: "that will be fine".
```

## The basics first

A test is a normal Go function that calls your code and compares the answer. Three rules, and Go finds it by itself:

- The file name ends with **`_test.go`**.
- The function name begins with **`Test`**, and after it comes no small letter. So `TestSum`, `Test_sum` and `Test1` are run, `Testsum` isn't.
- It gets one parameter: **`t *testing.T`**.

```bash
mkdir -p ~/code/human && cd ~/code/human
go mod init example.com/human
cat > human.go <<'END'
// Package human formats numbers for people.
package human

import "fmt"

// Bytes returns n as a short text, such as 1.5 MB. One KB is 1024 bytes.
func Bytes(n int64) string {
	if n < 1024 {
		return fmt.Sprintf("%d B", n)
	}
	value, unit := float64(n)/1024, 0
	for value >= 1024 && unit < 4 {
		value /= 1024
		unit++
	}
	return fmt.Sprintf("%.1f %cB", value, "KMGTP"[unit])
}
END
cat > human_test.go <<'END'
package human

import "testing"

func TestBytes(t *testing.T) {
	got := Bytes(1536)
	want := "1.5 KB"
	if got != want {
		t.Errorf("Bytes(1536) = %q, want %q", got, want)
	}
}
END
go test
```

```text title="Example run"
go: creating new go.mod: module example.com/human
PASS
ok  	example.com/human	0.002s
```

The test passed. There is no special language for tests in Go, no `assert`, no magic: an `if` and a message. **`got`** is what the function says, **`want`** is what it should say. Nearly all Go people use these two words.

Now the number that Lena did not try:

```bash
cat >> human_test.go <<'END'

func TestBytesAlmostOneMB(t *testing.T) {
	got := Bytes(1048575)
	want := "1.0 MB"
	if got != want {
		t.Errorf("Bytes(1048575) = %q, want %q", got, want)
	}
}
END
go test; echo "exit code $?"
```

```text title="Example run"
--- FAIL: TestBytesAlmostOneMB (0.00s)
    human_test.go:17: Bytes(1048575) = "1024.0 KB", want "1.0 MB"
FAIL
exit status 1
FAIL	example.com/human	0.007s
exit code 1
```

There it is, found in a few milliseconds. The message says which test, which file and line, what came out and what should have come out. **Whoever reads it need not look into the code.** Write all messages like this.

```scene
title The circle of work
c file 5,0.6 "your code" "changed"
t gear 50,0.6 "go test" "all cases"
y yes 100,0 "ok" "go on"
n bad 100,1.2 "FAIL" "with got and want"
step You change something, even something tiny. | c>t "change" blue | hi t
step All cases are fine: go on without fear. | t>y "ok" green | hi y
step One case fails: you know it now, and not next Monday. | t>n "FAIL" red | hi n
```

:::tip[First visit?]
Learn [table tests](#table-tests-many-cases-one-loop) and [`t.TempDir`](#help-with-files-tempdir-and-cleanup). With those, you can test most things. The rest is for the day when tests become slow or unreliable.
:::

## Why this matters

In 2012, the trading company Knight Capital put new software on eight servers. On one of them, old code was still running. In 45 minutes, the company lost 440 million dollars.

Tests do not prevent everything. But without them, each change is a bet. That's why programs without tests get old quickly: nobody dares to touch them any more. **Tests are not there to prove that the code is right. They are there so that you can change it.**

## Objectives

After this page you can:

- write tests with a table of cases
- test errors, files, times and output
- write helpers that point to the right line
- run exactly the tests that you need
- read the coverage, and know what it does not say
- find out why a test fails only sometimes

## Prerequisites

- [Interfaces](/programming/go/10-interfaces/), especially the fake
- [Errors](/programming/go/11-errors/)
- [Packages and modules](/programming/go/13-packages-and-modules/)

## Mental model

```mermaid
flowchart LR
  A["Arrange: prepare the input"] --> B["Act: call the function once"] --> C["Assert: compare got and want"]
  C -->|equal| OK["silent"]
  C -->|different| F["t.Errorf: clear message"]
```

Every good test has these three parts. If one of them is long, the design of your code has a problem, not the test.

## In depth

### Table tests: many cases, one loop

Ten functions for ten numbers? No. The cases go into a slice, and one loop checks them. First repair the function with the limit `1023.95` from the last lesson:

```bash
sed -i 's/value >= 1024 /value >= 1023.95 /' human.go
cat > human_test.go <<'END'
package human

import "testing"

func TestBytes(t *testing.T) {
	tests := []struct {
		name string
		in   int64
		want string
	}{
		{"nothing", 0, "0 B"},
		{"last one in bytes", 1023, "1023 B"},
		{"first one in KB", 1024, "1.0 KB"},
		{"with a fraction", 1536, "1.5 KB"},
		{"almost one MB", 1048575, "1.0 MB"},
		{"one GB", 1 << 30, "1.0 GB"},
		{"the biggest number", 1<<63 - 1, "8192.0 PB"},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			if got := Bytes(tt.in); got != tt.want {
				t.Errorf("Bytes(%d) = %q, want %q", tt.in, got, tt.want)
			}
		})
	}
}
END
go test -v
```

```text title="Example run"
=== RUN   TestBytes
=== RUN   TestBytes/nothing
=== RUN   TestBytes/last_one_in_bytes
=== RUN   TestBytes/first_one_in_KB
=== RUN   TestBytes/with_a_fraction
=== RUN   TestBytes/almost_one_MB
=== RUN   TestBytes/one_GB
=== RUN   TestBytes/the_biggest_number
--- PASS: TestBytes (0.00s)
    --- PASS: TestBytes/nothing (0.00s)
    --- PASS: TestBytes/last_one_in_bytes (0.00s)
    --- PASS: TestBytes/first_one_in_KB (0.00s)
    --- PASS: TestBytes/with_a_fraction (0.00s)
    --- PASS: TestBytes/almost_one_MB (0.00s)
    --- PASS: TestBytes/one_GB (0.00s)
    --- PASS: TestBytes/the_biggest_number (0.00s)
PASS
ok  	example.com/human	0.003s
```

`t.Run` makes a **subtest** with its own name. If one fails, the others still run. A new case is one new line, so you really write it.

Look at the cases. Most of them lie at a **border**: the last one here, the first one there. Mistakes live at borders. Ask for each function: what about nothing, one, the biggest, a negative one, an empty text?

(8192 PB would be 8 EB. Our function ends at `PB`, and the test says so honestly.)

### `Errorf` or `Fatalf`?

| Call | Effect |
| --- | --- |
| `t.Errorf(...)` | The test has failed, but it goes on |
| `t.Fatalf(...)` | The test has failed and ends **here** |
| `t.Logf(...)` | A note, visible only on a failure or with `-v` |
| `t.Skipf(...)` | "I can't be run here", with the reason |

**`Fatalf` only in the test itself.** It ends the goroutine that calls it. If you have started one of your own ([Goroutines](/programming/go/20-goroutines/)) and call `t.Fatalf` there, only this one ends, and the test goes on or hangs. `go vet` notices it. In there, use `t.Errorf` and `return`, and let the test wait.

Without the `f` (`t.Error`, `t.Fatal`, `t.Log`), they print the values like `Println`, without a pattern.

Take `Fatalf` if the rest makes no sense: when a file could not be opened, or when a pointer is `nil`. In all other cases take `Errorf`, because then you see all mistakes at once.

### Testing errors

Test the bad ways too. There are usually more of them:

```bash
mkdir -p ~/code/port && cd ~/code/port
go mod init example.com/port
cat > port.go <<'END'
// Package port reads port numbers.
package port

import (
	"errors"
	"fmt"
	"strconv"
)

// ErrRange means that the number is no valid port.
var ErrRange = errors.New("must be between 1 and 65535")

// Parse reads a port number.
func Parse(s string) (int, error) {
	n, err := strconv.Atoi(s)
	if err != nil {
		return 0, fmt.Errorf("parse port: %w", err)
	}
	if n < 1 || n > 65535 {
		return 0, fmt.Errorf("parse port %d: %w", n, ErrRange)
	}
	return n, nil
}
END
cat > port_test.go <<'END'
package port

import (
	"errors"
	"strconv"
	"testing"
)

func TestParse(t *testing.T) {
	tests := []struct {
		in      string
		want    int
		wantErr error
	}{
		{"80", 80, nil},
		{"65535", 65535, nil},
		{"65536", 0, ErrRange},
		{"0", 0, ErrRange},
		{"-1", 0, ErrRange},
		{"", 0, strconv.ErrSyntax},
		{"80a", 0, strconv.ErrSyntax},
	}
	for _, tt := range tests {
		got, err := Parse(tt.in)
		if got != tt.want || !errors.Is(err, tt.wantErr) {
			t.Errorf("Parse(%q) = %d, %v; want %d, %v", tt.in, got, err, tt.want, tt.wantErr)
		}
	}
}
END
go test
```

```text title="Example run"
go: creating new go.mod: module example.com/port
PASS
ok  	example.com/port	0.002s
```

`errors.Is(nil, nil)` is true, so one line is enough for good and bad cases. Do not compare the text of an error. A better wording would then break the test.

### Compare big things

With `==`, you can't compare slices and maps. Use `slices.Equal` and `maps.Equal`. For structs with all kinds of things inside, there is `reflect.DeepEqual`, but it only says "different", and not where. The module `github.com/google/go-cmp/cmp` shows a real difference, line by line: `if d := cmp.Diff(want, got); d != "" { t.Error(d) }`. It is one of the few foreign modules that nearly everybody uses.

In many projects, you will also meet **`testify`**. `require.Equal(t, want, got)` stops the test if it fails (like `Fatal`), `assert.Equal(t, want, got)` goes on (like `Error`), and both print the difference. It reads nicely. The price: a dependency, a second style beside the normal one, and `Equal` takes `any`. So if you compare an `int` with an `int64`, the compiler says nothing, and the test fails with a strange message.

### Help with files: `TempDir` and `Cleanup`

A test must leave nothing behind and must not depend on anything. `t.TempDir()` makes a fresh directory and deletes it after the test. `t.Cleanup(f)` calls `f` at the end, like `defer`, but it works from a helper too:

```bash
mkdir -p ~/code/conf && cd ~/code/conf
go mod init example.com/conf
cat > conf.go <<'END'
// Package conf reads settings.
package conf

import (
	"fmt"
	"os"
	"strings"
)

// Load reads a file with lines such as "name = value".
func Load(name string) (map[string]string, error) {
	data, err := os.ReadFile(name)
	if err != nil {
		return nil, err
	}
	out := map[string]string{}
	for line := range strings.Lines(string(data)) {
		if strings.TrimSpace(line) == "" {
			continue
		}
		k, v, ok := strings.Cut(line, "=")
		if !ok {
			return nil, fmt.Errorf("%s: want name = value, got %q", name, line)
		}
		out[strings.TrimSpace(k)] = strings.TrimSpace(v)
	}
	return out, nil
}
END
cat > conf_test.go <<'END'
package conf

import (
	"errors"
	"io/fs"
	"maps"
	"os"
	"path/filepath"
	"testing"
)

func writeFile(t *testing.T, text string) string {
	t.Helper()
	name := filepath.Join(t.TempDir(), "shop.conf") // puts a / between the parts
	if err := os.WriteFile(name, []byte(text), 0o600); err != nil {
		t.Fatal(err)
	}
	return name
}

func TestLoad(t *testing.T) {
	got, err := Load(writeFile(t, "port = 80\n\nname=shop"))
	if err != nil {
		t.Fatalf("Load: %v", err)
	}
	want := map[string]string{"port": "80", "name": "shop"}
	if !maps.Equal(got, want) {
		t.Errorf("Load = %v, want %v", got, want)
	}
}

func TestLoadErrors(t *testing.T) {
	if _, err := Load(writeFile(t, "port 80")); err == nil {
		t.Error("a line without = was accepted")
	}
	if _, err := Load(filepath.Join(t.TempDir(), "missing")); !errors.Is(err, fs.ErrNotExist) {
		t.Errorf("missing file: got %v, want ErrNotExist", err)
	}
}
END
go test
```

```text title="Example run"
go: creating new go.mod: module example.com/conf
PASS
ok  	example.com/conf	0.003s
```

**`t.Helper()`** says: "I am only a helper. If something fails, show the line that called me." Without it, all errors point into `writeFile`, and you do not know which test it was.

More of this kind: `t.Setenv("PORT", "80")` sets an environment variable for one test, `t.Chdir(dir)` changes the directory for one test, and `t.Context()` gives a [context](/programming/go/23-context/) that ends with the test. (Exactly: just **before** the `t.Cleanup` functions run. So for cleaning up, for example deleting a table, you need a fresh `context.Background()` with a time limit. Several cleanups run in reverse order, the last one first.)

**Once for all tests of a package:** `TestMain`. If it exists, `go test` calls only this function, and you decide what happens before and after:

```bash
mkdir -p ~/code/once && cd ~/code/once
go mod init example.com/once 2> /dev/null
cat > once_test.go <<'END'
package once

import (
	"fmt"
	"os"
	"testing"
)

func TestMain(m *testing.M) {
	fmt.Println("start the test database")
	code := m.Run() // runs all tests, also the parallel ones
	fmt.Println("stop the test database")
	os.Exit(code)
}

func TestA(t *testing.T) { fmt.Println("A") }
func TestB(t *testing.T) { fmt.Println("B") }
END
go test -v | grep -v '^='
```

```text title="Example run"
start the test database
A
--- PASS: TestA (0.00s)
B
--- PASS: TestB (0.00s)
PASS
stop the test database
ok  	example.com/once	0.002s
```

`os.Exit` runs no `defer`, so clean up **before** it. Use this only for things that are really expensive to start. For everything else, `t.Cleanup` is better, because each test stands on its own feet.

### Test from outside or from inside?

- `package human` in the test file: it sees everything, private names too.
- `package human_test`: it sees only what everybody sees. You must import your own package.

Prefer to test from **outside**, through the public functions. Then you can rebuild the inside, and the tests stay valid. Test a private function directly if it is difficult and has many cases.

### Output and whole programs

In the disk report, `run` got its arguments and two writers. Now it pays off. No program has to be started:

```go norun
func TestRunNotADirectory(t *testing.T) {
	var out, errOut strings.Builder
	err := run([]string{"/etc/passwd"}, &out, &errOut)
	if err == nil {
		t.Fatal("a file was accepted as a directory")
	}
	if out.Len() > 0 {
		t.Errorf("printed %q, want nothing", out.String())
	}
}
```

For long outputs, there are **golden files**. The right output lies in a file, and the test compares with it. If the output changes on purpose, you don't type it: the test writes the file anew when you call it with an option of your own. A test file can have options like any program:

```bash
mkdir -p ~/code/golden && cd ~/code/golden
go mod init example.com/golden
cat > report.go <<'END'
package golden

import "fmt"

func Report() string { return fmt.Sprintf("latte %5d\ntea   %5d\n", 12, 7) }
END
cat > report_test.go <<'END'
package golden

import (
	"flag"
	"os"
	"testing"
)

var update = flag.Bool("update", false, "write the golden file anew")

func TestReport(t *testing.T) {
	const file = "testdata/report.golden"
	got := Report()
	if *update {
		if err := os.WriteFile(file, []byte(got), 0o644); err != nil {
			t.Fatal(err)
		}
	}
	want, err := os.ReadFile(file)
	if err != nil {
		t.Fatal(err)
	}
	if got != string(want) {
		t.Errorf("got:\n%swant:\n%s", got, want)
	}
}
END
mkdir -p testdata
go test -update > /dev/null && cat testdata/report.golden
sed -i 's/12, 7/12, 8/' report.go
go test | head -8
```

```text title="Example run"
go: creating new go.mod: module example.com/golden
latte    12
tea       7
--- FAIL: TestReport (0.00s)
    report_test.go:24: got:
        latte    12
        tea       8
        want:
        latte    12
        tea       7
FAIL
```

The first call wrote the file. Then the report changed, and the test shows both versions. If the new one is right, call `go test -update` again, and look at the change in `git diff` before you commit it. Go ignores directories called `testdata` when it builds. And why is it found with such a short path? `go test` runs the tests of each package **in the directory of this package**, wherever you call it from.

### Examples: documentation that is tested

```bash
cd ~/code/human
cat > example_test.go <<'END'
package human_test

import (
	"fmt"

	"example.com/human"
)

func ExampleBytes() {
	fmt.Println(human.Bytes(1500))
	fmt.Println(human.Bytes(3 << 20))
	// Output:
	// 1.5 KB
	// 3.0 MB
}
END
go test -run Example -v
```

```text title="Example run"
=== RUN   ExampleBytes
--- PASS: ExampleBytes (0.00s)
PASS
ok  	example.com/human	0.002s
```

The comment `// Output:` is compared with the real output. The example also appears in the documentation of the package. So it can never become wrong without somebody noticing. (Without this comment, the example is only compiled and never run.)

### Run what you need

| Command | Effect |
| --- | --- |
| `go test ./...` | all packages of the module |
| `go test -run TestBytes/almost` | only tests that fit the pattern, a `/` separates the subtests |
| `go test -v` | shows each test |
| `go test -count=1` | really run it, without the memory of the last run |
| `go test -count=100` | a hundred times, to find unreliable ones |
| `go test -failfast` | stop at the first failure |
| `go test -short` | leave out slow ones, if the test asks for `testing.Short()` |
| `go test -race` | looks for [data races](/programming/go/22-shared-memory/) |
| `go test -shuffle=on` | random order, to find tests that depend on each other |
| `go test -timeout 30s` | stop after 30 seconds, default is 10 minutes |

```bash
go test ./...
go test ./...
```

```text title="Example run"
ok  	example.com/human	0.002s
ok  	example.com/human	(cached)
```

**`(cached)`** means: nothing has changed since the last successful run, so Go shows the old result. Changed code, changed files that the test has read, and changed environment variables all count.

### Coverage: what was never touched?

```bash
cd ~/code/port
go test -cover
cat > port_test.go <<'END'
package port

import "testing"

func TestParse(t *testing.T) {
	if got, _ := Parse("80"); got != 80 {
		t.Errorf("Parse(80) = %d", got)
	}
}
END
go test -coverprofile=/tmp/c.out
go tool cover -func=/tmp/c.out
```

```text title="Example run"
PASS
coverage: 100.0% of statements
ok  	example.com/port	0.008s
PASS
coverage: 66.7% of statements
ok  	example.com/port	0.002s
example.com/port/port.go:14:	Parse		66.7%
total:				(statements)	66.7%
```

With the full table, every line was used: 100 percent. With only one case, 67 percent: the two ways into an error have never run. `go tool cover -html=/tmp/c.out` shows it in the browser, green and red.

```guess
? 100 percent coverage. Is the program free of mistakes?
- Yes, everything was tested
+ No
! Coverage says only that a line **has run**. Not that somebody looked at the result. A test without any `if` can reach 100 percent. Use the number the other way round: red lines were certainly **not** tested. Is there something important among them?
```

One more trap with several packages: `go test -cover ./...` counts for each package only what its **own** tests have run. If your tests for `shop` run through half of `price`, `price` still shows 0 percent. `go test -coverpkg=./... ./...` counts everything together.

### Several tests at once

`t.Parallel()` at the beginning of a test says: "I can run at the same time as others." This saves time if tests wait, for example for a network. But then they must not share anything: no fixed port, no common file, no global variable. `t.Setenv` and `t.Parallel` together are refused.

Two traps. A subtest with `t.Parallel()` waits until the function around it has **returned**. So a `defer server.Close()` out there closes the server before the subtests have even begun. Use `t.Cleanup(server.Close)`: this runs when all of them have finished.

And `go test ./...` tests **several packages at the same time**, even without `t.Parallel()`. If two of them use the same database or port, they disturb each other. `go test -p 1 ./...` takes one after the other. (Each package becomes a program of its own. So they share no Go variables, only things outside: ports, files, databases. `-p` says how many of these programs run at once, `-parallel` how many `t.Parallel` tests within one.)

### Tests with time

A test that sleeps is slow and unreliable. You know the first way: hand in the clock, as in the [cache](/programming/go/12-generics/#worked-example-a-cache-that-forgets). For programs with goroutines and timers, there is `testing/synctest`: a bubble in which time jumps ahead as soon as everybody is waiting. An hour takes a millisecond. It comes in the lesson on [concurrency faults](/programming/go/25-concurrency-faults/).

### Unreliable tests

A test that fails one time in twenty is worse than none. After two weeks, everybody presses "run again" without looking. The usual reasons:

- **Order of a map.** Sort first.
- **Time:** `time.Sleep(100 * time.Millisecond)` and the hope that it is enough.
- **Fixed ports, fixed file names**, two tests at once.
- **Tests that depend on each other.** `-shuffle=on` finds them.
- **The real network.** Use a fake.

Find it with `go test -run NAME -count=200`. Repair it the same day, or delete it.

## Worked example: the discount that was too good

Mira reports: "A guest had 11 percent discount and paid nothing at all." We have a function `Discount(cents, percent int) int`.

**Step 1: write a test that shows the mistake. Before you repair anything.**

```bash
mkdir -p ~/code/discount && cd ~/code/discount
go mod init example.com/discount
cat > discount.go <<'END'
package discount

// Discount returns the price after taking off percent.
func Discount(cents, percent int) int {
	return cents * (1 - percent/100)
}
END
cat > discount_test.go <<'END'
package discount

import "testing"

func TestDiscount(t *testing.T) {
	tests := []struct {
		name           string
		cents, percent int
		want           int
	}{
		{"report of Mira", 1000, 11, 890},
		{"nothing off", 1000, 0, 1000},
		{"everything off", 1000, 100, 0},
		{"round down for us", 333, 50, 167},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			if got := Discount(tt.cents, tt.percent); got != tt.want {
				t.Errorf("Discount(%d, %d) = %d, want %d", tt.cents, tt.percent, got, tt.want)
			}
		})
	}
}
END
go test
```

```text title="Example run"
go: creating new go.mod: module example.com/discount
--- FAIL: TestDiscount (0.00s)
    --- FAIL: TestDiscount/report_of_Mira (0.00s)
        discount_test.go:19: Discount(1000, 11) = 1000, want 890
    --- FAIL: TestDiscount/round_down_for_us (0.00s)
        discount_test.go:19: Discount(333, 50) = 333, want 167
FAIL
exit status 1
FAIL	example.com/discount	0.010s
```

**Step 2: compare with the report.** Mira said "paid nothing", the test says 1000. So the guest paid too **much**, and Mira told it the wrong way round. You learn this from the test before you have repaired something that was not broken.

**Step 3: repair.** `11/100` is 0 for whole numbers ([lesson 2](/programming/go/02-values-and-types/)). So nothing is ever taken off:

```bash
sed -i 's|return cents \* .*|return cents - cents*percent/100|' discount.go
go test
```

```text title="Example run"
PASS
ok  	example.com/discount	0.005s
```

**Step 4:** the test stays, forever. The same mistake can never come back unnoticed. It is called a **regression test**. Each bug that you repair should leave one behind.

## Demo lab: test the disk report

Time: 40 minutes. You test the package `scan` with a real tree in a temporary directory.

1. Go into the project of the last lesson and write a helper that makes files:

   (New in it: `os.MkdirAll` makes a directory with all above it. `bytes.Repeat(b, n)` repeats bytes n times. `os.Link(old, new)` makes a hard link. `os.Truncate(name, size)` sets the size without writing anything, so a hole appears.)

   ```bash norun
   cd ~/code/dr
   cat > scan/scan_test.go <<'END'
   package scan

   import (
   	"bytes"
   	"os"
   	"path/filepath"
   	"testing"
   )

   func write(t *testing.T, name string, kb int) string {
   	t.Helper()
   	if err := os.MkdirAll(filepath.Dir(name), 0o755); err != nil {
   		t.Fatal(err)
   	}
   	if err := os.WriteFile(name, bytes.Repeat([]byte("x"), kb*1024), 0o600); err != nil {
   		t.Fatal(err)
   	}
   	return name
   }

   func size(r *Report, dir string) int64 {
   	for _, e := range r.Dirs {
   		if e.Path == dir {
   			return e.Bytes
   		}
   	}
   	return -1
   }

   func TestDir(t *testing.T) {
   	root := t.TempDir()
   	big := write(t, filepath.Join(root, "a", "deep", "big"), 400)
   	write(t, filepath.Join(root, "small"), 40)

   	before, err := Dir(root, 1)
   	if err != nil {
   		t.Fatal(err)
   	}
   	if len(before.Top) != 1 || before.Top[0].Path != big {
   		t.Errorf("Top = %v, want only %s", before.Top, big)
   	}
   	if got := size(before, filepath.Join(root, "a")); got < 400*1024 {
   		t.Errorf("a has %d bytes, want at least 400 KB from below", got)
   	}

   	// A hard link and a sparse file must not change the total.
   	if err := os.Link(big, filepath.Join(root, "link")); err != nil {
   		t.Fatal(err)
   	}
   	holes := write(t, filepath.Join(root, "holes"), 0)
   	if err := os.Truncate(holes, 1<<30); err != nil {
   		t.Fatal(err)
   	}
   	after, err := Dir(root, 1)
   	if err != nil {
   		t.Fatal(err)
   	}
   	if after.Total != before.Total {
   		t.Errorf("total changed from %d to %d", before.Total, after.Total)
   	}
   	if after.Files != 4 {
   		t.Errorf("Files = %d, want 4", after.Files)
   	}
   }

   func TestDirMissing(t *testing.T) {
   	if _, err := Dir(filepath.Join(t.TempDir(), "no"), 1); err == nil {
   		t.Error("a missing directory was accepted")
   	}
   }
   END
   go test ./scan
   ```

2. Now **break the code on purpose**. Change `st.Blocks * 512` into `info.Size()` and run the tests. They must fail. Change it back. Do the same with the line `if st.Nlink > 1 && seen[id]`. A test that you have never seen failing proves nothing.

3. Look at the coverage: `go test -cover ./scan`. Which lines are missing? Write a test for "root is a file".

## Exercises

**Recall**

1. What are the three rules by which Go finds a test?
2. What is the difference between `t.Errorf` and `t.Fatalf`?
3. What does `t.Helper()` do?

**Apply**

4. Write a table test for a function `IsLeap(year int) bool` (leap years: divisible by 4, but not by 100, except by 400). Which cases do you need at least?
5. Write the test and the fake for `restock` from the lesson on [interfaces](/programming/go/10-interfaces/#a-fake-for-tests).
6. Write an `Example` for a function of yours. Then change the comment and watch it fail.

**Troubleshoot**

7. `testing: warning: no tests to run`. Name three possible reasons.
8. A test is green alone and red together with others. What do you suspect?
9. The test fails in CI and never on your laptop. Name three differences to look at.

**Design**

10. A function calls `time.Now()` in the middle. How do you make it testable?
11. Your boss wants 100 percent coverage. What do you say?
12. What do you test in a function that only passes on three calls to other functions?

<details>
<summary>Solutions</summary>

1. File `..._test.go`, function `Test...` with no small letter directly after it, parameter `t *testing.T`.
2. `Errorf` notes the failure and goes on, `Fatalf` ends this test.
3. In messages, the line of the caller is shown and not the line in the helper.
4. 2024 yes (by 4), 2023 no, 1900 no (by 100), 2000 yes (by 400). Each rule needs a case for it and one against it.
5. `f := &fakeSupplier{}`, `err := restock(f, 5)`, then check `err == nil` and `slices.Equal(f.calls, []string{"beans:15"})`. Then the cases "enough in stock" (no call) and "supplier has an error" (it is returned).
6. The failure shows `got:` and `want:` with both outputs.
7. The function is called `testX` with a small t, the pattern after `-run` fits nothing, or the `_test.go` file contains no `Test` function at all. (Related, but with other messages: without a file ending in `_test.go`, you see `[no test files]`. And `Testx` is refused with `malformed name`.)
8. They share something: a global variable, a file, a port, an environment variable. `go test -shuffle=on` helps to find it.
9. Slower machine with fewer cores (time), other files or variables, another user or time zone, no network, other order.
10. Hand in the time as a parameter, or a function `now func() time.Time` as a field.
11. The last 10 percent cost a lot and are often lines that cannot fail. It is better to test the dangerous parts well. A good question is: which red lines would hurt?
12. Perhaps nothing by itself. Test the way through it from outside, with real parts, or with one fake for the part that talks to the world.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run `bash ~/learn/labs/programming/go/16-testing/break.sh`. It makes `~/code/broken16`. Start it with `go test`.

**What Lena reports:** "All tests are green! And still, the split of a bill is wrong. 10.00 for three guests gives 3.33 three times. One cent is missing in the till each time."

Find out why the tests see nothing. Repair the **tests** first, so that they fail. Then repair the code.

<details>
<summary>Solution</summary>

1. `testSplit` begins with a small letter. Go never runs it. Rename it to `TestSplit`.
2. In `TestSum`, the loop has `continue` where it should report: the comparison is there, but nothing calls `t.Errorf`. Write `t.Errorf("Split(%d, %d) = %v, sum %d", ...)`.
3. Now both fail. Repair `Split`: give the rest, one cent each, to the first guests: `part := cents / guests`, `rest := cents % guests`, and `if i < rest { out[i]++ }`.

Result: `[334 333 333]`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? How must the name of a test file end? Type it.
= _test.go
! Such files are not part of the finished program.

? Which function is found as a test?
- `func testBytes(t *testing.T)`
+ `func TestBytes(t *testing.T)`
- `func BytesTest(t *testing.T)`
! `Test`, and after it no small letter.

? A file could not be opened, and the rest of the test makes no sense. What do you call?
- `t.Errorf`
+ `t.Fatalf`
- `t.Logf`
! It ends this test at once.

? What is a table test?
+ One loop over a list of cases
- A test for a database
- A test that prints a table
! A new case is one new line.

? Which method gives you a directory that is deleted after the test? Type it with `t.`
= t.TempDir()
= t.TempDir
! Each call makes a new one.

? What does `(cached)` mean?
- The test was left out
+ Nothing has changed since the last good run, so the old result is shown
- The test runs in memory
! `-count=1` forces a real run.

? 100 percent coverage means:
+ Each line has run at least once
- There are no mistakes
- Each result was checked
! It says nothing about whether somebody looked at the result.

? You found a bug. What is the best first step?
- Repair it at once
+ Write a test that shows it
- Delete the function
! Then you see it fail, and later see it pass.

? Which option repeats a test 200 times? Type it.
= -count=200
! Good for finding unreliable tests.

? Why is `package human_test` often better?
+ It tests only what others can use, so the inside can change
- It is faster
- It can see private names
! From outside, you test the promise and not the way.
```

## Common mistakes

- **Never having seen the test fail.** Break the code once, on purpose.
- **Testing the same as the code does:** `want := cents - cents*percent/100`. Then both are wrong together. Write the number.
- **Messages such as `wrong result`.** Which one, for what, instead of what?
- **Sleeping and hoping.**
- **Mocks for everything.** Then you test your mocks: they fix which calls come in which order, and break at every rebuild. They are right where the call itself is the result: "the card is charged exactly once". Use real parts where they are fast.
- **Only good cases.**

## In production

- **CI** runs `go vet ./... && go test -race ./...` for each change. No green, no merge. If it gets slow: keep the cache of Go between the runs, then unchanged packages say `(cached)`, and let `go test -json ./...` show you the slowest tests.
- **Integration tests** with a real database lie in files with `//go:build integration` in the first line, and run with `go test -tags integration`.
- **The first minutes after a release** are a test too: does the error rate rise? If so, go back.

## The same idea in other languages

- **[Python](/programming/python/18-testing/):** `pytest` with `assert` and `@pytest.mark.parametrize`, which is the table. Fixtures play the role of helpers with `Cleanup`.
- **[Rust](/programming/rust/24-testing/):** `#[test]` functions lie in the same file, and examples in the documentation are tested too.
- **Java:** JUnit with annotations and many libraries around it. Go needs only `if`.

## Oral questions

1. *What does a good unit test look like?* Strong answer: arrange, act, assert, clear message, independent, fast, seen failing. ([Mental model](#mental-model))
2. *What are table tests, and why does everybody in Go use them?* Strong answer: cases as data, `t.Run`, a new case is cheap, borders. ([Table tests](#table-tests-many-cases-one-loop))
3. *What does coverage say, and what not?* Strong answer: lines that ran, not checked results, use it for finding gaps. ([Coverage](#coverage-what-was-never-touched))
4. *A test fails sometimes. How do you go on?* Strong answer: `-count`, `-race`, `-shuffle`, usual reasons, repair or delete. ([Unreliable tests](#unreliable-tests))
5. *How do you test code that depends on time, files or a network?* Strong answer: clock as a parameter, `TempDir`, interface with a fake. ([Help with files](#help-with-files-tempdir-and-cleanup))

## Cheat sheet

| Task | Code or command |
| --- | --- |
| Test | `func TestX(t *testing.T) { if got != want { t.Errorf(...) } }` |
| Subtest | `t.Run(name, func(t *testing.T) { ... })` |
| Helper | `t.Helper()` as the first line |
| Clean up | `t.Cleanup(func() { ... })`, `t.TempDir()` |
| Environment | `t.Setenv(k, v)`, `t.Chdir(dir)` |
| Example | `func ExampleX() { ... // Output: ... }` |
| All | `go test ./...` |
| One | `go test -run 'TestX/case' -v` |
| Unreliable? | `go test -count=200 -race -shuffle=on` |
| Coverage | `go test -coverprofile=c.out && go tool cover -html=c.out` |

## Primary sources

- [Package `testing`](https://pkg.go.dev/testing)
- [Go wiki: table driven tests](https://go.dev/wiki/TableDrivenTests)
- [Go wiki: test comments](https://go.dev/wiki/TestComments)
- [The cover story](https://go.dev/blog/cover)

```next
The list hangs on the kitchen wall. Lena changes the rounding again, and a second later, she knows that it was a bad idea.
But you only test the cases that you can think of. What about those that nobody thinks of? There is a tool that invents millions of inputs, and it is mean. And while we are at it: is your function fast, or do you only believe it?
/programming/go/17-benchmarks-and-fuzzing/ | Benchmarks and fuzzing
```
