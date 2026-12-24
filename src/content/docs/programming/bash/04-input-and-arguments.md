---
title: Arguments and input
description: Take values from the command line, check them, ask the user, read a password, and tell people how your script is used.
sidebar:
  label: Arguments and input
  order: 4
---

*Tested on Ubuntu 26.04 LTS with Bash 5.3. Time: about 75 minutes with the lab.*

```story
"`branch=airport ./sign.sh`," Lena reads from her note. "Nobody at the counter will type this."
She is right. `ls /tmp`, `cp a b`, `mkdir reports`: real commands are called with their name, and then what they should work on.
Today your scripts learn manners. They listen to what is said to them, they ask if something is missing, and they explain themselves politely when somebody uses them in the wrong way.
```

```guess
? A script gets 12 arguments. What does `echo "$12"` print?
- The twelfth argument
+ The first argument, followed by a 2
- An error
! Bash reads `$1` and then the character `2`. For numbers with two digits, you need brackets: `${12}`.
```

## The basics first

### Words after the name

Everything after the name of a script is an **argument**. The script finds the arguments under numbers:

```bash title="sign2.sh"
#!/usr/bin/env bash
branch=$1
closes=$2
echo "Blue Cup $branch, open until $closes"
```

```bash
./sign2.sh airport 22:00
./sign2.sh "old town" 17:00
```

```text
Blue Cup airport, open until 22:00
Blue Cup old town, open until 17:00
```

```boxes
title What the script sees
row You type
seg ./sign2.sh | the script | gray
seg airport | first word | blue
seg 22:00 | second word | green
row It sees
seg $0 | its own name | gray
seg $1 | airport | blue
seg $2 | 22:00 | green
```

And `$#` is the number of arguments, here 2. The name `$0` is not counted.

### What if one is missing?

```bash
./sign2.sh airport
```

```text
Blue Cup airport, open until
```

The script did not notice. It printed half a sentence. A good script looks at `$#` first, and explains itself:

```bash title="sign3.sh"
#!/usr/bin/env bash
if [[ $# -ne 2 ]]; then
  echo "Usage: sign3.sh BRANCH CLOSING_TIME" >&2
  exit 2
fi
echo "Blue Cup $1, open until $2"
```

```bash
./sign3.sh airport
echo "exit code: $?"
```

```text
Usage: sign3.sh BRANCH CLOSING_TIME
exit code: 2
```

1. `if [[ $# -ne 2 ]]; then ... fi` means: if the number of arguments is **n**ot **e**qual to 2, do the lines up to `fi`. The next page is about `if`.
2. `>&2` sends the message to the channel for errors. The page about streams explains why.
3. `exit 2` ends the script with the **exit code** 2. Zero means "good", everything else "not good". By custom, 2 means "you called me in a wrong way".

### Ask the user

```bash title="ask.sh"
#!/usr/bin/env bash
read -r -p "Your name: " name
echo "Welcome, $name"
```

You type `Lena` and press Enter:

```text title="Example run"
Your name: Lena
Welcome, Lena
```

`read` waits for a line and puts it into the variable `name`. `-p` prints a question first. `-r` leaves backslashes alone. Always write `-r`. Without it, `C:\new` arrives as `C:new`.

:::tip[First visit?]
Learn `$1`, `$#`, `"$@"`, the usage message, and `read -r`. `shift`, passwords and timeouts are easy to look up later.
:::

## Why this matters

A script `delete-user.sh` took a name as its first argument. Somebody called it with a list of names in quotes, somebody else with no name at all, and a third person with `--help`, because every command has a help. The script then tried to delete a user with the name `--help`. This time it was funny.

The first ten lines of a script decide whether it is a tool or a trap. Check the number of arguments, check what they are, and explain yourself.

## Objectives

After this page you can:

- use `$0`, `$1`, `${10}`, `$#`, `"$@"` and `"$*"`, and explain the differences
- check arguments and stop with a usage message and exit code 2
- work through any number of arguments with a loop or with `shift`
- ask a question, with a default answer, a limit of time, or hidden input
- write a script that works both with a person and in a pipeline

## Prerequisites

- [Quoting](/programming/bash/03-quoting/), because all of it is needed here

## Mental model

