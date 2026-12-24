---
title: Functions
description: Give a name to a piece of work, hand over values, give back results, keep variables inside, and build a script that reads like a table of contents.
sidebar:
  label: Functions
  order: 9
---

*Tested on Ubuntu 26.04 LTS with Bash 5.3. Time: about 75 minutes with the lab.*

```story
"How do you make a flat white?" asks the new colleague. Lena does not say: "Take 18 grams of beans, grind them, press them with 15 kilos, wait 27 seconds ..." She says: "Like yesterday."
The two words hold twenty steps. That is only possible because the twenty steps got a **name**.
Your script explains the flat white in full, five times. Let us give it a name.
```

```guess
? A function sets `total=5`. After the call, what is `total` in the rest of the script?
- Unchanged, functions have their own variables
+ 5
- Empty
! In nearly every other language, a function keeps its variables to itself. In Bash, it must ask for it, with the word `local`. This one word is missing in half of all scripts.
```

## The basics first

### A name for some lines

```bash title="fn1.sh"
#!/usr/bin/env bash
greet() {
  echo "Welcome to the Blue Cup"
  echo "What can I get you?"
}

echo "A guest comes in"
greet
echo "Another guest"
greet
```

```bash
./fn1.sh
```

```text
A guest comes in
Welcome to the Blue Cup
What can I get you?
Another guest
Welcome to the Blue Cup
What can I get you?
```

1. `greet() { ... }` **defines** the function. Nothing is printed yet. Bash only remembers the lines.
2. `greet` **calls** it, like any command. No brackets when you call it.
3. The definition must stand **above** the first call, because Bash reads from top to bottom.

### Hand something over

A function gets arguments exactly like a script: `$1`, `$2`, `$#`, `"$@"`:

```bash title="fn2.sh"
#!/usr/bin/env bash
order() {
  echo "$1: $2 cups"
}
order harbour 30
order "old town" 12
echo "The script itself has $# arguments"
```

```bash
./fn2.sh a b c
```

```text
harbour: 30 cups
old town: 12 cups
The script itself has 3 arguments
```

Inside the function, `$1` is the first argument of the **function**. Outside, `$1` and `$#` belong to the script again.

### Get something back

A function has two ways to answer, the same two as every command:

```cards
letter | Print it | For **texts and numbers**. The caller catches it: `x=$(price tea)`
yes | Exit code | For **yes or no**: `if is_open; then ...`
```

```bash title="fn3.sh"
#!/usr/bin/env bash
price() {
  case $1 in
    tea)      echo 320 ;;
    espresso) echo 250 ;;
    *)        return 1 ;;
  esac
}
is_expensive() {
  (( $(price "$1") > 300 ))
}

p=$(price tea)
echo "Tea costs $p cents"
if is_expensive tea; then echo "Tea is expensive"; fi
if ! price cola; then echo "No cola"; fi
```

```bash
./fn3.sh
```

```text
Tea costs 320 cents
Tea is expensive
No cola
```

`return 1` ends the function with the exit code 1. Without `return`, the code of the last command counts. This is why `is_expensive` needs only one line.

### Keep your variables inside

```bash title="fn4.sh"
#!/usr/bin/env bash
bad() {
  name="Omar"
}
good() {
  local name="Omar"
  echo "inside: $name"
}

name="Lena"
good
echo "after good: $name"
bad
echo "after bad:  $name"
```

```bash
./fn4.sh
```

```text
inside: Omar
after good: Lena
after bad:  Omar
```

`local` makes a name tag that belongs to this one call. Without it, the function writes on the board that hangs in the room for everybody. **Rule: every variable that you set in a function gets `local`.** (`declare` in a function does the same as `local`. So a `declare -x NAME=5` is gone after the function. For all to see, write `export NAME=5`, or `declare -g`.)

:::tip[First visit?]
Define, call, `$1`, print or `return`, and `local`. And the form with `main` at the end. The parts about namerefs and about what a function inherits are for later.
:::

## Why this matters

A deploy script of 400 lines had no function. One night, the person on duty had to find out what happens between "stop the old version" and "start the new one". It took 25 minutes to read. The answer was: nothing, a check was missing.

