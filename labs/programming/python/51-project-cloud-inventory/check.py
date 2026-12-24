#!/usr/bin/env python3
"""Check inventory of the lab 'Project: cloud inventory'. It needs httpx."""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, urlsplit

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
    sys.exit("usage: python3 check.py ~/python/inventory   (the directory of the package)")
package = pathlib.Path(sys.argv[1]).resolve()
SECRETS = {"NORTH_TOKEN": "s3cret-north", "BLUE_TOKEN": "s3cret-blue", "OLD_KEY": "s3cret-old"}
SETTINGS = "".join(
    f'[[cloud]]\nname = "{name}"\nkind = "{kind}"\nurl = "URL/{kind}"\ntoken_env = "{variable}"\n'
    for name, kind, variable in (("my-old", "old", "OLD_KEY"), ("my-blue", "blue", "BLUE_TOKEN"), ("my-north", "north", "NORTH_TOKEN"))
) + "[prices]\nsmall = 10\n"


class World:
    """Three clouds. `trouble` is a function (kind, number of the request) that returns None or an answer."""

    def __init__(self, trouble=lambda kind, number: None, north=45, blue=60):
        world, self.requests, self.trouble = self, [], trouble
        self.counts = {"north": north, "blue": blue}
        self.lock, self.active, self.most = threading.Lock(), 0, 0

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                with world.lock:
                    world.active += 1
                    world.most = max(world.most, world.active)
                try:
                    self.reply(*world.answer(self.path, self.headers))
                finally:
                    with world.lock:
                        world.active -= 1

            def reply(self, status, body, headers=()):
                data = (body if isinstance(body, str) else json.dumps(body)).encode()
                try:
                    self.send_response(status)
                    for name, value in headers:
                        self.send_header(name, value)
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
                except OSError:
                    pass

            def log_message(self, *_):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.daemon_threads = True
        self.server.block_on_close = False
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.server.server_port}"

    def of(self, kind):
        return [one for one in self.requests if one[0] == kind]

    def answer(self, path, headers):
        url = urlsplit(path)
        kind, query = url.path.split("/")[1], dict(parse_qsl(url.query))
        with self.lock:
            number = len(self.of(kind)) + 1
            self.requests.append((kind, time.monotonic()))
        if (special := self.trouble(kind, number)) is not None:
            return special() if callable(special) else special
        secret = SECRETS[{"north": "NORTH_TOKEN", "blue": "BLUE_TOKEN", "old": "OLD_KEY"}[kind]]
        if (headers["X-Api-Key"] if kind == "old" else headers["Authorization"]) not in (secret, f"Bearer {secret}"):
            return 401, {"error": "no"}
        if kind == "north":
            start = int(query.get("page_token") or 0)
            items = [{"id": f"n{n:03}", "name": f"web{n}", "machine_type": "small", "status": "RUNNING" if n % 2 else "STOPPED",
                      "labels": {"owner": "sam"} if n else {}, "created_at": "2026-05-01T23:30:00-02:00"}
                     for n in range(start, min(start + 20, self.counts["north"]))]
            more = {"next_page_token": str(start + 20)} if start + 20 < self.counts["north"] else {}
            return 200, {"items": items} | more
        if kind == "blue":
            start, size = int(query.get("offset", 0)), min(int(query.get("limit", 25)), 25)
            items = [{"InstanceId": f"b{n:03}", "InstanceType": "huge", "State": {"Name": "running"}, "LaunchTime": "2026-05-01T10:00:00Z",
                      "Tags": [{"Key": "Owner", "Value": "lena"}, {"Key": "Name", "Value": f"db{n}"}]}
                     for n in range(max(0, start - (start > 0)), min(start + size, self.counts["blue"]))]
            return 200, {"total": self.counts["blue"], "instances": items}
        return 200, 'Server No;Hostname;Size;Active;Contact;Since\r\no1;"a;b";SMALL;yes;;2020-01-02\r\no2;c;SMALL;no;lena;2020-01-03\r\n'


work = pathlib.Path(tempfile.mkdtemp())
last_output = []


def run(world, *options, settings=SETTINGS, code=0, **variables):
    config = work / "clouds.toml"
    config.write_text(settings.replace("URL", world.url))
    environment = {**os.environ, **SECRETS, "NO_PROXY": "*", "no_proxy": "*", **variables}
    done = subprocess.run([sys.executable, "-m", package.name, str(config), *map(str, options)],
                          cwd=package.parent, capture_output=True, text=True, timeout=60, env=environment)
    last_output.append(done.stdout + done.stderr)
    equal("Traceback" in done.stderr, False, "there is a traceback")
    equal(done.returncode, code, f"exit code ({(done.stdout + done.stderr).strip()[-300:]})")
    return done


def data(world, *options, **more):
    return json.loads(run(world, "--json", *options, **more).stdout)


