---
title: "Project: a small grep"
description: Build a search tool with options, directories, errors, tests and correct exit codes, and compare it with the real grep.
sidebar:
  label: "Project: a small grep"
  order: 22
---

*Tested with Rust 1.100.1 (edition 2024) and GNU grep 3.11. Time: about 3 hours.*

```story
"Somewhere in R.'s old notes, it says why Bruna needs a pause on Tuesdays", says Ada. The notes are 214 files in 30 directories. Some are texts, some are pictures, one is the backup of a backup.
Lena opens the first one. And the second one. After the sixth, she looks up. "There is a program for this, isn't there?" "Yes", says Ada. "`grep`, from 1973. Ken Thompson wrote it in one night."
Lena shuts the laptop, opens it again, and types `cargo new`. "One night, you said?"
```

```guess
? Your finished program searches a file of 200 megabytes. How does it do against GNU `grep`, which has been tuned for forty years?
- A hundred times slower
+ Several times slower, but it still takes less than half a second
- It cannot do it, the file is too large
! You will measure it at the end. It never holds more than one line in memory, and the search itself comes from the standard library, where good people have thought about it for a long time.
```

## What you build

A program `mgrep` that searches for a text in files and directories:

```text
mgrep [-i] [-n] [-v] [-c] [-r] TEXT [FILE...]

-i   ignore capital and small letters      -c   only count the lines
-n   show the line numbers                 -r   also search directories
-v   show the lines that do NOT match      without FILE: read standard input
```

And it should behave as a good citizen of the command line:

- Results on standard output, problems on standard error.
- Exit code 0: something found. 1: nothing found. 2: there was a problem. Scripts rely on this.
- One unreadable file does not stop the search in the others.
- `mgrep x big.txt | head -1` ends quietly.

```mermaid
flowchart LR
  A["arguments"] -->|"parse"| C["Options"]
  C --> F["list of files"]
  F -->|"one after another"| S["search<br/>line by line"]
  S --> O["output"]
  S -.->|"problem with one file"| E["message, go on"]
  O --> X["exit code"]
  E --> X
```

## What you practise

- Options and errors as own types ([enums](/programming/rust/14-enums/), [errors](/programming/rust/15-errors/))
- Traits as a seam: the search works on files, on standard input, and on texts in tests ([traits](/programming/rust/17-traits/))
- Reading line by line, and texts that are not UTF-8
- Recursion through directories
- Tests before trust

You need everything up to [Smart pointers](/programming/rust/21-smart-pointers/). Try each step **yourself** first. The lab directory has the skeleton with tests: `./22-project-grep/setup.sh`.

:::tip[How to work with this page]
For each step: read the task, close the page, build it, compare. Your solution may look different. If the tests are green and Clippy is silent, it is right.
:::

## Step 1: the heart, without files

```bash
cargo new mgrep -q
cd mgrep
```

**Task:** decide for one line whether it matches. Three questions: which text, capital letters important or not, turned around or not.

Begin with the part that needs **no** outside world. It can be tested without files.

```rust
#[derive(Debug, Default, Clone, PartialEq)]
struct Pattern {
    text: String,
    ignore_case: bool,
    invert: bool,
}

impl Pattern {
    fn new(text: &str, ignore_case: bool, invert: bool) -> Self {
        let text = if ignore_case { text.to_lowercase() } else { text.to_string() };
        Self { text, ignore_case, invert }
    }

    fn matches(&self, line: &str) -> bool {
        let found = if self.ignore_case {
            line.to_lowercase().contains(&self.text)
        } else {
            line.contains(&self.text)
        };
        found != self.invert
    }
}

fn main() {
    let notes = "Bruna needs a pause\nEvery TUESDAY\nmilk, beans";
    for (text, ignore_case, invert) in [("Tuesday", false, false), ("Tuesday", true, false), ("a", false, true)] {
        let pattern = Pattern::new(text, ignore_case, invert);
        let hits: Vec<_> = notes.lines().filter(|l| pattern.matches(l)).collect();
        println!("{pattern:?}\n  {hits:?}");
    }
}
```

