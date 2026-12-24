---
title: Advanced segment trees
description: Blocks that report four numbers or a whole rule, walking down the tree, two kinds of changes at once, and questions sorted beforehand.
sidebar:
  label: Advanced segment trees
  order: 41.5
---

*Tested with Python 3.14.6. Time: about 125 minutes with the lab.*

```story
"Each boss knows the sum of their department," says Lena. "That was easy."
"And if I ask for the best three weeks in a row?" says the guest. "Somewhere in the year, perhaps over New Year's Eve between two departments?"
Lena looks at the tree. The left boss does not know it. The right one does not know it either. "Then each of them must tell a little more," she says slowly. "Not only their best. Also what lies at their edges."
```

```guess
? Two departments report their best piece without gaps. Can the boss above calculate the best piece of both together?
- Yes, it is the larger of the two
+ No, the best piece may lie across the border
- Yes, it is the sum of both
! So each block also has to report what it can offer at its left and its right edge. The art is to find a report that is short, and still enough.
```

## The basics first

[Lesson 41](/programming/dsa/41-range-trees/) had blocks that report a sum or a minimum, and one kind of change. The tree on this page is the same. Only what stands **in** the blocks becomes more interesting.

### What must a block report?

Until now, each node held one number. It may hold several. That makes the segment tree much stronger, and there is one question that leads you there: **what must two neighbouring blocks tell me, so that I can calculate the answer for both together?**

> Which piece has the largest sum? And numbers change in between. (Kadane from lesson 34, but "after each change".)

The best piece of two blocks lies completely on the left, or completely on the right, or it **crosses the border**. In the last case, it is an end of the left block and a beginning of the right one. So a block must report four things: its sum, its best beginning, its best end, its best piece.

```algo
title Two blocks: 3 -5 4 and 2 -1 6
array 3 -5 4 2 -1 6
step Left block: sum 2, best beginning 3, best end 4, best piece 4. | mark blue 0-2 | row block: 1 1 1 2 2 2
step Right block: sum 7, best beginning 7, best end 7, best piece 7. | mark blue 0-2; green 3-5 | row block: 1 1 1 2 2 2
step Best piece of both: 4, or 7, or end + beginning = 4 + 7 = 11. | mark orange 2-5 | row block: 1 1 1 2 2 2 | note 11
step Best beginning of both: 3, or the whole left block and the beginning of the right one: 2 + 7 = 9. | mark orange 0-5 | row block: 1 1 1 2 2 2
```

```python title="BestPieceTree.py"
def one(x):
    return (x, x, x, x)                            # sum, best beginning, best end, best piece

def join(a, b):
    if a is None or b is None:
        return a or b                              # an empty block changes nothing
    return (a[0] + b[0],
            max(a[1], a[0] + b[1]),
            max(b[2], b[0] + a[2]),
            max(a[3], b[3], a[2] + b[1]))

class BestPieceTree:
    def __init__(self, nums):
        self.n = 1
        while self.n < len(nums):
            self.n *= 2                            # fill up to a power of two: the order matters here
        self.tree = [None] * (2 * self.n)
        for i, x in enumerate(nums):
            self.tree[self.n + i] = one(x)
        for i in range(self.n - 1, 0, -1):
            self.tree[i] = join(self.tree[2 * i], self.tree[2 * i + 1])

    def change(self, i, x):
        i += self.n
        self.tree[i] = one(x)
        while i > 1:
            i //= 2
            self.tree[i] = join(self.tree[2 * i], self.tree[2 * i + 1])

    def best(self):
        return self.tree[1][3]

t = BestPieceTree([3, -5, 4, 2, -1, 6])
print(t.best())
t.change(3, -9)
print(t.best())
```

```text
11
6
```

Two warnings. For a sum or a minimum, it does not matter in which order you join. Here it does: left is left. That is why the leaves are filled up to a power of two. And in a question about a range (`smallest` above), you would need two partial results, one for the left and one for the right side, and join them in the correct order at the end.

**The same thought for brackets:** "Is this row of brackets still correct after each change?" A block reports how many `)` are left over on its left, and how many `(` on its right. When joining, `min(open of the left, closed of the right)` pairs disappear. Correct means: at the top, both are 0.

(With several kinds of brackets, two numbers are too few. What is left of a block is a row of closing ones, followed by a row of opening ones, and when joining, the kinds must fit. But such a report can be as long as the block, so a change is no longer O(log n). Fast versions compare hashes of these rows, see [lesson 40](/programming/dsa/40-string-search/).)

