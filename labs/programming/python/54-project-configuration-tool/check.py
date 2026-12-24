#!/usr/bin/env python3
"""Check tidy of the lab 'Project: configuration tool'. It needs bash, but no SSH server."""
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import time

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
    sys.exit("usage: python3 check.py ~/python/tidy   (the directory of the package)")
package = pathlib.Path(sys.argv[1]).resolve()

FAKE_SSH = """#!/bin/bash
# Pretends to be ssh: the last argument is the command, the one before the name of the server.
host="${@: -2:1}"; command="${@: -1}"
[ "$host" = -- ] && host="?"
echo "$*" >> "$TIDY_CHECK_LOG"
case "$host" in
  dead*) echo "ssh: connect to host $host port 22: Connection refused" >&2; exit 255;;
  cut*) bash -c "$command" | head -1; exit 255;;
  slow*) sleep 1;;
esac
exec bash -c "$command"
"""


class World:
    """A directory that stands for the servers, and an `ssh` that is none."""

    def __init__(self, *hosts, extra=""):
        self.path = pathlib.Path(tempfile.mkdtemp())
        (self.path / "bin").mkdir()
        ssh = self.path / "bin" / "ssh"
        ssh.write_text(FAKE_SSH)
        ssh.chmod(0o755)
        self.log = self.path / "ssh.log"
        self.log.touch()
        self.head = extra
        for host in hosts or ("web1",):
            (self.path / host).mkdir()
            self.head += f'[hosts.{host}]\ngroups = ["web"]\nvars = {{ room = "{self.path}/{host}", own = "own-{host}" }}\n'

    def run(self, tasks, *options, code=0):
        """`tasks` is a text in TOML."""
        (self.path / "servers.toml").write_text(self.head + tasks)
        environment = {**os.environ, "PATH": f"{self.path}/bin:{os.environ['PATH']}", "TIDY_CHECK_LOG": str(self.log)}
        done = subprocess.run([sys.executable, "-m", package.name, str(self.path / "servers.toml"), *options],
                              cwd=package.parent, capture_output=True, text=True, timeout=60, env=environment)
        equal("Traceback" in done.stderr, False, f"there is a traceback ({done.stderr[-300:]})")
        equal(done.returncode, code, f"exit code ({(done.stdout + done.stderr).strip()[-400:]})")
        return done

    def table(self, tasks, *options, code=0):
        """Return {server: (ok, changed, failed)} from the last lines."""
        text = self.run(tasks, *options, code=code).stdout
        rows = re.findall(r"^(\S+) +ok: (\d+) +changed: (\d+) +failed: (\d+)", text, re.M)
        return {row[0]: tuple(map(int, row[1:])) for row in rows}

    def state(self):
        """Everything about all files, including the time of the last change."""
        return {str(path): (path.lstat().st_mtime_ns, path.lstat().st_mode, path.lstat().st_ino) for path in self.path.rglob("*/*")}


def task(kind, name=None, hosts='["web"]', **fields):
    lines = [f'name = "{name or kind}"', f'kind = "{kind}"', f"hosts = {hosts}"]
    lines += [f"{key} = {json.dumps(value)}" for key, value in fields.items()]
    return "[[task]]\n" + "\n".join(lines) + "\n"


ALL = (
    task("directory", path="{{ room }}/a/b", mode="0750")
    + task("file", path="{{ room }}/a/b/f", content="I am {{ own }}\n", mode="0640", notify="again")
    + task("line", path="{{ room }}/a/lines", line="x = 1")
    + task("command", command="touch {{ room }}/made", creates="{{ room }}/made")
    + '[[handler]]\nname = "again"\ncommand = "echo restarted >> {{ room }}/log"\n'
)


@check("the first run changes everything, the second one nothing")
def _():
    world = World("web1", "web2")
    equal(world.table(ALL), {"web1": (0, 5, 0), "web2": (0, 5, 0)}, "first run")
    for host in ("web1", "web2"):
        room = world.path / host
        equal((room / "a/b/f").read_text(), f"I am own-{host}\n", "content with the value of the server")
        equal((oct((room / "a/b").stat().st_mode)[-3:], oct((room / "a/b/f").stat().st_mode)[-3:]), ("750", "640"), "rights")
        equal((room / "log").read_text(), "restarted\n", "handler")
    before = world.state()
    equal(world.table(ALL), {"web1": (4, 0, 0), "web2": (4, 0, 0)}, "second run")
    equal(world.state() == before, True, "at the second run, no file was touched")


@check("--check changes nothing, and shows what would happen")
def _():
    world = World()
    before = world.state()
    equal(world.table(ALL, "--check"), {"web1": (0, 5, 0)}, "trial")
    equal(world.state(), before, "files after the trial")
    world.run(ALL)
    (world.path / "web1/a/b/f").write_text("somebody else\n")
    (world.path / "web1/a/b").chmod(0o777)
    text = world.run(ALL, "--check").stdout
    equal("somebody else" in text and "I am own-web1" in text and "0777" in text, True, "the differences are shown")
    equal((world.path / "web1/a/b/f").read_text(), "somebody else\n", "content after the trial")
    equal(world.table(ALL), {"web1": (2, 3, 0)}, "repairing")


