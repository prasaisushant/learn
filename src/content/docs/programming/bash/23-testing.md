---
title: Testing
description: Write tests for scripts with Bats, replace dangerous commands by fakes, test an old script before you change it, and run everything in CI.
sidebar:
  label: Testing
  order: 23
---

*Tested on Ubuntu 26.04 LTS with Bash 5.3 and Bats 1.13. Time: about 2 hours with the lab.*

```story
Omar wants to change one line in `count.sh`. Only one. "Can I?" he asks.
Lena thinks of the harbour without a header, of the word `closed`, of the last line without a line break. "I think so," she says. And then: "Wait. No. I do not know."
This is the moment in which scripts get old. Not because they are bad, but because nobody dares to touch them.
"Then we ask somebody who does not forget anything," says Omar, and types `bats test/`.
```

```guess
? You write a test, and it is green at once. What do you know now?
- The script is right
- The test is right
+ Very little. You have never seen it red
! A test with a mistake may be green for every script, also for a broken one. Break the script on purpose once, and look if the test notices it.
```

## The basics first

### What a test is

A **test** is a small program that asks another one a question and knows the answer. You have used them for weeks: each `check.sh` of the labs is one. Now you write them yourself.

**Bats** (Bash Automated Testing System) is a program for this. (`sudo apt install bats`.) A test file looks like this:

```bash title="count.sh"
#!/usr/bin/env bash
# count.sh DRINK FILE...: cups of one drink. Files may have a header line.
set -euo pipefail
(( $# >= 2 )) || { echo "usage: count.sh DRINK FILE..." >&2; exit 2; }
drink=$1
shift
awk -F';' -v d="$drink" '$1 == d { s += $2 } END { print s + 0 }' "$@"
```

(A trap of `awk`: it takes an argument such as `a=b.csv` for a variable, not for a file. With a path in front, `./a=b.csv`, it is a file again.)

```bash title="count.bats"
#!/usr/bin/env bats

@test "adds the cups of two files" {
  printf 'tea;3\ncake;9\n' > "$BATS_TEST_TMPDIR/a.csv"
  printf 'tea;4\n' > "$BATS_TEST_TMPDIR/b.csv"
  run ./count.sh tea "$BATS_TEST_TMPDIR/a.csv" "$BATS_TEST_TMPDIR/b.csv"
  [ "$status" -eq 0 ]
  [ "$output" = "7" ]
}

@test "without arguments: usage and code 2" {
  run ./count.sh
  [ "$status" -eq 2 ]
  [[ $output == usage:* ]]
}
```

```bash
bats count.bats
```

```text
1..2
ok 1 adds the cups of two files
ok 2 without arguments: usage and code 2
```

The first line, `1..2`, is the plan: "tests 1 to 2 will follow". If fewer lines come, something stopped Bats in the middle.

(In the tests, some questions stand in `[ ]` and some in `[[ ]]`. Both work. Many Bats files use the old form by custom. For patterns such as `usage:*`, you need `[[ ]]`.)

```boxes
title Every good test has three parts
row
seg Prepare | make the small data | blue
seg Act | run ... one command | orange
seg Compare | [ ... ] what must be true | green
```

1. `@test "name" { ... }`: the name is a sentence. It says what is true, not what is called.
2. `run command` runs it, and keeps the exit code in `$status` and all output in `$output`. The test does not stop, also if the command fails.
3. Each line after it is a question. If one fails, the test is red.
4. `$BATS_TEST_TMPDIR` is an own directory for this test. Bats removes it.

### Red

What does it look like if something breaks? We change the script, and use the wrong column:

```bash
sed 's/s += \$2/s += $1/' count.sh > broken-count.sh; chmod +x broken-count.sh
sed 's/count\.sh/broken-count.sh/' count.bats > red.bats
bats red.bats
```

