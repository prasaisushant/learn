---
title: Scripts under attack
description: "How foreign text becomes a command, and how to prevent it: injection, checking input, secrets, sudo, PATH, temporary files and downloads."
sidebar:
  label: Security
  order: 32
---

*Tested on Ubuntu 26.04 LTS with Bash 5.3. Time: about 90 minutes with the lab.*

```story
The search field on the café's page has room for 30 characters. "Tea", types the first guest. "Latte", the second one.
The third guest types: `x; echo free > prices`. It fits in, with room to spare.
"But that is not a drink!" says Lena. "No," says Omar. "And who has told the script to check that?"
```

```guess
? The user's text is in `$n`. Which line can run a command that the user has hidden in it?
- `echo "$n"`
- `[[ $n == tea ]]`
+ `(( n > 5 ))`
! This surprises even experts. `$n` without quotes would "only" be split. But arithmetic **evaluates** the text, and in it `a[$(command)]` is allowed. You will try it in a few minutes.
```

## The basics first

### Two kinds of text

For Bash, there are two kinds of text: **code** (what should be done) and **data** (what it should be done with). A letter in an envelope is data. As long as you only carry it, nothing can happen, no matter what is written in it. It becomes dangerous when you read it aloud to somebody who obeys each sentence.

**Injection** means: data get to a place where they are read as code.

```bash title="search-bad.sh"
#!/usr/bin/env bash
eval "grep $1 menu.txt"
```

```bash title="search-good.sh"
#!/usr/bin/env bash
grep -F -- "$1" menu.txt
```

```bash
printf 'espresso 2.50\ntea 2.80\n' > menu.txt
echo "-- normal"; ./search-bad.sh tea
echo "-- attack on the bad one"; ./search-bad.sh 'tea menu.txt; echo "I run commands as $(whoami)" #'
echo "-- attack on the good one"; ./search-good.sh 'tea menu.txt; echo "I run commands as $(whoami)" #' || echo "not found"
```

```text
-- normal
tea 2.80
-- attack on the bad one
tea 2.80
I run commands as mira
-- attack on the good one
not found
```

The guest has written `;`, and `eval` read it as the end of a command. In the second script, the same text is one argument in quotes. It is searched for, not found, and that is all. (The `#` at the end of the attack turns the rest of the line, `menu.txt`, into a comment. So there is no error that could warn somebody.)

### Four rules for the beginning

1. **Quotes around everything that comes from outside.** You do this already.
2. **`--` before it,** so that a text such as `-f` does not become an option.
3. **Never into program text:** not into `eval`, `bash -c "...$x..."`, `ssh host "...$x..."`, `awk "...$x..."`.
4. **Check at the door:** say what is allowed, and refuse everything else.

"From outside" is more than one thinks: arguments, input, file names, contents of files, environment, answers of an API, names of Git branches.

:::tip[First visit?]
The four rules, the arithmetic trap, and the part about secrets. `sudo` and downloads are important as soon as your scripts run with the rights of root.
:::

## Why this matters

Scripts often have more rights than people. They run as root, they hold the keys to all servers, they run in the pipeline that builds the product. Whoever makes such a script obey needs no other gap.

And the attacker is often not even a person who looks for you. A file name with a strange character, a branch name from the outside, a column in a CSV file. The same faults that make scripts insecure also make them break. So everything on this page also makes your scripts more reliable.

## Objectives

After this page you can:

- find the places where data can become code
- check values with a list of what is allowed
- keep secrets out of `ps`, logs, history and Git
- limit what a script can do with `sudo`, and set up a safe `PATH`
- use temporary files and downloads safely
- look through a foreign script for risks

## Prerequisites

- [Quoting](/programming/bash/03-quoting/), [Patterns](/programming/bash/12-patterns/), [How Bash reads a line](/programming/bash/27-expansion/)

## Mental model

```mermaid
flowchart LR
  U["Outside: arguments, files, names, API"] --> G{"Door: allowed?"}
  G -->|no| X["Refuse, code 2, log it"]
  G -->|yes| V["Variable: only data"]
  V -->|"in quotes, after --"| P["Program gets an argument"]
  V -.->|"into the program text"| E["Code. Danger"]
```

Two walls: the door, and the quotes. If one of them has a hole, the other one still holds.

## In depth

### All the places that read text as code

