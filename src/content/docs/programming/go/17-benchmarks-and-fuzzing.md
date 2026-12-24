---
title: Benchmarks and fuzzing
description: Measure how fast code is and how much memory it needs, compare honestly with benchstat, and let the fuzzer invent the inputs that break your program.
sidebar:
  label: Benchmarks and fuzzing
  order: 17
---

*Tested with Go 1.27.5 on Linux (x86-64). Time: about 2 hours with the exercises.*

```story
Two problems on one morning. The menu page is slow, and you have a feeling: "It must be the part that joins the texts." You rewrite it for two hours. It is as slow as before.
And at 11:20, the order service crashes. The log shows the last order: a name with 40,000 times the letter `ö`. Who writes such a thing? "A child with a tablet," says Lena.
Feelings are bad at measuring. And people are bad at being as strange as a child with a tablet. For both, Go has a machine.
```

```guess
? You build a text from 1000 parts with `s += part`. How much memory does it need altogether, if each part has 10 bytes?
- 10,000 bytes
- About 20,000 bytes
+ About 5,000,000 bytes
! Each `+=` makes a **new** text and copies everything so far. 10, 20, 30 ... 10,000 bytes, added up. Nobody sees this in the code. One line of measurement shows it.
```

## The basics first

### Measuring

A **benchmark** is a function that calls your code so often that the time can be measured. It lies in the `_test.go` file, begins with `Benchmark`, and gets `b *testing.B`:

```bash
mkdir -p ~/code/join && cd ~/code/join
go mod init example.com/join
cat > join.go <<'END'
// Package join puts texts together in several ways.
package join

import "strings"

func Plus(parts []string) string {
	s := ""
	for _, p := range parts {
		s += p
	}
	return s
}

func Builder(parts []string) string {
	var b strings.Builder
	for _, p := range parts {
		b.WriteString(p)
	}
	return b.String()
}

func Library(parts []string) string { return strings.Join(parts, "") }
END
cat > join_test.go <<'END'
package join

import (
	"slices"
	"testing"
)

var parts = slices.Repeat([]string{"0123456789"}, 1000)

func BenchmarkPlus(b *testing.B) {
	for b.Loop() {
		Plus(parts)
	}
}

func BenchmarkBuilder(b *testing.B) {
	for b.Loop() {
		Builder(parts)
	}
}

func BenchmarkLibrary(b *testing.B) {
	for b.Loop() {
		Library(parts)
	}
}
END
go test -bench=. -benchmem
```

```text title="Example run"
go: creating new go.mod: module example.com/join
goos: linux
goarch: amd64
pkg: example.com/join
cpu: Intel(R) Xeon(R) Processor @ 2.10GHz
BenchmarkPlus-4      	     463	   2561083 ns/op	 5320823 B/op	     999 allocs/op
BenchmarkBuilder-4   	   41448	     32032 ns/op	   46576 B/op	      15 allocs/op
BenchmarkLibrary-4   	  114496	     18380 ns/op	   10240 B/op	       1 allocs/op
PASS
ok  	example.com/join	4.670s
```

The value of `-bench` is a pattern for the names, and `.` fits all of them. `-benchmem` adds the last two columns, about memory. The first lines say where it was measured: system, processor type, package, processor.

Read one line from left to right:

| Column | Meaning |
| --- | --- |
| `BenchmarkPlus-4` | The name, and how many processor cores Go may use |
| first number | How many times the loop has run. Go chooses it, so that it takes about one second |
| `ns/op` | Nanoseconds for one round. 1000 ns are a microsecond |
| `B/op` | Bytes of new memory for one round |
| `allocs/op` | How many times new memory was asked for |

Why not simply `time.Now()` before and `time.Since` after it? For something that takes a millisecond or more, that's fine. But if a call takes 20 ns, looking at the clock takes as long as the call itself, and the first call is always slow, because nothing is in the cache yet. The benchmark spreads all this over a million rounds.

The feeling is now a number. `Plus` needs more than five **million** bytes for a text with 10,000. `Library` asks for memory only once, because `strings.Join` first counts and then copies.

### Inventing

**Fuzzing** means: the machine invents inputs, looks which ones reach new places in your code, and changes these further. You don't say what comes out. You say what must **always** be true:

