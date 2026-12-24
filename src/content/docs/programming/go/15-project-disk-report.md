---
title: "Project: disk report"
description: Build a complete command line tool that finds what fills a disk. Real disk use, hard links, sparse files, permission errors, packages and options.
sidebar:
  label: "Project: disk report"
  order: 15
---

*Tested with Go 1.27.5 on Linux (x86-64). Time: about 3 hours.*

```story
"The disk of the station server is 97 percent full," says Tom's voice at the other end of the line. "At 100 percent, the shop can't save any orders. That will be tomorrow around noon."
What is on it? "Everything," says Tom. "For six years."
You could click through directories the whole evening. Or you write a tool that you will still use in ten years. You make tea. It becomes a long, good evening.
```

```guess
? A file is shown with a size of 1 GB. How much space does it take on the disk?
- 1 GB, of course
- A bit more than 1 GB
+ That can't be said from the size. It could be 0
! A file can have **holes**: places where nothing was ever written. The size says how far one can read. The space on the disk is another number. A tool that ignores this gives you wrong alarms. Yours will know it.
```

## The basics first

This is your first project. There is no new part of the language in it. You use everything from the last seven lessons together: [types](/programming/go/09-structs-and-methods/), [interfaces](/programming/go/10-interfaces/), [errors](/programming/go/11-errors/), [packages](/programming/go/13-packages-and-modules/).

You type `dr -n 2 /tmp/station`, and this is what we want to see:

```text norun
total 24.5 MB in 9 files

largest directories
   19.1 MB  backup
    3.4 MB  logs
...
```

The way there, in small steps. After each one, something runs:

```mermaid
flowchart LR
  A["1 walk through the tree"] --> B["2 real size on disk"] --> C["3 add up for each directory"] --> D["4 only the biggest n"] --> E["5 print nicely"] --> F["6 options and exit codes"]
```

Work like this in real life too: never write 300 lines and then run them for the first time.

:::tip[How to use this page]
Read each step, then try to write the code **before** you open mine. It is fine if yours looks different. If it gives the same numbers, it is right.
:::

## Why this matters

`du` and `sort` answer the question too: `du -xk /srv | sort -n | tail`. Why build our own? Because at this size, a project is big enough to be real and small enough to finish. And because you will meet four problems that every tool has that looks at real computers: missing permissions, files that vanish while you look, special cases of the file system, and numbers that must be right.

## Objectives

After this project you can:

- plan a tool in steps, and cut it into packages
- walk through a directory tree, and go on in spite of errors
- explain size, blocks, holes and hard links, and count correctly
- keep the biggest `n` things out of millions, with little memory
- give a tool options, clean output and honest exit codes
- check your own result against a known tool

## Prerequisites

- Lessons [8](/programming/go/08-pointers/) to [14](/programming/go/14-iterators/)
- Helpful: files, links and permissions from the [Linux course](/linux/)

## Mental model

```boxes
title Three parts, and what each one knows
row main.go
seg options, output, exit code | knows people | blue
row scan
seg walks and counts | knows the file system | green
row internal/human
seg 1048576 becomes "1.0 MB" | knows numbers | orange
```

`scan` prints nothing and ends nothing. It gives back data. So the same package could serve a web page tomorrow.

## Step 0: something to look at

A tool needs a test case whose answer you **know**. We build a small station server:

```bash
mkdir -p ~/code/dr && cd ~/code/dr
go mod init example.com/dr
cat > tree.sh <<'END'
#!/usr/bin/env bash
# Makes a small tree with known sizes in /tmp/station.
set -euo pipefail
rm -rf /tmp/station
mkdir -p /tmp/station/{logs/old,backup,web/img}
cd /tmp/station
head -c 3000000 /dev/zero > logs/shop.log
head -c 500000  /dev/zero > logs/old/shop.log.1
head -c 20000000 /dev/zero > backup/monday.tar
ln backup/monday.tar backup/latest.tar
head -c 1500000 /dev/zero > web/img/cake.jpg
head -c 700000  /dev/zero > web/img/latte.jpg
echo "<h1>Blue Cup</h1>" > web/index.html
truncate -s 1G backup/holes.img
ln -s /etc web/etc
END
bash tree.sh
ls -lh /tmp/station/backup | awk 'NR > 1 { print $2, $5, $9 }'
du -sh /tmp/station
```

