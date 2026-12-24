---
title: Lists and tuples
description: Keep many values in order, change, sort and copy them, understand two names for one list, and choose between list and tuple.
sidebar:
  label: Lists and tuples
  order: 6
---

*Tested with Python 3.14.6. Time: about 90 minutes with the lab.*

```story
"I made a safe copy of the list before I sorted it," says Lena. "`backup = sales`. Then I sorted `sales`."
"Good idea," you say.
"But now the backup is sorted, too."
```

```guess
? `a = [1, 2, 3]`, then `b = a`, then `b.append(4)`. What is `a` now?
- `[1, 2, 3]`
+ `[1, 2, 3, 4]`
- An error
! `b = a` ties a second name tag to the **same** list. There is only one list. Remember the picture from [Values and variables](/programming/python/03-values-and-variables/).
```

## The basics first

### Many values under one name

Without lists, 30 days need 30 names. A **list** holds many values in a fixed order, under one name:

```python title="week.py"
sales = [910, 875, 1002, 640]
print(sales)
print(sales[0])
print(sales[-1])
print(sales[1:3])
print(len(sales))
```

```text
[910, 875, 1002, 640]
910
640
[875, 1002]
4
```

You know all of this from the page about text. Index from zero, negative numbers from the end, slices without the stop, and `len`. **What you learned for text works for lists, too.** A slice of a list is a new list.

### A list can change

This is the large difference to a text. Imagine a shelf with numbered compartments. You can put something else into a compartment, add a new one, or take one away:

```python title="shelf.py"
sales = [910, 875, 1002]
sales[1] = 890
sales.append(640)
print(sales)

last = sales.pop()
print(last, sales)
```

```text
[910, 890, 1002, 640]
640 [910, 890, 1002]
```

- `sales[1] = 890` puts a new value into compartment 1.
- `append` adds one at the end.
- `pop()` takes the last one away and gives it to you.

```scene
title append and pop work at the right end, and nothing else has to move
a box 0,0 "910" "index 0"
b box 33,0 "890" "index 1"
c box 66,0 "1002" "index 2"
d box 100,0 "640" "index 3"
y person 66,1.4 "You"
step Three values are in the list. | | hi a,b,c
step `append(640)` puts a new one at the end. The others stay where they are. | y>d "append" green | hi d
step `pop()` takes the last one away and gives it to you. | d>y "pop" orange | hi y
```

### Go through it, and ask it questions

```python title="ask.py"
sales = [910, 890, 1002, 640]
for amount in sales:
    if amount < 700:
        print("weak day:", amount)

print(sum(sales), max(sales), min(sales))
print(890 in sales)
print(sorted(sales))
```

```text
weak day: 640
3442 1002 640
True
[640, 890, 910, 1002]
```

`sum`, `max`, `min`, `sorted`, `len` and `in` work for every list. (`sum` needs numbers, of course.)

### The tuple: a list that cannot change

With round brackets, you get a **tuple**. It has an order and an index too, but it can never change:

```python title="tuple.py"
branch = ("harbour", 1240)
print(branch[0])
name, amount = branch
print(name, amount)
```

```text
harbour
harbour 1240
```

```cards
list | List `[ ]` | **Many of the same kind**: 30 days, all servers, all lines. The number changes
passport | Tuple `( )` | **One thing with fixed parts**: a name and an amount, an address and a port. Like a form that has been signed
```