| Place | Example | Instead |
| --- | --- | --- |
| `eval` | `eval "$cmd"` | an array: `"${cmd[@]}"` |
| A new shell | `bash -c "ls $d"` | `bash -c 'ls -- "$1"' _ "$d"` |
| SSH | `ssh host "ls $d"` | `ssh host "ls -- ${d@Q}"` |
| Another language | `awk "/$x/"`, `sed "s/a/$x/"`, `python3 -c "...$x"` | hand it over as a value: `awk -v`, `ENVIRON`, in Python `sys.argv` |
| SQL | `psql -c "... '$name'"` | for PostgreSQL: `psql -v n="$name"`, and in the query `:'n'`. Then `psql` itself puts the value in quotes, correctly |
| JSON | `"{\"n\": \"$x\"}"` | `jq -n --arg n "$x" '{n: $n}'` |
| Arithmetic | `(( x > 5 ))`, `[[ $x -gt 5 ]]`, `${a:x}`, `a[x]` | check for digits before |
| Names of variables | `printf -v "$name"`, `read "$name"`, `${!name}`, `declare "$name=1"`, `local -n` | a fixed list of names |
| Files that are read as script | `source config` | read key and value yourself |
| `trap`, `PS4`, `PROMPT_COMMAND` with foreign text | `trap "rm $f" EXIT` | `trap 'rm -- "$f"' EXIT` |

### The arithmetic trap

Now the riddle from the beginning. Try it, the "attack" only creates an empty file:

```bash title="count.sh"
#!/usr/bin/env bash
n=$1
if (( n > 5 )); then echo "many"; else echo "few"; fi
```

```bash
./count.sh 7
./count.sh 'a[$(touch HACKED; echo 0)]'
ls HACKED
```

```text
many
few
HACKED
```

```scene
title How a number becomes a command
a person 0,0.8 "Guest" "types text"
b gear 100,0.8 "(( n > 5 ))" "arithmetic"
c list 100,0 "array a" "field number?"
d terminal 100,1.6 "touch HACKED" "runs"
step The text is in `n`. Everything is still harmless. | a>b "a[$(...)]" blue | hi a
step Arithmetic looks at the content of `n`, and finds an array with a field. | b>c "which field?" blue | hi c
step To know the number of the field, it must evaluate what is between the brackets. | c>d "$(...) runs" red | hi d
step The command runs. The comparison afterwards does not matter any more. | | hi d
```

Quotes do **not** help here, because the text is not split but evaluated. The same is true for `[[ $n -gt 5 ]]`. (The old `[ "$n" -gt 5 ]` does not evaluate. It only accepts a finished number, and says `integer expected` to everything else.) Only the check at the door helps:

```bash title="count-good.sh"
#!/usr/bin/env bash
n=$1
[[ $n =~ ^[0-9]{1,9}$ ]] || { printf 'not a number: %q\n' "$n" >&2; exit 2; }
n=$(( 10#$n ))
if (( n > 5 )); then echo "many"; else echo "few"; fi
```

```bash
./count-good.sh 08
./count-good.sh 'a[$(touch HACKED2; echo 0)]' || echo "code $?"
ls HACKED2
```

```text
many
not a number: a\[\$\(touch\ HACKED2\;\ echo\ 0\)\]
code 2
ls: cannot access 'HACKED2': No such file or directory
```

(`printf '%d' "$n"` is harmless here: it does not calculate. For such a text it prints an error and 0, and no command runs. But a wrong 0 is no solution either, so the check stays.)

### The door: allow, do not forbid

Do not make a list of bad characters. You will forget one. Say how a good value looks:

| Value | Check |
| --- | --- |
| Number | `[[ $n =~ ^[0-9]{1,9}$ ]]` |
| Name | `[[ $name =~ ^[a-z][a-z0-9-]{0,30}$ ]]` |
| One of several | `case $env in test\|staging\|production) ;; *) die ;; esac` |
| Known thing | `[[ -v prices[$x] ]]`, after the check of the characters |

Watch out for three details:

- `^` **and** `$`. Without them, one good character somewhere is enough.
- `[a-z]` can include other letters, such as `é`, in some languages. `LC_ALL=C` at the start of the script makes it strict.
- A length. A name with a million characters is no name.

```bash title="door.sh"
#!/usr/bin/env bash
LC_ALL=C
for name in web-1 '../etc' 'a;b' '-rf' $'two\nlines' ''; do
  if [[ $name =~ ^[a-z][a-z0-9-]{0,30}$ ]]; then r=yes; else r=no; fi
  printf '%-4s %q\n' "$r" "$name"
done
```