@check("three formats become one")
def _():
    result = data(World())
    equal(result["problems"], {}, "problems")
    servers = result["servers"]
    order = [(one["cloud"], one["id"]) for one in servers]
    equal(order, sorted(order), "order by cloud and id")
    equal(len(servers), 45 + 60 + 2, "number of servers")
    by_id = {one["id"]: one for one in servers}
    keys = ("cloud", "name", "size", "running", "owner", "created")
    for id, wanted in {
        "n000": ("my-north", "web0", "small", False, None, "2026-05-02"), "n001": ("my-north", "web1", "small", True, "sam", "2026-05-02"),
        "b059": ("my-blue", "db59", "huge", True, "lena", "2026-05-01"), "o1": ("my-old", "a;b", "small", True, None, "2020-01-02"),
        "o2": ("my-old", "c", "small", False, "lena", "2020-01-03"),
    }.items():
        equal(tuple(by_id[id][key] for key in keys), wanted, f"server {id}")


@check("servers that appear twice while turning the pages count once")
def _():
    ids = [one["id"] for one in data(World(north=1, blue=130))["servers"] if one["cloud"] == "my-blue"]
    equal((len(ids), len(set(ids))), (130, 130), "servers and different servers of blue")


@check("429 and 503: patient, and Retry-After is respected")
def _():
    def trouble(kind, number):
        if kind == "north" and number == 2:
            return 429, {}, [("Retry-After", "1")]
        if kind == "blue" and number in (1, 3):
            return 503, "busy"

    world = World(trouble)
    equal(data(world)["problems"], {}, "problems")
    moments = [moment for _, moment in world.of("north")]
    equal(moments[2] - moments[1] >= 1, True, f"waited only {moments[2] - moments[1]:.2f} s after Retry-After: 1")
    equal(len(world.requests) < 15, True, f"{len(world.requests)} requests, about 10 are enough")


@check("a wrong secret is asked once, and the others still appear")
def _():
    world = World()
    result = data(world, code=1, NORTH_TOKEN="s3cret-wrong")
    equal(list(result["problems"]), ["my-north"], "problems")
    equal({one["cloud"] for one in result["servers"]}, {"my-blue", "my-old"}, "clouds with servers")
    equal(len(world.of("north")), 1, "requests with the wrong secret")
    text = run(world, code=1, NORTH_TOKEN="s3cret-wrong").stdout
    equal("my-north" in text, True, "the missing cloud is in the report")


@check("half a cloud does not count")
def _():
    world = World(lambda kind, number: (500, "broken") if kind == "north" and number >= 3 else None)
    result = data(world, code=1)
    equal(list(result["problems"]), ["my-north"], "problems")
    equal([one for one in result["servers"] if one["cloud"] == "my-north"], [], "servers of the cloud that broke off")


@check("strange answers become a problem, not a crash")
def _():
    strange = {"north": (200, "<html>Login</html>"), "blue": (200, {"total": 1, "instances": [{"id": 7}]}), "old": (200, "<html>Login</html>")}
    result = data(World(lambda kind, number: strange[kind]), code=1)
    equal(sorted(result["problems"]), ["my-blue", "my-north", "my-old"], "problems")
    equal(result["servers"], [], "servers")


@check("all at the same time, and none longer than --limit")
def _():
    def slow(kind, number):
        time.sleep(1 if number == 1 else 0)

    world = World(slow)
    begin = time.monotonic()
    data(world)
    equal(time.monotonic() - begin < 2.5, True, f"took {time.monotonic() - begin:.1f} s, three clouds with 1 s each")
    begin = time.monotonic()
    result = data(World(lambda kind, number: time.sleep(30) if kind == "blue" else None), "--limit", 2, code=1)
    equal(time.monotonic() - begin < 6, True, f"took {time.monotonic() - begin:.1f} s with --limit 2")
    equal(list(result["problems"]), ["my-blue"], "problems")


@check("--compare: new, gone and changed, but not for a missing cloud")
def _():
    world = World(north=3, blue=2)
    before = data(world)
    path = work / "before.json"
    path.write_text(json.dumps(before))
    lines = run(world, "--compare", path).stdout.splitlines()
    equal([line for line in lines if line[:2] in ("+ ", "- ", "~ ")], [], "changes, if nothing has changed")
    servers = [one for one in before["servers"] if one["id"] not in ("n002", "b000")]
    servers.append(before["servers"][0] | {"cloud": "my-north", "id": "n777"})
    servers = [one | {"owner": "mira"} if one["id"] == "n001" else one for one in servers]
    path.write_text(json.dumps(before | {"servers": servers}))
    lines = run(world, "--compare", path, BLUE_TOKEN="wrong", code=1).stdout.splitlines()
    changes = [line for line in lines if line[:2] in ("+ ", "- ", "~ ")]
    equal(sorted((line[0], line.split()[1]) for line in changes), [("+", "my-north/n002"), ("-", "my-north/n777"), ("~", "my-north/n001")], "changes")


@check("settings: mistakes give code 2, and secrets are never shown")
def _():
    world = World()
    message = run(world, code=2, OLD_KEY="", BLUE_TOKEN="").stderr
    equal("OLD_KEY" in message and "BLUE_TOKEN" in message, True, "both missing variables are named")
    for settings in ("x = [", "", '[[cloud]]\nname = "a"\n', SETTINGS.replace("my-old", "my-blue")):
        run(world, settings=settings, code=2)
    equal(world.requests, [], "requests")
    equal([word for word in SECRETS.values() if any(word in text for text in last_output)], [], "secrets in any output")


report()
