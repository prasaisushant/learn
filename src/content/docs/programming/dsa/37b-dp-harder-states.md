---
title: Harder states
description: When one or two numbers per place are not enough. Runs, partners, rows per node, digits, whole groups, and covering a board.
sidebar:
  label: Harder states
  order: 37.5
---

*Tested with Python 3.14.6. Time: about 130 minutes with the lab.*

```story
"I have the state," says Lena. "The place, and whether I am working today."
"And if nobody may be sent home before the third day?" asks Mira.
Lena stops. The note for her colleague is suddenly too short. "Then they must also know **since when** I have been working." She crosses out one line, and writes three. Then she crosses out the three as well. "No. I count the whole run on the day on which it ends."
```

```guess
? How many numbers up to 1,000,000,000,000,000,000 have only different digits? What does a program need for the answer?
- A few years
- About an hour
+ Less than a second
! A number is a row of digits. Whoever fills the places from left to right needs to remember only very little about the digits before. There are fewer than 50,000 different notes.
```

## The basics first

[Lesson 37](/programming/dsa/37-dp-advanced/) had simple states: one place, a piece, a node. The method on this page is still the same: **what is the shortest note with which a colleague can go on?** Only the note becomes richer:

| The problem says ... | The note is ... |
| --- | --- |
| "at least 3 days in a row" | the best total, and nothing is going on right now |
| things disappear in pairs | a piece from i to j; ask for the partner of the first one |
| "exactly k connected nodes" | a whole **row** per node: the best for 1, 2, 3, ... |
| "how many numbers up to N ..." | what the digits so far have done |
| "into as few groups as possible" | the set of things that are done |
| "cover the board" | which of the next cells are already covered |

### If a situation lasts several days

> `gain[i]` says what day i brings, perhaps something negative. You may work in runs, and each run lasts **at least 3 days**. Between the runs, you rest and get nothing. What is the best total? `[2, -1, 4, -9, 3, 3, -1, 2]` gives 12: days 0 to 2 bring 5, days 4 to 7 bring 7.

Two numbers per day would now be too few: "I am in a run" does not say how long it has lasted. But a whole run can be added at once, when it **ends**. Its gain is a difference of prefix sums, `before[i + 1] - before[s]`, if it goes from day s to day i.