```text
Pattern { text: "Tuesday", ignore_case: false, invert: false }
  []
Pattern { text: "tuesday", ignore_case: true, invert: false }
  ["Every TUESDAY"]
Pattern { text: "a", ignore_case: false, invert: true }
  ["Every TUESDAY"]
```

- The search text is made small **once**, in `new`, and not again for each line.
- `found != self.invert` is a small trick: "different" for two `bool`s. With `invert` it turns the answer around, without it leaves it.

## Step 2: understand the arguments

**Task:** turn `["-in", "pause", "a.txt"]` into a type. Combined flags such as `-in` must work. Problems: unknown flag, no search text.

The function does not take `std::env::args()` directly, but **any** iterator over `String`. Then a test can give it a list.

```rust
#[derive(Debug, Default, PartialEq)]
struct Options {
    text: String,
    files: Vec<String>,
    ignore_case: bool,
    numbers: bool,
    invert: bool,
    count: bool,
    recursive: bool,
}

#[derive(Debug, PartialEq)]
enum UsageError {
    UnknownFlag(char),
    NoText,
}

impl std::fmt::Display for UsageError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            Self::UnknownFlag(c) => write!(f, "unknown option -{c}"),
            Self::NoText => write!(f, "the text to search for is missing"),
        }
    }
}

impl Options {
    fn parse(args: impl IntoIterator<Item = String>) -> Result<Self, UsageError> {
        let mut options = Self::default();
        let mut words = Vec::new();
        let mut flags_allowed = true;
        for arg in args {
            match arg.strip_prefix('-') {
                Some("-") if flags_allowed => flags_allowed = false,
                Some(flags) if flags_allowed && !flags.is_empty() => {
                    for flag in flags.chars() {
                        match flag {
                            'i' => options.ignore_case = true,
                            'n' => options.numbers = true,
                            'v' => options.invert = true,
                            'c' => options.count = true,
                            'r' => options.recursive = true,
                            other => return Err(UsageError::UnknownFlag(other)),
                        }
                    }
                }
                _ => words.push(arg),
            }
        }
        let mut words = words.into_iter();
        options.text = words.next().ok_or(UsageError::NoText)?;
        options.files = words.collect();
        Ok(options)
    }
}

fn main() {
    for line in ["-in pause a.txt b.txt", "pause", "-x pause", "-n", "-- -n a.txt"] {
        match Options::parse(line.split(' ').map(String::from)) {
            Ok(o) => println!("{line:<22} {:?} {:?} i={} n={}", o.text, o.files, o.ignore_case, o.numbers),
            Err(e) => println!("{line:<22} {e}"),
        }
    }
}
```

```text
-in pause a.txt b.txt  "pause" ["a.txt", "b.txt"] i=true n=true
pause                  "pause" [] i=false n=false
-x pause               unknown option -x
-n                     the text to search for is missing
-- -n a.txt            "-n" ["a.txt"] i=false n=false
```

- `--` alone means by old agreement: "from here on, no more flags". Without it, one could never search for `-n`.
- `Default` gives a struct with all switches off and empty lists.

In real tools, you take the crate `clap` for this. It comes in stage 6. Here, you know what it does for you.

## Step 3: read, line by line

**Task:** search a source without loading it completely. And it should also work if the file is not proper UTF-8.

First a surprise. The comfortable `lines()` stops at the first byte that is not UTF-8:

```rust
use std::io::{BufRead, BufReader};

fn main() {
    let data: &[u8] = b"milk\ncaf\xe9 au lait\nbeans\n";
    for line in BufReader::new(data).lines() {
        println!("{line:?}");
    }

    let mut reader = BufReader::new(data);
    let mut buffer = Vec::new();
    while matches!(reader.read_until(b'\n', &mut buffer), Ok(n) if n > 0) {
        println!("{:?}", String::from_utf8_lossy(&buffer).trim_end());
        buffer.clear();
    }
}
```

