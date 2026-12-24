#!/usr/bin/env python3
"""Check patterns.py of the lab 'Regular expressions'. It needs only the standard library."""
import importlib.util
import pathlib
import sys

results = []


def load_module(path):
    """Import the program of the reader from a file."""
    path = pathlib.Path(path).resolve()
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[path.stem] = module
    spec.loader.exec_module(module)
    return module


def equal(got, wanted, what="result"):
    if got != wanted:
        raise AssertionError(f"{what}: expected {wanted!r}, got {got!r}")


def raises(kind, action, *arguments):
    """Return the error that the call raises. Any other end is a mistake."""
    try:
        got = action(*arguments)
    except kind as error:
        return error
    except Exception as error:
        raise AssertionError(f"expected {kind.__name__}, got {type(error).__name__}: {error}") from error
    raise AssertionError(f"expected {kind.__name__}, but the call gave {got!r}")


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


if len(sys.argv) != 2 or not pathlib.Path(sys.argv[1]).is_file():
    sys.exit("Usage: python3 check.py YOUR_PROGRAM.py")
program = load_module(sys.argv[1])

LINE = '10.0.4.17 - - [24/Dec/2026:09:14:03 +0545] "GET /menu HTTP/1.1" 200 5123'


@check("parse_line: the parts, with numbers")
def parts():
    got = program.parse_line(LINE)
    equal(got, {"ip": "10.0.4.17", "time": "24/Dec/2026:09:14:03 +0545", "method": "GET",
                "path": "/menu", "status": 200, "size": 5123})


@check("parse_line: the size - counts as 0")
def no_size():
    got = program.parse_line('::1 - mira [x] "HEAD / HTTP/1.1" 304 -')
    equal((got["ip"], got["status"], got["size"]), ("::1", 304, 0))


@check("parse_line: more text behind the size is allowed")
def browser():
    got = program.parse_line(LINE + ' "-" "Mozilla/5.0 (X11; \\"quoted\\") 404 99"')
    equal((got["path"], got["status"], got["size"]), ("/menu", 200, 5123))


@check("parse_line: a line that does not fit gives None")
def strange():
    for line in ["", "hello", LINE.replace(" 200 ", " ok ")]:
        equal(program.parse_line(line), None, repr(line))


@check("valid_host: good names")
def good_names():
    for name in ["a", "7", "web1", "web-1", "a--b", "x" * 63]:
        equal(program.valid_host(name), True, repr(name))


@check("valid_host: bad characters and a - at the edge")
def bad_names():
    for name in ["", "-web", "web-", "Web", "web_1", "web 1", "web.1", "webé"]:
        equal(program.valid_host(name), False, repr(name))


@check("valid_host: 64 characters are too many")
def long_name():
    equal(program.valid_host("x" * 64), False)


@check("valid_host: the whole text counts, also a line end")
def whole():
    for name in ["web1\n", "web1; reboot", "\nweb1"]:
        equal(program.valid_host(name), False, repr(name))


@check("hide_secrets: all three words, large and small")
def secrets():
    equal(program.hide_secrets("password=abc Token=x-1 KEY=9"), "password=*** Token=*** KEY=***")


@check("hide_secrets: where a value ends, and what stays")
def edges():
    equal(program.hide_secrets("/pay?token=abc&table=7;key=1;monkey=3"), "/pay?token=***&table=7;key=***;monkey=3")


@check("fill: with and without blanks, several places")
def filled():
    equal(program.fill("{{ host }}:{{port}} {{  host}} {x}", {"host": "web1", "port": 80}), "web1:80 web1 {x}")


@check("fill: an unknown name is a KeyError, a backslash is only a backslash")
def unknown():
    raises(KeyError, program.fill, "{{ nobody }}", {"host": "web1"})
    equal(program.fill("{{ path }}", {"path": r"C:\new\1"}), r"C:\new\1")


report()
