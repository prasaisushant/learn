---
title: Python cheat sheet
description: The most useful lines of all Python pages, by task. Commands, language, files, HTTP, concurrency, services, performance and operations.
sidebar:
  label: Cheat sheet
  order: 99
---

*For Python 3.14. Each heading links to the page that explains it.*

## Every day

```text
python3 program.py                start a program
python3 -m package                start a package or module
python3 -i program.py             start it, and then stay in the interactive mode
python3 -X importtime program.py  what makes the start slow?
uv sync --locked                  install exactly what is in the lock file
uv run pytest -x                  tests, stop at the first failure
uv run ruff check --fix .         find mistakes, and repair the simple ones
uv run ruff format .              format
uv run mypy src                   check types
```

## [Environments](/programming/python/17-environments/)

| Task | With uv | Without uv |
| --- | --- | --- |
| Create | `uv venv` | `python3 -m venv .venv` |
| Install a package | `uv add httpx` | `.venv/bin/python -m pip install httpx` |
| What is there? | `uv pip list` | `.venv/bin/python -m pip list` |
| Who needs this package? | `uv tree --invert --package idna` | |
| Update one package | `uv lock --upgrade-package httpx` | `pip install -U httpx` |
| A program for yourself | `uv tool install ruff` | `pipx install ruff` |
| Which Python is this? | | `python3 -c 'import sys; print(sys.executable)'` |

## [Text](/programming/python/04-text/)

| Task | Code | Result |
| --- | --- | --- |
| Two decimal places | `f"{3.14159:.2f}"` | `3.14` |
| Thousands | `f"{1234567:,}"` | `1,234,567` |
| Right, 8 wide | `f"{42:>8}"` | `      42` |
| With leading zeros | `f"{7:03}"` | `007` |
| Percent | `f"{0.123:.1%}"` | `12.3%` |
| Name and value | `f"{total=}"` | `total=5` |
| With quotation marks | `f"{name!r}"` | `'tea'` |
| Hexadecimal | `f"{255:x}"` | `ff` |
| Split once | `"a=b=c".split("=", 1)` | `['a', 'b=c']` |
| Before and after | `"a=b=c".partition("=")` | `('a', '=', 'b=c')` |
| Cut off an ending | `"menu.txt".removesuffix(".txt")` | `menu` |
| Join | `", ".join(["a", "b"])` | `a, b` |
| Compare without upper and lower case | `a.casefold() == b.casefold()` | |

## [Lists](/programming/python/06-lists-and-tuples/) and [dictionaries](/programming/python/07-dictionaries-and-sets/)

| Task | Code |
| --- | --- |
| Last three, reversed | `row[-3:]`, `row[::-1]` |
| Sort by a field | `sorted(orders, key=lambda order: order.price, reverse=True)` |
| Two criteria | `sorted(rows, key=lambda row: (-row.count, row.name))` |
| Number and thing | `for number, name in enumerate(names, 1):` |
| Two lists together | `for name, price in zip(names, prices, strict=True):` |
| First that fits | `next((x for x in row if x > 5), None)` |
| Does one fit, do all fit? | `any(x > 5 for x in row)`, `all(...)` |
| Without duplicates, same order | `list(dict.fromkeys(row))` |
| In pieces of 100 | `for part in itertools.batched(row, 100):` |
| Count | `Counter(words).most_common(3)` |
| Group | `groups = defaultdict(list); groups[key].append(x)` |
| With a value in reserve | `prices.get("tea", 0)` |
| Merge, the right one wins | `defaults \| own` |
| Largest value: whose key? | `max(prices, key=prices.get)` |
| In both, only in the left one | `a & b`, `a - b` (sets) |

## [Functions](/programming/python/08-functions/) and [classes](/programming/python/13-classes/)

```python norun
def order(name, /, count=1, *, dry_run=False) -> int:   # before / only by position, after * only by name
    ...

def add(item, basket=None):                             # never basket=[]
    basket = [] if basket is None else basket

@dataclass(frozen=True, slots=True)
class Order:
    name: str
    cents: int
    extras: list[str] = field(default_factory=list)

class Mailer(Protocol):                                 # what I need, not who does it
    def send(self, to: str, text: str) -> None: ...

@contextmanager
def timed(name):
    begin = time.perf_counter()
    try:
        yield
    finally:
        print(f"{name}: {time.perf_counter() - begin:.3f} s")
```