```mermaid
flowchart TB
  A["Arguments"] --> C{"Right number? Sensible values?"}
  C -->|No| U["Usage message to the error channel, exit 2"]
  C -->|Yes| W["Do the work"]
  Q["read: a line from the keyboard, a file or a pipe"] --> W
  W --> E["exit 0"]
```

Arguments are the **order** that you give at the counter. `read` is a **conversation** during the work. Scripts that run at night have nobody to talk to. So take everything important as an argument, and ask only as an extra.

## In depth

### All arguments at once: `"$@"`

```bash title="all.sh"
#!/usr/bin/env bash
echo "name:   $0"
echo "number: $#"
echo "all:    $*"
echo "tenth:  ${10:-none}"
for item in "$@"; do
  echo "  - $item"
done
```

```bash
./all.sh espresso "flat white" tea
```

```text
name:   ./all.sh
number: 3
all:    espresso flat white tea
tenth:  none
  - espresso
  - flat white
  - tea
```

The `for` loop goes through the arguments, one after the other. (Loops have their own page.)

There are two ways to say "all", and only one is right for work:

| You write | You get | Use it |
| --- | --- | --- |
| `"$@"` | Each argument as its own word, unchanged | Always, to work with them or to hand them on |
| `"$*"` | One single text, with spaces between (more exactly: with the first character of `IFS`, and this is normally a space) | Only for messages |
| `$@` or `$*` without quotes | Everything cut again at the spaces | Never |

One trap: do not write `"$@"` into the middle of a message. `"Orders: $@ - thank you"` is **not** one text. The words before it stick to the first argument, the words after it to the last one, and it is still several arguments. For one message, take `"Orders: $* - thank you"`.

A very common use is a **wrapper**, a script that does something small and then hands everything on to the real command:

```bash title="loud.sh"
#!/usr/bin/env bash
echo "+ $*" >&2
"$@"
```

```bash
./loud.sh mkdir -p "old town/menus"
ls -d "old town/menus"
```

```text
+ mkdir -p old town/menus
old town/menus
```

The line `"$@"` alone means: run the arguments as a command. `ls -d` shows the directory itself, and not its content.

### Move along: `shift`

`shift` throws the first argument away. The second becomes the first, the third becomes the second:

```boxes
title After shift, everybody moves one place to the left
row Before
seg $1 harbour | first | orange
seg $2 milk | second | blue
seg $3 oat milk | third | green
row After
seg $1 milk | was $2 | blue
seg $2 oat milk | was $3 | green
seg - | $# is one smaller | gray
```

```bash title="shift.sh"
#!/usr/bin/env bash
branch=$1
shift
echo "$branch orders $# things: $*"
```

```bash
./shift.sh harbour milk "oat milk" sugar
```

```text
harbour orders 3 things: milk oat milk sugar
```

This is the usual pattern for "one fixed thing first, then any number of others". `shift 2` removes two at once. If there are not enough, `shift` removes nothing and returns an error.

### Check what you got

The number of arguments is only the first check. Typical first lines of a good script:

```bash title="order.sh"
#!/usr/bin/env bash
set -u

usage() {
  echo "Usage: order.sh BRANCH CUPS"
  echo "Orders paper cups for a branch. CUPS is a whole number."
}

if [[ ${1:-} == "--help" || ${1:-} == "-h" ]]; then     # || inside [[ ]] means "or"
  usage
  exit 0
fi
if [[ $# -ne 2 ]]; then
  usage >&2
  exit 2
fi
if [[ $2 == *[!0-9]* || -z $2 ]]; then
  echo "order.sh: not a whole number: $2" >&2
  exit 2
fi

echo "Ordering $2 cups for $1"
```

```bash
./order.sh --help
./order.sh harbour many
echo "exit code: $?"
./order.sh harbour 500
```

```text
Usage: order.sh BRANCH CUPS
Orders paper cups for a branch. CUPS is a whole number.
order.sh: not a whole number: many
exit code: 2
Ordering 500 cups for harbour
```

- `usage() { ... }` is a function: a name for some lines, so that you can use them twice. It has its own page.
- With `--help`, the text is the **result** that was asked for. So it goes to the normal output, and the exit code is 0. After a mistake, it goes to the error channel, with code 2.
- `${1:-}` is needed because of `set -u`. Without arguments, `$1` is not set.
- `*[!0-9]*` is a pattern: "anything that contains a character which is **not** a digit". `-z` is true for an empty text.
- The error message names the script and shows the bad value. `invalid input` alone helps nobody.

