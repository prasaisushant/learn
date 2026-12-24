---
title: Command-line tools
description: Tools that people and scripts like to use. Arguments with clap, settings from several places, output for both kinds of readers, colours, pipes, signals and tests.
sidebar:
  label: Command-line tools
  order: 35
---

*Tested with Rust 1.100.1 (edition 2024) and clap 4.6. Time: about 90 minutes with the lab.*

```story
Friday evening. Ben wants to know which old orders would be deleted. Only look, not delete. He types `cleanup --dry-rnu`, and presses Enter.
The tool says nothing. It has never heard of `--dry-rnu`, so it did what bad tools do: it ignored it. And then it did its work. 41,000 orders.
"There is a backup", says Ada. "And there is a rule: **a tool that does not understand something must stop.**" She opens her editor. "Today you will build tools whose authors have already made your typing mistakes."
```

```guess
? `mytool | head -n 1` shows one line. Then a Rust program that uses `println!` often reports a panic. Why?
- `head` sends an error message
+ `head` has closed the pipe, and `println!` panics when it cannot write
- Rust does not support pipes
! `head` has seen enough, and goes. The next `println!` writes into a pipe with nobody at the other end. You will see it happen below, and repair it in three lines.
```

## The basics first

### A tool in twelve lines

In [A complete small program](/programming/rust/06-input-and-programs/), you took `env::args()` apart by hand. In the grep project, you wrote your own little parser, about 60 lines long. For real tools, there is `clap` (*command line argument parser*):

```bash
cargo new beans -q
cd beans
cargo add clap --features derive -q
printf '\n[lints.cargo]\nunused_dependencies = "allow"\n' >> Cargo.toml
```

The last line is only for this page. We try out one library after another in the same project, and Cargo would warn each time that the previous one is unused.

```rust title="src/main.rs"
use clap::Parser;

/// Orders beans for a branch
#[derive(Parser)]
struct Args {
    /// Name of the branch
    branch: String,

    /// How many kilograms
    #[arg(short, long, default_value_t = 5)]
    kilos: u32,

    /// Deliver today
    #[arg(long)]
    express: bool,
}

fn main() {
    let args = Args::parse();
    let how = if args.express { "today" } else { "tomorrow" };
    println!("{} kg for {}, {how}", args.kilos, args.branch);
}
```

```bash
cargo build -q
./target/debug/beans harbour
./target/debug/beans harbour --kilos 12 --express
./target/debug/beans -k 3 station
```

```text
5 kg for harbour, tomorrow
12 kg for harbour, today
3 kg for station, tomorrow
```

You describe a **struct**. `#[derive(Parser)]` writes the code that fills it.

- A field without `#[arg]` is a **positional** argument: only its place counts, not a name.
- `short` gives `-k`, `long` gives `--kilos`. The names come from the field.
- `default_value_t = 5`: the value if nobody says anything.
- `bool` with `long` is a **flag**: there or not there. No value.
- `u32`: clap turns the text into a number, and refuses everything else.

### What you get for free

```bash
./target/debug/beans --help
```

```text
Orders beans for a branch

Usage: beans [OPTIONS] <BRANCH>

Arguments:
  <BRANCH>  Name of the branch

Options:
  -k, --kilos <KILOS>  How many kilograms [default: 5]
      --express        Deliver today
  -h, --help           Print help
```

The `///` comments have become the help text. So the help can never be forgotten: it stands right beside the field.

And Ben's typing mistake?

```bash
./target/debug/beans harbour --expres
echo "exit code $?"
./target/debug/beans harbour --kilos many
echo "exit code $?"
./target/debug/beans
echo "exit code $?"
```

```text
error: unexpected argument '--expres' found

  tip: a similar argument exists: '--express'

Usage: beans --express <BRANCH>

For more information, try '--help'.
exit code 2
error: invalid value 'many' for '--kilos <KILOS>': invalid digit found in string

For more information, try '--help'.
exit code 2
error: the following required arguments were not provided:
  <BRANCH>

Usage: beans <BRANCH>

For more information, try '--help'.
exit code 2
```

It stops, says what is wrong, suggests the right word, and gives **exit code 2**. This is the usual number for "you called me in the wrong way". Scripts notice that something has failed. And all this happens before the first line of your own code runs.

```cards
star | Positional | The thing it is about: `harbour`, a file name. One or two at most
gear | Option | `--kilos 12`: a setting with a value
bell | Flag | `--express`: yes or no
book | --help | Written by you as comments, shown by clap
```

