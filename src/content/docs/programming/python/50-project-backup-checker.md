---
title: "Project: backup checker"
description: A tool that notices what has not happened. Expectations in a file, a judge without side effects, a full set of tests, exit codes, and somebody who watches the watchman.
sidebar:
  label: "Project: backup checker"
  order: 50
---

*Tested with Python 3.14.6 and pytest 9 on Linux. Time: about two evenings.*

```story
A disk in the market branch is broken. "No problem," says Sam. "There is a backup every night."
There is. The directory is full of files, one for each day, neatly named. Lena opens the newest one. It is 20 bytes long. So is the one from yesterday. And the one before.
Eleven days ago, somebody changed the password of the database. Since then, the program has been packing nothing, every night, punctually, without an error.
"All lamps were green," says Sam quietly.
"Which lamp should have been red?" asks Lena.
```

```guess
? A backup consists of the command `pg_dump cafe | gzip > cafe.sql.gz`. The password is wrong. Which exit code does the shell return?
- 1, since pg_dump has failed
+ 0. And there is a file, 20 bytes long
- None, the line does not end
! Only the last program in the pipe counts, and `gzip` has perfectly packed nothing. That is precisely how the eleven files came about. `set -o pipefail` in Bash would have helped.
```

## What you build

```mermaid
flowchart LR
  C["backups.toml<br/>what should be there"] --> J
  D["Directories<br/>what is there"] --> J["judge.py<br/>decides"]
  T["The clock"] --> J
  J --> O["Text, JSON"]
  J --> X["Exit code<br/>0 1 2"]
  J --> M["Metrics"]
```

The most important thing is the first box. A tool that only looks at what is there can never notice that something is **missing**. Somebody must have written down what is expected.

```cards
file | From lesson 24 | Settings in TOML, checked strictly
terminal | From lesson 22 | Options and exit codes
star | From lesson 18 | Tests with pytest, a clock from outside
clock | From lesson 21 | Running unattended, saying clearly what is wrong
```

:::tip[How to work]
This project is written **tests first**. So with each step, look at the test, then write the code, and only then compare. That is how you learn the difference between "it works" and "it does what was promised".
:::

## Prerequisites

- [Testing](/programming/python/18-testing/), [Files and paths](/programming/python/09-files-and-paths/)
- [Command-line tools](/programming/python/22-command-line-tools/), [Data formats](/programming/python/24-data-formats/)
- An [environment](/programming/python/17-environments/) with `pytest`
- [Regular expressions](/programming/python/56-regular-expressions/), for the search patterns

## Step 0: what can be wrong with a backup?

Do not write any code yet. Make a list, and ask others too. Here is ours:

| What happens | How do you notice it? |
| --- | --- |
| No file at all | Nothing fits the pattern |
| The program has not been running for days | The newest file is too old |
| It is empty, or nearly | Smaller than a minimum |
| Half of the data is missing | Much smaller than the ones before |
| It broke off in the middle | The packed file cannot be read to its end |
| It is still running | It is called `.part`, or there is a `.part` file beside it |
| The disk was not mounted | The **directory** is missing |

And one that no tool finds by looking: **the file is perfect, but nobody can restore it.** We come back to that at the end.

## Step 1: what is expected

Make the package first. All commands on this page run in `~/python`, the directory above it:

```bash norun
cd ~/python
mkdir -p backupcheck tests
touch backupcheck/__init__.py
```

**The task:** read `backups.toml`. Any mistake in it must be noticed at the start, with all problems at once. A misspelled `max_age_hour` that is silently ignored would be the next eleven days.

```bash
cat > backups.toml <<'END'
[[backup]]
name = "cafe-db"
directory = "store/db"
pattern = "cafe-*.sql.gz"
max_age_hours = 26
min_bytes = 1000
max_shrink = 0.5

[[backup]]
name = "photos"
directory = "store/photos"
pattern = "photos-*.tar"
max_age_hours = 170
END
```

