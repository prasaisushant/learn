---
title: Bash scripting
description: The complete Bash course, from the first script to safe automation, the way Bash works inside, and scripts that run on many servers.
sidebar:
  label: Overview
  order: 0
---

Bash is on nearly every Linux server, in most containers, and in every CI system. It
is the language that joins all other programs together. You can write your first script
in five minutes. Writing one that still does the right thing at three in the morning,
with an empty variable, a full disk and a file name with a space, is a different skill.
That skill is what this course is about.

```story
Mira's café, the Blue Cup, has four branches now. In a drawer lies a USB stick with a label: "Scripts. T." It belonged to Tom, who looked after the computers and has moved away.
On it is `friday.sh`. It has run every Friday for years, and nobody knows what it does. Mira only noticed something strange: on Saturdays, guests at the station always ask for a drink that nobody ever wants.
Line by line, page by page, you will learn to read it. At the end, you know what Tom did, you have found his mistakes, and you write a better one.
```

You need no programming experience, only a Linux machine. If you have never used a
terminal, look at [The terminal](/linux/22-terminal/) first.

## The script that you will understand

Do not try to read it now. Come back after each stage and see how much has become clear.

<details>
<summary><code>friday.sh</code></summary>

```bash title="friday.sh"
#!/usr/bin/env bash
# friday.sh - runs every Friday. Do not ask. It is important. T.
set -o pipefail
shopt -s nullglob

src=${1:-/srv/cup/sales}
out=${2:-/srv/cup/board.txt}
say() { printf '%(%H:%M)T %s\n' -1 "$*" >&2; }

exec 9> "$out.lock"
flock -n 9 || { say "already running"; exit 75; }
tmp=$(mktemp "$out.XXXXXX") || exit 1
trap 'rm -f "$tmp"' EXIT

declare -A n
for f in "$src"/*.csv; do
  while IFS=';' read -r day drink cups _; do
    [[ $cups =~ ^[0-9]+$ ]] || continue
    (( n[$drink] += cups ))
  done < "$f"
done
(( ${#n[@]} )) || { say "no sales"; exit 1; }

least=$(for d in "${!n[@]}"; do printf '%d\t%s\n' "${n[$d]}" "$d"; done | sort -n | head -n 1)
printf 'Saturday special: %s. Half price!\n' "${least#*$'\t'}" > "$tmp"

x=(69 118 101 114 121 32 100 114 105 110 107 32 100 101 115 101 114
     118 101 115 32 111 110 101 32 103 111 111 100 32 100 97 121 46 32
     84 46)
case $(date +%m-%d) in
  03-14) for c in "${x[@]}"; do printf "\\x$(printf %x "$c")"; done >> "$tmp" ;;
esac

mv "$tmp" "$out" && say "ok"
```

</details>

## Your route

Open a stage and look at the questions. When you finish a page, press **Mark this page as done** at its end. Your ticks then appear here. They stay in your own browser and are sent to nobody.