:::tip[First visit?]
With `Parser`, `#[arg(short, long)]` and `default_value_t`, you can build a proper tool. Read "Subcommands" when your tool can do several things, and "Pipes" in any case: the fault with `head` hits everybody once.
:::

## Why this matters

On 28 February 2017, an engineer at Amazon wanted to switch off a few servers of the storage service S3. One of the inputs to the command was wrong, and a much larger number of servers disappeared. S3 in the region us-east-1 was down for about four hours, and with it a good part of the internet. Amazon's report does not blame the person. It names the changes to **the tool**: it now removes capacity more slowly, and refuses to go below a minimum.

A command-line tool is an interface for tired people at three in the morning. It is worth thinking about.

## Objectives

After this page you can:

- describe arguments, options and subcommands with types
- check values before anything happens
- take settings from flags, environment and a file, in the right order
- write output that both people and scripts can use
- handle closed pipes, colours and Ctrl+C correctly
- call other programs safely
- test a tool from the outside

## Prerequisites

- [A complete small program](/programming/rust/06-input-and-programs/), [Errors](/programming/rust/15-errors/), [Testing](/programming/rust/24-testing/)
- [The shell](/linux/01-shell/): pipes, exit codes, environment variables

## Mental model

```scene
title Two doors out
u person 0,0.8 "Person" "or a script"
t gear 36,0.8 "Your tool" ""
o file 73,0 "stdout" "results"
e bell 73,0.8 "stderr" "messages"
c list 73,1.6 "Exit code" "0, 1, 2"
n pipe 100,0 "Next tool" "jq, sort, head"
u -- t
t -- o
t -- e
t -- c
o -- n
step Arguments, environment and standard input come in. | u>t "what I want" | t
step The result goes to stdout, and nothing else. No "Loading...", no greeting. | t>o>n "data" green | o,n
step Everything that is meant for people goes to stderr. It stays visible, even if stdout goes into a file. | t>e "3 skipped" orange | e
step At the end, a number. A script reads only this. | t>c "0 good, 1 failed, 2 wrong call" blue | c
```

**stdout is for the result, stderr for the conversation, the exit code for the decision.** Whoever keeps to this can be combined with any other tool.

## In depth

### Subcommands

Like `git commit` and `git push`: one tool, several verbs. For this, an enum fits exactly.

```rust title="src/main.rs"
use clap::{Parser, Subcommand, ValueEnum};

/// Looks after the bean stock
#[derive(Parser)]
#[command(version, arg_required_else_help = true)]
struct Cli {
    /// Say more (twice: even more)
    #[arg(short, long, global = true, action = clap::ArgAction::Count)]
    verbose: u8,

    #[command(subcommand)]
    command: Command,
}

#[derive(Subcommand)]
enum Command {
    /// Show the stock
    List {
        /// Only this kind
        #[arg(long, value_enum)]
        kind: Option<Kind>,
    },
    /// Remove old bags
    Remove {
        /// Older than this many days
        #[arg(long, value_name = "DAYS", value_parser = clap::value_parser!(u16).range(7..))]
        older_than: u16,
        /// Only show what would happen
        #[arg(long, conflicts_with = "yes")]
        dry_run: bool,
        /// Do not ask
        #[arg(long)]
        yes: bool,
    },
}

#[derive(Clone, Copy, Debug, ValueEnum)]
enum Kind {
    Arabica,
    Robusta,
}

fn main() {
    let cli = Cli::parse();
    if cli.verbose > 0 {
        eprintln!("verbose level {}", cli.verbose);
    }
    match cli.command {
        Command::List { kind } => println!("list, kind {kind:?}"),
        Command::Remove { older_than, dry_run, yes } => {
            println!("remove, older than {older_than}, dry run {dry_run}, yes {yes}");
        }
    }
}
```

```bash
cargo build -q
./target/debug/beans list --kind arabica
./target/debug/beans remove --older-than 30 --dry-run -vv
./target/debug/beans list --kind tea
./target/debug/beans remove --older-than 0
./target/debug/beans remove --older-than 30 --dry-run --yes
```

```text
list, kind Some(Arabica)
verbose level 2
remove, older than 30, dry run true, yes false
error: invalid value 'tea' for '--kind <KIND>'
  [possible values: arabica, robusta]

For more information, try '--help'.
error: invalid value '0' for '--older-than <DAYS>': 0 is not in 7..=65535

For more information, try '--help'.
error: the argument '--dry-run' cannot be used with '--yes'

Usage: beans remove --older-than <DAYS> --dry-run

For more information, try '--help'.
```