```text
Ok("milk")
Err(Error { kind: InvalidData, message: "stream did not contain valid UTF-8" })
Ok("beans")
"milk"
"caf� au lait"
"beans"
```

- `b"..."` is a text of bytes, `&[u8]`. The byte `e9` is an é in an old encoding (Latin-1), and not valid in UTF-8.
- A `BufReader` fetches large blocks from the source and hands out small pieces. Without it, each line would be an own question to the operating system.
- `read_until(b'\n', &mut buffer)` reads up to and including the line break and gives the number of bytes. 0 means: the end.
- `from_utf8_lossy` replaces broken places by `�`. It gives a `Cow`: if nothing is broken, nothing is copied.
- The `buffer` is used again for every line. So one place in the heap is enough for a file of any length.

Now the search itself. It takes everything that can `BufRead`, and it writes into everything that can `Write`:

```rust
use std::io::{self, BufRead, Write};

/// Writes the lines with `text` to `out`. Gives the number of hits.
fn search(mut input: impl BufRead, text: &str, mut out: impl Write) -> io::Result<u64> {
    let mut buffer = Vec::new();
    let mut hits = 0;
    let mut number = 0;
    while input.read_until(b'\n', &mut buffer)? > 0 {
        number += 1;
        let line = String::from_utf8_lossy(&buffer);
        let line = line.trim_end_matches(['\n', '\r']);
        if line.contains(text) {
            hits += 1;
            writeln!(out, "{number}:{line}")?;
        }
        buffer.clear();
    }
    Ok(hits)
}

fn main() -> io::Result<()> {
    let mut result = Vec::new();
    let hits = search("a pause\nmilk\nno pause\n".as_bytes(), "pause", &mut result)?;
    println!("{hits} hits: {:?}", String::from_utf8_lossy(&result));

    search("a pause\n".as_bytes(), "pause", io::stdout().lock())?;
    Ok(())
}
```

```text
2 hits: "1:a pause\n3:no pause\n"
1:a pause
```

This is the reward for traits: in the program, the source is a file and the target the screen. In a test, both are lists of bytes. `search` does not notice the difference.

## Step 4: walk through directories

**Task:** make a list of all files from the arguments. With `-r`, go into directories, too. A directory without `-r` is a problem that is reported.

```rust
use std::path::{Path, PathBuf};
use std::{fs, io};

fn walk(path: &Path, files: &mut Vec<PathBuf>) -> io::Result<()> {
    if !fs::symlink_metadata(path)?.is_dir() {
        files.push(path.to_path_buf());
        return Ok(());
    }
    let mut entries = fs::read_dir(path)?.collect::<Result<Vec<_>, _>>()?;
    entries.sort_by_key(|e| e.file_name());
    for entry in entries {
        walk(&entry.path(), files)?;
    }
    Ok(())
}

fn main() -> io::Result<()> {
    fs::create_dir_all("notes/old")?;
    fs::write("notes/a.txt", "milk\npause on Tuesday\n")?;
    fs::write("notes/old/b.txt", "no pause\n")?;
    fs::write("notes/old/photo.jpg", b"\xff\xd8\x00\x00pause")?;

    let mut files = Vec::new();
    walk(Path::new("notes"), &mut files)?;
    for file in &files {
        println!("{}", file.display());
    }
    println!("{:?}", walk(Path::new("nothing"), &mut files).map_err(|e| e.kind()));
    Ok(())
}
```

```text
notes/a.txt
notes/old/b.txt
notes/old/photo.jpg
Err(NotFound)
```