- `ready[d]`: the best total from the first d days, and **no run is going on**. This is the state.
- Decision on day i: rest, then `ready[i]`. Or a run ends today that began on day s: `ready[s] + before[i + 1] - before[s]`.
- `before[i + 1]` is the same for all s. So only the largest `ready[s] - before[s]` counts, and it is carried along in one variable, as in [cut into groups](/programming/dsa/34-dynamic-programming/#cut-into-groups).
- The minimum length only means: a beginning s may take part when 3 days have passed.

```python title="best_runs.py"
def best_runs(gain, least=3):
    before = [0]
    for x in gain:
        before.append(before[-1] + x)
    ready = [0] * (len(gain) + 1)
    begin = float("-inf")                                # the largest ready[s] - before[s] so far
    for i in range(len(gain)):
        s = i - least + 1                                # from today on, a run from s is long enough
        if s >= 0:
            begin = max(begin, ready[s] - before[s])
        ready[i + 1] = max(ready[i], before[i + 1] + begin)
    return ready[-1]

print(best_runs([2, -1, 4, -9, 3, 3, -1, 2]), best_runs([5, 5, -20]))
```

```text
12 0
```

If you must rest for 4 days after each run, look at `ready[max(0, s - 4)]` when beginning a run on day s. (`max(0, ...)`, because before the very first run no rest is needed, and because a negative place would silently read from the end of the list.) If at most k runs are allowed, there is one list `ready` for each number of runs.

:::tip[First visit?]
This page is for people who are at home in [lesson 37](/programming/dsa/37-dp-advanced/). Take one problem per day. The runs above, the digits and the whole groups come up most often. The boards and the fee are rare.
:::

## Why this matters

A hospital plans night shifts: never fewer than two in a row, never more than five. A cloud provider packs machines onto as few servers as possible. A compiler decides where to put the brackets in a long calculation. All of these are too large for trying, and too crooked for a greedy rule.

In interviews, these problems are the last ones of a hard round. Nobody expects a perfect program. What counts is that you can say **what the state is**, and why it is enough.

## Objectives

After this page you can:

- handle rules such as "at least 3 days in a row"
- solve problems in which things disappear in pairs
- let a node of a tree report a whole row
- count numbers with a property, digit by digit
- divide a few things into as few groups as possible
- find the best search tree for known frequencies

## Prerequisites

- [Advanced dynamic programming](/programming/dsa/37-dp-advanced/): pieces, trees, sets as bits
- [Prefix sums](/programming/dsa/10-prefix-sums/)
- `1 << k` is a number in which only bit k is on: the set that contains only k. `s & m` keeps what is in both, `s | m` puts together, `s ^ m` switches the bits of m. The [next lesson](/programming/dsa/38-bits/) explains it in depth.

## Mental model

```mermaid
flowchart TB
  A["Which rule is awkward?"] --> B["it looks back over several steps"]
  A --> C["two things belong together"]
  A --> D["a number is divided among branches"]
  A --> E["it speaks about digits"]
  A --> F["it speaks about groups or a board"]
  B --> B1["add the whole run when it ends"]
  C --> C1["ask for the partner"]
  D --> D1["a row per node, joined like a knapsack"]
  E --> E1["place, limit, begun, property"]
  F --> F1["a set as bits"]
```

Think of a relay race. The runner hands over a small stick, not a report about the last lap. If the next runner has to ask a question, something was missing on the stick. If they never look at something, it can go.

## In depth

### Who is my partner?

In lesson 37, a piece from i to j was solved with the question "which cut is the last one?", or "which balloon is the last one?" There is a third good question.

> A text of brackets, `()` and `[]`. How few must be deleted until it is correct? `([)]`: 2. `(()`: 1.

With **one** kind of bracket, counting is enough. With two kinds, a stack fails: at `([)`, it cannot know whether the `[` or the `(` is the wrong one. So look at the **first** letter of the piece i to j. Either it is deleted. Or it gets a partner k, further to the right. Then the brackets i and k are a wall: what lies between them and what lies behind k no longer have anything to do with each other.

```algo
title The first bracket and its partner k
array ( [ ] ) [ ) ]
step The piece from i = 0 to j = 6. What happens to the first bracket? | mark orange 0
step First possibility: delete it. That costs 1, and the piece from 1 to 6 is left. | mark red 0; blue 1-6
step Second: its partner is k = 3. The inside (1 to 2) and the rest (4 to 6) are two problems of their own. | mark green 0,3; blue 1-2; purple 4-6 | note inside 0, rest 1
step Third: its partner is k = 5. Then the inside goes from 1 to 4, and the rest is only the 6. | mark green 0,5; blue 1-4; purple 6 | note inside 2, rest 1
step The cheapest one counts. | mark green 0,3 | note 0 + 1 = 1
```

```python title="fewest_deletions.py"
from functools import cache

def fewest_deletions(text):
    partner = {"(": ")", "[": "]"}

    @cache
    def f(i, j):                                        # the piece from i to j, both included
        if i > j:
            return 0
        best = 1 + f(i + 1, j)                          # delete the first one
        for k in range(i + 1, j + 1):
            if partner.get(text[i]) == text[k]:
                best = min(best, f(i + 1, k - 1) + f(k + 1, j))
        return best

    return f(0, len(text) - 1)

print(fewest_deletions("([)]"), fewest_deletions("(()"), fewest_deletions("([])[)]"))
```

```text
2 1 1
```

**The signal:** things disappear in pairs or together with an equal one, the rest moves together, and it is not certain who belongs to whom. Relatives: 546 (remove boxes) and 664 (strange printer).

### When a node must report a whole row

> The people of a company are a tree. Choose **exactly k** people who hang together: each one except the topmost is chosen together with their boss. Each person brings a value. What is the greatest sum?

One or two numbers are no longer enough. The boss must divide the k places among the children: 2 to the left one, 1 to the right one? So each node reports a **row**: `row[j]` is the best sum of exactly j connected people with this node on top. `row[0] = 0` means: nobody from here.

The boss begins with `[0, own value]` and takes in one child after the other. That is a small knapsack: i people from what I have so far, j from this child: `new[i + j] = max(mine[i] + child[j])`.

```algo
title Each node reports a row: best sum for exactly 0, 1, 2, ... people
tree 5 1 4 10
step The leaves: nobody (0), or only themselves. | mark blue 10,4 | label 10=[0,10] 4=[0,4]
step The 1 takes in the 10. With two people: 1 + 10. | mark green 1; blue 10 | label 1=[0,1,11] 10=[0,10] 4=[0,4]
step The 5 begins with [0,5] and takes in the row of the 4. Two people: 5 + 4 = 9. | mark green 5; blue 4 | label 5=[0,5,9] 1=[0,1,11] 4=[0,4]
step Then the row of the 1. Two people: 5 + 1 = 6, the 9 is better. Three: 5 + 11 = 16, better than 9 + 1. Four: 9 + 11 = 20. | mark green 5; blue 1 | label 5=[0,5,9,16,20] 1=[0,1,11] 4=[0,4]
step For k = 2, the best is not at the root: 1 and 10 give 11. So look at place k in EVERY row. | mark orange 1,10 | note k = 2: 11, k = 3: 16
```

```python title="best_crew.py"
def best_crew(boss, value, k):
    """boss[v] is always smaller than v, and boss[0] is -1."""
    rows = [[0, x] for x in value]
    best = float("-inf")
    for v in range(len(value) - 1, -1, -1):             # children come before their boss
        child = rows[v]
        if len(child) > k:
            best = max(best, child[k])
        if v == 0:
            break
        mine = rows[boss[v]]
        size = min(k, len(mine) + len(child) - 2)
        new = [0] + [float("-inf")] * size
        for i in range(1, len(mine)):                   # from 1: the boss must be among them
            for j in range(min(len(child), k - i + 1)):
                new[i + j] = max(new[i + j], mine[i] + child[j])
        rows[boss[v]] = new
        rows[v] = None                                  # no longer needed
    return best

print([best_crew([-1, 0, 0, 1], [5, 1, 4, 10], k) for k in (1, 2, 3, 4)])
```

```text
[10, 11, 16, 20]
```

- **The numbers of the people:** `boss[v]` must be smaller than v, so that children come before their boss when we count backwards. If it is not so, or if the tree is given as nodes with links, walk once from the root, write down the order, and go through this order backwards.
- **`size`:** a row of length L stands for up to L - 1 people. Two rows together: (length - 1) + (length - 1) people, but never more than k.
- **`k - i + 1`:** if i people come from here, at most k - i may come from the child.

**What does it cost?** It looks like O(n · k²), but it is less. A row is never longer than its subtree. If a part with 3 people meets a child with 4, that is about 3 · 4 steps: one for each **pair** (one from here, one from there). And each pair of people in the company meets only once, at the place where their two branches come together. So all merges together take at most about n² steps, and with rows cut off at k, only about n · k.

**The signal:** "exactly k connected nodes in a tree", or "a budget that is divided among branches".

### Digit by digit

> How many numbers from 1 to N have only **different** digits? N can have 18 digits. (On LeetCode: 2376, Count Special Integers. Hard.)

Counting them one by one is impossible. But a number is only a **row of digits**, and we can fill the places from left to right, like the wheels of a lock. What must I know when I stand at place i?

1. **Am I still at the limit?** If N = 327 and I began with a 3, the next digit may only be 0 to 2. If I began with a 1 or 2, I am already smaller, and everything is allowed, for ever.
2. **What matters for the property?** Here: which digits have been used (a set as a number with 10 bits, lesson 38). For "the digit sum is divisible by 7", it would be the sum modulo 7.
3. **Has the number begun?** 27 is written as 027 here. This 0 in front is no digit of the number. It must not count as "used".

```algo
title All numbers up to 327, place by place
node r 50,0 "???"
node a 12,1 "0??"
node b 40,1 "1??"
node c 62,1 "2??"
node d 90,1 "3??"
node e 62,2 "30?"
node f 80,2 "31?"
node g 99,2 "32?"
link r a
link r b
link r c
link r d
link d e
link d f
link d g
step The first digit can be 0 to 3. | mark blue r | edge orange r-d
step With 0, 1 or 2, we are below the limit. The other places are free: 0 to 9. | mark green a,b,c; orange d
step With 3, we are still at the limit. The next digit can only be 0 to 2. | mark orange d; green e,f
step Only one single way always stays at the limit: 3, 2, 7. All others become free sooner or later. | mark orange r,d,g | edge orange r-d d-g | note that is why there are so few states
```

```python title="different_digits.py"
from functools import cache

def up_to(limit):
    """How many numbers from 1 to limit have only different digits, and what is their sum?"""
    digits = str(limit)

    @cache
    def fill(i, used, at_limit, begun):
        if i == len(digits):
            return (1, 0) if begun else (0, 0)
        count = total = 0
        worth = 10 ** (len(digits) - 1 - i)                   # what a digit at this place is worth
        top = int(digits[i]) if at_limit else 9
        for d in range(top + 1):
            now_begun = begun or d > 0
            if now_begun and used >> d & 1:                   # is bit d on?
                continue                                      # already used
            now_used = used | 1 << d if now_begun else 0      # switch bit d on
            c, t = fill(i + 1, now_used, at_limit and d == top, now_begun)
            count += c
            total += t + d * worth * c                        # this digit stands in c numbers
        return count, total

    return fill(0, 0, True, False)

def different_digits(low, high):
    return up_to(high)[0] - up_to(low - 1)[0]

print(up_to(20), different_digits(10, 327), up_to(10**18)[0])
```

```text
(19, 199) 247 8877690
```

The set of used digits is one number: bit d is on if the digit d has been used. `used >> d & 1` moves bit d to the very end and looks only at this one: 1 means used. `used | 1 << d` is the same set, plus the digit d. For example, after the digits 0 and 2, `used` is 101 in binary. `101 >> 2` is 1, so the 2 is used. (More about this in the [next lesson](/programming/dsa/38-bits/).)

The recipe consists of parts that you can exchange:

- **From low to high:** `up_to(high) - up_to(low - 1)`, as with prefix sums.
- **Only the number of them:** return one value. **Their sum, too:** return a pair. A digit d at a place worth 100 gives 100 · d to **each** of the c numbers that follow.
- **If zeros in front do no harm** (the digit sum, for example), leave out `begun`.
- **The property itself may be a set.** "Can the digits be divided into two groups with equal sums?" Then the state is: which differences between the two groups are possible so far? After the digits 3 and 1, they are {2, 4}: 3 - 1 and 3 + 1. Then comes a 2, and each difference can grow or shrink by 2: {0, 4, 2, 6}. If 0 is in the set at the end, it works. Pack the set into the bits of one number. It sounds like a lot, but few different sets really appear.

**Cost:** places · states of the property · 2 · 2 · 10 digits. Here 18 · 1,024 · 40, and most of these states never come up.

**The signal:** "how many numbers from low to high ...", limits like 10¹⁸, and a condition on the **digits**. Its small brother with only one flag was the last-but-one exercise of [lesson 37](/programming/dsa/37-dp-advanced/#exercises).

### Whole groups at once

> Tasks take `hours[i]`. One day has `limit` hours. A task must not be split over two days. How few days are enough? Up to 14 tasks. (On LeetCode: 1986, Minimum Number of Work Sessions to Finish the Tasks. Medium.)

Few things, and you must know **which** have been done: a state per set, as with [the courier](/programming/dsa/37-dp-advanced/#worked-example) in lesson 37. But here, one step is not a single task, but a **whole group** (one day). So go through all groups that can be taken from what is left:

```python title="fewest_days.py"
def fewest_days(hours, limit):
    n = len(hours)
    full = (1 << n) - 1
    total = [0] * (full + 1)                          # the hours of each set
    for s in range(1, full + 1):
        low = s & -s                                  # its lowest member
        total[s] = total[s ^ low] + hours[low.bit_length() - 1]

    best = [0] + [n] * full
    for s in range(1, full + 1):
        low = s & -s
        group = s
        while group:                                  # every part of s
            if group & low and total[group] <= limit:
                best[s] = min(best[s], best[s ^ group] + 1)
            group = (group - 1) & s
    return best[full]

print(fewest_days([1, 2, 3], 3), fewest_days([3, 1, 3, 1, 1], 8), fewest_days([5, 4, 3, 3], 8))
```

```text
2 2 2
```

Follow the bits with the set s = 110 (the tasks 1 and 2):

- **`s & -s` is the lowest 1 alone.** -s has the same bits as s up to the lowest 1, and the opposite ones above it (more in the [next lesson](/programming/dsa/38-bits/)). So only this one is left: 010.
- **`s ^ low` switches it off:** 110 without 010 is 100. The hours of the smaller set are already known. Add the hours of the one task.
- **`low.bit_length() - 1` is its number.** 010 without the 0 in front needs 2 binary digits, so it is task 1.

And three ideas:

- **`(group - 1) & s` gives the next smaller part of s.** Subtracting 1 turns the lowest 1 off, and all bits below it on. `& s` keeps only those that belong to s. For s = 101: 101, 100, 001, 000.
- **`group & low`:** the first task that is left must be done on some day. So let it be this one. Otherwise, the same division into days would be counted in every order.
- **The cost is 3ⁿ,** and not 4ⁿ: for each task, there are three possibilities: not in s, in s but not in the group, in the group. 3¹⁴ is about 5 million, 3¹⁶ is 43 million. So up to about 15 things.

**The signal:** "divide a few things into as few groups as possible", or "into exactly k teams", and whether a group is allowed can be checked for each group on its own.

**Even quicker, if a day can be filled one task at a time.** Then the state is only the set, and its value is a pair: (number of days, hours used on the last day). A smaller pair is always better: one day less is worth more than an emptier last day, because you could simply begin a new day. Which task came last?

```python title="fewest_days_quick.py"
def fewest_days_quick(hours, limit):
    n = len(hours)
    best = [(1, 0)]                                       # no task: day 1, nothing used
    for s in range(1, 1 << n):
        options = []
        for k in range(n):
            if s >> k & 1:                                # task k was the last one
                days, used = best[s ^ (1 << k)]
                if used + hours[k] <= limit:
                    options.append((days, used + hours[k]))
                else:
                    options.append((days + 1, hours[k]))
        best.append(min(options))
    return best[-1][0]

print(fewest_days_quick([1, 2, 3], 3), fewest_days_quick([3, 1, 3, 1, 1], 8), fewest_days_quick([5, 4, 3, 3], 8))
```

```text
2 2 2
```

That is 2ⁿ · n steps: for 14 tasks, 230,000 in place of 5 million. Python compares two pairs by their first number, and only if these are equal by the second one. That is exactly the order we need.

## Worked example

**Problem: The shortest way to a dish.** A menu on a screen is a search tree. The dishes have an alphabetical order, and `asked[i]` says how often dish i is looked for. A dish at the root needs 1 step, one level below 2 steps, and so on. How few steps are needed altogether, with the best tree? `[34, 8, 50]` gives 142.

1. **Greedy?** "The most frequent one to the top." For `[34, 8, 50]`, that is the 50 at the top, below it the 34, then the 8: 50 + 2 · 34 + 3 · 8 = 142. Here it is right. For `[10, 12, 11]`, it is right as well. But for `[5, 6, 7, 8]`, the 8 at the top would lead to a chain: 8 + 14 + 18 + 20 = 60. The best tree has the 7 at the top, and 50. So greedy is out.
2. **State:** in a search tree, each subtree contains neighbouring keys. So `f(i, j)`: the best for the dishes i to j.
3. **Decision:** which dish k is the root of the piece? Left of it are i to k - 1, right of it k + 1 to j.
4. **The trick with the levels.** If a tree is hung below a new root, **all** its dishes move one level down. Each one then costs its frequency once more. The root itself also costs its frequency once. So together: the sum of the whole piece, whatever the root is.
5. `f(i, j) = sum(i to j) + min over k of f(i, k - 1) + f(k + 1, j)`. Empty piece: 0.

```python title="best_menu.py"
from functools import cache
from itertools import accumulate

def best_menu(asked):
    before = [0, *accumulate(asked)]

    @cache
    def f(i, j):
        if i > j:
            return 0
        below = min(f(i, k - 1) + f(k + 1, j) for k in range(i, j + 1))
        return before[j + 1] - before[i] + below

    return f(0, len(asked) - 1)

print(best_menu([34, 8, 50]), best_menu([5, 6, 7, 8]))
```

```text
142 50
```

```algo
title [34, 8, 50]: three possible roots
grid 34 8 50 _ / 92 0 58+8 _ / 92 34 50 _ / 92 34+16 0 _
names asked root_34 root_8 root_50
cols all left right total
step The sum of the piece, 92, must always be paid. | mark blue 1:0,2:0,3:0
step Root 34: on the left nothing. On the right, the best tree of 8 and 50: 58 for the sum, plus the 8 below the 50. | set 1:3=158 | mark orange 1:1,1:2; blue 1:3
step Root 8: one dish on each side. | set 2:3=176 | mark orange 2:1,2:2; blue 2:3
step Root 50: on the left, 34 and 8: 42 + 8 = 50. | set 3:1=50 3:3=142 | mark orange 3:1,3:2; green 3:3 | note the smallest: 142
```

**Cost:** n² pieces, n roots each: O(n³), good up to a few hundred keys. (Knuth found out that the best root moves only in one direction, which saves a factor of n.)

## For the second visit

### Covering a board

> A board with 2 rows and 3 columns is to be covered with domino stones, 1 × 2 each. In how many ways? 3. And 8 × 8?

Go through the board **cell by cell**, row by row, like a reader. At each cell, all cells before it are already covered. What must I know about the ones behind it? A stone never reaches further than one row down. So only the next `cols` cells can be partly covered already. That is the state: **one bit for each of the next cells**.

```algo
title 2 rows, 3 columns. Cell by cell
grid _ _ _ / _ _ _
step Cell (0, 0) is free. Two possibilities: lay a stone to the right, or downwards. | mark orange 0:0
step To the right: the next cell is covered. | mark blue 0:0-0:1; orange 0:2
step (0, 2): to the right, the board ends. So downwards. The cell 3 places further is covered. | mark blue 0:0-0:1; green 0:2,1:2; orange 1:0
step (1, 0): downwards, the board ends. To the right. The next cells are already covered: skip them. | mark blue 0:0-0:1; green 0:2,1:2; purple 1:0-1:1 | note one complete way
```

```python title="tilings.py"
from functools import cache

def tilings(rows, cols):
    if rows * cols == 0:
        return 1

    @cache
    def ways(cell, covered):
        """bit 0 of covered: this cell, bit 1: the next one, ..., bit cols: the one below"""
        if cell == rows * cols:
            return 1
        if covered & 1:                                          # already covered: go on
            return ways(cell + 1, covered >> 1)
        row, col = divmod(cell, cols)
        total = 0
        if col + 1 < cols and not covered & 2:                   # a stone to the right
            total += ways(cell + 1, (covered | 2) >> 1)
        if row + 1 < rows:                                       # a stone downwards
            total += ways(cell + 1, (covered | (1 << cols)) >> 1)
        return total

    return ways(0, 0)

print(tilings(2, 3), tilings(4, 4), tilings(8, 8), tilings(3, 3))
```

```text
3 36 12988816 0
```

`>> 1` moves all bits by one place, because "the next cell" is now "this cell". There are at most rows · cols · 2^cols states, so lay the board so that the **short** side is `cols`. And each cell is one call inside another one: for a board with more than about 1,000 cells, the recursion gets too deep. Then go cell by cell with a dictionary {covered: ways}, and build the next dictionary from the last one.

Everything else is one more line: a small tile of 1 × 1 is `total += ways(cell + 1, covered >> 1)`. A blocked cell is treated like a covered one. "With at most 3 small tiles" is one more number in the state.

**The signal:** "in how many ways can the board be covered", and one side has at most about 10. (Relatives on LeetCode: 790, 1659.)

### Exactly k pieces, without k in the state

"Divide the list into exactly k pieces, as well as possible" costs a factor of k. Sometimes there is a trick: charge a **fee** for each piece, and forget k. An example. The best total with 1, 2, 3 or 4 pieces is 10, 14, 16 and 17 (which we do not know, of course):

| Fee | 1 piece | 2 pieces | 3 pieces | 4 pieces | The best without asking for k |
| --- | --- | --- | --- | --- | --- |
| 0 | 10 | 14 | 16 | **17** | 4 pieces |
| 3 | 7 | **8** | 7 | 5 | 2 pieces |
| 5 | **5** | 4 | 1 | -3 | 1 piece |

A high fee gives few pieces, a low fee many. A program without k in its state finds the best one of a row, and counts along how many pieces it has used. So look for the fee with binary search. For k = 2, the fee 3 gives 8. Now give the two fees back: 8 + 2 · 3 = 14. That is the best total with exactly 2 pieces.

- **When is this allowed?** Only if each further piece helps less than the one before (here +4, +2, +1). Otherwise, some k never comes out as the best.
- **Equally good ones.** With the fee 2, two pieces (10) and three pieces (10) are the same. So always count the **largest** number of pieces among the best, and take the highest fee at which it is still at least k. Then give back k fees.

You may hear the names *aliens trick* or *Lagrange*.

## Demo lab

1. Solve `fewest_deletions`, `different_digits` and `fewest_days` with the judge.
2. In `fewest_days`, count how often the inner loop runs for 8, 10 and 12 tasks. By which factor does it grow for two more tasks?
3. How many different states does `up_to(10**18)` in `different_digits` use? Look at `fill.cache_info()`.

<details>
<summary>What you should see</summary>

```python title="count_groups.py"
def rounds(n):
    count = 0
    for s in range(1, 1 << n):
        group = s
        while group:
            count += 1
            group = (group - 1) & s
    return count

for n in (8, 10, 12):
    print(n, rounds(n), 3**n - 2**n)
```

```text
8 6305 6305
10 58025 58025
12 527345 527345
```

Two more tasks: about 9 times as much, because 3 · 3 = 9. The third column is the exact formula: 3ⁿ pairs of "set and part", without the empty parts.

For step 3, write `print(fill.cache_info())` before the `return` of `up_to`. `currsize` is the number of states: some thousands, and not 10¹⁸.

</details>

## Exercises

**Recall**

1. In `best_runs`, why is a run only added when it ends?
2. What are the three flags or values besides the place in digit DP?
3. Why must the group contain the first task that is left?

**Apply**

4. **Hard: Correct the brackets.** `python3 judge.py fewest_deletions`.
5. **Hard: Different digits.** `python3 judge.py different_digits`.
6. **Medium: Runs with a rest.** After each run, you must rest for at least one day before the next one begins. Change `best_runs`.

**Troubleshoot**

7. A digit DP for "no digit 0" returns too few numbers: up to 20, it finds 11 and not 18. Which flag is missing?
8. `best_crew` is used for a tree in which a boss has a larger number than one of their people. The result is too small. What must be done before?
9. `tilings(8, 8)` is ready at once, and `tilings(20, 8)` as well. But `tilings(20, 20)` never ends. Which side is guilty?

**Design**

10. 14 friends share as few taxis as possible, 4 per taxi, and some pairs do not want to sit together. What is the state, and what do you calculate beforehand?
11. How many numbers up to N have a digit sum that is divisible by 7? What is the note?
12. A budget of k software licences is divided among the departments of a company. What does each department report to the one above?

<details>
<summary>Solutions</summary>

1. While it is running, one would have to remember how long it has lasted. At the end, one difference of prefix sums is enough.
2. Am I still at the limit? Has the number begun? And what matters for the property (here: the digits that have been used).
3. It must be in some group anyway. Without this rule, the same division is counted once for each order of the groups.
4. See [Who is my partner?](#who-is-my-partner)
5. See [Digit by digit](#digit-by-digit).
6. A run from day s may only begin if day s - 1 was a rest. So use `ready[s - 1]` in place of `ready[s]`, and 0 at the very beginning:

   ```python title="runs_with_rest.py"
   def runs_with_rest(gain, least=3):
       before = [0]
       for x in gain:
           before.append(before[-1] + x)
       ready = [0] * (len(gain) + 1)
       begin = float("-inf")
       for i in range(len(gain)):
           s = i - least + 1
           if s >= 0:
               begin = max(begin, ready[max(0, s - 1)] - before[s])
           ready[i + 1] = max(ready[i], before[i + 1] + begin)
       return ready[-1]

   print(runs_with_rest([1, 1, 1, 1, 1, 1, 1]), runs_with_rest([4, 4, 4, -9, 5, 5, 5]))
   ```

   ```text
   7 27
   ```

   `max(0, s - 1)` is necessary: before the first run, no rest is needed. And a negative place would silently read from the end of the list.
7. "Has the number begun?" Without it, 7 is read as 07, and this 0 in front is counted as a digit.
8. Children must come before their boss. Walk the tree once from the root and write down the order. Then go through this order backwards.
9. The columns. The state has one bit for each of the next `cols` cells: 160 cells · 2⁸ are 41,000 states at most, but 400 cells · 2²⁰ are 400 million. The number of rows only multiplies. So always lay the short side as `cols`, and stop at about 10 to 12.
10. The set of friends who have already gone. Beforehand: for each group of up to 4, is it allowed? Then as in [whole groups](#whole-groups-at-once), 3¹⁴ = 5 million at most.
11. The digit sum modulo 7, and whether I am still at the limit. "Begun" is not needed: a 0 in front changes nothing in the sum. (Decide whether 0 itself counts.)
12. A row: the best result with 0, 1, 2, ... k licences. The department above joins the rows one after the other, like a knapsack.

</details>

## Break-fix scenario

Time limit: 10 minutes. The program should say how few brackets must be deleted. `(()` gives 1, correct. `([)]` gives 2, correct. But `()[]` gives 2 instead of 0.

```python title="broken.py"
from functools import cache

def fewest_deletions(text):
    partner = {"(": ")", "[": "]"}

    @cache
    def f(i, j):
        if i > j:
            return 0
        best = 1 + f(i + 1, j)
        if text[i] in partner and text[j] == partner[text[i]]:
            best = min(best, f(i + 1, j - 1))
        return best

    return f(0, len(text) - 1)
```

Test it with `python3 judge.py fewest_deletions broken/37b.py`. Which partners does this program allow?

<details>
<summary>Solution</summary>

It only looks at the **last** character as a partner of the first one. In `()[]`, the partner of `(` is at place 1, in the middle, and behind it the text goes on. So every k from i + 1 to j must be tried, with two pieces: the inside, `f(i + 1, k - 1)`, and the rest, `f(k + 1, j)`.

For palindromes, "both ends" is enough, because there the partner of the first letter is always the last one that is kept. For brackets, it is not. Test such a program with two blocks side by side.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? A rule says "at least 3 days in a row". When is the gain of a run added?
- On its first day
- On each day
+ On the day on which it ends

? How few brackets must be deleted in `(([)])`? Type the number.
= 2

? In a piece with brackets, the first one gets the partner k. How many independent problems are left?
- One
+ Two: inside and behind
- Three

? A node with 3 people in its subtree reports a row. How many entries does it have, with the one for 0 people? Type the number.
= 4

? The number is 327, and the first digit chosen was a 2. Which digits are allowed at the second place?
+ 0 to 9
- 0 to 2
- 0 to 7

? Why does digit DP need "has the number begun?"
+ Because zeros in front are not digits of the number
- Because the first digit can be 9
- Because negative numbers are longer

? How many parts does a set with 3 things have, without the empty one? Type the number.
= 7

? Going through all parts of all sets of n things costs about
- 2ⁿ
+ 3ⁿ
- n²

? A search tree is hung below a new root. By how much does its cost grow?
- By 1
+ By the sum of all its frequencies
- By the largest frequency

? A board is covered cell by cell. How many bits does the state need?
+ About one for each column
- One for each cell of the board
- Always 10
```

## Common mistakes

- **A negative place in the list.** `ready[s - 4]` for s = 2 reads from the end in Python. Use `max(0, s - 4)`.
- **Trying only the last one as a partner.**
- **Forgetting the zeros in front** of a number.
- **Counting the same division into groups several times.** Fix who must be in the next group.
- **`s ^ 1 << k` without brackets.** Python calculates `<<` before `^`, so it is right. But `s ^ (1 << k)` can be read without knowing this.
- **A row that is too long.** Cut it off at k, otherwise O(n · k) becomes O(n²).

## In production

- **Planning shifts and packing machines** is done with solvers such as OR-Tools: you write down the rules, and the program searches. A DP like the ones here is a good test for small cases.
- **Fuzzy numbers:** if N has 18 digits, a DP over digits also makes good test data: "give me the k-th valid number".
- **`functools.cache` keeps everything.** With millions of states, clear it (`f.cache_clear()`), or write the table by hand and keep only the last row.

## The same idea in other languages

- **[Go](/programming/go/05-slices/):** a map with a struct as key replaces `@cache`: `map[state]int`.
- **[Rust](/programming/rust/16-collections/):** `HashMap<(usize, u32, bool), u64>`. For sets as bits, a plain `Vec` is much quicker.
- **C++:** arrays such as `f[20][1024][2][2]`, filled with -1 for "not calculated yet".

## Oral questions

1. *A rule says "at least three days in a row". What is your state?* Strong answer: the best total when nothing is going on; a run is added at its end, by prefix sums; the best beginning is carried along. ([Runs](#if-a-situation-lasts-several-days))
2. *How do you count numbers with a property up to 10¹⁸?* Strong answer: places from left to right; limit, begun, property; low to high as a difference. ([Digit by digit](#digit-by-digit))
3. *Divide 14 things into as few groups as possible.* Strong answer: set as bits, whole group per step with the first one that is left, 3ⁿ; quicker with a pair as value. ([Whole groups](#whole-groups-at-once))
4. *How does a tree divide a budget among its branches?* Strong answer: a row per node, joined like a knapsack, pairs meet only once. ([A whole row](#when-a-node-must-report-a-whole-row))
5. *Why is "the most frequent key to the root" wrong?* Strong answer: counterexample with rising frequencies; a chain. Then the piece i to j with the root as decision. ([Worked example](#worked-example))

## Cheat sheet

| Kind | Pattern |
| --- | --- |
| Runs of at least L days | `ready[i+1] = max(ready[i], before[i+1] + max(ready[s] - before[s]))` |
| Partner of the first one | `f(i + 1, k - 1) + f(k + 1, j)`, or delete it |
| Exactly k nodes in a tree | each node reports a row; `new[i + j] = mine[i] + child[j]` |
| Digits | place, property, still at the limit?, begun? |
| Whole groups | `group = (group - 1) & s`, 3ⁿ |
| One task at a time | value is a pair (days, used today), 2ⁿ · n |
| Best search tree | `sum(i..j) + min over k of f(i, k-1) + f(k+1, j)` |
| Board | cell by cell, one bit for each of the next cells |

## Primary sources

- [Python: `functools.cache`](https://docs.python.org/3/library/functools.html#functools.cache)
- [cp-algorithms: all parts of a set](https://cp-algorithms.com/algebra/all-submasks.html)
- [Google OR-Tools: scheduling](https://developers.google.com/optimization/scheduling)

```next
Trying, being greedy, remembering: you have all three ways of making decisions, and you know when to use which.
"You have written the 548 as if it were nothing," says the guest. "Do you really know what is inside it?" She writes a list of numbers on the napkin. Every one stands there twice, only one is alone. "Find it. Without a dictionary, without sorting, with a single variable." Lena looks at the light switch by the door, and presses it twice.
/programming/dsa/38-bits/ | Bits
```
