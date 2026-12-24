---
title: Containers and pipelines
description: Start scripts of containers, exec and PID 1, clean stopping, waiting for a database, and scripts that run the same way in a pipeline and on your laptop.
sidebar:
  label: Containers and pipelines
  order: 36
---

*Tested on Ubuntu 26.04 LTS with Bash 5.3 and Docker. The parts about GitHub Actions follow its documentation, the pipeline itself was not run for this page. Time: about 90 minutes with the lab.*

```story
"Why does stopping always take exactly ten seconds?" asks Mira. The café's ordering program now runs in a container. At each update, it is stopped, and for ten seconds nothing happens. Then it is gone, and with it the orders of the last minute.
Lena looks at the clock. Ten seconds, to the tenth. "Nothing takes *exactly* ten seconds," she says, "unless somebody is counting."
```

```guess
? `docker stop` sends a signal to the container. What happens after ten seconds without a reaction?
- Docker sends it again
- Docker gives up, the container goes on running
+ Docker sends KILL, and the program dies in the middle of its work
! First TERM ("please finish"), then ten seconds of patience, then KILL. So exactly ten seconds mean: nobody has heard the TERM. In Mira's case, a script stands in the way.
```

## The basics first

### A script opens the door

A **container** is a program with everything that it needs, separated from the rest of the computer. (If this is new: [Linux and containers](/linux/24-containers/).) Often, a little preparation is necessary before the real program can start: check settings, read a password, wait for the database. A Bash script does this, the **entrypoint**.

These are the files. A small "server" that finishes its work when it is told to stop:

```bash title="server.sh"
#!/usr/bin/env bash
# a tiny "server": works until it is told to stop
trap 'echo "server: finishing the last order"; sleep 0.3; echo "server: closed"; exit 0' TERM
echo "server: open, I am PID $$, settings: $*"
while true; do sleep 0.2; done
```

The script in front of it, as Lena wrote it:

```bash title="entry-bad.sh"
#!/usr/bin/env bash
echo "entry: preparing"
/app/server.sh "$@"
```

And the recipe for the image:

```dockerfile title="Dockerfile"
FROM bash:5.3
COPY *.sh /app/
ENTRYPOINT ["/app/entry-bad.sh"]
CMD ["--port", "8080"]
```

`ENTRYPOINT` is the program that always starts. `CMD` contains its arguments, which one can replace at `docker run`.

(If Docker answers `permission denied ... docker.sock`, put `sudo` in front of each `docker` command. Or add yourself to the group `docker`, but know that this group is as powerful as root.)

```bash title="Example run"
docker build -q -t cup .
docker run -d --name cup1 cup
time docker stop cup1
docker logs cup1
docker inspect -f '{{.State.ExitCode}}' cup1
```

```text
cup1
real	0m10.2s
entry: preparing
server: open, I am PID 6, settings: --port 8080
137
```

(We have left out the long numbers that `build` and `run` print.)

There are Mira's ten seconds. The server never says "finishing". 137 is 128 + 9: killed by signal 9, KILL.

### One word makes the difference

```bash title="entry.sh"
#!/usr/bin/env bash
set -euo pipefail
echo "entry: preparing"
exec /app/server.sh "$@"
```

`exec` does not start the server as a child. The script **becomes** the server. Now write `entry.sh` instead of `entry-bad.sh` into the `ENTRYPOINT` line of the Dockerfile, remove the old container (its name is still taken), and do the same again:

```bash title="Example run"
docker rm cup1
docker build -q -t cup .
docker run -d --name cup1 cup
time docker stop cup1
docker logs cup1
docker inspect -f '{{.State.ExitCode}}' cup1
```

```text
cup1
real	0m0.6s
entry: preparing
server: open, I am PID 1, settings: --port 8080
server: finishing the last order
server: closed
0
```

Half a second, the last order is finished, code 0. So the last line of an entrypoint is nearly always `exec "$@"` or `exec program "$@"`.

:::tip[First visit?]
`exec` at the end, and settings from environment variables. For pipelines: put the work into a script that you can also start on your laptop. This much makes you better than most examples on the internet.
:::

## Why this matters

Containers are stopped all the time: at each update, when a server is emptied, when there are too many. If each stop loses orders, you have a fault that nobody finds, because it hides in the normal case.

And pipelines: every change to a program goes through one. Whatever is slow, unclear or unsafe in there affects the whole team, many times a day. Most of their steps are Bash.

## Objectives

After this page you can:

- explain what is special about the process with number 1
- write an entrypoint that checks, prepares and then gets out of the way
- read settings and secrets in containers
- wait for a database without waiting forever
- say how Bash runs in a step of a pipeline, and which protections are missing there
- write pipeline scripts that you can test on your laptop

## Prerequisites

- [Clean up and locks](/programming/bash/19-clean-up-and-signals/), [Processes and subshells](/programming/bash/28-processes/), [Security](/programming/bash/32-security/), [Other shells](/programming/bash/33-portability/)
- To run the examples yourself: Docker

## Mental model

```mermaid
flowchart LR
  D["docker stop"] -->|TERM| P["PID 1"]
  P -->|"it is the script"| X["Script waits for its child, hears nothing"]
  X --> K["After 10 s: KILL for all"]
  P -->|"it is the server (exec)"| S["Server finishes and closes"]
```

Docker talks to exactly one process in the container, number 1. Whoever is number 1 must listen, or hand on what was said.

## In depth

### Why number 1 is different

On each Linux, process 1 has two special rules, and in a container **your** program gets this number:

1. **Signals without a trap do nothing.** Each other process dies from TERM if it has no trap. Process 1 is protected, so that nobody can bring down the system by accident. So a plain `sleep 100` as number 1 ignores TERM.
2. **It must take care of orphans.** If a process ends, somebody must collect its exit code. If the parent is already dead, this is the job of number 1. If it does not do this, dead processes stay in the list, the **zombies**.

```bash title="Example run"
docker run -d --name s1 bash:5.3 bash -c 'sleep 100; true'
docker run -d --name s2 --init bash:5.3 bash -c 'sleep 100; true'
```

| | Stop took | Exit code |
| --- | --- | --- |
| `s1`: Bash is number 1 | 10.2 s | 137 |
| `s2`: with `--init` | 0.2 s | 143 |

`--init` puts a tiny program (`tini`) in front as number 1. It hands signals on and collects zombies. 143 is 128 + 15: ended by TERM.

```scene
title Who hears the TERM?
a cloud 0,0.8 "docker stop" "TERM"
b terminal 50,0.8 "Script" "PID 1"
c server 100,0.8 "Server" "PID 6"
step Docker sends TERM to number 1 only. This is the script. | a>b "TERM" blue | hi b
step The script waits for its child. It has no trap, and as number 1 it is protected. Nothing happens. | | hi b
step The server does not know about anything, and works on. | | hi c
step After 10 seconds, KILL hits everything in the container. The last orders are gone. | a>b "KILL" red | hi b,c
step With `exec`, the server itself sits in the place of the script, and hears the TERM. | a>b "TERM" green | hi b
```

**`--init` does not replace `exec`.** With `--init` and `entry-bad.sh`, the stop is quick (0.2 s), but look at the log:

```text
entry: preparing
server: open, I am PID 8, settings: --port 8080
```

No "finishing", code 143. `tini` tells the script, the script dies, and then the container ends and takes the server with it. Quick, and the orders are still lost.

### If you cannot use `exec`

Sometimes, something must be done **after** the server. Then the script stays, and must hand on the signal:

```bash title="wrapper.sh"
#!/usr/bin/env bash
set -uo pipefail
./server.sh "$@" &
child=$!
trap 'kill -TERM "$child"' TERM INT
wait "$child"; code=$?
while kill -0 "$child" 2> /dev/null; do wait "$child"; code=$?; done
echo "wrapper: writing the last statistics, code $code"
exit "$code"
```

```bash
./wrapper.sh & sleep 0.5; kill -TERM $!; wait $!; echo "code $?"
```

```text title="Example run"
server: open, I am PID 97, settings: 
server: finishing the last order
server: closed
wrapper: writing the last statistics, code 0
code 0
```

You know the parts from the page about cleaning up. `wait` is interrupted by the trap, so it is called again until the child is really gone. This is nine lines for something that `exec` does in one. So first ask whether you really need the "after".

### Brackets or text

There are two ways to write `CMD` and `ENTRYPOINT`:

| In the Dockerfile | What is run |
| --- | --- |
| `CMD ["server", "--port", "80"]` | The program directly |
| `CMD server --port 80` | `/bin/sh -c "server --port 80"` |

With the second form, a shell is in between. Whether it steps aside depends on the shell and the line. With `ENTRYPOINT` as text, `CMD` and the arguments of `docker run` are also ignored. Take the brackets, always.

And `RUN` lines are run by `/bin/sh`, without `pipefail`:

```dockerfile
RUN curl -fsSL https://example.com/tool.tar.gz | tar xz
```