```text
1..2
not ok 1 adds the cups of two files
# (in test file red.bats, line 8)
#   `[ "$output" = "7" ]' failed
ok 2 without arguments: usage and code 2
```

`not ok`, the name of the test, the file, the line, and the question that was answered with no. Now you know what to repair, without reading the script.

:::tip[First visit?]
`@test`, `run`, `$status`, `$output`. Write three tests for a script that you already have: one good case, one bad input, and one strange case. The fakes are for scripts that send mails or delete servers.
:::

## Why this matters

Without tests, each change is a risk, so nobody changes anything. The script gets copied and changed a little instead, `report-new2.sh`. Two years later, there are five of them.

With tests, you change something, wait three seconds, and know. Tests do not make you slower. They remove the fear, and it was the fear that was slow.

## Objectives

After this page you can:

- write tests with Bats, for good and for bad cases
- choose test cases: borders, emptiness, dirt
- replace commands such as `curl` or `rm` by fakes
- test single functions of a script
- put tests around an old script before you change it
- run ShellCheck and tests automatically with each push

## Prerequisites

- [Debugging](/programming/bash/22-debugging/), [Functions](/programming/bash/09-functions/)

## Mental model

```mermaid
flowchart LR
  F["Fault found"] --> T["Write a test<br/>that is red"]
  T --> R["Repair"]
  R --> G["The test is green"]
  G --> K["Keep it forever"]
  K --> C["Change something"]
  C --> A{"All green?"}
  A -->|"yes"| P["Publish"]
  A -->|"no"| R
```

A test is a **sentence that the computer checks**. "I thought each file has a header" becomes "files without a header are counted completely". From now on, nobody must remember it.

## In depth

### More about `run` and questions

```bash title="more.bats"
#!/usr/bin/env bats
bats_require_minimum_version 1.5.0

setup() {
  cd "$BATS_TEST_TMPDIR"
  printf 'name;cups\ntea;3\n' > a.csv
  PATH="$BATS_TEST_DIRNAME:$PATH"
}

@test "header lines do not disturb" {
  run -0 count.sh tea a.csv
  [ "$output" = "3" ]
}

@test "a missing file is an error, and it is named" {
  run -2 --separate-stderr count.sh tea none.csv
  [ -z "$output" ]
  [[ $stderr == *none.csv* ]]
}

@test "several lines of output" {
  run -0 printf 'one\ntwo\n'
  [ "${lines[1]}" = "two" ]
  [ "${#lines[@]}" -eq 2 ]
}
```

```bash
bats more.bats
```

```text
1..3
ok 1 header lines do not disturb
ok 2 a missing file is an error, and it is named
ok 3 several lines of output
```

- `setup` runs before **each** test, `teardown` after each one. Every test begins fresh. So the order does not matter, and one broken test does not break the next.
- `run -0` demands exit code 0 directly, `run -2` code 2. (This needs the line with the version.)
- `--separate-stderr` puts messages into `$stderr`. Without it, both are mixed in `$output`.
- `${lines[1]}` is the second line of the output.
- `skip "needs the printer"` as the first line of a test leaves it out. The output shows `ok 4 ... # skip needs the printer`, and the whole run stays **green**. So look at the skipped ones from time to time. A test that is always left out tests nothing.
- `$BATS_TEST_DIRNAME` is the directory of the test file. With it in `PATH`, the tests find your scripts, no matter from where you start them.
- The second test asks three things about a failure: the code, that the standard output is **empty** (so nobody takes a wrong number for a result), and that the message names the file. Where does the 2 come from? `count.sh` does not check the files itself. `awk` cannot open the file, prints a message with its name, and ends with 2. It is the last command, so this is also the code of the script.

A test fails if a command in it fails. But a `!` does not count: `! grep x file` can never make a test red if it is not the last line. Write `run ! grep x file`. (Like `run -0`, this form needs the line `bats_require_minimum_version 1.5.0` at the top.)

### `run` works in a copy

`run` starts the command in a **subshell**, a copy of the shell. For a script, this makes no difference. For a function that sets a variable, it does: the change dies with the copy.

```bash title="copy.bats"
#!/usr/bin/env bats
set_price() { price=3; }

@test "with run, the variable is lost" {
  run set_price
  [ "$status" -eq 0 ]
  [ -z "${price:-}" ]
}

@test "called directly, it stays" {
  set_price
  [ "$price" -eq 3 ]
}
```

```bash
bats copy.bats
```

```text
1..2
ok 1 with run, the variable is lost
ok 2 called directly, it stays
```