```text
go: creating new go.mod: module example.com/dr
1 1.0G holes.img
2 20M latest.tar
2 20M monday.tar
25M	/tmp/station
```

`ls` shows more than one gigabyte in `backup`. `du` says 25 MB for everything. Who is right? Both. There are two traps in this directory:

```cards
gear | holes.img: a sparse file | Its size is 1 GB, but nothing was ever written into it. The file system only notes "here is nothing". Disk images and databases look like this.
file | latest.tar: a hard link | The same content has two names. If you count it for each name, you count it twice. The number in front of the size shows how many names there are: 2.
```

## Step 1: walk through the tree

The library has `filepath.WalkDir`. It calls a function of yours for everything it finds:

```go title="dr/walk1/main.go"
package main

import (
	"fmt"
	"io/fs"
	"os"
	"path/filepath"
)

func main() {
	err := filepath.WalkDir("/tmp/station", func(path string, d fs.DirEntry, err error) error {
		if err != nil {
			return err
		}
		fmt.Println(d.Type(), path)
		return nil
	})
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
```

```bash
cd ~/code/dr && go run ./walk1
```

```text
d--------- /tmp/station
d--------- /tmp/station/backup
---------- /tmp/station/backup/holes.img
---------- /tmp/station/backup/latest.tar
---------- /tmp/station/backup/monday.tar
d--------- /tmp/station/logs
d--------- /tmp/station/logs/old
---------- /tmp/station/logs/old/shop.log.1
---------- /tmp/station/logs/shop.log
d--------- /tmp/station/web
L--------- /tmp/station/web/etc
d--------- /tmp/station/web/img
---------- /tmp/station/web/img/cake.jpg
---------- /tmp/station/web/img/latte.jpg
---------- /tmp/station/web/index.html
```

Your function gets three things: the **path**, the entry **`d`** (name and kind), and an **`err`** if something could not be read. The first column shows the kind: `d` is a directory, `L` a symbolic link, only dashes mean a normal file.

**Search for a pattern:** `filepath.Match("*.log", d.Name())` says whether a name fits. In `WalkDir`, this finds logs at **any** depth. `filepath.Glob("/srv/*/*.log")` only looks at exactly the levels that you wrote down.

**Special rights**, for example "runs as root" (setuid), are bits of their own in Go: `info.Mode()&fs.ModeSetuid != 0`. They aren't in `Mode().Perm()`, and not at the place where `chmod 4755` has them.

`web/etc` is a link to `/etc`, and `WalkDir` did **not** follow it. That's good. Otherwise it would count things that are not here, and with a link to the parent directory, it would walk in circles forever.

This also counts for the **beginning**: if you call `WalkDir` with a link, you get only the link and nothing else. If you want to allow a link there, first find out where it leads: `root, err = filepath.EvalSymlinks(root)`. Our program does it more simply: it refuses a link with a clear message.

Two small things. `d.Type().IsRegular()` asks "is it a normal file?". And if even the beginning can't be read, `d` is `nil`. So always look at `err` before you touch `d`.

`WalkDir` goes through each directory in the order of the **names**, and a directory comes before its content. So the output is the same each time.

What your function returns decides how it goes on:

| Return value | Effect |
| --- | --- |
| `nil` | go on |
| `fs.SkipDir` | do not go into this directory. (Returned for a **file**, it skips the rest of the directory in which the file lies. To leave out one file, return `nil`) |
| `fs.SkipAll` | stop, but it is not an error |
| any other error | stop, `WalkDir` returns it |

Look at `if err != nil { return err }`. With this line, **one** forbidden directory stops the whole report. For our tool, it is wrong. We will collect the errors and go on.