After the repair, the last lines of the script were `check_disk`, `stop_old`, `copy_files`, `start_new`, `check_health`. Everybody who reads these five lines knows what the script does. This is the real use of functions. Not saving lines, but **naming** things.

## Objectives

After this page you can:

- write functions with arguments, results and exit codes
- choose between printing, `return` and `exit`
- explain `local`, and the trap of `local x=$(command)`
- build a script with `main` at the end
- write the three helpers that nearly every script needs

## Prerequisites

- [Streams and pipes](/programming/bash/08-streams/), [Arguments and input](/programming/bash/04-input-and-arguments/)

## Mental model

A function is a **small script inside your script**. It has arguments, stdin, stdout, stderr and an exit code. The only difference: it runs in the same shell. So it sees all variables, and it can change them.

```mermaid
flowchart LR
  C["Caller"] -->|"arguments: $1, $2"| F["Function"]
  F -->|"stdout: caught with $( )"| C
  F -->|"return code: 0 or not"| C
  F -.->|"without local: changes variables of the caller"| C
```

The solid arrows are the clean ways. The dotted one is a back door. Sometimes it is useful. Usually, it is an accident.

## In depth

### `return` or `exit`?

```bash title="retexit.sh"
#!/usr/bin/env bash
soft() { echo "soft"; return 3; }
hard() { echo "hard"; exit 4; }

soft
echo "code of soft: $?"
x=$(hard)
echo "code of hard: $? and x is $x"
hard
echo "never printed"
```

```bash
./retexit.sh
echo "code of the script: $?"
```

```text
soft
code of soft: 3
code of hard: 4 and x is hard
hard
code of the script: 4
```

- `return` leaves the **function**, `exit` leaves the **script**.
- But in `$( )`, the function runs in a copy of the shell. There, `exit` ends only the copy. The script goes on. So always look at the code: `x=$(hard) || exit 1`.

The numbers go from 0 to 255. Larger ones begin again at 0, like a clock after 12: `return 256` arrives as 0, `return 300` as 44, and `return -1` as 255. Do not use `return` to give back a number such as a count. Print it.

### The trap of `local x=$(...)`

```bash title="localtrap.sh"
#!/usr/bin/env bash
load() { echo "half a file"; return 1; }

one() {
  local data=$(load)
  echo "one: code $?"
}
two() {
  local data
  data=$(load)
  echo "two: code $?"
}
one
two
```

```bash
./localtrap.sh
```

```text
one: code 0
two: code 1
```

`local` is itself a command, and it worked. So its exit code 0 hides the 1 of `load`. **Write two lines** if you need the code: first `local data`, then `data=$(...)`. ShellCheck warns about this with the number SC2155. The same is true for `export` and `readonly`.

### What a function sees from its caller

```bash title="dynamic.sh"
#!/usr/bin/env bash
show() { echo "show sees: ${drink:-nothing}"; }
bar() {
  local drink="tea"
  show
}
bar
show
```

```bash
./dynamic.sh
```

```text
show sees: tea
show sees: nothing
```

```scene
title Who sees the note "drink=tea"?
m person 0,0.6 "Script" "no drink"
b book 50,0.6 "bar" "local drink=tea"
s eye 100,0.6 "show" "looks for drink"
step bar writes a note on its own table: drink=tea. | m>b "call" blue | hi b
step bar calls show. show has no drink. It looks at the table of its caller, and finds the note. | b>s "tea" green | hi s
step bar is finished. Its table is cleared. | b>m "end" gray | hi m
step Now the script calls show directly. No table has a drink on it. | m>s "nothing" red | hi s
```

`local` hides the variable from the caller, but not from the functions that **you call**. `show` was called by `bar`, so it sees the `drink` of `bar`. This is called **dynamic scope**. Hardly any other language works like this. The good style is not to rely on it: hand over values as arguments.

### Give back more than one value

Print several values in one line, and read them:

```bash title="two.sh"
#!/usr/bin/env bash
minmax() {
  local min=$1 max=$1 n
  for n in "$@"; do
    (( n < min )) && min=$n
    (( n > max )) && max=$n
  done
  echo "$min $max"
}
read -r low high < <(minmax 212 95 130 8)
echo "from $low to $high"
```