So: `run` for the output and the code, a direct call for variables and `cd`. For the same reason, `run ./count.sh tea a.csv | grep 7` is a trap. The whole `run` then stands in a pipe, so in a copy, and `$status` and `$output` stay empty in your test. Write `run`, and ask `$output` in the next line.

### Which cases?

Do not test everything. Test the places where faults live:

```cards
yes | The normal case | One, with small numbers that you can calculate in your head
list | The borders | 0, 1, 9, 10, 11 if something changes at 10. The empty file. One line only
bad | Wrong input | No arguments, a missing file, a word instead of a number. Look at the code, and that nothing was changed
question | Dirt | Spaces in names, no line break at the end, `\r`, `08`, `*`, a minus in front
clock | Twice | Running it again. For everything that changes something
star | Each fault that you ever had | It has proved that it can happen
```

One test, one thought. If a test has the word "and" in its name, make two.

### Fakes: test without doing it

How do you test a script that sends a message to a real service? You put a **fake** `curl` in front of the real one in `PATH`:

```bash title="notify.sh"
#!/usr/bin/env bash
# notify.sh TEXT: sends a text to the team
set -euo pipefail
url=${CUP_URL:-https://chat.example/hook}
curl -fsS --max-time 10 --json "$(jq -cn --arg t "$1" '{text: $t}')" "$url" > /dev/null ||
  { echo "notify.sh: not sent" >&2; exit 1; }
```

```bash title="notify.bats"
#!/usr/bin/env bats

setup() {
  mkdir "$BATS_TEST_TMPDIR/bin"
  PATH="$BATS_TEST_TMPDIR/bin:$PATH"
  export LOG="$BATS_TEST_TMPDIR/calls"
}

# fake NAME CODE: a command that writes down its arguments and ends with CODE
fake() {
  {
    echo '#!/usr/bin/env bash'
    echo 'printf "%s\n" "$@" >> "$LOG"'
    echo "exit $2"
  } > "$BATS_TEST_TMPDIR/bin/$1"
  chmod +x "$BATS_TEST_TMPDIR/bin/$1"
}

@test "sends the text as valid JSON" {
  fake curl 0
  run ./notify.sh 'He said "hi"'
  [ "$status" -eq 0 ]
  grep -qxF '{"text":"He said \"hi\""}' "$LOG"
}

@test "reports if the service does not answer" {
  fake curl 7
  run ./notify.sh hello
  [ "$status" -eq 1 ]
  [ "$output" = "notify.sh: not sent" ]
}
```

```bash
bats notify.bats
```

```text
1..2
ok 1 sends the text as valid JSON
ok 2 reports if the service does not answer
```

```scene
title Whoever stands first in PATH, answers
a gear 0,0.6 "notify.sh" "looks for curl"
b list 50,0 "test/bin" "first in PATH"
c folder 50,1.6 "/usr/bin" "later in PATH"
d file 100,0 "calls" "what was asked"
step The script calls `curl`. The shell searches the directories in `PATH`, from left to right. | a>b "curl?" blue | hi b
step In our directory, there is a file with this name. The search ends here. The real `curl` is never touched. | | hi b,c
step The fake writes down its arguments, and returns the code that the test wants. | b>d "arguments" green | hi d
```

This is the file that `fake curl 7` puts into `$BATS_TEST_TMPDIR/bin/curl`:

```text
#!/usr/bin/env bash
printf "%s\n" "$@" >> "$LOG"
exit 7
```

A script that writes a script. The first two `echo` have **single** quotes, so `"$@"` and `$LOG` arrive in the file as they are, and are filled in later, when the fake runs. The third has **double** quotes, because the 7 must be filled in now.

So you can also play the bad cases: a full disk, a service that is down, `rm` that fails. In reality, you would wait for them for years.

Dangerous commands belong in fakes **always**: `rm -rf` on real paths, `ssh`, `kubectl`, `mail`. A script that only works on paths from its arguments is easy to test without fakes. This is one more reason for arguments.

### Time and chance

A script that behaves differently on 14 March (we know one) can be tested if the date can come from outside:

```bash title="today.sh"
#!/usr/bin/env bash
today=${TODAY:-$(date +%m-%d)}
case $today in
  03-14) echo "special day" ;;
  *) echo "normal day" ;;
esac
```