If `curl` fails, the build may go on. Either `SHELL ["/bin/bash", "-euo", "pipefail", "-c"]` before it, or no pipe.

### Settings and secrets

A container gets its settings from the environment. The entrypoint is the door, so check there:

```bash title="settings.sh"
#!/usr/bin/env bash
set -euo pipefail
die() { printf 'entrypoint: %s\n' "$1" >&2; exit 2; }

: "${PORT:=8080}"                                  # default
[[ $PORT =~ ^[0-9]{1,5}$ ]] && (( 10#$PORT >= 1 && 10#$PORT <= 65535 )) || die "PORT is not a port"
[[ -n ${DB_HOST:-} ]] || die "DB_HOST is missing"
export PORT
echo "starting on $PORT with the database on $DB_HOST" >&2
```

```bash
./settings.sh || echo "code $?"
DB_HOST=db PORT=http ./settings.sh || echo "code $?"
DB_HOST=db ./settings.sh
```

```text
entrypoint: DB_HOST is missing
code 2
entrypoint: PORT is not a port
code 2
starting on 8080 with the database on db
```

A container that ends at once with a clear sentence is better than one that starts and answers strangely.

Many images know the agreement `NAME_FILE`: instead of the password itself, the variable contains the path of a file with the password. The platform puts the file there (Docker secrets, Kubernetes). So the password does not appear in `docker inspect`. You will write this in the lab.

### Wait for others, but not forever

The database needs five seconds, your program only one. `sleep 10` is too long on most days, and too short on the bad one. Ask instead:

```bash title="wait-for.sh"
#!/usr/bin/env bash
# wait-for.sh HOST PORT SECONDS
set -uo pipefail
deadline=$(( SECONDS + $3 ))
until timeout 1 bash -c 'exec 3<> "/dev/tcp/$1/$2"' _ "$1" "$2" 2> /dev/null; do
  (( SECONDS < deadline )) || { echo "$1:$2 did not answer within $3 s" >&2; exit 1; }
  sleep 0.2
done
echo "$1:$2 answers"
```

```bash
(sleep 1; exec python3 -m http.server 8096 --bind 127.0.0.1 > /dev/null 2>&1) &
./wait-for.sh 127.0.0.1 8096 10
./wait-for.sh 127.0.0.1 1 1 || echo "code $?"
kill $!
```

```text
127.0.0.1:8096 answers
127.0.0.1:1 did not answer within 1 s
code 1
```

Two limits of this idea. An open port does not mean "ready": a database can accept connections and still be loading. If there is a real question (`pg_isready`), ask that. And also an hour later, the database can disappear for a moment. So the program itself must be able to reconnect. The script only makes the start quieter.

### Is it healthy?

`HEALTHCHECK` in the Dockerfile, or a "probe" in Kubernetes, runs a small command regularly. Its exit code is the answer. The script from [Other shells](/programming/bash/33-portability/) is one. Rules: finish within a second, check only **yourself** (not the database, otherwise all containers restart when it has a cough), and leave nothing behind.

### Bash in a pipeline

A **pipeline** (CI) runs steps at each change: check, test, build, publish. In GitHub Actions, it looks like this:

```yaml title=".github/workflows/test.yml"
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    defaults:
      run:
        shell: bash
    steps:
      - uses: actions/checkout@v7      # fetches the files of the repository
      - run: ./ci/check.sh
      - run: ./ci/test.sh
```

