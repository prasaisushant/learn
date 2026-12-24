---
title: Files, JSON and YAML
description: Read files that are larger than your memory, write files that are never half, and turn JSON and YAML into Go values without surprises.
sidebar:
  label: Files, JSON and YAML
  order: 28
---

*Tested with Go 1.27.5 and go.yaml.in/yaml/v3 on Linux (x86-64). Time: about 100 minutes with the exercises.*

```story
Somebody trips over the power cable while your program writes the settings. The light comes back, the program starts, and stops at once: `unexpected end of JSON input`. The file has 0 bytes.
"But I only changed the price of the tea!" says Mira. Yes. For that, the old file was emptied, and then came the darkness, before the new content was on the disk.
Between "old" and "new", there must not be a moment in which there is nothing. It costs three lines. Nearly nobody writes them before it has happened once.
```

```guess
? A log file has 50 GB, your computer has 16 GB of memory. How much memory does a Go program need at least to count its lines?
- 50 GB
- A few GB
+ Some KB
! It reads one small piece, counts, forgets it, and reads the next into the same place. The size of the file does not matter. The other way, `os.ReadFile`, wants everything at once.
```

## The basics first

A small file: read it whole, write it whole.

```bash
mkdir -p ~/code/prices && cd ~/code/prices
cat > main.go <<'END'
package main

import (
	"encoding/json"
	"fmt"
	"os"
)

type Item struct {
	Name  string `json:"name"`
	Cents int    `json:"cents"`
	Hot   bool   `json:"hot"`
}

func main() {
	data, err := os.ReadFile("menu.json")
	if err != nil {
		fmt.Fprintln(os.Stderr, "prices:", err)
		os.Exit(1)
	}
	var menu []Item
	if err := json.Unmarshal(data, &menu); err != nil {
		fmt.Fprintln(os.Stderr, "prices: menu.json:", err)
		os.Exit(1)
	}
	for i := range menu {
		menu[i].Cents += 10
	}
	fmt.Printf("%+v\n", menu)

	out, err := json.MarshalIndent(menu, "", "  ")
	if err != nil {
		fmt.Fprintln(os.Stderr, "prices:", err)
		os.Exit(1)
	}
	if err := os.WriteFile("new.json", append(out, '\n'), 0o644); err != nil {
		fmt.Fprintln(os.Stderr, "prices:", err)
		os.Exit(1)
	}
}
END
echo '[{"name":"tea","cents":300,"hot":true},{"name":"cake","cents":520}]' > menu.json
go run main.go && cat new.json
```

```text
[{Name:tea Cents:310 Hot:true} {Name:cake Cents:530 Hot:false}]
[
  {
    "name": "tea",
    "cents": 310,
    "hot": true
  },
  {
    "name": "cake",
    "cents": 530,
    "hot": false
  }
]
```

What happened:

1. **`os.ReadFile`** gives you the whole file as `[]byte`.
2. **`json.Unmarshal(data, &menu)`** fills your value. It needs the address (`&`), or it could only fill a copy. (If you forget it, you get an error, `json: Unmarshal(non-pointer []main.Item)`, and `go vet` warns too.)
3. **The tags** say which name in the JSON belongs to which field. The fields themselves must begin with a **capital letter**: the package `encoding/json` is another package and sees only exported fields.
4. **`json.MarshalIndent`** goes the other way, with line breaks for people. `json.Marshal` writes it in one line. If the result isn't for a web page, one thing disturbs: `<`, `>` and `&` become `\u003c`, `\u003e` and `\u0026`. An encoder can switch that off: `e := json.NewEncoder(w)`, then `e.SetEscapeHTML(false)`, and for the line breaks `e.SetIndent("", "  ")`. An encoder also puts a line break after each value, so no `Println` is needed.
5. **`0o644`** are the rights of a new file: the owner may write, all others read.

```boxes
title Three ways through a file
row os.ReadFile
seg the whole file in memory | simple, for small files | blue
row bufio.Scanner
seg one line | line by line, for logs | green | 1
seg not yet read | | gray | 4
row io.Copy
seg 32 KB | from here to there, any size | orange | 1
seg not yet read | | gray | 4
```