```bash
./today.sh; TODAY=03-14 ./today.sh
```

```text
normal day
special day
```

Or with a fake `date` in `PATH`. This also works for scripts that you may not change, for example `friday.sh`. In the last project, you will need it.

### Test functions

If a script does its work when it is loaded, one cannot test its functions alone. The way out is a small condition at the end:

```bash title="lib-or-run.sh"
#!/usr/bin/env bash
slug() { local s=${1,,}; echo "${s//[^a-z0-9]/-}"; }

main() { for x in "$@"; do slug "$x"; done; }

if [[ ${BASH_SOURCE[0]} == "$0" ]]; then
  set -euo pipefail
  main "$@"
fi
```

```bash title="slug.bats"
#!/usr/bin/env bats
setup() { source ./lib-or-run.sh; }

@test "spaces and capitals" { [ "$(slug 'Flat White')" = "flat-white" ]; }
@test "empty text" { [ -z "$(slug '')" ]; }
```

```bash
bats slug.bats && ./lib-or-run.sh "Mint Tea"
```

```text
1..2
ok 1 spaces and capitals
ok 2 empty text
mint-tea
```

`BASH_SOURCE[0]` is the name of this file, `$0` the name of the program that was started. They are equal only if the script was started, not if it was loaded with `source`.

### An old script without tests

You must change a script that nobody understands completely. Then do not ask "what should it do?", but "what **does** it do?":

1. Collect real inputs, and put them into a directory.
2. Run the old script, and save the output: `./old.sh in1 > expected1`.
3. Write one test per input: is the output of the **new** version the same?
4. Now change it, in small steps. Each difference is either a fault or something that you want. You decide each time.

This is called a **golden master** or characterization test. It also keeps the faults of the old script, and this is right at first: perhaps somebody relies on them.

```bash title="golden.sh"
#!/usr/bin/env bash
# golden.sh OLD NEW INPUT...: compares the outputs of two versions
set -u
old=$1 new=$2 bad=0
shift 2
for f in "$@"; do
  if diff <("$old" "$f" 2>&1; echo "code $?") <("$new" "$f" 2>&1; echo "code $?"); then
    echo "same: $f"
  else
    echo "DIFFERENT: $f"
    bad=1
  fi
done
exit "$bad"
```

```bash
printf '#!/usr/bin/env bash\nsort "$1"\n' > v1.sh
printf '#!/usr/bin/env bash\nsort -u "$1"\n' > v2.sh
chmod +x v1.sh v2.sh; printf 'b\na\n' > in1; printf 'a\na\n' > in2
./golden.sh ./v1.sh ./v2.sh in1 in2; echo "code $?"
```

```text
same: in1
2d1
< a
DIFFERENT: in2
code 1
```

(`2d1` means: line 2 of the old output is **d**eleted in the new one, which now stands at line 1. `<` marks a line of the old side.)

### Automatically, with each push

A test that somebody must start is forgotten. A pipeline does not forget. For GitHub, this file is enough:

```yaml title=".github/workflows/scripts.yml" norun
name: scripts
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - run: sudo apt-get update && sudo apt-get install -y bats shellcheck
      - run: git ls-files -z '*.sh' | xargs -0 shellcheck
      - run: bats --recursive test
```

Read it like a note to a helper who has never seen your computer:

| Line | Tells the helper |
| --- | --- |
| `name` | What to call this work on the web page |
| `on` | **When:** at each `git push`, and for each pull request |
| `jobs`, `test` | **What:** a list of jobs. We have one, and we call it `test` |
| `runs-on` | **Where:** a fresh Ubuntu machine, which is thrown away afterwards |
| `steps` | The steps, one after the other. The first one that fails ends the job, and it is red |
| `uses: actions/checkout@v7` | A finished step from GitHub: fetch the files of this repository. The new machine is empty |
| `run` | A command, as you would type it |

(We have not run this file for this page. The commands in it are those from this page and the last one.) `git ls-files -z` prints all files that Git knows, separated by zero bytes.

By hand, a small `Makefile` or a script `./test.sh` with the same two lines is good. One command for everything, so that nobody has to think.

