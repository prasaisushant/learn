---
title: Dictionaries and sets
description: Look up a value by its key, count and group things, compare groups with sets, and understand hashing, the reason for the speed.
sidebar:
  label: Dictionaries and sets
  order: 7
---

*Tested with Python 3.14.6. Time: about 90 minutes with the lab.*

```story
Mira calls. "How much did the market sell on the fourth?"
Lena opens the list and moves her finger down, line by line. After two minutes, she has it.
"And on the fifth?" The finger starts again at the top.
```

```guess
? You look for a name in a list of a million names, and in a dictionary of a million names. How much faster is the dictionary?
- Twice
- A hundred times
+ Many thousand times
! The list must be read from the beginning. The dictionary **calculates** where the entry must be, and goes there directly. You will see how.
```

## The basics first

### Look it up by name

A list finds a value by its number. But who knows that the market is number 2? A **dictionary** finds it by a name. Python calls it `dict`:

```python title="sales.py"
sales = {"station": 910, "harbour": 1240, "market": 655}
print(sales["market"])
```

```text
655
```

It works like a real dictionary, or like the wardrobe of a theatre. You give a ticket, and you get your coat. Nobody goes through all the coats.

- What stands before the colon is the **key**: the ticket. Each key exists only once.
- What stands after it is the **value**: the coat.

```scene
title One question, one step
y person 0,0.7 "You" "market?"
d book 50,0.7 "Dictionary" "calculates the place"
a box 100,0 "910" "station"
b box 100,1 "655" "market"
c box 100,2 "1240" "harbour"
step You ask for the key `"market"`. | y>d "market" blue | hi y
step The dictionary does not search. It calculates from the key **where** the value is. | | hi d
step It goes directly there, and it does not matter how many other values there are. | d>b "" green ; b>y "655" green | hi b
```

### Change it

```python title="change.py"
sales = {"station": 910, "harbour": 1240}
sales["market"] = 655
sales["station"] = 930
print(sales)
del sales["harbour"]
print(sales)
print("market" in sales, "harbour" in sales)
print(len(sales))
```

```text
{'station': 930, 'harbour': 1240, 'market': 655}
{'station': 930, 'market': 655}
True False
2
```

The same form, `sales[key] = value`, does two things. If the key is new, it is added. If it exists, its value is replaced. **There is no warning when a value is replaced.** `in` asks for a **key**, not for a value.

### Go through it

```python title="loop.py"
sales = {"station": 910, "harbour": 1240, "market": 655}
for branch, amount in sales.items():
    print(f"{branch:<10}{amount:>6}")
```

```text
station      910
harbour     1240
market       655
```

`items()` gives pairs of key and value, and you unpack them at once. The order is the one in which the keys were added.

Without `.items()`, you only get the **keys**:

```python title="keys.py"
sales = {"station": 910, "harbour": 1240, "market": 655}
for branch in sales:
    print(branch)
print(list(sales), max(sales))
```

```text
station
harbour
market
['station', 'harbour', 'market'] station
```

This is true everywhere: `list(...)`, `sorted(...)`, `max(...)` and `in` all look at the keys. (`max` of texts is the last one in the alphabet, not the best branch. For that, you write `max(sales, key=sales.get)`: "compare the keys by their values".)

### The set: only keys

A **set** is a dictionary without values. It answers one question very quickly: "is it in there?" And everything is in it only once:

```python title="set.py"
visitors = {"anna", "ben", "anna", "carl", "ben"}
print(len(visitors))
print("ben" in visitors)
```

```text
3
True
```

```cards
list | List | **In order**, found by number. "What is the third one?"
book | Dictionary | **Found by name**. "What belongs to `market`?"
passport | Set | **In or not in**. "Has this one been here before?"
```

:::tip[First visit?]
Learn to create a dictionary, to read with `[ ]` and `.get()`, to go through it with `.items()`, and the pattern for counting. The section about hashing explains the speed. It is short, and it makes you a better programmer, but you can read it on your second visit.
:::

## Why this matters

