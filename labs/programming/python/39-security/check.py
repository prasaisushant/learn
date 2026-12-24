#!/usr/bin/env python3
"""Check guard.py of the lab 'Security'. It needs only the standard library."""
import base64
import importlib.util
import pathlib
import sys
import tempfile
import time
import zipfile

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

if len(sys.argv) != 2:
    sys.exit("usage: python3 check.py ~/python/guard.py")
guard = load_module(sys.argv[1])
work = tempfile.TemporaryDirectory()
base = pathlib.Path(work.name)
SECRET = b"a secret of the check, 32 bytes!"
NOW = 1_800_000_000


def fresh():
    """Return a new, empty directory that lies in another one."""
    return pathlib.Path(tempfile.mkdtemp(dir=tempfile.mkdtemp(dir=base)))


def files(folder):
    return sorted(str(path.relative_to(folder)) for path in folder.rglob("*") if path.is_file())


@check("load_order: JSON only, and no code")
def _():
    equal(guard.load_order('{"item": "tea", "sugar": true}'), {"item": "tea", "sugar": True})
    trap = base / "trap"
    raises(ValueError, guard.load_order, f"open({str(trap)!r}, 'w').write('x')")
    equal(trap.exists(), False, "foreign code was run")
    for text in ("[1, 2]", "5", "{'item': 'tea'}", ""):
        raises(ValueError, guard.load_order, text)


@check("save_upload: stores, and never leaves the folder")
def _():
    folder = fresh()
    path = guard.save_upload(folder, "may.pdf", b"receipt")
    equal(pathlib.Path(path).read_bytes(), b"receipt")
    for name in ("../evil", "/tmp/evil-39", "a/../../evil", "", ".", ".."):
        raises(ValueError, guard.save_upload, folder, name, b"x")
    equal(files(folder.parent), [f"{folder.name}/may.pdf"], "files that were written")
    neighbour = folder.parent / (folder.name + "-private")
    neighbour.mkdir()
    raises(ValueError, guard.save_upload, folder, f"../{neighbour.name}/evil", b"x")


@check("save_upload: size, and no overwriting")
def _():
    folder = fresh()
    guard.save_upload(folder, "big", bytes(1_000_000))
    raises(ValueError, guard.save_upload, folder, "too-big", bytes(1_000_001))
    raises(ValueError, guard.save_upload, folder, "big", b"other")
    equal((files(folder), (folder / "big").stat().st_size), (["big"], 1_000_000))


@check("passwords: salt, slow function, damaged entries")
def _():
    first, second = guard.hash_password("beans"), guard.hash_password("beans")
    if first == second:
        raise AssertionError("two users with the same password have the same entry")
    equal("beans" in first, False, "the password is visible")
    equal([guard.check_password("beans", one) for one in (first, second)], [True, True], "right password")
    equal(guard.check_password("Beans", first), False, "wrong password")
    for damaged in ("", "abc", "zz:zz", ":"):
        equal(guard.check_password("beans", damaged), False, f"entry {damaged!r}")
    start = time.perf_counter()
    guard.hash_password("beans")
    if time.perf_counter() - start < 0.01:
        raise AssertionError("the function is too fast. An attacker is glad about that")


@check("tokens: valid ones, and expired ones")
def _():
    token = guard.make_token("ana", SECRET, NOW)
    equal(guard.read_token(token, SECRET, NOW + 3599), "ana")
    equal(guard.read_token(token, SECRET, NOW + 3601), None, "after one hour")
    equal(guard.read_token(guard.make_token("ben", SECRET, NOW, seconds=5), SECRET, NOW + 6), None, "after 6 of 5 s")


@check("tokens: forged ones")
def _():
    token = guard.make_token("ana", SECRET, NOW)
    equal(guard.read_token(token, b"another secret", NOW), None, "with another secret")
    for place in range(len(token)):
        other = "A" if token[place] != "A" else "B"
        changed = token[:place] + other + token[place + 1:]
        if guard.read_token(changed, SECRET, NOW) is not None:
            raise AssertionError(f"a token with a changed character at place {place} was accepted")
    forged = base64.urlsafe_b64encode(b'{"user": "mira", "until": 9999999999}').decode()
    rest = token.partition(".")[2]
    for nonsense in ("", ".", "..", "abc", "é.é", forged, forged + ".", f"{forged}.{rest}"):
        equal(guard.read_token(nonsense, SECRET, NOW), None, f"token {nonsense[:20]!r}")


@check("is_allowed: only https to public addresses")
def _():
    names = {
        "good.example": ["8.8.8.8", "2606:4700:4700::1111"],
        "mixed.example": ["8.8.8.8", "127.0.0.1"],
        "cloud.example": ["169.254.169.254"],
        "inside.example": ["10.1.2.3"],
        "six.example": ["::1"],
        "empty.example": [],
    }

    def resolve(host):
        if host not in names:
            raise OSError("unknown name")
        return names[host]

    equal(guard.is_allowed("https://good.example/logo.png", resolve), True, "a public address")
    for url in ["http://good.example/", "file:///etc/passwd", "", "https://", "https://missing.example/",
                *(f"https://{name}/" for name in names if name != "good.example")]:
        equal(guard.is_allowed(url, resolve), False, url)


def archive(entries):
    path = fresh() / "upload.zip"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as box:
        for name, data in entries:
            box.writestr(name, data)
    return path


@check("unpack: a normal archive")
def _():
    folder = fresh()
    guard.unpack(archive([("menu.txt", b"tea"), ("pictures/cup.txt", b"cup")]), folder, 6)
    equal(files(folder), ["menu.txt", "pictures/cup.txt"])


@check("unpack: a bomb, and names that lead outside")
def _():
    for entries in ([("menu.txt", b"tea"), ("bomb", bytes(5_000_000))], [("menu.txt", b"tea"), ("../evil", b"x")],
                    [("menu.txt", b"tea"), ("/tmp/evil-39", b"x")]):
        folder = fresh()
        raises(ValueError, guard.unpack, archive(entries), folder, 1_000_000)
        equal(files(folder.parent), [], "files that were written")


@check("receipt: only one's own")
def _():
    receipts = {1040: {"guest": "ben", "cents": 890}, 1041: {"guest": "ana", "cents": 420}}
    equal(guard.receipt(1041, "ana", receipts), receipts[1041])
    foreign = raises(LookupError, guard.receipt, 1040, "ana", receipts)
    missing = raises(LookupError, guard.receipt, 9999, "ana", receipts)
    equal((type(foreign), str(foreign)), (type(missing), str(missing)), "both errors must be the same")


report()