```bash
./two.sh
```

```text
from 8 to 212
```

Another way is a **nameref**. The function gets the **name** of a variable and fills it:

```bash title="nameref.sh"
#!/usr/bin/env bash
trim() {
  local -n _target=$1
  _target=${_target# }
  _target=${_target% }
}
word=" tea "
trim word
echo "[$word]"
```

```bash
./nameref.sh
```

```text
[tea]
```

After `local -n _target=$1`, `_target` is another name for the variable `word`. Notice the call: `trim word`, without `$`. It needs no copy of the shell, so it is quick. (`${x# }` removes a space at the beginning, `${x% }` one at the end.) 
There is one trap: names that exist twice. Here is the same function, but it uses a helper variable with the name `x`. And one of the callers has a variable `x`, too:

```bash title="nametrap.sh"
#!/usr/bin/env bash
trim() {
  local -n _target=$1
  local x=${_target# }          # a helper, with a very common name
  _target=${x% }
}
word=" tea "
x=" tea "
trim word
trim x
echo "[$word] [$x]"
```

```bash
./nametrap.sh
```

```text
[tea] [ tea ]
```

The first call works. The second one changes nothing, and nobody tells you. Why?

```boxes
title Where does _target lead?
row trim word
seg _target | leads to | gray | 2
seg word, outside | the result arrives | green | 4
row trim x
seg _target | leads to | gray | 2
seg x, inside | the helper gets it, and ends with the function | red | 4
row And outside
seg x | stays as it was | orange | 6
```

**The rule:** in a function with `local -n`, give **all** local names a `_`, so `_target` and `_x`. (If the second name itself is the same as the outer one, Bash at least says `circular name reference`.)

<details>
<summary>Two more things about namerefs</summary>

- `unset _target` would remove the variable behind it, so `word`. Only `unset -n _target` removes the second name itself.
- `_target=other` does not lead the name to another variable. It writes the text `other` into the variable behind it. To lead it elsewhere, declare it again: `declare -n ref=other`.

</details>

### Who wins if two have the same name?

Now you know four kinds of commands: aliases, functions, built-in commands such as `cd`, and programs. Bash searches in this order, and the first hit wins:

```boxes
title First come, first served
row
seg 1. alias | only in the terminal | purple
seg 2. function | your own | blue
seg 3. built-in | cd, echo, read | green
seg 4. program | from the PATH, left to right | orange
```

(Between the alias and the function come the words of the language itself, such as `if` and `[[`.) So a function with the name `cd` replaces the built-in `cd`. `type -a NAME` shows all hits in this order, and `command NAME` leaves out functions and aliases.

### The three helpers of every script

```bash title="helpers.sh"
#!/usr/bin/env bash
log()  { printf '%(%H:%M:%S)T %s\n' -1 "$*" >&2; }
die()  { log "ERROR: $*"; exit 1; }
need() { command -v "$1" >/dev/null || die "please install: $1"; }

need sort
log "checking the coffee machine"
need espresso-machine
log "never reached"
```

```bash
./helpers.sh 2>&1 | sed 's/^[0-9:]*/HH:MM:SS/'
```

```text
HH:MM:SS checking the coffee machine
HH:MM:SS ERROR: please install: espresso-machine
```

- `log` prints a message with the time, to stderr. In the pattern, `%(...)T` prints a date, and `-1` means "now". In its place, there may also be a number of seconds since 1970, as `date +%s` prints it: `printf '%(%F)T\n' 1798099200` prints `2026-12-24`. Look at line 8 of `friday.sh`: the same thing, and Tom calls it `say`. (The `sed` in the call only replaces the time, so that the output is always the same.)
- `die` prints a message and ends the script. Now you can write `cd "$dir" || die "cannot go to $dir"`.
- `need` asks whether a program exists. `command -v NAME` prints its path, or fails.

### `main` at the end