| Attribute | Effect |
| --- | --- |
| `#[command(version)]` | `--version`, with the number from `Cargo.toml` |
| `arg_required_else_help = true` | Called without anything: show the help |
| `global = true` | The option also works after the subcommand |
| `ArgAction::Count` | Count how often it occurs: `-vv` is 2 |
| `#[command(subcommand)]` | This field is the verb |
| `value_enum`, `ValueEnum` | Only the names of the variants are allowed |
| `value_name = "DAYS"` | The word that the help shows as a placeholder |
| `value_parser = ...range(7..)` | At least 7. Somebody who types 0 wants to delete everything, or has made a mistake |
| `conflicts_with = "yes"` | Not both |
| `Option<T>` | May be missing. `Vec<T>`: may occur several times |

Note where the checks are: **in the description**. When `match` runs, everything is already good. It is the idea from [Designing an interface](/programming/rust/26-interface-design/): turn unchecked text into a good type at the edge, once.

If you have a type of your own with `FromStr` (like `Seconds` or `Address`), you can use it as a field directly. clap calls `parse` and shows your error message.

### Settings from several places

Where does the setting "address of the server" come from? In real tools, from four places. The one nearest to the person wins:

```boxes
title Who wins? The topmost one that says something
row 1
seg --server on the command line | only for this one call | green
row 2
seg BEANS_SERVER in the environment | for this shell, this container | blue
row 3
seg beans.conf | for this machine | orange
row 4
seg default value in the program | for everybody | gray
```

clap can do 1, 2 and 4 by itself, with the feature `env`. The file, we add ourselves:

```bash
cargo add clap --features derive,env -q
cargo add anyhow -q
```

```rust title="src/main.rs"
use anyhow::{Context, bail};
use clap::Parser;
use std::path::{Path, PathBuf};

#[derive(Parser)]
struct Args {
    /// Address of the stock server
    #[arg(long, env = "BEANS_SERVER")]
    server: Option<String>,

    /// Settings file
    #[arg(long, default_value = "beans.conf")]
    config: PathBuf,
}

/// Reads `server = ADDRESS`. A missing file is all right.
fn from_file(path: &Path) -> anyhow::Result<Option<String>> {
    let text = match std::fs::read_to_string(path) {
        Ok(text) => text,
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => return Ok(None),
        Err(e) => return Err(e).with_context(|| format!("cannot read {}", path.display())),
    };
    let mut server = None;
    for (number, line) in text.lines().enumerate() {
        match line.split_once('=').map(|(name, value)| (name.trim(), value.trim())) {
            Some(("server", value)) => server = Some(value.to_string()),
            _ => bail!("{}, line {}: I do not understand {line:?}", path.display(), number + 1),
        }
    }
    Ok(server)
}

fn main() -> anyhow::Result<()> {
    let args = Args::parse();
    let server = match args.server {
        Some(server) => server,
        None => from_file(&args.config)?.unwrap_or_else(|| "localhost:7000".into()),
    };
    println!("using {server}");
    Ok(())
}
```

```bash
cargo build -q
./target/debug/beans
echo "server = store.example:7000" > beans.conf
./target/debug/beans
BEANS_SERVER=test.example:7000 ./target/debug/beans
BEANS_SERVER=test.example:7000 ./target/debug/beans --server now.example:7000
echo "sevrer = oops" > beans.conf
./target/debug/beans
echo "exit code $?"
rm beans.conf
```

```text
using localhost:7000
using store.example:7000
using test.example:7000
using now.example:7000
Error: beans.conf, line 1: I do not understand "sevrer = oops"
exit code 1
```

Two decisions in it: a file that does not exist is fine (then the default applies). But a file that exists and has a mistake in it is an **error**. Never ignore an unknown name in a file. This is Ben's `--dry-rnu` again, only in another place.

:::caution[No passwords as arguments]
`--password secret` can be read by every user of the machine with `ps`, and it lands in the history of the shell. Take a file (`--password-file`), the environment, or standard input. With `hide_env_values = true`, clap does not show the current value in the help.
:::

### Pipes: the panic with head

```rust title="src/main.rs"
fn main() {
    for number in 1..=100_000 {
        println!("bag {number}");
    }
}
```

```bash
cargo build -q
./target/debug/beans | head -n 1
```