@check("file: strange content, links, rights, and removing")
def _():
    world = World()
    room = world.path / "web1"
    content = "quote ' \" ''' \"\"\" \\n ${HOME} $(id) `id` {x} %s \u2615\r\n\ttab\n\nno line break at the end"
    (room / "real").write_text("old")
    (room / "real").chmod(0o600)
    (room / "link").symlink_to("real")
    tasks = task("file", "one", path="{{ room }}/link", content=content) + task("file", "two", path="{{ room }}/gone", state="absent")
    (room / "gone").touch()
    equal(world.table(tasks), {"web1": (0, 2, 0)}, "first run")
    equal((room / "real").read_bytes().decode(), content, "content")
    equal(((room / "link").is_symlink(), oct((room / "real").stat().st_mode)[-3:]), (True, "600"), "still a link, still the old rights")
    equal((room / "gone").exists(), False, "removed file")
    equal(world.table(tasks), {"web1": (2, 0, 0)}, "second run")
    equal(sorted(path.name for path in room.iterdir()), ["link", "real"], "nothing else is left lying around")


@check("line: replaced, appended, or already there")
def _():
    world = World()
    path = world.path / "web1/conf"
    path.write_text("a = 1\n# max = 1\nmax = 10\nz\nmax=20\n")
    tasks = task("line", "max", path="{{ room }}/conf", match=r"^max\s*=", line="max = 60") + task("line", "new", path="{{ room }}/conf", line="new")
    equal(world.table(tasks), {"web1": (0, 2, 0)}, "first run")
    equal(path.read_text(), "a = 1\n# max = 1\nmax = 60\nz\nnew\n", "content")
    equal(world.table(tasks), {"web1": (2, 0, 0)}, "second run")


@check("wrong settings: all problems at once, and no server is contacted")
def _():
    world = World()
    tasks = (
        task("file", "t1", path="/x", content="{{ nowhere }}") + task("file", "t2", path="/x", contents="x") + task("fil", "t3", path="/x")
        + task("directory", "t4", path="/x", mode=644) + task("directory", "t5", hosts='["db"]', path="/x")
        + task("command", "t6", command="x", notify="nobody") + task("line", "t7", path="/x", line="x", match="(")
        + task("file", "t8", path="/x", content="a", source="b") + task("file", "t9", path="/x", source="not-there.conf")
    )
    message = world.run(tasks, code=2).stderr
    for number in range(1, 10):
        equal(f"t{number}" in message, True, f"task t{number} is in the message")
    world.run("this is no TOML", code=2)
    world.run(ALL, "--limit", "web7", code=2)
    equal(world.log.read_text(), "", "calls of ssh")


@check("a failure: the rest is skipped, due handlers run, others go on")
def _():
    world = World("web1", "web2")
    (world.path / "web2/a").touch()
    tasks = (
        task("file", "settings", path="{{ room }}/conf", content="x", notify="restart")
        + task("directory", "breaks", path="{{ room }}/a/b") + task("file", "later", path="{{ room }}/later", content="x")
        + '[[handler]]\nname = "restart"\ncommand = "echo restarted >> {{ room }}/log"\n'
    )
    done = world.run(tasks, code=1)
    equal(re.findall(r"^(\S+).*failed.*breaks", done.stdout, re.M), ["web2"], "servers where `breaks` has failed")
    equal(((world.path / "web1/later").exists(), (world.path / "web2/later").exists()), (True, False), "the task after it")
    equal((world.path / "web2/log").exists(), True, "the handler on web2 has run")
    text = world.run(task("command", "no", command="echo the reason >&2; exit 3"), code=1).stdout
    equal("the reason" in text and "3" in text, True, "exit code and error message are shown")


@check("servers that are dead or cut off are reported, all run at the same time")
def _():
    world = World("web1", "dead1", "cut1", *(f"slow{number}" for number in range(6)))
    begin = time.monotonic()
    done = world.run(ALL, "--ssh-options", "-F my_config", code=1)
    equal(time.monotonic() - begin < 4, True, f"took {time.monotonic() - begin:.1f} s, six servers with 1 s each")
    rows = {row[0]: int(row[1]) for row in re.findall(r"^(\S+) +ok: .*failed: (\d+)", done.stdout, re.M)}
    equal({name for name, failed in rows.items() if failed}, {"dead1", "cut1"}, "failed servers")
    equal(len(rows), 9, "servers in the table")
    equal("Connection refused" in done.stdout + done.stderr, True, "the reason is shown")
    calls = world.log.read_text().splitlines()
    equal(len(calls), 9, "calls of ssh, one per server is enough")
    for word in ("BatchMode=yes", "ConnectTimeout=", "-F my_config"):
        equal(all(word in call for call in calls), True, f"{word} is in every call")


@check("secret tasks: neither content nor differences are shown")
def _():
    world = World()
    path = world.path / "web1/password"
    path.write_text("old-secret\n")
    good = task("file", "the password", path="{{ room }}/password", content="new-secret\n", mode="0600") + "secret = true\n"
    done = world.run(good, "--check")
    equal("the password" in done.stdout, True, "the name is shown")
    done2 = world.run(good)
    equal([word for word in ("old-secret", "new-secret") if word in done.stdout + done.stderr + done2.stdout + done2.stderr], [], "shown secrets")
    equal("new-secret" in world.log.read_text(), False, "the secret is in the arguments of ssh")
    equal(path.read_text(), "new-secret\n", "content")


@check("--limit, variables for all, and unless")
def _():
    world = World("web1", "web2", extra="[vars]\ncolour = \"red\"\nown = \"for all\"\n")
    tasks = (task("file", path="{{ room }}/f", content="{{ colour }} {{own}} {{ host }}", hosts='["all", "web1"]')
             + task("command", command="echo x >> {{ room }}/n", unless="test -s {{ room }}/n", hosts='["web2"]'))
    equal(world.table(tasks, "--limit", "web2"), {"web2": (0, 2, 0)}, "with --limit web2")
    equal((world.path / "web2/f").read_text(), "red own-web2 web2", "the value of the server wins")
    equal(list((world.path / "web1").iterdir()), [], "files on web1")
    equal(world.table(tasks), {"web1": (0, 1, 0), "web2": (2, 0, 0)}, "without --limit")


report()