A script compared the accounts of two systems: 300,000 on each side. For every account of the first list, it searched the second list. It took 25 minutes, and it ran every hour. As the company grew, it needed 70 minutes for an hourly job. A colleague changed one line and made a set out of the second list. Now it takes less than a second.

And there is a second reason. Nearly all data that you meet in operations **is** made of dictionaries: JSON from an API, a YAML file for Kubernetes, the tags of a cloud server, the labels of a metric. If you can move through dictionaries, you can read all of them.

## Objectives

After this page you can:

- create, read, change and go through a dictionary
- handle a missing key in three ways, and choose the right one
- count and group with a dictionary
- read a value from nested data, such as the answer of an API
- compare two groups with sets
- explain why the lookup is so fast, and what can be a key

## Prerequisites

- [Lists and tuples](/programming/python/06-lists-and-tuples/): above all, two names for one list
- [Decisions and loops](/programming/python/05-decisions-and-loops/)

## Mental model

```mermaid
flowchart LR
  k["key 'market'"] --> h["hash: a number from the key"]
  h --> s["place in a table"]
  s --> v["value 655"]
```

From key to value, in a fixed number of steps. The way back does not exist: to find a key for a value, you must look at all entries.

## In depth

### Make a dictionary

```python title="make.py"
empty = {}
a = {"name": "beans", "cpus": 4}
b = dict(name="beans", cpus=4)
c = dict([("name", "beans"), ("cpus", 4)])
d = dict(zip(["name", "cpus"], ["beans", 4]))
print(a == b == c == d)

squares = {n: n * n for n in range(1, 5)}
print(squares)
```

```text
True
{1: 1, 2: 4, 3: 9, 4: 16}
```

`a` to `d` are the same dictionary, made in four ways:

- `a` is the normal way.
- `b` is short, if all keys are valid names. They then stand without quotes, like settings of a function.
- `c` makes it out of a list of pairs, for example from a file.
- `d` is for two lists that belong together. `zip` makes pairs of them.

The last form is a **dict comprehension**, like that for lists, with `key: value` at the front.

### A missing key

`sales["airport"]` for a key that does not exist is an error:

```python title="missing.py"
sales = {"station": 910, "harbour": 1240}
print(sales.get("airport"))
print(sales.get("airport", 0))
print(sales["airport"])
```

```text
None
0
Traceback (most recent call last):
  File "/home/mira/python/missing.py", line 4, in <module>
    print(sales["airport"])
          ~~~~~^^^^^^^^^^^
KeyError: 'airport'
```

There are three ways, and each says something different:

| You write | If the key is missing | Use it if |
| --- | --- | --- |
| `d[key]` | `KeyError`, the program stops | The key **must** be there. Missing is a fault |
| `d.get(key)` | `None` | Missing is normal, and you check for it |
| `d.get(key, default)` | Your default | There is a sensible default |

:::caution[Do not hide faults with `.get`]
`config.get("database_url", "")` does not fail at the start, when somebody looks. It fails later, at night, with a strange message about an empty address. If a value is necessary, use `[ ]`. An early, clear crash is a gift.
:::

### The methods

| Method | What it does |
| --- | --- |
| `d.keys()`, `d.values()`, `d.items()` | All keys, all values, all pairs. For loops |
| `d.pop(key)`, `d.pop(key, default)` | Takes the value out and gives it to you |
| `d.setdefault(key, x)` | Gives the value. If the key is missing, it first stores `x` |
| `d.update(other)`, `d \|= other` | Takes over all pairs of `other`. Existing keys are replaced |
| `d1 \| d2` | A new dictionary from both. For double keys, the **right** one wins |
| `d.copy()` | A shallow copy, as with lists |

The `|` is ideal for settings with defaults:

```python title="settings.py"
defaults = {"port": 8080, "debug": False, "timeout": 30}
mine = {"port": 9000}
print(defaults | mine)
```

```text
{'port': 9000, 'debug': False, 'timeout': 30}
```

### Count

How many requests did each address send? This pattern is worth knowing by heart:

```python title="count.py"
addresses = ["10.0.0.5", "10.0.0.9", "10.0.0.5", "10.0.0.5", "10.0.0.7", "10.0.0.9"]

counts = {}
for address in addresses:
    counts[address] = counts.get(address, 0) + 1
print(counts)
```

```text
{'10.0.0.5': 3, '10.0.0.9': 2, '10.0.0.7': 1}
```

Read the middle line from the right: "take the counter so far, or 0 if there is none, add 1, and store it." With the pencil:

| Round | `address` | `counts` after it |
| --- | --- | --- |
| 1 | `10.0.0.5` | `.5` is 1 |
| 2 | `10.0.0.9` | `.5` is 1, `.9` is 1 |
| 3 | `10.0.0.5` | `.5` is 2, `.9` is 1 |

Python has a ready tool for it, `Counter`:

```python title="counter.py"
from collections import Counter

addresses = ["10.0.0.5", "10.0.0.9", "10.0.0.5", "10.0.0.5", "10.0.0.7", "10.0.0.9"]
counts = Counter(addresses)
print(counts.most_common(2))
print(counts["10.0.0.99"])
```

```text
[('10.0.0.5', 3), ('10.0.0.9', 2)]
0
```

`most_common(2)` gives the two most frequent, as a list of tuples. And for a missing key, a `Counter` says 0 instead of an error. You can also calculate with them: `today - yesterday` gives what has increased, and leaves out everything that is 0 or less. In the shell, you would write `sort | uniq -c | sort -rn | head -2`.

### Group

Now you do not want to count, but to **collect**: which servers are in which region?

```python title="group.py"
servers = [("beans", "eu"), ("web1", "us"), ("db1", "eu"), ("web2", "us"), ("mail", "asia")]

regions = {}
for name, region in servers:
    regions.setdefault(region, []).append(name)
print(regions)
```

```text
{'eu': ['beans', 'db1'], 'us': ['web1', 'web2'], 'asia': ['mail']}
```

`setdefault(region, [])` gives the list for this region. If there is none yet, it first stores an empty one. And because you get the list itself, not a copy, `append` changes what is in the dictionary. (You know why: two names, one list.)

A `defaultdict` does the same with less writing. It makes a missing entry by itself:

```python title="group2.py"
from collections import defaultdict

regions = defaultdict(list)
for name, region in [("beans", "eu"), ("web1", "us"), ("db1", "eu")]:
    regions[region].append(name)
print(dict(regions))
print(regions["mars"], len(regions))
```

```text
{'eu': ['beans', 'db1'], 'us': ['web1']}
[] 3
```

Look at the last line. Only by **asking** for `mars`, you have created it, and now there are three regions. If this disturbs you, ask with `in` or `.get()`.

### Dictionaries in dictionaries

This is how the answer of a cloud or of Kubernetes looks:

```python title="nested.py"
pod = {
    "metadata": {"name": "web-7d9", "labels": {"app": "web"}},
    "spec": {
        "containers": [
            {"name": "nginx", "image": "nginx:1.29"},
            {"name": "logger", "image": "busybox:1.37"},
        ]
    },
}

print(pod["metadata"]["name"])
print(pod["spec"]["containers"][0]["image"])
for container in pod["spec"]["containers"]:
    print(container["name"], "runs", container["image"])
```

```text
web-7d9
nginx:1.29
nginx runs nginx:1.29
logger runs busybox:1.37
```

Go through it from left to right, one step after the other. `pod["spec"]` is a dictionary. In it, `["containers"]` is a list. `[0]` is its first entry, again a dictionary. If you get lost, print each step, or print the type: `print(type(pod["spec"]["containers"]))`.

```tree
title The same data as a tree
box pod
  folder metadata
    file name | web-7d9
    folder labels
      file app | web
  folder spec
    list containers | a list: found by number
      folder 0
        file name | nginx
        file image | nginx:1.29
      folder 1
        file name | logger
        file image | busybox:1.37
```

If some parts can be missing, `.get` with an empty dictionary as the default goes on without an error:

```python
pod = {"metadata": {"name": "job-1"}}
print(pod.get("metadata", {}).get("labels", {}).get("app", "no app label"))
```

```text
no app label
```

To look at large nested data, print it in a readable form with `json.dumps`:

```python
import json

print(json.dumps({"name": "beans", "tags": ["cafe", "old"]}, indent=2))
```

(`dumps` means "dump to a string": it returns a text. `indent=2` indents each level by two spaces, so that people can read it.)

```text
{
  "name": "beans",
  "tags": [
    "cafe",
    "old"
  ]
}
```

### Sort a dictionary

```python title="top.py"
sales = {"station": 910, "harbour": 1240, "market": 655}
for branch, amount in sorted(sales.items(), key=lambda pair: pair[1], reverse=True):
    print(branch, amount)
print(max(sales, key=sales.get))
```

```text
harbour 1240
station 910
market 655
harbour
```

`sorted(sales.items(), ...)` sorts the pairs, here by the value. The last line gives the key with the largest value: `max` goes through the keys, and compares what `sales.get` gives for each one.

### Do not change it while you go through it

With a list, entries were skipped silently. A dictionary is more honest:

```python title="grow.py"
sales = {"station": 910, "closed": 0}
for branch in sales:
    if sales[branch] == 0:
        del sales[branch]
        sales["note"] = "removed one"  # one removed, one added: still two entries
```

```text
Traceback (most recent call last):
  File "/home/mira/python/grow.py", line 2, in <module>
    for branch in sales:
                  ^^^^^
RuntimeError: dictionary keys changed during iteration
```

If you only delete, without adding anything, the message is `dictionary changed size during iteration`. It is the same mistake.

```python title="shrink.py"
sales = {"station": 910, "closed": 0, "empty": 0}
sales = {branch: amount for branch, amount in sales.items() if amount > 0}
print(sales)
```

```text
{'station': 910}
```

Build a new one, as with lists.

### Sets in detail

```python title="sets.py"
should = {"beans", "db1", "web1", "web2"}
real = {"beans", "db1", "web1", "test9"}

print("missing:", sorted(should - real))
print("too many:", sorted(real - should))
print("both:", sorted(should & real))
print("all:", sorted(should | real))
print("only in one:", sorted(should ^ real))
```

```text
missing: ['web2']
too many: ['test9']
both: ['beans', 'db1', 'web1']
all: ['beans', 'db1', 'test9', 'web1', 'web2']
only in one: ['test9', 'web2']
```

| Sign | Name | Which entries |
| --- | --- | --- |
| `a - b` | Difference | In `a`, but not in `b` |
| `a & b` | Intersection | In both |
| `a \| b` | Union | In at least one |
| `a ^ b` | Symmetric difference | In exactly one |
| `a <= b` | Subset | Question: is all of `a` in `b`? |

**The first two lines are the heart of Terraform, Ansible and Kubernetes.** They compare what should be with what is. What is missing is created, and what is too much is removed.

A set has **no order**. The result can look different on each run, so I sort before printing. And there are two traps:

```python title="traps.py"
print(type({}))
print(type(set()))
print(set("cup") == {"c", "u", "p"})
print({"cup"})
```

```text
<class 'dict'>
<class 'set'>
True
{'cup'}
```

`{}` is an empty **dictionary**. The empty set is `set()`. And `set("cup")` takes the text apart into its characters.

To change a set: `s.add(x)`, `s.discard(x)` (no error if it is missing), `s.remove(x)` (an error if it is missing). `s.update(others)` adds each entry of a list. Watch out: a text is also a row of things, so `ips.update("10.0.0.1")` adds `1`, `0` and `.`. For a single text, take `add`.

Remove double entries: `set(names)` loses the order. `list(dict.fromkeys(names))` keeps it, because a dictionary keeps the order of its keys. (`fromkeys` makes a dictionary with these keys. All values are `None`, and nobody looks at them.)

### How it can be so fast: hashing