Why 26 hours, and not 24? The backup starts every night at 2:00, but takes 40 minutes one day, and 70 the next. With 24, there would be an alarm every few days, and after two weeks nobody would look any more. For this, the time must be in the name of the file (`cafe-2027-03-12T02-40.sql.gz`). In our practice files, there is only the **date**, and then the age counts from midnight. In this case, allow 28 hours, or let the check run in the morning, well after the backup. We do the second.

```python title="backupcheck/config.py"
"""What should be there."""

import tomllib
from dataclasses import MISSING, dataclass, fields


class ConfigError(Exception):
    """The settings are wrong. The text names all problems."""


@dataclass(frozen=True)
class Expected:
    name: str
    directory: str
    pattern: str
    max_age_hours: float
    min_bytes: int = 1
    max_shrink: float = 1.0


KINDS = {"name": str, "directory": str, "pattern": str, "max_age_hours": (int, float), "min_bytes": int, "max_shrink": (int, float)}


RANGES = {"max_age_hours": (0.1, 87_600), "min_bytes": (0, 1e15), "max_shrink": (0, 1)}


def load(text):
    """Return a list of Expected."""
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise ConfigError(f"not valid TOML: {error}") from None
    problems = [f"unknown section {key!r}" for key in data if key != "backup"]
    entries = data.get("backup", [])
    if not isinstance(entries, list) or not entries:
        raise ConfigError("there is no [[backup]] at all")
    result = []
    for number, entry in enumerate(entries, 1):
        if not isinstance(entry, dict):
            problems.append(f"backup {number} is not a section")
            continue
        where = f"backup {entry.get('name', number)}"
        problems += [f"{where}: unknown setting {key!r}" for key in entry if key not in KINDS]
        problems += [f"{where}: {field.name} is missing" for field in fields(Expected) if field.default is MISSING and field.name not in entry]
        for key, kind in KINDS.items():
            if key in entry and (not isinstance(entry[key], kind) or isinstance(entry[key], bool)):
                problems.append(f"{where}: {key} has the wrong type")
            elif key in entry and key in RANGES and not RANGES[key][0] <= entry[key] <= RANGES[key][1]:
                problems.append(f"{where}: {key} must be between {RANGES[key][0]:g} and {RANGES[key][1]:g}")
        if not problems:
            result.append(Expected(**entry))
    names = [one.name for one in result]
    problems += [f"the name {name!r} is used twice" for name in sorted(set(names)) if names.count(name) > 1]
    if problems:
        raise ConfigError("; ".join(problems))
    return result
```

```python title="try_config.py"
from pathlib import Path

from backupcheck.config import ConfigError, load

print(*load(Path("backups.toml").read_text()), sep="\n")
try:
    load('[[backup]]\nname = "db"\npattern = "*"\nmax_age_hour = 26\ndirectory = 7\nmax_shrink = 50')
except ConfigError as error:
    print("error:", *str(error).split("; "), sep="\n  ")
```

```text
Expected(name='cafe-db', directory='store/db', pattern='cafe-*.sql.gz', max_age_hours=26, min_bytes=1000, max_shrink=0.5)
Expected(name='photos', directory='store/photos', pattern='photos-*.tar', max_age_hours=170, min_bytes=1, max_shrink=1.0)
error:
  backup db: unknown setting 'max_age_hour'
  backup db: max_age_hours is missing
  backup db: directory has the wrong type
  backup db: max_shrink must be between 0 and 1
```

**`MISSING`** is the sign with which a data class says "this field has no default". So `field.default is MISSING` finds the settings that must be in the file.

**`RANGES`** catches values that have the right type, and make no sense. Somebody who writes `max_shrink = 50` means 50 percent. Without the check, the comparison would silently be switched off forever.

Two details: `isinstance(True, int)` is `True` in Python, so `bool` is excluded separately. And **no `[[backup]]` at all** is an error, not "everything is fine, nothing to check". This is the empty file from the story, in another place.