- `walk` calls itself for each directory: **recursion**. It ends, because every tree of directories ends.
- `symlink_metadata` looks at the link itself and does not follow it. A link to the own parent would otherwise be a walk without end.
- `read_dir` gives the entries in any order. For an output that is always the same, we sort.
- `path.display()` prints a path. File names need not be UTF-8, so a `Path` has no `Display` of its own.

## Step 5: everything together

**Task:** put the parts together. New are: the name of the file in front of each hit (only with several files), pictures and other binary files, the count, and the exit code.

How does one recognise a binary file? `grep` takes a simple rule: if there is a zero byte in it, it is not a text. We look at the first block.

```rust
use std::fmt;
use std::fs::{self, File};
use std::io::{self, BufRead, BufReader, BufWriter, Write};
use std::path::{Path, PathBuf};
use std::process::ExitCode;

#[derive(Debug, Default, PartialEq)]
struct Options {
    text: String,
    files: Vec<String>,
    ignore_case: bool,
    numbers: bool,
    invert: bool,
    count: bool,
    recursive: bool,
}

#[derive(Debug, PartialEq)]
enum UsageError {
    UnknownFlag(char),
    NoText,
}

impl fmt::Display for UsageError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::UnknownFlag(c) => write!(f, "unknown option -{c}"),
            Self::NoText => write!(f, "the text to search for is missing"),
        }
    }
}

impl Options {
    fn parse(args: impl IntoIterator<Item = String>) -> Result<Self, UsageError> {
        let mut options = Self::default();
        let mut words = Vec::new();
        let mut flags_allowed = true;
        for arg in args {
            match arg.strip_prefix('-') {
                Some("-") if flags_allowed => flags_allowed = false,
                Some(flags) if flags_allowed && !flags.is_empty() => {
                    for flag in flags.chars() {
                        match flag {
                            'i' => options.ignore_case = true,
                            'n' => options.numbers = true,
                            'v' => options.invert = true,
                            'c' => options.count = true,
                            'r' => options.recursive = true,
                            other => return Err(UsageError::UnknownFlag(other)),
                        }
                    }
                }
                _ => words.push(arg),
            }
        }
        let mut words = words.into_iter();
        options.text = words.next().ok_or(UsageError::NoText)?;
        if options.ignore_case {
            options.text = options.text.to_lowercase();
        }
        options.files = words.collect();
        Ok(options)
    }

    fn matches(&self, line: &str) -> bool {
        let found = if self.ignore_case {
            line.to_lowercase().contains(&self.text)
        } else {
            line.contains(&self.text)
        };
        found != self.invert
    }
}

/// Searches one source. `name` stands in front of each hit, if there is one.
fn search(
    mut input: impl BufRead,
    name: Option<&Path>,
    options: &Options,
    out: &mut impl Write,
) -> io::Result<u64> {
    let binary = input.fill_buf()?.contains(&0);
    let mut buffer = Vec::new();
    let mut hits = 0;
    let mut number = 0;
    while input.read_until(b'\n', &mut buffer)? > 0 {
        number += 1;
        let line = String::from_utf8_lossy(&buffer);
        let line = line.trim_end_matches(['\n', '\r']);
        if options.matches(line) {
            hits += 1;
            if binary && !options.count {
                if let Some(name) = name {
                    writeln!(out, "{}: binary file matches", name.display())?;
                }
                return Ok(hits);
            }
            if !options.count {
                if let Some(name) = name {
                    write!(out, "{}:", name.display())?;
                }
                if options.numbers {
                    write!(out, "{number}:")?;
                }
                writeln!(out, "{line}")?;
            }
        }
        buffer.clear();
    }
    if options.count {
        if let Some(name) = name {
            write!(out, "{}:", name.display())?;
        }
        writeln!(out, "{hits}")?;
    }
    Ok(hits)
}

/// Collects the files below `path`. Problems are reported to `problem`, and the walk goes on.
fn walk(path: &Path, recursive: bool, files: &mut Vec<PathBuf>, problem: &mut dyn FnMut(&Path, String)) {
    let is_dir = match fs::metadata(path) {
        Ok(data) => data.is_dir(),
        Err(e) => return problem(path, e.to_string()),
    };
    if !is_dir {
        return files.push(path.to_path_buf());
    }
    if !recursive {
        return problem(path, String::from("is a directory"));
    }
    let entries = match fs::read_dir(path).and_then(|e| e.collect::<Result<Vec<_>, _>>()) {
        Ok(entries) => entries,
        Err(e) => return problem(path, e.to_string()),
    };
    let mut paths: Vec<PathBuf> = entries
        .iter()
        .filter(|e| !e.file_type().is_ok_and(|t| t.is_symlink()))
        .map(|e| e.path())
        .collect();
    paths.sort();
    for path in &paths {
        walk(path, recursive, files, problem);
    }
}

/// Gives (found something, had a problem).
fn run(options: &Options, out: &mut impl Write) -> io::Result<(bool, bool)> {
    if options.files.is_empty() {
        let hits = search(io::stdin().lock(), None, options, out)?;
        return Ok((hits > 0, false));
    }
    let mut problems = false;
    let mut report = |path: &Path, text: String| {
        problems = true;
        eprintln!("mgrep: {}: {text}", path.display());
    };
    let mut files = Vec::new();
    for file in &options.files {
        walk(Path::new(file), options.recursive, &mut files, &mut report);
    }
    let many = options.recursive || options.files.len() > 1;
    let mut found = false;
    for file in &files {
        match File::open(file) {
            Ok(handle) => {
                let name = many.then_some(file.as_path());
                found |= search(BufReader::with_capacity(1 << 16, handle), name, options, out)? > 0;
            }
            Err(e) => report(file, e.to_string()),
        }
    }
    Ok((found, problems))
}

fn main() -> ExitCode {
    let options = match Options::parse(std::env::args().skip(1)) {
        Ok(options) => options,
        Err(problem) => {
            eprintln!("mgrep: {problem}\nusage: mgrep [-invcr] TEXT [FILE...]");
            return ExitCode::from(2);
        }
    };
    let mut out = BufWriter::new(io::stdout().lock());
    match run(&options, &mut out).and_then(|result| out.flush().map(|()| result)) {
        Ok((_, true)) => ExitCode::from(2),
        Ok((true, false)) => ExitCode::SUCCESS,
        Ok((false, false)) => ExitCode::from(1),
        Err(e) if e.kind() == io::ErrorKind::BrokenPipe => ExitCode::SUCCESS,
        Err(e) => {
            eprintln!("mgrep: {e}");
            ExitCode::from(2)
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn options(line: &str) -> Options {
        Options::parse(line.split(' ').map(String::from)).expect("the test has good arguments")
    }

    fn found(line: &str, text: &[u8]) -> String {
        let mut out = Vec::new();
        search(text, None, &options(line), &mut out).expect("memory has no errors");
        String::from_utf8_lossy(&out).to_string()
    }

    #[test]
    fn plain_search() {
        assert_eq!(found("pause", b"a pause\nmilk\nPause\n"), "a pause\n");
    }

    #[test]
    fn flags_can_be_combined() {
        assert_eq!(found("-in pause", b"a pause\nmilk\nPause"), "1:a pause\n3:Pause\n");
        assert_eq!(found("-vc pause", b"a pause\nmilk\nPause"), "2\n");
    }

    #[test]
    fn no_utf8_is_no_problem() {
        assert_eq!(found("lait", b"caf\xe9 au lait\n"), "caf\u{fffd} au lait\n");
    }

    #[test]
    fn wrong_arguments() {
        let parse = |line: &str| Options::parse(line.split(' ').map(String::from));
        assert_eq!(parse("-x a"), Err(UsageError::UnknownFlag('x')));
        assert_eq!(parse("-n"), Err(UsageError::NoText));
        assert_eq!(parse("-- -n").map(|o| o.text), Ok(String::from("-n")));
    }
}
```