**In plain words.** Imagine a wardrobe with 8 hooks and a clever attendant. Instead of searching, the attendant has a fixed rule: "I turn the letters of the name into numbers, add them up, divide by 8, and take the remainder." The hooks are numbered from 0 to 7, so the remainder is always one of them. For "Mira", let us say it is 5. The rule always gives 5 for her. So the coat goes on hook 5. When Mira comes back, the attendant uses the same rule, gets 5 again, and goes directly there. The other coats do not matter.

This rule is a **hash function**. It turns any key into a number:

```python title="hash.py"
print(hash(910) == hash(910))
print(hash("market") == hash("market"))
print(hash(910) % 8)
```

```text
True
True
6
```

The remainder `% 8` gives the hook, a number from 0 to 7. Same key, same number, same hook.

```scene
title Store and find with the same rule
k key 0,0.7 "market" "the key"
h gear 45,0.7 "hash" "always the same"
a box 100,0 "hook 2" "free"
b box 100,0.9 "hook 5" "655"
c box 100,1.8 "hook 7" "1240"
step Store: the rule gives 5 for `"market"`, so the value goes to hook 5. | k>h "store" blue ; h>b "5" blue | hi b
step Find: the same rule gives 5 again. | k>h "find" green ; h>b "5" green | hi b
step Two keys can get the same hook. This is a **collision**. Then a second rule says where to look next. So the key is stored, too, and is compared at the end. | h>b "same hook" orange | hi b,c
step When too many hooks are taken, the dictionary moves into a larger wardrobe, and collisions stay rare. | | hi a,b,c
```

Two things follow from this:

**1. A key must never change.** If you changed the name on the coat, the rule would give another hook, and nobody would ever find it again. That is why lists cannot be keys, and tuples can:

```python title="keys.py"
seats = {("table", 4): "Mira", ("table", 5): "Lena"}
print(seats[("table", 4)])
seats[["table", 6]] = "Tom"
```

```text
Mira
Traceback (most recent call last):
  File "/home/mira/python/keys.py", line 3, in <module>
    seats[["table", 6]] = "Tom"
    ~~~~~^^^^^^^^^^^^^^
TypeError: cannot use 'list' as a dict key (unhashable type: 'list')
```

Such a value is called **hashable**. Numbers, texts, `True`, `None`, and tuples of these are. Lists, dictionaries and sets are not. For a set with fixed content, there is `frozenset`.

**2. The hash of a text is different in each run** of Python. It has a secret start value. Otherwise, an attacker could send thousands of keys that all want the same hook, and your server would become very slow. This is why a set of texts can have another order each time.

The price of the speed is memory. A table needs free hooks:

```python
import sys

numbers = list(range(1000))
print(sys.getsizeof(numbers))
print(sys.getsizeof(dict.fromkeys(numbers)))
print(sys.getsizeof(set(numbers)))
```

```text
8056
36952
32984
```

These are the bytes of the tables alone, without the numbers in them.

:::note[Equal keys]
`1`, `1.0` and `True` are equal for Python and have the same hash. So they are **one** key: `{1: "a", True: "b"}` has a single entry, `{1: 'b'}`. But `1` and `"1"` are two different keys. This happens often with JSON, where all keys are texts.
:::

## Worked example

**Problem:** the access log of the web shop is full of errors. Which addresses cause most of them, and which pages do they want? You already know how to take a line apart.

1. **What comes out?** The addresses with the most errors (status 400 and above), and for each one the pages, without double entries.
2. **What must I remember?** Per address, a number: count, so a `Counter`. Per address, a group without double entries: a `defaultdict` of sets.
3. **Write it:**

   ```python title="errors.py"
   from collections import Counter, defaultdict

   log = """10.0.0.5 /menu 200
   10.0.0.9 /admin 403
   10.0.0.9 /login 401
   10.0.0.7 /menu 200
   10.0.0.9 /admin 403
   10.0.0.5 /cake 404
   broken line"""

   errors = Counter()
   pages = defaultdict(set)
   bad_lines = 0

   for line in log.splitlines():
       parts = line.split()
       if len(parts) != 3 or not parts[2].isdecimal():
           bad_lines += 1
           continue
       address, page, status = parts
       if int(status) >= 400:
           errors[address] += 1
           pages[address].add(page)

   for address, count in errors.most_common(10):
       print(f"{count:>4}  {address:<12} {', '.join(sorted(pages[address]))}")
   print("lines that could not be read:", bad_lines)
   ```

   ```text
      3  10.0.0.9     /admin, /login
      1  10.0.0.5     /cake
   lines that could not be read: 1
   ```