:::tip[First visit?]
Read the basics, [the file that is never half](#write-a-file-that-is-never-half) and [the traps of JSON](#what-the-json-does-not-say). Version 2 of the JSON package can wait.
:::

## Why this matters

Nearly each operations tool reads settings, talks JSON with an API and writes a file. The three classic failures: the program that reads a log of 50 GB into memory and is killed. The file that is half after a power failure. The typing mistake in the settings that nobody notices, because the unknown name is quietly skipped.

## Objectives

After this page you can:

- read files of any size with little memory
- write a file that is always either old or new, never half
- turn JSON into Go and back, with optional and unknown fields
- read an endless stream of JSON
- read YAML settings strictly and check them
- keep file names from outside inside a directory

## Prerequisites

- [Structs](/programming/go/09-structs-and-methods/) with tags
- [Interfaces](/programming/go/10-interfaces/): `io.Reader` and `io.Writer`
- [Command-line tools](/programming/go/27-command-line-tools/)

## Mental model

```mermaid
flowchart LR
  F["file, network, stdin"] -->|"io.Reader: bytes"| D["Decoder"]
  D -->|"rules: tags"| V["Go value"]
  V --> C["check it"]
  C --> W["work"]
  W --> E["Encoder"] -->|"io.Writer: bytes"| G["file, network, stdout"]
```

Outside are bytes. Inside are types. At the border stands a check, **once**, and behind it all code may rely on the values. What you let in unchecked, you search for later in twenty places.

## In depth

### Large files: piece by piece

```go title="pieces/main.go"
package main

import (
	"bufio"
	"bytes"
	"fmt"
	"io"
	"os"
	"runtime"
)

// allocated says how much memory f asked for, in KB.
func allocated(f func()) uint64 {
	var a, b runtime.MemStats
	runtime.ReadMemStats(&a)
	f()
	runtime.ReadMemStats(&b)
	return (b.TotalAlloc - a.TotalAlloc) / 1024
}

func main() {
	const name = "/tmp/big.log"
	f, err := os.Create(name)
	if err != nil {
		fmt.Println(err)
		return
	}
	defer os.Remove(name)
	w := bufio.NewWriter(f)
	for i := range 2_000_000 {
		fmt.Fprintf(w, "order %7d latte 450 cents\n", i)
	}
	if err := w.Flush(); err != nil {
		fmt.Println(err)
	}
	f.Close()

	fmt.Println("whole file over 50 MB:", allocated(func() {
		data, _ := os.ReadFile(name)
		fmt.Println(bytes.Count(data, []byte("\n")), "lines")
	}) > 50_000)

	fmt.Println("line by line under 80 KB:", allocated(func() {
		f, _ := os.Open(name)
		defer f.Close()
		n := 0
		s := bufio.NewScanner(f)
		for s.Scan() {
			n++
		}
		fmt.Println(n, "lines", s.Err())
	}) < 80)

	fmt.Println("copy under 80 KB:", allocated(func() {
		f, _ := os.Open(name)
		defer f.Close()
		n, err := io.Copy(io.Discard, f)
		fmt.Println(n, "bytes", err)
	}) < 80)
}
```

```text
2000000 lines
whole file over 50 MB: true
2000000 lines <nil>
line by line under 80 KB: true
60000000 bytes <nil>
copy under 80 KB: true
```

- **`bufio.NewWriter`** collects small pieces and writes them together. Without it, there would be two million calls to the system. It has room for 4096 bytes and writes when it is full. `bufio.NewWriterSize(f, 1<<20)` gives it more. (`fmt.Println` on the screen has no such buffer: each call is one call to the system. That is why a tool that prints millions of lines wants a `bufio.NewWriter(os.Stdout)` and a `Flush` at the end.)
- **`w.Flush()` at the end, and look at its error.** Whoever forgets it loses the last piece of the file. A short file then has 0 bytes, a longer one stops at a multiple of 4096. This is how you recognise the mistake.
- **`s.Err()` after the loop.** The loop also ends if the disk is broken or a line is over 64 KB. More room: `s.Buffer(nil, 1<<20)` before the first `Scan`. For lines of any length, take `bufio.NewReader(f)` and `r.ReadString('\n')`.

**Tables as CSV.** An export from a spreadsheet looks simple, one line per row and commas in between. But don't cut it with `strings.Split`: a field may contain commas and even line breaks, if it stands in quotes, and a doubled quote inside means one real quote. The package `encoding/csv` knows all that:

```go title="csvread/main.go"
package main

import (
	"encoding/csv"
	"errors"
	"fmt"
	"io"
	"os"
	"strings"
)

const file = `name,note,cents
latte,"hot, with foam",450
tea,"the ""good"" one",300
`

func main() {
	r := csv.NewReader(strings.NewReader(file))
	for {
		row, err := r.Read()
		if errors.Is(err, io.EOF) {
			break
		}
		if err != nil {
			fmt.Println("broken table:", err)
			return
		}
		fmt.Printf("%d %q\n", len(row), row)
	}

	w := csv.NewWriter(os.Stdout)
	w.Write([]string{"cake", "sweet, very", "520"})
	w.Flush()
	fmt.Println("error:", w.Error())
}
```

```text
3 ["name" "note" "cents"]
3 ["latte" "hot, with foam" "450"]
3 ["tea" "the \"good\" one" "300"]
cake,"sweet, very",520
error: <nil>
```

`Read` gives one row after the other, so 5 GB are no problem (`ReadAll` would take everything into memory). Each row must have as many fields as the first one, otherwise you get an error with the number of the line. When writing, `Flush` belongs at the end, and only `w.Error()` tells you whether all of it arrived.

### Lines of any length, and the place in the file

`ReadString('\n')` is stubborn in two ways: the `\n` is **in** the text, and at the end of the file you get the last text **together with** the error `io.EOF`. Many files don't end with a line break. So use the text first, then look at the error:

```go title="position/main.go"
package main

import (
	"bufio"
	"errors"
	"fmt"
	"io"
	"os"
	"strings"
)

func lines(r io.Reader) error {
	br := bufio.NewReader(r)
	for {
		line, err := br.ReadString('\n')
		if line != "" { // first the text ...
			fmt.Printf("%q\n", strings.TrimRight(line, "\r\n"))
		}
		if errors.Is(err, io.EOF) { // ... then the error
			return nil
		}
		if err != nil {
			return err
		}
	}
}

func main() {
	f, err := os.CreateTemp("", "orders")
	if err != nil {
		fmt.Println(err)
		return
	}
	defer os.Remove(f.Name())
	defer f.Close()

	f.WriteString("latte\ncake") // no line break at the end
	rest, err := io.ReadAll(f)
	fmt.Printf("after writing: %q %v\n", rest, err)

	f.Seek(0, io.SeekStart) // back to the beginning
	fmt.Println(lines(f))

	f.WriteAt([]byte("MATE"), 0)
	f.Seek(0, io.SeekStart)
	lines(f)
}
```

```text
after writing: "" <nil>
"latte"
"cake"
<nil>
"MATEe"
"cake"
```

- **An open file has one place, like a finger on the page**, for reading and writing together. After writing, the finger is at the end. So `ReadAll` finds nothing, and this is no error. `f.Seek(0, io.SeekStart)` puts it back to the beginning, `f.Seek(0, io.SeekEnd)` to the end.
- **Writing in the middle overwrites.** Nothing moves aside: `latte` became `MATEe`. A file can't insert. To change something in the middle, write a new file.

### Readers can be put into each other

A compressed file, read line by line. No step unpacks everything first:

```go title="gz/main.go"
package main

import (
	"bufio"
	"compress/gzip"
	"fmt"
	"io"
	"os"
	"strings"
)

func write(name string) (err error) {
	f, err := os.Create(name)
	if err != nil {
		return err
	}
	defer func() {
		if cerr := f.Close(); err == nil {
			err = cerr
		}
	}()
	z := gzip.NewWriter(f)
	if _, err := io.WriteString(z, strings.Repeat("latte\ntea\n", 50_000)); err != nil {
		return err
	}
	return z.Close() // writes the rest and the checksum
}

func count(name, word string) (int, error) {
	f, err := os.Open(name)
	if err != nil {
		return 0, err
	}
	defer f.Close()
	z, err := gzip.NewReader(f)
	if err != nil {
		return 0, err
	}
	n := 0
	s := bufio.NewScanner(z)
	for s.Scan() {
		if s.Text() == word {
			n++
		}
	}
	return n, s.Err()
}

func main() {
	const name = "/tmp/orders.gz"
	defer os.Remove(name)
	fmt.Println(write(name))
	fmt.Println(count(name, "tea"))
	info, _ := os.Stat(name)
	fmt.Println("500000 bytes became less than 2000:", info.Size() < 2000)
}
```

```text
<nil>
50000 <nil>
500000 bytes became less than 2000: true
```

When reading, `defer f.Close()` is enough. When **writing**, the error of `Close` counts too: only then do some systems say that the disk is full.

### Write a file that is never half

`os.WriteFile` first empties the old file and then writes. In between, there is a moment with nothing. The cure is an old trick: write next to it, then rename. **Renaming on the same file system is one single step.** A reader sees the old file or the new one, never anything in between.

```scene
title Write next to it, then rename
p gear 0,0.4 "your program" ""
n file 50,0 "prices.json.tmp" "new"
o file 50,0.9 "prices.json" "old"
r person 100,0.9 "reader" ""
step First: write everything into a new file beside the old one. Readers still get the old one. | p>n "write" blue; o>r "old" gray | hi n
step Then: Sync. The system must bring it to the disk, not only into its memory. | p>n "sync" orange | hi n
step Last: rename. One single step, and the name points to the new file. | n>o "rename" green; o>r "new" green | hi o
```

```go title="safe/main.go"
package main

import (
	"errors"
	"fmt"
	"os"
	"path/filepath"
)

// WriteFile replaces name with data. After a crash, name holds the old or the new content.
func WriteFile(name string, data []byte, perm os.FileMode) (err error) {
	dir := filepath.Dir(name)
	// The same directory, and chance in place of the *: two writers never take the same file.
	f, err := os.CreateTemp(dir, filepath.Base(name)+".tmp-*")
	if err != nil {
		return err
	}
	defer func() {
		if err != nil {
			err = errors.Join(err, os.Remove(f.Name()))
		}
	}()
	_, err = f.Write(data)
	if err == nil {
		err = f.Chmod(perm) // a temporary file begins with 0600: only for its owner
	}
	if err == nil {
		err = f.Sync()
	}
	if cerr := f.Close(); err == nil {
		err = cerr
	}
	if err != nil {
		return err
	}
	if err = os.Rename(f.Name(), name); err != nil {
		return err
	}
	return syncDir(dir)
}

// syncDir makes the new name itself survive a power failure.
func syncDir(dir string) error {
	d, err := os.Open(dir)
	if err != nil {
		return err
	}
	return errors.Join(d.Sync(), d.Close())
}

func main() {
	dir, _ := os.MkdirTemp("", "safe")
	defer os.RemoveAll(dir)
	name := filepath.Join(dir, "prices.json")
	fmt.Println(WriteFile(name, []byte(`{"tea":300}`), 0o600))
	fmt.Println(WriteFile(name, []byte(`{"tea":310}`), 0o600))
	data, _ := os.ReadFile(name)
	files, _ := os.ReadDir(dir)
	info, _ := os.Stat(name)
	fmt.Println(string(data), len(files), info.Mode())
}
```

```text
<nil>
<nil>
{"tea":310} 1 -rw-------
```

- **The new file must be in the same directory.** `/tmp` is often another file system, and `rename` does not work across the border (`invalid cross-device link`).
- **`f.Sync()`** waits until the disk has it. Without it, after a power failure you may have the new name with an empty file. It costs some milliseconds. For settings, that does not matter. For a thousand orders per second, it does: more on this in [A storage engine](/programming/go/41-storage-engine/).
- **`err` has a name** in the signature, so that the `defer` can see it and clean up.
- If the file was a symbolic link, the link is now replaced by a real file.

### File names from outside

A web page lets people download reports: `/report?name=july`. Somebody asks for `../../etc/passwd`. Since Go 1.24, you don't have to check this by hand:

```go title="root/main.go"
package main

import (
	"fmt"
	"os"
)

func main() {
	os.MkdirAll("/tmp/reports", 0o755)
	defer os.RemoveAll("/tmp/reports")
	os.WriteFile("/tmp/reports/july", []byte("all sold"), 0o644)
	os.Symlink("/etc", "/tmp/reports/trick")

	root, err := os.OpenRoot("/tmp/reports")
	if err != nil {
		fmt.Println(err)
		return
	}
	defer root.Close()

	for _, name := range []string{"july", "../../etc/passwd", "trick/passwd"} {
		data, err := root.ReadFile(name)
		fmt.Printf("%q %v\n", data, err)
	}
}
```

```text
"all sold" <nil>
"" openat ../../etc/passwd: path escapes from parent
"" openat trick/passwd: path escapes from parent
```

Not even a symbolic link leads out. Take `os.Root` **whenever a part of the path comes from a person, a network or an archive.**

Does `filepath.Join(base, name)` not protect you? No. `Join` also **tidies up**: it removes `.`, `..` and double slashes. So `filepath.Join("/srv/data", "../../etc/passwd")` is simply `/etc/passwd`. (Two relatives: `filepath.Base` gives the last part. `filepath.Ext` gives only the last ending, for `backup.tar.gz` that's `.gz`.)

And if a directory is missing: `os.MkdirAll("out/2026/07", 0o755)` makes it with everything above it, and is content if it exists already. `os.Mkdir` makes only one, and complains in both cases.

It isn't only for reading: `root.Create`, `root.Mkdir`, `root.Rename`, `root.Remove` exist as well. Why isn't it enough to check the path first and then call `os.Remove(path)`? Because between the check and the deleting, somebody can swap a directory for a link. With `os.Root`, there is no such gap.

**An archive, there and back.** `tar` puts many files into one stream: a small head (name, size, rights), then the content, then the next head. `gzip` around it makes it a `.tar.gz`. Such an archive from outside is the most frequent place for the trick with `../`. So this is where `os.Root` belongs:

```go title="archive/main.go"
package main

import (
	"archive/tar"
	"compress/gzip"
	"errors"
	"fmt"
	"io"
	"os"
	"path"
)

func pack(w io.Writer, files map[string]string, order []string) error {
	zw := gzip.NewWriter(w)
	tw := tar.NewWriter(zw)
	for _, name := range order {
		h := &tar.Header{Name: name, Mode: 0o644, Size: int64(len(files[name]))}
		if err := tw.WriteHeader(h); err != nil {
			return err
		}
		if _, err := io.WriteString(tw, files[name]); err != nil {
			return err
		}
	}
	// The inner one first, then the outer one.
	return errors.Join(tw.Close(), zw.Close())
}

const maxTotal = 100 << 20 // 100 MB unpacked, for all files together

func unpack(r io.Reader, dir string) error {
	root, err := os.OpenRoot(dir)
	if err != nil {
		return err
	}
	defer root.Close()
	zr, err := gzip.NewReader(r)
	if err != nil {
		return err
	}
	tr := tar.NewReader(zr)
	left := int64(maxTotal)
	for {
		h, err := tr.Next() // to the next head
		if errors.Is(err, io.EOF) {
			return nil
		}
		if err != nil {
			return err
		}
		switch h.Typeflag {
		case tar.TypeDir:
			if err := root.MkdirAll(path.Clean(h.Name), 0o755); err != nil {
				return err
			}
		case tar.TypeReg:
			if left -= h.Size; left < 0 {
				return errors.New("archive is too large")
			}
			if err := one(root, h.Name, tr); err != nil {
				return fmt.Errorf("unpack: %w", err)
			}
			fmt.Println("unpacked", h.Name)
		default:
			return fmt.Errorf("%s: neither file nor directory", h.Name)
		}
	}
}

func one(root *os.Root, name string, r io.Reader) error {
	if err := root.MkdirAll(path.Dir(name), 0o755); err != nil {
		return err
	}
	f, err := root.Create(name)
	if err != nil {
		return err
	}
	_, err = io.Copy(f, r) // ends by itself at the end of this file
	return errors.Join(err, f.Close())
}

func main() {
	files := map[string]string{"menu/hot.txt": "latte\n", "../evil.txt": "gotcha\n"}
	f, err := os.CreateTemp("", "menu-*.tar.gz")
	if err != nil {
		fmt.Println(err)
		return
	}
	defer os.Remove(f.Name())
	defer f.Close()
	fmt.Println("packed:", pack(f, files, []string{"menu/hot.txt", "../evil.txt"}))

	f.Seek(0, io.SeekStart) // back to the beginning
	dir, _ := os.MkdirTemp("", "out-*")
	defer os.RemoveAll(dir)
	fmt.Println(unpack(f, dir))
}
```

```text
packed: <nil>
unpacked menu/hot.txt
unpack: mkdirat ..: path escapes from parent
```

- **`tr.Next()`** goes to the next head. After it, `tr` itself is a reader that ends exactly at the end of this one file. So 40 GB need only a few KB of memory.
- **`Typeflag`**: only files and directories are allowed. Links and devices from a stranger have no business here.
- **The limit counts what comes out**, not what comes in. A few KB can become many GB ("zip bomb").
- For **zip**, `archive/zip` works alike: `z := zip.NewWriter(w)`, `f, err := z.Create("a.txt")`, write into `f`, and `z.Close()` at the end. The list of contents stands at the very end, so without `Close`, the file is useless.

**Deleting is quicker than thinking.** `os.RemoveAll(path)` deletes everything below, asks nothing, and returns `nil` even if there was nothing. Now remember that `Join` drops empty parts: with an empty `name`, `filepath.Join("/srv/data", name)` is `/srv/data` itself. So check `name == ""` before, or delete with `root.RemoveAll(name)`.

### What the JSON does not say

Now the traps. Look closely at what is **not** reported:

```go title="traps/main.go"
package main

import (
	"encoding/json"
	"fmt"
	"strings"
)

type Order struct {
	Table  int      `json:"table"`
	Tip    *int     `json:"tip"`
	Note   string   `json:"note,omitempty"`
	Things []string `json:"things"`
	secret string
}

func main() {
	for _, s := range []string{
		`{"table":4,"tip":0,"things":["latte"]}`,
		`{"tabel":4}`,
		`{"TABLE":7}`,
		`{"table":"4"}`,
		`{"table":4,}`,
		`{"table":4`,
	} {
		var o Order
		err := json.Unmarshal([]byte(s), &o)
		tip := "no tip given"
		if o.Tip != nil {
			tip = fmt.Sprint("tip ", *o.Tip)
		}
		fmt.Println(o.Table, tip, o.Things, err)
	}

	out, _ := json.Marshal(Order{Table: 4, secret: "x"})
	fmt.Println(string(out))

	d := json.NewDecoder(strings.NewReader(`{"tabel":4}`))
	d.DisallowUnknownFields()
	fmt.Println(d.Decode(&Order{}))

	var m map[string]any
	json.Unmarshal([]byte(`{"id":9007199254740993}`), &m)
	fmt.Printf("%.0f %T\n", m["id"], m["id"])
}
```

```text
4 tip 0 [latte] <nil>
0 no tip given [] <nil>
7 no tip given [] <nil>
0 no tip given [] json: cannot unmarshal string into Go struct field Order.table of type int
0 no tip given [] invalid character '}' looking for beginning of object key string
0 no tip given [] unexpected end of JSON input
{"table":4,"tip":null,"things":null}
json: unknown field "tabel"
9007199254740992 float64
```

1. **Nothing was there, or a zero was there?** In an `int`, both look like 0. A pointer (`*int`) can tell them apart: `nil` means "not given".
2. **A typing mistake (`tabel`) is no error.** The field stays 0. For settings, always use `DisallowUnknownFields`.
3. **Large and small letters don't matter** in this package.
4. **A number in quotes is a text.** If an API really sends it so: `json:"table,string"`.
5. **`omitempty`** leaves the field out when writing, if it is empty. **`json:"-"`** always leaves it out, in both directions. That's right for secrets. For `time.Time` and structs, take **`omitzero`** (since 1.24).

   What does "empty" mean? `false`, `0`, `""`, `nil`, and a list or a map without content. A struct is **never** empty for it. So an unset `time.Time` appears as `"0001-01-01T00:00:00Z"`, in spite of `omitempty`. `omitzero` does what you expect.
6. **A `nil` slice becomes `null`**, not `[]`. Some JavaScript page will stumble over it. Make it with `[]string{}` or `make` before sending.
7. **In `map[string]any`, each number is a `float64`.** Large numbers lose their last digits: 9007199254740993 became ...992. Give a struct with `int64`, or `d.UseNumber()`.

   (With `UseNumber`, it becomes a `json.Number`, a text that keeps all digits, with methods `Int64` and `Float64`.)
8. **An embedded struct** without a tag gives its fields to the outer level: `{"total":2,"items":[...]}`. With a tag, it gets a drawer of its own. If inside and outside have the same name, the outer one wins, without a message.

Three more that hardly anybody expects:

- **Two fields with the same name in the JSON:** both are ignored, when reading and when writing, without an error. `go vet` finds it (`struct field B repeats json tag "a"`).
- **After an error, the value may be half full.** If one field has the wrong type, all others are still filled in. So read into a fresh variable, and take it over only if `err` is `nil`.
- **An embedded type with a `MarshalJSON`** passes it to the outer struct. Then your whole struct is written like the inner one, and all other fields are missing. This often happens with an embedded `time.Time`.

### More surprises, one by one

```go title="surprises/main.go"
package main

import (
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"math"
)

func main() {
	// 1. Where is the mistake?
	data := []byte("{\n  \"table\": 4,\n  \"thing\": latte\n}")
	var v any
	err := json.Unmarshal(data, &v)
	if bad, ok := errors.AsType[*json.SyntaxError](err); ok {
		line := 1 + bytes.Count(data[:bad.Offset], []byte("\n"))
		fmt.Println("line", line, "-", bad)
	}

	// 2. What do things become in an any?
	json.Unmarshal([]byte(`{"tags":["hot"],"guest":{"name":"Tom"},"paid":true,"tip":null}`), &v)
	m := v.(map[string]any)
	fmt.Printf("%T %T %T %T\n", m["tags"], m["guest"], m["paid"], m["tip"])

	// 3. Reading into something that is already filled.
	menu := struct {
		Prices map[string]int
		Tags   []string
	}{map[string]int{"tea": 280, "latte": 420}, []string{"old", "older"}}
	json.Unmarshal([]byte(`{"prices":{"latte":450},"tags":["new"]}`), &menu)
	fmt.Println(menu)

	// 4. What can't be written at all?
	_, err = json.Marshal(math.NaN())
	fmt.Println(err)
	_, err = json.Marshal(map[string]any{"done": make(chan bool)})
	fmt.Println(err)

	// 5. Bytes, and numbers as keys.
	out, _ := json.Marshal(map[int][]byte{10: []byte("hi")})
	fmt.Println(string(out))

	// 6. Never glue JSON together.
	name := "Tom\x00\a"
	fmt.Println(json.Valid(fmt.Appendf(nil, `{"name":%q}`, name)))
	out, _ = json.Marshal(map[string]string{"name": name})
	fmt.Println(json.Valid(out), string(out))
}
```

```text
line 3 - invalid character 'l' looking for beginning of value
[]interface {} map[string]interface {} bool <nil>
{map[latte:450 tea:280] [new]}
json: unsupported value: NaN
json: unsupported type: chan bool
{"10":"aGk="}
false
true {"name":"Tom\u0000\u0007"}
```

1. **`Offset`** says how many bytes were read when it went wrong. Count the line breaks before it, and you have the line. Your users will thank you.
2. **In an `any`**, a list becomes `[]any` and an object `map[string]any`. So `m["tags"].([]string)` fails, even if there are only texts inside. Go through the list and unpack each one.
3. **A map keeps what it had**, and only gets new or changed pairs. **A slice gets the new length.** So defaults in a map survive, in a list they don't. And `null` empties both.

   And a trap: the old places of the slice are **filled again**. If the list was `{tea 300}` and `[{"name":"x"}]` comes, you get `{x 300}`. The new thing has the price of the tea. The same goes for structs: what isn't in the JSON keeps its old value. So in a loop, declare the variable **inside**, a fresh one for each `Decode`.
4. **Not everything can become JSON.** Functions and channels never. "Not a number" (`NaN`, for example 0.0/0.0) and infinity neither, and this only shows with the real values. So look at the error of `Marshal`, always.
5. **A `[]byte` becomes base64**, a code of letters for any bytes: `aGk=` is `hi`. Reading turns it back. And keys are always text in JSON, so the number 10 stands in quotes.
6. **`%q` writes a Go text, not a JSON text.** Mostly they look the same, and one day a name has a strange sign in it. Take a struct or a map and `Marshal`.

### Types that know their own JSON

Money as `4.50` outside, as 450 cents inside? A type that can read and write itself as text works in JSON, in YAML, in options and in the keys of maps:

```go title="money/main.go"
package main

import (
	"encoding/json"
	"fmt"
	"strconv"
	"strings"
)

type Cents int64

func (c Cents) MarshalText() ([]byte, error) {
	// Like Sprintf, but it appends to a []byte. nil: begin a new one.
	return fmt.Appendf(nil, "%d.%02d", c/100, c%100), nil
}

func (c *Cents) UnmarshalText(b []byte) error {
	whole, part, ok := strings.Cut(string(b), ".")
	if !ok || len(part) != 2 {
		return fmt.Errorf("price %q: want a form like 4.50", b)
	}
	n, err := strconv.ParseUint(whole+part, 10, 40)
	if err != nil {
		return fmt.Errorf("price %q: want a form like 4.50", b)
	}
	*c = Cents(n)
	return nil
}

func main() {
	var menu map[string]Cents
	fmt.Println(json.Unmarshal([]byte(`{"latte":"4.50","tea":"3.05"}`), &menu))
	fmt.Println(int(menu["latte"] + menu["tea"]))
	out, _ := json.Marshal(menu)
	fmt.Println(string(out))
	fmt.Println(json.Unmarshal([]byte(`{"latte":"4,50"}`), &menu))
}
```

```text
<nil>
755
{"latte":"4.50","tea":"3.05"}
price "4,50": want a form like 4.50
```

(This simple version knows no negative amounts. And it takes only **texts**: if somebody sends the number `4.5` without quotes, the JSON package itself refuses it, before your method is asked.) `time.Time` and `netip.Addr` do it the same way. Only `time.Duration` does not: it becomes a number of nanoseconds. With a small type of your own around it, you can allow `"5s"`.

Besides text, there is the pair `MarshalJSON` and `UnmarshalJSON`, for types that become a whole object or a list. Two traps:

- **Give the writing method a value receiver.** `func (s *Secret) MarshalText()` is simply skipped if you hand over `s` and not `&s`, and the password stands there in clear text.
- **Don't run in circles.** If `MarshalJSON` of `Order` calls `json.Marshal(o)`, this calls `MarshalJSON` again, until the stack is full. The usual way out: `type plain Order` inside the method. `plain` has the same fields, but no methods, so `json.Marshal(plain(o))` works normally.

**Dates.** JSON knows no dates, only text. `time.Time` writes and reads the form `2026-07-04T10:15:00Z`, the standard RFC 3339. If you have such a text yourself: `t, err := time.Parse(time.RFC3339, s)`. For a day alone, `2026-07-04` is good. `04/07/2026` is not: is that April or July?

### Times: the small box of tools

Nearly each file and each interface contains a time. `time.Time` is a **moment**, and `time.Duration` is a **length**. These are the methods you need all the time:

```go title="times/main.go"
package main

import (
	"fmt"
	"time"
)

func main() {
	open := time.Date(2026, time.July, 4, 10, 15, 0, 0, time.UTC)
	closed := open.Add(90*time.Minute + 30*time.Second)

	d := closed.Sub(open)
	fmt.Println(d, d.Hours(), d.Minutes(), d.Milliseconds())
	fmt.Println(closed.After(open), open.Before(closed), open.Equal(closed))

	fmt.Println(open.Year(), open.Month(), int(open.Month()), open.Day(), open.Hour(), open.Weekday())
	fmt.Println(open.Format("02 Jan 2006, 15:04"), "|", open.Format(time.DateOnly))
	fmt.Println(open.Unix(), time.Unix(open.Unix(), 0).UTC())

	cet := time.FixedZone("CET", 3600)
	there := open.In(cet)
	fmt.Println(there, there.Equal(open), there == open)

	fmt.Println(open.Truncate(time.Hour).Format(time.TimeOnly))

	var never time.Time
	fmt.Println(never.IsZero(), never.Year(), time.Unix(0, 0).IsZero())
}
```

```text
1h30m30s 1.5083333333333333 90.5 5430000
true true false
2026 July 7 4 10 Saturday
04 Jul 2026, 10:15 | 2026-07-04
1783160100 2026-07-04 10:15:00 +0000 UTC
2026-07-04 11:15:00 +0100 CET true false
10:00:00
true 1 false
```

| Question | Answer |
| --- | --- |
| How long between two moments? | `b.Sub(a)`. Until now: `time.Since(a)` |
| Later or earlier? | `t.Add(d)`, and with a minus for earlier |
| Which one was first? | `After`, `Before`, `Equal`, `Compare` |
| What does the calendar say? | `Year`, `Month`, `Day`, `Weekday`, `Hour`, ... |
| As a text? | `Format`. The pattern is always **this** moment: 2 January 2006, 15:04:05. Write it as you want to see yours |
| As a number? | `Unix()` gives the seconds since 1970, `UnixMilli()` the milliseconds. Back with `time.Unix(s, 0)` |
| What does the clock show elsewhere? | `t.In(zone)`. **The moment stays the same**, only the hands differ. `time.LoadLocation("Europe/Oslo")` knows summer time, `time.FixedZone` doesn't |
| Was it ever set? | `t.IsZero()` |
| Midnight, three days ago? | `y, m, d := t.Date()`, then `time.Date(y, m, d-3, 0, 0, 0, 0, t.Location())`. A day 0 or -2 is allowed, Go goes back into the last month |

Don't subtract `3*24*time.Hour` for that. When the clocks change, a day has 23 or 25 hours.

**A `time.Time` from `time.Now()` carries two clocks.** One is the clock on the wall. It can be set, even backwards. The other one is a stopwatch that only ever runs forward (**monotonic**). `Sub` and `time.Since` take the stopwatch, so a measured time is never negative. But the stopwatch gets lost as soon as you make a number or a text out of it: `UnixMilli`, `Format`, JSON. So never measure how long something took with the difference of two `UnixMilli`.

Three traps:

- **`==` also compares the zone.** The two are the same moment, but `==` says `false`. So always `Equal`.
- **"Not set" is the year 1**, not 1970. `time.Since(never)` gives you 292 years, the largest length there is. So ask `IsZero` before you calculate, or your report says "last backup 106751 days ago".
- **`Hours()` and `Minutes()` have a fraction** (`float64`), `Milliseconds()` is a whole number.

With months, there is one more trap, 31 January plus one month. It waits in [A job scheduler](/programming/go/45-job-scheduler/).

### Different kinds in one stream

Events come one after the other, each of its own kind. First read only the kind, and keep the rest raw:

```go title="events/main.go"
package main

import (
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"strings"
)

type event struct {
	Kind string          `json:"kind"`
	Data json.RawMessage `json:"data"`
}

func main() {
	stream := strings.NewReader(`
		{"kind":"order","data":{"table":4,"thing":"latte"}}
		{"kind":"temperature","data":91.5}
		{"kind":"party","data":[1,2,3]}
	`)
	d := json.NewDecoder(stream)
	for {
		var e event
		if err := d.Decode(&e); errors.Is(err, io.EOF) {
			break
		} else if err != nil {
			fmt.Println("broken stream:", err)
			break
		}
		switch e.Kind {
		case "order":
			var o struct {
				Table int
				Thing string
			}
			err := json.Unmarshal(e.Data, &o)
			fmt.Println("order:", o.Table, o.Thing, err)
		case "temperature":
			var t float64
			err := json.Unmarshal(e.Data, &t)
			fmt.Println("temperature:", t, err)
		default:
			fmt.Println("unknown, skipped:", e.Kind)
		}
	}
}
```

```text
order: 4 latte <nil>
temperature: 91.5 <nil>
unknown, skipped: party
```

The `Decoder` reads one value after the other from any `io.Reader`. So this also works with a stream that never ends. This is how `kubectl get pods --watch` hears of changes. **Unknown kinds are skipped, not treated as errors:** then the other side may send something new tomorrow, and your program still runs.

**The other side of this:** a single `Decode` reads **one** value and says nothing about what comes behind it. `{"table":5} rubbish` is accepted. `json.Unmarshal` would complain. If only one value is allowed, call `Decode` a second time and expect `io.EOF`.

**One giant list** in one file, `[{...}, {...}, ...]`, can also be read piece by piece:

```go title="biglist/main.go"
package main

import (
	"encoding/json"
	"fmt"
	"strings"
)

func main() {
	d := json.NewDecoder(strings.NewReader(`[{"item":"tea"},{"item":"cake"},{"item":"latte"}]`))
	if _, err := d.Token(); err != nil { // the opening bracket
		fmt.Println(err)
		return
	}
	for d.More() { // is there another one before the closing bracket?
		var order struct{ Item string }
		if err := d.Decode(&order); err != nil {
			fmt.Println(err)
			return
		}
		fmt.Println(order.Item)
	}
	fmt.Println(d.Token()) // the closing bracket
}
```

```text
tea
cake
latte
] <nil>
```

Only one order at a time lies in the memory, even if the file has 20 GB.

### Version 2 of the JSON package

`encoding/json` is from 2009, and some of its habits can't be changed any more without breaking old programs. So Go 1.27 brought a second package beside it, `encoding/json/v2`. The same inputs again:

```go title="v2/main.go"
package main

import (
	"encoding/json/jsontext"
	"encoding/json/v2"
	"fmt"
	"os"
)

type Order struct {
	Table  int      `json:"table"`
	Things []string `json:"things"`
}

func main() {
	for _, s := range []string{
		`{"TABLE":7}`,
		`{"table":1,"table":2}`,
		`{"table":"4"}`,
	} {
		var o Order
		err := json.Unmarshal([]byte(s), &o)
		fmt.Println(o.Table, err)
	}
	fmt.Println(json.Unmarshal([]byte(`{"tabel":4}`), &Order{}, json.RejectUnknownMembers(true)))

	json.MarshalWrite(os.Stdout, Order{Table: 4}, jsontext.WithIndent("  "))
	fmt.Println()
}
```

```text
0 <nil>
1 jsontext: duplicate object member name "table"
0 json: cannot unmarshal JSON string into Go int within "/table"
json: cannot unmarshal JSON string into Go main.Order: unknown object member name "tabel"
{
  "table": 4,
  "things": []
}
```

`json.MarshalWrite` writes directly into a `Writer`, and the options come at the end. The package is still called `json` in the code, although its path ends in `v2`. `jsontext` is the layer below: it knows only the form (brackets, commas, indents), not your types.

| | `encoding/json` | `encoding/json/v2` |
| --- | --- | --- |
| Large and small letters | don't matter | must match |
| The same name twice | the last one wins | error |
| `omitempty` | leaves out `0` and `false` too | only what is empty **in JSON**: `null`, `""`, `[]`, `{}`. For `0`, take `omitzero` |
| `<`, `>`, `&` | `\u003c` ... | stay as they are |
| `nil` slice | `null` | `[]` |
| Wrong UTF-8 | is replaced | error |
| Order of map keys | sorted | open, `json.Deterministic(true)` sorts |
| `time.Duration` | nanoseconds | error, until you choose a form |
| Settings | on the decoder | as options of each call |
| Stream | `NewDecoder` | `UnmarshalRead`, `UnmarshalDecode` |

"The same name twice" is not a small thing: if two services read `{"user":"guest","user":"admin"}` differently, one checks the guest, and the other serves the admin.

For new programs, take v2. In old ones, change one package at a time, with tests: what was `null` yesterday is `[]` today, and somebody may rely on it.

There is a careful way: call the new functions with the old behaviour, and then switch on one new rule after the other by further options. The last option wins, for example `jsontext.AllowDuplicateNames(false)`.

```go title="careful/main.go"
package main

import (
	jsonv1 "encoding/json" // the old one, under another name
	"encoding/json/v2"
	"fmt"
)

func main() {
	menu := map[string][]string{"cakes": nil}
	old, _ := json.Marshal(menu, jsonv1.DefaultOptionsV1())
	half, _ := json.Marshal(menu, jsonv1.DefaultOptionsV1(), json.FormatNilSliceAsNull(false))
	fmt.Println(string(old), string(half))
}
```

```text
{"cakes":null} {"cakes":[]}
```

The options for the old behaviour stand in the **old** package. So you need both, one of them under another name.

### YAML for settings

People like to write YAML, because it allows comments. The library doesn't contain it. Take the package of the YAML project, `go.yaml.in/yaml/v3`:

```bash
mkdir -p ~/code/yaml && cd ~/code/yaml
go mod init example.com/yaml
cat > main.go <<'END'
package main

import (
	"bytes"
	"errors"
	"fmt"
	"os"
	"time"

	"go.yaml.in/yaml/v3"
)

type Config struct {
	Listen   string        `yaml:"listen"`
	Timeout  time.Duration `yaml:"timeout"`
	Branches []Branch      `yaml:"branches"`
}

type Branch struct {
	Name string `yaml:"name"`
	URL  string `yaml:"url"`
}

func parse(data []byte) (*Config, error) {
	c := &Config{Listen: "127.0.0.1:8080", Timeout: 2 * time.Second} // defaults
	d := yaml.NewDecoder(bytes.NewReader(data))
	d.KnownFields(true)
	if err := d.Decode(c); err != nil {
		return nil, err
	}
	return c, c.check()
}

// check reports all mistakes at once, not only the first one.
func (c *Config) check() error {
	var errs []error
	if c.Timeout <= 0 {
		errs = append(errs, fmt.Errorf("timeout is %v, must be more than 0", c.Timeout))
	}
	if len(c.Branches) == 0 {
		errs = append(errs, errors.New("branches: at least one, please"))
	}
	for i, b := range c.Branches {
		if b.URL == "" {
			errs = append(errs, fmt.Errorf("branches[%d] (%s): url is missing", i, b.Name))
		}
	}
	return errors.Join(errs...)
}

func main() {
	for _, name := range os.Args[1:] {
		data, err := os.ReadFile(name)
		if err != nil {
			fmt.Println(err)
			continue
		}
		c, err := parse(data)
		if err != nil {
			fmt.Printf("%s: %v\n", name, err)
			continue
		}
		fmt.Printf("%s: %+v\n", name, *c)
	}
}
END
cat > good.yaml <<'END'
# The branches of the Blue Cup
timeout: 5s
branches:
  - name: harbour
    url: http://harbour:8080
END
cat > typo.yaml <<'END'
time_out: 5s
END
cat > bad.yaml <<'END'
timeout: 0s
branches:
  - name: harbour
END
go mod tidy 2>/dev/null; go run . good.yaml typo.yaml bad.yaml
```

```text
go: creating new go.mod: module example.com/yaml
good.yaml: {Listen:127.0.0.1:8080 Timeout:5s Branches:[{Name:harbour URL:http://harbour:8080}]}
typo.yaml: yaml: unmarshal errors:
  line 1: field time_out not found in type main.Config
bad.yaml: timeout is 0s, must be more than 0
branches[0] (harbour): url is missing
```

Three habits make this reading robust:

1. **Defaults first**, then read over them. What isn't in the file keeps its default. (A completely empty file gives the error `io.EOF`. If you want to allow it, ask for it with `errors.Is(err, io.EOF)`.)
2. **Strict:** `KnownFields(true)` finds typing mistakes, with the number of the line.
3. **Check at the start, and report everything at once.** Whoever has three mistakes does not want to restart three times.

YAML has traps of its own: `version: 1.10` is the number 1.1, and `no` is the value "false" for some programs. If the field is a `string` in Go, you get what is written there. And indentation counts.

And `#`: with a space before it, it begins a comment, in the middle of the line too. So `channel: #alerts` is empty, and `pass: ab #12` becomes `ab`, without any message. (`ab#12` stays whole.) Put such values in quotes.

More that you should know, before you read other people's files:

- **Give every field a `yaml` tag.** Without it, `MaxConns` is only found under `maxconns`. A name that doesn't fit is ignored, unless you are strict.
- **`json` tags don't count here.** The types of Kubernetes only have those. For them, there is `sigs.k8s.io/yaml`, which goes by way of JSON.
- **Several documents in one file**, separated by `---`: `yaml.Unmarshal` reads only the first. Take `yaml.NewDecoder(f)` and call `Decode` until `io.EOF`.
- **Into `map[string]any`**, `0644` becomes the number 420, because it's read as octal. An empty value becomes `nil`.
- **The signs:** `&name` marks a place, `*name` repeats it, `<<: *name` mixes it in. What stands in the object itself wins over what is mixed in. `|` keeps the line breaks of a long text, `>` turns them into spaces. A minus behind it, `|-` or `>-`, leaves out the last one. (Repeating repeated things can make gigabytes out of a tiny file. The package notices that and stops.)

### YAML as a tree: read two forms, change one value

Two wishes that a plain struct can't fulfil:

- People write `ports: 80` or `ports: [80, 443]`, and you want to understand both.
- A program shall raise one version number in a file that a person wrote. If you read it into a struct and write it back, all comments are gone, and also every field that your struct doesn't know.

For both, there is **`yaml.Node`**, the file as a tree. Each node has a `Kind` (a single value, a list, an object), its `Value`, its `Line`, and its children in `Content`:

```bash
mkdir -p ~/code/nodes && cd ~/code/nodes
go mod init example.com/nodes 2> /dev/null
cat > main.go <<'END'
package main

import (
	"fmt"
	"os"

	"go.yaml.in/yaml/v3"
)

// Ports accepts one number or a list.
type Ports []int

func (p *Ports) UnmarshalYAML(n *yaml.Node) error {
	switch n.Kind {
	case yaml.ScalarNode: // a single value
		var one int
		if err := n.Decode(&one); err != nil {
			return err
		}
		*p = Ports{one}
	case yaml.SequenceNode: // a list
		var many []int // not Ports, or this method would call itself for ever
		if err := n.Decode(&many); err != nil {
			return err
		}
		*p = many
	default:
		return fmt.Errorf("line %d: ports must be a number or a list", n.Line)
	}
	return nil
}

// set changes the value of a key in an object.
func set(object *yaml.Node, key, value string) bool {
	for i := 0; i+1 < len(object.Content); i += 2 { // key, value, key, value, ...
		if object.Content[i].Value == key {
			object.Content[i+1].Value = value
			return true
		}
	}
	return false
}

const file = `# Tom: please ask me first!
image: shop
version: "1.9" # the last good one
owner: tom
`

func main() {
	for _, s := range []string{"ports: 80", "ports: [80, 443]", "ports: {http: 80}"} {
		var c struct{ Ports Ports }
		err := yaml.Unmarshal([]byte(s), &c)
		fmt.Println(c.Ports, err)
	}

	var doc yaml.Node
	if err := yaml.Unmarshal([]byte(file), &doc); err != nil {
		fmt.Println(err)
		return
	}
	fmt.Println("found:", set(doc.Content[0], "version", "1.10")) // Content[0] is the outermost object
	e := yaml.NewEncoder(os.Stdout)
	e.SetIndent(2)
	e.Encode(&doc)
	e.Close()

	out, _ := yaml.Marshal(map[string]any{"version": "1.10", "tags": []string{"hot"}})
	fmt.Print(string(out))
}
END
go mod tidy 2> /dev/null; go run .
```

```text
[80] <nil>
[80 443] <nil>
[] line 1: ports must be a number or a list
found: true
# Tom: please ask me first!
image: shop
version: "1.10" # the last good one
owner: tom
tags:
    - hot
version: "1.10"
```

- `n.Decode(&x)` reads one node into a normal variable. Take a plain type there, not your own.
- In an object, `Content` holds key and value alternately. That's why the loop goes in steps of two.
- **The comments are still there**, and so is the order. Only blank lines and indents may change.
- `yaml.Marshal` writes the other way. A text that looks like a number gets quotes, so that it stays a text.

### Walk through directories

You know `filepath.WalkDir` from the [disk report](/programming/go/15-project-disk-report/). If your function takes an **`fs.FS`** instead of a path, it works with a real directory, with embedded files, with a ZIP file, and in tests with a map in memory. Two limits: it can only **read**, and its paths always have `/`, without `/` at the beginning and without `..`. (For these paths, there is the package `path`, not `filepath`.)

```go title="fsys/main.go"
package main

import (
	"fmt"
	"io/fs"
	"path"
	"testing/fstest"
)

func reports(fsys fs.FS) ([]string, error) {
	var found []string
	err := fs.WalkDir(fsys, ".", func(p string, d fs.DirEntry, err error) error {
		if err != nil {
			return err
		}
		if !d.IsDir() && path.Ext(p) == ".json" {
			found = append(found, p)
		}
		return nil
	})
	return found, err
}

func main() {
	fsys := fstest.MapFS{
		"2026/july.json": {Data: []byte("{}")},
		"2026/note.txt":  {},
		"old/may.json":   {},
	}
	fmt.Println(reports(fsys))
	// The real one: reports(os.DirFS("/var/reports")), or root.FS()
}
```

```text
[2026/july.json old/may.json] <nil>
```

- **`fstest.MapFS`** is a file system in memory: the name of the file, then its content. For tests, nothing else is needed.
- **`path`, not `filepath`:** inside an `fs.FS`, the separator is always `/`, on Windows too.
- **More from `path`:** `path.Dir("a/b.txt")` is the directory (`a`, and for `b.txt` alone it's `.`), `path.Base` the last part, `path.Join` puts together.
- **Which names are allowed?** No `/` at the beginning or end, no `..`, no `//`. A single `.` is the root. `fs.ValidPath(name)` checks it. A wrong name gives an error: `invalid argument` with `os.DirFS`, `file does not exist` with `MapFS` and embedded files.
- **Large files:** `fsys.Open(name)` gives you a file that you read piece by piece, for example with `io.Copy(hash, f)`, and must close. `fs.ReadFile` takes the whole one at once.
- **`os.DirFS("/var/reports")`** makes an `fs.FS` out of a real directory.
- **Your own `fs.FS`** is easy. The interface has a single method, `Open(name string) (fs.File, error)`, and an `fs.File` can do `Stat`, `Read` and `Close`. So a type that embeds an `fs.FS` and replaces `Open` can count, log or refuse.
- **`os.ReadDir`** sorts by name, but as text: `disk10` stands before `disk9`.

## Worked example: one mistake in 2 GB

A supplier sends a file with two million orders, one JSON per line. Somewhere in it, something is broken. **What must the program be able to do?** Little memory. Not stop at the first mistake. And say **where** it is.

**Step 1: line by line or `Decoder`?** After a broken value, the `Decoder` does not know where the next one begins. With one JSON per line, a broken line harms only itself. So: scanner. **Step 2: count the lines** for the message. **Step 3: a limit for mistakes.** If each line is broken, it's the wrong file.

(With a `Decoder` in a loop, there is a trap: after broken JSON, **every** further `Decode` returns the same error. `continue` then runs in a circle for ever, with a whole processor core. Only after a `*json.UnmarshalTypeError`, the wrong kind of value, may you go on, because this value was read to its end.)

```go title="import/main.go"
package main

import (
	"bufio"
	"encoding/json"
	"fmt"
	"io"
	"strings"
)

type Order struct {
	ID    int `json:"id"`
	Cents int `json:"cents"`
}

func read(r io.Reader, maxBad int, use func(Order)) (good, bad int, err error) {
	s := bufio.NewScanner(r)
	s.Buffer(nil, 1<<20)
	for line := 1; s.Scan(); line++ {
		if len(s.Bytes()) == 0 {
			continue
		}
		var o Order
		err := json.Unmarshal(s.Bytes(), &o)
		if err == nil && o.ID == 0 {
			err = fmt.Errorf("id is missing")
		}
		if err != nil {
			bad++
			fmt.Printf("line %d: %v: %.40s\n", line, err, s.Text())
			if bad > maxBad {
				return good, bad, fmt.Errorf("stopped after %d broken lines", bad)
			}
			continue
		}
		good++
		use(o)
	}
	return good, bad, s.Err()
}

func main() {
	file := `{"id":1,"cents":450}
{"id":2,"cents":300
{"cents":520}

{"id":5,"cents":100}`
	sum := 0
	fmt.Println(read(strings.NewReader(file), 10, func(o Order) { sum += o.Cents }))
	fmt.Println("sum", sum)
	fmt.Println(read(strings.NewReader("<html>\n<body>\n"), 1, func(Order) {}))
}
```

```text
line 2: unexpected end of JSON input: {"id":2,"cents":300
line 3: id is missing: {"cents":520}
2 2 <nil>
sum 550
line 1: invalid character '<' looking for beginning of value: <html>
line 2: invalid character '<' looking for beginning of value: <body>
0 2 stopped after 2 broken lines
```

**Step 4: remember the last message.** `invalid character '<'` nearly always means: you expected JSON and got an HTML page, usually an error page or a login. Now you will recognise it at once.

## Demo lab: kill the writer

Time: 20 minutes. You make the power failure yourself, with `kill -9`, and count half files.

1. A program that writes the same file again and again, in the normal way or in the safe way:

   ```bash
   mkdir -p ~/code/power && cd ~/code/power
   cat > main.go <<'END'
   package main

   import (
   	"bytes"
   	"os"
   )

   func main() {
   	data := bytes.Repeat([]byte("price list\n"), 500_000)
   	for {
   		if os.Args[1] == "safe" {
   			os.WriteFile("list.tmp", data, 0o644)
   			os.Rename("list.tmp", "list")
   		} else {
   			os.WriteFile("list", data, 0o644)
   		}
   	}
   }
   END
   go build -o writer main.go
   ```

2. Kill it 40 times at some moment, and look at the size each time:

   ```bash
   cd ~/code/power
   for way in normal safe; do
     half=0
     for i in $(seq 40); do
       ./writer $way & p=$!
       sleep 0.0$((RANDOM % 8 + 2))
       kill -9 $p; wait $p 2>/dev/null
       [ -f list ] && [ "$(stat -c %s list)" != 5500000 ] && half=$((half+1))
     done
     echo "$way: $half of 40 are half"; rm -f list list.tmp
   done 2>/dev/null
   ```

   ```text title="Example run"
   normal: 40 of 40 are half
   safe: 0 of 40 are half
   ```

   Your number for "normal" will be different. The one for "safe" will not.

3. Why was no `Sync` needed here? Because only the program died, not the computer. What was written is in the memory of the system, and it still brings it to the disk. Only a power failure needs `Sync`.

## Exercises

**Recall**

1. Why must struct fields begin with a capital letter for JSON?
2. What does `rename` promise, and on what condition?
3. How do you distinguish "tip 0" from "no tip given"?

**Apply**

4. Write a program that prints the longest line of a large file, with little memory.
5. Write a type `Seconds` that reads `"5s"` from JSON as a duration.
6. Extend [the settings from three places](/programming/go/27-command-line-tools/#settings-from-three-places) by a JSON file, whose name is in `CUP_CONFIG`.

**Troubleshoot**

7. After `json.Unmarshal`, all fields are empty, and there is no error. Name three possible reasons.
8. `invalid character '<' looking for beginning of value`: what did the server send?
9. A program writes 100 lines with `bufio.NewWriter`. The file contains 0 bytes. What is missing?

**Design**

10. A service writes its state every second. A crash may lose at most one second. With `Sync` or without?
11. Settings: JSON, YAML, or only environment variables? For which program do you take which?
12. An API of yours returns a new field tomorrow. What must the clients do so that they don't break?

<details>
<summary>Solutions</summary>

1. `encoding/json` is another package and can only see exported names.
2. The change of the name is one single step: a reader sees old or new. Condition: both are on the same file system.
3. With a pointer, `*int`: `nil` is "not given".
4. A `bufio.Scanner` with `s.Buffer(nil, 1<<20)`, and `if len(s.Bytes()) > len(longest) { longest = append(longest[:0], s.Bytes()...) }`. The copy is needed, because the scanner uses its memory again. `s.Err()` at the end.
5. `type Seconds time.Duration`, `func (s *Seconds) UnmarshalText(b []byte) error { d, err := time.ParseDuration(string(b)); *s = Seconds(d); return err }`.
6. In `load`, after the defaults and before the environment: if `getenv("CUP_CONFIG")` is not empty, open the file, and decode it with `DisallowUnknownFields` into a struct of its own, with `Server string` and `Timeout Seconds` (the type from exercise 5), filled with the defaults. Then copy both into `s`. Directly into `s`, `"5s"` would be an error, because `time.Duration` wants nanoseconds. Wrap errors with the name of the file.
7. Names or tags don't match, the fields begin with small letters, the JSON has one more level around it (`{"data": {...}}`). `DisallowUnknownFields` shows it.
8. HTML: an error page of a proxy, a login page, a wrong address. Look at the status code and at the content type first.
9. `w.Flush()`.
10. If only the program can crash: without. If power failures count too: with `Sync`, once per second is cheap.
11. Environment for programs in containers with few settings. YAML if people write lists and need comments. JSON if programs write it. Whatever you take: strict, with defaults and a check.
12. Skip unknown fields. Strict reading is for your own settings, not for the answers of others.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run `bash ~/learn/labs/programming/go/28-files-and-json/break.sh`. It makes `~/code/broken28`. Start it with `go run .`

**What Lena reports:** "The program raises all prices in `menu.json` by 10 cents. The tea is in the new file with 10 cents, although it says 300 in the old one. And in the new file, the last items are missing."

It should print `4 items, 1660 cents`, and `new.json` should contain all four.

<details>
<summary>Solution</summary>

1. The file says `"cent": 300` for the tea, a typing mistake. The program skips unknown names without a word. Put `d.DisallowUnknownFields()` in, then it says: `json: unknown field "cent"`. Repair `menu.json`.
2. The result is written through a `bufio.Writer`, and nobody calls `Flush`. The file is empty or ends in the middle. Call `w.Flush()` before closing, and check both errors.
3. While you are there: `os.Create("new.json")` empties the old file first. Write next to it and rename.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? A file has 50 GB. Which one reads it with little memory?
- `os.ReadFile`
+ `bufio.Scanner`
- `io.ReadAll`
! The two others want everything at once.

? What is forgotten most often with a `bufio.Writer`? Type the method.
= Flush
! Without it, the last piece stays in memory.

? How do you replace a file so that nobody ever sees half of it?
- `os.WriteFile` with 0o644
+ Write a new file next to it, then `os.Rename`
- Delete it first, then write
! On the same file system, renaming is one single step.

? The JSON contains `"tabel": 4`, your tag says `table`. What does `json.Unmarshal` do?
- It returns an error
+ It skips the unknown name
- It fills the field anyway
! `DisallowUnknownFields` makes it strict.

? What does `encoding/json` make of a nil slice?
+ null
- []
- Nothing
! Version 2 writes `[]`.

? Which type does a number get in a `map[string]any`? Type it.
= float64
! Large whole numbers lose their last digits.

? What does `f.Sync()` do?
- It closes the file
+ It waits until the content is really on the disk
- It writes the buffer of `bufio`
! Important if the power may fail.

? A file name comes from a web request. What do you use?
- `strings.Contains(name, "..")`
+ `os.OpenRoot`
- `filepath.Join`
! It does not even let symbolic links lead out.

? The error is `invalid character '<' looking for beginning of value`. What did you probably get?
- Damaged JSON
+ An HTML page
- An empty answer
! Often the error page of a proxy or a login.

? What is new in `encoding/json/v2`?
+ The same name twice in an object is an error
- It reads YAML too
- Fields may begin with small letters
! It also distinguishes large and small letters.
```

## Common mistakes

- **`os.ReadFile` for anything.** For a log file or an upload, the size is decided by others.
- **The error of `Close` thrown away when writing.**
- **Settings read without strictness.** The typing mistake is found months later.
- **`map[string]any` out of laziness.** Each access then needs a type check. A struct with the three fields you need is shorter.
- **Temporary file in `/tmp`, then `rename`.** It often fails, or worse: only on the server.

## In production

- **Limit what you read.** `io.LimitReader(r, 10<<20)` in front of the decoder. Otherwise one request fills your memory.
- **The content of a settings file is never quite right.** `tool -check-config` as an option saves nights: check it in the pipeline, before it goes to the server.
- **Kubernetes mounts settings as symbolic links** and replaces them in one step, with exactly the trick from above.
- **Secrets:** file mode `0o600`, and never print the whole settings struct into the log.

## The same idea in other languages

- **[Python](/programming/python/24-data-formats/):** `json.load`, and for checking `pydantic`. Safe writing goes the same way: temporary file and `os.replace`.
- **[Rust](/programming/rust/36-data-formats/):** `serde` with `#[derive(Deserialize)]`. `deny_unknown_fields` makes it strict, and `Option<T>` stands for "perhaps not given".
- **Java and C#:** Jackson and `System.Text.Json` do the same with annotations.

## Oral questions

1. *How do you process a file that is larger than the memory?* Strong answer: `io.Reader`, scanner or copy, fixed buffer, `Err`. ([Large files](#large-files-piece-by-piece))
2. *How do you write a file safely?* Strong answer: temporary file in the same directory, `Sync`, `Close`, `Rename`, sync the directory. ([Never half](#write-a-file-that-is-never-half))
3. *Name some traps of JSON in Go.* Strong answer: unknown fields, zero or missing, `null` for nil slices, `float64`, small letters. ([Traps](#what-the-json-does-not-say))
4. *How do you read settings?* Strong answer: defaults, strict, check everything, all mistakes at once, fail at the start. ([YAML](#yaml-for-settings))
5. *What does JSON v2 change?* Strong answer: duplicate names, letters, nil slices, UTF-8, options per call, streams. ([Version 2](#version-2-of-the-json-package))

## Cheat sheet

| Task | Code |
| --- | --- |
| Read whole, write whole | `os.ReadFile(p)`, `os.WriteFile(p, b, 0o644)` |
| Line by line | `s := bufio.NewScanner(f); for s.Scan() {...}; s.Err()` |
| Copy | `io.Copy(dst, src)` |
| Write at the end of a file | `os.OpenFile(name, os.O_APPEND\|os.O_CREATE\|os.O_WRONLY, 0o644)` |
| Check sum of a large file | `h := sha256.New(); io.Copy(h, f); fmt.Sprintf("%x", h.Sum(nil))` |
| Limit | `io.LimitReader(r, 10<<20)` |
| Safe | `CreateTemp`, `Write`, `Sync`, `Close`, `Rename` |
| Only inside a directory | `root, err := os.OpenRoot(dir)` |
| JSON | `json.Unmarshal(b, &v)`, `json.Marshal(v)` |
| Strict | `d := json.NewDecoder(r); d.DisallowUnknownFields()` |
| Tags | `json:"name,omitempty"`, `omitzero`, `string`, `"-"` |
| Later | `json.RawMessage` |
| v2 | `json.UnmarshalRead(r, &v, json.RejectUnknownMembers(true))` |
| YAML strict | `d := yaml.NewDecoder(r); d.KnownFields(true)` |

## Primary sources

- [Package `encoding/json`](https://pkg.go.dev/encoding/json) and [`encoding/json/v2`](https://pkg.go.dev/encoding/json/v2)
- [Package `bufio`](https://pkg.go.dev/bufio), [`io`](https://pkg.go.dev/io), [`os`](https://pkg.go.dev/os)
- [The Go blog: Traversal-resistant file APIs](https://go.dev/blog/osroot)
- [RFC 8259: JSON](https://www.rfc-editor.org/rfc/rfc8259)
- [The YAML package](https://pkg.go.dev/go.yaml.in/yaml/v3)

```next
Tom trips over the cable again, on purpose this time. The light comes back, the program starts, the tea costs 310 cents.
Your files are safe. But the numbers in them come from others: from the supplier's server, 2,000 kilometres away. Today it answers in 80 ms, tomorrow in 40 seconds, and the day after tomorrow only with every third request. Your program waits politely. How long?
/programming/go/29-http-clients/ | HTTP clients
```