### Default for a missing argument

You know this form already. It is line 6 of `friday.sh`:

```bash title="report-dir.sh"
#!/usr/bin/env bash
src=${1:-/srv/cup/sales}
echo "Reading from $src"
```

```bash
./report-dir.sh
./report-dir.sh /tmp/test
```

```text
Reading from /srv/cup/sales
Reading from /tmp/test
```

Without an argument, Tom's script uses the real directory. With one, you can run it on test data. This is a small and very good idea of his. You will use it to look at his script without any danger.

### `read` in detail

```bash title="reads.sh"
#!/usr/bin/env bash
printf 'Lena;harbour;early shift\n' > shift.txt

read -r line < shift.txt
echo "whole line: $line"

IFS=';' read -r name branch rest < shift.txt
echo "$name works in $branch ($rest)"

read -r first second < <(echo "one two three four")
echo "first=$first second=$second"
```

```bash
./reads.sh
```

```text
whole line: Lena;harbour;early shift
Lena works in harbour (early shift)
first=one second=two three four
```

```boxes
title Who gets which word?
row The line, cut at ;
seg Lena | name | blue | 2
seg harbour | branch | green | 2
seg early shift | rest | orange | 3
row The line, cut at spaces
seg one | first | blue | 2
seg two three four | second gets all that is left | green | 5
```

1. `< shift.txt` gives the file to `read` instead of the keyboard.
2. With several names, `read` cuts the line at the characters of `IFS` and fills one name after the other. The **last** name gets all that is left. So `second` is `two three four`. If there are fewer words than names, the last names become empty.
3. `IFS=';'` in front is valid only for this one `read`.
4. `< <(command)` gives the output of a command to `read`. Mind the space between the two signs.

If you give `read` no name at all, the whole line lands in the variable `REPLY`. You will see this name in many scripts.

`read` has a **result**, too. At the end of the input, there is no line, and the exit code is not 0. This is what ends the loops with which you will read whole files.

### Questions for people

| You write | What it does |
| --- | --- |
| `read -r -p "Name: " x` | Prints the question first |
| `read -r -s -p "Password: " x` | Shows nothing while typing (silent). Print a line break with `echo` afterwards |
| `read -r -t 10 x` | Waits at most 10 seconds, then fails |
| `read -r -n 1 x` | Takes one single key, without Enter |
| `read -r -e -i "harbour" x` | `-i` puts a text there already, `-e` allows editing it with the arrow keys (`-i` needs `-e`) |

A question with a default answer, as many programs have it:

```bash title="confirm.sh"
#!/usr/bin/env bash
read -r -p "Close the harbour branch? [y/N] " answer
case $answer in
  y|Y|yes) echo "Closing." ;;
  *)       echo "Nothing was changed." ;;
esac
```

```bash
echo "y" | ./confirm.sh
echo "" | ./confirm.sh
```

```text
Closing.
Nothing was changed.
```

The capital `N` in the question tells people that Enter alone means "no". The harmless answer must be the default one. `case` compares a value with several patterns, and is a topic of the next page.

(The question itself does not appear in this output. `read -p` prints it only if a person sits at the keyboard. Here, a pipe typed the answer.)

### Is there a person at all?

A script that asks a question at three in the morning gets no answer. Started by the clock (`cron`), `read` finds the end of the input at once, and the variable stays empty. In a terminal that somebody left open, it waits forever. `[[ -t 0 ]]` is true if the input is a real terminal (0 is the number of the normal input, more on the page about streams):

```bash title="polite.sh"
#!/usr/bin/env bash
branch=${1:-}
if [[ -z $branch && -t 0 ]]; then
  read -r -p "Which branch? " branch
fi
if [[ -z $branch ]]; then
  echo "Usage: polite.sh BRANCH" >&2
  exit 2
fi
echo "Working on $branch"
```

```bash
./polite.sh market
./polite.sh < /dev/null
echo "exit code: $?"
```

```text
Working on market
Usage: polite.sh BRANCH
exit code: 2
```

With an argument, it never asks. Without one, it asks a person, but tells a machine clearly what is missing. (`/dev/null` is an empty input.)

### Passwords do not belong into arguments