```bash
./door.sh
```

```text
yes  web-1
no   ../etc
no   a\;b
no   -rf
no   $'two\nlines'
no   ''
```

`%q` shows foreign text in a harmless way, on one line. Use it in error messages and logs. Otherwise, somebody writes a line break into a name, and behind it an invented line for your log.

### Paths that lead out

A script serves files from `reports/`. Somebody asks for `../../etc/passwd`:

```bash title="serve.sh"
#!/usr/bin/env bash
set -euo pipefail
base=$(realpath reports)
file=$(realpath -e -- "$base/$1" 2> /dev/null) || { echo "no such report" >&2; exit 1; }
[[ $file == "$base"/* ]] || { echo "not allowed" >&2; exit 1; }
cat -- "$file"
```

```bash
mkdir -p reports; echo "report of March" > reports/march.txt; ln -s /etc/hostname reports/link
./serve.sh march.txt
./serve.sh ../menu.txt || true
./serve.sh link || true
```

```text
report of March
not allowed
not allowed
```

`realpath` gives the real path without `..` and without links. With `-e` (exists), it fails if the file does not exist. Only then does one compare. If names are simple, the door is even better: allow no `/` at all.

### File names as options

```bash
mkdir -p box && cd box
echo "one tea" > tea.txt
touch -- '-n'
cat *
echo "--"
cat ./*
cd ..
```

```text
     1	one tea
--
one tea
```

The pattern `*` became `-n tea.txt`, and `cat` saw the option `-n` (number the lines) instead of a file. With other programs, such options can start commands (`tar` has some). So write `./*` or `-- *` in scripts, always.

### Secrets

A secret has many ways out. Follow one token through a careless script:

```scene
title Where the token leaks
a key 0,1 "token" "abc123"
b gear 45,1 "your script" "uses it"
c eye 100,0 "ps" "every user"
d list 100,1 "the log" "set -x"
e folder 100,2 "Git" "for ever"
step The script reads the token. So far, only two know it. | a>b "read" blue | hi a,b
step It calls `tool --password abc123`. Now everybody on the machine can read it, with `ps`. | b>c "as an argument" red | hi b,c
step Somebody has written `set -x` to look for a fault. The token is in the log, and in the copy of the log. | b>d "each line" red | hi b,d
step And the test version of the script, with the token in it, was committed. Git never forgets. | b>e "commit" red | hi b,e
```

Each way has its own door:

| Way out | Who sees it | Better |
| --- | --- | --- |
| Argument: `tool --password abc` | Everyone on the machine, with `ps` | file, standard input |
| Environment variable | Child processes, `/proc/PID/environ` (same user and root), error reports | only for the one command that needs it |
| In the script | Everyone who can read the script, and Git forever | a file outside, or a secret store |
| `set -x`, `curl -v` | Everyone who reads the log | switch it off around it |
| History of the terminal | Everyone who comes to your keyboard | `read -r -s` |
| Temporary file | Everyone, if the rights are open | `mktemp`, `umask 077` |

```bash title="secret.sh"
#!/usr/bin/env bash
set -euo pipefail
file=token.txt
rights=$(stat -c %a "$file")
[[ $rights == 600 || $rights == 400 ]] || { echo "$file has rights $rights, expected 600" >&2; exit 1; }
token=$(< "$file")
# the header comes from a "file" that never touches the disk, so ps does not show it
curl -s -H @<(printf 'Authorization: Bearer %s\n' "$token") http://127.0.0.1:1/ || echo "curl: code $?"
echo "used the token ${token:0:3}..."
```

```bash
echo "abc123secret" > token.txt; chmod 644 token.txt
./secret.sh || true
chmod 600 token.txt; ./secret.sh
```

```text
token.txt has rights 644, expected 600
curl: code 7
used the token abc...
```

`curl -H @file` reads headers from a file. (Nothing listens at the address in the example, so the code is 7.) `printf` is built into Bash, so it does not appear in `ps`, either.

**A new password for 50 servers, without a gap.** If you switch off the old one first, everything stands still until the last server has the new one. So both must be valid for a while:

1. Create the new one. The old one still works.
2. Bring it to the servers, a few at a time, with the two lines below.
3. Test each server with the new one, and write down the result. Repeat for those that failed.
4. Only when all are confirmed, switch off the old one.