```bash
mkdir -p ~/code/short && cd ~/code/short
go mod init example.com/short
cat > short.go <<'END'
// Package short cuts texts for the small display.
package short

// Cut returns at most n letters of s, with a dot at the end if something is missing.
func Cut(s string, n int) string {
	if len(s) <= n {
		return s
	}
	return s[:n-1] + "."
}
END
cat > short_test.go <<'END'
package short

import (
	"testing"
	"unicode/utf8"
)

func FuzzCut(f *testing.F) {
	f.Add("latte macchiato", 6)
	f.Add("tea", 10)
	f.Fuzz(func(t *testing.T, s string, n int) {
		if !utf8.ValidString(s) || n < 0 {
			return
		}
		got := Cut(s, n)
		if !utf8.ValidString(got) {
			t.Errorf("Cut(%q, %d) = %q: broken letter", s, n, got)
		}
	})
}
END
go test
go test -fuzz=FuzzCut -fuzztime=20s 2>&1 | grep -E "^fuzz|FAIL|panic: r|short.go|Failing|run="
```

```text title="Example run"
go: creating new go.mod: module example.com/short
PASS
ok  	example.com/short	0.003s
fuzz: elapsed: 0s, gathering baseline coverage: 0/31 completed
fuzz: elapsed: 0s, gathering baseline coverage: 31/31 completed, now fuzzing with 4 workers
fuzz: minimizing 66-byte failing input file
fuzz: elapsed: 0s, minimizing
--- FAIL: FuzzCut (0.11s)
    --- FAIL: FuzzCut (0.00s)
        testing.go:2078: panic: runtime error: slice bounds out of range [:-1]
            	/home/mira/code/short/short.go:9
    Failing input written to testdata/fuzz/FuzzCut/c67a4c431a76e31d
    go test -run=FuzzCut/c67a4c431a76e31d
FAIL
FAIL	example.com/short	0.108s
```

`minimizing` means: the first find was 66 bytes long, and the machine looks for a shorter one that breaks it too. `testing.go:2078` is the place in Go's own test package that caught the panic. Your place stands below it.

With your two examples, everything was fine. Then the machine needed a moment and brought an input that breaks it: the program crashes. The child with the tablet has a competitor.

(`grep` keeps only the interesting lines. Without it, you also see the whole [stack trace](/programming/go/01-first-program/).)

