#!/usr/bin/env python3
"""Check the directory kitchen of the lab 'Containers'. It needs Docker or Podman."""
import pathlib
import re
import shutil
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

if len(sys.argv) != 2:
    sys.exit("usage: python3 check.py ~/python/kitchen")
project = pathlib.Path(sys.argv[1]).resolve()
for name in ("Dockerfile", ".dockerignore", "worker.py", "requirements.txt"):
    if not (project / name).is_file():
        sys.exit(f"{name} is missing in {project}")
docker = shutil.which("docker") or shutil.which("podman")
if docker is None:
    sys.exit("neither docker nor podman was found")

IMAGE = NAME = "cup-kitchen-check"
SECRET = "SECRET=only-for-the-check-7431"


def run(*arguments, wanted=0):
    """Run a docker command, and return what it prints."""
    result = subprocess.run([docker, *map(str, arguments)], capture_output=True, text=True)
    if wanted is not None and result.returncode != wanted:
        raise AssertionError(f"docker {arguments[0]}: exit code {result.returncode}\n{result.stderr.strip()[-600:]}")
    return result.stdout + result.stderr


def start(*options):
    run("rm", "-f", NAME, wanted=None)
    run("run", "-d", "--name", NAME, *options, IMAGE)


def logs(wait):
    """Return the log as soon as a text appears in it, or after some seconds."""
    until = time.monotonic() + 8
    while time.monotonic() < until:
        text = run("logs", NAME)
        if wait in text or run("inspect", "-f", "{{.State.Running}}", NAME).strip() == "false":
            return text
        time.sleep(0.2)
    return run("logs", NAME)


def numbers(text):
    return [int(number) for number in re.findall(r"order\s+(\d+)\s+done", text)]


def stop():
    """Stop the container, and return the seconds and the exit code."""
    begin = time.monotonic()
    run("stop", "-t", "10", NAME)
    return time.monotonic() - begin, int(run("inspect", "-f", "{{.State.ExitCode}}", NAME))


run("rm", "-f", NAME, wanted=None)
run("volume", "rm", NAME, wanted=None)
with tempfile.TemporaryDirectory() as directory:
    copy = pathlib.Path(directory) / "kitchen"
    shutil.copytree(project, copy, ignore=shutil.ignore_patterns(".venv", ".git"))
    (copy / ".env").write_text(SECRET + "\n")
    print("building the image ...", flush=True)
    build = subprocess.run([docker, "build", "-t", IMAGE, str(copy)], capture_output=True, text=True)
if build.returncode:
    sys.exit("the image cannot be built:\n" + (build.stderr or build.stdout)[-1500:])

try:

    @check("two stages, and smaller than 260 MB")
    def _():
        stages = re.findall(r"(?mi)^\s*FROM\s", (project / "Dockerfile").read_text())
        if len(stages) < 2:
            raise AssertionError("there is only one FROM in the Dockerfile")
        listing = run("image", "ls", "--format", "{{.Size}}", IMAGE).split()[0]
        number, unit = re.match(r"([\d.]+)\s*([kMG]?B)", listing).groups()
        size = float(number) * {"B": 1e-6, "kB": 1e-3, "MB": 1, "GB": 1e3}[unit]
        if size > 260:
            raise AssertionError(f"the image has {listing}")

    @check(".env is not in the image")
    def _():
        code = (
            "import os\n"
            "for top in ('/app', '/home', '/root', '/srv', '/opt', '/data'):\n"
            "    for base, _, names in os.walk(top):\n"
            "        [print(os.path.join(base, name)) for name in names if name == '.env']\n"
            "print(*[name for name in os.listdir('/') if name == '.env'])"
        )
        found = run("run", "--rm", "-u", "0", "--entrypoint", "python3", IMAGE, "-c", code).strip()
        equal(found, "", "found")

    @check("the worker does not run as root")
    def _():
        start()
        user = run("inspect", "-f", "{{.Config.User}}", NAME).strip()
        equal(user.split(":")[0], "10001", "USER")

    @check("the log is visible at once")
    def _():
        start()
        text = logs("done")
        if 1 not in numbers(text):
            raise AssertionError(f"after 8 seconds, the log shows: {text.strip()[-400:]!r}")

    @check("docker stop: finishes the order, exit code 0")
    def _():
        start("-v", f"{NAME}:/data")
        logs("done")
        time.sleep(0.3)
        before = numbers(run("logs", NAME))
        seconds, code = stop()
        equal(code, 0, "exit code")
        after = numbers(run("logs", NAME))
        if len(after) <= len(before):
            raise AssertionError("the order that was being cooked was not finished")
        if seconds > 5:
            raise AssertionError(f"stopping took {seconds:.0f} seconds")

    @check("after a restart, it continues where it stopped")
    def _():
        before = numbers(run("logs", NAME))
        if not before:
            raise AssertionError("the run before has not finished any order")
        start("-v", f"{NAME}:/data")
        after = numbers(logs("done"))
        equal(after[:1], [before[-1] + 1], "first order after the restart")

    @check("works read-only and without special rights")
    def _():
        start("--read-only", "--tmpfs", "/tmp", "--cap-drop", "ALL", "-v", f"{NAME}:/data")
        text = logs("done")
        if not numbers(text):
            raise AssertionError(f"the log shows: {text.strip()[-400:]!r}")

finally:
    run("rm", "-f", NAME, wanted=None)
    run("volume", "rm", NAME, wanted=None)
report()
