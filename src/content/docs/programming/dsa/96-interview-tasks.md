---
title: Interview tasks
description: "Ten timed coding tasks as in a real interview, close to everyday work: logs, versions, alerts, start orders, folders, caches, patterns, routes, load and a small spreadsheet. Each with a test and a full solution."
sidebar:
  label: Interview tasks
  order: 96
---

*Tested with Python 3.14.6. All solutions pass the tests of the judge.*

```story
"No puzzles about frogs," says Lena. "These ten are from our own week." She turns the sheet round. "The café's log. The alarms that woke Mira five times in one night. And, at the very bottom, the spreadsheet that calculated itself in a circle."
```

In many interviews, the tasks do not come from LeetCode but from the work of the company. They sound longer and less exact, and part of the task is to ask. The ideas behind them are the ones that you know.

| | Task | Subject | Level | Time |
| --- | --- | --- | --- | --- |
| 1 | [Who gets the errors?](#task-1-who-gets-the-errors) | Counting, sorting | Basic | 15 min |
| 2 | [Which version is newer?](#task-2-which-version-is-newer) | Texts | Basic | 10 min |
| 3 | [Quiet alerts](#task-3-quiet-alerts) | Hash table | Basic | 15 min |
| 4 | [In which order do they start?](#task-4-in-which-order-do-they-start) | Graph, heap | Intermediate | 25 min |
| 5 | [Large folders](#task-5-large-folders) | Tree without a tree | Intermediate | 20 min |
| 6 | [A cache whose entries expire](#task-6-a-cache-whose-entries-expire) | Design | Intermediate | 35 min |
| 7 | [Patterns for file names](#task-7-patterns-for-file-names) | Dynamic programming | Intermediate | 30 min |
| 8 | [One voucher](#task-8-one-voucher) | Dijkstra with a state | Advanced | 35 min |
| 9 | [Share out the work fairly](#task-9-share-out-the-work-fairly) | Backtracking | Advanced | 35 min |
| 10 | [A small spreadsheet](#task-10-a-small-spreadsheet) | Design, graph | Advanced | 45 min |

## How it works

You need the [lab files](https://github.com/prasaisushant/learn/tree/main/labs/programming/dsa), as in all lessons:

```bash norun
cd ~/learn/labs/programming/dsa
python3 judge.py list 96
python3 judge.py new top_addresses
python3 judge.py top_addresses
```

`list 96` shows the ten names. `new` writes an empty file with the text of the task to `~/dsa/`. The last line tests your solution.

**Do it as in an interview:** set the watch, talk aloud, first the example by hand, then the plan with its cost, then the code. Run the judge only when you would say: "It is finished." Each solution ends with what an interviewer would like to hear, and what they would probably ask next.

## Task 1: who gets the errors?

**Goal.** Find the addresses with the most server errors in a log.

**Setup.** `python3 judge.py new top_addresses`

**Your task.** Each line is `address path status`. Return the k addresses with the most requests whose status is 500 or higher, the one with the most first. With equal numbers, the smaller text comes first. Lines with another number of parts are ignored.

**How to check.** `python3 judge.py top_addresses`

<details>
<summary>Show the solution</summary>

```python title="top_addresses.py"
from collections import Counter

def top_addresses(lines, k):
    errors = Counter()
    for line in lines:
        parts = line.split()
        if len(parts) == 3 and int(parts[2]) >= 500:
            errors[parts[0]] += 1
    return sorted(errors, key=lambda a: (-errors[a], a))[:k]

log = ["10.0.0.7 /pay 500", "10.0.0.9 /pay 200", "10.0.0.7 /pay 503", "broken line", "10.0.0.2 / 502"]
print(top_addresses(log, 2))
```

```text
['10.0.0.7', '10.0.0.2']
```

`(-errors[a], a)` sorts by number downwards, and by text upwards. `Counter.most_common(k)` is shorter, but with equal numbers it keeps the order of first occurrence, and that is not what is wanted here.

**Good to say.** O(n + m log m), with m different addresses. Broken lines are normal in real logs. In production, I would count them and not only skip them. And say it yourself before the other one finds it: a broken line that happens to have three parts would still stop this program at `int(...)`. Ask whether that can occur. If yes, check `parts[2].isdigit()` as well.

**They may ask next.** "The file has 200 GB." (Read line by line, so that only the counters are in memory. If even those are too many: split by hash of the address.)

</details>

## Task 2: which version is newer?

**Goal.** Compare two version numbers correctly.

**Setup.** `python3 judge.py new compare_versions`

**Your task.** Return -1 if a is older than b, 1 if it is newer, and 0 if both are the same. `1.9` is older than `1.10`. Missing parts count as 0, so `1.0` is the same as `1`. (Similar on LeetCode: 165.)

**How to check.** `python3 judge.py compare_versions`

<details>
<summary>Show the solution</summary>

```python title="compare_versions.py"
from itertools import zip_longest

def compare_versions(a, b):
    for x, y in zip_longest(a.split("."), b.split("."), fillvalue="0"):
        if int(x) != int(y):
            return 1 if int(x) > int(y) else -1
    return 0

print(compare_versions("1.9", "1.10"), compare_versions("1.0", "1"), compare_versions("2.0.1", "2"))
```

```text
-1 0 1
```

`zip_longest` goes on until the longer one is finished, and puts in `"0"` for what is missing.

**Good to say.** As texts, `"1.9" > "1.10"`, because the character 9 is larger than 1. This mistake is in many scripts, and it only shows itself with the tenth version.

**They may ask next.** "What about `2.0-rc1`?" (There are rules for this, semantic versioning: a preliminary version is older than the finished one. In practice, I would use a library, such as `packaging.version`, because all special cases are written down there. `sort -V` in the shell is right for plain numbers, but puts `2.0-rc1` after `2.0`.)

</details>

## Task 3: quiet alerts

**Goal.** Nobody should be woken five times by the same alarm.

**Setup.** `python3 judge.py new quiet_alerts`

**Your task.** `events` contains `[time, name]`, sorted by time. An alarm is sent only if none was **sent** for the same name within the last `pause` seconds. Exactly `pause` seconds later, it is allowed again. Return the events that are sent.

**How to check.** `python3 judge.py quiet_alerts`

<details>
<summary>Show the solution</summary>

```python title="quiet_alerts.py"
def quiet_alerts(events, pause):
    allowed_from = {}
    result = []
    for time, name in events:
        if time >= allowed_from.get(name, time):
            result.append([time, name])
            allowed_from[name] = time + pause
    return result

print(quiet_alerts([[1, "disk"], [2, "cpu"], [5, "disk"], [11, "disk"], [12, "cpu"]], 10))
```

```text
[[1, 'disk'], [2, 'cpu'], [11, 'disk'], [12, 'cpu']]
```

`allowed_from.get(name, time)` returns the present time for a name that has never occurred. Then the condition says `time >= time`, so the first alarm is always sent, without a special case.

**Good to say.** The important question is at the beginning: does the pause count from the last one **sent**, or from the last one that **occurred**? In the second case, an alarm that comes every five seconds would be sent only once and then never again. The text says "sent". O(n).

**They may ask next.** "The program runs for months. What about the memory?" (Names that never come again stay in the dictionary. Now and then, delete the entries whose time has passed.)

</details>

## Task 4: in which order do they start?

**Goal.** After a power failure, all services must start in the right order.

**Setup.** `python3 judge.py new start_order`

**Your task.** `needs` says for each service which others must run before it. Return an order. If several could be next, the smallest name comes first, so that the result is always the same. If there is a circle, return an empty list. Every service is a key.

**How to check.** `python3 judge.py start_order`

<details>
<summary>Show the solution</summary>

[Topological sort](/programming/dsa/28-topological-sort/), with a heap in place of the queue:

```python title="start_order.py"
import heapq

def start_order(needs):
    missing = {service: len(before) for service, before in needs.items()}
    waiting = {service: [] for service in needs}
    for service, before in needs.items():
        for b in before:
            waiting[b].append(service)
    ready = [s for s in needs if missing[s] == 0]
    heapq.heapify(ready)
    order = []
    while ready:
        service = heapq.heappop(ready)
        order.append(service)
        for w in waiting[service]:
            missing[w] -= 1
            if missing[w] == 0:
                heapq.heappush(ready, w)
    return order if len(order) == len(needs) else []

print(start_order({"web": ["db", "cache"], "db": [], "cache": [], "mail": ["db"]}))
print(start_order({"a": ["b"], "b": ["a"]}))
```

```text
['cache', 'db', 'mail', 'web']
[]
```

**Good to say.** O((V + E) log V), because of the heap. An order that is always the same is worth the log: otherwise, faults appear only sometimes.

**They may ask next.** "And if service `a` should start **as early as possible**?" This is not the same. The smallest name first can still leave `a` far behind, if `a` waits for `z`, and the others are free. The trick: turn all arrows round, always take the **largest** free name, and write the list from the back to the front. So everything that is not needed for `a` moves to the end.

**They may ask next.** "Start as many as possible at the same time." (Take out everything that is ready as one group, then the next group.) "Tell the user where the circle is." (DFS with three colours. The way on the stack is the circle.)

</details>

## Task 5: large folders

**Goal.** Which folders fill the disk? (What `du` does.)

**Setup.** `python3 judge.py new large_folders`

**Your task.** `files` contains `[path, size]`, for example `["/var/log/a", 5]`. The size of a folder is that of all files in it, at any depth. Return all folders with at least the size `limit`, sorted by name. The top folder is called `/`.

**How to check.** `python3 judge.py large_folders`

<details>
<summary>Show the solution</summary>

You could build a tree. But each file only has to give its size to all folders above it:

```python title="large_folders.py"
from collections import defaultdict

def large_folders(files, limit):
    size = defaultdict(int)
    for path, amount in files:
        size["/"] += amount
        parts = path.split("/")[1:-1]               # without the empty beginning and the file name
        folder = ""
        for part in parts:
            folder += "/" + part
            size[folder] += amount
    return sorted(f for f in size if size[f] >= limit)

print(large_folders([["/var/log/a", 5], ["/var/log/b", 7], ["/var/x", 1], ["/etc/y", 2]], 12))
```

```text
['/', '/var', '/var/log']
```

**Good to say.** O(number of files · depth). A real tree would be worth it if the sizes change later, or if one wants to walk through the folders.

**They may ask next.** "Only the deepest large folders, not `/` and `/var` as well." (Leave out a folder if one of its subfolders is in the result.) "What about hard links?" (Count each file only once: remember the inode numbers in a set.)

</details>

## Task 6: a cache whose entries expire

**Goal.** An LRU cache in which each entry also has a life span.

**Setup.** `python3 judge.py new ExpiringCache`

**Your task.** `put(key, value, now, life)` stores, and the entry is valid until **before** `now + life`. `get(key, now)` returns the value, or None. If there is no space for a new key, all expired entries go first. Only if none has expired, the one goes that was used longest ago. `put` and a successful `get` count as use. The times never go back.

**How to check.** `python3 judge.py ExpiringCache`

<details>
<summary>Show the solution</summary>

Two orders are needed: "used longest ago" (as in [LRU](/programming/dsa/42-design-problems/)), and "expires next" (a heap). If a key is stored again, its old entry in the heap is out of date. It is recognised because the times do not fit, and skipped:

```python title="ExpiringCache.py"
import heapq
from collections import OrderedDict

class ExpiringCache:
    def __init__(self, capacity):
        self.capacity = capacity
        self.data = OrderedDict()                     # key -> (value, end), oldest use first
        self.ends = []                                # heap of (end, key), may contain old ones

    def _clear(self, now):
        while self.ends and self.ends[0][0] <= now:
            end, key = heapq.heappop(self.ends)
            if key in self.data and self.data[key][1] == end:
                del self.data[key]

    def put(self, key, value, now, life):
        if key not in self.data and len(self.data) >= self.capacity:
            self._clear(now)
            if len(self.data) >= self.capacity:
                self.data.popitem(last=False)
        self.data[key] = (value, now + life)
        self.data.move_to_end(key)
        heapq.heappush(self.ends, (now + life, key))

    def get(self, key, now):
        if key not in self.data:
            return None
        value, end = self.data[key]
        if end <= now:
            del self.data[key]
            return None
        self.data.move_to_end(key)
        return value

c = ExpiringCache(2)
c.put("a", 1, 0, 10)
c.put("b", 2, 1, 2)
print(c.get("b", 2))
c.put("c", 3, 3, 9)
print(c.get("a", 4), c.get("b", 4), c.get("a", 10))
```

```text
2
1 None None
```

At time 3, b has expired, so a may stay, although it was used longer ago.

**Good to say.** `get` is O(1), `put` O(log n) on average. Each entry goes into the heap once and out once. `now` as an argument, and not the clock inside: this makes the class testable without waiting.

**They may ask next.** "The heap grows if the same key is stored a million times." (True. When it has more than twice as many entries as the cache, build it anew from the valid ones.)

</details>

## Task 7: patterns for file names

**Goal.** Write what the shell does with `*.log`.

**Setup.** `python3 judge.py new fits_pattern`

**Your task.** Does the pattern fit the whole name? `?` stands for exactly one character, `*` for any number of them, also none. (Similar on LeetCode: 44, Wildcard Matching. Hard.)

**How to check.** `python3 judge.py fits_pattern`

<details>
<summary>Show the solution</summary>

State: do the first i characters of the name fit the first j of the pattern? ([Two texts](/programming/dsa/35-dp-grids-and-texts/).) The two rules:

- **A normal character or `?`:** the last characters must fit each other, and everything before them must fit as well. So look at the cell **diagonally** to the left above.
- **`*`:** either it is empty, then the cell **above** counts (the pattern without the star). Or it swallows one more character of the name, then the cell **to the left** counts (the same star, a name that is shorter by one).

```algo
title The name "ab.log" and the pattern "*.log"
grid 1 _ _ _ _ _ _ / _ _ _ _ _ _ _ / _ _ _ _ _ _ _ / _ _ _ _ _ _ _ / _ _ _ _ _ _ _ / _ _ _ _ _ _ _
cols empty a b . l o g
names empty * . l o g
step 1 means "fits". The empty pattern fits only the empty name. | mark blue 0:0
step The star: empty fits (from above). And then each cell fits because of its left neighbour. | set 1:0=1 1:1=1 1:2=1 1:3=1 1:4=1 1:5=1 1:6=1 | mark blue 0:0; green 1:0-1:6
step The point fits only a point. Diagonally above it, there is a 1. | set 2:3=1 | mark blue 1:2; green 2:3
step l, o and g go down diagonally in the same way. | set 3:4=1 4:5=1 5:6=1 | mark blue 2:3; green 3:4,4:5,5:6 | note the last cell is the answer: it fits
```

The program keeps only one row, and overwrites it. For the star, `fits[i]` is still the old value (above) and `fits[i - 1]` already the new one (left), so it walks from the left. For a normal character it needs the **old** value on the left (diagonal), so it walks from the right. `p in ("?", name[i - 1])` says: p is a question mark, or exactly this character.

```python title="fits_pattern.py"
def fits_pattern(name, pattern):
    fits = [True] + [False] * len(name)              # the empty pattern fits only the empty name
    for p in pattern:
        if p == "*":
            for i in range(1, len(name) + 1):
                fits[i] = fits[i] or fits[i - 1]     # once possible, always possible
        else:
            for i in range(len(name), 0, -1):        # from the right: the value of the row before
                fits[i] = fits[i - 1] and p in ("?", name[i - 1])
            fits[0] = False
    return fits[-1]

print(fits_pattern("access.log", "*.log"), fits_pattern("access.log.1", "*.log"), fits_pattern("web12", "web??"))
```

```text
True False True
```

**Good to say.** O(n · m). Trying everything at each star would be exponential in the worst case. The direction of the inner loop is the one from the [knapsack](/programming/dsa/36-knapsack/).

**They may ask next.** "Can it be done with less memory?" (Yes, with two fingers: remember the last star, and after a mismatch, let it swallow one more character. O(1) memory, and usually very quick.) "And in production?" (`fnmatch` in Python.)

</details>

## Task 8: one voucher

**Goal.** The cheapest way, and for one road you pay only half.

**Setup.** `python3 judge.py new with_voucher`

**Your task.** Places 0 to n - 1, roads `[a, b, price]`, usable in both directions, all prices even. Once, you may pay half of a road's price. Return the lowest price from `start` to `goal`, or -1.

**How to check.** `python3 judge.py with_voucher`

<details>
<summary>Show the solution</summary>

The tempting wrong way: find the cheapest way, and use the voucher on its most expensive road. A counterexample: a direct road costs 80, and a detour costs 30 + 30. The detour is the cheapest way, and costs 45 with the voucher. The direct road costs only 40 with it.

Right: the state is **(place, voucher still there?)**. Imagine the map twice, one above the other. Above, you still have the voucher. Using it is a road that leads **down** to the other map, at half the price. No road leads up again:

```algo
title Two maps: above with the voucher, below without it
node a 10,1 "0"
node b 50,0 "1"
node c 90,1 "2"
node d 10,3 "0'"
node e 50,4 "1'"
node f 90,3 "2'"
link a b "30"
link b c "30"
link a c "80"
link d e "30"
link e f "30"
link d f "80"
step Start at the top left. Above, everything costs the full price. | mark blue a; gray d,e,f
step Each road also exists as a way down, for half the price. The direct one: 80 / 2 = 40. | link a>f "40" | mark blue a; green f | edge green a-f

step With the detour: 15 down to 1', then 30. Together 45. | link a>e "15" | mark blue a,e; orange f | edge orange a-e e-f | note 40 is less than 45
```

Dijkstra goes through these 2n states, and does not even notice that it is two maps:

```python title="with_voucher.py"
import heapq

def with_voucher(n, roads, start, goal):
    near = [[] for _ in range(n)]
    for a, b, price in roads:
        near[a].append((b, price))
        near[b].append((a, price))
    best = [[float("inf")] * 2 for _ in range(n)]     # best[place][used]
    best[start][0] = 0
    heap = [(0, start, 0)]
    while heap:
        cost, place, used = heapq.heappop(heap)
        if place == goal:
            return cost
        if cost > best[place][used]:
            continue
        for there, price in near[place]:
            options = [(cost + price, used)]
            if not used:
                options.append((cost + price // 2, 1))
            for new, u in options:
                if new < best[there][u]:
                    best[there][u] = new
                    heapq.heappush(heap, (new, there, u))
    return -1

print(with_voucher(4, [[0, 1, 4], [1, 3, 10], [0, 2, 6], [2, 3, 6]], 0, 3))
print(with_voucher(3, [[0, 2, 80], [0, 1, 30], [1, 2, 30]], 0, 2))
```

```text
9
40
```

**Good to say.** "What do I need to know besides the place?" is the question that leads to the state. The cost doubles, and no more.

**They may ask next.** "k vouchers?" (The state is place and number of used ones: k + 1 layers.)

</details>

## Task 9: share out the work fairly

**Goal.** The busiest worker should have as little as possible to do.

**Setup.** `python3 judge.py new fair_split`

**Your task.** Give each job to exactly one worker. Return the smallest possible load of the busiest one. There are at most 14 jobs. (Similar on LeetCode: 1723. Hard.)

**How to check.** `python3 judge.py fair_split`

<details>
<summary>Show the solution</summary>

The limit of 14 says: trying is allowed, if it is done cleverly. [Backtracking](/programming/dsa/32-backtracking/) with three cuts:

```python title="fair_split.py"
def fair_split(sizes, workers):
    sizes = sorted(sizes, reverse=True)               # 1. the largest first
    load = [0] * workers
    best = sum(sizes)

    def go(i):
        nonlocal best
        if i == len(sizes):
            best = max(load)
            return
        tried = set()
        for w in range(workers):
            if load[w] in tried or load[w] + sizes[i] >= best:    # 2. the same load again, 3. no better
                continue
            tried.add(load[w])
            load[w] += sizes[i]
            go(i + 1)
            load[w] -= sizes[i]

    go(0)
    return best

print(fair_split([3, 2, 3], 3), fair_split([1, 2, 4, 7, 8], 2))
```

```text
3 11
```

`best = max(load)` needs no comparison: whoever arrives at the bottom was better at each step.

**Good to say.** Two workers with the same load are interchangeable, so I need to try only one of them. This is the strongest of the three cuts. A second good way: sets as bits (DP over which jobs are done), 3ⁿ · workers. Why 3? For each worker, each job is in one of three situations: given away earlier, given to this worker, or still open.

**They may ask next.** "And for 10,000 jobs?" (Not exactly, but well: the largest first, always to the least busy worker, with a heap. It is never more than a third above the optimum.)

</details>

## Task 10: a small spreadsheet

**Goal.** Cells that depend on others, and always show the right value.

**Setup.** `python3 judge.py new Sheet`

**Your task.** `set(cell, number)` writes a number, and removes a formula if there was one. `total(cell, cells)` makes the cell the sum of the others (one may occur several times), and returns True. If this would create a circle, nothing changes, and it returns False. `get(cell)` returns the present value. Empty cells count as 0. (Similar on LeetCode: 631. Hard.)

**How to check.** `python3 judge.py Sheet`

<details>
<summary>Show the solution</summary>

First the question that decides everything: calculate **when writing**, or **when reading**? When writing, each change must be passed on to all dependent cells, in the right order. When reading, one goes back to the numbers. This is simpler, and with a memory per call, it is quick enough:

```python title="Sheet.py"
class Sheet:
    def __init__(self):
        self.number = {}
        self.formula = {}

    def set(self, cell, number):
        self.formula.pop(cell, None)
        self.number[cell] = number

    def _reaches(self, start, goal):
        """Does the value of start depend on goal?"""
        stack, seen = [start], set()
        while stack:
            cell = stack.pop()
            if cell == goal:
                return True
            if cell not in seen:
                seen.add(cell)
                stack.extend(self.formula.get(cell, []))
        return False

    def total(self, cell, cells):
        if any(self._reaches(c, cell) for c in cells):
            return False
        self.number.pop(cell, None)
        self.formula[cell] = list(cells)
        return True

    def get(self, cell):
        known = {}

        def value(c):
            if c not in known:
                if c in self.formula:
                    known[c] = sum(value(d) for d in self.formula[c])
                else:
                    known[c] = self.number.get(c, 0)
            return known[c]

        return value(cell)

s = Sheet()
s.set("a", 2)
print(s.total("b", ["a", "a"]), s.total("c", ["b", "a"]), s.get("c"))
s.set("a", 5)
print(s.get("c"), s.total("a", ["c"]), s.get("a"))
```

```text
True True 6
15 False 5
```

Without `known`, a chain in which each cell contains the one before it **twice** would take 2ⁿ steps. The large test does exactly this, with 40 cells.

**Good to say.** Which operation is more frequent? A real spreadsheet is read all the time (it is on the screen), so it calculates when writing: changed cells are marked as out of date, and calculated in topological order. Say both ways before you choose one.

**They may ask next.** "Two people write at the same time." (A lock around `total`: checking for a circle and entering the formula must not be separated.) "A chain of 100,000 cells?" (The recursion ends with an error. Topological order in a loop.)

</details>

## How did it go?

| Solved within the time, without help | What it says |
| --- | --- |
| 1 to 3 | You are ready for a first job with programming |
| 1 to 7 | You are ready for most interviews |
| all ten | You could conduct the interview |

Write down for each unsolved one **which thought** was missing, and repeat it after a day and a week. The [cheat sheet](/programming/dsa/99-cheat-sheet/) has the most important templates on one page.