```bash norun
sum=$(sha256sum < key)
ssh web1 "umask 077; cat > key.new && [ \"\$(sha256sum < key.new)\" = '$sum' ] && mv key.new key" < key
```

- The key goes through the standard input (`< key`), not as an argument. `cat` writes it into `key.new` over there.
- **Why the checksum?** If the connection breaks in the middle, `cat` on the other side only sees the end of its input. It ends with 0, as if everything had come. Without the comparison, `mv` would put half a key over the good one.
- `'$sum'` is filled in **here**, before `ssh` starts. `\$( )` with a backslash is done **over there**. Only if both sums are equal, the new file gets its name.

If a secret has got into Git or a log, deleting is not enough. It counts as known. Make a new one and switch off the old one. ([More about secrets in Git](/programming/git/21-secrets/))

### `sudo` in scripts

- **Do not run the whole script as root** if one line needs it. `sudo systemctl reload nginx` inside is better than `sudo ./script.sh`.
- **`~` may be another one.** Under `sudo`, `~` and `$HOME` may lead to the home directory of root, depending on the settings. And files that are created there belong to root. The name of the person who called is in `$SUDO_USER`.
- **Allow exactly one command**, with its arguments, in a file in `/etc/sudoers.d` (always edit with `visudo -f`):

  ```text title="/etc/sudoers.d/cup"
  cup ALL=(root) NOPASSWD: /usr/bin/systemctl reload nginx
  ```

  From left to right: the user `cup`, on all machines, as root, without a password, only this command.
- **No `*` in such rules.** `/usr/bin/cat /var/log/*` also allows `/var/log/../../etc/shadow`, because `*` includes slashes and spaces there.
- **The script itself must belong to root.** If `cup` may start `/opt/cup/fix.sh` with `sudo`, and `cup` can also **change** the file, then `cup` is root. The same is true for the directory it is in, and for each file that it loads with `source`.
- **`sudo echo x > /etc/file` does not work:** the redirection is done by your own shell. `echo x | sudo tee /etc/file > /dev/null` does.
- **`sudo -n`** in scripts without a person: fails at once instead of waiting for a password.

The special bit "setuid" is ignored by Linux for scripts, for good reasons: between the start and the reading, one could exchange the file.

Look at the `*` with a real rule. (This is the classic `sudo`, which most servers have. Ubuntu 26.04 brings a new one, `sudo-rs`. It does not allow such a `*` in the arguments, for exactly this reason.) Here, `cup` may run `/usr/bin/cat /var/log/*` as root, "only to read logs":

```bash title="Example run"
sudo -n cat /var/log/../../etc/shadow | tail -n 1
sudo -n cat /var/log/dpkg.log /etc/shadow | tail -n 1
```

```text
cup:!:20811:0:99999:7:::
cup:!:20811:0:99999:7:::
```

Twice the file with the passwords of all users. (The `reload` rule for nginx was not run here, because the test machine has no nginx.)

### `PATH` and the environment

A script that runs with more rights must not trust the environment of the caller. If somebody puts a directory in front of the `PATH`, your script runs their `ls`:

```bash title="path-demo.sh"
#!/usr/bin/env bash
date +%Y > /dev/null && echo "used: $(type -P date)"
PATH=/usr/bin:/bin
echo "used: $(type -P date)"
```

```bash
mkdir -p evil; printf '#!/bin/sh\necho "I am not date" >&2\n' > evil/date; chmod +x evil/date
PATH="$PWD/evil:$PATH" ./path-demo.sh | sed "s#$PWD/##"
```

```text
I am not date
used: evil/date
used: /usr/bin/date
```

`type -P` prints only the path of the program that Bash would start. Bash remembers where it has found a program, but a new value for `PATH` makes it forget everything. So the second line really searches again.

So at the beginning of scripts with rights: `PATH=/usr/bin:/bin` (or your fixed list), `umask 077` or `027`, and `unset` for what you do not want. `sudo` cleans most of it by itself (`env_reset`, `secure_path`).

Never put `.` into the `PATH`: then a file `ls` in a foreign directory is enough.

One thing comes before your first line can protect you: `BASH_ENV` names a file which Bash loads **before** it. There are more doors of this kind. Another variable, `LD_PRELOAD`, names a piece of program that is loaded into **every** program that starts. A script cannot close them all, because they work before it begins. So whoever controls the environment and calls your script directly has won already. The border must be `sudo` or a service, not the script.

### Temporary files