```bash norun
./backup.sh --password secret123
```

Everybody on the machine can read the arguments of all programs with `ps -ef`, and the line is also saved in the history of your shell. Better ways are: ask with `read -s`, read from a file that only the owner may read, or take a variable from the environment. The page about security compares them.

## Worked example

**Problem:** `tip.sh` divides the tip of a day between the people of the shift. `./tip.sh 4500 Lena Mira Omar` gets the amount in cents, then any number of names.

1. **The call decides the structure.** One fixed value, then a list. This is `shift` and `"$@"`.
2. **What can go wrong?** No amount, no names, an amount such as `45,00`. So at least 2 arguments, and the first one only digits.
3. **Write the checks first**, then the work:

   ```bash title="tip.sh"
   #!/usr/bin/env bash
   set -u

   if [[ $# -lt 2 ]]; then
     echo "Usage: tip.sh CENTS NAME..." >&2
     exit 2
   fi
   cents=$1
   shift
   if [[ -z $cents || $cents == *[!0-9]* ]]; then
     echo "tip.sh: not a whole number of cents: $cents" >&2
     exit 2
   fi

   each=$(( 10#$cents / $# ))
   for name in "$@"; do
     echo "$name gets $each"
   done
   echo "left over: $(( 10#$cents % $# ))"
   ```

   `-lt` means "less than". `$(( ))` calculates: `/` divides, and `%` gives the rest. `10#` says "an ordinary decimal number", so that an amount such as `0450` is not misunderstood. The page about numbers explains it.

4. **Test:** the good case, a name with a space, and each mistake.

   ```bash
   ./tip.sh 4500 Lena "Anna Maria" Omar Mira
   ./tip.sh 45,00 Lena
   ./tip.sh 1000 Lena Mira Omar
   ./tip.sh 4500
   ```

   ```text
   Lena gets 1125
   Anna Maria gets 1125
   Omar gets 1125
   Mira gets 1125
   left over: 0
   tip.sh: not a whole number of cents: 45,00
   Lena gets 333
   Mira gets 333
   Omar gets 333
   left over: 1
   Usage: tip.sh CENTS NAME...
   ```

After `shift`, `$#` is the number of people. This is why the division is so short.

## Demo lab