## Step 2: the judge

**The task:** a function `judge(expected, files, now)` that says what is wrong. It touches **neither** the disk nor the clock. It gets a list of files, and a time. So each case of step 0 becomes a test of two lines.

Write the tests first:

```python title="tests/test_judge.py"
from datetime import UTC, datetime, timedelta

import pytest

from backupcheck.config import Expected
from backupcheck.judge import CRITICAL, OK, WARNING, Found, judge

NOW = datetime(2027, 3, 12, 8, 0, tzinfo=UTC)
DB = Expected("db", "/backup", "db-*.gz", max_age_hours=26, min_bytes=1000, max_shrink=0.5)


def file(hours_ago, size=5000, name=None):
    return Found(name or f"db-{hours_ago}.gz", size, NOW - timedelta(hours=hours_ago))


def test_all_good():
    result = judge(DB, [file(30), file(6), file(54)], NOW)
    assert (result.level, result.problems) == (OK, [])
    assert result.newest.name == "db-6.gz"


@pytest.mark.parametrize(
    "files, level, word",
    [
        ([], CRITICAL, "no file"),
        (None, CRITICAL, "directory"),
        ([file(26.1)], CRITICAL, "26 hours old"),
        ([file(6, size=20)], CRITICAL, "only 20 bytes"),
        ([file(6, 2000), file(30), file(54), file(78)], WARNING, "60 % smaller"),
        ([file(-3)], WARNING, "future"),
    ],
)
def test_problems(files, level, word):
    result = judge(DB, files, NOW)
    assert result.level == level
    assert word in " ".join(result.problems)


def test_exactly_at_the_limit_is_fine():
    assert judge(DB, [file(26, size=1000)], NOW).level == OK


def test_worst_level_wins_and_nothing_is_hidden():
    result = judge(DB, [file(50, 20), file(74), file(98), file(122)], NOW)
    assert result.level == CRITICAL
    assert len(result.problems) == 3
```

Without `judge.py`, all of them fail. Now it is your turn, then compare:

```python title="backupcheck/judge.py"
"""Decide whether backups are good. No disk, no clock, no output."""

import statistics
from dataclasses import dataclass, field
from datetime import datetime, timedelta

OK, WARNING, CRITICAL = 0, 1, 2


@dataclass(frozen=True)
class Found:
    name: str
    size: int
    time: datetime


@dataclass
class Result:
    name: str
    level: int = OK
    problems: list = field(default_factory=list)
    newest: Found | None = None

    def add(self, level, problem):
        self.level = max(self.level, level)
        self.problems.append(problem)


def judge(expected, files, now):
    """`files` is None if the directory could not be read."""
    result = Result(expected.name)
    if files is None:
        result.add(CRITICAL, f"the directory {expected.directory} cannot be read")
        return result
    if not files:
        result.add(CRITICAL, f"no file fits {expected.pattern} in {expected.directory}")
        return result

    newest, *older = sorted(files, key=lambda one: (one.time, one.name), reverse=True)
    result.newest = newest
    age = now - newest.time
    if age > timedelta(hours=expected.max_age_hours):
        hours = age.total_seconds() / 3600
        result.add(CRITICAL, f"{newest.name} is {hours:.0f} hours old, {expected.max_age_hours:g} are allowed")
    elif age < timedelta(hours=-1):
        result.add(WARNING, f"{newest.name} comes from the future. Is the clock wrong?")
    if newest.size < expected.min_bytes:
        result.add(CRITICAL, f"{newest.name} has only {newest.size} bytes, at least {expected.min_bytes} are expected")
    if len(older) >= 3:
        usual = statistics.median(one.size for one in older[:7])
        if newest.size < usual * (1 - expected.max_shrink):
            result.add(WARNING, f"{newest.name} is {1 - newest.size / usual:.0%} smaller than usual".replace("%", " %"))
    return result
```