A [decorator](/programming/python/15-decorators/), to copy:

```python norun
def decorator(function):
    @functools.wraps(function)
    def envelope(*args, **kwargs):
        # before
        result = function(*args, **kwargs)
        # after
        return result
    return envelope
```

## [Errors](/programming/python/10-errors/) and [logs](/programming/python/21-logging/)

| Task | Code |
| --- | --- |
| Translate, and keep the cause | `raise ShopError("no menu") from error` |
| Ignore one thing on purpose | `with contextlib.suppress(FileNotFoundError): path.unlink()` |
| Log with a traceback | `log.exception("order %s failed", number)` in the `except` |
| A logger per module | `log = logging.getLogger(__name__)` |
| Switch it on | `logging.basicConfig(level="INFO")`, once, in `main` |
| End with an error | `sys.exit("message")` gives code 1, `sys.exit(2)` |
| Several errors of a TaskGroup | `except* OSError as group:` |

## [Files](/programming/python/09-files-and-paths/) and [formats](/programming/python/24-data-formats/)

| Task | Code |
| --- | --- |
| Read, write | `Path("a.txt").read_text(encoding="utf-8")`, `.write_text(...)` |
| Line by line | `with open(path, encoding="utf-8") as file:` `for line in file:` |
| All files below it | `Path("logs").rglob("*.log")` |
| Create with parents | `path.parent.mkdir(parents=True, exist_ok=True)` |
| Create only if new | `open(path, "x")` |
| Replace safely | new file next to it, `flush`, `os.fsync`, `os.replace(new, path)` |
| Is it inside? | `path.resolve().is_relative_to(base.resolve())` |
| Temporary | `with tempfile.TemporaryDirectory() as name:` |
| JSON | `json.loads(text)`, `json.dumps(data, indent=2, ensure_ascii=False)` |
| TOML | `tomllib.loads(text)` |
| CSV | `csv.DictReader(file)`, open the file with `newline=""` |
| YAML | `yaml.safe_load(text)`, never `yaml.load` without a safe loader |
| Time | `datetime.now(UTC).isoformat()` |

## [Other programs](/programming/python/23-other-programs/) and [servers](/programming/python/26-servers-and-cloud/)

```python norun
done = subprocess.run(["git", "status", "--short"], capture_output=True, text=True, check=True, timeout=30)
done.stdout

["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5", "--", host, "uptime"]   # 255: ssh itself has failed

with ThreadPoolExecutor(20) as pool:
    for host, result in zip(hosts, pool.map(ask, hosts)):
        ...
```

## [HTTP](/programming/python/25-http-and-apis/)

```python norun
with httpx.Client(base_url="https://api.example.com", timeout=httpx.Timeout(10, connect=3)) as client:
    answer = client.get("/orders", params={"page": 2}, headers={"Authorization": f"Bearer {token}"})
    answer.raise_for_status()
    data = answer.json()
```

| Status | Repeat? |
| --- | --- |
| 400, 401, 403, 404, 422 | No, the question is wrong |
| 429, 503 | Yes, look at `Retry-After` |
| 502, 504 | If it does no harm to do it twice |
| 500 | Usually not: the program over there has a fault |
| Timeout | Unknown whether it was done. Only with a key against double execution |

## [Databases](/programming/python/27-databases/)

```python norun
connection.execute("SELECT name FROM guests WHERE city = ?", (city,))     # sqlite3. With psycopg: %s
with connection:                                                        # both or nothing. psycopg: with connection.transaction():
    changed = connection.execute("UPDATE tables SET free = free - 1 WHERE id = ? AND free > 0", (7,)).rowcount
if changed == 0:
    ...                                                                 # somebody was quicker
```

In psycopg, `with connection:` closes the connection at the end. So for a single transaction, write `with connection.transaction():` there.

## [At the same time](/programming/python/31-choosing/)