## Step 2: how big is it really?

`d.Info()` gives you `fs.FileInfo` with `Size()`. This is the size that `ls` shows. Name and kind were free, because they stand in the directory itself. `Info` costs one more question to the system for each file. (The older `filepath.Walk` always asks it, so `WalkDir` is faster.) For the space on the disk, we have to ask Linux itself:

```go title="dr/size1/main.go"
package main

import (
	"fmt"
	"os"
	"syscall"
)

func main() {
	for _, name := range []string{"monday.tar", "latest.tar", "holes.img"} {
		info, err := os.Lstat("/tmp/station/backup/" + name)
		if err != nil {
			fmt.Println(err)
			continue
		}
		st, ok := info.Sys().(*syscall.Stat_t)
		if !ok {
			fmt.Println("not on this system")
			continue
		}
		fmt.Printf("%-11s size=%-11d disk=%-9d names=%d number=%d\n",
			name, info.Size(), st.Blocks*512, st.Nlink, st.Ino)
	}
}
```

```bash
cd ~/code/dr && go run ./size1
```

```text title="Example run"
monday.tar  size=20000000    disk=20000768  names=2 number=753850
latest.tar  size=20000000    disk=20000768  names=2 number=753850
holes.img   size=1073741824  disk=0         names=1 number=753856
```