First the tests, then the real thing:

```bash
cargo test -q
```

```text

running 4 tests
....
test result: ok. 4 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
```

```bash
cargo build -q --release
cp target/release/mgrep .
./mgrep -rn pause notes
echo "exit code $?"
```

```text
notes/a.txt:2:pause on Tuesday
notes/old/b.txt:1:no pause
notes/old/photo.jpg: binary file matches
exit code 0
```

```bash
./mgrep -c a Cargo.toml src/main.rs
./mgrep pause notes nothing; echo "exit code $?"
printf 'latte\ntea\n' | ./mgrep -v tea
./mgrep mocha Cargo.toml; echo "exit code $?"
./mgrep -z x; echo "exit code $?"
```

```text
Cargo.toml:2
src/main.rs:94
mgrep: notes: is a directory
mgrep: nothing: No such file or directory (os error 2)
exit code 2
latte
exit code 1
mgrep: unknown option -z
usage: mgrep [-invcr] TEXT [FILE...]
exit code 2
```

Three places deserve a second look:

1. **`BufWriter`.** `println!` writes each line on its own to the operating system if the target is a terminal. For a million hits, that is slow. A `BufWriter` collects. But then you must call `flush()` at the end and look at the result, otherwise a full disk goes unnoticed.
2. **`BrokenPipe`.** With `mgrep a big.txt | head -1`, `head` ends after one line and closes the pipe. Our next `write` gets an error. For a filter, this is a normal end, not a problem. With `println!`, the program would panic here.
3. **`problem: &mut dyn FnMut(...)`.** The walk reports, but it does not decide how it is printed. In a test, one would collect the messages in a list.