```text title="Example run"
bag 1

thread 'main' (19815) panicked at /rustc/20ddd01716a87c0fcf06ae4752d85a4abc15bcdf/library/std/src/io/stdio.rs:1209:9:
failed printing to stdout: Broken pipe (os error 32)
note: run with `RUST_BACKTRACE=1` environment variable to display a backtrace
```

What has happened?

1. `head` reads one line, prints it, and ends.
2. The pipe now has nobody at the other end. The kernel tells the writer: error `EPIPE`, "Broken pipe".
3. A C program would normally be ended quietly by the signal SIGPIPE at this point. Rust switches this signal **off** at the start, so that servers do not die from it. So the writing gives an error.
4. `println!` has no way of reporting an error. So it panics.

The solution: write with `writeln!`, which gives a `Result`, and treat "broken pipe" as a normal end.

```rust title="src/main.rs"
use std::io::{self, BufWriter, ErrorKind, Write};
use std::process::ExitCode;

fn print_all(out: &mut impl Write) -> io::Result<()> {
    for number in 1..=100_000 {
        writeln!(out, "bag {number}")?;
    }
    out.flush()
}

fn main() -> ExitCode {
    let mut out = BufWriter::new(io::stdout().lock());
    match print_all(&mut out) {
        Ok(()) => ExitCode::SUCCESS,
        Err(e) if e.kind() == ErrorKind::BrokenPipe => ExitCode::SUCCESS,
        Err(e) => {
            eprintln!("error: {e}");
            ExitCode::FAILURE
        }
    }
}
```

```bash
cargo build -q
./target/debug/beans | head -n 1
./target/debug/beans | tail -n 1
./target/debug/beans > /dev/full
echo "exit code $?"
```

```text
bag 1
bag 100000
error: No space left on device (os error 28)
exit code 1
```

`/dev/full` is a device on Linux that always says "the disk is full". An ideal test: does your tool notice when it cannot write its result? Many well-known tools have failed this one.

`lock()` holds the output for the whole time, `BufWriter` collects small pieces into large ones. Together, this is often ten times quicker than `println!` in a loop. And `flush()` at the end is important: only so do you hear about an error in the last piece.

### For people and for machines

A table is nice for people, and a trouble for scripts. So offer both:

```bash
cargo add serde --features derive -q
cargo add serde_json -q
```

```rust title="src/main.rs"
use clap::{Parser, ValueEnum};
use serde::Serialize;
use std::io::{IsTerminal, stdout};

#[derive(Parser)]
struct Args {
    #[arg(long, value_enum, default_value_t = Format::Table)]
    format: Format,
}

#[derive(Clone, Copy, ValueEnum)]
enum Format {
    Table,
    Json,
}

#[derive(Serialize)]
struct Bag {
    kind: &'static str,
    kilos: u32,
}

fn main() -> anyhow::Result<()> {
    let stock = [Bag { kind: "Arabica", kilos: 12 }, Bag { kind: "Robusta", kilos: 1 }];
    match Args::parse().format {
        Format::Json => println!("{}", serde_json::to_string(&stock)?),
        Format::Table => {
            let colour = stdout().is_terminal() && std::env::var_os("NO_COLOR").is_none();
            for Bag { kind, kilos } in &stock {
                let (on, off) = if colour && *kilos < 3 { ("\x1b[31m", "\x1b[0m") } else { ("", "") };
                println!("{on}{kind:<10}{kilos:>4} kg{off}");
            }
        }
    }
    Ok(())
}
```

```bash
cargo build -q
./target/debug/beans
./target/debug/beans --format json
./target/debug/beans --format json | jq -r '.[] | select(.kilos < 3) | .kind'
```

```text
Arabica     12 kg
Robusta      1 kg
[{"kind":"Arabica","kilos":12},{"kind":"Robusta","kilos":1}]
Robusta
```

- `serde` and `serde_json` turn the struct into JSON. The next page is all about them.
- `is_terminal()` asks: is a person looking at this, or does it go into a file? Colours belong only on a screen. `\x1b[31m` switches to red, `\x1b[0m` back.
- `NO_COLOR` is an agreement between many tools: if this variable is set, no colours at all.
- `jq` is a tool that picks things out of JSON.

The JSON output is a **promise**. As soon as somebody has a script that reads `kilos`, you may add fields, but not rename them.

### Exit codes

| Code | Meaning |
| --- | --- |
| 0 | It worked |
| 1 | It failed, or (as with `grep`) nothing found |
| 2 | Wrong call |
| 128 + n | Ended by signal n: 130 is Ctrl+C, 143 is SIGTERM. The shell calculates it |