4. **Check by hand:** `.9` has three errors on two pages. Right.
5. **Read the result:** somebody at `10.0.0.9` tries `/admin` and `/login`. That is not a broken link. Look at it more closely.
6. **What does it cost?** Each line is touched once, and each lookup is quick. Ten times the log means ten times the time, not a hundred times.

## Demo lab

Files are in
[`labs/programming/python/07-dictionaries`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/07-dictionaries).

You write `drift.py`. It compares what should run with what really runs, like a very small Terraform.

1. Begin with these two dictionaries. The values are versions:

   ```python title="drift.py" norun
   should = {"web": "1.29", "db": "18", "cache": "8.2"}
   real = {"web": "1.27", "db": "18", "mail": "3.10"}
   ```

2. For each name that is missing in `real`, print `+ create cache 8.2`.
3. For each name that is only in `real`, print `- delete mail 3.10`.
4. For each name with two different versions, print `~ update web 1.27 -> 1.29`.
5. At the end, print the plan: `Plan: 1 to create, 1 to update, 1 to delete`.
6. The order: all `+`, then all `~`, then all `-`, and each group from A to Z.

   ```text title="Example run"
   + create cache 8.2
   ~ update web 1.27 -> 1.29
   - delete mail 3.10
   Plan: 1 to create, 1 to update, 1 to delete
   ```

7. Make both dictionaries equal. Expected: only `Plan: 0 to create, 0 to update, 0 to delete`.
8. Check it with `python3 check.py ~/python/drift.py`. It puts other dictionaries into your program. For this, `should = ...` and `real = ...` must each stand in one line, as above. Expected: `5 of 5 correct`.

<details>
<summary>Solution</summary>

```python title="drift.py" 
should = {"web": "1.29", "db": "18", "cache": "8.2"}
real = {"web": "1.27", "db": "18", "mail": "3.10"}

create = sorted(set(should) - set(real))
delete = sorted(set(real) - set(should))
update = sorted([n for n in set(should) & set(real) if should[n] != real[n]])

for name in create:
    print(f"+ create {name} {should[name]}")
for name in update:
    print(f"~ update {name} {real[name]} -> {should[name]}")
for name in delete:
    print(f"- delete {name} {real[name]}")
print(f"Plan: {len(create)} to create, {len(update)} to update, {len(delete)} to delete")
```

`set(should)` gives the keys. `should.keys() - real.keys()` works, too, because the keys behave like a set.

</details>

## Exercises

**Recall**

1. What is the difference between `d["x"]` and `d.get("x")`?
2. Why can a list not be a key?
3. How do you create an empty set?

**Apply**

4. Count how often each letter appears in `"blue cup"`, without spaces. Print the most frequent one.
5. Turn `{"a": 1, "b": 2}` around, so that the values become the keys. What happens if two values are equal?
6. `text = "PATH=/usr/bin LANG=C.UTF-8 EDITOR=nano"`. Make a dictionary of it, with a loop.

**Troubleshoot**

7. A program counts with `counts[name] += 1` and ends with `KeyError`. Repair it in two ways.
8. `ports = {80: "web"}`, and `ports.get("80")` gives `None`. Why?
9. `servers = {}` and then `servers.add("beans")` gives `AttributeError: 'dict' object has no attribute 'add'`. What did the author want?

**Design**

10. Which type do you choose: (a) the IP addresses that are blocked, (b) the orders in the kitchen, (c) the email address of each employee, (d) latitude and longitude?
11. You need the price of an article by its number, and also by its name, very often. How do you store it?
12. A tool deletes everything that is in `real - should`. Which check do you add before it, and why?