```guess
? `mgrep` finds hits in ten files, and one file is not readable. Which exit code?
- 0, because something was found
- 1
+ 2, there was a problem
! Otherwise a script would never learn that a part was not searched. Better one alarm too many than a silent gap.
```

## Step 6: the race

A file with four million lines, about 200 megabytes, and one hit at the very end:

```bash
yes "The machine at the station needs more beans and milk" | head -4000000 > big.txt
echo "Bruna needs a pause on Tuesday" >> big.txt
```

```bash norun
time ./mgrep Tuesday big.txt
time LC_ALL=C.UTF-8 grep Tuesday big.txt
```

```text title="Example run"
Bruna needs a pause on Tuesday

real	0m0.314s
user	0m0.258s
sys	0m0.052s
Bruna needs a pause on Tuesday

real	0m0.041s
user	0m0.004s
sys	0m0.037s
```

(`real` is the time on the clock, `user` the work of the program, `sys` the work of the kernel for it.)

A third of a second for 200 megabytes. Not bad for an afternoon, and still seven times slower than the original. GNU `grep` is so quick because it does **not** look at lines: it searches for the text in large blocks, and only for a hit does it look for the beginning and end of the line. Our version touches each line, checks UTF-8, and searches in it.

If you like, make it quicker, one step at a time, and measure after each:

1. Compare bytes, without `from_utf8_lossy` for each line: the crate `memchr` has `memmem::find(&buffer, text)`.
2. Search in the whole block, and cut out lines only for hits.
3. Several files at once, on all cores (after stage 5).

A tool that does all this and more is called `ripgrep`. It is written in Rust, and its source code is worth reading.

## Troubleshooting

| Symptom | Cause |
| --- | --- |
| The output is empty, but the exit code is 0 | `flush` is missing. The `BufWriter` was dropped with an error that nobody saw |
| Never ends | Without FILE, it reads the keyboard. End with Ctrl+D |
| Every line appears with an empty line behind it | The line break was not cut off, and `writeln!` adds a second one |
| Hits at the end of a Windows file look strange | `\r` in front of `\n`. That is why `trim_end_matches(['\n', '\r'])` |
| Runs for ever in a directory | A symbolic link points upwards. Do not follow links |