## Worked example

**Problem:** the fault with the header comes back in a new form. A branch sends `Tea;3`, with a capital letter, and it is not counted.

1. **First the test, and it must be red:**

   ```bash title="case.bats"
   #!/usr/bin/env bats
   setup() { cp count.sh "$BATS_TEST_TMPDIR/"; cd "$BATS_TEST_TMPDIR"; }

   @test "upper and lower case count as the same drink" {
     printf 'Tea;3\ntea;4\nTEA;1\n' > a.csv
     run ./count.sh tea a.csv
     [ "$output" = "8" ]
   }
   ```

   ```bash
   bats case.bats | head -n 3
   ```

   ```text
   1..1
   not ok 1 upper and lower case count as the same drink
   # (in test file case.bats, line 7)
   ```

2. **Repair:**

   ```bash
   sed -i 's/\$1 == d /tolower($1) == tolower(d) /' count.sh
   bats case.bats count.bats more.bats
   ```

   ```text
   1..6
   ok 1 upper and lower case count as the same drink
   ok 2 adds the cups of two files
   ok 3 without arguments: usage and code 2
   ok 4 header lines do not disturb
   ok 5 a missing file is an error, and it is named
   ok 6 several lines of output
   ```

3. **All** tests ran, not only the new one. The two old files say that nothing else broke.
4. The test stays. In a year, somebody will ask why this `tolower` is there. They remove it, and get the answer in three seconds.

## Demo lab

