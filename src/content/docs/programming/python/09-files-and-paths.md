---
title: Files and paths
description: Read and write files safely, work with pathlib, go through directories, handle files larger than memory, and write without losing data.
sidebar:
  label: Files and paths
  order: 9
---

*Tested with Python 3.14.6 on Linux. Time: about 90 minutes with the lab.*

```story
On beans, the directory `reports` holds 400 evening reports, one file per day and branch. Nobody has ever looked at them again.
"Which month was our best one?" asks Mira.
The answer is lying there, in 400 small files. Opening each of them by hand would take a day. For a program, it is a blink.
```

```guess
? You open an existing file with `open("report.txt", "w")`, write nothing, and close it. What is in the file?
- The old content
+ Nothing, it is empty
- An error message
! The mode `"w"` empties the file at the moment of **opening**, before you have written anything. Many people have lost a configuration this way.
```

## The basics first

### Read a file in one step

A **path** says where a file is. Python has a type for paths, `Path`, in the module `pathlib`:

```bash
mkdir -p reports
printf 'harbour;1240\nstation;910\n' > reports/2026-12-01.txt
```

```python title="read.py"
from pathlib import Path

path = Path("reports/2026-12-01.txt")
text = path.read_text(encoding="utf-8")
print(text)
print(text.splitlines())
```

```text
harbour;1240
station;910

['harbour;1240', 'station;910']
```