```bash title="shape.sh"
#!/usr/bin/env bash
# shape.sh: shows the usual shape of a script.
set -u

usage() { echo "Usage: shape.sh BRANCH" >&2; exit 2; }

prepare() { echo "preparing $1"; }
work()    { echo "working on $1"; }

main() {
  [[ $# -eq 1 ]] || usage
  local branch=$1
  prepare "$branch"
  work "$branch"
}

main "$@"
```

```bash
./shape.sh harbour
```

```text
preparing harbour
working on harbour
```

Three advantages:

1. You read it like a table of contents: jump to `main`, and you know the plan.
2. The order of the functions does not matter any more, because nothing is called before all of them are known.
3. Bash reads the whole file before anything happens, because `main "$@"` is the last line. So a file that was only copied by half does nothing. (Remember the danger of changing a script while it runs.)

### A function or a script of its own?

| | Function | Script |
| --- | --- | --- |
| Speed | Very quick, no new process | A few milliseconds per start |
| Sees your variables | Yes, all of them | Only exported ones |
| Can change your variables, `cd` | Yes | No |
| Usable from other scripts | Only with `source` | Yes |
| `sudo`, `xargs`, `timeout`, `find -exec` | Cannot call it | Can call it |

The last line surprises everybody once: `sudo my_function` says `command not found`. `sudo` is a program and knows nothing about your shell. The good way out: make it a script of its own.

You may meet a second way in other scripts: `export -f my_function`, and then `xargs bash -c 'my_function "$@"' _`. `bash -c TEXT` runs a text as a script. The first word after the text becomes `$0` (nobody needs it, so people write `_`), and the rest becomes `$1`, `$2`. This works for `xargs`, `timeout` and `find -exec`, but not for `sudo`, which throws exported functions away.

```bash
serve() { echo "one $1 for $2"; }
export -f serve
bash -c 'serve "$@"' _ tea Omar
printf '%s\n' cake soup | xargs -n 1 bash -c 'serve "$1" Lena' _
```

```text
one tea for Omar
one cake for Lena
one soup for Lena
```

(`xargs -n 1` starts the command once for each word.)

### Look at functions

`declare -F` lists the names of all functions, and `declare -F NAME` is a test: code 0 if there is such a function. `declare -f NAME` prints the code of one. `unset -f NAME` removes it. If a function has the same name as a program, the function wins. With `command ls`, you get the program for sure:

```bash title="wrap.sh"
#!/usr/bin/env bash
ls() { command ls -1 "$@"; }
mkdir -p two && touch two/a two/b
ls two
declare -f ls
```

```bash
./wrap.sh
```

```text
a
b
ls () 
{ 
    command ls -1 "$@"
}
```

Without `command`, the function would call itself, again and again, until Bash crashes. A function that calls itself **on purpose** is called recursive. This is possible, but slow in Bash. `FUNCNEST=50` limits the depth.

## Worked example

**Problem:** the evening report of one branch: read the file, add, compare with the goal, print. Lena will later want it for all branches. So build it from pieces.

1. **Say it in five sentences**, and make each verb a function: *check* the file, *sum* the sales, *rate* the result, *print* the line.
2. **Decide for each one how it answers.** `sum_sales` prints a number. `is_good` answers yes or no. `report` prints the line for people.
3. **Write and test one by one:**

   ```bash title="evening2.sh"
   #!/usr/bin/env bash
   set -u

   log() { echo "evening2: $*" >&2; }
   die() { log "$*"; exit 1; }

   # Prints the sum of the second column of a file.
   sum_sales() {
     local file=$1 total=0 n
     while IFS=';' read -r _ n; do
       [[ $n =~ ^[0-9]+$ ]] || { log "skipping '$n' in $file"; continue; }
       total=$(( total + 10#$n ))
     done < "$file"
     echo "$total"
   }

   is_good() { (( $1 >= 300 )); }

   report() {
     local file=$1 name total mark="  "
     name=$(basename "$file" .csv)
     total=$(sum_sales "$file")
     if is_good "$total"; then mark="**"; fi
     printf '%s %-10s %6d\n' "$mark" "$name" "$total"
   }

   main() {
     (( $# > 0 )) || die "Usage: evening2.sh FILE..."
     local f
     for f in "$@"; do
       [[ -r $f ]] || die "cannot read $f"
       report "$f"
     done
   }

   main "$@"
   ```

   `basename FILE .csv` prints the name without the directory and without this end.