:::tip[First visit?]
Most important: `append`, `for`, `sorted`, and the section [Two names, one list](#two-names-one-list). It is the source of the most confusing bugs in Python. Take your time for it.
:::

## Why this matters

A cleaning script went through a list of old virtual machines and removed those from the list that were still in use. It had removed entries **from the list over which the loop was running**. So the loop skipped every entry after a removed one. Two machines in use were never checked, stayed on the list "to delete", and were deleted.

The code looked completely right. In a review, three people read over it. You will find such a line in seconds after this page.

## Objectives

After this page you can:

- create, read, change and combine lists
- sort by any rule, also in reverse, and by several rules
- explain when two names mean the same list, and make a real copy
- remove entries safely
- choose between list and tuple
- say which operations are slow on a long list

## Prerequisites

- [Text](/programming/python/04-text/): index and slice
- [Decisions and loops](/programming/python/05-decisions-and-loops/): `for`, `enumerate`, `if`

## Mental model

```mermaid
flowchart LR
  n1["name: sales"] --> L["one list"]
  n2["name: backup"] --> L
  L --> v0["0: 910"]
  L --> v1["1: 875"]
  L --> v2["2: 1002"]
```

A list does not contain the values themselves. It contains **arrows** to them, one per compartment. And your names are arrows to the list. If you change something "through" one name, everybody who has an arrow to the same list sees it.

## In depth

### Make a list

```python title="make.py"
empty = []
mixed = ["harbour", 1240, True, None]
zeros = [0] * 5
letters = list("cup")
words = "one two three".split()
numbers = list(range(1, 6))
more = numbers + [6, 7]
print(zeros, letters, words)
print(more)
```

```text
[0, 0, 0, 0, 0] ['c', 'u', 'p'] ['one', 'two', 'three']
[1, 2, 3, 4, 5, 6, 7]
```

A list may contain values of different types. But if you need that, a tuple or a [dictionary](/programming/python/07-dictionaries-and-sets/) is usually the better home.

### All the changes

| Method | What it does | Gives back |
| --- | --- | --- |
| `a.append(x)` | Adds `x` at the end | `None` |
| `a.extend(b)` | Adds **each** entry of `b` at the end | `None` |
| `a.insert(i, x)` | Puts `x` before index `i` | `None` |
| `a.pop()`, `a.pop(i)` | Removes the last one, or the one at `i` | The removed value |
| `a.remove(x)` | Removes the first `x`. `ValueError` if there is none | `None` |
| `del a[i]`, `del a[1:3]` | Removes by index or slice | (no value) |
| `a.clear()` | Removes everything | `None` |
| `a.sort()`, `a.reverse()` | Changes the order | `None` |
| `a.index(x)`, `a.count(x)` | Changes nothing. Where is the first `x`? How many? | A number |

Two typical mistakes are hidden here. First, `append` and `extend`:

```python title="extend.py"
a = [1, 2]
a.append([3, 4])
print(a, len(a))

b = [1, 2]
b.extend([3, 4])
print(b, len(b))
```

```text
[1, 2, [3, 4]] 3
[1, 2, 3, 4] 4
```

`append` adds **one** thing, even if this thing is a list. `extend` opens it and adds each entry.

Second, the column "gives back". Methods that **change** a list give `None`. So this destroys your data:

```python
sales = [910, 640, 1002]
sales = sales.sort()
print(sales)
```

```text
None
```

The list was sorted correctly. Then the name `sales` was tied to `None`, and the list was gone. Write only `sales.sort()`. With text, it is the other way round: `name = name.strip()` is needed there, because a text cannot change.

### Sort

There are two ways:

- `a.sort()` sorts the list **itself**.
- `sorted(a)` leaves it alone and gives a **new**, sorted list. It works for everything that you can go through with `for`.

```python title="sort.py"
sales = [910, 640, 1002]
print(sorted(sales))
print(sorted(sales, reverse=True))
print(sales)

files = ["market", "Station", "harbour"]
print(sorted(files))
print(sorted(files, key=str.lower))
```

```text
[640, 910, 1002]
[1002, 910, 640]
[910, 640, 1002]
['Station', 'harbour', 'market']
['harbour', 'market', 'Station']
```

Texts are sorted character by character, and capitals come before small letters. Numbers in a text are only characters, too: `log10` comes before `log9`, since `1` comes before `9`.

`key` is the important part. It is a function that Python uses on each entry **only for comparing**. The entries themselves stay as they are. `key=str.lower` means: compare as if all were small. You write the name of the function without `()`, because you do not call it. You hand it over, and Python calls it.

Now Mira's question, the best three days. We have pairs of day and amount:

```python title="best.py"
days = [("Mon", 910), ("Tue", 875), ("Wed", 1002), ("Thu", 640), ("Fri", 1002)]

def amount(day):
    return day[1]

best = sorted(days, key=amount, reverse=True)
print(best[:3])
```

```text
[('Wed', 1002), ('Fri', 1002), ('Mon', 910)]
```

`def` makes a function of your own. The page [Functions](/programming/python/08-functions/) explains it. Here it is enough to read it as: "`amount` of a day is its entry with index 1." For such a small function, there is a short form without a name, called **lambda**:

```python title="lambda.py"
days = [("Mon", 910), ("Tue", 875), ("Wed", 1002), ("Thu", 640), ("Fri", 1002)]
print(sorted(days, key=lambda day: day[1], reverse=True)[:3])
print(sorted(days, key=lambda day: (-day[1], day[0]))[:3])
```

```text
[('Wed', 1002), ('Fri', 1002), ('Mon', 910)]
[('Fri', 1002), ('Wed', 1002), ('Mon', 910)]
```

`lambda day: day[1]` means: "take a `day`, give back `day[1]`". The last line sorts by **two** rules. It compares tuples, and tuples are compared entry by entry: first the amount, and only if they are equal, the name. The minus turns the order of the numbers around, so the largest comes first while the names still go from A to Z. (If one tuple is the beginning of the other, the shorter one is smaller: `(3, 14) < (3, 14, 1)`.)

Sorting in Python is **stable**: entries that are equal for the `key` keep their earlier order. That is why Wednesday stayed before Friday in the first line.

One thing silently breaks `sort`, `min` and `max`: a [`nan`](/programming/python/03-values-and-variables/#numbers-with-decimals-float) in the list. Since every comparison with it is false, the result is simply wrong, without an error. Take these values out first.

### Two names, one list

Now Lena's backup. Look at it slowly:

```python title="alias.py"
sales = [910, 640, 1002]
backup = sales
sales.sort()
print(backup)
print(backup is sales)
```

```text
[640, 910, 1002]
True
```

```scene
title backup = sales copies nothing. It adds a second name tag
s letter 0,0 "sales"
b letter 0,1.4 "backup"
l list 100,0.7 "one list" "910, 640, 1002"
step `sales = [...]` makes a list and ties a name to it. | s>l "" blue | hi s,l
step `backup = sales` ties a second name to the **same** list. | b>l "" orange | hi b,l
step `sales.sort()` changes the list. There is only one, so `backup` shows the change, too. | s>l "sort" red | hi l
step `backup = sales.copy()` would have made a **second** list. | | hi b
```

`is` asks "the same thing?", and the answer is yes. The cure is a real copy. There are three ways that do the same:

```python title="copies.py"
sales = [910, 640, 1002]
backup = sales.copy()
also = sales[:]
third = list(sales)
sales.sort()
print(sales, backup, backup is sales)
```

```text
[640, 910, 1002] [910, 640, 1002] False
```

Why did this never happen with numbers and texts? Because they cannot change. Two names for one 910 are harmless, since nobody can turn this 910 into something else. **Only things that can change make a second name dangerous.** Lists, dictionaries and sets can change (they are **mutable**). Numbers, texts and tuples cannot (they are **immutable**).

**The trap of `+=`.** With a list, `a += [5]` adds to the **existing** list, like `extend`. `a = a + [5]` makes a **new** list, and moves only the name `a`:

```python title="plus.py"
sales = [910, 640]
backup = sales
sales += [1002]
print(backup)
sales = sales + [443]
print(backup)
```

```text
[910, 640, 1002]
[910, 640, 1002]
```

The 1002 is in the backup, the 443 is not. With numbers, texts and tuples, both forms always make a new value.

The same happens if you hand a list to a function. The function gets a name tag for your list, not a copy:

```python title="handover.py"
def add_tax(prices):
    prices.append("tax")

mine = [100, 200]
add_tax(mine)
print(mine)
```

```text
[100, 200, 'tax']
```

### Lists in lists, and the deep copy

A list can contain lists, for example a table with rows:

```python title="grid.py"
rows = [["harbour", 1240], ["station", 910]]
print(rows[1][0])

copy = rows.copy()
copy[0][1] = 0
print(rows)
```

```text
station
[['harbour', 0], ['station', 910]]
```

`rows[1][0]` reads from left to right: row 1, and in it, entry 0.

But look at the last line. We made a copy, and the original changed anyway! `copy()` made a new **outer** list. Its entries are arrows, and the arrows were copied. They point to the same inner lists. This is called a **shallow copy**. Think of copying a list of addresses: you have a second piece of paper now, but not a second set of houses.

If you want the houses, too:

```python title="deep.py"
import copy

rows = [["harbour", 1240], ["station", 910]]
safe = copy.deepcopy(rows)
safe[0][1] = 0
print(rows)
```

```text
[['harbour', 1240], ['station', 910]]
```

The same trap in another dress:

```python title="board.py"
board = [[0] * 3] * 2
board[0][0] = 9
print(board)

board = []
for _ in range(2):
    board.append([0] * 3)
board[0][0] = 9
print(board)
```

```text
[[9, 0, 0], [9, 0, 0]]
[[9, 0, 0], [0, 0, 0]]
```

`* 2` repeated the arrow, not the row. With the loop, each round makes a new row.

### Remove while you go through it

Here is the bug from the beginning, in small. We want to remove all machines in use:

```python title="skip.py"
machines = ["old1", "used1", "used2", "old2"]
for name in machines:
    if name.startswith("used"):
        machines.remove(name)
print(machines)
```

```text
['old1', 'used2', 'old2']
```

`used2` is still there. Why? The loop only remembers a **position**:

```scene
title The loop counts positions, and the entries move under it
a box 0,0 "old1" "position 0"
b box 33,0 "used1" "position 1"
c box 66,0 "used2" "position 2"
d box 100,0 "old2" "position 3"
f person 33,1.4 "The loop"
step The loop is at position 1 and finds `used1`. | f>b "look" blue | hi b
step `remove` takes it out. All entries behind it **move one place to the left**. So `used2` is at position 1 now. | c>b "moves" orange ; d>c "moves" orange | hi b,c
step The loop goes on to position 2. There is `old2` now. Nobody has ever looked at `used2`. | f>c "look" red | hi c
```

The right way is to build a **new** list with what should stay:

```python title="keep.py"
machines = ["old1", "used1", "used2", "old2"]
to_delete = []
for name in machines:
    if not name.startswith("used"):
        to_delete.append(name)
print(to_delete)
```

```text
['old1', 'old2']
```

This pattern is so common that Python has a short form for it, the **list comprehension**:

```python title="comp.py"
machines = ["old1", "used1", "used2", "old2"]
print([name for name in machines if not name.startswith("used")])
print([len(name) for name in machines])
```

```text
['old1', 'old2']
[4, 5, 5, 4]
```

Read it as: "a list of `name`, for each `name` in `machines`, if it does not start with `used`." The first part says what goes into the new list, and it may be calculated, as in the second line. Stage 2 has a whole page about it.

### Unpack and collect

```python title="unpack.py"
first, second, *rest = [1002, 910, 875, 640]
print(first, second, rest)

command, *arguments = "copy a.txt b.txt".split()
print(command, arguments)

numbers = [3, 4]
print(*numbers)
print([1, 2, *numbers, 5])
```

```text
1002 910 [875, 640]
copy ['a.txt', 'b.txt']
3 4
[1, 2, 3, 4, 5]
```

On the left side of `=`, the star collects all that is left into a list. In a call or in a new list, it does the opposite: it opens the list and puts its entries there one by one.

### All and any

"Are **all** servers up?" "Is **any** disk full?" You could write a loop with a flag. Or:

```python title="allany.py"
states = ["up", "up", "down"]
print(all([s == "up" for s in states]))
print(any([s == "down" for s in states]))
print(all([]))
```

```text
False
True
True
```

Look at the last line. `all` of an empty list is `True`, since there is no entry that fails. A check "all servers are up" with an empty list of servers says that everything is fine. **Check first that the list is not empty.** Real monitoring has failed for this reason.

### Tuples in detail

```python title="tup.py"
one = (5,)
notone = (5)
print(type(one), type(notone))

point = 3, 4
print(point)

server = ("10.0.0.5", 443)
server[1] = 80
```

```text
<class 'tuple'> <class 'int'>
(3, 4)
Traceback (most recent call last):
  File "/home/mira/python/tup.py", line 9, in <module>
    server[1] = 80
    ~~~~~~^^^
TypeError: 'tuple' object does not support item assignment
```

1. The **comma** makes the tuple, not the brackets. With one entry, you need it: `(5,)`.
2. `return a, b` in a function also gives a tuple. This is how a function returns two values.
3. A change is refused.

Why would you want something that cannot change? It is safe to hand it to others. It can be the key of a dictionary, on the next page. And it tells the reader: "these parts belong together, and that is all of them."

If you forget what index 1 means, a **named tuple** helps:

```python title="named.py"
from collections import namedtuple

Sale = namedtuple("Sale", ["branch", "amount"])
s = Sale("harbour", 1240)
print(s.branch, s.amount)
print(s)
```

```text
harbour 1240
Sale(branch='harbour', amount=1240)
```

The `Sale` on the left is your name for this new kind of tuple. The text `"Sale"` is what it shows when it is printed. The list names the parts. And `s.branch`, with a dot, reads one of them.

One trap: a tuple cannot change, but a list **in** it can. `entry = (["web"], 5)` allows `entry[0].append("db")`. With `entry[0] += ["db"]`, there is even an error **and** the list has changed, since Python first extends the list, and then fails at putting it back into the tuple. So use `append` there.

### What is fast, what is slow

A list lies in memory as one row of arrows, without gaps. So Python can jump to index 500,000 at once. But to put something in **at the front**, all others must move by one place. And to answer `x in a`, it must look at one entry after the other.

| Operation | Work with n entries |
| --- | --- |
| `a[i]`, `a.append(x)`, `a.pop()`, `len(a)` | Always the same, no matter how long the list is |
| `a.insert(0, x)`, `a.pop(0)`, `x in a`, `a.remove(x)`, `max(a)`, `a.copy()` | Grows with n: twice the entries, twice the time |
| `a.sort()` | A little more than n |

People write this as O(1), O(n) and O(n log n), read "order of n". It says how the work **grows**, not how long it takes.

Let us measure one of them. `timeit` runs a line many times:

```bash
python3 -m timeit -s 'a = list(range(100000))' '99999 in a'
python3 -m timeit -s 'a = set(range(100000))' '99999 in a'
```

```text title="Example run"
500 loops, best of 5: 662 usec per loop
10000000 loops, best of 5: 22.5 nsec per loop
```

After `-s` (setup) stands the preparation, here making the list. It is not measured. The last text is what is measured. "500 loops, best of 5" means: `timeit` ran it 500 times in a row, did this 5 times, and shows the best attempt, divided by 500.

`usec` is a millionth of a second, `nsec` a thousandth of that. The second line uses a **set**, and it is about 30,000 times faster. You get to know it on the next page.

If you need a queue, where new things come in at one end and leave at the other, take a `deque` (say "deck"). It is fast at both ends:

```python title="orders.py"
from collections import deque

orders = deque(["tea", "coffee"])
orders.append("cake")
print(orders.popleft())
print(orders)

last = deque(maxlen=3)
for n in range(10):
    last.append(n)
print(last)
```

```text
tea
deque(['coffee', 'cake'])
deque([7, 8, 9], maxlen=3)
```

With `maxlen`, old entries fall out by themselves. So you get "the last 3 lines", like `tail`, without keeping all of them.

## Worked example

**Problem:** from the sales of the month, Mira wants the best three days, the average, and all days that were more than 20 percent below the average.

1. **What goes in?** Pairs of a day and an amount. One thing with fixed parts is a tuple, and many of them are a list. So: a list of tuples.
2. **Estimate:** the amounts are around 900, so the average is, too. The limit is about 720.
3. **Write it:**

   ```python title="month.py"
   days = [
       ("2026-12-01", 910), ("2026-12-02", 875), ("2026-12-03", 1002),
       ("2026-12-04", 640), ("2026-12-05", 1320), ("2026-12-06", 1190),
       ("2026-12-07", 580), ("2026-12-08", 905),
   ]

   best = sorted(days, key=lambda day: day[1], reverse=True)[:3]
   print("Best days:")
   for place, (day, amount) in enumerate(best, start=1):
       print(f"  {place}. {day} {amount:>6}")

   average = sum([amount for _, amount in days]) / len(days)
   limit = average * 0.8
   print(f"Average {average:.0f}, limit {limit:.0f}")

   weak = [day for day, amount in days if amount < limit]
   print("Weak days:", ", ".join(weak))
   ```

   ```text
   Best days:
     1. 2026-12-05   1320
     2. 2026-12-06   1190
     3. 2026-12-03   1002
   Average 928, limit 742
   Weak days: 2026-12-04, 2026-12-07
   ```

4. **Read the parts that are new.** `(day, amount)` in the `for` line unpacks the tuple at once. `_` is the part that we do not need.
5. **What if the list is empty?** Then `len(days)` is 0, and the division fails. A real report begins with `if not days: print("no data")`.
6. **Was the original changed?** No. `sorted` and the comprehensions made new lists. `days` is still in the order of the calendar.

## Demo lab

Files are in
[`labs/programming/python/06-lists`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/06-lists).

You write `queue_desk.py`, a small waiting list for the counter. It reads commands in a loop.

1. `add NAME` puts somebody at the end. Answer: `NAME is number N`.
2. `vip NAME` puts somebody at the front. Answer: `NAME goes first`.
3. `next` takes the first one out. Answer: `NAME, please!`. If nobody waits: `Nobody is waiting`.
4. `leave NAME` removes a person. Answer: `Bye NAME`, or `NAME is not here`.
5. `list` prints all names in order, separated by a comma and a space. For an empty list, it prints `(empty)`.
6. An empty line ends the program. Everything else: `Unknown command`.

   ```text title="Example run"
   > add Anna
   Anna is number 1
   > add Ben
   Ben is number 2
   > vip Mira
   Mira goes first
   > list
   Mira, Anna, Ben
   > next
   Mira, please!
   > leave Ben
   Bye Ben
   > dance
   Unknown command
   >
   ```

7. Check it: `python3 check.py ~/python/queue_desk.py`. Expected: `6 of 6 correct`.

<details>
<summary>Solution</summary>

```python title="queue_desk.py" norun
waiting = []

while True:
    line = input("> ").strip()
    if not line:
        break
    match line.split():
        case ["add", name]:
            waiting.append(name)
            print(f"{name} is number {len(waiting)}")
        case ["vip", name]:
            waiting.insert(0, name)
            print(f"{name} goes first")
        case ["next"]:
            if waiting:
                print(f"{waiting.pop(0)}, please!")
            else:
                print("Nobody is waiting")
        case ["leave", name]:
            if name in waiting:
                waiting.remove(name)
                print(f"Bye {name}")
            else:
                print(f"{name} is not here")
        case ["list"]:
            print(", ".join(waiting) or "(empty)")
        case _:
            print("Unknown command")
```

`x or y` gives `x` if it counts as true, and otherwise `y`. An empty text counts as false, so you get `(empty)`. A chain of `if` and `elif` is just as good as `match`. For a few names, `insert(0, ...)` is no problem. For a million, take a `deque`.

</details>

## Exercises

**Recall**

1. What is the difference between `a.sort()` and `sorted(a)`?
2. What does `append([1, 2])` add, and what does `extend([1, 2])` add?
3. Which of these can change: list, text, tuple, number?

**Apply**

4. From `[3, 8, 1, 9, 4]`, make a new list with the doubled values of all numbers larger than 3.
5. Sort `["beans", "db", "cafe2", "web"]` by length, and with the same length by the alphabet.
6. Remove double entries from `["a", "b", "a", "c", "b"]` and keep the order of the first appearance. Use a loop.

**Troubleshoot**

7. `names = names.append("Lena")`, and later `'NoneType' object has no attribute 'append'`. Explain it.
8. A function gets a list and sorts it to find the largest entry. Afterwards, the order in the calling program is wrong. Name two repairs.
9. `if all([s == "up" for s in servers])` reports "all fine" while the network is down and the list could not be loaded. What is wrong?

**Design**

10. You store a point on a map, the servers of a rack, and the days of the week. List or tuple for each? Why?
11. A program keeps the last 1000 log lines in memory. Which type do you take?
12. Two lists: 50,000 users in the system, and 50,000 users who may stay. You want the difference. Why is `for u in users: if u not in stay` slow, and about how many comparisons are needed?

<details>
<summary>Solutions</summary>

1. `a.sort()` changes the list and gives `None`. `sorted(a)` gives a new list and leaves `a` alone.
2. One entry that is a list, or two entries.
3. Only the list.
4. ```python
   print([n * 2 for n in [3, 8, 1, 9, 4] if n > 3])
   ```

   ```text
   [16, 18, 8]
   ```

5. ```python
   print(sorted(["beans", "db", "cafe2", "web"], key=lambda n: (len(n), n)))
   ```

   ```text
   ['db', 'web', 'beans', 'cafe2']
   ```

6. ```python
   result = []
   for x in ["a", "b", "a", "c", "b"]:
       if x not in result:
           result.append(x)
   print(result)
   ```

   ```text
   ['a', 'b', 'c']
   ```

7. `append` changes the list and gives `None`. The name `names` is then tied to `None`. Write only `names.append("Lena")`.
8. In the function, use `sorted(...)` or simply `max(...)`. Or copy the list before. A function that changes what it gets should say so in its name.
9. `all` of an empty list is `True`. Check `if not servers:` first and report it as a fault.
10. A point: tuple, two fixed parts. The servers: list, since the number changes. The days of the week: tuple, because they never change.
11. `deque(maxlen=1000)`.
12. `not in` looks through the second list from the beginning each time. That is up to 50,000 times 50,000, so up to 2.5 billion comparisons. With a set for `stay`, it is 50,000 quick lookups. This is the next page.

</details>

## Break-fix scenario

Time limit: 20 minutes. `broken.py` in the lab directory should show the ranking and then the original order:

```python title="broken.py" norun
original = [["station", 910], ["harbour", 1240], ["closed", 0], ["empty", 0], ["market", 655]]
ranking = original

for row in ranking:
    if row[1] == 0:
        ranking.remove(row)

ranking = ranking.sort(key=lambda row: row[0], reverse=True)

for row in ranking:
    print(row[0], row[1])
print("First in the original:", original[0][0])
print("Rows in the original:", len(original))
```

**What Lena reports:** "It crashes. And before that, a branch with 0 was still in the ranking."

The right output:

```text title="Example run"
harbour 1240
station 910
market 655
First in the original: station
Rows in the original: 5
```

<details>
<summary>Solution</summary>

1. `ranking = original` is no copy. All changes hit the original, too.
2. Removing in the loop skips `empty`, which stands directly after `closed`. Build a new list instead. That also solves point 1: `ranking = [row for row in original if row[1] > 0]`.
3. `ranking.sort(...)` gives `None`. Leave out the assignment.
4. The key is the name (`row[0]`). For a ranking by sales, it must be `row[1]`.

```python title="fixed.py"
original = [["station", 910], ["harbour", 1240], ["closed", 0], ["empty", 0], ["market", 655]]
ranking = [row for row in original if row[1] > 0]
ranking.sort(key=lambda row: row[1], reverse=True)

for row in ranking:
    print(row[0], row[1])
print("First in the original:", original[0][0])
print("Rows in the original:", len(original))
```

```text
harbour 1240
station 910
market 655
First in the original: station
Rows in the original: 5
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Type the method that adds one entry at the end of a list. Only its name.
= append
= append()
= .append()
! `extend` adds each entry of another list.

? What does `a = a.sort()` do to your data?
- It sorts `a`
+ `a` is `None` afterwards
- Nothing
! Methods that change a list give `None`.

? `b = a` for a list `a`. How many lists are there?
+ One
- Two
- It depends on the length
! Two names, one list. A copy needs `a.copy()`.

? Type the result of `len([1, [2, 3], 4])`.
= 3
! The inner list is one entry.

? Which one creates a tuple with one entry?
- `(5)`
+ `(5,)`
- `[5]`
! The comma makes the tuple.

? You remove entries from a list while a `for` loop goes over it. What happens?
- Python stops with an error
+ Some entries are skipped
- The loop runs twice
! The entries move to the left, but the loop counts on.

? What is `all([])`?
+ `True`
- `False`
- `None`
! No entry fails. Check for an empty list first.

? What makes `sorted(files, key=len)` different from `sorted(files)`?
- It sorts only the short ones
+ It compares the lengths, and not the names
- It gives the lengths back
! The `key` is used only for comparing. You get the entries themselves.

? `copy = rows.copy()` for a list of lists, then `copy[0][0] = "x"`. Does `rows` change?
+ Yes, the inner lists are shared
- No, it is a copy
- Only if the lists are long
! It is a shallow copy. `copy.deepcopy` copies everything.

? Which operation becomes slower with a longer list?
- `a[5]`
- `a.append(1)`
+ `a.insert(0, 1)`
! All entries must move by one place.
```

## Common mistakes

- **`list` as a name** for your own list. Then the function `list()` is gone.
- **`a[len(a)]`**: the last index is `len(a) - 1`. Use `a[-1]`.
- **Changing a list that came from somebody else.** Copy first, or build a new one.
- **Building a list of a million entries only to add them up.** Stage 2 shows generators, which keep only one entry at a time.

## In production

- **An empty list is a special case.** "Delete everything that is not in the list of things to keep" with an empty list deletes everything. Add a check that stops if the list is suspiciously short.
- **APIs give pages.** The first answer contains 100 entries and a sign that there are more. If you use only the first list, it looks complete and is not.
- **Memory:** an entry in a list needs 8 bytes for the arrow, plus the value itself. Ten million texts can need a gigabyte and hit the limit of a container.
- **The order of results** from an API is often not promised. Sort before you compare two states, otherwise you see differences that are none.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Go: slices](/programming/go/05-slices/) | A slice is a window onto an array. Two windows can share the same data, a trap like "two names, one list", but harder to see |
| Rust | `Vec` is the list. The compiler allows either many readers or one writer, so the trap with two names cannot happen |

## Oral questions

1. *What happens at `b = a` with a list, and at `b = a.copy()`?* Strong answer: a second name against a new outer list with the same entries, and shallow against deep. ([Two names, one list](#two-names-one-list))
2. *Why should you not change a list while you go through it?* Strong answer: positions move, entries are skipped; build a new list. ([Remove while you go through it](#remove-while-you-go-through-it))
3. *List or tuple?* Strong answer: many of the same kind against fixed parts, change, use as a key. ([Tuples in detail](#tuples-in-detail))
4. *How do you sort servers by region and then by load, highest first?* Strong answer: a `key` that gives a tuple, with a minus for the number, or two stable sorts. ([Sort](#sort))
5. *Which list operations cost a lot with a million entries?* Strong answer: at the front, `in`, `remove`; and the alternatives set and deque. ([What is fast, what is slow](#what-is-fast-what-is-slow))

## Cheat sheet

| Task | How |
| --- | --- |
| New, empty | `[]` |
| Add one, add many | `a.append(x)`, `a.extend(b)` |
| Take out the last, by index, by value | `a.pop()`, `del a[i]`, `a.remove(x)` |
| Sort in place, sorted copy | `a.sort()`, `sorted(a)` |
| Sort by a rule | `sorted(a, key=lambda x: x[1], reverse=True)` |
| Copy, deep copy | `a.copy()`, `copy.deepcopy(a)` |
| Filter, transform | `[f(x) for x in a if x > 0]` |
| First and the rest | `first, *rest = a` |
| Is one, are all | `any([...])`, `all([...])` |
| Queue, last N | `deque()`, `deque(maxlen=N)` |

## Primary sources

- [Data structures](https://docs.python.org/3/tutorial/datastructures.html)
- [Sorting techniques](https://docs.python.org/3/howto/sorting.html)
- [`copy`](https://docs.python.org/3/library/copy.html), [`collections.deque`](https://docs.python.org/3/library/collections.html#collections.deque)

```next
You keep, sort, filter and copy many values, and you know why Lena's backup was no backup.
At the harbour, somebody has sent the list twice. You must notice it among 40,000 entries, and the search in the list takes minutes. Another type answers the same question in the blink of an eye.
/programming/python/07-dictionaries-and-sets/ | Dictionaries and sets
```