`main` may give back an `anyhow::Result`: `Err` becomes code 1, with the message on stderr. If you need more kinds, `main` gives an `ExitCode`:

```rust norun
fn main() -> ExitCode {
    match run(Args::parse()) {
        Ok(0) => ExitCode::from(1),      // nothing found
        Ok(_) => ExitCode::SUCCESS,
        Err(problem) => {
            eprintln!("error: {problem:#}");
            ExitCode::from(3)            // for example: server cannot be reached
        }
    }
}
```

`{problem:#}` prints the whole chain of an `anyhow` error in one line. Avoid `std::process::exit` in the middle of the program: it ends at once, without `drop`. So files are not flushed, and temporary ones stay lying around.

### Ctrl+C

Usually, you need to do nothing: Ctrl+C sends SIGINT, the program ends. It gets interesting when you leave a mess behind: half a file, a lock, a changed terminal. Then:

1. **Better: be built so that it does not matter.** Write to `result.tmp`, then rename to `result`. Renaming on one file system is a single step for the kernel: others see the old file or the new one, never half of one.
2. Catch the signal, and check a flag in the loop:

```bash
cargo add ctrlc -q
```

```rust title="src/main.rs"
use std::sync::atomic::{AtomicBool, Ordering::Relaxed};
use std::thread::sleep;
use std::time::Duration;

static STOP: AtomicBool = AtomicBool::new(false);

fn main() -> anyhow::Result<()> {
    ctrlc::set_handler(|| {
        if STOP.swap(true, Relaxed) {
            std::process::exit(130); // pressed twice: at once
        }
        eprintln!("stopping after this bag, press again to stop at once");
    })?;

    let mut done = 0;
    while done < 100 && !STOP.load(Relaxed) {
        sleep(Duration::from_millis(50));
        done += 1;
    }
    println!("stopped cleanly: {}", STOP.load(Relaxed));
    Ok(())
}
```

```bash
cargo build -q
./target/debug/beans &
sleep 0.3
kill -INT $!
wait $!
```

```text
stopping after this bag, press again to stop at once
stopped cleanly: true
```

`kill -INT` sends the same signal as Ctrl+C. With the feature `termination`, `ctrlc` also catches SIGTERM. In async programs, take `tokio::signal` instead, as in the health checker.

### Calling other programs

```rust title="src/main.rs"
use anyhow::{Context, bail};
use std::process::Command;

fn count_lines(file: &str) -> anyhow::Result<u64> {
    let output = Command::new("wc").arg("-l").arg("--").arg(file).output().context("cannot start wc")?;
    if !output.status.success() {
        bail!("wc: {}, {}", output.status, String::from_utf8_lossy(&output.stderr).trim());
    }
    let text = String::from_utf8(output.stdout)?;
    text.split_whitespace().next().context("wc gave nothing")?.parse().context("wc gave no number")
}

fn main() {
    std::fs::write("stock.txt", "a\nb\nc\n").unwrap();
    for file in ["stock.txt", "nothing.txt", "x; rm -rf /"] {
        match count_lines(file) {
            Ok(lines) => println!("{file}: {lines}"),
            Err(problem) => println!("{file}: {problem:#}"),
        }
    }
}
```

```bash
cargo run -q
```

```text
stock.txt: 3
nothing.txt: wc: exit status: 1, wc: nothing.txt: No such file or directory
x; rm -rf /: wc: exit status: 1, wc: 'x; rm -rf /': No such file or directory
```

- `Command` starts the program **directly**, without a shell in between. Each `arg` is one argument, whatever is in it. So `x; rm -rf /` is only a strange file name. Never write `Command::new("sh").arg("-c").arg(format!("wc -l {file}"))`: there, it would be a command.
- `--` means "from here on, no more options". Otherwise a file called `-c` would be taken for one.
- `output()` waits and collects everything. `status()` only waits, and the output goes straight to the screen. `spawn()` starts it and goes on at once.
- Two things can fail: starting it (`context`), and the program itself (`status`). Check both.

### Testing from the outside

Test the logic with normal unit tests. In addition, a few tests that call the finished program, like a person would. Put them into `tests/`, where Cargo gives you the path of the program:

```rust title="src/main.rs"
use clap::Parser;

#[derive(Parser)]
struct Args {
    #[arg(long, value_parser = clap::value_parser!(u16).range(7..))]
    older_than: u16,
}

fn main() {
    println!("removing bags older than {} days", Args::parse().older_than);
}

#[test]
fn the_description_is_consistent() {
    use clap::CommandFactory;
    Args::command().debug_assert();
}
```

```rust title="tests/cli.rs"
use std::process::{Command, Output};

fn beans(args: &[&str]) -> Output {
    Command::new(env!("CARGO_BIN_EXE_beans")).args(args).output().unwrap()
}

#[test]
fn normal_call() {
    let out = beans(&["--older-than", "30"]);
    assert!(out.status.success());
    assert_eq!(String::from_utf8_lossy(&out.stdout), "removing bags older than 30 days\n");
    assert!(out.stderr.is_empty());
}

#[test]
fn a_typing_mistake_does_nothing() {
    let out = beans(&["--older-than", "30", "--dry-rnu"]);
    assert_eq!(out.status.code(), Some(2));
    assert!(out.stdout.is_empty());
    assert!(String::from_utf8_lossy(&out.stderr).contains("--dry-rnu"));
}
```

```bash
cargo test -q 2>&1 | grep result
```

```text title="Example run"
test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
```

`debug_assert()` checks your description itself: two options with the same letter, for example. clap would only notice this at run time, so this one-line test belongs in every tool.

## Worked example

Ben's `cleanup` is written anew. What must it be able to do, so that Friday never happens again?

1. **Unknown option: stop.** clap does this.
2. **The dangerous thing must be said out loud.** Without `--yes`, it only shows what it *would* do. So the harmless way is the default, not the option.
3. **An upper limit.** More than 100 at once needs one more yes: `--max`. This is Amazon's lesson.
4. **People and scripts:** the list on stdout, the summary on stderr.

```bash
cargo remove ctrlc serde serde_json -q
```

```rust title="src/main.rs"
use anyhow::ensure;
use clap::Parser;
use std::io::{BufRead, stdin};

/// Deletes the orders whose ages (in days) come in on standard input
#[derive(Parser)]
struct Args {
    /// Only orders older than this
    #[arg(long, value_name = "DAYS", value_parser = clap::value_parser!(u32).range(7..))]
    older_than: u32,
    /// Really delete. Without it, only the list is shown
    #[arg(long)]
    yes: bool,
    /// Refuse to delete more than this
    #[arg(long, default_value_t = 100)]
    max: usize,
}

fn chosen(ages: &[u32], older_than: u32) -> Vec<u32> {
    ages.iter().copied().filter(|&age| age > older_than).collect()
}

fn main() -> anyhow::Result<()> {
    let args = Args::parse();
    let mut ages = Vec::new();
    for line in stdin().lock().lines() {
        ages.push(line?.trim().parse()?);
    }
    let old = chosen(&ages, args.older_than);
    if !args.yes {
        for age in &old {
            println!("{age}");
        }
        eprintln!("{} of {} would be deleted. Add --yes to do it.", old.len(), ages.len());
        return Ok(());
    }
    ensure!(old.len() <= args.max, "{} orders are more than --max {}, nothing deleted", old.len(), args.max);
    eprintln!("{} deleted", old.len());
    Ok(())
}
```

```bash
cargo build -q
printf '3\n40\n200\n' | ./target/debug/beans --older-than 30
printf '3\n40\n200\n' | ./target/debug/beans --older-than 30 --yes
seq 1000 | ./target/debug/beans --older-than 30 --yes
echo "exit code $?"
cd ..
```

```text
40
200
2 of 3 would be deleted. Add --yes to do it.
2 deleted
Error: 970 orders are more than --max 100, nothing deleted
exit code 1
```

**What you should remember:** Make the harmless thing easy and the dangerous thing explicit. Stop at everything that you do not understand. Ask before you begin, not in the middle.

## Demo lab

1. `./35-command-line-tools/setup.sh`, then `cd ~/rust-labs/35-command-line-tools`.
2. `TASK.md` describes a tool `stock`: it reads a small file with the bean stock, and has the subcommands `list` (`--format table|json`, `--below KILOS`), `take KIND KILOS` and `add KIND KILOS`. The file is found through `--file`, `STOCK_FILE`, or the default.
3. The tests in `tests/cli.rs` call the finished program. They check outputs, exit codes, a closed pipe, and that the file is never half written.
4. `cargo test`, then compare with the solution, then `./35-command-line-tools/teardown.sh`.

## Exercises

**Recall**