- **`os.Lstat`** asks about the file itself. `os.Stat` would follow a symbolic link.
- **`info.Sys()`** returns `any`: the raw data of the system. With a [type assertion](/programming/go/10-interfaces/#what-is-inside-type-assertion), we get the Linux form of it.
- **`Blocks`** counts pieces of **512 bytes**, always, no matter how big the blocks of the file system are.
- **`Nlink`** is the number of names. **`Ino`** is the number of the file inside its file system. Two names with the same `Ino` (and the same device `Dev`) are the same file.

Now we know the rules: count `Blocks*512`, and count each pair of `Dev` and `Ino` only once.

## Step 3: the package `scan`

```go title="dr/scan/scan.go"
// Package scan measures how much disk space a directory tree uses.
package scan

import (
	"cmp"
	"fmt"
	"io/fs"
	"os"
	"path/filepath"
	"slices"
	"syscall"
)

// Entry is a file or a directory with its space on the disk.
type Entry struct {
	Path  string
	Bytes int64
}

// Report is the result of a scan.
type Report struct {
	Total  int64
	Files  int
	Dirs   []Entry // every directory with everything below it, biggest first
	Top    []Entry // the biggest files, biggest first
	Errors []error // places that could not be read
}

type fileID struct{ dev, ino uint64 }

// Dir scans root and keeps the biggest top files. It stays on the file
// system of root and does not follow symbolic links. Unreadable places
// are collected in Report.Errors, also an unreadable root. The error is
// only set if root does not exist or is not a directory.
func Dir(root string, top int) (*Report, error) {
	root = filepath.Clean(root) // "/tmp/station/" becomes "/tmp/station": addToParents compares
	info, err := os.Lstat(root) // a link is refused: WalkDir would not follow it
	if err != nil {
		return nil, err
	}
	if !info.IsDir() {
		return nil, fmt.Errorf("scan %s: not a directory", root)
	}
	home, ok := info.Sys().(*syscall.Stat_t)
	if !ok {
		return nil, fmt.Errorf("scan %s: no disk information on this system", root)
	}

	r := &Report{}
	dirs := map[string]int64{}
	seen := map[fileID]bool{}

	walk := func(path string, d fs.DirEntry, err error) error {
		if err != nil {
			r.Errors = append(r.Errors, err)
			return nil
		}
		info, err := d.Info()
		if err != nil {
			r.Errors = append(r.Errors, err)
			return nil
		}
		st := info.Sys().(*syscall.Stat_t)
		if st.Dev != home.Dev {
			if d.IsDir() {
				return fs.SkipDir
			}
			return nil
		}
		if d.IsDir() {
			dirs[path] += 0 // empty directories count too
		} else {
			r.Files++
			id := fileID{uint64(st.Dev), st.Ino}
			if st.Nlink > 1 && seen[id] {
				return nil
			}
			seen[id] = st.Nlink > 1
		}

		bytes := st.Blocks * 512
		r.Total += bytes
		addToParents(dirs, root, path, d.IsDir(), bytes)
		if !d.IsDir() {
			r.Top = keepTop(r.Top, Entry{path, bytes}, top)
		}
		return nil
	}
	if err := filepath.WalkDir(root, walk); err != nil {
		return nil, err
	}

	for path, bytes := range dirs {
		r.Dirs = append(r.Dirs, Entry{path, bytes})
	}
	slices.SortFunc(r.Dirs, bigger)
	return r, nil
}

// addToParents adds bytes to every directory from path up to root.
func addToParents(dirs map[string]int64, root, path string, isDir bool, bytes int64) {
	if !isDir {
		path = filepath.Dir(path)
	}
	for {
		dirs[path] += bytes
		if path == root {
			return
		}
		path = filepath.Dir(path)
	}
}

// bigger sorts by size, and by name if the size is the same.
func bigger(a, b Entry) int {
	return cmp.Or(cmp.Compare(b.Bytes, a.Bytes), cmp.Compare(a.Path, b.Path))
}

// keepTop puts e into the sorted list and cuts the list to n entries.
func keepTop(list []Entry, e Entry, n int) []Entry {
	i, _ := slices.BinarySearchFunc(list, e, bigger)
	if i >= n {
		return list
	}
	list = slices.Insert(list, i, e)
	return list[:min(len(list), n)]
}
```

That's a lot at once. Let's go through the interesting places.

**Errors are data here.** In `walk`, no error stops the work. They are collected, and the user learns at the end that the report has gaps. Only if `root` itself is missing is there nothing to report.

**Files vanish.** Between "there is a file" and `d.Info()`, somebody can delete it. On a living server, this happens all the time. So `Info` returns an error, and it must not be a disaster.

**`home.Dev`**: each mounted disk has its own number. If the number changes, we are on another disk, and that does not help us with *this* full one. `du` has the option `-x` for it.

**`addToParents`** climbs up:

```scene
title 500 KB travel up to the root
f file 0,1.2 "shop.log.1" "500 KB"
o folder 35,1.2 "logs/old" "+500 KB"
l folder 70,1.2 "logs" "+500 KB"
r server 100,0 "station" "+500 KB"
step The file lies in `logs/old`. | f>o "500 KB" blue | hi o
step But whoever looks at `logs` wants to see it too. | o>l "500 KB" green | hi l
step And it belongs to the total. At the root, we stop. | l>r "500 KB" orange | hi r
```

**`keepTop`** never has more than `n` entries. A disk can have 20 million files. To store all of them only to show ten would need gigabytes. `BinarySearchFunc` finds the right place in the sorted list, `Insert` puts the new one there, and the last one falls off.

**`cmp.Or`** returns the first value that is not zero. So: first compare the sizes, and only if they are equal, the names. This gives the same order on each run, although the map has none.

**`seen`** contains only files with several names. For all others we would fill the memory for nothing... or would we? Look again: `seen[id] = st.Nlink > 1` writes an entry for **every** file. It is right, but wasteful. You will repair this in the exercises.

## Step 4: numbers for people

```go title="dr/internal/human/human.go"
// Package human formats numbers for people.
package human

import "fmt"

// Bytes returns n as a short text, such as 1.5 MB. One KB is 1024 bytes.
func Bytes(n int64) string {
	if n < 1024 {
		return fmt.Sprintf("%d B", n)
	}
	value, unit := float64(n)/1024, 0
	for value >= 1023.95 && unit < 4 {
		value /= 1024
		unit++
	}
	return fmt.Sprintf("%.1f %cB", value, "KMGTP"[unit])
}
```

Why `1023.95` and not `1024`? Because `1023.99` would be rounded to `1024.0 KB`. With this limit, it becomes `1.0 MB`. Such details separate a tool from a sketch.

## Step 5: the program

```go title="dr/main.go"
// Dr shows what fills a disk.
package main

import (
	"errors"
	"flag"
	"fmt"
	"io"
	"os"
	"path/filepath"

	"example.com/dr/internal/human"
	"example.com/dr/scan"
)

var (
	errPartial = errors.New("some places could not be read")
	errUsage   = errors.New("wrong options")
)

func main() {
	err := run(os.Args[1:], os.Stdout, os.Stderr)
	switch {
	case err == nil, errors.Is(err, flag.ErrHelp):
		// All well, or the user only asked for help. The program ends with 0.
	case errors.Is(err, errPartial):
		os.Exit(1)
	case errors.Is(err, errUsage):
		os.Exit(2) // the package flag has already printed the reason
	default:
		fmt.Fprintln(os.Stderr, "dr:", err)
		os.Exit(2)
	}
}

func run(args []string, out, errOut io.Writer) error {
	fl := flag.NewFlagSet("dr", flag.ContinueOnError)
	fl.SetOutput(errOut)
	n := fl.Int("n", 5, "how many entries to show")
	quiet := fl.Bool("q", false, "do not list places that could not be read")
	if err := fl.Parse(args); errors.Is(err, flag.ErrHelp) {
		return err
	} else if err != nil {
		return errUsage
	}
	root := "."
	switch fl.NArg() {
	case 0:
	case 1:
		root = fl.Arg(0)
	default:
		return fmt.Errorf("want one directory, got %d", fl.NArg())
	}
	if *n < 1 {
		return fmt.Errorf("-n must be at least 1, got %d", *n)
	}

	r, err := scan.Dir(root, *n)
	if err != nil {
		return err
	}

	fmt.Fprintf(out, "total %s in %d files\n", human.Bytes(r.Total), r.Files)
	print(out, "largest directories", root, r.Dirs[1:], *n)
	print(out, "largest files", root, r.Top, *n)

	if len(r.Errors) > 0 {
		if !*quiet {
			for _, err := range r.Errors {
				fmt.Fprintln(errOut, "dr:", err)
			}
		}
		fmt.Fprintf(errOut, "dr: %d places could not be read, the numbers are too small\n", len(r.Errors))
		return errPartial
	}
	return nil
}

func print(w io.Writer, title, root string, list []scan.Entry, n int) {
	if len(list) == 0 {
		return
	}
	fmt.Fprintf(w, "\n%s\n", title)
	for _, e := range list[:min(n, len(list))] {
		name, err := filepath.Rel(root, e.Path)
		if err != nil {
			name = e.Path
		}
		fmt.Fprintf(w, "%10s  %s\n", human.Bytes(e.Bytes), name)
	}
}
```

```bash
rm -r walk1 size1
go vet ./... && go build -o dr . && ./dr -n 4 /tmp/station
```

```text
total 24.5 MB in 9 files

largest directories
   19.1 MB  backup
    3.4 MB  logs
    2.1 MB  web
    2.1 MB  web/img

largest files
   19.1 MB  backup/latest.tar
    2.9 MB  logs/shop.log
    1.4 MB  web/img/cake.jpg
  684.0 KB  web/img/latte.jpg
```

New is only the package `flag`:

- `flag.NewFlagSet("dr", flag.ContinueOnError)` makes a set of options with a name. On a mistake, `Parse` returns an error and does not end the program by itself.
- `fl.SetOutput(errOut)` says where the help and the complaints go. `flag.ErrHelp` is what `Parse` returns if somebody typed `-h`.
- `fl.Bool("q", false, "...")` makes an option that is simply there or not. `fl.NArg()` counts what remains after the options.

`fl.Int("n", 5, "...")` makes an option `-n` with the default 5. It returns a **pointer**, because the value is known only after `Parse`. What remains after the options are the arguments: `fl.Arg(0)`. The lesson [Command line tools](/programming/go/27-command-line-tools/) goes into the depth.

`main` is short, and `run` gets everything it needs: arguments and two writers. So a test can call `run` without starting a program. You will do exactly this in the next lesson.

`r.Dirs[1:]` leaves out the first one. It is always the root, and we have already printed the total.

## Step 6: is it right?

A tool that measures must be checked against another one:

```bash
du -sx --block-size=1 /tmp/station | cut -f1
./dr /tmp/station | head -1
cat > /tmp/check.go <<'END'
package main

import (
	"fmt"

	"example.com/dr/scan"
)

func main() {
	r, err := scan.Dir("/usr/share", 1)
	fmt.Println(r.Total, len(r.Errors), err)
}
END
mkdir -p cmd/check && cp /tmp/check.go cmd/check/main.go
go run ./cmd/check
du -sx --block-size=1 /usr/share | cut -f1
rm -r cmd
```

```text title="Example run"
25739264
total 24.5 MB in 9 files
376725504 0 <nil>
376725504
```

The same number, to the byte, for thousands of files with links and directories. **Now** you can trust it.

And the unfriendly cases:

```bash
./dr /no/such/place; echo "exit code $?"
./dr -n zero 2>&1 | head -1
mkdir -p /tmp/station/secret && chmod 000 /tmp/station/secret
```

```text
dr: lstat /no/such/place: no such file or directory
exit code 2
invalid value "zero" for flag -n: parse error
```

`Lstat` looks at a symbolic link itself, `Stat` at the place where it leads. We take `Lstat`, because `WalkDir` does not follow links either: for a link such as `/bin`, you get `not a directory`. Then give the real place: `./dr "$(readlink -f /bin)"`.

If you are not root, the closed directory looks like this:

```bash norun
./dr -n 1 /tmp/station; echo "exit code $?"
```

```text norun
total 24.6 MB in 9 files

largest directories
   19.1 MB  backup

largest files
   19.1 MB  backup/latest.tar
dr: open /tmp/station/secret: permission denied
dr: 1 places could not be read, the numbers are too small
exit code 1
```

Three exit codes, three meanings: 0 is "complete", 1 is "done, but with gaps", 2 is "could not work at all". A script can rely on them.

## The evening at the station

You copy one single file to the server, `scp dr station:/tmp/`, and start it with `sudo`. No installation, no packages. Four seconds later you see it: 61 gigabytes in `var/backups/shop`. Each night a full copy, for six years, and nobody ever deleted one.

:::note[If the numbers do not fit]
`df` says "full", and `dr` finds much less? Then a program probably still holds a **deleted** file open. It has no name any more, so nobody who walks through directories can find it. `sudo lsof +L1` shows it. The space comes back when the program ends. More about it is in the [Linux course](/linux/).
:::

## Exercises

**Recall**

1. Why do we not use `info.Size()`?
2. Why does the report count `latest.tar` as a file, but not its space?
3. What does `return fs.SkipDir` do?

**Apply**

4. Repair the waste: `seen` should only get entries for files with several names.
5. Add an option `-min 1MB`, so that smaller files do not appear in the list. (Begin with plain bytes: `-min 1000000`.)
6. Add a part "by kind": how much space do `.log`, `.jpg` and so on use? `filepath.Ext(path)` gives the ending.
7. Add `-older 365`: count only files that have not been changed for 365 days. `info.ModTime()` and `time.Since` help.

**Troubleshoot**

8. Somebody changes `r.Errors = append(...)` in `walk` into `return err`. What does a user without root rights see?
9. `dr /proc` shows strange numbers. Why?

**Design**

10. The tool should also run on Windows. What must change, and where?
11. The scan of a disk with 40 million files takes 6 minutes. What would you try? What could be the limit?
12. Tom wants a report every night by mail. What do you change in `dr`, and what not?

<details>
<summary>Solutions</summary>

1. It ignores holes, and it ignores that space is given out in whole blocks. We want to know what is **used**.
2. It is a name for the same content. The space was already counted with the first name.
3. It leaves out this directory with everything in it and goes on with the next one.
4. In place of the two lines:

    ```go norun
    if st.Nlink > 1 {
    	id := fileID{uint64(st.Dev), st.Ino}
    	if seen[id] {
    		return nil
    	}
    	seen[id] = true
    }
    ```

5. `minBytes := fl.Int64("min", 0, "ignore files smaller than this many bytes")`, one more parameter for `scan.Dir`, and `if bytes >= minBytes` before `keepTop`. With a third parameter, a struct `Options` is nicer.
6. A map `byExt map[string]int64` in the report: `r.ByExt[strings.ToLower(filepath.Ext(path))] += bytes`. Files without an ending get the key `""`. Print them as "(none)".
7. In `walk`, for files: `if time.Since(info.ModTime()) < older { return nil }`, with `older := time.Duration(*days) * 24 * time.Hour`.
8. Only an error message about the first closed directory, and no report at all.
9. `/proc` is not a disk. The kernel makes the content up while you read. The files use no blocks at all, and they come and go.
10. `syscall.Stat_t` exists only on Unix. Move the few lines into a function `diskInfo(info) (bytes, id, dev)`, in two files: `disk_unix.go`, with the line `//go:build unix` at the very top, and `disk_windows.go`. For `_windows`, Go chooses the file by the ending of its name. For `_unix` it does not, so the line is needed. ([Lesson 18](/programming/go/18-code-tools/) says more about it.)
11. Read several directories at the same time with goroutines, which helps on fast SSDs. On a single hard disk, the arm is the limit, and more work at once can even slow it down. Measure first.
12. Nothing in the scan. A timer of systemd starts it and sends the output. If a machine should read it, an option `-json` would be good.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run `bash ~/learn/labs/programming/go/15-project-disk-report/break.sh`. It makes `~/code/broken15`, a smaller tool, and a test tree in `/tmp/broken15`.

**What Tom reports:** "It says that the tree uses 41 MB. `du` says a little more than 10. And for the directory `a`, it shows only what lies directly in it, not what is below."

It should print `total 10 MB` and `a 8 MB`.

<details>
<summary>Solution</summary>

1. The tool uses `info.Size()`, so the file with holes counts with 28 MB. Use `Blocks * 512`.
2. The hard link is counted twice. Remember the pair of `Dev` and `Ino`, and count it only once.
3. Only the direct directory gets the bytes. Climb up with `filepath.Dir` until you reach the root.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which function of the library walks through a directory tree? Type it with its package.
= filepath.WalkDir
! It calls your function for each entry.

? What is a sparse file?
- An empty file
+ A file with holes that use no space on the disk
- A compressed file
! Its size and its space on the disk are two numbers.

? How big is one unit of `Stat_t.Blocks`, in bytes? Type the number.
= 512
! Always, no matter how big the blocks of the file system are.

? How do you recognize that two names are the same file?
- The same size
- The same content
+ The same device and the same inode number
! A hard link is only a second name.

? Why does `WalkDir` not follow symbolic links?
+ It could walk in circles, and count things from elsewhere
- They cannot be read
- It is slower
! A link to the parent directory would never end.

? A directory cannot be read. What is best for a report?
- Stop at once
- Ignore it silently
+ Note the error, go on, and say it at the end
! The user must know that the numbers are too small.

? Why does `keepTop` keep only `n` entries?
+ So that the memory stays small, even with millions of files
- Because sorting is not possible otherwise
- Because a map has no order
! Only the biggest ones will be shown.

? Why does `scan` not print anything?
- Printing is slow
+ So it can be used for other outputs and in tests
- Packages may not print
! It returns data, and `main` talks to people.

? What does `fl.Int("n", 5, "...")` return?
- An `int`
+ A pointer to an `int`
- An error
! The value is known only after `Parse`.

? `df` says the disk is full, but no tool finds the files. What do you look for?
- Files with holes
+ Deleted files that a program still holds open
- Hidden files
! `lsof +L1` shows them.
```

## Common mistakes

- **Everything in `main`.** Then you can neither test it nor use it again.
- **The first error ends all.** On real servers, there is always one closed directory.
- **Only trying the happy case.** Try a missing directory, a closed one, an empty one, a file in place of a directory.
- **Believing your own numbers.** Compare them with a second tool.
- **Too many options at the beginning.** Two good ones are better than twelve.

## In production

- **Watch the trend, not only the number.** "Full in 20 hours" is a better alarm than "90 percent".
- **Inodes can run out too**, while there is still space: `df -i`. Millions of tiny files do it. In Go, you ask a file system with `var st syscall.Statfs_t` and `syscall.Statfs("/srv", &st)`: `st.Files` and `st.Ffree` are all and free inodes, `st.Blocks * uint64(st.Bsize)` is the whole space in bytes, and `st.Bavail * uint64(st.Bsize)` what is still free for you. (`Bfree` also counts the reserve that only root may use.)
- **Be careful with network disks.** A scan there can load the server for everybody. `st.Dev` keeps you on your own disk.
- **Cleaning up is another tool.** One that shows and one that deletes should never be the same program without a clear question in between.

## The same idea in other languages

- **Shell:** `du -xk DIR | sort -n | tail` in one line. Quick, and hard to extend.
- **[Python](/programming/python/09-files-and-paths/):** `os.walk` and `os.stat(path).st_blocks`. The same fields, because it is the same call to the kernel.
- **[Rust](/programming/rust/22-project-grep/):** `walkdir` and `std::os::unix::fs::MetadataExt`. A finished relative of your tool is `dust`.

## Oral questions

1. *What is the difference between the size of a file and its space on the disk?* Strong answer: holes, whole blocks, `Blocks*512`. ([Step 2](#step-2-how-big-is-it-really))
2. *How would you cut a command line tool into packages?* Strong answer: work without output, `run` with writers, thin `main`. ([Mental model](#mental-model))
3. *How do you handle errors when you look at 1000 things?* Strong answer: collect, go on, report, own exit code. ([Step 3](#step-3-the-package-scan))
4. *Find the 10 biggest of 20 million files with little memory. How?* Strong answer: sorted list or heap with 10 entries, throw away the rest. ([Step 3](#step-3-the-package-scan))
5. *How do you check that your tool is right?* Strong answer: known test tree, second tool, special cases. ([Step 6](#step-6-is-it-right))

## Cheat sheet

| Task | Code |
| --- | --- |
| Walk through a tree | `filepath.WalkDir(root, func(path string, d fs.DirEntry, err error) error { ... })` |
| Leave out a directory | `return fs.SkipDir` |
| Information without following links | `os.Lstat(name)`, `d.Info()` |
| Raw data of Linux | `info.Sys().(*syscall.Stat_t)` |
| Space on the disk | `st.Blocks * 512` |
| Parts of a path | `filepath.Dir(p)`, `filepath.Base(p)`, `filepath.Ext(p)`, `filepath.Rel(root, p)` |
| Options | `fl := flag.NewFlagSet("dr", flag.ContinueOnError)` |
| Sort by two things | `cmp.Or(cmp.Compare(b.N, a.N), cmp.Compare(a.Name, b.Name))` |

## Primary sources

- [Package `path/filepath`: WalkDir](https://pkg.go.dev/path/filepath#WalkDir)
- [Package `io/fs`](https://pkg.go.dev/io/fs)
- [inode(7) manual page](https://man7.org/linux/man-pages/man7/inode.7.html)
- [Package `flag`](https://pkg.go.dev/flag)

```next
You have built a real tool. One file, no installation, honest numbers. The station has space again.
Three days later, Lena improves `human.Bytes`, "only the rounding". Since then, the tool says `1024.0 KB`. Nobody noticed for a week. How could the computer have noticed it in the same second?
/programming/go/16-testing/ | Testing
```