1. `Path("...")` makes a path. It does not touch the disk. The file does not even have to exist.
2. `read_text` opens the file, reads **everything** into one text, and closes the file.
3. `encoding="utf-8"` is the rule for turning bytes into characters. You know it from the page about [text](/programming/python/04-text/#text-and-bytes).

There is an empty line in the output, because the text ends with a line end, and `print` adds one more.

### Write a file in one step

```python title="write.py"
from pathlib import Path

path = Path("total.txt")
path.write_text("total;2150\n", encoding="utf-8")
print(path.read_text(encoding="utf-8"), end="")
```

```text
total;2150
```

`write_text` creates the file. **If it exists, its old content is gone**, without a question. And you must write the `\n` yourself. Python adds no line ends to a file.

### Open, use, close

For anything more than "all at once", you open the file, use it, and close it. Think of a library: you borrow a book, read it, and bring it back. If you never bring back any, one day you get no more.

```python title="lines.py"
from pathlib import Path

with Path("reports/2026-12-01.txt").open(encoding="utf-8") as file:
    for line in file:
        branch, sales = line.rstrip("\n").split(";")
        print(f"{branch:<10}{sales:>6}")
print("closed:", file.closed)
```

```text
harbour     1240
station      910
closed: True
```

- `open` gives you an open file, and `as file` ties a name to it.
- `with` promises: **at the end of the block, the file is closed**, no matter how the block ends, even after an error.
- `for line in file` gives one line after the other. Only one of them is in memory at a time.

```scene
title with brings the book back, whatever happens
p person 0,0.6 "Your program"
f file 100,0.6 "The file"
k shield 50,1.7 "with" "watches the exit"
step `with ... open()` borrows the file. | p>f "open" blue | hi k
step In the block, you read or write. | f>p "lines" green | hi p
step The normal way out: the block ends, and `with` closes the file. | k>f "close" green | hi k
step An error in the block? `with` closes the file first, and only then the error goes on. | k>f "close" red | hi k
```

:::tip[First visit?]
Learn `read_text`, `write_text`, the `with` block, and `glob` for many files. The section about safe writing is short and saves you one day from a terrible morning. Read it early.
:::

## Why this matters

A tool wrote the configuration of a load balancer. It opened the file with `"w"`, calculated the new content, and wrote it. One day, the calculation failed with an error after the opening. The file was empty. The service read it at the next reload, found no backends, and the shop was offline for 40 minutes.

Two lines in another order would have been enough: first calculate, then write, to a second file, and rename it at the end. You learn this pattern here.

## Objectives

After this page you can:

- read and write text files, whole and line by line
- choose the right mode and encoding
- build, split and test paths with `pathlib`
- go through a directory and all directories below it
- process a file that is larger than the memory
- replace a file so that nobody ever sees a half-written one

## Prerequisites

- [Functions](/programming/python/08-functions/), and all pages before it
- [Files and directories](/linux/02-files/) in Linux: absolute and relative paths, permissions

## Mental model

```mermaid
flowchart LR
  P["Path: an address"] -->|open| F["Open file: a finger in the book"]
  F -->|read| T["Text or bytes in memory"]
  T -->|write| B["Buffer: a small basket"]
  B -->|flush or close| K["Kernel"] --> D["Disk"]
```

Keep three things apart: the **path** is only an address. The **open file** has a position, like a finger in a book, which moves on with each read. And what you write lies first in a **buffer**, a small basket in memory. It reaches the file when the basket is full or the file is closed.

## In depth

### The current directory

`reports/2026-12-01.txt` begins without `/`, so it is a **relative** path. Relative to what? To the directory **in which the program was started**, not to the directory of your script. That is the most common reason for `FileNotFoundError` in jobs:

```python title="where.py"
from pathlib import Path

print(Path.cwd())
print(Path(__file__).parent)
```

```bash
python3 where.py
(cd / && python3 /home/mira/python/where.py)
```

```text
/home/mira/python
/home/mira/python
/
/home/mira/python
```

- `Path.cwd()` is the current directory. It changes with the place of the start.
- `__file__` is the path of the script itself. `Path(__file__).parent` is the directory where the script lies, and this never changes.

So for files that belong to your program, such as a template, use `Path(__file__).parent / "template.txt"`. For files of the user, take the path from the user.

### Build and split paths

```python title="paths.py"
from pathlib import Path

base = Path("/var/log")
path = base / "shop" / "app-2026-12-24.log.gz"
print(path)
print(path.name)
print(path.stem)
print(path.suffix, path.suffixes)
print(path.parent)
print(path.parts)
print(path.with_suffix(".txt"))
print(path.with_name("other.log"))
print(path.relative_to("/var"))
```

```text
/var/log/shop/app-2026-12-24.log.gz
app-2026-12-24.log.gz
app-2026-12-24.log
.gz ['.log', '.gz']
/var/log/shop
('/', 'var', 'log', 'shop', 'app-2026-12-24.log.gz')
/var/log/shop/app-2026-12-24.log.txt
/var/log/shop/other.log
log/shop/app-2026-12-24.log.gz
```

The sign `/` joins paths. It is the division sign, with a new meaning for this type. Compare it with joining texts: `"/var/log" + "shop"` gives `/var/logshop`, because nobody added the `/`.

| Part | Gives |
| --- | --- |
| `name` | The last part |
| `stem` | The name without its last ending |
| `suffix` | The last ending, with the dot |
| `parent` | The directory above |
| `with_suffix`, `with_name` | A new path with another ending or name |
| `suffixes` | All endings, as a list |
| `parts` | All pieces, as a tuple |
| `relative_to(x)` | The path as seen from `x`. A `ValueError` if it does not lie below `x` |

A name that only **begins** with a dot has no ending: `Path(".env").suffix` is an empty text, and its `stem` is `.env`.

:::caution[An absolute part wins]
`Path("/srv/files") / "/etc/passwd"` is `/etc/passwd`. If the second part comes from a user, this is a security hole. The same goes for `../../etc/passwd`. Resolve the path and check it: `target = (base / name).resolve()`, and then `target.is_relative_to(base.resolve())` must be true. `resolve()` makes the path absolute, removes each `..` and follows symbolic links. So you see where it really leads.
:::

### Ask the disk

```python title="info.py"
from datetime import datetime
from pathlib import Path

path = Path("reports/2026-12-01.txt")
print(path.exists(), path.is_file(), path.is_dir())
info = path.stat()
print(info.st_size, "bytes")
print(oct(info.st_mode))
changed = datetime.fromtimestamp(info.st_mtime)
print(changed.year >= 2026)
```

```text
True True False
25 bytes
0o100644
True
```

`stat` asks the kernel for the details that `ls -l` shows. `st_size` is the size. `st_mode` contains the kind of the file and the permissions: `0o100644` means a normal file (`100`) with `644`. `st_mtime` is the time of the last change, in seconds since 1970, and `fromtimestamp` makes a date of it. This date is in local time and does not know its time zone. As soon as you compare times of several machines, write `datetime.fromtimestamp(info.st_mtime, UTC)`. Why, the page about modules explains in [Dates and times](/programming/python/11-modules-and-packages/#dates-and-times).

### Make, move, delete

| Task | How |
| --- | --- |
| Make a directory | `path.mkdir(parents=True, exist_ok=True)`, like `mkdir -p` |
| Rename or move | `path.rename(new)`. **Replaces** an existing file without asking, on Linux |
| Move with this promise on all systems | `path.replace(new)` |
| Copy | `path.copy(new, preserve_metadata=True)` since Python 3.14, before that `shutil.copy2(path, new)`. Without `preserve_metadata`, the permissions and the time are not copied, and a script can no longer be started |
| Delete a file | `path.unlink(missing_ok=True)` |
| Delete an empty directory | `path.rmdir()` |
| Delete a whole tree | `shutil.rmtree(path)`, like `rm -r`. No way back |

`parents=True` also creates missing directories above. `exist_ok=True` means that it is no error if the directory is already there. With both, the call can be repeated as often as you like. This is a property that you want everywhere in automation. It has a name, **idempotent**: doing it twice has the same result as doing it once.

### Go through directories

```bash
mkdir -p reports/old
printf 'harbour;1100\n' > reports/old/2025-12-01.txt
printf 'market;655\n' > reports/2026-12-02.txt
touch reports/notes.md
```

```python title="walk.py"
from pathlib import Path

base = Path("reports")
print([p.name for p in sorted(base.iterdir())])
print([p.name for p in sorted(base.glob("*.txt"))])
print([str(p) for p in sorted(base.rglob("*.txt"))])
```

```text
['2026-12-01.txt', '2026-12-02.txt', 'notes.md', 'old']
['2026-12-01.txt', '2026-12-02.txt']
['reports/2026-12-01.txt', 'reports/2026-12-02.txt', 'reports/old/2025-12-01.txt']
```

- `iterdir()` gives everything directly in the directory, files and directories.
- `glob("*.txt")` gives what fits the pattern. `*` stands for any characters, `?` for one.
- `rglob` also goes into all directories below (*recursive*).
- In the shell, `*.log` leaves out hidden files. `glob` does **not**: `Path(".").glob("*.log")` also finds `.hidden.log`.

None of them promises an order, so `sorted` stands around them. Now Mira's question from the beginning, the best month, is a small loop. The first seven characters of the name are the month:

```python title="best.py"
from collections import Counter
from pathlib import Path

months = Counter()
for path in Path("reports").rglob("*.txt"):
    month = path.stem[:7]
    for line in path.read_text(encoding="utf-8").splitlines():
        months[month] += int(line.split(";")[1])
print(months.most_common())
```

```text
[('2026-12', 2805), ('2025-12', 1100)]
```

### The modes of `open`

| Mode | Meaning | If the file exists | If it does not |
| --- | --- | --- | --- |
| `"r"` | Read. The default | Position at the start | `FileNotFoundError` |
| `"w"` | Write | **Emptied at once** | Created |
| `"a"` | Append | Written at the end | Created |
| `"x"` | Create | `FileExistsError` | Created |
| `"r+"` | Read and write | Position at the start | `FileNotFoundError` |

Add a `b` for bytes: `"rb"`, `"wb"`. Then you get `bytes` instead of text, and there is no encoding. Use it for images, archives, and everything that is not text.

```python title="modes.py"
from pathlib import Path

log = Path("events.log")
with log.open("w", encoding="utf-8") as file:
    file.write("start\n")
with log.open("a", encoding="utf-8") as file:
    file.write("backup finished\n")
    print("stop", file=file)
print(log.read_text(encoding="utf-8"), end="")
print(log.read_bytes()[:8])
```

```text
start
backup finished
stop
b'start\nba'
```

`print(..., file=file)` writes into the file and adds the line end for you. `write` does not.

You will also meet `open(path, "w", encoding="utf-8")`. This is a function that is always there, and `path.open("w", ...)` is the same as a method. Both take the same settings, and `open` accepts a text or a `Path`.

`"r+"` needs care. It overwrites only as many characters as you write, and the old rest stays behind them:

```python title="rest.py"
from pathlib import Path

path = Path("count.txt")
path.write_text("total=10000\n", encoding="utf-8")
with path.open("r+", encoding="utf-8") as file:
    file.write("total=7\n")
print(repr(path.read_text(encoding="utf-8")))
with path.open("r+", encoding="utf-8") as file:
    file.write("total=7\n")
    file.truncate()
print(repr(path.read_text(encoding="utf-8")))
```

```text
'total=7\n000\n'
'total=7\n'
```

`truncate()` cuts the file off at the present position. Usually, it is simpler to write the whole file anew.

`"x"` is useful when two copies of a program must not run at the same time: whoever creates the file first wins, and the second one gets an error. The kernel guarantees that only one succeeds. Delete the file at the end.

But this lock has a weakness: after a crash or a power failure, the file **stays**, and no copy can start any more until somebody deletes it. A lock with `flock` does not have this problem, because the kernel itself removes it when the process ends:

```python title="onlyone.py"
import fcntl
import sys

lock = open("backup.lock", "w")
try:
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
except BlockingIOError:
    sys.exit("another copy is running")
print("I am the only one")
```

```text
I am the only one
```

`LOCK_EX` means "only for me", and `LOCK_NB` "do not wait, tell me at once" (*non-blocking*). The file stays there, and it does not matter: the lock is not the file, but the note of the kernel about the open file. So `lock` must stay open until the end of the program. (`try` and `except` come on the next page.)

:::note[Always name the encoding]
Until Python 3.14, `open` without `encoding` takes the encoding of the system. On nearly every Linux, this is UTF-8, on many Windows machines it is not. From Python 3.15 on, UTF-8 is the default everywhere. Until all your machines have that, write `encoding="utf-8"`.
:::

### The position: a finger in the book

```python title="position.py"
from pathlib import Path

with Path("reports/2026-12-01.txt").open(encoding="utf-8") as file:
    print(repr(file.readline()))
    print(repr(file.read()))
    print(repr(file.read()))
    file.seek(0)
    print(repr(file.read(7)))
```

```text
'harbour;1240\n'
'station;910\n'
''
'harbour'
```

`repr(x)` shows a value with quotes and special characters, like `!r` in an f-string.

1. `readline` reads up to the next line end, and the finger stays behind it.
2. `read()` reads everything from there.
3. The second `read()` gives an empty text. The finger is at the end. **This is no error.** People who read a file twice are often surprised by it.
4. `seek(0)` puts the finger back to the start, and `read(7)` reads only 7 characters.

### Files that are larger than the memory

`read_text` of a log with 20 GB needs more than 20 GB of memory, and the container is killed. Go line by line instead:

```python title="big.py"
import sys
from pathlib import Path

path = Path("big.log")
with path.open("w", encoding="utf-8") as file:
    for n in range(200_000):
        file.write(f"request {n} {'ERROR' if n % 1000 == 0 else 'ok'}\n")
print(path.stat().st_size, "bytes on disk")

errors = 0
largest = 0
with path.open(encoding="utf-8") as file:
    for line in file:
        largest = max(largest, sys.getsizeof(line))
        if "ERROR" in line:
            errors += 1
print(errors, "errors, at most", largest, "bytes in memory for a line")
```

```text
3489490 bytes on disk
200 errors, at most 62 bytes in memory for a line
```

The file could be a thousand times larger, and the program would need the same memory. This way of working is called **streaming**: like a river that flows by, not like a lake that you must hold.

```bars
title Memory for a log of 20 GB
read_text() | 100 | more than 20 GB | red
for line in file | 1 | a few KB | green
```

For data without lines, such as an image of a disk, read fixed pieces:

```python title="hash.py"
import hashlib
from pathlib import Path

digest = hashlib.sha256()
with Path("reports/2026-12-01.txt").open("rb") as file:
    while piece := file.read(65536):
        digest.update(piece)
print(digest.hexdigest())
```

```bash
python3 hash.py
sha256sum reports/2026-12-01.txt
```

```text
3e0fe8d2da46d5a388e74ca3d8eb97ee1e202d3705afca0580e86460e0d42a56
3e0fe8d2da46d5a388e74ca3d8eb97ee1e202d3705afca0580e86460e0d42a56  reports/2026-12-01.txt
```

`hashlib.sha256()` begins an empty checksum. `update` feeds in one more piece, and `hexdigest` gives the result as text. 65536 bytes are 64 KiB, a usual size: large enough to be fast, small enough for every memory.

The new sign `:=` gives a name to a value **and** uses the value at once, here as the condition. At the end of the file, `read` gives empty bytes, which count as false, and the loop ends. (`file_digest` in `hashlib` does this in one line. But the pattern with pieces is useful in many places.) The second line of the output comes from the tool of the system, and it agrees.

### File names that are not text

For the kernel, a file name is only a row of bytes. Nearly always they are UTF-8. But an old backup or a camera can bring a name that is not. Python then hides the strange byte in a special character, so that you can still open the file. Only writing the name somewhere goes wrong:

```python title="oddname.py"
import os
from pathlib import Path

folder = Path("odd")
folder.mkdir(exist_ok=True)
with open(b"odd/caf\xe9.txt", "w", encoding="utf-8") as file:
    file.write("still readable\n")

for path in folder.iterdir():
    print(ascii(path.name), os.fsencode(path.name))
    print(path.read_text(encoding="utf-8"), end="")
    Path("names.txt").write_text(path.name, encoding="utf-8")
```

```text
'caf\udce9.txt' b'caf\xe9.txt'
still readable
Traceback (most recent call last):
  File "/home/mira/python/oddname.py", line 12, in <module>
    Path("names.txt").write_text(path.name, encoding="utf-8")
    ~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/usr/lib/python3.14/pathlib/__init__.py", line 810, in write_text
    return f.write(data)
           ~~~~~~~^^^^^^
UnicodeEncodeError: 'utf-8' codec can't encode character '\udce9' in position 3: surrogates not allowed
```

The byte `e9` became `\udce9`. Opening works, because Python turns it back into the byte. But `\udce9` is no real character, so it cannot be written as UTF-8. On many systems, `print` fails in the same way. So in a program that lists strange directories, show names with `ascii(name)` or `f"{name!r}"`. `os.fsencode` gives you the real bytes.

### Write without losing anything

What happens if the power fails in the middle of `write_text`? Or if another program reads the file at this moment? It sees half a file. The cure is a trick of the file system: **renaming is atomic**. That means, there is no moment in between. Everybody sees either the complete old file or the complete new one.

```scene
title Write beside it, then swap
p person 0,0.7 "Your program"
t file 50,0 "app.conf.tmp" "new"
c file 50,1.4 "app.conf" "old"
r server 100,1.4 "The service" "reads"
step The new content goes into a second file, in the same directory. If this fails, nothing has happened to the old one. | p>t "write" blue | hi t
step The service can read the old, complete file all the time. | c>r "complete" green | hi c
step The rename puts the new file in the place of the old one, in one single step. | t>c "replace" orange | hi c
step From now on, everybody reads the new, complete file. | c>r "complete" green | hi c,r
```

```python title="safe.py"
import os
from pathlib import Path


def write_safely(path: Path, text: str) -> None:
    """Replace a file so that nobody ever sees half of it."""
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("w", encoding="utf-8") as file:
        file.write(text)
        file.flush()
        os.fsync(file.fileno())
    temporary.replace(path)


config = Path("app.conf")
write_safely(config, "port=8080\n")
write_safely(config, "port=9090\n")
print(config.read_text(encoding="utf-8"), end="")
print(sorted([p.name for p in Path(".").glob("app.conf*")]))
```

```text
port=9090
['app.conf']
```

1. The temporary file is **in the same directory**. A rename works in one step only inside one file system.
2. `flush` empties the basket of Python to the kernel. `os.fsync` asks the kernel to really put it on the disk. Without it, a power failure directly after the rename could leave an empty file. `fileno()` is the number of the open file for the kernel.
3. `replace` swaps.

What gets lost: the new file has the owner and the permissions of a **new** file. If the old one was `600`, because there is a password in it, set this with `temporary.chmod(0o600)` directly after opening the temporary file, **before** you write into it. If you do it only before the swap, everybody could read the secret for a moment.

And this function is made for **one** writer. If several programs may write the same file at the same time, they would share the same `.tmp`. Then each one needs its own temporary name in the same directory, for example from `tempfile.NamedTemporaryFile(dir=path.parent, delete=False)`.

### Temporary files

Do not invent names in `/tmp` yourself. Another program, or an attacker, could use the same name. `tempfile` makes a private one and cleans up:

```python title="temp.py"
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory() as name:
    work = Path(name)
    (work / "part1.txt").write_text("hello", encoding="utf-8")
    print(work.exists(), len(list(work.iterdir())))
print(work.exists())
```

```text
True 1
False
```

At the end of the block, the directory and everything in it is gone.

### Compressed files

Old logs often end with `.gz`. `gzip.open` behaves like `open`, so the same loop works:

```python title="zipped.py"
import gzip

with gzip.open("old.log.gz", "wt", encoding="utf-8") as file:
    file.write("one\ntwo\n")

with gzip.open("old.log.gz", "rt", encoding="utf-8") as file:
    for line in file:
        print(line.strip())
```

```text
one
two
```

Here, the `t` for text is necessary, because `gzip.open` works with bytes by default. For `.zst` files, Python 3.14 has the module `compression.zstd`.

## Worked example

**Problem:** the disk of beans is filling up. Which directories below `/var` are the largest? (`du` can do this. We write it to learn, and because we want to change it later.)

1. **What comes out?** The five largest directories, with their size in a readable form.
2. **How?** Go through all files, and add the size of each one to the directory in which it lies, and to all directories above it.
3. **What can go wrong?** Directories that I may not read. Files that disappear while I count. And symbolic links: if I follow a link, I count a file twice, or run in circles.
4. **Write it, first for a small directory whose answer I know:**

   ```bash
   mkdir -p data/a/deep data/b
   head -c 3000 /dev/zero > data/a/one
   head -c 5000 /dev/zero > data/a/deep/two
   head -c 1000 /dev/zero > data/b/three
   ln -sf ../a/one data/b/link
   ```

   ```python title="largest.py"
   import sys
   from collections import Counter
   from pathlib import Path


   def sizes(base: Path) -> Counter:
       """Return the bytes below each directory, itself included."""
       result = Counter()
       for directory, _, names in base.walk():
           for name in names:
               path = directory / name
               if path.is_symlink():
                   continue
               size = path.stat().st_size
               result[directory] += size
               for parent in directory.parents:
                   if parent.is_relative_to(base):
                       result[parent] += size
       return result


   base = Path(sys.argv[1])
   for directory, size in sizes(base).most_common(5):
       print(f"{size:>8}  {directory}")
   ```

   ```bash
   python3 largest.py data
   ```

   ```text
       9000  data
       8000  data/a
       5000  data/a/deep
       1000  data/b
   ```

5. **What is `walk`?** `base.walk()` visits each directory below `base`. For each, it gives three things: its path, the names of its directories, and the names of its files. Directories that may not be read are silently skipped.
6. **What do the two lines with `parents` do?** The size of a file counts for its own directory and for all above it. `parents` (with an `s`) gives all of them, the nearest first. For `data/a/deep`, these are `data/a`, `data` and `.`, the current directory. `is_relative_to(base)` asks whether a directory is `base` or lies below it. So `.` does not count, because it is above our start.
7. **Check by hand:** `a` has 3000 plus 5000 from `deep`. Right. The link was not counted.
8. **What is still missing?** A file can vanish between `walk` and `stat`. Then the program ends with `FileNotFoundError`, after ten minutes of work. For this, you need the next page.

Compare with `du -s --apparent-size -B1`. It gives larger numbers, because it also counts the directories themselves.

## Demo lab

Files are in
[`labs/programming/python/09-files`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/09-files).

You write `rotate.py`. It keeps only the newest reports and packs the older ones.

1. `./setup.sh ~/python/lab09` creates a directory with ten report files, `report-2026-12-01.txt` to `report-2026-12-10.txt`, and a file `notes.md`.
2. Your program is called as `python3 rotate.py DIRECTORY KEEP`. The two values are in `sys.argv[1]` and `sys.argv[2]`.
3. Find all files `report-*.txt` and sort them. The date is in the name, so the order of the names is the order in time.
4. The newest `KEEP` files stay. Each older one is written to `NAME.txt.gz` with `gzip`, and then the original is deleted. **First write, then delete.**
5. At the end, print `kept 3, packed 7`.
6. Run it a second time. Expected: `kept 3, packed 0`. It must be safe to repeat.
7. `KEEP` may be larger than the number of files. Then nothing is packed. And with `0`, all are packed. (Careful: `files[:-0]` is an empty list.)
8. `python3 check.py ~/python/rotate.py`. Expected: `5 of 5 correct`.
9. Clean up: `rm -r ~/python/lab09`.

<details>
<summary>Solution</summary>

```python title="rotate.py" norun
import gzip
import sys
from pathlib import Path


def pack(path: Path) -> None:
    """Replace a text file by a compressed one."""
    target = path.with_name(path.name + ".gz")
    with gzip.open(target, "wb") as file:
        file.write(path.read_bytes())
    path.unlink()


def main() -> None:
    directory = Path(sys.argv[1])
    keep = int(sys.argv[2])
    files = sorted(directory.glob("report-*.txt"), reverse=True)
    old = files[keep:]
    for path in old:
        pack(path)
    print(f"kept {len(files) - len(old)}, packed {len(old)}")


if __name__ == "__main__":
    main()
```

Sorted from new to old, `files[keep:]` is everything after the ones that stay. That works for 0 and for large numbers, too.

</details>

## Exercises

**Recall**

1. What does the mode `"w"` do to an existing file, and when?
2. What does `with` guarantee?
3. To which directory is a relative path relative?

**Apply**

4. Write `count_lines(path)`, which counts the lines of a file of any size.
5. Print the names of all files in a directory that are larger than 1 MiB.
6. Append a line with the current time to `visits.log` at each run.

**Troubleshoot**

7. A script writes a file, and another program that is started from it finds the file empty. The script uses `file = open(...)` and `file.write(...)`, and nothing else. Why?
8. A job ends with `FileNotFoundError: 'config.txt'` in cron, but by hand it works. Explain it.
9. `for line in file` runs a second time over the same open file and does nothing. Why?

**Design**

10. Your tool changes `/etc/app.conf`. List the steps so that a crash at any point does no harm, and so that you can go back.
11. A program must add up a column of a 50 GB file. How much memory should it need? Sketch the loop.
12. Users give a file name, and your program sends them this file from `/srv/files`. What do you check?

<details>
<summary>Solutions</summary>

1. It empties the file, at the moment of opening.
2. That the file is closed when the block ends, also after an error.
3. To the current directory of the process, so where it was started.
4. ```python norun
   def count_lines(path):
       with open(path, "rb") as file:
           return sum([1 for _ in file])
   ```

   This adds a 1 for each line. (It keeps all these ones in a list for a moment. On the page about [generators](/programming/python/12-generators/) you will leave out the square brackets, and the list is gone.) A `for` loop with a counter is just as good. With `"rb"`, you save the decoding.

5. ```python norun
   from pathlib import Path

   for path in Path(".").iterdir():
       if path.is_file() and path.stat().st_size > 1024 * 1024:
           print(path.name)
   ```

6. ```python norun
   from datetime import datetime

   with open("visits.log", "a", encoding="utf-8") as file:
       file.write(f"{datetime.now():%Y-%m-%d %H:%M:%S}\n")
   ```

7. The text is still in the buffer, because the file was never closed. Use `with`, and start the other program after the block.
8. cron starts the job in another current directory, the home directory. Use an absolute path, or `Path(__file__).parent`.
9. The position is at the end of the file after the first loop. Use `file.seek(0)`, or open it again.
10. Calculate the new content completely. Copy the old file to `app.conf.bak`. Write `app.conf.tmp` beside it with the right permissions, `flush` and `fsync`. Let the application check the temporary file, if it has a test option. Swap with `replace`. Reload, check, and swap back if the check fails.
11. A few megabytes at most, always the same. Open the file, `for line in file:`, split, convert, add. No list.
12. Resolve the full path, and check that it lies below `/srv/files`, that it is a normal file, and that this user may have it. A symbolic link in `/srv/files` can lead out, which is why you must check after `resolve()`.

</details>

## Break-fix scenario

Time limit: 20 minutes. `broken.py` in the lab directory should replace the port in a configuration and keep all other lines:

```python title="broken.py" norun
import sys

path = sys.argv[1]
port = sys.argv[2]

out = open(path, "w")
for line in open(path):
    line = line.strip()
    if line.startswith("port"):
        line = "port=" + port
    out.write(line)
print("done")
```

**What Lena reports:** "It says *done*. And now the file is empty. I had no copy."

Try it with a file that contains the three lines `# main settings`, `port=8080` and `portal=on`. After `python3 broken.py app.conf 9090`, it should contain:

```text title="Example run"
# main settings
port=9090
portal=on
```

<details>
<summary>Solution</summary>

1. `open(path, "w")` empties the file before it is read. Read first, then write.
2. `strip()` removes the line end, and nobody adds it again, so all lines would become one.
3. `startswith("port")` also fits `portal`. Ask for `"port="`.
4. The files are never closed. With `with`, or with `read_text`, this is solved.
5. If it fails in the middle, the file is damaged. Write a second file and swap.

```python title="fixed.py" norun
import sys
from pathlib import Path

path = Path(sys.argv[1])
port = sys.argv[2]

lines = path.read_text(encoding="utf-8").splitlines()
new = [f"port={port}" if line.startswith("port=") else line for line in lines]

temporary = path.with_name(path.name + ".tmp")
temporary.write_text("\n".join(new) + "\n", encoding="utf-8")
temporary.replace(path)
print("done")
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Type the mode of `open` that adds text at the end of a file, without quotes.
= a
! It creates the file if it does not exist.

? When does the mode `"w"` empty the file?
+ At the moment of opening
- At the first `write`
- At the closing
! So calculate the new content before you open the file.

? What does `with` do for a file?
- It locks the file for others
+ It closes the file at the end of the block
- It reads the file faster
! Also if the block ends with an error.

? Type the attribute of a `Path` that gives the last ending, such as `.log`.
= suffix
= .suffix
! `stem` is the name without it.

? A relative path is seen from where?
- From the directory of the script
- From the home directory
+ From the current directory of the process
! For files beside the script, use `Path(__file__).parent`.

? How do you read a log of 30 GB?
+ With `for line in file`
- With `read_text()`
- With `readlines()`
! Only one line at a time is in memory. The others load everything.

? After `file.read()`, a second `file.read()` gives an empty text. Why?
- The file was deleted
+ The position is at the end of the file
- A file can be opened only once
! `file.seek(0)` goes back to the start.

? Why do you write a second file and rename it?
- It is faster
- It saves space
+ Others see the old or the new file, but never half of one
! Renaming inside a file system is one single step.

? Type the method that finds files by a pattern in a directory and in all directories below. Only its name.
= rglob
= rglob()
= .rglob()
! `glob` looks only in the directory itself, if the pattern has no `**`.

? What is `Path("/srv") / "/etc/passwd"`?
- `/srv/etc/passwd`
+ `/etc/passwd`
- An error
! An absolute part replaces everything before it. Check paths that come from outside.
```

## Common mistakes

- **Opening for writing too early.** See the incident above.
- **Forgetting `\n`** with `write`.
- **Deleting before the copy is complete.** First write, then check, then delete.
- **Asking first, then acting:** `if path.exists(): path.unlink()`. Between the question and the action, another program can delete the file. Try it, and handle the error. That is the next page.

## In production

- **Containers:** a program often runs as a user without rights in its own directory, and the file system may be read-only. Write only to directories that are meant for it, such as a volume or `/tmp`.
- **Kubernetes ConfigMaps** use exactly the trick with the swap: the new files are written beside the old ones, and then a symbolic link is changed. A program that keeps the old file open sees no change.
- **"Too many open files"** (`OSError: [Errno 24]`) means that somebody forgets to close. `ls /proc/PID/fd | wc -l` shows whether the number grows.
- **Network file systems and object storage** do not keep all of these promises. A "rename" in S3 is a copy and a deletion, not one step.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| Go | There is no `with`. Directly after opening, you write `defer file.Close()`, and it runs at the end of the function |
| Rust | The file closes by itself as soon as its owner goes out of scope. You cannot forget it |
| Java | `try (var in = ...) { }` does the same as `with` |

## Oral questions

1. *What does `with open(...)` do that `open` alone does not?* Strong answer: closing in every case, and what happens to the buffer and the open files otherwise. ([Open, use, close](#open-use-close))
2. *How do you replace a configuration file safely?* Strong answer: calculate first, temporary file in the same file system, `fsync`, permissions, atomic rename, a way back. ([Write without losing anything](#write-without-losing-anything))
3. *How do you process a file that is larger than the memory?* Strong answer: line by line or in pieces, constant memory, no lists. ([Files that are larger than the memory](#files-that-are-larger-than-the-memory))
4. *A job does not find its file. What do you check?* Strong answer: relative path and current directory, `Path(__file__).parent`, user, permissions. ([The current directory](#the-current-directory))
5. *Why is a file name from a user dangerous?* Strong answer: absolute paths, `..`, links; resolve, then check. ([Build and split paths](#build-and-split-paths))

## Cheat sheet

| Task | How |
| --- | --- |
| Read, write all | `p.read_text(encoding="utf-8")`, `p.write_text(t, encoding="utf-8")` |
| Line by line | `with p.open(encoding="utf-8") as f: for line in f:` |
| Append | `p.open("a", encoding="utf-8")` |
| Join, parts | `base / "a" / "b"`, `p.name`, `p.stem`, `p.suffix`, `p.parent` |
| Beside the script | `Path(__file__).parent / "x"` |
| Exists, size, time | `p.exists()`, `p.stat().st_size`, `p.stat().st_mtime` |
| Directory | `p.mkdir(parents=True, exist_ok=True)` |
| Find | `p.glob("*.log")`, `p.rglob("*.log")`, `p.walk()` |
| Delete, swap | `p.unlink(missing_ok=True)`, `tmp.replace(p)` |
| Temporary | `with tempfile.TemporaryDirectory() as name:` |
| Compressed | `gzip.open(p, "rt", encoding="utf-8")` |

## Primary sources

- [`pathlib`](https://docs.python.org/3/library/pathlib.html)
- [Reading and writing files](https://docs.python.org/3/tutorial/inputoutput.html#reading-and-writing-files)
- [`open()`](https://docs.python.org/3/library/functions.html#open)
- `man 2 rename`, `man 2 fsync`

```next
You read 400 files in a second, handle a log of any size, and never leave a half-written file behind.
On beans, your program runs through 211 reports. Then it meets number 212, which belongs to Tom: `PermissionError`. The program ends, and all its work is gone. Must it really give up?
/programming/python/10-errors/ | Errors
```