## Make it yours

Each point has a test in mind. Write the test first.

1. `-l`: print only the names of the files with hits. Stop after the first hit in a file.
2. `-w`: only whole words. "art" must not find "start". What is the border of a word?
3. `-A 2`: also show two lines **after** each hit. What happens if two hits lie close together?
4. Colour the hit red if the output is a terminal: `io::stdout().is_terminal()` from the trait `IsTerminal`, and `\x1b[31m...\x1b[0m`.
5. Directories such as `.git` and `target` should be skipped. With which option can one still search them?
6. Hard: `mgrep 'a.c'` with `.` for any character and `*` for "as many as you like". Rob Pike wrote such a search in 30 lines of C. It is a wonderful exercise in recursion.

<details>
<summary>Hints and solutions for 1, 2 and 6</summary>

**Names only (1).** A field `names_only` in `Options`. In `search`, directly after `hits += 1`, write the name and `return Ok(hits)`.
**Whole words (2).** Look at the character before and behind the hit. If both are neither letter, digit nor `_`, it is a whole word:

   ```rust norun
   fn has_word(line: &str, word: &str) -> bool {
       let part_of_word = |c: char| c.is_alphanumeric() || c == '_';
       line.match_indices(word).any(|(at, _)| {
           let before = line[..at].chars().next_back();
           let after = line[at + word.len()..].chars().next();
           !before.is_some_and(part_of_word) && !after.is_some_and(part_of_word)
       })
   }
   ```

**A small pattern language (6).** Three functions that call each other, on slices of characters:

   ```rust
   fn search(pattern: &str, text: &str) -> bool {
       let (p, t): (Vec<char>, Vec<char>) = (pattern.chars().collect(), text.chars().collect());
       (0..=t.len()).any(|start| here(&p, &t[start..]))
   }

   fn here(p: &[char], t: &[char]) -> bool {
       match (p, t) {
           ([], _) => true,
           ([c, '*', rest @ ..], _) => star(*c, rest, t),
           ([c, rest @ ..], [first, more @ ..]) => (*c == '.' || c == first) && here(rest, more),
           _ => false,
       }
   }

   fn star(c: char, rest: &[char], mut t: &[char]) -> bool {
       loop {
           if here(rest, t) {
               return true;
           }
           match t {
               [first, more @ ..] if c == '.' || c == *first => t = more,
               _ => return false,
           }
       }
   }

   fn main() {
       for (pattern, text) in [("B.*a", "Bruna"), ("r.*n", "Bruna"), ("un*a", "Brunnna"), ("x*y", "abc")] {
           println!("{pattern} in {text}: {}", search(pattern, text));
       }
   }
   ```

   ```text
   B.*a in Bruna: true
   r.*n in Bruna: true
   un*a in Brunnna: true
   x*y in abc: false
   ```

   `rest @ ..` in a list pattern means: "the rest, and call it `rest`". The patterns of page 14 do nearly all the work.

</details>

## Break-fix scenario

Time limit: 25 minutes. `./22-project-grep/break.sh`, then `~/rust-labs/22-project-grep-broken`.

**The message from the CI:** "Since yesterday, our check `mgrep -r TODO src && exit 1` lets everything through. There **are** TODOs in the code!" Three tests are red.

<details>
<summary>Solution</summary>

1. `cargo test` first. Read which three fail, and take one after another.
2. `ignore_case` makes the line small, but not the search text. `-i TODO` can never find anything. The search text must become small once, in `parse`.
3. The exit codes for "nothing found" and "found" are exchanged. For the shell, 0 means yes, 1 means no. In code, `true` feels like 1, and so the mistake is an old classic.
4. In `run`, somebody added `fs::metadata(file)?` "to make sure that everything is there". One missing file now ends the whole search, and the files behind it are never searched. The line can go: `walk` already reports the problem and goes on.
5. The deeper lesson: the check in the CI treated **every** exit code other than 0 as "no TODOs", even 2, "problem". Better: `mgrep -r TODO src; [ $? -eq 1 ]`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Why does `search` take `impl BufRead` and not a `File`?
- It is quicker
+ Then it also works with standard input, and with bytes in a test
- A `File` cannot be read line by line
! A trait as a seam.