```bash
python3 -m pytest -q tests
```

```text title="Example run"
.........                                                                [100%]
9 passed in 0.05s
```

- **The median** of the last seven, and not the average: one single broken file of 20 bytes would pull the average down, and hide the next one.
- **`>` and not `>=`.** The test "exactly at the limit" has decided it. Without this test, it would have been a coincidence.
- **All problems, not only the first one.** "Too old" *and* "20 bytes" is a different story than "too old".

## Step 3: look at the disk

**The task:** `find(expected)` returns a list of `Found`, or `None`. And a check whether the newest file can really be unpacked.

One question first: *how old is a file?* The obvious answer is the time of the last change, `st_mtime`. But if somebody copies the backups to a new disk with `cp`, all of them are from today, and your tool is satisfied for weeks. If there is a date in the name, this is more honest. So: first the name, otherwise the disk.

```python title="backupcheck/disk.py"
"""Find backups on the disk, and test whether they can be read."""

import gzip
import re
import tarfile
import zlib
from datetime import UTC, datetime
from pathlib import Path

from .judge import Found

DATE = re.compile(r"(20\d\d)-?([01]\d)-?([0-3]\d)(?:[T_-]?([0-2]\d)[-:]?([0-5]\d))?")


def time_of(name, changed):
    """Read the time from the name, for example cafe-2027-03-12T02-00.gz. Otherwise take that of the file."""
    if found := DATE.search(name):
        try:
            return datetime(*(int(part) for part in found.groups(default=0)), tzinfo=UTC)
        except ValueError:
            pass
    return datetime.fromtimestamp(changed, UTC)


def find(expected):
    """Return all files that fit, or None if the directory cannot be read."""
    directory, result = Path(expected.directory), []
    try:
        names = {path.name for path in directory.iterdir()}
    except OSError:
        return None
    for path in directory.glob(expected.pattern):
        if path.name.endswith((".part", ".tmp")) or path.name + ".part" in names or not path.is_file():
            continue
        status = path.stat()
        result.append(Found(path.name, status.st_size, time_of(path.name, status.st_mtime)))
    return result


def damage(path):
    """Read a packed file to its end. Return what is wrong with it, or None."""
    try:
        if path.name.endswith((".gz", ".tgz")):
            with gzip.open(path) as file:
                while file.read(1 << 20):
                    pass
        if path.name.endswith((".tar", ".tar.gz", ".tgz")):
            with tarfile.open(path) as archive:
                for _ in archive:
                    pass
    except (OSError, EOFError, zlib.error, tarfile.TarError) as error:
        return f"{path.name} is damaged: {error}"
    return None
```

- **`DATE`**, piece by piece: a year `20..`, a month, and a day, with or without a minus sign between them (`-?`). After that comes a part that may be missing completely, `(?:...)?`: perhaps a `T`, `_` or `-`, then hour and minute. `groups(default=0)` gives all groups, and a 0 for each one that was missing. So without a time, it is midnight.
- **The time in the name is read as UTC.** So the backup script must write it with `date -u`. Otherwise, a fresh backup from Berlin comes "from the future", and one from New York looks hours too old.
- **`X` does not count while there is an `X.part`.** Many programs write into `cafe.sql.gz.part`, and rename it at the end. If both exist, somebody is just writing `cafe.sql.gz` anew.
- **`damage` only knows `.gz`, `.tgz` and `.tar`.** For all other formats, such as `.zst`, `.xz` or `.dump`, it says nothing, although it has tested nothing! If you use one of them, add its test, for example `zstd --test FILE`, or `pg_restore --list FILE`, with [`subprocess`](/programming/python/23-other-programs/).
- **`directory.glob` on a missing directory returns nothing,** without an error. That would be "no file" instead of "directory missing": a different cause, another person who must get up. That is why `iterdir` comes first.
- **`1 << 20`** is 1 MB (1 shifted by 20 places). In pieces, so that a backup of 80 GB does not land in memory.
- At the end of each `.gz`, there is a checksum of the content. `gzip` compares it when it reaches the end. So reading to the end is a real test.
- **A `.tar.gz` is tested twice:** first the wrapping, then the archive in it. `tarfile` alone is not enough: it stops at the end mark of the archive, never reaches the checksum behind it, and calls a file with damaged contents good.
- A plain `.tar` has no checksum of its contents at all. There, only the structure is tested, so that a cut-off file is found, but not a changed byte. That is one more reason to pack backups.

