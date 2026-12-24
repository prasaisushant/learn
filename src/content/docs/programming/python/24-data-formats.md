---
title: JSON, YAML, TOML and CSV
description: Read and write the formats that machines and people exchange, know their traps, check foreign data at the border, and handle files of any size.
sidebar:
  label: JSON, YAML, TOML and CSV
  order: 24
---

*Tested with Python 3.14.6, PyYAML 6 and Pydantic 2 on Linux. Time: about 75 minutes with the lab.*

```story
The Blue Cup delivers coffee to partners in several countries. The list is in a YAML file: `countries: [de, fr, no, se]`.
The program prints: Germany, France, **False**, Sweden.
The partner in Oslo has been waiting for three weeks.
```

```guess
? Why did `no` become `False`?
- A typing mistake in the program
+ In YAML, `no` without quotation marks means "false"
- Norway is not a country in Python
! Everybody who works with YAML meets the "Norway problem" one day. You meet it today, at no cost.
```

## The basics first

### A flat-pack cupboard

You cannot send a cupboard by post. You take it apart, put flat boards into a box, and add a plan. The other person builds it up again. Your dictionaries and lists live in the memory of **your** program. To send them or to store them, you must turn them into text. This is called *serializing*, and the way back is *parsing*.

A **format** is the agreement on what the box looks like. The most important one is JSON:

```python title="flat.py"
import json

order = {"table": 4, "items": ["tea", "cake"], "paid": False, "note": None}

text = json.dumps(order)
print(text)

again = json.loads(text)
print(again["items"][1], again == order)
```

```text
{"table": 4, "items": ["tea", "cake"], "paid": false, "note": null}
cake True
```

1. `dumps` ("dump string") makes a text out of an object, `loads` ("load string") an object out of a text.
2. It looks nearly like Python, but it is not: `False` became `false`, `None` became `null`. Texts always have double quotation marks.
3. `json.dump(order, file)` and `json.load(file)` without the `s` work directly with an open file.

### Which one for what?

```cards
list | JSON | Machines talk to machines: APIs, logs. Strict, everywhere, no comments
file | YAML | People write, machines read: Kubernetes, Ansible, pipelines. Comfortable, full of traps
gear | TOML | Settings of a program: `pyproject.toml`. Clear, with comments, small
chart | CSV | Tables: Excel, exports, databases. Simple at first sight, without types and without a real standard
```

:::tip[First visit?]
Learn `json.loads`, `json.dumps`, `yaml.safe_load`, `tomllib.loads` and `csv.DictReader`. Remember one sentence: **data from outside is unknown until you have checked it.** The part about checking shows how.
:::

## Why this matters

A bank imported a CSV file with amounts from a partner. In the new version of the file, a column had been added on the left. The program used column 3, as always. Column 3 was now the date. `20261103` is a perfectly valid number, and so some customers received 20 million.

The format was right. Every line could be read. Only the **meaning** was wrong, and nobody had asked: "Is there really an amount in it? Is it plausible?" Reading is not checking.

## Objectives

After this page you can:

- read and write JSON, YAML, TOML and CSV
- say what gets lost on the way: dates, decimals, tuples, keys
- avoid the traps of YAML, and explain why `yaml.load` can be dangerous
- read real CSV files from Excel
- check foreign data completely, and report all mistakes at once
- handle files that are larger than your memory

## Prerequisites

- [Dictionaries](/programming/python/07-dictionaries-and-sets/), [Files](/programming/python/09-files-and-paths/), [Generators](/programming/python/12-generators/)
- [Classes](/programming/python/13-classes/): data classes. [Type hints](/programming/python/16-type-hints/)

## Mental model

```mermaid
flowchart LR
  T["text or bytes<br/>from outside"] -->|"parse"| D["dictionaries and lists<br/>right form"]
  D -->|"validate"| O["your own types<br/>right meaning"]
  O --> P["the program can trust them"]
```

There are two doors, and people often forget the second one. **Parsing** answers: "Is this JSON at all?" **Validation** answers: "Is it an order, with a table from 1 to 20?" Both belong to the border of the program.

## In depth

### JSON: what survives the journey

```python title="journey.py"
import json
from datetime import date
from decimal import Decimal

print(json.loads(json.dumps({"pair": (1, 2), 7: "seven"})))
print(json.loads('{"a": 1, "a": 2}'))
print(json.loads('{"price": 7.70, "id": 12345678901234567890}'))
print(json.loads('{"price": 7.70}', parse_float=Decimal))
print(json.dumps({"day": date(2026, 12, 24), "sum": Decimal("7.70")}, default=str))
```

```text
{'pair': [1, 2], '7': 'seven'}
{'a': 2}
{'price': 7.7, 'id': 12345678901234567890}
{'price': Decimal('7.70')}
{"day": "2026-12-24", "sum": "7.70"}
```