? Which exit code does `grep` have if nothing was found? Type the number.
= 1
! 0 is found, 2 is a problem.

? Where do error messages of a command-line tool belong?
- Standard output
+ Standard error
- A log file
! Otherwise they end up between the data of the pipe.

? What does a `BufReader` save?
- Memory
+ Many small questions to the operating system
- Error handling
! It fetches large blocks and hands out small pieces.

? Why is `buffer.clear()` better here than a new `Vec` for each line?
- It is shorter
+ The place in the heap is used again
- `Vec` can only be used once
! For millions of lines, that is a clear difference.

? Your program writes into `| head -1`. Which kind of error do you get after some time? Type its name.
~ BrokenPipe
~ Broken pipe
! The reader is gone. For a filter, that is a normal end.

? What must you not forget at the end with a `BufWriter`? Type the method.
~ flush
~ flush()
! And look at its result. `drop` also writes the rest, but swallows errors.

? Why does the walk not follow symbolic links?
- They are always broken
+ A link to a parent directory would lead in circles
- It is forbidden
! Real tools offer it as an option and then remember where they have been.

? What does `--` mean as an argument?
+ From here on, everything is a normal word, even if it begins with `-`
- Repeat the last command
- A comment
! So one can search for `-n`.

? What does `from_utf8_lossy` do with bytes that are not valid UTF-8?
- It panics
- It leaves the line out
+ It replaces them by `�`
! So one old file does not stop the search.
```

## The same idea in other languages

The Go course builds its tools with goroutines from the beginning, and the Python course writes comparable helpers in a quarter of the lines. Compare three things: how long the program is, how long it takes for `big.txt`, and how it behaves with a file that is not UTF-8. In Python, `open()` breaks off there with a `UnicodeDecodeError` if you do not say `errors="replace"`. In Go, a string may contain any bytes. In Rust, the type forces you to decide.

## Oral questions

1. *Why does the project begin with a function without files?* ([Step 1](#step-1-the-heart-without-files))
2. *Which three exit codes are there, and who needs them?* ([What you build](#what-you-build))
3. *What happens with `| head -1`, and what does the program do?* ([Step 5](#step-5-everything-together))
4. *Why is GNU grep quicker?* ([Step 6](#step-6-the-race))
5. *What would you change to search a thousand files at the same time?* ([Step 6](#step-6-the-race))

## Primary sources

- [The Rust Programming Language, chapter 12: a command-line program](https://doc.rust-lang.org/book/ch12-00-an-io-project.html), a similar project with other emphasis
- [Standard library: `std::io`](https://doc.rust-lang.org/std/io/)
- [GNU grep: exit status](https://www.gnu.org/software/grep/manual/html_node/Exit-Status.html)
- [ripgrep is faster than grep, ag, git grep, ucg, pt, sift](https://burntsushi.net/ripgrep/), Andrew Gallant explains in depth what makes a search quick
- [A Regular Expression Matcher](https://www.cs.princeton.edu/courses/archive/spr09/cos333/beautiful.html), Brian Kernighan about the 30 lines of Rob Pike

```next
win You have built a real tool, with options, tests and manners. Lena finds the note: "*Tuesday: free the names after the school class!!! R.*" So he knew it all the time.
hook Your program has 250 lines in one file. Imagine 25,000. In the next stage, code becomes something that ten people can work on for ten years.
/programming/rust/#stage-4-code-that-others-can-trust | Code that others can trust
```