| The program | Take |
| --- | --- |
| waits, up to some dozens | `ThreadPoolExecutor` |
| waits, thousands of connections | `asyncio` |
| calculates | `ProcessPoolExecutor`, NumPy |
| is quick enough | nothing |

```python norun
async with asyncio.timeout(10):                       # everything together
    async with asyncio.TaskGroup() as group:          # one fails, all stop
        one = group.create_task(fetch("tea"))
        two = group.create_task(fetch("cake"))
print(one.result(), two.result())

free = asyncio.Semaphore(20)                          # at most 20 at once: async with free:
await asyncio.to_thread(slow_function, argument)      # something that blocks
```

## [Tests](/programming/python/18-testing/)

| Task | Code or command |
| --- | --- |
| Only some | `pytest -k price`, `pytest tests/test_menu.py::test_empty` |
| The last failed ones | `pytest --lf` |
| Into the debugger | `pytest --pdb` |
| The slowest | `pytest --durations=5` |
| An error must come | `with pytest.raises(ValueError, match="price"):` |
| Many cases | `@pytest.mark.parametrize("text, cents", [("2.40", 240), ("0", 0)])` |
| Decimals | `assert x == pytest.approx(0.3)` |
| Useful helpers | `tmp_path`, `monkeypatch`, `capsys`, `caplog` |

## Look for a fault

| It | Command |
| --- | --- |
| hangs | `py-spy dump --pid 1234` |
| is slow | `python3 -m cProfile -s cumulative program.py`, `py-spy record -o out.svg --pid 1234` |
| is slow in one line | `python3 -m timeit -s 'setup' 'line'` |
| eats memory | `python3 -X tracemalloc=10 program.py`, `tracemalloc.take_snapshot()` |
| waits for a blocked loop | `PYTHONASYNCIODEBUG=1 python3 program.py` |
| crashes in C | `python3 -X faulthandler program.py` |
| cannot import | `python3 -c 'import sys; print(*sys.path, sep="\n")'` |
| should stop here | `breakpoint()`: `n` next, `s` into, `c` go on, `p x` show, `w` where, `q` quit |
| gives a warning | `python3 -W error program.py` |

Lessons: [Debugging](/programming/python/19-debugging/), [Performance](/programming/python/34-performance/), [Memory](/programming/python/32-memory/).

## [Containers](/programming/python/38-containers/) and services

| What | Setting |
| --- | --- |
| Logs appear at once | `PYTHONUNBUFFERED=1` |
| No `.pyc` at run time | `PYTHONDONTWRITEBYTECODE=1` |
| Stops cleanly | `CMD ["python", "-m", "shop"]`, as a list |
| Threads of NumPy and others | `OMP_NUM_THREADS=1` |
| Number of processors | `os.process_cpu_count()`, does not know the CPU limit of the container |
| Exit code 137 | killed with signal 9, often too much memory |
| Exit code 143 | ended by SIGTERM |

## [Security](/programming/python/39-security/): never and instead

| Never with values from outside | Instead |
| --- | --- |
| `eval`, `exec` | `json.loads`. `ast.literal_eval` only for your own data |
| `pickle.loads` | JSON, and check the form |
| `shell=True` | a list of arguments |
| SQL with an f-string | `?` or `%s`, and the values separately |
| `Path(base) / name` without a check | `resolve()` and `is_relative_to` |
| `random` for tokens | `secrets.token_urlsafe(32)` |
| `==` for tokens | `hmac.compare_digest` |
| `sha256(password)` | `hashlib.scrypt` or Argon2 |

## [Numbers to remember](/programming/python/48-load/)

- **Little's law:** at the same time = per second × duration. 200 requests/s × 0.05 s = 10 are busy.
- **Waiting explodes near the limit.** At 80 % load, it is still pleasant, at 95 % no longer.
- **Pool of connections** × processes × pods must be below the limit of the database.
- **99.9 % in 30 days** is 43 minutes of failure.

```next
You have reached the end of the shelf. From "What is a program?" to a system that watches over itself, it was 48 lessons and 7 projects.
Which one of them would you like to have in your own daily life? Take that one, and begin.
/programming/python/ | The course overview
```