Files are in
[`labs/programming/bash/04-input`](https://github.com/prasaisushant/learn/tree/main/labs/programming/bash/04-input), on your computer `/labs/04-input` ([the short name](/programming/bash/01-first-script/#demo-lab) from the first lesson).

Write `~/bash/order.sh`: `order.sh BRANCH THING...`. (You may overwrite the example.)

1. With `-h` or `--help` as the first argument, print `Usage: order.sh BRANCH THING...` and end with code 0.
2. With fewer than two arguments, print the same line to the error channel and end with code 2.
3. Otherwise, print `Order for BRANCH` and then each thing on its own line with `- ` in front.
4. At the end, print `N things`, with the right number.

   ```text title="Example run"
   Order for old town
   - oat milk
   - sugar
   2 things
   ```

5. Check it: `bash /labs/04-input/check.sh ~/bash/order.sh`. Expected: `7 of 7 correct`.

<details>
<summary>Solution</summary>

```bash title="order.sh"
#!/usr/bin/env bash
set -u

usage() {
  echo "Usage: order.sh BRANCH THING..."
}

if [[ ${1:-} == "-h" || ${1:-} == "--help" ]]; then
  usage
  exit 0
fi
if [[ $# -lt 2 ]]; then
  usage >&2
  exit 2
fi

echo "Order for $1"
shift
for thing in "$@"; do
  echo "- $thing"
done
echo "$# things"
```

</details>

## Exercises

**Recall**

1. What do `$0`, `$#` and `${11}` mean?
2. What is the difference between `"$@"` and `"$*"`?
3. Which exit code do you use for a wrong call, and where does the message go?

**Apply**

4. Write `last.sh`, which prints its last argument. (Hint: `"${@: -1}"` gives the last one. Mind the space. Check `$#` first, because without arguments it gives the name of the script. Or use a loop.)
5. Write a wrapper `timed.sh` that prints the time, runs any command that it gets, and prints the time again. (`date +%T` prints the time.)
6. Read the line `Omar 17 airport` into three variables, and print them in another order.

**Troubleshoot**

7. `for f in $@` works in the test, but not for the file `price list.txt`. Why?
8. A script hangs when it is started by cron. By hand it works. What is your first idea?
9. `read name` turns the input `a\tb` into `atb`. Why, and what is missing?

**Design**

10. A script deletes old backups. Which things do you take as arguments, which as a question, and what is the default answer?
11. Your script needs a password at night, without a person. Name two ways, and one that you forbid.
12. `deploy.sh prod 1.4 yes no 3`. What is wrong with this interface?

<details>
<summary>Solutions</summary>

1. The name with which the script was called, the number of arguments, and the eleventh argument.
2. `"$@"` gives one word for each argument, `"$*"` gives one single text.
3. Code 2, by custom, and the error channel: `>&2`.
4. ```bash title="last.sh"
   #!/usr/bin/env bash
   for x in "$@"; do last=$x; done
   echo "${last:-nothing}"
   ```

   With an array form it is `echo "${@: -1}"`.

5. ```bash title="timed.sh"
   #!/usr/bin/env bash
   date +%T
   "$@"
   date +%T
   ```

6. `read -r name age branch < <(echo "Omar 17 airport")` and then `echo "$branch: $name, $age"`.
7. `$@` without quotes is cut at the spaces. `"$@"`.
8. Not a simple `read`: under `cron`, it finds the end of the input at once. Look for a loop that repeats a question until the answer is right (it now runs forever), or for a program that waits for the network. Test it with `./script.sh < /dev/null`, which gives it an empty input.
9. `read` without `-r` treats the backslash as a special character and removes it.
10. The directory and the age as arguments. A question only if a person is there (`[[ -t 0 ]]`), with "no" as the default. For the night, an explicit option such as `--yes`.
11. A file that only the owner can read (`chmod 600`), or a variable from a secret store. Forbidden: as an argument, because `ps` shows it.
12. Nobody knows what `yes`, `no` and `3` mean, and a wrong order is not noticed. Use options with names, `--dry-run` or `--copies 3`. They have their own page.

</details>

## Break-fix scenario

Time limit: 15 minutes. `broken.sh` copies files into a directory: `broken.sh TARGET FILE...`.

```bash title="broken.sh"
#!/usr/bin/env bash
target=$1
if [[ $# -lt 1 ]]; then
  echo "Usage: broken.sh TARGET FILE..."
  exit 0
fi
mkdir -p "$target"
for f in "$*"; do
  cp "$f" "$target"
done
echo "Copied $# files to $target"
```

**What Lena reports:** "Even with one file, nothing is copied, and it still says that it copied 2. With two files, it copies nothing, and says that a file with a very long name does not exist. And our nightly job is always green, even if I forget the arguments."

<details>
<summary>Solution</summary>

1. `$#` counts the target, too. Do a `shift` after `target=$1`.
2. `"$*"` is one single text, so the loop runs once, with all names together, even that of the target. Use `"$@"`.
3. After the wrong call it ends with 0. So the job thinks that everything is fine. `exit 2`, and the message to `>&2`.
4. At least **two** arguments are needed, and the check must come before `$1` is used.

```bash title="fixed.sh"
#!/usr/bin/env bash
set -u
if [[ $# -lt 2 ]]; then
  echo "Usage: fixed.sh TARGET FILE..." >&2
  exit 2
fi
target=$1
shift
mkdir -p -- "$target"
for f in "$@"; do
  cp -- "$f" "$target"
done
echo "Copied $# files to $target"
```

```bash
echo a > "price list.txt"
echo b > menu.txt
./fixed.sh backup "price list.txt" menu.txt
ls -1 backup
```

```text
Copied 2 files to backup
menu.txt
price list.txt
```

It still says "Copied" if a `cp` fails. The page about errors repairs this, too.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Type what holds the number of arguments.
= $#
! The name of the script is not counted.

? How do you write the tenth argument?
- `$10`
+ `${10}`
- `$(10)`
! `$10` is the first argument, followed by a 0.

? You hand all arguments on to another command. What do you write?
- `$*`
- `"$*"`
+ `"$@"`
! Only this form keeps each argument as it is.

? What does `shift` do?
+ It removes the first argument and moves the others down
- It adds an argument
- It removes the last argument
! `$2` becomes `$1`, and `$#` is one smaller.

? Which exit code is usual for a wrong call?
- 0
- 1
+ 2
! 1 is a general failure, 2 a wrong use.

? `read -r a b` gets the line `one two three`. What is in `b`?
- `two`
+ `two three`
- `three`
! The last name gets the whole rest.

? Type the option of `read` that hides what is typed.
= -s
! s for silent. For passwords.

? Where should the text of `--help` go?
+ To the normal output, with exit code 0
- To the error channel, with exit code 2
- Into a log file
! The user asked for it, so it is the result.

? What does `[[ -t 0 ]]` test?
- Whether the script has arguments
- Whether the time is over
+ Whether the input is a terminal
! So you know whether a person can answer.

? Why is a password as an argument bad?
- It may contain spaces
+ Other users can see it with `ps`
- Bash cuts it after 8 characters
! And it stays in the history of the shell.
```

## Common mistakes

- **Using `$1` before checking `$#`.** With `set -u`, the user then sees `unbound variable` instead of your help.
- **`$@` without quotes.** The most frequent quoting fault of all.
- **A question in a script for the night.**
- **Fifteen arguments in a fixed order.** From three on, people mix them up.

## In production

- **Start scripts of containers** often end with `exec "$@"`. The container gets a command as its arguments, the script prepares something, and then turns into this command. You will build one.
- **`xargs` and `find -exec`** hand over many names as arguments at once. A script that can only work with `$1` ignores the rest silently.
- **The length is limited.** All arguments and the environment together may have about 2 MB on usual systems. Beyond it you see `Argument list too long`.

## The same idea in other languages

<details>
<summary>Compare with Python, Go and Rust (skip this on the first visit)</summary>

| Language | What is different |
| --- | --- |
| [Python: command-line tools](/programming/python/22-command-line-tools/) | `argparse` writes the usage text for you and checks numbers |
| [Rust: input and programs](/programming/rust/06-input-and-programs/) | `std::env::args()` gives the arguments one after the other |
| [Go: project port checker](/programming/go/26-project-port-checker/) | The package `flag` reads options such as `-timeout 3s` |

</details>

## Oral questions

1. *`"$@"` or `"$*"`?* Strong answer: separate words against one text, with an example with a space, and wrappers. ([All arguments at once](#all-arguments-at-once-))
2. *What are the first ten lines of a good script?* Strong answer: shebang, strict settings, help, number and form of the arguments, code 2, error channel. ([Check what you got](#check-what-you-got))
3. *How do you write a script for people and for machines?* Strong answer: everything as an argument, ask only with `-t 0`, harmless default. ([Is there a person at all?](#is-there-a-person-at-all))
4. *How do you hand over a secret?* Strong answer: not as an argument, `read -s`, a file with tight rights, environment, and who can see each. ([Passwords do not belong into arguments](#passwords-do-not-belong-into-arguments))
5. *What does `read -r a b c` do with a line of five words?* Strong answer: the last one gets the rest, `IFS`, the exit code at the end of the input. ([`read` in detail](#read-in-detail))

## Cheat sheet

| Task | How |
| --- | --- |
| First, tenth argument | `$1`, `${10}` |
| Number | `$#` |
| All, each as a word | `"$@"` |
| Remove the first | `shift` |
| Default | `x=${1:-default}` |
| Wrong call | `echo "Usage: ..." >&2; exit 2` |
| Ask | `read -r -p "Name: " x` |
| Hidden, with time limit, one key | `read -rs`, `read -r -t 10`, `read -r -n 1` |
| Split a line | `IFS=';' read -r a b rest < file` |
| Is a person there? | `[[ -t 0 ]]` |

## Primary sources

- [Bash manual: Special parameters](https://www.gnu.org/software/bash/manual/bash.html#Special-Parameters)
- [Bash manual: `read`](https://www.gnu.org/software/bash/manual/bash.html#Bash-Builtins), or `help read`
- [POSIX: Utility conventions](https://pubs.opengroup.org/onlinepubs/9799919799/basedefs/V1_chap12.html)

```next
Your scripts take orders like real commands, ask when something is missing, and explain themselves.
You have already copied `if [[ ... ]]` and `case` without really knowing them. Then Lena writes `if [ $cups > 100 ]`, and suddenly there is a file with the name `100` in her directory. A question that creates files?
/programming/bash/05-decisions/ | Decisions
```