1. What belongs on stdout, what on stderr?
2. Which exit code does clap use for a wrong call?
3. In which order do flag, environment, file and default win?

**Apply**

4. Write the field for an option `--tag` that may occur several times.
5. Write a field `level` that only allows `low` and `high`.
6. Your tool should read from a file, or from standard input when the name is `-`. Write the function.

**Troubleshoot**

7. `beans list > out.txt` gives a file that has "Loading..." in the first line. What is wrong?
8. A log file is full of `^[[31m`. Where do these come from, and what was forgotten?
9. A nightly script calls your tool. The tool fails, but the script goes on. Name two possible reasons.

**Design**

10. `beans remove` shall ask "Are you sure?" What do you have to think of if a script calls it?
11. Your tool gets a password for the server. Where from?
12. When a tool of your own, when a shell script?

<details>
<summary>Solutions</summary>

1. stdout: the result, what the next tool should read. stderr: messages, progress, warnings, errors.
2. 2.
3. Flag, environment, file, default. The one nearest to the current call wins.
4. `#[arg(long)] tag: Vec<String>`. Without the option, the list is empty.
5. An enum `Level { Low, High }` with `#[derive(Clone, Copy, ValueEnum)]`, and `#[arg(long, value_enum)] level: Level`.
6. `fn open(name: &str) -> io::Result<Box<dyn BufRead>> { if name == "-" { Ok(Box::new(stdin().lock())) } else { Ok(Box::new(BufReader::new(File::open(name)?))) } }`. The trait object hides which of the two it is.
7. The message is printed with `println!` instead of `eprintln!`.
8. Codes for colours. Nobody asked `is_terminal()` before switching them on.
9. The tool prints an error but ends with code 0. Or the script does not look at the exit code (no `set -e`, or the tool stands at the front of a pipe, where only the last code counts without `pipefail`).
10. Nobody is there to answer. If stdin is not a terminal (`stdin().is_terminal()`), do not ask, but stop with an error that names `--yes`.
11. From a file with narrow permissions, from the environment, or typed in without being shown. Never as an argument, because `ps` and the shell history show it.
12. A shell script when it mainly calls other programs one after another and has about 50 lines. A tool of your own as soon as there are data structures, real error handling, tests, or users outside of your team.

</details>

## Break-fix scenario

Time limit: 20 minutes. `./35-command-line-tools/break.sh`, then `~/rust-labs/35-command-line-tools-broken`.

**The message:** "Since the disk was full last night, the stock file is empty. And our script says that everything went well."

<details>
<summary>Solution</summary>

1. Two complaints: the file is damaged, and the failure was not reported.
2. `cargo test` shows it: `list > /dev/full` ends with code 0. And in `save`, the file is opened with `File::create`, which **empties** it at once. If writing then fails, everything is gone.
3. The first fault: a `BufWriter` is simply dropped at the end. `drop` tries to write the rest, but it cannot report an error, so it is swallowed. Repair: `out.flush()?`.
4. The second fault: write directly over the only copy. Repair: write to `stock.txt.tmp`, `sync_all()?` (asks the disk to really have it), then `fs::rename`. If anything fails before that, the old file is still there.
5. Lesson: `drop` swallows errors. Where a result matters, end the writing explicitly. And never write over the only copy.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 8 of 10. Explain any wrong answer to yourself before you continue.

```quiz
? What should a tool do with an option that it does not know?
- Ignore it
- Give a warning and go on
+ Stop with an error before anything has happened
! Ignoring is how a dry run becomes a real one.

? Which derive turns a struct into the description of a command line?
= Parser | clap::Parser
! For the verbs, there is Subcommand on an enum.

? Where does the message "3 files skipped" belong?
- stdout
+ stderr
- A log file only
! stdout is for the result that the next tool reads.

? With which exit code does clap end after a wrong call?
= 2
! 0 is success, 1 a failure of the work itself.

? The flag says A, the environment says B, the file says C. What applies?
+ A
- B
- C
! The one nearest to this call wins.

? Why does println! panic with | head -n 1?
- The buffer is full
+ The other end of the pipe is closed, and println! cannot report an error
- head sends SIGKILL
! writeln! gives a Result that you can treat.

? Which device on Linux always says "no space left"?
= /dev/full
! A quick test of whether your tool notices write errors.

? Why Command::new("wc").arg(file) instead of sh -c?
+ The file name stays one argument, whatever characters are in it
- It uses less memory
- wc cannot be called by a shell
! Otherwise, a clever file name becomes a command.

? What does is_terminal() help to decide?
- Which shell is running
+ Whether a person is looking, for example for colours and questions
- Whether the program is running as root
! If the output goes to a file, no colours belong in it.

? Why is a password not allowed as an argument?
- It is too long
- clap does not support it
+ Other users can see it in the process list
! It also stays in the history of the shell.
```