## Step 4: put it together

```python title="backupcheck/__main__.py"
"""python3 -m backupcheck backups.toml"""

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

from .config import ConfigError, load
from .disk import damage, find
from .judge import CRITICAL, judge

WORDS = ("OK", "WARNING", "CRITICAL")
UNKNOWN = 3


def check(expected, now, deep):
    result = judge(expected, find(expected), now)
    if deep and result.newest and (problem := damage(Path(expected.directory, result.newest.name))):
        result.add(CRITICAL, problem)
    return result


def as_text(results):
    for one in results:
        newest = f"{one.newest.name}, {one.newest.size:,} bytes" if one.newest else "nothing"
        yield f"{WORDS[one.level]:<9} {one.name}: {'; '.join(one.problems) or newest}"


def as_metrics(results, now):
    yield "# HELP backup_level 0 is good, 1 a warning, 2 critical."
    yield "# TYPE backup_level gauge"
    yield from (f'backup_level{{name="{one.name}"}} {one.level}' for one in results)
    yield "# HELP backup_newest_timestamp_seconds Time of the newest backup."
    yield "# TYPE backup_newest_timestamp_seconds gauge"
    yield from (f'backup_newest_timestamp_seconds{{name="{one.name}"}} {one.newest.time.timestamp():.0f}' for one in results if one.newest)
    yield "# HELP backup_check_timestamp_seconds When this check has run."
    yield "# TYPE backup_check_timestamp_seconds gauge"
    yield f"backup_check_timestamp_seconds {now.timestamp():.0f}"


def main(argv=None, now=None):
    parser = argparse.ArgumentParser(prog="backupcheck", description="Check that all expected backups are there.")
    parser.add_argument("config", metavar="FILE", help="settings in TOML")
    parser.add_argument("--format", choices=("text", "json", "metrics"), default="text")
    parser.add_argument("--deep", action="store_true", help="also read the newest file of each backup to its end")
    args = parser.parse_args(argv)
    now = now or datetime.now(UTC)
    try:
        backups = load(Path(args.config).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ConfigError) as error:
        print(f"backupcheck: {args.config}: {error}", file=sys.stderr)
        return UNKNOWN
    try:
        results = [check(expected, now, args.deep) for expected in backups]
    except Exception as error:
        print(f"backupcheck: could not check: {error!r}", file=sys.stderr)
        return UNKNOWN
    if args.format == "json":
        rows = [{"name": one.name, "level": WORDS[one.level], "problems": one.problems, "newest": one.newest and one.newest.name} for one in results]
        print(json.dumps(rows, indent=2))
    else:
        print("\n".join(as_text(results) if args.format == "text" else as_metrics(results, now)))
    return max(one.level for one in results)


if __name__ == "__main__":
    sys.exit(main())
```

The exit codes are an old agreement that nearly every monitoring system understands: **0** good, **1** warning, **2** critical, **3** "I could not even check". The last one matters: a broken settings file is not a broken backup, but it must not look like "good" either. That is also why there is an `except Exception` here, which you should otherwise avoid: a program that ends with an uncaught error gives exit code 1, and this would mean "warning".

Time for the story. Let us rebuild the directory with the empty files:

```bash
mkdir -p store/db store/photos
today=$(date -u +%Y-%m-%d)
for day in 5 4 3; do
  head -c 40000 /dev/urandom | gzip > store/db/cafe-$(date -u -d "$day days ago" +%Y-%m-%d).sql.gz
done
for day in 2 1 0; do
  true | gzip > store/db/cafe-$(date -u -d "$day days ago" +%Y-%m-%d).sql.gz
done
python3 -m backupcheck backups.toml | sed "s/$today/TODAY/g"
echo "exit code ${PIPESTATUS[0]}"
```

```text
CRITICAL  cafe-db: cafe-TODAY.sql.gz has only 20 bytes, at least 1000 are expected; cafe-TODAY.sql.gz is 100 % smaller than usual
CRITICAL  photos: no file fits photos-*.tar in store/photos
exit code 2
```

`PIPESTATUS[0]` is the exit code of the **first** program in the pipe. That is the trap from the beginning, avoided.

And what does the deep check bring? A file whose size is right, but which was cut off in the middle:

```bash
head -c 40000 /dev/urandom | gzip | head -c 30000 > store/db/cafe-$(date -u +%Y-%m-%d).sql.gz
tar -cf store/photos/photos-$(date -u +%Y-%m-%d).tar backups.toml
python3 -m backupcheck backups.toml --deep | sed "s/$(date -u +%Y-%m-%d)/TODAY/g"
```

```text
CRITICAL  cafe-db: cafe-TODAY.sql.gz is damaged: Compressed file ended before the end-of-stream marker was reached
OK        photos: photos-TODAY.tar, 10,240 bytes
```

## Step 5: test the whole

The judge is tested. Is the rest? A few tests that go through `main`, with a real directory, and a clock that you hold in your hand:

```python title="tests/test_main.py"
import gzip
import json
from datetime import UTC, datetime

import pytest

from backupcheck.__main__ import main

NOW = datetime(2027, 3, 12, 8, 0, tzinfo=UTC)


@pytest.fixture
def store(tmp_path):
    (tmp_path / "db").mkdir()
    (tmp_path / "config.toml").write_text(
        f'[[backup]]\nname = "db"\ndirectory = "{tmp_path}/db"\npattern = "db-*.gz"\nmax_age_hours = 26\n'
    )
    return tmp_path


def put(store, name, content=b"x" * 5000):
    (store / "db" / name).write_bytes(gzip.compress(content))


def run(store, capsys, *options):
    code = main([str(store / "config.toml"), "--format", "json", *options], now=NOW)
    return code, json.loads(capsys.readouterr().out)[0]


def test_good(store, capsys):
    put(store, "db-2027-03-12T02-00.gz")
    assert run(store, capsys, "--deep") == (0, {"name": "db", "level": "OK", "problems": [], "newest": "db-2027-03-12T02-00.gz"})


def test_name_counts_and_not_the_time_of_copying(store, capsys):
    put(store, "db-2027-03-01.gz")
    assert run(store, capsys)[0] == 2


def test_unfinished_files_do_not_count(store, capsys):
    put(store, "db-2027-03-12.gz")
    (store / "db" / "db-2027-03-12.gz.part").touch()
    assert "no file" in run(store, capsys)[1]["problems"][0]


def test_cut_off(store, capsys):
    put(store, "db-2027-03-12.gz")
    path = store / "db" / "db-2027-03-12.gz"
    path.write_bytes(path.read_bytes()[:-6])
    assert run(store, capsys)[0] == 0
    assert run(store, capsys, "--deep")[0] == 2


def test_missing_disk(store, capsys):
    (store / "db").rmdir()
    assert "cannot be read" in run(store, capsys)[1]["problems"][0]


def test_broken_settings_are_not_good(store, capsys):
    (store / "config.toml").write_text("")
    assert main([str(store / "config.toml")], now=NOW) == 3
    assert "no [[backup]]" in capsys.readouterr().err
```

```bash
python3 -m pytest -q tests
```

```text title="Example run"
...............                                                          [100%]
15 passed in 0.09s
```