:::tip[First visit?]
This page assumes that you can write the tree from [lesson 41](/programming/dsa/41-range-trees/) without looking. The four numbers above and [the first place that is large enough](#down-the-tree-the-first-place-that-is-large-enough) are the most useful parts. In a normal interview, nobody expects the rest.
:::

## Why this matters

A booking system asks for "the first free slot of at least 45 minutes". A game server wants "the best streak of the day", while results keep coming. A memory manager looks for the first gap that is large enough. In all three cases, "sum or minimum of a range" is too little, and going through everything is too slow.

The deeper reason: here you practise designing a **summary**. What must a part tell, so that the whole can be calculated from the parts? Everybody who builds dashboards, distributed calculations or caches asks this question every week.

## Objectives

After this page you can:

- find out what a block must report, so that two blocks can be joined
- let blocks report a rule instead of a number
- walk down the tree to the first place with a property
- add to whole ranges and set whole ranges, in any order
- sort questions beforehand, so that a small tree is enough
- calculate the area of overlapping rectangles

## Prerequisites

- [Fenwick and segment trees](/programming/dsa/41-range-trees/): `RangeMin`, `RangeAdd`, ranks
- [The best piece](/programming/dsa/34-dynamic-programming/#the-best-piece)
- [Growing sequences](/programming/dsa/37-dp-advanced/#growing-sequences-quick), for one section

## Mental model

```mermaid
flowchart TB
  A["What is asked?"] --> B["a result over the border: report the edges too"]
  A --> C["do steps l to r with x: report a rule"]
  A --> D["the first place with ...: walk down"]
  A --> E["set and add ranges: two notes, pass them on"]
  A --> F["all questions known: sort them, small tree"]
```

Two teams have each watched one half of a football match. Afterwards, they put their notes together. "Longest time without a goal: 20 minutes, 25 minutes" is not enough: the longest time may go over half-time. So each team also writes down how long it was quiet at the beginning and at the end. Good notes are notes that can be **joined**.

## In depth

### A block may also report a rule

> A price goes through a row of steps: "add 5", "at most 20", "at least 3", ... Questions: what becomes of the price x, if it goes through the steps l to r? And the steps change in between.

Now a block must not report a number, because the result depends on x, and x is only known when the question is asked. It must report **what it does with every x**. Can that be short, even for a thousand steps? Try it with two: "add 5", then "at most 20".

| x | 0 | 10 | 14 | 15 | 16 | 100 |
| --- | --- | --- | --- | --- | --- | --- |
| Result | 5 | 15 | 19 | 20 | 20 | 20 |

First it rises with x, then it is cut off at the top. With "at least" there is also a floor. However many such steps you put one after the other, the form stays the same: **move by d, then not below `low`, and not above `high`.** So three numbers describe a whole block.

How are two rules joined? First (d1, low1, high1), then (d2, low2, high2). The movements add up. The old borders go through the second rule like any other number:

```python title="RuleTree.py"
INF = float("inf")

def apply(rule, x):
    move, low, high = rule
    return min(high, max(low, x + move))

def join(first, second):
    move, low, high = first
    return move + second[0], apply(second, low), apply(second, high)

def add(v):      return v, -INF, INF
def at_most(v):  return 0, -INF, v
def at_least(v): return 0, v, INF

class RuleTree:
    def __init__(self, rules):
        self.n = 1
        while self.n < len(rules):
            self.n *= 2
        nothing = add(0)
        self.tree = [nothing] * self.n + list(rules) + [nothing] * (self.n - len(rules))
        for i in range(self.n - 1, 0, -1):
            self.tree[i] = join(self.tree[2 * i], self.tree[2 * i + 1])

    def change(self, i, rule):
        i += self.n
        self.tree[i] = rule
        while i > 1:
            i //= 2
            self.tree[i] = join(self.tree[2 * i], self.tree[2 * i + 1])

    def run(self, l, r, x):
        """Send x through the steps l to r."""
        front = back = add(0)
        l, r = l + self.n, r + self.n + 1
        while l < r:
            if l % 2:
                front = join(front, self.tree[l])          # further behind the front part
                l += 1
            if r % 2:
                r -= 1
                back = join(self.tree[r], back)            # in front of the back part
            l //= 2
            r //= 2
        return apply(join(front, back), x)

t = RuleTree([add(5), at_most(20), add(-10), at_least(3)])
print(t.run(0, 3, 2), t.run(0, 3, 100), t.run(2, 2, 100))
t.change(1, at_most(12))
print(t.run(0, 3, 100))
```

```text
3 10 90
3
```

Here you also see the two partial results from the warning above: `front` grows to the right, `back` to the left, and at the end they are joined in this order.

**The signal:** "do the steps l to r with x", and the steps can change. Ask: if I do two steps one after the other, is the result again a step of the **same form**? Then a block can report it. (For steps such as "times a, plus b", two numbers are enough.)

### Down the tree: the first place that is large enough

> Tables in a row, with the number of free seats. "Give me the **first** table with at least x free seats." And the numbers change all the time.

"The largest of a range" does not say **where**. Binary search over m with the question "what is the largest number of the places 0 to m?" would work, and costs O(log² n). But the tree itself is already a binary search. Each node knows the maximum of its range. Begin at the top, and ask the **left** child first:

```algo
title The first number that is at least 6
node r 50,1 "9"
node a 25,2 "5"
node b 75,2 "9"
node c 12,3 "3"
node d 38,3 "5"
node e 62,3 "7"
node f 88,3 "9"
link r a
link r b
link a c
link a d
link b e
link b f
step The root says 9: there is one. If it said less than 6, the answer would be "none". | mark blue r
step The left child says 5. Nobody there has 6. So go to the right. | mark red a; blue r,b
step There, the left child says 7: large enough. It is further left than the 9, so go there. | mark red a; blue r,b; green e
step A leaf: place 2. Only one child was asked on each level. | mark green e | note place 2
```

```python title="FirstFree.py"
class FirstFree:
    def __init__(self, nums):
        self.n = 1
        while self.n < len(nums):
            self.n *= 2
        self.top = [0] * self.n + list(nums) + [float("-inf")] * (self.n - len(nums))
        for i in range(self.n - 1, 0, -1):
            self.top[i] = max(self.top[2 * i], self.top[2 * i + 1])

    def change(self, i, value):
        i += self.n
        self.top[i] = value
        while i > 1:
            i //= 2
            self.top[i] = max(self.top[2 * i], self.top[2 * i + 1])

    def first(self, x):
        """The first place with a number of at least x, or -1."""
        if self.top[1] < x:
            return -1
        i = 1
        while i < self.n:
            i *= 2                                 # the left child
            if self.top[i] < x:
                i += 1                             # nobody there: the right one
        return i - self.n

tables = FirstFree([3, 5, 7, 9])
print(tables.first(6), tables.first(4), tables.first(10))
tables.change(1, 8)
print(tables.first(6))
```

```text
2 1 -1
1
```

**The signal:** "the first one from the left that is large enough", with changes in between. (Without changes: prefix maximum and binary search.) In the same way, a tree of **counts** finds the k-th smallest: go to the left if there are at least k, otherwise subtract the left count, and go to the right.

**"The first one from place a on"** is asked even more often. Begin at the leaf a. As long as the node is too small, move to the next block on its right. If I am a left child, this is simply my neighbour, i + 1. If I am a right child, my parent has nothing more on its right side, so climb until I am a left child again. Then go down as before:

```python title="first_from.py"
from solutions.FirstFree import FirstFree

def first_from(tables, a, x):
    """The first place from a on with a number of at least x, or -1."""
    top, i = tables.top, a + tables.n
    while top[i] < x:
        while i % 2:                               # a right child, or the root
            if i == 1:
                return -1                          # nothing is left on the right
            i //= 2
        i += 1                                     # the neighbour on the right
    while i < tables.n:
        i *= 2
        if top[i] < x:
            i += 1
    return i - tables.n

tables = FirstFree([3, 8, 7, 9, 2])
print([first_from(tables, a, 8) for a in range(5)])
```

```text
[1, 1, 3, 3, -1]
```

### The k-th smallest from a Fenwick tree

The tree counts how often each rank occurs, as in `smaller_behind`. Which rank is the k-th smallest one? Do not search with `first` again and again. Walk along the bars, from the longest step to the shortest. "Are there fewer than k under this bar? Then I jump over it, and subtract its number from k."

```algo
title Ranks 1 to 8: which one is the 5th smallest?
grid 1 0 2 0 1 1 0 3 / 1 1 2 3 1 2 0 8
cols 1 2 3 4 5 6 7 8
names how_often tree
step Eight numbers: 1 3 3 5 6 8 8 8. Step 8: under this bar are 8, that is not fewer than 5. Do not jump. | mark red 1:7
step Step 4: under this bar are only 3. Jump to place 4. Still to be found: 5 - 3 = 2. | mark green 1:3; blue 0:0-0:3 | row k: 2
step Step 2: the bar of place 6 covers 5 and 6, and contains 2. Not fewer than 2. Do not jump. | mark red 1:5; blue 0:0-0:3 | row k: 2
step Step 1: the bar of place 5 contains 1, fewer than 2. Jump to 5. Still to be found: 1. | mark green 1:4; blue 0:0-0:4 | row k: 1
step No step is left. I stand directly in front of the answer: rank 6. | mark orange 0:5; blue 0:0-0:4 | note 6
```

```python title="kth_rank.py"
def kth_rank(tree, k):
    """tree: a Fenwick tree with counts. Which rank is the k-th smallest?"""
    place = 0
    step = 1 << (len(tree) - 1).bit_length() - 1      # the largest power of two that fits
    while step:
        if place + step < len(tree) and tree[place + step] < k:
            place += step
            k -= tree[place]
        step //= 2
    return place + 1

print([kth_rank([0, 1, 1, 2, 3, 1, 2, 0, 8], k) for k in range(1, 9)])
```

```text
[1, 3, 3, 5, 6, 8, 8, 8]
```

Why do the bars fit together? I stand at 4 and try the step 2: the bar of place 6 covers exactly 5 and 6, the two numbers directly behind me. In general, the lowest bit of `place + step` is `step`, because all earlier steps were larger. So its bar always begins where I stand. O(log n).

### Growing sequences with weights or limits

> Strike out numbers until the rest grows strictly. Now each number has a **weight**, and the greatest total weight is wanted. Or: from one number to the next, it may only rise by at most 3. (On LeetCode: 2407, Longest Increasing Subsequence II. Hard.)

The quick way from [lesson 37](/programming/dsa/37-dp-advanced/#growing-sequences-quick) kept only the smallest end for each length. That was right because a smaller end was always better. With weights or a limit, it no longer is. But the simple formula still holds:

`f(i) = weight[i] + the largest f(j)` over all earlier j with a **value** in the allowed range.

And "the largest over a range of values" is a question for a segment tree. Its leaves are not the places in the list, but the **values** (or their ranks): leaf v holds the best sequence so far that ends with the value v.

```python title="heaviest_growing.py"
def heaviest_growing(nums, weights, limit):
    """Strictly growing, each step at most `limit`. Values from 0 on."""
    n = max(nums) + 1
    best = [0] * (2 * n)                                 # a tree of maxima over the VALUES

    def largest(a, b):                                   # as in RangeMin
        result, l, r = 0, a + n, b + n + 1
        while l < r:
            if l % 2:
                result = max(result, best[l])
                l += 1
            if r % 2:
                r -= 1
                result = max(result, best[r])
            l //= 2
            r //= 2
        return result

    for x, weight in zip(nums, weights):
        total = weight + largest(max(0, x - limit), x - 1)
        i = x + n
        while i and best[i] < total:                     # further up, too, as long as it is larger
            best[i] = total
            i //= 2
    return max(best)

print(heaviest_growing([4, 2, 1, 4, 3, 4, 5, 8, 15], [1] * 9, 3))
print(heaviest_growing([1, 9, 2, 3], [1, 50, 1, 1], 100))
```

```text
5
51
```

### Questions that are all known beforehand

**If all questions are known beforehand,** you often need no large tree. "How many **different** values are in the range a to b?", 100,000 times. Two standard ways, both offline (lesson 19):

- **Sort the questions by their end b.** Walk from left to right. A Fenwick tree has a 1 at the **last** place so far of each value. When a value comes again, move its 1. Then the answer for a to b is the sum from a to b. O((n + q) log n).
- **Mo's algorithm:** a window from a to b with a dictionary of counts can be pushed by one place in O(1). So answer the questions in an order in which the window moves little: sort by the block of a (blocks of √n places), and within a block by b. Why is that little? Within a block, b only moves forward, so at most n steps per block, and there are √n blocks: n · √n. And a stays within its block, so it moves by at most √n per question: q · √n. In total O((n + q) · √n). It works for everything in which one can add and remove an element, for example "how many values occur exactly three times?"

```python title="different_in_range.py"
def different_in_range(nums, questions):
    n = len(nums)
    tree, last = [0] * (n + 1), {}

    def add(i, v):
        i += 1
        while i <= n:
            tree[i] += v
            i += i & -i

    def first(count):
        total = 0
        while count:
            total += tree[count]
            count -= count & -count
        return total

    answers, i = [0] * len(questions), 0
    for q in sorted(range(len(questions)), key=lambda q: questions[q][1]):
        a, b = questions[q]
        while i <= b:
            if nums[i] in last:
                add(last[nums[i]], -1)               # only the last place counts
            last[nums[i]] = i
            add(i, 1)
            i += 1
        answers[q] = first(b + 1) - first(a)
    return answers

print(different_in_range([1, 2, 1, 3, 2], [[0, 4], [0, 2], [2, 4], [3, 3]]))
```

```text
[3, 2, 3, 1]
```

## Worked example

**Problem: Two kinds of changes.** "Add v to the whole range", and "**set** the whole range to v". And sums are asked for. (Relatives on LeetCode: 699, Falling Squares; 715.)

In `RangeAdd`, a note could stay where it was, because with adding, the order does not matter. With **setting**, it does: "set to 7, then add 2" gives 9, "add 2, then set to 7" gives 7. And the place of a note decides when it counts: notes further down are calculated first, notes above them later. If +2 still lies at the root, and then a child gets "set to 7", the way back up says 7 + 2 = 9. But the +2 was older, so 7 would be right. So an old note must never stay **above** a newer one. The way out: before you go below a node, **pass its note on** to both children, and clear it.

Each node gets two notes, `set` and `add`, with a fixed meaning: **first set, then add.** So a new command changes the notes like this:

| Note on the node | A new command comes | Afterwards |
| --- | --- | --- |
| set -, add 3 | add 2 | set -, add 5 |
| set -, add 5 | set 7 | set 7, add 0 (the old add has been painted over) |
| set 7, add 0 | add 2 | set 7, add 2 |

```python title="RangeSetAdd.py"
class RangeSetAdd:
    def __init__(self, nums):
        self.n = 1
        while self.n < len(nums):
            self.n *= 2
        self.sum = [0] * self.n + list(nums) + [0] * (self.n - len(nums))
        for i in range(self.n - 1, 0, -1):
            self.sum[i] = self.sum[2 * i] + self.sum[2 * i + 1]
        self.set_note = [None] * (2 * self.n)              # None: no set. 0 would be a real value!
        self.add_note = [0] * (2 * self.n)

    def _command(self, node, size, new, more):
        """Give a node with `size` leaves the command: first set to `new`, then add `more`."""
        if new is not None:
            self.set_note[node], self.add_note[node] = new, 0
            self.sum[node] = new * size
        self.add_note[node] += more
        self.sum[node] += more * size

    def _pass_on(self, node, size):
        for child in (2 * node, 2 * node + 1):
            self._command(child, size // 2, self.set_note[node], self.add_note[node])
        self.set_note[node], self.add_note[node] = None, 0

    def change(self, a, b, new=None, more=0):
        self._change(1, 0, self.n - 1, a, b, new, more)

    def _change(self, node, low, high, a, b, new, more):
        if b < low or high < a:
            return
        if a <= low and high <= b:
            self._command(node, high - low + 1, new, more)
            return
        self._pass_on(node, high - low + 1)                # before anybody goes below this node
        mid = (low + high) // 2
        self._change(2 * node, low, mid, a, b, new, more)
        self._change(2 * node + 1, mid + 1, high, a, b, new, more)
        self.sum[node] = self.sum[2 * node] + self.sum[2 * node + 1]

    def total(self, a, b):
        return self._total(1, 0, self.n - 1, a, b)

    def _total(self, node, low, high, a, b):
        if b < low or high < a:
            return 0
        if a <= low and high <= b:
            return self.sum[node]
        self._pass_on(node, high - low + 1)
        mid = (low + high) // 2
        return self._total(2 * node, low, mid, a, b) + self._total(2 * node + 1, mid + 1, high, a, b)

r = RangeSetAdd([1, 2, 3, 4])
r.change(0, 3, more=5)
print(r.total(0, 3))
r.change(0, 1, new=7)
r.change(1, 2, more=2)
print(r.total(0, 3), [r.total(i, i) for i in range(4)])
```

```text
30
35 [7, 9, 10, 9]
```

```algo
title +5 for all, set 0 to 1 to 7, +2 for 1 to 2
grid 10 10 10 10 / 3 3 7 7 / 1 2 3 4
cols 0 1 2 3
names all halves leaves
step The sums at the beginning. | mark blue 0:0-0:3 | row notes: none
step +5 for all four: the root lies completely in the range. Sum 10 + 4 · 5 = 30, and a note. Nobody else knows it. | set 0:0=30 0:1=30 0:2=30 0:3=30 | mark orange 0:0-0:3 | row notes: all:+5
step Set 0 to 1 to 7. We must go below the root, so first pass its note on: 3 + 10 and 7 + 10. | set 1:0=13 1:1=13 1:2=17 1:3=17 | mark purple 1:0-1:3 | row notes: left_half:+5 right_half:+5
step Now the left half gets "set 7". Its old +5 is painted over. Sum 14, and the root 14 + 17 = 31. | set 1:0=14 1:1=14 0:0=31 0:1=31 0:2=31 0:3=31 | mark orange 1:0,1:1; green 0:0-0:3 | row notes: left_half:set_7 right_half:+5
step +2 for 1 to 2. It cuts through both halves, so both pass their notes on to the leaves. | set 2:0=7 2:1=7 2:2=8 2:3=9 | mark purple 2:0-2:3 | row notes: none_above_the_leaves
step The leaves 1 and 2 get +2. | set 2:1=9 2:2=10 | mark orange 2:1,2:2 | row notes: none_above_the_leaves
step And back up: 16, 19, and 35. | set 1:0=16 1:1=16 1:2=19 1:3=19 0:0=35 0:1=35 0:2=35 0:3=35 | mark green 0:0-0:3,1:0-1:3 | note 35
```

Follow the second part. After "+5 for all", the numbers are 6, 7, 8, 9, but only the root knows it: one note. "Set 0 to 1 to 7" goes below the root. So the +5 is first passed on to both halves, and then the left half gets "set 7", which clears its +5. "+2 for 1 to 2" goes below both halves, so their notes move down to the leaves. The result: 7, 9, 10, 9.

- **`_command` is the heart.** It is used for the command from outside, and for passing on. That is why the order can never be mixed up.
- **Only add?** Then leave out everything with `set`. **Maximum in place of the sum?** Then leave out `* size`, join two children with `max` instead of `+` (in three places), and let the empty leaves and "completely outside" be minus infinity instead of 0.
- **A question moves notes, too.** `total` also calls `_pass_on`. It changes where the notes lie, but never a result.

## For the second visit

### The area of overlapping rectangles

> Rectangles lie on a table, some of them on top of each other. How large is the covered area? (On LeetCode: 850, Rectangle Area II. Hard.)

Push a vertical line from left to right over the table (the sweep line from [lesson 19](/programming/dsa/19-sorting-to-solve/)). It only has to stop where a rectangle begins or ends. Between two stops, the picture does not change: the area is **width of the strip · covered height**.

```algo
title Two rectangles, cut into three strips
grid . 2 2 . / . 2 2 . / . 2 2 . / 1 # # 1 / 1 1 1 1
names 4-5 3-4 2-3 1-2 0-1
cols 0-1 1-2 2-3 3-4
step Rectangle 1 is 4 wide and 2 high. Rectangle 2 begins one further to the right and one higher. They share the two cells marked #. | mark blue 3:0,3:3,4:0-4:3; green 0:1-2:2; purple 3:1,3:2
step The line stands at x = 0. Rectangle 1 begins. Until the next stop, x = 1, the height is 2: area 1 · 2. | mark blue 3:0,4:0 | row area: 2
step x = 1: rectangle 2 begins. Together they cover everything from 0 to 5. The next stop is x = 3: area 2 · 5. | mark orange 0:1-4:2 | row area: 2 10
step x = 3: rectangle 2 ends. Again the height 2, until x = 4: area 1 · 2. | mark blue 3:3,4:3 | row area: 2 10 2 | note 2 + 10 + 2 = 14
```

So the line needs a structure for: "cover from y1 to y2", "take this cover away again", and "how much is covered in total?" Its leaves are not points, but the **pieces between two neighbouring y values**. Each node stores two things:

- `cover`: how many rectangles cover this node **completely** (and were noted here).
- `length`: how much of it is covered. If `cover` > 0: everything. Otherwise, the sum of the two children.

Why is no passing on needed? Because each cover is taken away later by exactly the same call as it was added. So it finds its +1 at exactly the same nodes.

```python title="covered_area.py"
def covered_area(rectangles):
    ys = sorted({y for x1, y1, x2, y2 in rectangles for y in (y1, y2)})
    place = {y: i for i, y in enumerate(ys)}
    cover, length = [0] * (4 * len(ys)), [0] * (4 * len(ys))

    def change(node, low, high, a, b, by):              # low to high: leaves, pieces between two ys
        if b < low or high < a:
            return
        mid = (low + high) // 2
        if a <= low and high <= b:
            cover[node] += by
        else:
            change(2 * node, low, mid, a, b, by)
            change(2 * node + 1, mid + 1, high, a, b, by)
        if cover[node]:
            length[node] = ys[high + 1] - ys[low]
        elif low == high:
            length[node] = 0
        else:
            length[node] = length[2 * node] + length[2 * node + 1]

    events = []
    for x1, y1, x2, y2 in rectangles:
        events.append((x1, 1, y1, y2))
        events.append((x2, -1, y1, y2))
    area, before = 0, 0
    for x, by, y1, y2 in sorted(events):
        area += length[1] * (x - before)                # the strip since the last stop
        before = x
        change(1, 0, len(ys) - 2, place[y1], place[y2] - 1, by)
    return area

print(covered_area([(0, 0, 4, 2), (1, 1, 3, 5)]), covered_area([(0, 0, 2, 2), (0, 0, 2, 2)]))
```

```text
14 4
```

8 + 8 - 2 = 14 for the first one: the two rectangles have an area of 2 in common.

### Paint ranges: a list of blocks

> A fence with up to 1,000,000,000 boards, all with colour 0. "Paint the boards l to r with colour c." After each command: how many boards have the colour c? (Relatives on LeetCode: 715, Range Module; 352; 699.)

`RangeSetAdd` could do this for a short fence. But here is something easier. After "l to r gets **one** value", all these boards are the same. So do not store boards, but **blocks of the same colour**, sorted by their beginning. For each command: cut at l, and at r + 1, so that blocks begin there. Throw out all blocks in between. Put in one new one.

```python title="Fence.py"
from bisect import bisect_left
from collections import Counter
from itertools import pairwise

class Fence:
    def __init__(self, n):
        self.starts = [0, n]                             # where the blocks begin; n is the end
        self.colour = {0: 0, n: None}
        self.count = Counter({0: n})                     # how many boards of each colour

    def _cut(self, x):
        """From now on, a block begins at x. Return its place in the list."""
        k = bisect_left(self.starts, x)
        if self.starts[k] != x:
            self.colour[x] = self.colour[self.starts[k - 1]]     # both halves have the old colour
            self.starts.insert(k, x)
        return k

    def paint(self, l, r, c):
        i, j = self._cut(l), self._cut(r + 1)
        for start, end in pairwise(self.starts[i:j + 1]):
            self.count[self.colour.pop(start)] -= end - start
        self.starts[i:j] = [l]                           # many old blocks out, one new block in
        self.colour[l] = c
        self.count[c] += r + 1 - l

f = Fence(1_000_000_000)
f.paint(10, 19, 1)
f.paint(15, 29, 2)
print(f.starts, f.count[0], f.count[1], f.count[2])
f.paint(0, 99, 1)
print(f.starts, f.count[0], f.count[1], f.count[2])
```

```text
[0, 10, 15, 30, 1000000000] 999999980 5 15
[0, 100, 1000000000] 999999900 100 0
```

**Why is that quick,** although one command may throw out thousands of blocks? Each command makes at most three new ones: two by cutting, one by painting. And each block can be thrown out only once. So m commands throw out at most 3m blocks **together**. (It is the thought from the [monotonic stack](/programming/dsa/14-monotonic-stack/): whoever goes is gone.)

**The signal:** "a whole range gets one value", and nobody adds. With "add" the blocks would fall apart into more and more different ones, and you need the tree.

### Count the pieces that fulfil a condition

> How many pieces of a list consist of consecutive numbers, in any order? `[3, 1, 2, 5, 4]`: such as [3, 1, 2], or [5, 4], or the whole list.

A piece with different numbers is of this kind if **largest - smallest - length + 1 = 0**. And this value is never negative. That is the whole trick: "is 0" becomes "is the **minimum**", and a tree can report a minimum.

Walk with the right end from left to right. The tree holds the value for every possible beginning. When a number comes in, the length grows by 1 for all beginnings: add -1 to a whole range. The largest one changes only for those beginnings whose old maximum is now beaten: these are exactly the blocks that the monotonic stack pops. For each popped block, add the difference to its range. The same for the smallest. Each block reports two things: its minimum, **and how often it occurs**. If the minimum of all beginnings is 0, add its number to the answer.

If equal numbers may occur, take "largest - smallest - number of **different** ones", which is never below -1.

### Good to know

- **Which operations fit the sparse table?** Those that do not mind counting something twice: minimum, maximum, greatest common divisor, `&` and `|`. Not: sum, product, XOR, number of.
- **What does an empty block report?** The value that changes nothing: 0 for a sum, infinity for a minimum, 0 for the greatest common divisor. And some things cannot be joined at all from small reports, such as the median.
- **The k-th smallest number in the range a to b,** for many ranges: build a tree of counts over the ranks, and keep **all its old versions**, one after each number. One more number changes only one way from the root to a leaf. So a new version needs only about log n new nodes, and shares all others with the old one. The version after b minus the version before a contains exactly the numbers of the range. (*Persistent segment tree*.)

## Demo lab

1. Solve `FirstFree`, `heaviest_growing` and `covered_area` with the judge.
2. Build `BestPieceTree` for 100,000 random numbers, and make 1,000 changes. Compare it with running `best_piece` from lesson 34 after each change.
3. Take `RangeSetAdd`, and leave out the line with `_pass_on` in `_change`. Find the shortest row of commands that gives a wrong sum.

<details>
<summary>What you should see</summary>

For step 2, the tree needs a fraction of a second, and the simple way about 5 ms · 1,000 = 5 seconds. The tree looks at 17 blocks per change, and the simple way at 100,000 numbers.

For step 3, two commands are enough: first "+5 for all", then "set 0 to 1 to 7". Without passing on, the +5 stays at the root as a note above the newer command. On the way back, the root adds up its children, 7 + 7 + 3 + 4 = 21, and has forgotten that the right half should have got its +5. The right sum is 7 + 7 + 8 + 9 = 31.

</details>

## Exercises

**Recall**

1. Which four numbers does a block report for the best piece?
2. Why must a rule remember which half comes first?
3. What does a question do to the notes in `RangeSetAdd`?

**Apply**

4. **Hard: The first free table.** `python3 judge.py FirstFree`.
5. **Hard: The heaviest growing row.** `python3 judge.py heaviest_growing`.
6. **Medium: The longest row of equal letters.** A text, and single letters are changed. After each change: how long is the longest block of equal letters? (On LeetCode: 2213. Hard there.) What does each block report?

**Troubleshoot**

7. `BestPieceTree` returns 0 for a list that contains only negative numbers. Which value does an empty block have?
8. A tree with rules gives a wrong result for lists whose length is not a power of two. Sums were right. Why?
9. A colleague uses 0 for "no set note". When does this go wrong?

**Design**

10. A calendar with 1,000,000 minutes. "Give me the first gap of at least 45 minutes", and bookings come and go. What does each block report?
11. 100,000 numbers, never changed, and 100,000 questions "how many different values are in a to b?" Do you need a large tree?
12. A dashboard shows the median of each hour. Can the median of a day be calculated from 24 medians? What would you store?

<details>
<summary>Solutions</summary>

1. Its sum, its best piece, the best piece that begins at its left edge, and the best one that ends at its right edge.
2. "+3, then at most 10" is something else than "at most 10, then +3". A sum does not care, a rule does.
3. It may pass them on to the children. This changes where the notes stand, and never a result.
4. See [Down the tree](#down-the-tree-the-first-place-that-is-large-enough).
5. See [Growing sequences](#growing-sequences-with-weights-or-limits).
6. Its length, the first letter and how long the row at the left edge is, the last letter and the length of the row at the right edge, and the longest row inside. Joining: if the last letter of the left block is the first one of the right block, the two rows at the border grow together. If the row at the left edge fills the whole left block, it goes on into the right one.
7. 0. It must be minus infinity for the three "best" values, and 0 only for the sum.
8. With other lengths, some inner nodes join blocks that are not neighbours, or in the wrong order. For rules, the order matters. Fill up to a power of two with the rule that does nothing.
9. When somebody really sets a range to 0. The note is then not seen, and the old values come back. Use `None`.
10. The longest gap inside, and how long the gap at the left and at the right edge is. Then walk down: left child, then the gap over the middle, then the right child.
11. No. Sort the questions by their right end, and use a Fenwick tree that marks only the last place of each value. See [questions known beforehand](#questions-that-are-all-known-beforehand).
12. No. Medians cannot be joined. Store how many values fall into which bucket (a histogram). Histograms can be added, and give a good estimate.

</details>

## Break-fix scenario

Time limit: 10 minutes. The program should return the first table with at least x free seats, or -1. For `[3, 5, 2, 9]` and x = 6 it returns 3, correct. For `[9, 5, 7, 3]` and x = 6, it should be 0, but it returns 2.

```python title="broken.py"
class FirstFree:
    def __init__(self, nums):
        self.n = 1
        while self.n < len(nums):
            self.n *= 2
        self.tree = [0] * self.n + list(nums) + [0] * (self.n - len(nums))
        for i in range(self.n - 1, 0, -1):
            self.tree[i] = max(self.tree[2 * i], self.tree[2 * i + 1])

    def change(self, i, value):
        i += self.n
        self.tree[i] = value
        while i > 1:
            i //= 2
            self.tree[i] = max(self.tree[2 * i], self.tree[2 * i + 1])

    def first(self, x):
        if self.tree[1] < x:
            return -1
        i = 1
        while i < self.n:
            i = 2 * i + 1 if self.tree[2 * i + 1] >= x else 2 * i
        return i - self.n
```

Test it with `python3 judge.py FirstFree broken/41b.py`. Which child is asked first?

<details>
<summary>Solution</summary>

The program asks the **right** child first. So it finds the last place at which the right half still has something, and not the first one. The first place means: whenever the left child has one that is large enough, go left. Only otherwise go right: `i = 2 * i if self.tree[2 * i] >= x else 2 * i + 1`.

The first example hides the mistake, because only one number is large enough, so there is only one way down. Test "the first one" with a list in which the answer comes early **and** another one comes late.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? The left block has the sum 4 and the right edge 6, the right block has the left edge 5. How large is the best piece across the border? Type the number.
= 11

? What must an empty block report as its best piece?
- 0
+ Minus infinity
- 1

? The steps are "+3" and then "at most 10". What comes out for 9? Type the number.
= 10

? You look for the first place with at least 6. The left child reports 7, the right one 9. Where do you go?
+ To the left
- To the right
- To both

? A node has the note "set 7, add 2". Now comes "add 3". What is the note afterwards?
- Set 10, add 2
+ Set 7, add 5
- Set 7, add 3

? The same node now gets "set 1". What is the note afterwards?
+ Set 1, add 0
- Set 1, add 5

? When must a note be passed on to the children?
+ Before anybody goes below this node
- After each command
- At the end of the program

? A Fenwick tree holds how often each rank occurs. The k-th smallest is found in
+ O(log n)
- O(n)
- O(1)

? Which result can not be put together from the results of two halves?
- The largest value
- The number of even values
+ The median

? Questions "how many different values in a to b" are sorted by
+ Their right end b
- Their length
- The number of values
```

## Common mistakes

- **A report that is too short.** Test it: can you calculate the report of the whole from only the two reports?
- **0 as the empty value** where negative numbers are possible.
- **The order of the halves.** For rules and texts, left before right, always.
- **Forgetting to pass on** in the question, not only in the change.
- **`0` or `False` as "no note".** Use `None`.
- **A tree for questions that could be sorted.** Offline is often ten lines.

## In production

- **Summaries that can be joined** are the basis of large systems: every machine reports its part, and one puts them together. Sum, number, largest value, histogram: yes. Median, "number of different ones": only as an estimate ([lesson 43](/programming/dsa/43-structures-in-systems/)).
- **Memory managers** use such trees or lists of gaps by size to find free blocks.
- **Editors** keep long texts in trees whose blocks report their number of characters and lines. So "go to line 48,000" is a walk down the tree.

## The same idea in other languages

- **[Go](/programming/go/05-slices/):** a `struct` for the report, and a function `join(a, b Report) Report`.
- **[Rust](/programming/rust/16-collections/):** a trait with `empty()` and `join()`. Then the same tree works for every kind of report.
- **C++:** the same with templates. Contest libraries call it `segtree` and `lazy_segtree`.

## Oral questions

1. *What must a block report for the largest sum of a piece?* Strong answer: sum, best, left edge, right edge; how two are joined; the empty block. ([What must a block report?](#what-must-a-block-report))
2. *How do you find the first place with at least x, while the numbers change?* Strong answer: maximum per block, walk down, left child first, O(log n). ([Down the tree](#down-the-tree-the-first-place-that-is-large-enough))
3. *Two kinds of changes, set and add. What is the difficulty?* Strong answer: the order matters; a fixed meaning "first set, then add"; pass on before going below. ([Worked example](#worked-example))
4. *How do you find the k-th smallest value while values come and go?* Strong answer: Fenwick tree with counts, jump with powers of two. ([The k-th smallest](#the-k-th-smallest-from-a-fenwick-tree))
5. *All questions are known beforehand. How does that help?* Strong answer: sort by the right end, keep only the last place of each value; or in blocks of √n. ([Questions known beforehand](#questions-that-are-all-known-beforehand))

## Cheat sheet

| Question | A block reports |
| --- | --- |
| Best piece | sum, best, left edge, right edge |
| Do steps l to r with x | a rule: add, at least, at most |
| First place with at least x | the largest value; walk down, left first |
| Longest row of equal ones | length, both edges, longest inside |
| k-th smallest | how many (Fenwick, jumps of powers of two) |
| Growing with weights | the best total that ends with this rank |
| Set and add | sum, note "first set, then add" |
| Covered length | covered pieces, number of rectangles here |

| Empty value | |
| --- | --- |
| Sum, number | 0 |
| Largest, best | `-inf` |
| Smallest | `inf` |
| Rule | "do nothing" |

## Primary sources

- [cp-algorithms: segment tree](https://cp-algorithms.com/data_structures/segment_tree.html)
- [Codeforces: efficient and easy segment trees](https://codeforces.com/blog/entry/18051)
- [AtCoder Library: segtree and lazy_segtree](https://atcoder.github.io/ac-library/master/document_en/)

```next
You can change and ask at the same time, and your blocks tell exactly as much as is needed.
The guest puts a small box on the table. Five compartments, not one more. "These are the recipes that lie within reach. If a new one comes, the one goes that nobody has used for longest. And looking up, putting in, throwing out: all of it at once, without searching." Lena thinks of the dictionary. Then of the chain. Then of both at the same time.
/programming/dsa/42-design-problems/ | Design a data structure
```