## Common mistakes

| Mistake | Effect | Better |
| --- | --- | --- |
| Messages on stdout | The next tool reads them as data | `eprintln!` |
| Exit code 0 after a failure | Scripts go on | `Result` from `main`, or `ExitCode` |
| `println!` in large loops | Slow, and panics at a closed pipe | `BufWriter` on `stdout().lock()`, `writeln!` |
| `BufWriter` without `flush` at the end | Write errors are swallowed | `out.flush()?` |
| Writing directly over the only copy | Damaged when interrupted | Temporary file, then `rename` |
| Colours always | Strange characters in files | `is_terminal()`, `NO_COLOR` |
| A question to a script | It hangs for ever | Only ask at a terminal, offer `--yes` |

## In production

- Offer `--dry-run` or, even better, make it the default for dangerous things.
- Print a stable, documented JSON format. For long lists, one JSON object per line.
- Give `--version` with the commit number, so that you know what is running where. The page about releasing shows how.
- Generate completions for the shell with the crate `clap_complete`: a hidden subcommand `completions bash` is enough.
- Show progress only on stderr, and only at a terminal (`indicatif`).
- Every call to another program and to the network needs a time limit.

## The same idea in other languages

| | Rust | Python | Go |
| --- | --- | --- | --- |
| Arguments | `clap`, a struct with derive | [`argparse`](/programming/python/22-command-line-tools/) | [`flag`, `cobra`](/programming/go/27-command-line-tools/) |
| Wrong type | Refused before `main` goes on | Refused, with `type=` | Refused, with `flag.Int` |
| Closed pipe | Error from `writeln!`, panic from `println!` | `BrokenPipeError` | The program ends by SIGPIPE when writing to stdout |
| Handing it out | One file | Python and packages needed | One file |

## Oral questions

1. What makes a tool one that can be combined with others? (See [Mental model](#mental-model).)
2. Explain what happens with `mytool | head -n 1`, step by step. ([Pipes](#pipes-the-panic-with-head))
3. How do settings from flags, environment and file fit together, and what about mistakes in the file? ([Settings from several places](#settings-from-several-places))
4. Design a command that deletes customers' data. ([Worked example](#worked-example))
5. How do you call another program safely? ([Calling other programs](#calling-other-programs))

## Cheat sheet

```rust norun
#[derive(Parser)]
#[command(version)]
struct Args {
    /// Help text
    file: PathBuf,                                  // positional
    #[arg(short, long, default_value_t = 5)] n: u32,
    #[arg(long)] force: bool,                       // flag
    #[arg(long)] tag: Vec<String>,                  // several times
    #[arg(long, env = "TOKEN_FILE")] token_file: Option<PathBuf>,
    #[arg(long, value_enum)] format: Format,        // enum with ValueEnum
    #[arg(long, value_parser = clap::value_parser!(u16).range(1..))] port: u16,
}
let args = Args::parse();

let mut out = BufWriter::new(io::stdout().lock());
writeln!(out, "...")?; out.flush()?;
stdout().is_terminal()

Command::new("git").args(["log", "-1"]).output()?   // .status.success()
env!("CARGO_BIN_EXE_name")                          // in tests/
```

## Primary sources

- [clap: derive tutorial](https://docs.rs/clap/latest/clap/_derive/_tutorial/) and [reference](https://docs.rs/clap/latest/clap/_derive/)
- [Command Line Applications in Rust](https://rust-cli.github.io/book/), a small free book
- [Command Line Interface Guidelines](https://clig.dev/), good manners for tools
- [std::process::Command](https://doc.rust-lang.org/std/process/struct.Command.html)
- [Amazon's report on the S3 disruption of 2017](https://aws.amazon.com/message/41926/)
- [NO_COLOR](https://no-color.org/)

```next
win Your tools now stop at typing mistakes, work in pipes, and tell scripts the truth. Ben has already typed `--dry-rnu` three times this week, on purpose, for the pleasure of the answer.
hook The JSON output cost a single line: `#[derive(Serialize)]`. How does that work, what can go wrong, and why did a customer called Null once break a system?
/programming/rust/36-data-formats/ | Data formats
```