`/tmp` belongs to everyone. If your script always writes to `/tmp/report`, somebody can create it before you: as a link to a file that you may write and they may not. Or they simply read along.

`mktemp` solves both: a name that cannot be guessed, and rights 600. You know it from the page about cleaning up. The second part of this problem is the time between **checking and using**: `[[ -e f ]] || echo x > f` has a gap in the middle. `set -C` (noclobber) or `mkdir` does both in one step.

### Downloads

`curl https://... | sudo bash` means: whoever controls this address now, or later, or the way to it, is root on your machine. And if the connection breaks in the middle, half a script runs. Better:

```bash title="verify.sh"
#!/usr/bin/env bash
# verify.sh FILE SHA256: is this the file that we have checked?
set -euo pipefail
echo "$2  $1" | sha256sum --check --quiet - && echo "ok: $1"
```

(The `-` at the end means: read the list from the standard input, here from the pipe.)

```bash
echo "echo installing" > installer.sh
sum=$(sha256sum installer.sh | cut -d' ' -f1)
./verify.sh installer.sh "$sum"
echo "echo and something else" >> installer.sh
./verify.sh installer.sh "$sum" || echo "code $?: not running it"
```

```text
ok: installer.sh
installer.sh: FAILED
sha256sum: WARNING: 1 computed checksum did NOT match
code 1: not running it
```

1. Download with `curl -fsSL -o file`, a fixed version, not `latest`.
2. Compare with a checksum that is in **your** repository. A checksum from the same server helps against broken downloads, not against an attacker.
3. Read it, and only then run it.

A small trap in such checks: an **empty** search text fits every line. `grep -q "$sum" file` says "found" if `$sum` is empty, for example because the file with the sum was missing. So a check that should protect you says yes to everything. Ask first: `[[ -n $sum ]] || die "no checksum"`. Or let `sha256sum --check` do it, which fails if something is missing.

### Look at a script with the eyes of an attacker

```bash title="Example run"
grep -nE 'eval|bash -c|sh -c|source |curl .*\| *(sudo )?(ba)?sh|/tmp/|chmod .*777|password|token' script.sh
```



This is a list of places for a closer look, not a list of faults. Then ask of each variable: where does it come from? Who can set it? And does it pass the door? ShellCheck finds missing quotes, but it does not know which values come from an attacker.

## Worked example

**Problem:** the search for the café's page. The web server calls `drink.sh TEXT`. Answer: name and price, or "unknown".

