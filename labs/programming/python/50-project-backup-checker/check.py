#!/usr/bin/env python3
"""Check backupcheck of the lab 'Project: backup checker'. It needs only the standard library."""
import gzip
import io
import json
import os
import pathlib
import random
import subprocess
import sys
import tarfile
import tempfile
import time
from datetime import UTC, datetime, timedelta

results = []


def equal(got, wanted, what="result"):
    if got != wanted:
        raise AssertionError(f"{what}: expected {wanted!r}, got {got!r}")


def check(name):
    """Run the function below as one check."""
    def decorator(function):
        try:
            function()
        except AssertionError as error:
            results.append((name, str(error) or "not as expected"))
        except Exception as error:
            results.append((name, f"unexpected {type(error).__name__}: {error}"))
        else:
            results.append((name, None))
        return function
    return decorator


def report():
    for name, problem in results:
        print(("ok     " if problem is None else "WRONG  ") + name)
        if problem:
            print("       " + problem.replace("\n", "\n       "))
    good = sum(problem is None for _, problem in results)
    print(f"{good} of {len(results)} correct")
    sys.exit(good != len(results))

if len(sys.argv) != 2 or not pathlib.Path(sys.argv[1]).is_dir():
    sys.exit("usage: python3 check.py ~/python/backupcheck   (the directory of the package)")
package = pathlib.Path(sys.argv[1]).resolve()
NOW = datetime.now(UTC)


class Store:
    """A directory with backups, and the settings for it."""

    def __init__(self, **settings):
        self.path = pathlib.Path(tempfile.mkdtemp())
        (self.path / "db").mkdir()
        self.settings = {"name": "db", "directory": str(self.path / "db"), "pattern": "db-*", "max_age_hours": 26} | settings

    def put(self, name, hours=0, size=5000, content=None):
        path = self.path / "db" / name
        path.write_bytes(b"x" * size if content is None else content)
        os.utime(path, ((NOW - timedelta(hours=hours)).timestamp(),) * 2)
        return path

    def run(self, *options, text=None, code=0):
        config = self.path / "config.toml"
        if text is None:
            text = "[[backup]]\n" + "".join(f"{key} = {json.dumps(value)}\n" for key, value in self.settings.items())
        config.write_text(text)
        done = subprocess.run(
            [sys.executable, "-m", package.name, str(config), *options],
            cwd=package.parent, capture_output=True, text=True, timeout=60,
        )
        equal("Traceback" in done.stderr, False, "there is a traceback")
        equal(done.returncode, code, f"exit code ({(done.stdout + done.stderr).strip()[-300:]})")
        return done

    def result(self, *options, code=0):
        return json.loads(self.run("--format", "json", *options, code=code).stdout)[0]


@check("a good backup")
def _():
    store = Store()
    store.put("db-old", 40)
    store.put("db-new", 3)
    store.put("other", 0)
    equal(store.result(), {"name": "db", "level": "OK", "problems": [], "newest": "db-new"}, "JSON")
    equal("db-new" in store.run().stdout, True, "the newest file is in the text")


@check("nothing there, too old, directory missing")
def _():
    store = Store()
    empty = store.result(code=2)
    equal((empty["level"], empty["newest"], len(empty["problems"])), ("CRITICAL", None, 1), "no file")
    store.put("db-a", 27)
    equal(store.result(code=2)["newest"], "db-a", "newest")
    store = Store(directory="/does/not/exist")
    missing = store.result(code=2)
    equal(missing["problems"] != empty["problems"], True, "a missing directory has a text of its own")


@check("the date in the name counts, not the time of the file")
def _():
    for form in ("%Y-%m-%d", "%Y%m%d", "%Y-%m-%dT%H-%M", "%Y%m%d_%H%M"):
        store = Store()
        store.put(f"db-{NOW - timedelta(days=12):{form}}.dat", 0)
        store.result(code=2)
        store.put(f"db-{NOW - timedelta(minutes=5):{form}}.dat", 5000)
        store.result(code=0)
    store = Store()
    store.put("db-2027-99-99", 1)
    store.result(code=0)


