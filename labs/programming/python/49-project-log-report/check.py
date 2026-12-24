#!/usr/bin/env python3
"""Check logreport of the lab 'Project: log report'. It needs only the standard library."""
import gzip
import json
import pathlib
import random
import shlex
import subprocess
import sys
import tempfile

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
    sys.exit("usage: python3 check.py ~/python/logreport   (the directory of the package)")
package = pathlib.Path(sys.argv[1]).resolve()
work = pathlib.Path(tempfile.mkdtemp())


def run(*arguments, text=None, code=0):
    """Start the package as a user would do it. Return its result."""
    done = subprocess.run(
        [sys.executable, "-m", package.name, *map(str, arguments)],
        cwd=package.parent, input=text, capture_output=True, text=True, timeout=60,
    )
    equal(done.returncode, code, f"exit code of {' '.join(map(str, arguments))} ({done.stderr.strip()[-300:]})")
    equal("Traceback" in done.stderr, False, "there is a traceback")
    return done


def data(*arguments, **options):
    return json.loads(run("--json", *arguments, **options).stdout)


def line(path="/menu", status=200, seconds=0.01, address="10.0.0.1", time="02/Mar/2027:06:00:00 +0000", size=512):
    return f'{address} - - [{time}] "GET {path} HTTP/1.1" {status} {size} {seconds:.3f}\n'


def file(name, content):
    path = work / name
    path.write_bytes(content if isinstance(content, bytes) else content.encode())
    return path


def page(result, path):
    found = [one for one in result["pages"] if one["path"] == path]
    equal(len(found), 1, f"rows for {path}")
    return found[0]


@check("counts requests, statuses and addresses")
def _():
    text = line() * 3 + line(status=404, address="10.0.0.2") * 4 + line(status=500, address="10.0.0.3", size="-")
    result = data("-", text=text)
    equal((result["requests"], result["bad_lines"]), (8, 0), "requests and bad lines")
    equal(result["statuses"], {"200": 3, "404": 4, "500": 1}, "statuses")
    equal(result["addresses"], [{"address": f"10.0.0.{n}", "count": c} for n, c in ((2, 4), (1, 3), (3, 1))], "addresses")
    one = page(result, "/menu")
    equal((one["count"], one["errors"]), (8, 1), "count and errors (only from 500)")


@check("bad lines are counted, empty ones ignored, strange bytes survived")
def _():
    path = file("bad.log", b"rubbish\n\n" + line().encode() + b'1.1.1.1 - - [x] "\\x16\\x03" 400 1 0.000\n\xff\xfe\n' + line("/caf\xe9").encode("latin-1"))
    result = data(path)
    equal((result["requests"], result["bad_lines"]), (2, 3), "requests and bad lines")


@check("paths: without the question mark, numbers and UUIDs combined")
def _():
    paths = ["/orders/1", "/orders/22?lang=en", "/orders/3/items/4", "/2fa", "/v2/menu",
             "/files/0b0e7c1e-9b1c-4f0a-8a55-2f1f3f1e7a10"]
    result = data("-", "--top", 20, text="".join(map(line, paths)))
    got = sorted((one["path"], one["count"]) for one in result["pages"])
    wanted = [("/2fa", 1), ("/files/{id}", 1), ("/orders/{id}", 2), ("/orders/{id}/items/{id}", 1), ("/v2/menu", 1)]
    equal(got, wanted, "pages")


@check("percentiles are close enough, pages sorted by total time")
def _():
    dice = random.Random(49)
    times = sorted(round(dice.lognormvariate(-3, 1), 3) + 0.001 for _ in range(5000))
    text = "".join(line("/slow", seconds=seconds) for seconds in times) + line("/once", seconds=30) + line("/x") * 9
    result = data("-", text=text)
    equal([one["path"] for one in result["pages"]], ["/slow", "/once", "/x"], "order of the pages")
    one = page(result, "/slow")
    for key, q in (("p50", 0.5), ("p95", 0.95)):
        exact = times[int(q * len(times))]
        if abs(one[key] / exact - 1) > 0.06:
            raise AssertionError(f"{key}: {one[key]} is more than 6 % away from {exact}")
    equal((one["max"], round(one["total"], 1)), (times[-1], round(sum(times), 1)), "max and total")


@check("--since and --top")
def _():
    text = (line("/a", time="02/Mar/2027:05:59:59 +0000") + line("/b", time="02/Mar/2027:06:00:00 +0000")
            + line("/c", time="02/Mar/2027:07:30:00 +0200") + line("/d", time="02/Mar/2027:01:30:00 -0500"))
    for since in ("2027-03-02T06:00", "2027-03-02T08:00+02:00"):
        result = data("-", "--since", since, text=text)
        equal(sorted(one["path"] for one in result["pages"]), ["/b", "/d"], f"pages with --since {since}")
    result = data("-", "--top", 2, text=text)
    equal((len(result["pages"]), result["requests"]), (2, 4), "rows with --top 2, and requests")


@check("wrong usage: exit code 2, and the wrong value in the message")
def _():
    for arguments in (("--since", "yesterday"), ("--top", "0"), ("--top", "many"), ("--colour",)):
        done = run("-", *arguments, text="", code=2)
        equal(arguments[-1] in done.stderr, True, f"{arguments[-1]!r} is in the message")


@check("several files, .gz, and files that cannot be read")
def _():
    good = file("good.log", line() * 2)
    packed = file("old.log.gz", gzip.compress(line().encode() * 3))
    cut = file("cut.log.gz", gzip.compress(random.Random(1).randbytes(5000))[:3000])
    fake = file("fake.log.gz", "not packed at all")
    equal(data(good, packed, good)["requests"], 7, "requests of three files")
    for jobs in (1, 4):
        done = run("--json", "--jobs", jobs, work / "missing.log", good, cut, fake, packed, code=1)
        equal(json.loads(done.stdout)["requests"], 5, f"requests of the readable files (--jobs {jobs})")
        for name in ("missing.log", "cut.log.gz", "fake.log.gz"):
            equal(name in done.stderr, True, f"{name} is in the message")


@check("text for people, and a quiet end with head")
def _():
    path = file("many.log", "".join(line(f"/page-{number}") for number in range(20000)))
    text = run(path).stdout
    equal("20,000" in text and "/page-" in text, True, "number and pages are in the text")
    command = f"{shlex.quote(sys.executable)} -m {package.name} --top 20000 {shlex.quote(str(path))} | head -1"
    done = subprocess.run(["bash", "-c", command], cwd=package.parent, capture_output=True, text=True, timeout=60)
    equal((len(done.stdout.splitlines()), done.stderr), (1, ""), "output with head -1")


@check("200,000 lines in at most 60 MB")
def _():
    path = work / "big.log"
    with open(path, "w") as big:
        for number in range(200_000):
            big.write(line(f"/orders/{number}", seconds=number % 977 / 1000, address=f"10.0.0.{number % 200}"))
    code = ("import resource, subprocess, sys; r = subprocess.run(sys.argv[1:], capture_output=True).returncode; "
            "print(r, resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss // 1024)")
    command = [sys.executable, "-c", code, sys.executable, "-m", package.name, str(path)]
    status, megabytes = subprocess.run(command, cwd=package.parent, capture_output=True, text=True, timeout=90).stdout.split()
    equal(status, "0", "exit code")
    equal(int(megabytes) <= 60, True, f"{megabytes} MB were used")


report()