Look at `main(argv=None, now=None)`: two parameters that nobody needs in daily use, and which make the whole tool testable.

## Step 6: run it every day, and watch the watchman

As a systemd timer, as in [the Linux course](/linux/). For this, there are **two** files with the same name. The service says *what* is to run, and the timer says *when*. The package lies in `/opt/backupcheck/backupcheck/`, beside the script `run`:

```ini title="/etc/systemd/system/backupcheck.timer"
[Unit]
Description=Check the backups every morning

[Timer]
OnCalendar=*-*-* 08:00:00
Persistent=true

[Install]
WantedBy=timers.target
```

```ini title="/etc/systemd/system/backupcheck.service"
[Unit]
Description=Check the backups

[Service]
Type=oneshot
User=backupcheck
WorkingDirectory=/opt/backupcheck
ExecStart=/opt/backupcheck/run
```

```bash title="/opt/backupcheck/run" norun
#!/bin/bash
set -uo pipefail
out=/var/lib/node_exporter/backup.prom
python3 -m backupcheck /etc/backups.toml --deep --format metrics > "$out.new"
code=$?
[ "$code" -le 2 ] && mv "$out.new" "$out"
exit "$code"
```

```bash norun
sudo chmod +x /opt/backupcheck/run
sudo systemctl daemon-reload
sudo systemctl enable --now backupcheck.timer
systemctl list-timers backupcheck.timer
```

`Persistent=true` catches up on a run that was missed because the machine was switched off. `list-timers` shows when it will run next. If the script is not executable, the service ends with `status=203/EXEC`.

The `node_exporter` of Prometheus reads all `.prom` files in a directory that you name (`--collector.textfile.directory`). With a new file and `mv`, it never sees half of one.

Now one question remains: **who notices if the checker itself does not run any more?** Then the last file stays there, with "0, good", forever. That is what the last metric is for. Three alarms, and the last one matters most:

```yaml title="backup-rules.yml"
groups:
  - name: backup
    rules:
      - alert: BackupBad
        expr: backup_level == 2
        labels: {severity: wake}
      - alert: BackupWarning
        expr: backup_level == 1
        labels: {severity: ticket}
      - alert: BackupCheckDead
        expr: time() - backup_check_timestamp_seconds > 2 * 86400 or absent(backup_check_timestamp_seconds)
        labels: {severity: wake}
```

The warning wakes nobody, but it must arrive somewhere: "60 % smaller than usual" is one of the cases from step 0.

`absent(...)` fires when the metric does not exist at all. Silence is an alarm, and not good news. (The rules and the service files were not run for this page.)

## Step 7: check it

```bash norun
python3 ~/learn/labs/programming/python/50-project-backup-checker/check.py ~/python/backupcheck
```

Expected: `9 of 9 correct`. The check calls your package from the outside, with real files. It expects:

| What | Exactly |
| --- | --- |
| `python3 -m backupcheck FILE [--format text\|json\|metrics] [--deep]` | JSON: a list with `name`, `level`, `problems`, `newest` |
| Exit code | The worst level: 0, 1, 2. Settings wrong or not readable: 3 |
| Settings | All mistakes are named, also unknown keys |
| Time | From the name if there is a date in it, otherwise from the file |
| Files with `.part` | Do not count, and neither does `X` as long as `X.part` exists |
| `max_shrink` | From three older files on, compared with the median of at most seven |

## Extend it

1. **Rotation:** `keep = "7 daily, 4 weekly"`. First only show what would be deleted. When must it never delete anything?
2. **In the cloud:** backups in S3 instead of on a disk. Which files of your program change?
3. **The real test:** restore the newest backup every night into an empty database, and compare the number of rows.

<details>
<summary>Hints</summary>