1. **What can come?** Everything: empty, very long, `*`, `.*`, `-v`, line breaks.
2. **Door:** 1 to 30 characters, letters, digits, spaces, and nothing else. It begins with a letter.
3. **Compare, do not search with patterns.** `.*` in `grep` would find everything. An exact comparison has no special characters.
4. **Answer without the foreign text.** If the page shows the input of the guest, the browser may read it as code. The same fault, one floor higher. (If you **must** show it, see [below](#foreign-text-on-a-web-page).)
5. **Rights:** the web server only reads the file of prices.

   ```bash title="drink.sh"
   #!/usr/bin/env bash
   set -euo pipefail
   LC_ALL=C
   PATH=/usr/bin:/bin
   text=${1-}
   if ! [[ $text =~ ^[A-Za-z][A-Za-z0-9\ ]{0,29}$ ]]; then
     printf 'drink: refused %q\n' "${text:0:60}" >&2
     echo "unknown"; exit 2
   fi
   while IFS=';' read -r name price; do
     if [[ ${name,,} == "${text,,}" ]]; then
       echo "$name $price"; exit 0
     fi
   done < prices.csv
   echo "unknown"; exit 1
   ```

   ```bash
   printf 'Tea;2.80\nEspresso;2.50\n' > prices.csv
   for t in tea Cola '.*' '-v' 'x; echo free > prices.csv' $'tea\ncola'; do ./drink.sh "$t"; done
   cat prices.csv
   ```

   ```text
   Tea 2.80
   unknown
   drink: refused .\*
   unknown
   drink: refused -v
   unknown
   drink: refused x\;\ echo\ free\ \>\ prices.csv
   unknown
   drink: refused $'tea\ncola'
   unknown
   Tea;2.80
   Espresso;2.50
   ```

6. The log shows what people try, each on one line. For Mira it is only funny. For you it is a sign.

### Foreign text on a web page

In HTML, `<` begins a command for the browser. So each of these characters gets a code name that is only **shown**: `<` is `&lt;`, `>` is `&gt;`, `"` is `&quot;`. The code names begin with `&`, so a real `&` needs one, too: `&amp;`. And it must be replaced **first**:

```bash title="html.sh"
#!/usr/bin/env bash
html() {
  local s=$1
  s=${s//&/"&amp;"}          # first!
  s=${s//</"&lt;"}
  s=${s//>/"&gt;"}
  s=${s//\"/"&quot;"}
  printf '%s\n' "$s"
}
html 'fish & chips <script>alert("hi")</script>'
```

```bash
./html.sh
```

```text
fish &amp; chips &lt;script&gt;alert(&quot;hi&quot;)&lt;/script&gt;
```

If `&` came last, it would find the `&` of our own `&lt;`, and make `&amp;lt;` of it. The quotes around the new text are necessary since Bash 5.2: a bare `&` there means "the text that was found".

## Demo lab

Files are in
[`labs/programming/bash/32-security`](https://github.com/prasaisushant/learn/tree/main/labs/programming/bash/32-security), on your computer `/labs/32-security` ([the short name](/programming/bash/01-first-script/#demo-lab) from the first lesson).

Guests order from their phones. Write `~/bash/order.sh TABLE QUANTITY DRINK`. In the current directory are `menu.csv` (`name;cents`) and a directory `orders`.

1. TABLE is a number from 1 to 99, QUANTITY from 1 to 20. `08` is 8.
2. DRINK must be written exactly as in the menu. No patterns.
3. If all is right, append the line `QUANTITY;DRINK;TOTAL` to `orders/TABLE.txt` (total in cents), and print `ok`.
4. Everything else: code 2, exactly one line on the error channel, and nothing is written.
5. The files in `orders` are readable only for their owner.
6. A foreign `awk`, `grep` or `cat` at the front of the `PATH` must not be run.
7. Check it: `bash /labs/32-security/check.sh ~/bash/order.sh`. It attacks your script with 22 inputs, all of which are harmless for your computer. Expected: `7 of 7 correct`.

<details>
<summary>Solution</summary>

```bash title="order.sh"
#!/usr/bin/env bash
set -euo pipefail
PATH=/usr/bin:/bin
LC_ALL=C
umask 077

refuse() { printf 'order: %s: %q\n' "$1" "${2:0:60}" >&2; exit 2; }

(( $# == 3 )) || refuse "need TABLE QUANTITY DRINK, got arguments" "$#"
[[ $1 =~ ^[0-9]{1,2}$ ]] || refuse "bad table" "$1"
[[ $2 =~ ^[0-9]{1,2}$ ]] || refuse "bad quantity" "$2"
table=$(( 10#$1 )) quantity=$(( 10#$2 )) drink=$3
(( table >= 1 )) || refuse "bad table" "$1"
(( quantity >= 1 && quantity <= 20 )) || refuse "bad quantity" "$2"

cents=
while IFS=';' read -r name price; do
  if [[ $name == "$drink" && $price =~ ^[0-9]{1,6}$ ]]; then cents=$(( 10#$price )); fi
done < menu.csv
[[ -n $drink && -n $cents ]] || refuse "unknown drink" "$drink"

echo "$quantity;$drink;$(( quantity * cents ))" >> "orders/$table.txt"
echo ok
```

- The checks with `=~` come **before** the first arithmetic.
- `[[ $name == "$drink" ]]` with quotes on the right: no pattern.
- The drink is written into the file only if it stands exactly like this in the menu. So no `;` and no line break can get in.
- Only built-in commands are used. Then a wrong `PATH` has nothing to attack, and the fixed one is the second wall.

</details>

## Exercises

**Recall**

1. What is injection, in one sentence?
2. Why do quotes not help in `(( n > 5 ))`?
3. Name four ways in which a secret can leak out of a script.

**Apply**

4. Rewrite it safely: `bash -c "wc -l $file"`.
5. Write a check for a version such as `2.14.0`.
6. Rewrite it safely: `echo "{\"name\": \"$name\"}"`.

**Troubleshoot**

7. The log contains `2031-03-14 login ok: admin`, but nobody has logged in. The program logs the name of each failed attempt. What happened?
8. `sudo ./deploy.sh` is allowed for the user `ci`, and the file belongs to `ci`. What is the problem?
9. A script reads its settings with `source ~/.cup.conf`. Now the settings should come from the customers. What do you say?

**Design**

10. In a pipeline, a step runs `echo "Building ${{ branch name }}"`, and the system puts the name into the text of the script. Anyone can choose the name of a branch. What do you do?
11. Which rights does the user of a backup script need?
12. Your colleague says: "The script is only internal, we need no checks." What do you answer?

<details>
<summary>Solutions</summary>

1. Data get to a place where they are read as code.
2. Because the text is not split but evaluated as a formula, and formulas can contain `$( )` in the index of an array.
3. Arguments (`ps`), log with `set -x`, Git, open rights of a file, history, environment of child processes.
4. `wc -l -- "$file"`. No second shell is needed at all.
5. `[[ $v =~ ^[0-9]{1,5}\.[0-9]{1,5}\.[0-9]{1,5}$ ]]`
6. `jq -n --arg name "$name" '{name: $name}'`
7. Somebody sent a name with a line break, followed by an invented line. Log with `%q`, and refuse such names.
8. `ci` can write anything into the file, and it runs as root. The file and its directory must belong to root.
9. `source` runs everything in the file. Customers get a format that is only read: `key=value` with a list of allowed keys, or JSON with `jq`.
10. Hand it over as an environment variable, and use `"$BRANCH"` in quotes in the script. Then it is data and no longer a part of the program.
11. Read access to the data, and the right to **add** something at the destination, but not to delete there. Then a stolen script cannot destroy the old backups.
12. Most strange inputs are no attacks: a space, a file from another system, a mistake. The checks protect you from yourself. And "internal" scripts live longer than their borders.

</details>

## Break-fix scenario

Time limit: 15 minutes. `broken.sh` lets colleagues restart one of the café's programs. It has four gaps. Find them before you look at the report.

```bash title="broken.sh"
#!/usr/bin/env bash
# broken.sh PROGRAM SECONDS: restart PROGRAM after SECONDS
if [[ $1 != *";"* && $1 != *"|"* ]]; then
  if [[ $2 -le 60 ]]; then
    echo "$(date) restart $1" >> /tmp/restart.log
    bash -c "sleep $2; echo restarting $1"
  fi
fi
```

**What Omar reports:** "I did not use `;` or `|`. And still it told me who I am: `./broken.sh 'till $(whoami)' 0`."

<details>
<summary>Solution</summary>

1. **A list of bad characters.** `$( )`, `&`, a line break and more are missing.
2. **`[[ $2 -le 60 ]]`** evaluates the text as arithmetic.
3. **`bash -c "...$1..."`** puts data into the text of a program.
4. **`/tmp/restart.log`** has a fixed name in a directory for everyone, and a line break in `$1` can invent lines.

And one more thing: if the check fails, the script says nothing and ends with 0.

```bash title="fixed.sh"
#!/usr/bin/env bash
set -euo pipefail
LC_ALL=C
refuse() { printf 'restart: %s: %q\n' "$1" "$2" >&2; exit 2; }
(( $# == 2 )) || refuse "need PROGRAM SECONDS, got arguments" "$#"
case $1 in
  till | menu | radio) ;;
  *) refuse "unknown program" "$1" ;;
esac
[[ $2 =~ ^[0-9]{1,2}$ ]] || refuse "bad number" "$2"
seconds=$(( 10#$2 ))
(( seconds <= 60 )) || refuse "at most 60" "$2"
echo "restart $1" >&2          # the log is the job of the one who starts this script
sleep "$seconds"
echo "restarting $1"
```

```bash
./broken.sh 'till $(whoami)' 0
./fixed.sh 'till $(whoami)' 0 || echo "code $?"
./fixed.sh till 'a[$(whoami)]' || echo "code $?"
./fixed.sh till 0
```

```text
restarting till mira
restart: unknown program: till\ \$\(whoami\)
code 2
restart: bad number: a\[\$\(whoami\)\]
code 2
restart till
restarting till
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What is injection?
- A virus in a file
+ Data are read as code
- A stolen password
! It exists in every language that builds program text out of values.

? Which one is safe for any value of `$f`?
- `bash -c "ls $f"`
- `eval ls "$f"`
+ `ls -- "$f"`
! One argument in quotes, after the end of the options.

? `$n` comes from outside. Why is `[[ $n -gt 5 ]]` dangerous?
- It is too slow
+ `-gt` evaluates the text as arithmetic
- It is not, inside of `[[ ]]` everything is safe
! `[[ $n == 5 ]]` would only compare text.

? How do you check a name best?
+ Describe what is allowed
- Remove all semicolons
- Ask the user whether it is ok
! One always forgets something in a list of bad characters.

? Type the option that says "no options after this".
= --
! It protects against names such as `-rf`.

? Who can see `tool --password abc`?
- Only root
- Nobody
+ Every user of the machine, with `ps`
! The arguments of a process are public by default.

? A token was pushed to Git and deleted one minute later. What now?
- Everything is fine
+ Make a new one, and switch off the old one
- Rename the repository
! It counts as known.

? `ci` may run `/opt/x.sh` with `sudo`. Who must own the file?
+ root
- `ci`
- It does not matter
! Whoever can change it, is root.

? Type the format of `printf` that shows foreign text safely on one line.
= %q
= '%q'
= "%q"
! Line breaks appear as `\n`.

? What is wrong with `curl URL | sudo bash`?
- `curl` is slow
- `bash` cannot read from a pipe
+ Unchecked foreign code runs as root
! Download, compare, read, and only then run.
```

## Common mistakes

- **Checking after using.** The number was already in `(( ))`.
- **`grep "$x"` as a check:** `grep -q "$name" users` also finds `.` and half names. `grep -qxF -- "$name"` compares whole lines without patterns. But check the characters of the name first: `grep` takes each line of the search text for itself. If the name contains a line break, one fitting line is enough.
- **`chmod 777`, because "otherwise it does not work".** The right question is: which user needs which right?
- **Secrets in `echo` for debugging** that stay in there.
- **Believing in the client.** The page allows only 30 characters? The attacker does not use the page.

## In production

- **CI systems** are the most frequent place for script injection today: titles of pull requests, branch names and commit messages come from strangers. Always as an environment variable, never in the text of the step.
- **Secret scanners** in Git and in pipelines look for tokens before others find them.
- **systemd** can restrict a script further: `NoNewPrivileges=yes`, `ProtectSystem=strict`, `PrivateTmp=yes`. ([Hardening on Linux](/linux/26-hardening/))

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Python: other programs](/programming/python/23-other-programs/) | A list of arguments is safe, `shell=True` with foreign text is the same gap as `bash -c` |
| [Go: databases](/programming/go/32-databases/) | Placeholders keep values out of the SQL text, like quotes and `--` here |

## Oral questions

1. *What is injection, and how do you prevent it in Bash?* Strong answer: data and code, quotes, `--`, no program text, allow list. ([Two kinds of text](#two-kinds-of-text))
2. *Why can `(( n > 5 ))` run a command?* Strong answer: evaluation, index of an array, check for digits before. ([The arithmetic trap](#the-arithmetic-trap))
3. *How does your script get a password?* Strong answer: file 600 or store, not as an argument, not in the trace, limited in time and rights. ([Secrets](#secrets))
4. *What do you look at in a script that runs with `sudo`?* Strong answer: owner of file and directory, one command, no `*`, PATH, loaded files. ([`sudo` in scripts](#sudo-in-scripts))
5. *What do you think of `curl | bash`?* Strong answer: control, broken connection, fixed version, checksum. ([Downloads](#downloads))

## Cheat sheet

| Task | How |
| --- | --- |
| Value to a program | `cmd -- "$x"` |
| Value to a second shell | `bash -c 'cmd -- "$1"' _ "$x"` |
| Number | `[[ $n =~ ^[0-9]{1,9}$ ]] && n=$(( 10#$n ))` |
| Name | `LC_ALL=C; [[ $s =~ ^[a-z][a-z0-9-]{0,30}$ ]]` |
| Stay in a directory | `realpath -e`, then `[[ $f == "$base"/* ]]` |
| Show foreign text | `printf '%q\n' "$x"` |
| All files | `./*` |
| Beginning of a script with rights | `PATH=/usr/bin:/bin; umask 077; LC_ALL=C` |
| Secret to curl | `-H @<(printf 'Authorization: Bearer %s\n' "$t")` |
| Check a download | `echo "SUM  FILE" \| sha256sum --check -` |

## Primary sources

- [ShellCheck: list of checks](https://www.shellcheck.net/wiki/)
- [CWE-78: OS command injection](https://cwe.mitre.org/data/definitions/78.html)
- `man sudoers`, `man mktemp`

```next
The doors are closed. Then Mira's cousin wants to use the scripts, too. On a Mac. And the till has a tiny Linux that does not even have Bash.
"It is a shell script," says the cousin. "Shell is shell." Omar only laughs.
/programming/bash/33-portability/ | Other shells and other systems
```