Files are in
[`labs/programming/bash/23-testing`](https://github.com/prasaisushant/learn/tree/main/labs/programming/bash/23-testing), on your computer `/labs/23-testing` ([the short name](/programming/bash/01-first-script/#demo-lab) from the first lesson).

This time, the script is ready, and **you write the tests**. `price.sh CUPS [--member]` prints the price of several cups. Read the comment at its top: it is the contract.

1. Write `~/bash/price.bats`. In your tests, call the script as `"$PRICE"`. For your own tries: `PRICE=/path/to/price.sh bats price.bats`.
2. Your tests must be green for the right script.
3. In the directory `faults` are eight versions of the script, each with one fault. For each one, at least one of your tests must be red. Try it first without looking into them: write the tests from the contract.
4. Check it: `bash /labs/23-testing/check.sh ~/bash/price.bats`. Expected: `9 of 9 correct`.

This way to check tests has a name: **mutation testing**. It answers the question "who tests the tests?".

<details>
<summary>Solution</summary>

```bash title="price.bats"
#!/usr/bin/env bats
bats_require_minimum_version 1.5.0

@test "one cup costs 320" {
  run -0 "$PRICE" 1
  [ "$output" = "320" ]
}

@test "9 cups: no discount yet" {
  run -0 "$PRICE" 9
  [ "$output" = "2880" ]
}

@test "10 cups: 10 percent off" {
  run -0 "$PRICE" 10
  [ "$output" = "2880" ]
}

@test "members pay 300 for a cup" {
  run -0 "$PRICE" 2 --member
  [ "$output" = "600" ]
}

@test "a zero in front is no octal number" {
  run -0 "$PRICE" 08
  [ "$output" = "2560" ]
}

@test "wrong number of cups: code 2, message only on the error channel" {
  for x in "" 0 -1 abc 1.5 10000; do
    run -2 --separate-stderr "$PRICE" "$x"
    [ -z "$output" ]
    [ -n "$stderr" ]
  done
}

@test "unknown option: code 2" {
  run -2 "$PRICE" 1 --membr
}
```

Look at the second and the third test: 9 cups and 10 cups cost the same. It is right, but is it wanted? A test makes such questions visible. Ask Mira.

</details>

## Exercises

**Recall**

1. What do `run`, `$status` and `$output` do in Bats?
2. Why should you see each test red once?
3. What is a fake, and how does the script find it?

**Apply**

4. Write a test which proves that a script does not change a file: compare the content before and after.
5. Write a fake `sleep` that does nothing, so that a test for `retry` does not wait.
6. Write a test for "runs twice, and changes nothing the second time" for `ensure.sh` from the page about safe changes.

**Troubleshoot**

7. A test is green, although the script does not exist. The test has only the line `run ./scrip.sh`. Why?
8. All tests are green alone, but some are red if they run together. What do you look for?
9. Locally green, red in CI. Name three usual reasons.

**Design**

10. You have two hours for tests in a script with 300 lines. Where do you begin?
11. A test needs 40 seconds, because it waits for a real service. What do you do?
12. What would you **not** test?

<details>
<summary>Solutions</summary>

1. `run` runs a command and keeps its result. `$status` is the exit code, `$output` the output.
2. Only then do you know that it can notice a fault at all.
3. A small program with the same name that only pretends. Its directory stands first in `PATH`.
4. `before=$(sha256sum file)`, then `run ...`, then `[ "$before" = "$(sha256sum file)" ]`.
5. `printf '#!/bin/sh\n' > "$BATS_TEST_TMPDIR/bin/sleep"`, then `chmod +x`. Or a function `sleep() { :; }`, if the function under test was loaded with `source`.
6. `run ./ensure.sh 80; run ./ensure.sh 80; [[ $output == unchanged* ]]`
7. `run` keeps the error (127) in `$status`, and nobody asks. Always compare the status, or use `run -0`.
8. For something that they share: a file with a fixed name, a variable, the order. Each test needs its own directory.
9. Another version of Bash or of a tool, a program that is missing, another language or time zone, files that are not in Git, a script without the right to run. (`git status` is silent about files that `.gitignore` hides. `git check-ignore -v FILE` shows the line that hides one, and `git add -f FILE` adds it anyway.)
10. With the parts that do damage (delete, overwrite, pay), then the usual way through the script, then the faults of the last months.
11. A fake for this test. One single test with the real service may stay, in a separate group that runs once a day.
12. The tools of others (`sort` works), the exact words of messages if nobody reads them with a program, and scripts that you throw away tomorrow.

</details>

## Break-fix scenario

Time limit: 15 minutes. Copy `broken.sh` into `~/bash`, next to `broken-count.sh` from this page. These three tests are green, although they test the broken version.

```bash title="broken.sh"
#!/usr/bin/env bats
# Call it with: bats broken.sh

@test "counts" {
  echo 'tea;3' > /tmp/a.csv
  run ./broken-count.sh tea /tmp/a.csv
  [ "$output" = "3" ] || echo "wrong: $output"
}

@test "wrong usage" {
  run ./broken-count.sh
  [ $status ]
}

@test "does not print an error" {
  ! ./broken-count.sh tea /tmp/a.csv | grep -q error
  true
}
```

**What Lena reports:** "Three green tests, and the script prints 0 for everything."

<details>
<summary>Solution</summary>

1. `|| echo` makes the line successful in every case. The question alone is enough, because Bats shows the line. To see more in a red test, print **before** the question: the output appears only if the test fails.
2. `[ $status ]` asks whether the text is not empty. It is always true, also for 0. `[ "$status" -eq 2 ]`.
3. `!` in the middle never makes a test red, and `true` hides the rest. `run ! ...`.
4. A fixed file in `/tmp`: two people, or two tests at the same time, disturb each other.

```bash title="fixed.bats"
#!/usr/bin/env bats
bats_require_minimum_version 1.5.0
setup() { echo 'tea;3' > "$BATS_TEST_TMPDIR/a.csv"; }

@test "counts" {
  run -0 --separate-stderr "$TOOL" tea "$BATS_TEST_TMPDIR/a.csv"
  echo "output: $output"
  [ "$output" = "3" ]
  [ -z "$stderr" ]
}

@test "wrong usage" {
  run -2 "$TOOL"
}
```

```bash
TOOL=./broken-count.sh bats fixed.bats | grep ok
TOOL=./count.sh bats fixed.bats | grep ok
```

```text
not ok 1 counts
ok 2 wrong usage
ok 1 counts
ok 2 wrong usage
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does `run cmd` do in Bats?
- It runs `cmd` in the background
+ It runs `cmd` and keeps exit code and output
- It checks that `cmd` exists
! The test goes on, also if the command fails.

? Type the variable with the exit code after `run`.
= $status
= status
! And `$output` has the text.

? A test was never red. What is it worth?
- As much as every other
+ You do not know, because it may never notice a fault
- Nothing, delete it
! Break the script on purpose once.

? How does a fake `curl` get called instead of the real one?
- By an alias
- By the name `fake-curl`
+ Its directory stands first in `PATH`
! The search ends at the first hit.

? When does `setup` run?
+ Before each test
- Once per file
- Only if a test fails
! So every test begins fresh.

? A discount begins at 10 cups. Which numbers do you test at least?
- 5 and 50
+ 9 and 10
- Only 10
! Faults live at the border: `>` instead of `>=`.

? You found a fault. What do you write first?
- The repair
- A comment
+ A test that is red because of it
! Then you see it become green, and it stays as a guard.

? An old script without tests must be changed. What is your first step?
- Write it new
+ Record what it does with real inputs
- Remove unused lines
! Then each difference becomes visible.

? What is true for `[ "$output" = "3" ] || echo wrong`?
+ The test can never be red at this line
- It is the best form
- It prints the output twice
! `echo` succeeds, so the whole line succeeds.

? Why does each test get its own directory?
- It is faster
+ So that tests cannot disturb each other
- Bats demands it
! Also if they run at the same time.
```

## Common mistakes

- **Testing the words instead of the behaviour.** Compare numbers, codes and files. Each changed word would break the test otherwise.
- **A test that is as complicated as the script.** Then you need a test for the test. Fixed inputs, fixed answers.
- **Only good cases.** Your users will find the others.
- **Red tests that "are always red".** Repair or remove them on the same day. One permanent red one makes all others invisible.

## In production

- **Pull requests** are merged only if the pipeline is green. You set this up in the rules of the repository.
- **Different versions:** the same tests in several containers show if the script also runs with an older Bash. (`docker run --rm -v "$PWD:/w" -w /w bash:4.4 ...`)
- **Installation scripts** are tested in a fresh container each time. What is left from yesterday hides faults.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Python: testing](/programming/python/18-testing/) | `pytest`, fakes as arguments, and it shows both values when a test is red |
| [Go: testing](/programming/go/16-testing/) | Tests are part of the language, with tables of cases |
| [Rust: testing](/programming/rust/24-testing/) | Tests stand in the same file as the code |