(The other words in it are explained on the page about [tests](/programming/bash/23-testing/#automatically-with-each-push).)

The system writes each `run` into a file and starts a shell with it. **Which** options this shell gets is in the documentation, and it is a trap:

| In the file | Runs |
| --- | --- |
| nothing about `shell` | `bash -e FILE` |
| `shell: bash` | `bash --noprofile --norc -eo pipefail FILE` |

(`--noprofile --norc`: do not read the startup files from the page about [your own commands](/programming/bash/34-own-commands/).)

So without `shell: bash`, `pipefail` is missing. You can try this without any pipeline:

```bash
cat > step <<'END'
./tests-that-fail | tee log.txt
echo "publishing ..."
END
echo "-- default";     bash -e step; echo "code $?"
echo "-- shell: bash"; bash --noprofile --norc -eo pipefail step; echo "code $?"
```

```text
-- default
step: line 1: ./tests-that-fail: No such file or directory
publishing ...
code 0
-- shell: bash
step: line 1: ./tests-that-fail: No such file or directory
code 127
```

The first one publishes a program whose tests have failed. `-u` is missing in both.

### Put the work into scripts

Whoever writes 60 lines of Bash into the YAML file can only test them by pushing, waiting, and reading. Better:

1. The YAML file only says **when** and **where**. Each `run` calls one script from the repository.
2. The script runs the same way on your laptop.
3. What the platform offers in addition is used if it is there, and otherwise left out:

```bash title="ci.sh"
#!/usr/bin/env bash
# ci.sh: the same checks on the laptop and in the pipeline
set -uo pipefail
group()  { [[ -n ${GITHUB_ACTIONS:-} ]] && echo "::group::$1" || echo "=== $1"; }
end()    { [[ -n ${GITHUB_ACTIONS:-} ]] && echo "::endgroup::"; return 0; }
failed() { [[ -n ${GITHUB_ACTIONS:-} ]] && echo "::error title=$1::$1 has failed" || echo "FAILED: $1"; bad+=("$1"); }

bad=()
step() {                       # step NAME COMMAND...
  local name=$1; shift
  group "$name"
  "$@" < /dev/null; local code=$?
  end
  (( code == 0 )) || failed "$name"
}

step "syntax" bash -n server.sh
step "shellcheck" shellcheck server.sh entry.sh entry-bad.sh
step "wait-for gives up" bash -c '! ./wait-for.sh 127.0.0.1 1 0'
step "todo list is empty" test ! -s TODO

echo
echo "${#bad[@]} failed${bad[*]:+: ${bad[*]}}"
(( ${#bad[@]} == 0 ))
```

```bash
echo "write tests" > TODO
./ci.sh; echo "code $?"
echo "-- in the pipeline"
GITHUB_ACTIONS=true ./ci.sh | tail -n 6
```

```text
=== syntax
=== shellcheck
=== wait-for gives up
127.0.0.1:1 did not answer within 0 s
=== todo list is empty
FAILED: todo list is empty

1 failed: todo list is empty
code 1
-- in the pipeline
127.0.0.1:1 did not answer within 0 s
::endgroup::
::group::todo list is empty
::endgroup::
::error title=todo list is empty::todo list is empty has failed

1 failed: todo list is empty
```

It runs **all** steps, also after a failed one, and says at the end what is wrong. Otherwise, you repair one thing, wait five minutes, and see the next one.

`::group::` and `::error::` are lines that GitHub Actions understands: it folds the lines of a group, and shows errors at the top of the page.

### Hand values to the next step

Each step is a new shell. Variables are gone after it. So one writes them into files whose names the platform hands over:

```scene
title How a value gets from step 1 to step 2
a gear 0,0 "Step 1" "a shell"
b gear 0,1.8 "Step 2" "a new shell"
c file 55,0.9 "GITHUB_OUTPUT" "a file"
d server 100,0.9 "The runner" "starts the steps"
step Step 1 has calculated a version. It could `export` it, but when the shell ends, the variable dies with it. | a>b "export: lost" red | hi a
step So it appends a line to the file whose name is in `$GITHUB_OUTPUT`. | a>c "version=1.4.0" green | hi a,c
step The runner reads the file after the step. | c>d "read" blue | hi c,d
step It hands the value to the next step. | d>b "1.4.0" green | hi d,b
```

| Write into | Available as |
| --- | --- |
| `echo "version=1.4.0" >> "$GITHUB_OUTPUT"` | an output of this step, for other steps and jobs |
| `echo "MODE=test" >> "$GITHUB_ENV"` | an environment variable of all later steps |
| `echo "### Done" >> "$GITHUB_STEP_SUMMARY"` | text (Markdown) on the page of the run |

If the value comes from outside, a line break in it could add a **second** variable. So check it before, as at each door. And text from strangers (titles, branch names) never goes with `${{ }}` into the text of a script, but over `env:`. This was the exercise on the [security page](/programming/bash/32-security/).

**Foreign code in your pipeline.** A pull request from a stranger may change **everything** in the repository, also `ci/test.sh`. Your pipeline then runs the script of the stranger. So:

- Runs for foreign pull requests get **no secrets**, and only the right to read. (GitHub does this by itself for the event `pull_request` from a fork. Do not switch it off, and do not use `pull_request_target` to get around it.)
- Publishing is a job of its own, in a workflow that starts only on the protected main branch, after a person has read the change. Only this job has the key.

Secrets are hidden in the log if they appear there in exactly the same form. For a value that is created during the run: `echo "::add-mask::$token"` before it is used for the first time.

### What makes pipelines fast and reliable

- **Fixed versions** of tools and images. `latest` means: it fails one day without a change of yours.
- **Fail early:** the check of ten seconds before the test of ten minutes.
- **Repeat only what may be repeated.** Downloads with `curl --retry 3`. A test that "sometimes" fails is not repeated but repaired, because it says something about your program.
- **A limit in time** for each job (`timeout-minutes`), otherwise a hanging step costs hours.
- **A release may run twice.** `git commit` ends with 1 if there is nothing to commit, and `git tag v1.4.0` refuses a tag that exists. So ask first. (The tags must be there. In a pipeline, this needs `fetch-depth: 0`.)

  ```bash title="release.sh"
  #!/usr/bin/env bash
  # release.sh VERSION: commit and tag. May run twice
  set -euo pipefail
  tag=v$1
  git add -A
  git diff --cached --quiet || git commit -q -m "release $1"
  if old=$(git rev-parse -q --verify "refs/tags/$tag^{commit}"); then
    [[ $old == "$(git rev-parse HEAD)" ]] || { echo "$tag is another commit" >&2; exit 1; }
    echo "$tag is there already, nothing to do"
  else
    git tag "$tag"
    echo "$tag created"
  fi
  ```

  `git add` comes first, because `git diff` does not see **new** files. `git diff --cached --quiet` means "is there nothing to commit?". And `git rev-parse -q --verify` prints the commit of a tag, or fails if there is no such tag. So there are three cases: no tag yet, create it. The same commit, the work is done. Another commit, stop. Never move a tag that others have already used.

  ```bash
  mkdir rel; cd rel; git init -q
  git config user.name Lena; git config user.email lena@cup.example
  echo "first" > CHANGELOG
  ../release.sh 1.4.0; ../release.sh 1.4.0
  echo "more" >> CHANGELOG; ../release.sh 1.4.0; echo "code $?"; cd ..
  ```

  ```text
  v1.4.0 created
  v1.4.0 is there already, nothing to do
  v1.4.0 is another commit
  code 1
  ```
- **Clean up** what was started, with a trap, because on your own runners the next run finds the remains.

## Worked example

**Problem:** compute the version number of a build, in one script for laptop and pipeline. If the commit has a tag `v1.4.0`, then `1.4.0`. Otherwise `1.4.0-dev.3.gabc1234` (3 commits after the last tag). It goes to standard output, and in the pipeline to `$GITHUB_OUTPUT` as well.

1. **What does Git know?** `git describe --tags --long` prints `v1.4.0-3-gabc1234`: last tag, commits since then, `g` and the short name of the commit.
2. **Take it apart with a pattern,** and stop if it looks different. In pipelines, the repository is often fetched without tags (a **shallow clone**), and then `git describe` fails. This is the most frequent reason, so say it.

   ```bash title="version.sh"
   #!/usr/bin/env bash
   set -euo pipefail
   text=$(git describe --tags --long --match 'v[0-9]*' 2> /dev/null) || {
     echo "version: no tag found. In a pipeline, fetch the history (fetch-depth: 0)" >&2; exit 1; }
   [[ $text =~ ^v([0-9]+\.[0-9]+\.[0-9]+)-([0-9]+)-(g[0-9a-f]+)$ ]] || {
     printf 'version: cannot read %q\n' "$text" >&2; exit 1; }
   if (( BASH_REMATCH[2] == 0 )); then
     version=${BASH_REMATCH[1]}
   else
     version=${BASH_REMATCH[1]}-dev.${BASH_REMATCH[2]}.${BASH_REMATCH[3]}
   fi
   echo "$version"
   if [[ -n ${GITHUB_OUTPUT:-} ]]; then echo "version=$version" >> "$GITHUB_OUTPUT"; fi
   ```

3. **Try it** in a new repository:

   ```bash
   mkdir demo && cd demo && git init -q . && git config user.name Lena && git config user.email lena@example.com
   git commit -q --allow-empty -m one
   ../version.sh || echo "code $?"
   git tag v1.4.0; ../version.sh
   git commit -q --allow-empty -m two
   GITHUB_OUTPUT=out.txt ../version.sh | sed 's/g[0-9a-f]*$/gXXXXXXX/'
   sed 's/g[0-9a-f]*$/gXXXXXXX/' out.txt
   ```

   ```text
   version: no tag found. In a pipeline, fetch the history (fetch-depth: 0)
   code 1
   1.4.0
   1.4.0-dev.1.gXXXXXXX
   version=1.4.0-dev.1.gXXXXXXX
   ```

   The message names the cure. In the workflow file, it looks like this:

   ```yaml
   - uses: actions/checkout@v7
     with:
       fetch-depth: 0      # the whole history, with all tags
   ```

4. `if ... fi` at the end and not `[[ ... ]] && echo`: otherwise, the script would end with code 1 on the laptop, where the variable is missing.

## Demo lab

Files are in
[`labs/programming/bash/36-containers-and-pipelines`](https://github.com/prasaisushant/learn/tree/main/labs/programming/bash/36-containers-and-pipelines). There are also the server and the Dockerfile from above, with the good `entry.sh`. If you want to see the ten seconds yourself, write `entry-bad.sh` into its `ENTRYPOINT` line.

Write `~/bash/entrypoint.sh` for the café's program `cup-server`:

1. `PORT`: 8080 if it is missing, otherwise a number from 1 to 65535. It is exported.
2. `DB_PASSWORD_FILE`: if set, read the password from this file, export it as `DB_PASSWORD`, and remove `DB_PASSWORD_FILE` from the environment. Both set, or not readable: error.
3. Each wrong setting: code 2, exactly one line on the error channel.
4. `WAIT_FOR=host:port`: if set, wait until something answers there, at most `WAIT_SECONDS` (default 30), then code 1.
5. Without arguments, or if the first one begins with `-`: start `cup-server` with these arguments. Otherwise start what was given, such as `bash` for a look into the container.
6. The program takes the place of the script. Nothing but the program writes to the standard output.
7. Check it: `bash /labs/36-containers-and-pipelines/check.sh ~/bash/entrypoint.sh`. (Docker is not needed.) Expected: `8 of 8 correct`.

<details>
<summary>Solution</summary>

```bash title="entrypoint.sh"
#!/usr/bin/env bash
set -euo pipefail
die() { local code=$1; shift; printf 'entrypoint: %s\n' "$*" >&2; exit "$code"; }
is_number() { [[ $1 =~ ^[0-9]{1,5}$ ]]; }

PORT=${PORT:-8080}
is_number "$PORT" && (( 10#$PORT >= 1 && 10#$PORT <= 65535 )) || die 2 "PORT must be 1 to 65535"
export PORT

if [[ -n ${DB_PASSWORD_FILE:-} ]]; then
  [[ -z ${DB_PASSWORD:-} ]] || die 2 "set DB_PASSWORD or DB_PASSWORD_FILE, not both"
  [[ -f $DB_PASSWORD_FILE && -r $DB_PASSWORD_FILE ]] || die 2 "cannot read DB_PASSWORD_FILE"
  DB_PASSWORD=$(< "$DB_PASSWORD_FILE")
  export DB_PASSWORD
  unset DB_PASSWORD_FILE
fi

if [[ -n ${WAIT_FOR:-} ]]; then
  host=${WAIT_FOR%:*} port=${WAIT_FOR##*:} seconds=${WAIT_SECONDS:-30}
  is_number "$port" && is_number "$seconds" || die 2 "WAIT_FOR is host:port, WAIT_SECONDS a number"
  deadline=$(( SECONDS + 10#$seconds ))
  until timeout 1 bash -c 'exec 3<> "/dev/tcp/$1/$2"' _ "$host" "$port" 2> /dev/null; do
    (( SECONDS < deadline )) || die 1 "$WAIT_FOR did not answer within $seconds s"
    sleep 0.2
  done
fi

if (( $# == 0 )) || [[ $1 == -* ]]; then
  set -- cup-server "$@"
fi
exec "$@"
```

Why the question `(( $# == 0 ))`? Without a command, `exec "$@"` becomes a bare `exec`. This does nothing at all, and is successful. The container would end at once, with code 0 and without a word. So give a default, as here, or stop with a message.

`set -- cup-server "$@"` puts the name of the program in front of the arguments. So there is only one `exec`. Many official images do it exactly like this. Look for `docker-entrypoint.sh` in the repository of a database that you use.

</details>

## Exercises

**Recall**

1. What does `docker stop` do, in which order?
2. What are the two special rules for process 1?
3. How does GitHub Actions start a `run` step if nothing is said about the shell?

**Apply**

4. Write the shortest useful entrypoint: it creates `/data/logs` and then starts whatever was given.
5. Rewrite `CMD python3 app.py --port $PORT`, so that the variable is still replaced, and Python becomes number 1.
6. Write a step that sets the output `count` to the number of `.sh` files.

**Troubleshoot**

7. A container ends with code 137, although nobody has stopped it. Two possible reasons?
8. A step sets `export VERSION=1.2`. In the next step, `$VERSION` is empty.
9. A script works on the laptop. In the pipeline: `Permission denied`. What is the most likely reason?

**Design**

10. An entrypoint runs the changes of the database schema before each start. There are five containers. What can go wrong?
11. Your pipeline runs for 25 minutes. Where do you begin?
12. Should the entrypoint be a Bash script at all?

<details>
<summary>Solutions</summary>

1. TERM to process 1, wait for up to 10 seconds, then KILL.
2. Signals without a trap have no effect on it, and it must collect the exit codes of orphans.
3. `bash -e FILE`, so without `pipefail`.
4. ```bash title="entry-short.sh" norun
   #!/usr/bin/env bash
   set -euo pipefail
   mkdir -p /data/logs
   exec "$@"
   ```
5. `CMD ["sh", "-c", "exec python3 app.py --port \"$PORT\""]`. Better: the program reads `PORT` itself.
6. ```bash
   export GITHUB_OUTPUT=out.txt      # only for the test on the laptop
   shopt -s nullglob; files=(*.sh)
   echo "count=${#files[@]}" >> "$GITHUB_OUTPUT"; cat out.txt
   ```

   ```text
   count=9
   ```

   (Your number is another one: it depends on how many scripts are in the directory.)
7. The memory limit: the kernel has killed it (`docker inspect` shows `OOMKilled: true`). Or somebody or something sent KILL, for example Kubernetes after a failed health check and the time for stopping.
8. Each step is a new process. `echo "VERSION=1.2" >> "$GITHUB_ENV"`.
9. The file has no right to be executed in Git: `git update-index --chmod=+x script.sh`, commit. (Or call it with `bash script.sh`.)
10. All five start at the same time and change the same tables. Either the tool has a lock in the database, or the change is a step of its own that runs once before the update.
11. Measure: which step takes how long? Then run things side by side, keep downloaded packages (cache), and move slow, rarely useful tests into a nightly run.
12. If it only starts the program: no, leave it out. Very small images ("distroless") do not even have a shell. For small preparations, it is right. If it grows beyond 50 lines, the program should do this itself.

</details>

## Break-fix scenario

Time limit: 15 minutes. `broken.sh` is an entrypoint. The container starts, but `docker stop` takes 10 seconds, and arguments with spaces arrive broken.

```bash title="broken.sh"
#!/usr/bin/env bash
sleep 1   # the database needs a moment
echo "Password is $DB_PASSWORD"
CMD="./server.sh $@"
$CMD | tee -a server.log
```

**What Lena reports:** "I put `exec` in front of `$CMD`, and nothing changed!"

<details>
<summary>Solution</summary>

1. **The pipe.** In a pipeline, each part runs in a process of its own. `exec` then replaces only this copy, and the script stays number 1. Output belongs to the standard output, the platform collects it. If a file is necessary: `exec > >(tee -a server.log)` before, and then `exec` the server.
2. **A command in a text variable** loses the borders of the arguments.
3. **`sleep 1`** instead of asking.
4. **The password is in the log.**

```bash title="fixed.sh"
#!/usr/bin/env bash
set -euo pipefail
[[ -n ${DB_PASSWORD:-} ]] || { echo "entrypoint: DB_PASSWORD is missing" >&2; exit 2; }
exec ./server.sh "$@"
```

```bash
DB_PASSWORD=x ./fixed.sh "two words" & pid=$!
sleep 0.5; kill -TERM "$pid"; wait "$pid"; echo "code $?" 
```

```text varies
server: open, I am PID 318, settings: two words
server: finishing the last order
server: closed
code 0
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Type the word that lets a script be replaced by the program that it starts.
= exec
! The program keeps the process number of the script.

? `docker stop` always takes 10 seconds. What does this mean?
- The network is slow
+ Nobody reacts to TERM, and KILL comes
- This is normal
! Often a script without `exec` is process 1.

? What does exit code 137 mean?
- 137 errors
+ Killed by signal 9
- Program not found
! 128 + 9. Often the memory limit.

? What happens to process 1 without a trap when it gets TERM?
- It ends
+ Nothing
- It starts again
! The kernel protects number 1.

? Does `--init` replace the `exec` in the entrypoint?
- Yes, completely
+ No, the script dies, and the server gets no TERM
- Only on Ubuntu
! The stop is quick, but the server cannot finish its work.

? Which form of `CMD` do you take?
+ `CMD ["server", "--port", "80"]`
- `CMD server --port 80`
- It makes no difference
! Without a shell in between.

? How do you wait for a database?
- `sleep 30`
+ Ask again and again, with a limit in time
- Restart until it works
! And the program should also be able to reconnect later.

? Without `shell: bash`, a step in GitHub Actions runs without ...
- `-e`
+ `pipefail`
- Bash
! `failing-test | tee log` then counts as a success.

? Type the variable that contains the file for the outputs of a step.
= GITHUB_OUTPUT
= $GITHUB_OUTPUT
! `echo "name=value" >> "$GITHUB_OUTPUT"`.

? Where does the main work of a pipeline belong?
- Into long `run` blocks in the YAML file
+ Into scripts in the repository
- Onto the build server
! Then you can test it on your laptop.
```

## Common mistakes

- **`exec` in the middle.** Nothing after it runs, traps of the script included.
- **Configuration at build time.** An image should be the same for test and production. Only the environment differs.
- **Line endings from Windows** in the entrypoint: `env: 'bash\r': No such file or directory`. Because of the invisible `\r` at the end of the first line, `env` looks for a program `bash\r`. (With `#!/bin/bash`, the message is even stranger: `exec /app/entry.sh: no such file or directory`, although the file is there.)
- **The script needs Bash, the image has none.** The same error message, another reason.
- **`set -x` in a pipeline** that has secrets.

## In production

- **More than 10 seconds in Docker:** `docker stop -t 90 NAME`, or `--stop-timeout 90` at `docker run`, or `stop_grace_period: 90s` in Compose. Take more than your longest job needs.
- **`docker exec NAME COMMAND`** gives back the exit code of the command. So a script can ask with `if`. In scripts and in `cron`, leave out `-it`: there is no terminal, and Docker stops with an error.
- **Kubernetes** gives 30 seconds instead of 10 (`terminationGracePeriodSeconds`), and has `preStop` for something that should run before the TERM.
- **Load balancers** often need a few seconds to notice that a container is going away. So many servers wait shortly after TERM before they close the door.
- **GitLab CI** runs the lines of `script:` in one shell, with other variables. If your work is in scripts, only the few lines of YAML differ.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Go: context](/programming/go/23-context/) | The server itself catches TERM, stops accepting, and finishes the open requests |
| [Python: other programs](/programming/python/23-other-programs/) | `os.execvp` is the `exec` of Bash |

## Oral questions

1. *Why does the last line of an entrypoint begin with `exec`?* Strong answer: PID 1, signals, clean end, exit code. ([One word](#one-word-makes-the-difference))
2. *What is special about PID 1?* Strong answer: protection from signals, orphans and zombies, `--init`. ([Why number 1 is different](#why-number-1-is-different))
3. *How do you hand a password to a container?* Strong answer: file through the platform, `_FILE`, not in the image, not in the log. ([Settings and secrets](#settings-and-secrets))
4. *Which protections are missing in a pipeline step?* Strong answer: `pipefail`, `-u`, and `shell: bash`. ([Bash in a pipeline](#bash-in-a-pipeline))
5. *How do you build a pipeline that one can test locally?* Strong answer: scripts in the repository, platform features optional. ([Put the work into scripts](#put-the-work-into-scripts))

## Cheat sheet

| Task | How |
| --- | --- |
| End of an entrypoint | `exec "$@"` |
| Program and default arguments | `ENTRYPOINT ["/entry.sh"]`, `CMD ["server"]` |
| Default for a setting | `: "${PORT:=8080}"; export PORT` |
| Wait for a port | `until timeout 1 bash -c 'exec 3<> "/dev/tcp/$1/$2"' _ h p; do sleep 0.2; done`, with a limit |
| Small init | `docker run --init` |
| Look inside | `docker run --rm -it --entrypoint bash image` |
| Stop, codes | TERM: 143, KILL: 137 |
| Safe step | `shell: bash` |
| Output, variable | `>> "$GITHUB_OUTPUT"`, `>> "$GITHUB_ENV"` |
| Fold the log | `::group::name`, `::endgroup::` |
| Hide a value | `echo "::add-mask::$x"` |

## Primary sources

- [Dockerfile reference: ENTRYPOINT](https://docs.docker.com/reference/dockerfile/#entrypoint)
- [GitHub Actions: workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax) and [workflow commands](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-commands)
- `man 2 kill` (the part about process 1), [tini](https://github.com/krallin/tini)

```next
The container stops cleanly, and the pipeline is green. "Then we can publish the new version," says Lena. It is Friday, twenty to five.
Omar puts his coat back on the hook. "Show me first how you come back," he says.
/programming/bash/37-releases/ | Releases and the way back
```