:::tip[First visit?]
Run both examples and look at the results. Then read [Measure honestly](#measure-honestly). Benchmarks without it are worse than none, because they look like the truth.
:::

## Why this matters

Without numbers, people make code faster that takes one percent of the time, and make it harder to read. With numbers, you often change **one** line.

And fuzzing: since 2016, Google's service OSS-Fuzz has tested open source software day and night. It has found many thousands of mistakes and security holes, in code that experts had read for years. A program that reads data from strangers and was never fuzzed has not met its first real guest yet.

## Objectives

After this page you can:

- write benchmarks and explain each number in the output
- compare two versions with `benchstat`, and see if the difference is real
- avoid the four classic measuring mistakes
- find rules that must always be true, and write a fuzz test for them
- work with what the fuzzer has found

## Prerequisites

- [Testing](/programming/go/16-testing/)
- [Strings](/programming/go/07-strings/): bytes and letters

## Mental model

```mermaid
flowchart LR
  S["start inputs: f.Add"] --> M["change something: a letter, a number, a cut"]
  M --> R["run your code"]
  R -->|"new way through the code"| K["keep this input"] --> M
  R -->|"nothing new"| M
  R -->|"rule broken or panic"| F["make it smaller, save it in testdata, report"]
```

The fuzzer is not throwing dice blindly. The compiler has put a counter at each fork of your code. If an input reaches a new place, it is interesting, and the next ones are built from it. So it finds its way deeper and deeper.

## In depth

### `b.Loop()` and the old way

`for b.Loop()` exists since Go 1.24. In older code, you find this:

```go norun
func BenchmarkOld(b *testing.B) {
	data := prepare()
	b.ResetTimer()
	for i := 0; i < b.N; i++ {
		work(data)
	}
}
```

Three things are better with `b.Loop()`:

- What stands **before** the loop is not measured. You need no `ResetTimer`.
- The function around the loop runs only once. In the old way, it runs several times with a growing `b.N`.
- The compiler must not throw your work away. In the old way, it could notice that nobody needs the result, and remove the call. Then you measured an empty loop: `0.25 ns/op`. If you ever see such a number, nothing was done.

### Sizes: subbenchmarks

"Fast" is not a number, it is a curve. How does the time grow when the input grows?

```bash
cd ~/code/join
cat > size_test.go <<'END'
package join

import (
	"fmt"
	"slices"
	"testing"
)

func BenchmarkPlusSize(b *testing.B) {
	for _, n := range []int{10, 100, 1000, 10000} {
		data := slices.Repeat([]string{"0123456789"}, n)
		b.Run(fmt.Sprint("n=", n), func(b *testing.B) {
			for b.Loop() {
				Plus(data)
			}
		})
	}
}
END
go test -bench=PlusSize -benchmem | grep n=
```

```text title="Example run"
BenchmarkPlusSize/n=10-4         	 1000000	      1224 ns/op	     600 B/op	       9 allocs/op
BenchmarkPlusSize/n=100-4        	   29176	     36678 ns/op	   53480 B/op	      99 allocs/op
BenchmarkPlusSize/n=1000-4       	     336	   4475589 ns/op	 5320821 B/op	     999 allocs/op
BenchmarkPlusSize/n=10000-4      	       4	 373233717 ns/op	530996916 B/op	   10012 allocs/op
```

From 1000 to 10,000 parts, the data grows 10 times, and the time much more. For a list with ten names, `+=` is perfectly fine. For a big export, it is a disaster. **Without a size, a statement about speed is worth nothing.** (If your function works on bytes, call `b.SetBytes(n)` at the beginning: then the table also shows MB per second.)

### Measure honestly

A computer is never quiet. The browser loads something, the processor gets warm and slows down. Run the same benchmark five times, and you get five numbers. So, two rules: **measure several times, and let a program judge.**

`benchstat` comes from the Go team:

```bash
go install golang.org/x/perf/cmd/benchstat@latest 2>/dev/null
cd ~/code/join
go test -bench='Plus$' -count=8 -benchtime=100ms -benchmem | sed 's/Plus/Join/' > old.txt
go test -bench='Builder$' -count=8 -benchtime=100ms -benchmem | sed 's/Builder/Join/' > new.txt
~/go/bin/benchstat old.txt new.txt
```

```text title="Example run"
goos: linux
goarch: amd64
pkg: example.com/join
cpu: Intel(R) Xeon(R) Processor @ 2.10GHz
       │    old.txt    │              new.txt               │
       │    sec/op     │   sec/op     vs base               │
Join-4   1793.40µ ± 7%   20.35µ ± 5%  -98.87% (p=0.000 n=8)

       │    old.txt     │               new.txt               │
       │      B/op      │     B/op      vs base               │
Join-4   5196.14Ki ± 0%   45.48Ki ± 0%  -99.12% (p=0.000 n=8)

       │   old.txt   │              new.txt              │
       │  allocs/op  │ allocs/op   vs base               │
Join-4   999.00 ± 0%   15.00 ± 0%  -98.50% (p=0.000 n=8)
```

(The `sed` gives both the same name, so that they can be compared. In real life, you run the same benchmark before and after your change.)

- **`Join-4`** is the name of the benchmark, with 4 processors. One row compares both files.
- **`5196.14Ki`** means 5196.14 × 1024 bytes.
- **`sec/op`**: the median, that is, the middle one of 8 measurements.
- **`± 5%`**: how much the measurements spread. If it says 20 percent or more, your computer was not quiet.
- **`vs base`**: the difference. **`p=0.000`** says how often one would see such a big difference by chance if both versions were equally fast: practically never. Under 0.05, the difference counts as real. Otherwise you see `~`: "no difference that I could prove".
- **`n=8`**: how many measurements. Take at least 8 or 10. With several benchmarks, there is a last line `geomean`, an average over all. Don't quote it as the gain of one of them.

```cards
clock | Quiet computer | Close the browser, plug in the laptop. Compare only numbers from the same machine and the same hour.
list | Realistic data | Real sizes, real mix. Not always the same text, or the processor learns it by heart.
question | Is the work really done? | Under 1 ns per round, nothing has happened.
star | Is it worth it? | From 50 ns to 25 ns sounds great. If it is called ten times per second, nobody will ever notice.
```

### Where is the time spent?

A benchmark says **how long**. **Where** is said by the profile: `go test -bench=Plus -cpuprofile=cpu.out`, then `go tool pprof -top cpu.out`. This gets its own lesson, [Profiling](/programming/go/38-profiling/). The order is always the same: first the profile, then the benchmark for the found place, then the change.

### What must always be true?

A fuzz test has no `want`, because nobody knows the input before. You need rules, called **properties** or **invariants**:

| Kind of rule | Example |
| --- | --- |
| It must not crash | A parser gets anything, and returns an error at worst |
| There and back | `Decode(Encode(x)) == x` |
| Something stays | Sorting does not change the number of elements |
| A limit | The result has at most `n` letters |
| Two ways, one result | The fast function and the simple, slow one say the same |

"There and back" is the best friend of all people who write formats.

### What has the fuzzer left behind?

```bash
cd ~/code/short
ls testdata/fuzz/FuzzCut
cat testdata/fuzz/FuzzCut/*
go test 2>&1 | head -4
```

```text title="Example run"
c67a4c431a76e31d
go test fuzz v1
string("0")
int(0)
--- FAIL: FuzzCut (0.00s)
    --- FAIL: FuzzCut/c67a4c431a76e31d (0.00s)
panic: runtime error: slice bounds out of range [:-1] [recovered, repanicked]
```

The input was saved as a small text file. From now on, **normal `go test` runs it too**. Commit it to Git. It is a regression test that wrote itself.

The first line is the version of the format, then there is one line for each parameter: a text with one letter, and `n = 0`. Then `n-1` is `-1`, and nobody can cut there.

The input is as small as possible. After the first hit, the fuzzer cuts away everything that is not needed for the failure.

Now repair it. If you repair only the 0, the fuzzer soon comes back with the next find: the cut goes through the middle of an `ö`, which has two bytes. So we cut letters and not bytes, and add a second rule to the test: never more than `n` letters.

```bash
cat > short.go <<'END'
// Package short cuts texts for the small display.
package short

// Cut returns at most n letters of s, with a dot at the end if something is missing.
func Cut(s string, n int) string {
	letters := []rune(s)
	if len(letters) <= n {
		return s
	}
	if n < 1 {
		return ""
	}
	return string(letters[:n-1]) + "."
}
END
cat > short_test.go <<'END'
package short

import (
	"testing"
	"unicode/utf8"
)

func FuzzCut(f *testing.F) {
	f.Add("latte macchiato", 6)
	f.Add("tea", 10)
	f.Fuzz(func(t *testing.T, s string, n int) {
		if !utf8.ValidString(s) {
			return
		}
		got := Cut(s, n)
		if !utf8.ValidString(got) {
			t.Errorf("Cut(%q, %d) = %q: broken letter", s, n, got)
		}
		if c := utf8.RuneCountInString(got); c > max(n, 0) {
			t.Errorf("Cut(%q, %d) = %q: %d letters", s, n, got, c)
		}
	})
}
END
go test && go test -fuzz=FuzzCut -fuzztime=10s -fuzzminimizetime=10x
```

```text title="Example run"
PASS
ok  	example.com/short	0.003s
fuzz: elapsed: 0s, gathering baseline coverage: 0/39 completed
fuzz: elapsed: 0s, gathering baseline coverage: 39/39 completed, now fuzzing with 4 workers
fuzz: elapsed: 3s, execs: 428088 (142683/sec), new interesting: 17 (total: 56)
fuzz: elapsed: 6s, execs: 960919 (177625/sec), new interesting: 21 (total: 60)
fuzz: elapsed: 9s, execs: 1453326 (164124/sec), new interesting: 21 (total: 60)
fuzz: elapsed: 10s, execs: 1599069 (138881/sec), new interesting: 21 (total: 60)
PASS
ok  	example.com/short	10.055s
```

Read the lines of the fuzzer:

- **`elapsed`**: how long it has been running.
- **`execs`**: how many inputs, and in brackets how many per second. Hundreds of thousands are normal for small functions.
- **`new interesting`**: how many inputs have reached a new place since the start, and the total number.
- **`gathering baseline coverage`**: at the beginning, all known inputs are run once.
- **`workers`**: how many processes work at the same time.
- **`-fuzzminimizetime=10x`**: make interesting inputs smaller with at most 10 tries each. Without it, the fuzzer may spend up to a minute on a single one, and you see `0/sec` during this time.

If `new interesting` stays the same for a long time, the fuzzer has probably seen everything it can reach.

### Rules for good fuzz tests

- **Fast.** No network, no disk. The more tries, the better.
- **No chance and no memory.** The same input must always give the same result. Otherwise a found input is worth nothing.
- **Only simple types** as parameters: texts, `[]byte`, numbers, `bool`. If you need a struct, build it from these.
- **Good start inputs.** For a parser, give it three valid ones. To invent valid JSON from nothing takes long.
- **Limit the size** if your code gets slow for giant inputs: `if len(s) > 1000 { return }`.
- `-fuzz` works for only one test in one package at a time.

Without `-fuzztime`, it runs until you press Ctrl+C.

## Worked example: a fast twin and a slow twin

The menu page counts for each request how many letters a text has without accents: "café" has 4 letters, 3 of them plain. The first version is simple. Somebody wrote a faster one. Is it really faster, and is it right?

**Step 1: put both next to each other.**

```bash
mkdir -p ~/code/twins && cd ~/code/twins
go mod init example.com/twins
cat > plain.go <<'END'
package twins

// Slow counts the letters from A to Z, in both sizes. It is easy to check.
func Slow(s string) int {
	n := 0
	for _, r := range s {
		if 'a' <= r && r <= 'z' || 'A' <= r && r <= 'Z' {
			n++
		}
	}
	return n
}

// Fast does the same with two tricks. They are explained below the output.
func Fast(s string) int {
	n := 0
	for i := 0; i < len(s); i++ {
		if c := (s[i] | 0x20) - 'a'; c < 25 {
			n++
		}
	}
	return n
}
END
cat > plain_test.go <<'END'
package twins

import (
	"strings"
	"testing"
)

func FuzzTwins(f *testing.F) {
	f.Add("café au lait")
	f.Fuzz(func(t *testing.T, s string) {
		if fast, slow := Fast(s), Slow(s); fast != slow {
			t.Errorf("%q: Fast says %d, Slow says %d", s, fast, slow)
		}
	})
}

var text = strings.Repeat("café au lait, 4.20 ", 50)

func BenchmarkSlow(b *testing.B) {
	for b.Loop() {
		Slow(text)
	}
}

func BenchmarkFast(b *testing.B) {
	for b.Loop() {
		Fast(text)
	}
}
END
go test -bench=. | grep ns/op
```

```text title="Example run"
go: creating new go.mod: module example.com/twins
BenchmarkSlow-4   	 1219014	       967.1 ns/op
BenchmarkFast-4   	 2294251	       497.3 ns/op
```

The two tricks of `Fast`, one step at a time:

1. `s[i] | 0x20` sets one bit. It is the only one in which `A` and `a` differ. So `L` becomes `l`, and `l` stays `l`.
2. `- 'a'` counts from `a`: `l` gives 11. And `4`? It lies before `a`, so the result would be negative. A byte can't be negative, it jumps to the top: 52 - 97 + 256 = 211.
3. So **one** question is enough. `c < 25` is false for everything before `a` and for everything too far behind it.

**Step 2: faster, yes. But right?**

```bash
go test -fuzz=. -fuzztime=20s 2>&1 | grep -m1 says
```

```text title="Example run"
        plain_test.go:12: "000000AAAA00000Z": Fast says 4, Slow says 5
```

**Step 3: the mistake.** The alphabet has 26 letters, from 0 to 25. So `c < 25` must be `c < 26`. The letter `z` did not appear in any of our texts. A person would have tried "latte", "tea", "cake", and been satisfied.

**Step 4: what stays?** The slow twin is allowed to stay in the test file, forever, as a judge for the fast one. This pattern is used for compression, for number formats and for the regular expressions of big projects.

## Demo lab: there and back

Time: 30 minutes. You write an encoding for the receipts of the small printer and let the fuzzer attack it.

1. The printer wants lines such as `name|cents`. Items are separated by `;`:

   ```bash
   mkdir -p ~/code/wire && cd ~/code/wire
   go mod init example.com/wire
   cat > wire.go <<'END'
   // Package wire packs items for the receipt printer.
   package wire

   import (
   	"fmt"
   	"strconv"
   	"strings"
   )

   type Item struct {
   	Name  string
   	Cents int
   }

   func Encode(items []Item) string {
   	parts := make([]string, len(items))
   	for i, it := range items {
   		parts[i] = it.Name + "|" + strconv.Itoa(it.Cents)
   	}
   	return strings.Join(parts, ";")
   }

   func Decode(s string) ([]Item, error) {
   	if s == "" {
   		return nil, nil
   	}
   	var items []Item
   	for part := range strings.SplitSeq(s, ";") {
   		name, cents, ok := strings.Cut(part, "|")
   		if !ok {
   			return nil, fmt.Errorf("decode %q: no |", part)
   		}
   		n, err := strconv.Atoi(cents)
   		if err != nil {
   			return nil, fmt.Errorf("decode %q: %w", part, err)
   		}
   		items = append(items, Item{name, n})
   	}
   	return items, nil
   }
   END
   ```

2. Write the fuzz test yourself: two names and two prices come in, `Encode`, `Decode`, and the result must be equal. Compare with this one:

   ```bash
   cat > wire_test.go <<'END'
   package wire

   import (
   	"slices"
   	"testing"
   )

   func FuzzThereAndBack(f *testing.F) {
   	f.Add("latte", 420, "cake", 380)
   	f.Fuzz(func(t *testing.T, n1 string, c1 int, n2 string, c2 int) {
   		in := []Item{{n1, c1}, {n2, c2}}
   		out, err := Decode(Encode(in))
   		if err != nil {
   			t.Fatalf("Decode(Encode(%+v)): %v", in, err)
   		}
   		if !slices.Equal(in, out) {
   			t.Errorf("sent %+v, got %+v", in, out)
   		}
   	})
   }

   func FuzzDecode(f *testing.F) {
   	f.Add("latte|420;cake|380")
   	f.Fuzz(func(t *testing.T, s string) { Decode(s) })
   }
   END
   go test -fuzz=ThereAndBack -fuzztime=20s 2>&1 | grep -m1 'wire_test.go'
   ```

   ```text title="Example run"
           wire_test.go:14: Decode(Encode([{Name:0 Cents:420} {Name:| Cents:380}])): decode "||380": strconv.Atoi: parsing "|380": invalid syntax
   ```

3. A name with a `;` or `|` breaks the format. What can you do? Forbid it, or **protect** it. `strconv.Quote` makes a text in quotes, but the `;` stays in it. `url.QueryEscape` from `net/url` turns every special character into `%3B` and similar, and `url.QueryUnescape` turns it back. Use it in `Encode` and `Decode`:

   In `Encode`, `it.Name + "|"` becomes `url.QueryEscape(it.Name) + "|"`. In `Decode`, this comes before the `append`:

   ```go norun
   name, err = url.QueryUnescape(name)
   if err != nil {
   	return nil, fmt.Errorf("decode %q: %w", part, err)
   }
   ```

   And `"net/url"` is added to the imports. Do it in your editor, or let these two lines do it, if you have changed nothing else in the file:

   ```bash
   sed -i 's/it.Name + "|"/url.QueryEscape(it.Name) + "|"/; s/^	"fmt"/	"fmt"\n	"net\/url"/' wire.go
   sed -i 's/^		items = append(items, Item{name, n})/		name, err = url.QueryUnescape(name)\n		if err != nil {\n			return nil, fmt.Errorf("decode %q: %w", part, err)\n		}\n		items = append(items, Item{name, n})/' wire.go
   gofmt -l .
   go test -fuzz=ThereAndBack -fuzztime=10s | tail -2
   go test -fuzz=FuzzDecode -fuzztime=10s | tail -2
   ```

   ```text title="Example run"
   PASS
   ok  	example.com/wire	11.007s
   PASS
   ok  	example.com/wire	10.177s
   ```

4. `FuzzDecode` has no rule at all, and is still useful: it proves that no input of the world makes `Decode` crash. Well, "proves" is too strong. A few million inputs did not.

## Exercises

**Recall**

1. What do `ns/op`, `B/op` and `allocs/op` mean?
2. What does `~` mean in the output of `benchstat`?
3. Where does the fuzzer save an input that broke something?

**Apply**

4. Compare `fmt.Sprintf("%d", n)` with `strconv.Itoa(n)` in a benchmark.
5. Does `make([]int, 0, 1000)` pay off compared with `var s []int`, if you append 1000 numbers? Measure time and allocations.
6. Write a fuzz test for the function `Bytes` from the last lesson. Which rules can you think of?

**Troubleshoot**

7. A benchmark says `0.24 ns/op`. What do you think?
8. Before: 105 ns. After: 101 ns. Your colleague cheers. What do you ask?
9. The fuzzer reports a failure, but `go test` with the saved input is green. What is the reason?

**Design**

10. Which functions of a web shop would you fuzz first?
11. Should benchmarks run in CI for each change?
12. A function is called once per hour and takes 3 ms. You could make it 100 times faster. Do you?

<details>
<summary>Solutions</summary>

1. Time, bytes of new memory, and number of requests for memory, each for one round.
2. No provable difference.
3. In `testdata/fuzz/NameOfTheTest/`.
4. Two benchmarks with `for b.Loop() { strconv.Itoa(4711) }` and the same with `Sprintf`. `Itoa` is several times faster and usually needs fewer allocations.
5. With `make`, the memory is asked for once at most. Without it, the slice grows about ten times and copies each time.
6. It never crashes, also for negative numbers. The result ends with `B`. As long as it doesn't end with `PB`, it never contains `1024.0` (with `PB`, our units end, so just below `1<<60` you get `1024.0 PB`, a find!). It is never longer than about 10 letters (for negative numbers, this is not true: another find!).
7. The compiler has removed the work, or the loop does nothing.
8. How many runs, how big is the spread, what does `benchstat` say? A difference of 4 percent is often only noise.
9. The code depends on something else than the input: time, chance, a global variable, order of a map.
10. All that read data from outside: orders as JSON, prices with a comma, file names, addresses, cookies.
11. As a run for "does it still compile": yes, with `-benchtime=1x`. Real numbers from shared CI machines are too noisy. Use a quiet machine for it, once a night.
12. No. It saves 3 ms per hour and costs readable code.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run `bash ~/learn/labs/programming/go/17-benchmarks-and-fuzzing/break.sh`. It makes `~/code/broken17`. Start with `go test`, then `go test -fuzz=FuzzParse -fuzztime=20s`.

**What Lena reports:** "The function that reads the opening hours, such as `07:30`, is green in all tests. But the service has crashed twice this week."

Find the input, and repair `Parse` until 20 seconds of fuzzing find nothing more.

<details>
<summary>Solution</summary>

1. The fuzzer finds a text without a colon, or with too few characters: `s[3:]` and `s[:2]` then reach behind the end, and the program panics. Use `h, m, ok := strings.Cut(s, ":")`, and return an error if `ok` is false.
2. Next, it finds times such as `99:00` or `-1:00`, which are accepted: the rule "the result is between 0 and 1439" is broken. Check `h < 0 || h > 23 || m < 0 || m > 59`.
3. Commit the files in `testdata/fuzz`. They are your new regression tests. (Careful if strangers can send this input to a program that is already in use: then it's a security hole, and the file is the instruction for the attack. First publish the repaired version, then the file.)

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which loop belongs into a modern benchmark? Type its head.
= for b.Loop()
! It keeps the preparation out of the measurement.

? What does `allocs/op` say?
- Bytes per round
+ How many times new memory was asked for in one round
- Number of rounds
! Fewer of them means less work for the garbage collector.

? Which option shows memory in a benchmark? Type it.
= -benchmem
! Without it, only the time is shown.

? A benchmark says 0.2 ns/op. What is the most likely reason?
- A very fast computer
+ The compiler has removed the work
- Too few rounds
! In 0.2 ns, a processor can do nearly nothing.

? Why do you run a benchmark at least 8 times and use `benchstat`?
+ Because the numbers spread, and a small difference may be chance
- Because the first run warms up the disk
- Because Go wants it
! It tells you if a difference is real.

? What does a fuzz test check?
- A list of cases with expected answers
+ Rules that must be true for every input
- The speed for big inputs
! Nobody knows the input before.

? Which rule is best for a pair `Encode` and `Decode`?
+ `Decode(Encode(x))` gives `x` again
- `Encode` is faster than `Decode`
- Both return no error
! "There and back" finds most mistakes in formats.

? What happens with an input that broke your code?
- It is only shown
+ It is saved in `testdata` and run by every normal `go test`
- It is sent to the Go team
! Commit it to Git.

? How does the fuzzer know which inputs are interesting?
- By chance
+ They reach places in the code that were not reached before
- They are long
! The compiler has put counters at the forks.

? What comes first if a program is slow?
- Rewriting the ugliest function
- A benchmark for each function
+ A profile that shows where the time is spent
! Then a benchmark for exactly this place.
```

## Common mistakes

- **Making something faster without a profile.**
- **One run before, one run after**, and a decision.
- **Always the same tiny input.** Processors and caches love it, reality doesn't.
- **A result from a laptop on battery** compared with one from a server.
- **A fuzz test with `time.Now()` or random numbers inside.**
- **`testdata/fuzz` in `.gitignore`.** Then you throw the finds away.

## In production

- **Fuzz before you release a parser**, for one night. It costs nothing.
- **Watch the 99th percentile**, not the average. A benchmark shows the average of a quiet world. If you measure the percentile yourself, `b.ReportMetric(float64(p99), "p99-ns/op")` puts it into the output as a column of its own.
- **Allocations are often the better number.** They hardly spread, and each one is work for the [garbage collector](/programming/go/37-garbage-collector/). `testing.AllocsPerRun` can check them in a normal test.

## The same idea in other languages

- **[Python](/programming/python/34-performance/):** `timeit` and `pytest-benchmark` for measuring. `hypothesis` checks properties like a fuzzer.
- **[Rust](/programming/rust/43-performance/):** `criterion` for benchmarks with statistics, `cargo fuzz` for fuzzing, `proptest` for properties.
- **C:** AFL and libFuzzer, the parents of this idea.

## Oral questions

1. *How do you compare two versions of a function honestly?* Strong answer: same machine, several runs, `benchstat`, p value, realistic data and sizes. ([Measure honestly](#measure-honestly))
2. *What is fuzzing, and how does it find its way?* Strong answer: invented inputs, coverage counters, mutation, minimizing. ([Mental model](#mental-model))
3. *What do you check if you don't know the expected result?* Strong answer: properties, there and back, slow twin, limits, no crash. ([What must always be true](#what-must-always-be-true))
4. *Why is `+=` for texts in a loop slow?* Strong answer: strings can't be changed, a copy each time, grows with the square, `Builder` or `Join`. ([The basics](#the-basics-first))
5. *When would you not optimize?* Strong answer: not in the profile, rarely called, readability costs more. ([Measure honestly](#measure-honestly))

## Cheat sheet

| Task | Code or command |
| --- | --- |
| Benchmark | `func BenchmarkX(b *testing.B) { for b.Loop() { X() } }` |
| Run | `go test -bench=. -benchmem` |
| Only benchmarks, no tests | `go test -run='^$' -bench=.` |
| Several runs | `-count=10`, `-benchtime=100ms` or `-benchtime=50x` |
| Compare | `benchstat old.txt new.txt` |
| Fuzz test | `func FuzzX(f *testing.F) { f.Add("a"); f.Fuzz(func(t *testing.T, s string) { ... }) }` |
| Fuzz | `go test -fuzz=FuzzX -fuzztime=30s` |
| Finds | `testdata/fuzz/FuzzX/` |

## Primary sources

- [Package `testing`: benchmarks](https://pkg.go.dev/testing#hdr-Benchmarks)
- [More predictable benchmarking with testing.B.Loop](https://go.dev/blog/testing-b-loop)
- [Go Fuzzing](https://go.dev/doc/security/fuzz/)
- [benchstat](https://pkg.go.dev/golang.org/x/perf/cmd/benchstat)

```next
The machine measures better than your feelings, and it is stranger than any child with a tablet.
Lena sends you her first pull request: 400 lines, everything works. You read it for an hour, and find three small things. Then Tom runs one command, and it finds eleven, in two seconds. One of them would have been a security hole.
/programming/go/18-code-tools/ | Code tools
```