1. Never if the newest one is not "good", and never the last one. Otherwise, a broken backup program makes the rotation delete all the good ones, one day after another.
2. Only `disk.py`. `find` returns `Found` objects from `list_objects_v2`, with a paginator. `judge` does not notice anything. That is what the separation was for.
3. `docker run` with PostgreSQL, `psql` or `pg_restore`, then a few queries whose answer you can estimate: at least so many guests, the newest order is from yesterday. **Only this proves that you have a backup.** Everything else only proves that you have a file.

</details>

## Break-fix scenario

Time limit: 20 minutes. In the lab directory is `broken.py`, a small checker that Sam wrote. It creates its own files.

```bash norun
python3 broken.py; echo "exit code $?"
```

**What Lena reports:** "The database backup has been missing for ten days, and this thing says 'good'. And even when it writes BAD, the monitoring stays green."

The right output:

```text title="Example run"
BAD  db: newest is 10 days old
good photos: newest is 0 days old
exit code 1
```

<details>
<summary>Solution</summary>

1. `age.seconds` is not the whole duration. A `timedelta` consists of days **and** seconds, and `.seconds` is only the rest within the last day, so always below 86,400. `age.total_seconds() / 86400` is right.
2. `main` returns the exit code, but nobody hands it over to the shell. `sys.exit(main())`, with `import sys` at the top.

Sam's test had only used a file that was a few hours old. With `timedelta(days=10)` as a second case, the first mistake would have been found within a minute.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 7 of 8 before you go on.

```quiz
? Why does the tool need a list of expected backups?
- To be quicker
+ Otherwise it cannot notice that something is missing
- For the names in the output
! What does not exist leaves no trace.

? `pg_dump ... | gzip > file` fails in `pg_dump`. What is the exit code without `pipefail`?
= 0
! That of the last program counts.

? Why does `judge` get the current time as an argument?
- Because `datetime.now` is slow
+ So that every case can be tested without waiting
- Because of the time zones
! It touches neither the clock nor the disk.

? Why is the date in the name better than the time of the file?
+ Copying can change the time of the file
- Names are shorter
- `stat` is not reliable
! After a move to a new disk, all backups would be "from today".

? Why is the size compared with the median, not with the average?
- It is quicker to calculate
+ A single broken file hardly influences it
- The average needs whole numbers
! One file of 20 bytes would pull the average down.

? Which exit code says "I could not even check"?
= 3
! It must never look like "good".

? The checker has not been running for a week. How is that noticed?
- Not at all
+ By an alarm on the age of its last run
- By the exit code
! Silence is an alarm.

? What proves that you have a backup?
- The file exists
- The checksum is right
+ You have restored it
! Everything else proves that you have a file.
```

## Oral questions

1. *How do you monitor backups?* Strong answer: expectation, age, size, compared with before, readable, restored, watchman. ([Step 0](#step-0-what-can-be-wrong-with-a-backup), [Step 6](#step-6-run-it-every-day-and-watch-the-watchman))
2. *How do you write code that depends on time and disk so that it can be tested?* Strong answer: pure core, values from outside, thin border. ([Step 2](#step-2-the-judge))
3. *What makes a good settings file?* Strong answer: strict, all mistakes at once, unknown keys are errors, empty is an error. ([Step 1](#step-1-what-is-expected))
4. *How do you prevent people from getting used to alarms?* Strong answer: realistic limits, levels, text with a cause, each alarm needs an action. ([Step 1](#step-1-what-is-expected))

## Primary sources

- [Monitoring Plugins: exit codes and output](https://www.monitoring-plugins.org/doc/guidelines.html)
- [node_exporter: textfile collector](https://github.com/prometheus/node_exporter#textfile-collector)
- [pytest: fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html)
- [GitLab: the report about the backups that did not exist](https://about.gitlab.com/blog/postmortem-of-database-outage-of-january-31/)

```next
The next time somebody says "there is a backup every night", you will ask: "And who says so?" Your tool can answer.
The Blue Cup has grown in the meantime. There are servers with three providers, and nobody knows any more how many. The bill does.
/programming/python/51-project-cloud-inventory/ | Project: cloud inventory
```