```route
stage run | First scripts | You need no programming experience. Values, decisions, loops, pipes and functions
page /programming/bash/01-first-script/ | First script | What is a script, and who reads its first line?
page /programming/bash/02-variables/ | Variables | What happens if a value is missing?
page /programming/bash/03-quoting/ | Quoting | How can one little space break everything?
page /programming/bash/04-input-and-arguments/ | Arguments and input | How do real commands listen to you?
page /programming/bash/05-decisions/ | Decisions | Why does a question create a file with the name 100?
page /programming/bash/06-numbers/ | Numbers | Since when is eight too large?
page /programming/bash/07-loops/ | Loops | How do you wait for something without waiting forever?
page /programming/bash/08-streams/ | Streams and pipes | Where did the error message go?
page /programming/bash/09-functions/ | Functions | How do you explain twenty steps with one word?
stage file | Text, files and data | Cut, search, collect and convert
page /programming/bash/10-text/ | Working with text | How do you cut a text without starting a program?
page /programming/bash/11-files-and-wildcards/ | Files and wildcards | Which files does a star not see?
page /programming/bash/12-patterns/ | Regular expressions | How do you describe a phone number to a machine?
page /programming/bash/13-arrays/ | Arrays | How do you keep ten things under one name?
page /programming/bash/14-reading-data/ | Reading data | What does a loop lose at the end of a file?
page /programming/bash/15-text-tools/ | Text tools in scripts | When is one line of awk better than thirty of Bash?
page /programming/bash/16-json-and-apis/ | JSON and web services | How do you talk to a server from a script?
page /programming/bash/16b-more-json/ | Questions to JSON | Since when is 450 more than 1000?
page /programming/bash/17-project-sales-report/ | Project: sales report | Four branches, one clean table. Can you build it alone?
stage shield | Scripts that others can trust | Errors, cleaning up, tests, and work at night
page /programming/bash/18-errors/ | Errors | Who stops the script when something breaks?
page /programming/bash/19-clean-up-and-signals/ | Cleaning up and signals | Who tidies up if somebody pulls the plug?
page /programming/bash/20-options/ | Options and settings | How does a script get a proper --help?
page /programming/bash/21-safe-changes/ | Safe changes | What if the script runs twice at the same time?
page /programming/bash/22-debugging/ | Debugging | What was the script thinking?
page /programming/bash/23-testing/ | Testing | How do you change an old script without fear?
page /programming/bash/24-structure-and-style/ | Structure and style | Can your colleague read it in a year?
page /programming/bash/25-unattended/ | Scripts that run alone | It works by hand. Why not at night?
page /programming/bash/26-project-backup/ | Project: backup tool | Would you trust it with your own photos?
stage gear | How Bash works inside | What happens between Enter and the first output
page /programming/bash/27-expansion/ | How Bash reads a line | In which order does Bash do all this?
page /programming/bash/28-processes/ | Processes and subshells | Why does a variable sometimes forget its value?
page /programming/bash/29-file-descriptors/ | File descriptors | What does the 9 in friday.sh mean?
page /programming/bash/30-parallel/ | Many things at once | Four branches at the same time. Who counts them?
page /programming/bash/31-performance/ | Speed | Why does it need ten minutes for a small file?
page /programming/bash/32-security/ | Security | Can a file name take over your server?
page /programming/bash/33-portability/ | Other shells and systems | It runs on Ubuntu. Does it run on a Mac?
stage server | Bash in infrastructure | Teams, many servers, containers and releases
page /programming/bash/34-own-commands/ | Commands for your team | How does Tab know what comes next?
page /programming/bash/35-many-servers/ | Many servers | One command, fifty machines. What about the three that fail?
page /programming/bash/36-containers-and-pipelines/ | Containers and pipelines | Why does stopping always take exactly ten seconds?
page /programming/bash/37-releases/ | Releases | How do you go back in one second?
page /programming/bash/38-project-job-queue/ | Project: job queue | What if the power fails in the middle of a job?
page /programming/bash/39-project-friday/ | Project: friday.sh | What did Tom never tell anybody?
stage person | Interview preparation | Questions, tasks and a sheet with everything | extra
page /programming/bash/95-interview-questions/ | Interview questions | Can you explain it without looking?
page /programming/bash/96-interview-tasks/ | Interview tasks | Can you do it while somebody watches?
page /programming/bash/99-cheat-sheet/ | Cheat sheet | Everything on one page
```

## How to use these notes

The lessons build on each other. Read them in order. Each one has explanations, a
worked example, a lab with an automatic check, exercises, a broken script to repair, and
a quiz. Solutions are hidden until you open them.

**How long does it take?** A page takes between one and four hours, with its lab. All of
them together are more than 60 hours, so nobody does this in a week. You do not have to
finish to get something out of it:

| After stage | You can already |
| --- | --- |
| 1 | write small scripts for yourself, with questions, loops and functions |
| 2 | work with files, tables, logs and web services |
| 3 | write scripts that others can rely on: options, tests, clean-up, a job at night |
| 4 | explain what Bash does inside, make scripts fast, and keep them secure |
| 5 | work on many servers, in containers and pipelines, and take over the scripts of others |

A good place for a first stop is the end of stage 1.

**Type the examples, do not copy them.** The file name above an example is a file in the
directory `~/bash`. Save it there and make it executable with `chmod +x NAME`.

The labs are in the repository. Get them once:

```bash
sudo apt install -y git
git clone https://github.com/prasaisushant/learn ~/learn
sudo ln -s ~/learn/labs/programming/bash /labs
```

The last line gives the directory with the labs a short name. Where a page writes
`/labs`, it means this directory.

Everything was run on Ubuntu 26.04 LTS with Bash 5.3. The outputs on the pages are real.
Where an older Bash or another system behaves differently, the page says so.

## When you have finished

You can read the scripts of other people, find the fault in them, and say why it is one.
You write scripts that stop when something is wrong, clean up behind themselves, can be
run twice without damage, and have tests. You know what Bash does between the Enter key
and the first output. And you know when Bash is the wrong tool.

## Primary sources

- [Bash reference manual](https://www.gnu.org/software/bash/manual/bash.html)
- [POSIX: Shell command language](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/V3_chap02.html)
- [ShellCheck wiki](https://www.shellcheck.net/wiki/)
- [Google shell style guide](https://google.github.io/styleguide/shellguide.html)