| In Python | In JSON | After coming back |
| --- | --- | --- |
| `dict` | object | `dict`, but **all keys are texts** |
| `list`, `tuple` | array | always `list` |
| `str`, `int`, `float`, `bool`, `None` | string, number, true/false, null | the same |
| `date`, `Decimal`, `Path`, `set`, own classes | does not exist: `TypeError` | with `default=str`, a text |

- Two equal keys: the last one wins, silently. Other programs take the first one, so two services can read different things out of the same text. If this matters, refuse it: `json.loads(text, object_pairs_hook=f)` gives your function `f` the list of all pairs.
- **Money:** do not send it as a decimal number. Whole cents, or a text such as `"7.70"`. With `parse_float=Decimal`, you at least do not lose anything while reading.
- **Large numbers:** Python can handle them. JavaScript cannot count exactly beyond 2 to the power of 53. That is why many APIs send long numbers as texts.
- **Time:** always as ISO text with a time zone, `"2026-12-24T03:12:00+00:00"`. `datetime.fromisoformat` reads it, also with a `Z` at the end instead of `+00:00`. If the zone is missing, you get a *naive* time, and comparing it with an aware one is a `TypeError`. So decide at the border: refuse it, or add the zone that you know for sure, with `value.replace(tzinfo=UTC)`. All about it is in [Dates and times](/programming/python/11-modules-and-packages/#dates-and-times).

Useful arguments of `dumps`:

| Argument | Effect |
| --- | --- |
| `indent=2` | With line breaks, for people |
| `sort_keys=True` | Always the same order, so that Git shows only real differences |
| `ensure_ascii=False` | `é` instead of `\u00e9` |
| `default=f` | `f` is called for unknown types |
| `separators=(",", ":")` | Without spaces, a little smaller |
| `allow_nan=False` | Refuse `NaN`. Python would write it, but it is no valid JSON |

If it is no JSON, you get a `JSONDecodeError`, which is a `ValueError`, with the place:

```python title="bad_json.py"
import json

for text in ["{'table': 4}", '{"table": 4,}', "", "<html>Bad gateway"]:
    try:
        json.loads(text)
    except json.JSONDecodeError as error:
        print(repr(text), "->", error)
```

```text
"{'table': 4}" -> Expecting property name enclosed in double quotes: line 1 column 2 (char 1)
'{"table": 4,}' -> Illegal trailing comma before end of object: line 1 column 12 (char 11)
'' -> Expecting value: line 1 column 1 (char 0)
'<html>Bad gateway' -> Expecting value: line 1 column 1 (char 0)
```

Remember the last two. `Expecting value: line 1 column 1 (char 0)` nearly always means: **what came was not JSON at all**, but empty, or an error page. Look at the text before you look for a mistake in the JSON.

### Many objects: one per line

A JSON file with 40 GB is one single object. `json.load` wants it completely. So for logs and exports, people use **JSON Lines** (`.jsonl`): one complete object per line. You already wrote it on the page about logging. Reading needs three lines and hardly any memory:

```python title="lines.py"
import json
from pathlib import Path

Path("sales.jsonl").write_text('{"branch": "station", "cups": 3}\n{"branch": "harbour", "cups": 4}\n')


def read(path):
    with open(path, encoding="utf-8") as file:
        for number, line in enumerate(file, start=1):
            try:
                yield json.loads(line)
            except json.JSONDecodeError as error:
                raise ValueError(f"{path}, line {number}: {error}") from error


print(sum(sale["cups"] for sale in read("sales.jsonl")))
```

```text
7
```

If a program dies in the middle of writing, only the last line is broken, and everything else is still usable. For one huge JSON object, there is the library `ijson`, which reads piece by piece.

### YAML: friendly, and full of traps

First, how it is written. The same data in Python and in YAML:

```python title="yaml_first.py"
import yaml

TEXT = """
name: Blue Cup
open: true
owner:
  first: Mira
  phones:
    - "0123"
    - "0456"
branches: [station, harbour]
menu:
  - item: tea
    cents: 250
  - item: cake
    cents: 450
"""
data = yaml.safe_load(TEXT)
for name, value in data.items():
    print(f"{name}: {value}")
```

```text
name: Blue Cup
open: True
owner: {'first': 'Mira', 'phones': ['0123', '0456']}
branches: ['station', 'harbour']
menu: [{'item': 'tea', 'cents': 250}, {'item': 'cake', 'cents': 450}]
```

Five rules are enough to read nearly every file:

1. **`name: value`** is an entry of a dictionary. After the colon, there must be a space. `shop:1.4` without a space is simply a text.
2. **Indentation says what belongs inside.** `first` and `phones` stand further to the right than `owner`, so they are in it. Use two spaces, never tabs.
3. **`- `** begins an entry of a list. In `menu`, each entry is a small dictionary: the `-` stands only before its first line, and `cents` stands exactly below `item`.
4. `[a, b]` and `{a: 1, b: 2}` are the short forms on one line, as in JSON.
5. `#` begins a comment.

The most frequent error message is `mapping values are not allowed here`. It means: there is a `name: value` where no dictionary can begin. Nearly always, this line is indented too far, or a text contains a colon and needs quotation marks.

YAML is not in the standard library. Install `pyyaml`; the name for the import is `yaml`. Now the traps:

```python title="traps.py"
import yaml

TEXT = """
countries: [de, fr, no, se]      # Norway
version: 1.10                    # a version of a tool
time: 22:30                      # opening hours
code: 0123                       # a door code
port: "8080"                     # with quotation marks
empty:
"""
print(yaml.safe_load(TEXT))
```

```text
{'countries': ['de', 'fr', False, 'se'], 'version': 1.1, 'time': 1350, 'code': 83, 'port': '8080', 'empty': None}
```

Four of six lines are wrong, and without any message:

| Written | Became | Because |
| --- | --- | --- |
| `no` (also `yes`, `on`, `off`) | `False` | old words for truth values |
| `1.10` | `1.1` | a decimal number, the zero at the end does not count |
| `22:30` | `1350` | a number with base 60: 22 times 60 plus 30 |
| `0123` | `83` | a number with base 8 |

(PyYAML follows YAML 1.1. The newer version 1.2 has removed the words `yes` and `no` and base 60. But you never know which version the next tool speaks.) **The rule: everything that is meant as a text gets quotation marks.** Country codes, versions, times, codes, commit numbers.

```python title="more_yaml.py"
import yaml

TEXT = """
defaults: &base
  region: eu
  size: small
web:
  <<: *base
  size: large
script: |
  echo one
  echo two
note: >
  one long
  sentence
---
second: document
"""
for document in yaml.safe_load_all(TEXT):
    print(document)
print(yaml.safe_dump({"b": [1, 2], "a": "no"}, sort_keys=False))
```

```text
{'defaults': {'region': 'eu', 'size': 'small'}, 'web': {'region': 'eu', 'size': 'large'}, 'script': 'echo one\necho two\n', 'note': 'one long sentence\n'}
{'second': 'document'}
b:
- 1
- 2
a: 'no'
```

- `&base` gives a piece a name (an *anchor*), `*base` inserts it again (an *alias*), and `<<` merges it. `size` in `web` wins. Be careful: without `<<`, both names lead to the **same** object in Python. If you change one, the other one changes, too.
- `|` keeps line breaks, `>` makes one line out of several.
- `---` separates several documents in one file, as in Kubernetes. For this, you need `safe_load_all`. With `safe_load`, you get the message `expected a single document in the stream`.
- `safe_dump` sets quotation marks itself where they are necessary: `'no'`.
- **Comments get lost** when you read and write again. The library `ruamel.yaml` keeps them.
- For very large files, `yaml.load(file, Loader=yaml.CSafeLoader)` is just as safe as `safe_load` and many times faster, because it is written in C.
- A date without quotation marks, `2026-12-24`, becomes a `date`.

:::danger[Never `yaml.load` with foreign text]
YAML can also describe Python objects, with `!!python/object/apply:os.system`. With an unsafe loader, a file can start programs on your machine while it is being **read**. Only use `safe_load`. For the same reason, never read foreign data with `pickle`, a module that stores Python objects as bytes. More in stage 7.
:::

### TOML: for settings

```python title="toml_demo.py"
import tomllib

TEXT = """
title = "Blue Cup"            # a comment
opened = 2019-05-04

[server]
port = 8080
hosts = ["beans", "web1"]

[[branch]]
name = "station"

[[branch]]
name = "harbour"
"""
print(tomllib.loads(TEXT))
```

```text
{'title': 'Blue Cup', 'opened': datetime.date(2019, 5, 4), 'server': {'port': 8080, 'hosts': ['beans', 'web1']}, 'branch': [{'name': 'station'}, {'name': 'harbour'}]}
```

`[server]` opens a dictionary, `[[branch]]` appends one to a list. Texts always have quotation marks, so there is no Norway problem. Dates are a type of their own. From a file: `with open("cup.toml", "rb") as file: tomllib.load(file)`, in **binary** mode, since TOML must be UTF-8.

The standard library can only read it. For writing, there is `tomli-w`, and `tomlkit` keeps comments and order.

### CSV: the tax office and Excel

"Values separated by commas, that is easy, I use `split`." Until somebody writes this:

```python title="csv_demo.py"
import csv
import io

TEXT = 'name,price,note\ntea,2.50,"hot, with lemon"\ncake,4.50,"she said ""good"""\n'

print(TEXT.splitlines()[1].split(","))
for row in csv.DictReader(io.StringIO(TEXT)):
    print(row)
```

```text
['tea', '2.50', '"hot', ' with lemon"']
{'name': 'tea', 'price': '2.50', 'note': 'hot, with lemon'}
{'name': 'cake', 'price': '4.50', 'note': 'she said "good"'}
```

(`io.StringIO` makes a text behave like an open file.) A comma may stand inside quotation marks, a quotation mark is doubled, and even a line break is allowed in a field. `csv` knows all that.

`DictReader` takes the names from the first line. So a new column does no harm. **With `row[3]`, the bank from above would still have the same problem, with `row["amount"]` not.** All values are texts, you convert them yourself.

What if a line has too few fields? `DictReader` does not complain. It fills the missing ones with `None`, and the next `.replace(...)` ends with an `AttributeError`. So ask first: `if None in row.values()`. Two attributes of the reader help with messages: `reader.fieldnames` is the list of the names from the first line, and `reader.line_num` the number of the line in the file.

Files from Excel in Europe have more surprises:

```python title="excel.py"
import csv
from decimal import Decimal
from pathlib import Path

Path("excel.csv").write_bytes("\ufeffName;Betrag\r\nCafé;1.234,50\r\n".encode())

with open("excel.csv", encoding="utf-8", newline="") as file:
    print(next(csv.reader(file)))

with open("excel.csv", encoding="utf-8-sig", newline="") as file:
    for row in csv.DictReader(file, delimiter=";"):
        text = row["Betrag"].replace(".", "").replace(",", ".")
        print(row["Name"], Decimal(text))
```

```text
['\ufeffName;Betrag']
Café 1234.50
```

- `Betrag` is German and means "amount". In Germany and Austria, the point separates the thousands and the comma the decimals. `1.234,50` is one thousand two hundred and thirty-four and a half. So the first `replace` removes the points, and the second one turns the comma into a point.
- `csv.reader` gives each line as a list, without looking at the names. Here, you see with it what is really in the first line.
- The separator is `;`, since the comma is needed for the decimals. Ask, or look at the file. (`csv.Sniffer` guesses, and sometimes wrongly.)
- `\ufeff` is an invisible sign at the beginning, the *BOM*. `utf-8-sig` removes it, and reads files without it just as well. Otherwise your first column is called `'\ufeffName'`, and you get a mysterious `KeyError`.
- `newline=""` belongs to **every** CSV file, for reading and writing. The module handles the line ends itself.
- Old files may be in `cp1252` instead of UTF-8. Then `é` is a `UnicodeDecodeError`.

Before you convert, **check the form**. Otherwise a wrong text quietly becomes a wrong number:

```python title="amounts.py"
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation

AMOUNT = re.compile(r"(\d+|\d{1,3}(\.\d{3})+)(,\d{1,2})?")

for text in ["1.234,50", "12,5", "12.50"]:
    number = Decimal(text.replace(".", "").replace(",", "."))
    print(f"{text:>9} -> {number:>8}  form is right: {AMOUNT.fullmatch(text) is not None}")

try:
    Decimal("free")
except InvalidOperation as error:
    print(type(error).__name__, isinstance(error, ValueError))

print(datetime.strptime("03.11.2026", "%d.%m.%Y").date())
```

```text
 1.234,50 ->  1234.50  form is right: True
     12,5 ->     12.5  form is right: True
    12.50 ->     1250  form is right: False
InvalidOperation False
2026-11-03
```

- `12.50` comes from somebody with an English keyboard. Without the check, it would become 1250. The pattern (see [Regular expressions](/programming/python/56-regular-expressions/)) accepts only digits, or groups of three with points, and then at most two decimals.
- For a text that is no number, `Decimal` raises `decimal.InvalidOperation`. This is **not** a `ValueError`, so `except ValueError` does not catch it.
- `strptime` reads a date in the form that you describe: `%d` day, `%m` month, `%Y` year with four digits. A day that does not exist is a `ValueError`.

Writing:

```python title="write_csv.py"
import csv
import sys

rows = [{"name": "tea, green", "cents": 250}, {"name": "cake", "cents": 450}]
writer = csv.DictWriter(sys.stdout, fieldnames=["name", "cents"], lineterminator="\n")
writer.writeheader()
writer.writerows(rows)
```

```text
name,cents
"tea, green",250
cake,450
```

`fieldnames` says which columns are written, in which order. The normal line end of CSV is `\r\n`, as in Windows, and `lineterminator="\n"` changes that.

If your file is opened in Excel by others and contains texts of users, there is one more trap: a field that begins with `=`, `+`, `-` or `@` is a **formula** there. Put a `'` before it.

### Check: the second door

Now the data has the right form. Is it also right? By hand, for a small case:

```python title="check_order.py"
from dataclasses import dataclass


@dataclass(frozen=True)
class Order:
    table: int
    items: tuple[str, ...]


def parse_order(data):
    """Return an Order, or raise a ValueError that names all problems."""
    if not isinstance(data, dict):
        raise ValueError(f"expected an object, got {type(data).__name__}")
    problems = []
    table = data.get("table")
    if type(table) is not int or not 1 <= table <= 20:
        problems.append(f"table: expected a number from 1 to 20, got {table!r}")
    items = data.get("items")
    if not isinstance(items, list) or not items or not all(isinstance(i, str) for i in items):
        problems.append(f"items: expected a list of texts that is not empty, got {items!r}")
    unknown = data.keys() - {"table", "items"}
    if unknown:
        problems.append(f"unknown fields: {', '.join(sorted(unknown))}")
    if problems:
        raise ValueError("; ".join(problems))
    return Order(table, tuple(items))


print(parse_order({"table": 4, "items": ["tea"]}))
try:
    parse_order({"table": "4", "itmes": ["tea"]})
except ValueError as error:
    print(error)
```

```text
Order(table=4, items=('tea',))
table: expected a number from 1 to 20, got '4'; items: expected a list of texts that is not empty, got None; unknown fields: itmes
```

1. **Collect all problems,** and report them together. Nobody wants to repair a file five times.
2. `type(table) is not int` instead of `isinstance`, because `True` is also an `int` for Python.
3. **Unknown fields are reported.** Otherwise, the typing mistake `itmes` would be silent. For an API that will get new fields in the future, you would rather ignore them. Decide it consciously.
4. The result is an `Order`, not a dictionary. From here on, everything is known.

For larger structures, this becomes long. The library **Pydantic** builds it from type hints. Install it with `pip install pydantic`:

```python title="with_pydantic.py"
from pydantic import BaseModel, ConfigDict, Field, ValidationError


class Item(BaseModel):
    name: str
    cents: int = Field(ge=0)


class Order(BaseModel):
    model_config = ConfigDict(extra="forbid")

    table: int = Field(ge=1, le=20)
    items: list[Item] = Field(min_length=1)
    note: str | None = None


print(Order.model_validate_json('{"table": 4, "items": [{"name": "tea", "cents": "250"}]}'))
try:
    Order.model_validate({"table": 40, "items": [{"name": "tea", "cents": -1}], "tip": 1})
except ValidationError as error:
    for problem in error.errors():
        print(problem["loc"], problem["msg"])
```

```text
table=4 items=[Item(name='tea', cents=250)] note=None
('table',) Input should be less than or equal to 20
('items', 0, 'cents') Input should be greater than or equal to 0
('tip',) Extra inputs are not permitted
```

- A class with the parent `BaseModel` describes the form. The hints are really checked here.
- `Field(...)` adds rules to an attribute: `ge` means "greater than or equal", `le` "less than or equal", `gt` and `lt` the same without "or equal", and `min_length=1` "at least one entry".
- `model_config` is a fixed name for the settings of the class. `extra="forbid"` refuses unknown fields. **Without it, Pydantic ignores them silently,** and the typing mistake `itmes` from above would be back.
- `model_validate_json` takes a JSON text, `model_validate` a finished dictionary.
- A `ValidationError` contains all problems. `error.errors()` is the list of them.
 `loc` is the way to the mistake: the first entry of `items`, there `cents`. Look at the `"250"`: Pydantic has turned the text into a number. That is comfortable, and if you do not want it, write `ConfigDict(extra="forbid", strict=True)`. FastAPI is built on it, see stage 7.

```scene
title Two doors at the border
o cloud 0,0.7 "outside" "bytes"
p gear 35,0.7 "parse" "is it JSON?"
v eye 68,0.7 "validate" "is it an order?"
i crown 100,0.7 "inside" "Order"
b bad 50,1.8 "refused" "with a reason"
step Something arrives. It can be anything, even an error page. | o>p "bytes" gray | hi o
step The first door: is it valid JSON? If not, say where. | p>b "line 1, column 1" red | hi p
step The second door: are all fields there, and are the values possible? | p>v "dictionary" blue ; v>b "table: 40" red | hi v
step Only a real `Order` comes in. Nobody inside has to check again. | v>i "Order" green | hi i
```

```fact
JSON was discovered, not invented.
That is how Douglas Crockford puts it, who gave it its name in 2001. The notation was already part of JavaScript. He only noticed that it was enough, and put up a web page with the grammar. It fits on a business card, and he really had such cards.
```

## Worked example

**Problem:** the settings of the branches come as YAML from Lena. The program should start only if they are right.

1. **What can go wrong?** The file is missing. It is no YAML. It is YAML, but a list instead of a dictionary. A name is wrong. A time was turned into a number.
2. **Try the hardest case first:** what does `opens: 22:30` look like? A number, 1350. We cannot see any more what Lena had written. So we demand a text, and the message says what to do.

   ```python title="branches.py"
   import yaml

   GOOD = """
   station: {opens: "06:30", country: "de"}
   oslo: {opens: "08:00", country: "no"}
   """
   BAD = """
   station: {opens: 06:30, country: de}
   oslo: {opens: 08:00, country: no, colour: blue}
   """


   def load_branches(text):
       """Return the branches, or raise a ValueError with all problems."""
       try:
           data = yaml.safe_load(text)
       except yaml.YAMLError as error:
           raise ValueError(f"this is not YAML: {error}") from error
       if not isinstance(data, dict):
           raise ValueError("expected 'name: {...}' for each branch")
       problems = []
       for name, branch in data.items():
           if not isinstance(branch, dict):
               problems.append(f"{name}: expected opens and country, got {branch!r}")
               continue
           for field in ("opens", "country"):
               value = branch.get(field)
               if not isinstance(value, str):
                   problems.append(f"{name}.{field}: {value!r} is not a text. Put it in quotation marks")
           for field in branch.keys() - {"opens", "country"}:
               problems.append(f"{name}.{field}: unknown field")
       if problems:
           raise ValueError("\n".join(problems))
       return data


   print(load_branches(GOOD)["oslo"])
   try:
       load_branches(BAD)
   except ValueError as error:
       print(error)
   ```

   ```text
   {'opens': '08:00', 'country': 'no'}
   oslo.country: False is not a text. Put it in quotation marks
   oslo.colour: unknown field
   ```

3. **Look at the result:** `06:30` and `08:00` stayed texts, because of the zero at the beginning. Only `country: no` was caught. But `22:30` would have become a number. **Such "sometimes" is the worst about YAML,** and the reason for the rule with the quotation marks.
4. **Test it** with a table: good, bad, empty, a list, and a branch with nothing behind it (`oslo:` alone gives `None`). Each case one line.

## Demo lab

Files are in
[`labs/programming/python/24-formats`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/24-formats).

The partner in Vienna sends a list of deliveries from Excel, and the central system wants JSON Lines. You write `convert.py`.

1. Look at `deliveries.csv` with `cat -A deliveries.csv | head`. (`-A` shows invisible signs.) You will recognize several things from this page.
2. Write `convert(csv_path, jsonl_path)`. It returns the number of written lines.
3. The columns are `Datum`, `Artikel`, `Menge` and `Betrag`, in **any** order. There may be additional ones, which are ignored.
4. Each output line has the form `{"day": "2026-11-03", "item": "tea", "count": 12, "cents": 123450}`. In the input, the day (`Datum`) is `03.11.2026`, the item stands under `Artikel`, the count under `Menge`, and the amount (`Betrag`) is `1.234,50`. No `float` for money. An amount such as `12.50` is wrong here, and must not become 1,250.
5. If something is wrong, raise a `ValueError` that names **all** bad lines, with their numbers in the file (the headline is line 1), for example `line 3: ...`. A line with too few columns is bad, too. Then no output file may be left behind, not even a half one.
6. A missing column is a `ValueError` with its name.
7. `python3 check.py ~/python/convert.py`. Expected: `7 of 7 correct`.

<details>
<summary>Solution</summary>

```python title="convert.py" norun
import csv
import json
import re
from datetime import datetime
from decimal import Decimal
from pathlib import Path

COLUMNS = ["Datum", "Artikel", "Menge", "Betrag"]
AMOUNT = re.compile(r"(\d+|\d{1,3}(\.\d{3})+)(,\d{1,2})?")


def to_cents(text):
    """Turn '1.234,50' into 123450."""
    if not AMOUNT.fullmatch(text):
        raise ValueError(f"{text!r} is not an amount such as 1.234,50")
    return int(Decimal(text.replace(".", "").replace(",", ".")) * 100)


def to_delivery(row):
    """Turn a row of the CSV file into a dictionary for the output."""
    if None in row.values():
        raise ValueError("too few columns")
    if not row["Artikel"]:
        raise ValueError("Artikel is empty")
    return {
        "day": datetime.strptime(row["Datum"], "%d.%m.%Y").date().isoformat(),
        "item": row["Artikel"],
        "count": int(row["Menge"]),
        "cents": to_cents(row["Betrag"]),
    }


def convert(csv_path, jsonl_path):
    """Convert deliveries to JSON Lines. Return the number of lines."""
    deliveries = []
    problems = []
    with open(csv_path, encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file, delimiter=";")
        missing = [name for name in COLUMNS if name not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"missing columns: {', '.join(missing)}")
        for row in reader:
            try:
                deliveries.append(to_delivery(row))
            except ValueError as error:
                problems.append(f"line {reader.line_num}: {error}")
    if problems:
        raise ValueError("\n".join(problems))

    target = Path(jsonl_path)
    temporary = target.with_name(target.name + ".tmp")
    with open(temporary, "w", encoding="utf-8") as file:
        for delivery in deliveries:
            file.write(json.dumps(delivery, ensure_ascii=False) + "\n")
    temporary.replace(target)
    return len(deliveries)
```

`reader.line_num` counts the lines of the file, also with line breaks inside of fields. The pattern `AMOUNT` lets only correct amounts through, so `Decimal` can no longer fail.

</details>

## Exercises

**Recall**

1. What is the difference between parsing and validating?
2. Name three things that change when you send a Python object through JSON.
3. Why `safe_load`?

**Apply**

4. Write a dictionary to a file so that it can be read by people and Git shows only real changes.
5. Read `pyproject.toml` and print the version of the project.
6. Which of these need quotation marks in YAML, if a text is meant: `on`, `3.10`, `hello`, `null`, `12:30`, `1e3`?

**Troubleshoot**

7. `json.loads(answer)` fails with `Expecting value: line 1 column 1`. What do you do first?
8. `KeyError: 'Name'`, but in the printed row, you see `Name`. What is it?
9. After your script had changed one value in the values file of a Helm chart, all comments were gone. What now?

**Design**

10. Your program gets a new settings file. JSON, YAML or TOML? Give reasons.
11. An export has 80 GB. Which format do you suggest, and how do you read it?
12. An API sends a field that you do not know. Refuse or ignore?

<details>
<summary>Solutions</summary>

1. Parsing: is the form right, can it be read? Validating: is the content possible and complete?
2. Tuples become lists, keys become texts, dates and decimals must be converted, and with two equal keys, the last one wins.
3. An unsafe loader can create any objects from the text, and so run foreign code.
4. `path.write_text(json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")`
5. ```python norun
   import tomllib

   with open("pyproject.toml", "rb") as file:
       print(tomllib.load(file)["project"]["version"])
   ```

6. All except `hello`. `on` is a truth value, `3.10` a number, `null` is `None`, `12:30` is a number of base 60, and `1e3` can be a number, depending on the reader.
7. Print the beginning of the text: `repr(answer[:200])`. Usually, it is empty or an HTML page.
8. The BOM: the key is `'\ufeffName'`. Print `repr(list(row))`, and open the file with `utf-8-sig`.
9. Get the file back from Git, and use `ruamel.yaml`, which keeps comments. Or change only this one line as a text. For many changes, a separate values file of your own is better.
10. TOML: comments, clear types, `tomllib` is built in. JSON has no comments. YAML if the people around it use it anyway, but with strict validation.
11. JSON Lines, packed with gzip, and read line by line with a generator. Or a format with columns such as Parquet, if it is about analysis.
12. In an answer from an API, ignore it, because APIs grow. In settings that a person writes, refuse it, because it is probably a typing mistake.

</details>

## Break-fix scenario

Time limit: 20 minutes. `broken.py` in the lab directory merges prices from a CSV file into a JSON file:

```python title="broken.py" norun
import csv
import json

with open("prices.csv", "w") as file:
    file.write('name,price\n"tea, green",2.50\ncake,4.50\n')
with open("menu.json", "w") as file:
    file.write('{"1": {"name": "tea, green"}, "2": {"name": "cake"}}')

prices = {}
for line in open("prices.csv").readlines()[1:]:
    name, price = line.split(",")
    prices[name] = float(price)

menu = json.load(open("menu.json"))
for number in [1, 2]:
    menu[number]["cents"] = int(prices[menu[number]["name"]] * 100)

menu["changed"] = {"kitchen", "bar"}
with open("menu.json", "w") as file:
    json.dump(menu, file)
print(open("menu.json").read())
```

**What Lena reports:** "It crashes. And after I had repaired something, it crashed at the end, and `menu.json` was only half there."

The right output:

```text title="Example run"
{"1": {"name": "tea, green", "cents": 250}, "2": {"name": "cake", "cents": 450}, "changed": ["bar", "kitchen"]}
```

<details>
<summary>Solution</summary>

1. `split(",")` cuts `"tea, green"` in two. Use `csv.DictReader`.
2. Keys in JSON are texts: `menu["1"]`. Best: `for item in menu.values():`, before `changed` is added.
3. `float` for money, and `int(...)` cuts off: a price such as `4.35` would become 434. Use `Decimal(price) * 100`.
4. A set cannot be written as JSON. `sorted({...})` makes a list with a fixed order.
5. `json.dump` writes directly into the file and stops in the middle at the set. First `text = json.dumps(menu)`, then write, best with a second file and `replace`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does `json.loads(json.dumps({1: (2, 3)}))` give?
- `{1: (2, 3)}`
+ `{"1": [2, 3]}`
- An error
! Keys become texts, tuples become lists.

? What does `country: no` give with `yaml.safe_load`?
- `"no"`
- `None`
+ `False`
! Quotation marks help.

? Type the function of PyYAML that you use for foreign text. Only its name.
= safe_load
= yaml.safe_load
= safe_load()
= yaml.safe_load()
! `yaml.load` with an unsafe loader can run code.

? Which of these formats knows no comments?
+ JSON
- YAML
- TOML
! That makes it unpleasant for settings.

? How do you open a TOML file for `tomllib.load`?
- `open(path)`
+ `open(path, "rb")`
- `open(path, "toml")`
! In binary mode.

? Why is `line.split(",")` not enough for CSV?
- It is too slow
+ A comma may stand inside quotation marks
- It gives texts
! The module `csv` knows the rules.

? The first column of a file from Excel is called `'\ufeffName'`. What helps?
- `name.strip()`
- Rename the column in the file
+ `encoding="utf-8-sig"`
! The invisible sign is a BOM.

? How do you send an amount of 7.70 in JSON?
- `7.70`
+ `770` as cents, or `"7.70"` as a text
- `"7,70 EUR"`
! A decimal number can lose accuracy on the way.

? What is the advantage of JSON Lines?
+ You can read and append line by line
- It is encrypted
- It allows comments
! 80 GB need hardly any memory.

? A settings file contains `prot = 8080` instead of `port`. What should your program do?
- Ignore it and use the default
- Guess what was meant
+ Report the unknown field, and not start
! Otherwise, somebody searches for hours why the port does not change.
```

## Common mistakes

- **Data without validation,** passed on into the depth of the program. It crashes 500 lines later, with a message that nobody understands.
- **Building JSON with f-strings.** The first quotation mark in a name destroys it. Always `json.dumps`.
- **`float` for money.**
- **Writing directly into the file** that is the only copy.

## In production

- **Kubernetes manifests** are YAML with a strict schema. `kubectl apply --dry-run=server` validates them, without changing anything.
- **Schemas** describe the form for all sides: JSON Schema, OpenAPI for web interfaces, Protobuf and Avro for messages. From them, you can create classes and checks.
- **Versions:** formats change. A field `"version": 2` at the top costs nothing and will save you one day.
- **A small file can be an attack:** with aliases in YAML, ten lines can describe a billion entries, each line ten times the one before. Reading them is still harmless, because an alias is only a second name for the same object. But whoever goes through it, for example `json.dumps`, writes all of it out. A limit for the size of the file does not help. From strangers, accept only JSON, or refuse aliases, and limit memory and time.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| Go | `encoding/json` fills a struct directly, so form and types are described in one place. Missing fields silently become zero |
| Rust | The library `serde` does it for all formats at once. Missing or wrong fields are errors, unless you allow them |
| JavaScript | JSON comes from there. For checking, there is Zod, which looks a lot like Pydantic |

## Oral questions

1. *JSON, YAML or TOML?* Strong answer: who writes, who reads, comments, traps, what is usual around it. ([Which one for what?](#which-one-for-what))
2. *What is the Norway problem?* Strong answer: words without quotation marks become other types; more examples; rule. ([YAML](#yaml-friendly-and-full-of-traps))
3. *Why validate, if the parsing has worked?* Strong answer: form against meaning, border, all errors at once. ([The second door](#check-the-second-door))
4. *How do you process a file of 80 GB?* Strong answer: line by line, JSON Lines, generators, `ijson`. ([One per line](#many-objects-one-per-line))
5. *What can be dangerous about reading data?* Strong answer: `yaml.load`, `pickle`, size, CSV formulas. ([YAML](#yaml-friendly-and-full-of-traps))

## Cheat sheet

| Task | How |
| --- | --- |
| JSON text to object, and back | `json.loads(text)`, `json.dumps(obj)` |
| For people and Git | `json.dumps(obj, indent=2, sort_keys=True)` |
| Unknown types | `json.dumps(obj, default=str)` |
| JSON Lines | `for line in file: json.loads(line)` |
| YAML | `yaml.safe_load(text)`, `yaml.safe_load_all(text)`, `yaml.safe_dump(obj)` |
| TOML | `tomllib.loads(text)`, `tomllib.load(binary_file)` |
| Read CSV | `csv.DictReader(file, delimiter=";")` with `newline=""` |
| Write CSV | `csv.DictWriter(file, fieldnames=[...])`, `writeheader()`, `writerows(rows)` |
| From Excel | `encoding="utf-8-sig"` |
| Check | your own function, or Pydantic: `Model.model_validate_json(text)` |

## Primary sources

- [`json`](https://docs.python.org/3/library/json.html), [`csv`](https://docs.python.org/3/library/csv.html), [`tomllib`](https://docs.python.org/3/library/tomllib.html)
- [PyYAML](https://pyyaml.org/wiki/PyYAMLDocumentation), [the YAML specification](https://yaml.org/spec/1.2.2/)
- [Pydantic](https://docs.pydantic.dev/)
- [RFC 8259: JSON](https://www.rfc-editor.org/rfc/rfc8259), [RFC 4180: CSV](https://www.rfc-editor.org/rfc/rfc4180)

```next
Oslo gets its coffee again, and no foreign file can surprise you any more.
So far, all files were already on your disk. The numbers of the web shop lie behind an address on the internet, in pages of 100, only for those with a key, and when you ask too often, it says: "Later."
/programming/python/25-http-and-apis/ | HTTP and APIs
```