<details>
<summary>Solutions</summary>

1. If the key is missing, the first one is an error, and the second one gives `None`.
2. It can change. Then its hash would not fit its place any more.
3. `set()`. `{}` is an empty dictionary.
4. ```python
   from collections import Counter

   counts = Counter("blue cup".replace(" ", ""))
   print(counts.most_common(1))
   ```

   ```text
   [('u', 2)]
   ```

5. `{value: key for key, value in d.items()}`. With equal values, only the last pair is left, without a warning.
6. ```python
   text = "PATH=/usr/bin LANG=C.UTF-8 EDITOR=nano"
   env = {}
   for part in text.split():
       name, _, value = part.partition("=")
       env[name] = value
   print(env)
   ```

   ```text
   {'PATH': '/usr/bin', 'LANG': 'C.UTF-8', 'EDITOR': 'nano'}
   ```

7. `counts[name] = counts.get(name, 0) + 1`, or `counts = Counter()`, or `defaultdict(int)`.
8. The key is the number 80, not the text `"80"`. Convert the input with `int()`.
9. A set. The empty one is `set()`.
10. (a) set: "is it in there?". (b) list or deque: the order counts. (c) dict: found by the name or number of the employee. (d) tuple: two fixed parts.
11. Two dictionaries, by number and by name, which point to the same article. It costs a little memory and saves every search. A database calls this an **index**.
12. `should` must not be empty, and the number of deletions must stay below a limit. If loading `should` fails and gives an empty dictionary, the tool would delete everything.

</details>

## Break-fix scenario

Time limit: 20 minutes. `broken.py` in the lab directory should count the orders per guest and show guests who ordered before but not today:

```python title="broken.py" norun
yesterday = ["anna", "ben", "carl", "anna"]
today = ["ben", "dora", "ben"]

counts = {}
for guest in today:
    counts[guest] += 1

missing = {}
for guest in yesterday:
    if guest not in today:
        missing.add(guest)

print("today:", counts)
print("best guest:", max(counts))
print("missing:", missing)
```

**What Lena reports:** "`KeyError: 'ben'`, on the very first guest. And when a colleague repaired it, the best guest was `dora`, although Ben ordered twice."

The right output:

```text title="Example run"
today: {'ben': 2, 'dora': 1}
best guest: ben
missing: ['anna', 'carl']
```

<details>
<summary>Solution</summary>

1. `counts[guest] += 1` reads the old value first, and there is none. Use `counts.get(guest, 0) + 1`.
2. `missing = {}` is a dictionary. Use `set()`.
3. `max(counts)` compares the **keys**, by the alphabet, and `dora` comes after `ben`. Use `max(counts, key=counts.get)`.
4. The set has no fixed order. Print `sorted(missing)`.

Shorter, for the third part: `sorted(set(yesterday) - set(today))`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does `"x" in d` ask for a dictionary `d`?
+ Whether `"x"` is a key
- Whether `"x"` is a value
- Both
! For the values, you would write `"x" in d.values()`, which is slow.

? Type the result of `{"a": 1, "b": 2}.get("c", 7)`.
= 7
! The key is missing, so you get the default.

? `d = {"a": 1}` and then `d["a"] = 5`. How many entries has `d`?
+ One
- Two
- It is an error
! Each key exists once. The value is replaced.

? Which of these can be a key?
- `["eu", 1]`
+ `("eu", 1)`
- `{"eu": 1}`
! Only values that cannot change.

? What does `type({})` say?
+ `dict`
- `set`
- `list`
! The empty set is `set()`.

? `a = {1, 2, 3}` and `b = {3, 4}`. Type the number of entries in `a - b`.
= 2
! 1 and 2 are in `a`, but not in `b`.

? Why is a lookup in a dictionary so fast?
- Its keys are sorted
+ The place is calculated from the key
- It keeps the last lookup
! The hash of the key gives the place in a table.