## Oral questions

1. *How do you test a Bash script?* Strong answer: Bats, prepare, act, compare, own directory, codes and channels. ([What a test is](#what-a-test-is))
2. *How do you test a script that deletes servers?* Strong answer: a fake in `PATH`, which writes down the calls; bad cases. ([Fakes](#fakes-test-without-doing-it))
3. *Which cases do you choose?* Strong answer: normal, borders, wrong input, dirt, twice, old faults. ([Which cases?](#which-cases))
4. *You inherit a script with 1,000 lines. How do you change it safely?* Strong answer: golden master, small steps, decide each difference. ([An old script](#an-old-script-without-tests))
5. *How do you know that your tests are good?* Strong answer: seen red, faults on purpose, mutation testing. ([Demo lab](#demo-lab))

## Cheat sheet

| Task | How |
| --- | --- |
| Run | `bats file.bats`, `bats -r test/` |
| Only some | `bats -f "discount" test/` (part of the name) |
| Exit code | `run -2 cmd` |
| Output | `[ "$output" = "7" ]`, `[[ $output == *tea* ]]` |
| Error channel | `run --separate-stderr cmd`, `$stderr` |
| One line | `"${lines[0]}"` |
| Own directory | `$BATS_TEST_TMPDIR` |
| Must fail | `run ! cmd` |
| Fake | A script in `$BATS_TEST_TMPDIR/bin`, first in `PATH` |
| Only if started | `if [[ ${BASH_SOURCE[0]} == "$0" ]]; then main "$@"; fi` |
| Four at the same time | `bats -j 4 test/` (needs GNU `parallel`) |

## Primary sources

- [Bats: documentation](https://bats-core.readthedocs.io/)
- `man 7 bats`

```next
The computer remembers now. Omar changes his line, waits three seconds, green.
"One more thing," he says and points to three scripts. In each of them stands the same function `die`, and in each one a little different. "Which one is the right one?"
/programming/bash/24-structure-and-style/ | Structure and style
```