4. **Try it:**

   ```bash
   mkdir -p s
   printf 'tea;210\ncake;095\n' > s/station.csv
   printf 'tea;40\ncake;closed\n' > "s/old town.csv"
   ./evening2.sh s/*.csv
   ```

   ```text
   evening2: skipping 'closed' in s/old town.csv
      old town       40
   ** station       305
   ```

5. **Look at `log` in `sum_sales`.** Its message goes to stderr. If it went to stdout, it would land in `total`, together with the number. This is the most frequent mistake in functions that give back a value.

## Demo lab

Files are in
[`labs/programming/bash/09-functions`](https://github.com/prasaisushant/learn/tree/main/labs/programming/bash/09-functions), on your computer `/labs/09-functions` ([the short name](/programming/bash/01-first-script/#demo-lab) from the first lesson).

Write `~/bash/lib.sh`, a small collection of functions. The check reads it with `source` and calls them.

1. `to_cents 4.20` prints `420`. It must also work for `4` (400) and `0.05` (5). You may trust the form of the input: whole units, and two digits after the point if there is one. Hint: `IFS=. read -r a b <<< "$1"`.
2. `from_cents 420` prints `4.20`.
3. `is_number X` returns 0 if `X` consists only of digits, otherwise 1. It prints nothing.
4. `max N...` prints the largest number. Without arguments, it prints nothing and returns 1.
5. No function may change a variable of the caller. When the file is read, it prints nothing.
6. Check it: `bash /labs/09-functions/check.sh ~/bash/lib.sh`. Expected: `9 of 9 correct`.

<details>
<summary>Solution</summary>

```bash title="lib.sh"
#!/usr/bin/env bash
# Small helpers. Use: source lib.sh

to_cents() {
  local units cents
  IFS=. read -r units cents <<< "$1"
  echo $(( 10#$units * 100 + 10#${cents:-0} ))
}

from_cents() {
  printf '%d.%02d\n' $(( $1 / 100 )) $(( $1 % 100 ))
}

is_number() {
  [[ $1 =~ ^[0-9]+$ ]]
}

max() {
  (( $# > 0 )) || return 1
  local best=$1 n
  for n in "$@"; do
    if (( n > best )); then best=$n; fi
  done
  echo "$best"
}
```

`cents` is `05` for `0.05`. Without `10#`, `08` would be an error.

</details>

## Exercises

**Recall**

1. How does a function give back a text, and how a yes or no?
2. What is the difference between `return` and `exit`?
3. What does `local` do, and who can still see the variable?

**Apply**

4. Write `repeat_char C N`, which prints the character C N times, and then a line break.
5. Write `confirm QUESTION`, which asks a person and returns 0 only for `y` or `yes`.
6. Write `with_dir DIR COMMAND...`, which runs a command in another directory, without moving the script. (Hint: in round brackets `( cd ... && ... )`, everything happens in a copy of the shell.)

**Troubleshoot**

7. `total=$(add 5 3)` contains two lines: `adding 5 and 3` and `8`. What is wrong?
8. A function works alone. If it is called in a loop `for i in ...`, the loop behaves strangely. The function has a loop with `i` as well. Explain.
9. In a function stands `local result=$(get_config) || die "no config"`. It never dies, even if `get_config` fails. Why?

**Design**

10. A function has seven arguments. What do you do?
11. Which of these belong into functions of their own: reading arguments, a line `echo "Done"`, the check whether the disk is full, a pipeline of five commands?
12. Two scripts need the same `log` and `die`. Copy or share? Name one disadvantage of each.

<details>
<summary>Solutions</summary>

1. It prints the text, and the caller catches it with `$( )`. Yes or no is the exit code.
2. `return` ends the function, `exit` the whole script (or the copy, inside `$( )`).
3. It limits a variable to this call. Functions that are called from there still see it.
4. ```bash
   repeat_char() {
     local i
     for (( i = 0; i < $2; i++ )); do printf '%s' "$1"; done
     echo
   }
   repeat_char = 12
   ```

   ```text
   ============
   ```

5. ```bash norun
   confirm() {
     local answer
     read -r -p "$1 [y/N] " answer
     [[ $answer == y || $answer == yes ]]
   }
   ```

6. ```bash
   with_dir() {
     local dir=$1
     shift
     ( cd "$dir" && "$@" )
   }
   with_dir /tmp pwd
   pwd
   ```

   ```text
   /tmp
   /home/mira/bash
   ```

7. The message goes to stdout, so `$( )` catches it, too. `>&2`.
8. Both use the same `i`, because `local i` is missing in the function. After the call, the rest of this round works with the wrong `i`. (`for i in` takes its next word in the next round. A loop `for (( i = 0; ...; i++ ))` goes on with the changed value, and may skip rounds or never end.)
9. `local` succeeds always, so `||` never sees the failure. Two lines.
10. Group them: hand over one file or an array, set some of them as constants at the top, or cut the function into two. Seven positions are mixed up by everybody.
11. Reading arguments: yes. The `echo`: no. The disk check: yes, because it gets a name and can be tested. The pipeline: yes, because its name says what the five commands mean.
12. Copy: a repair must be done twice. Share with `source`: each script needs the second file at the right place, and a change can break the other one.

</details>

## Break-fix scenario

Time limit: 15 minutes. `broken.sh` prints the most expensive drink.

```bash title="broken.sh"
#!/usr/bin/env bash
printf 'espresso;250\nlatte;420\ncake;390\n' > prices.txt

best=$(find_best prices.txt)
echo "Most expensive: $best"

find_best() {
  echo "searching in $1"
  max=0
  cat $1 | while IFS=';' read -r name price; do
    if (( price > max )); then
      max=$price
      winner=$name
    fi
  done
  return $winner
}
```

**What Lena reports:** "First, it does not know its own function. I moved the function up. Now it says `searching in prices.txt` as the most expensive drink. Then I took away the pipe, and it says something about a `numeric argument`."

<details>
<summary>Solution</summary>

1. The function must be defined before the call. Best with `main` at the end.
2. The message "searching" goes to stdout, and lands in `best`. `>&2`.
3. `return` can only give back a number from 0 to 255. A text must be printed.
4. The pipe runs the loop in a copy, so `winner` is empty after it. `done < "$1"`.
5. `max`, `winner`, `name` and `price` need `local`.

```bash title="fixed.sh"
#!/usr/bin/env bash
set -u

find_best() {
  local name price max=0 winner=""
  echo "searching in $1" >&2
  while IFS=';' read -r name price; do
    if (( price > max )); then
      max=$price
      winner=$name
    fi
  done < "$1"
  echo "$winner"
}

main() {
  local best
  printf 'espresso;250\nlatte;420\ncake;390\n' > prices.txt
  best=$(find_best prices.txt)
  echo "Most expensive: $best"
}

main "$@"
```

```bash
./fixed.sh
```

```text
searching in prices.txt
Most expensive: latte
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? How do you call the function `greet` with the argument Lena?
- `greet("Lena")`
+ `greet Lena`
- `call greet Lena`
! Like any other command.

? Type the word that limits a variable to the function.
= local
! Without it, the function changes the variable of the whole script.

? How does a function give back the text `espresso`?
- `return espresso`
+ `echo espresso`
- `exit espresso`
! The caller catches it with `$( )`. `return` knows only numbers from 0 to 255.

? What does `exit 1` in a function do, if the function was called directly?
- It ends the function
+ It ends the script
- Nothing
! Only inside `$( )` or a pipe, it ends just the copy.

? Why is `local x=$(cmd)` a trap?
- `x` is not local
- `cmd` does not run
+ The exit code of `cmd` is lost
! `$?` is that of `local`. Write two lines.

? What is `$1` in a function?
+ The first argument of the function
- The first argument of the script
- The name of the function
! Outside of the function, it is that of the script again.

? A function prints a message and then its result. The caller uses `$( )`. Where should the message go?
- To stdout
+ To stderr
- Into a variable
! Otherwise, it becomes part of the result.

? Why does `main "$@"` stand in the last line?
- Bash requires it
+ Before it runs, all functions are known, and the whole file was read
- It makes the script faster
! And a half-copied script does nothing.

? Type the command that tells whether a program exists, without its argument.
= command -v
= type
! It prints the path or fails.

? `sudo my_function` says `command not found`. Why?
- The function is not executable
+ `sudo` is a program and does not know the functions of your shell
- Functions need a `.sh`
! The same is true for `xargs`, `timeout` and `find -exec`.
```

## Common mistakes

- **Brackets or commas in the call:** `add(5, 3)` is a syntax error. `add 5 3`.
- **A function with the name `test`, `ls` or `kill`.** It hides the real command.
- **Everything in functions, but with global variables.** Then nobody knows who changes what. Hand over values, print results.
- **`function greet() {`** is a mix of two forms. It works in Bash, but not in `sh`. Write `greet() {`.

## In production

- **Files such as `~/.bashrc`** are full of functions. They are quicker than small scripts, and can change your directory.
- **Shared helpers:** teams have a `lib.sh` with `log`, `die`, `need` and `retry`. The page about structure shows how scripts find it.
- **Container start scripts** of large projects, for example those of PostgreSQL, consist of functions with a `_main` at the end. You can read them now.

## The same idea in other languages

<details>
<summary>Compare with Python, Go and Rust (skip this on the first visit)</summary>

| Language | What is different |
| --- | --- |
| [Python: functions](/programming/python/08-functions/) | Variables are local by themselves, and `return` gives back any value |
| [Go: functions](/programming/go/04-functions/) | Can give back several values, usually a result and an error. This is like stdout and exit code |
| [Rust: functions](/programming/rust/04-functions/) | Types of arguments and result are fixed and checked |

</details>

## Oral questions

1. *How do functions in Bash give back values?* Strong answer: stdout, exit code, nameref or global variable; advantages of each. ([Get something back](#get-something-back))
2. *What is dynamic scope?* Strong answer: called functions see the `local` variables of the caller; why arguments are cleaner. ([What a function sees from its caller](#what-a-function-sees-from-its-caller))
3. *What is wrong with `local out=$(cmd)`?* Strong answer: hidden exit code, two lines, SC2155, also for `export`. ([The trap](#the-trap-of-local-x))
4. *How do you structure a script of 200 lines?* Strong answer: settings, helpers, functions with clear names, `main "$@"`; the reasons. ([`main` at the end](#main-at-the-end))
5. *Function, alias or script?* Strong answer: speed, `cd` and variables, use by other programs. ([A function or a script of its own?](#a-function-or-a-script-of-its-own))

## Cheat sheet

| Task | How |
| --- | --- |
| Define, call | `f() { ...; }`, `f a b` |
| Local variable | `local x=$1` |
| Local with exit code | `local x; x=$(cmd) \|\| return 1` |
| Give back text | `echo "$x"`, caught with `y=$(f)` |
| Give back yes or no | last command, or `return 0`, `return 1` |
| Fill a variable of the caller | `local -n ref=$1; ref=value` |
| Message | `log() { echo "$*" >&2; }` |
| Message and end | `die() { log "$*"; exit 1; }` |
| Does it exist? | `command -v NAME >/dev/null` |
| Show the code | `declare -f NAME` |

## Primary sources

- [Bash manual: Shell functions](https://www.gnu.org/software/bash/manual/bash.html#Shell-Functions)
- [ShellCheck: SC2155](https://www.shellcheck.net/wiki/SC2155)
- `help local`, `help return`, `help declare`

```next
You can read, decide, calculate, repeat, connect and name things. This is the whole core of the language. Everything from now on makes it sharper.
Open `friday.sh` again. You understand the lines 1 to 8 and 16 now. Lines 10 to 13 keep their secret until the page about safe changes. But line 25 contains `${least#*$'\t'}`. It looks as if somebody fell onto the keyboard. It cuts a text at exactly one place, without starting a single program.
/programming/bash/10-text/ | Working with text
```