? A setting is necessary for the program. How do you read it?
+ `config["url"]`
- `config.get("url")`
- `config.get("url", "")`
! Then a missing value is found at once, at the right place.

? Type the method that gives pairs of keys and values for a loop. Only its name.
= items
= items()
= .items()
! `for key, value in d.items():`

? You compare 50,000 names with another 50,000. What is the best first step?
- Sort both lists by hand
- Use a loop in a loop
+ Make a set out of the names that you search in
! Each question "is it in there?" is then one quick step.
```

## Common mistakes

- **Searching a dictionary for a value** in a loop, again and again. Then you have the wrong key. Build a second dictionary the other way round.
- **Relying on the order of a set.** It works on your machine and fails in the pipeline.
- **Sharing a nested dictionary.** `new = old.copy()` shares the inner parts, exactly as with lists.
- **Replacing a value without noticing**, when a key appears twice in the data. If this is a fault, check `if key in d` first.

## In production

- **JSON and YAML** become dictionaries and lists in Python. Everything that you can do here, you can do with the answer of an API.
- **Two labels with too many values:** in Prometheus, each combination of labels is one key in memory. A user ID as a label creates millions of them, and the server runs out of memory. It is the same cost as here, only larger.
- **Caches** are dictionaries: key is the question, value is the answer. A cache that only grows is a memory leak. Stage 2 shows one with a limit.
- **Desired state against real state** is the `drift.py` of the lab. Now you know what `terraform plan` does at its core.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Go: maps](/programming/go/06-maps/) | A missing key gives the zero value, such as 0, and no error. The order is random on purpose. There is no set, people use a map |
| Rust | `HashMap` and `HashSet`. A lookup gives an `Option`, so you must say what happens if the key is missing |

## Oral questions

1. *How does a dictionary find a value among a million?* Strong answer: hash, place in a table, compare the key, collisions, growing. ([Hashing](#how-it-can-be-so-fast-hashing))
2. *What can be a key, and why?* Strong answer: hashable, so it cannot change; same hash for equal values. ([Hashing](#how-it-can-be-so-fast-hashing))
3. *`d[key]` or `d.get(key)`?* Strong answer: is missing a fault or normal; fail early for necessary settings. ([A missing key](#a-missing-key))
4. *How do you find the differences between two inventories?* Strong answer: sets, difference in both directions, then compare the common ones; safety check before deleting. ([Sets in detail](#sets-in-detail))
5. *Your hourly comparison takes longer than an hour. What do you do?* Strong answer: measure, look for a search in a list inside a loop, use a set or dictionary, and say what the growth was before and after.

## Cheat sheet

| Task | How |
| --- | --- |
| Read, with a default | `d["k"]`, `d.get("k", 0)` |
| Set, remove | `d["k"] = v`, `d.pop("k", None)` |
| Go through | `for k, v in d.items():` |
| Merge, the right one wins | `d1 \| d2` |
| Count | `Counter(things).most_common(10)` |
| Group | `d.setdefault(k, []).append(v)` or `defaultdict(list)` |
| Sort by value | `sorted(d.items(), key=lambda p: p[1], reverse=True)` |
| Largest value's key | `max(d, key=d.get)` |
| New set, empty set | `{1, 2}`, `set()` |
| Difference, both, all | `a - b`, `a & b`, `a \| b` |
| No double entries, keep order | `list(dict.fromkeys(a))` |

## Primary sources

- [Mapping types: `dict`](https://docs.python.org/3/library/stdtypes.html#mapping-types-dict)
- [Set types](https://docs.python.org/3/library/stdtypes.html#set-types-set-frozenset)
- [`collections`](https://docs.python.org/3/library/collections.html)
- [How are dictionaries implemented?](https://docs.python.org/3/faq/design.html#how-are-dictionaries-implemented-in-cpython)

```next
You look things up by name, count, group, and compare what is with what should be. That is the core of half the tools in this field.
Your report program has 200 lines now. The part that cleans a branch name stands in it five times. Yesterday you repaired a mistake in four of them.
/programming/python/08-functions/ | Functions
```