@check("size: a minimum, and compared with the ones before")
def _():
    store = Store(min_bytes=1000)
    store.put("db-1", 1, size=1000)
    store.result(code=0)
    store.put("db-1", 1, size=999)
    store.result(code=2)
    store = Store(max_shrink=0.5)
    store.put("db-1", 1, size=2000)
    store.put("db-2", 25)
    store.put("db-3", 49)
    store.result(code=0)
    store.put("db-4", 73, size=1)
    equal(store.result(code=1)["level"], "WARNING", "2000 bytes instead of usually 5000")
    store.put("db-1", 1, size=2600)
    store.result(code=0)


@check("files that are not finished do not count")
def _():
    store = Store()
    store.put("db-new.part", 0)
    store.result(code=2)
    store.put("db-old", 5)
    store.put("db-new", 0)
    equal(store.result()["newest"], "db-old", "newest, while db-new.part exists")


@check("--deep: reads the packed file to its end")
def _():
    good = gzip.compress(random.Random(1).randbytes(50_000))
    packed = io.BytesIO()
    with tarfile.open(fileobj=packed, mode="w") as archive:
        member = tarfile.TarInfo("photo")
        member.size = 50_000
        archive.addfile(member, io.BytesIO(bytes(50_000)))
    tar = gzip.compress(packed.getvalue())
    for name, content, code in [
        ("db-1.tar.gz", tar, 0),
        ("db-1.tar.gz", tar[:-5], 2),
        ("db-1.tgz", tar[:-8] + bytes([tar[-8] ^ 1]) + tar[-7:], 2),
        ("db-1.tar.gz", good, 2),
        ("db-1.tar", packed.getvalue(), 0),
        ("db-1.gz", good, 0),
        ("db-1.gz", good[:-5], 2),
        ("db-1.gz", good[:30_000] + b"\0\0\0" + good[30_003:], 2),
        ("db-1.gz", b"no gzip at all", 2),
        ("db-1.tar", b"no tar at all" * 100, 2),
        ("db-1.dat", b"something unknown", 0),
    ]:
        store = Store()
        store.put(name, 1, content=content)
        store.result(code=0)
        store.result("--deep", code=code)


@check("settings: every mistake is an error with code 3, all are named")
def _():
    store = Store()
    store.put("db-1", 1)
    for text in ("", "x = [", "backup = 3", '[[backup]]\nname = "a"', "[[backups]]\nname = 1"):
        equal(store.run(text=text, code=3).stdout, "", f"output for {text!r}")
    text = '[[backup]]\nname = "a"\ndirectory = 7\npattern = "*"\nmax_age_hour = 3\nmin_bytes = "many"\n'
    message = store.run(text=text, code=3).stderr
    for word in ("directory", "max_age_hour ", "max_age_hours", "min_bytes"):
        equal(word.strip() in message, True, f"{word.strip()!r} is in the message")
    done = subprocess.run([sys.executable, "-m", package.name, "/no/such.toml"], cwd=package.parent, capture_output=True, text=True)
    equal((done.returncode, "Traceback" in done.stderr), (3, False), "a missing settings file")


@check("several backups: the worst one decides")
def _():
    store = Store()
    store.put("db-1", 1)
    one = "[[backup]]\n" + "".join(f"{key} = {json.dumps(value)}\n" for key, value in store.settings.items())
    text = one + one.replace('name = "db"', 'name = "gone"').replace('"db-*"', '"gone-*"')
    rows = json.loads(store.run("--format", "json", text=text, code=2).stdout)
    equal([(row["name"], row["level"]) for row in rows], [("db", "OK"), ("gone", "CRITICAL")], "rows")
    store.run(text=one + one, code=3)


@check("metrics in the format of Prometheus")
def _():
    store = Store()
    store.put("db-1", 1)
    lines = store.run("--format", "metrics").stdout.splitlines()
    values = dict(line.rsplit(" ", 1) for line in lines if not line.startswith("#"))
    equal(values.get('backup_level{name="db"}'), "0", "backup_level")
    newest = float(values['backup_newest_timestamp_seconds{name="db"}'])
    equal(abs(newest - NOW.timestamp() + 3600) < 2, True, "time of the newest backup")
    equal(abs(float(values["backup_check_timestamp_seconds"]) - time.time()) < 60, True, "time of this check")


report()
