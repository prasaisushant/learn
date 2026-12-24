---
title: Fenwick and segment trees
description: Sums and minimums of any range, while the data keeps changing. Two trees in a plain list, and what "lazy" means.
sidebar:
  label: Fenwick and segment trees
  order: 41
---

*Tested with Python 3.14.6. Time: about 185 minutes with the lab.*

```story
If Lena writes down only the days, "March to May" is long work. If she writes down running totals, each correction is.
So she writes down both, and something in between: each day, each pair of days, each four, each eight. A correction now changes only one number per level. And "March to May" can be put together from a few large pieces and some small ones.
"That is a tree," says Mira.
"Lying on its side," says Lena.
```

```guess
? A list with a million numbers. You change one, and then want the sum of any range. How many numbers must be touched, at best?
- About a million
- About 1,000
+ About 20 for each of the two
! log₂ of a million is 20. Both operations meet in the middle, and nobody has to go through everything.
```

## The basics first

### Between the extremes

| | Change one number | Sum from a to b |
| --- | --- | --- |
| Plain list | O(1) | O(n) |
| Prefix sums ([lesson 10](/programming/dsa/10-prefix-sums/)) | O(n) | O(1) |
| **Tree of ranges** | **O(log n)** | **O(log n)** |

Is there only one kind of operation? Then take the first or the second row. If both are frequent, take a tree.

### The segment tree

Each leaf is one number. Each node above contains the sum of its two children, so the sum of a **range**. For `[5, 2, 8, 4]`:

```algo
title A segment tree for sums
tree 19 7 12 5 2 8 4
step The leaves are the numbers. Above them, the sums of two. At the top, the sum of all. | mark blue 5,2,8,4
step The sum of the places 0 to 2? The left half fits completely: take 7, without looking below it. From the right half, only the 8. | mark green 7,8 | note 7 + 8 = 15
step Change the 2 into 6. Only the way from the leaf to the root changes. | tree 19 7 12 5 6 8 4 | mark orange 6
step 5 + 6 = 11. Then 11 + 12 = 23. | tree 23 11 12 5 6 8 4 | mark orange 23,11,6 | note 3 numbers instead of all
```

As in the heap (lesson 23), the tree lies in a plain list, without nodes. One thing is different: the heap had its root at place 0, here it is at **place 1**, and place 0 stays empty. This makes the calculation shorter: the children of `i` are at `2 * i` and `2 * i + 1`, the parent is at `i // 2`. The leaves are at n to 2n - 1. The tree from the picture as a list:

| Place | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Value | (empty) | 19 | 7 | 12 | 5 | 2 | 8 | 4 |
| Sum of the numbers | | 0 to 3 | 0 to 1 | 2 to 3 | 0 | 1 | 2 | 3 |

The same tree can do **minimum, maximum, greatest common divisor**: everything in which two partial results give the whole one. Only the `+` is exchanged.

> `change(i, value)` replaces a number, `smallest(a, b)` returns the smallest one of a range. Both in O(log n).

```python title="RangeMin.py"
class RangeMin:
    def __init__(self, nums):
        self.n = len(nums)
        self.tree = [0] * self.n + list(nums)              # the leaves are in the back half
        for i in range(self.n - 1, 0, -1):
            self.tree[i] = min(self.tree[2 * i], self.tree[2 * i + 1])

    def change(self, i, value):
        i += self.n
        self.tree[i] = value
        while i > 1:
            i //= 2
            self.tree[i] = min(self.tree[2 * i], self.tree[2 * i + 1])

    def smallest(self, a, b):
        result = float("inf")
        left, right = a + self.n, b + self.n + 1           # right is not included any more
        while left < right:
            if left % 2:                                   # left is a right child
                result = min(result, self.tree[left])
                left += 1
            if right % 2:
                right -= 1
                result = min(result, self.tree[right])
            left //= 2
            right //= 2
        return result

r = RangeMin([5, 2, 8, 4])
print(r.smallest(0, 3), r.smallest(2, 3))
r.change(1, 9)
print(r.smallest(0, 2))
```

```text
2 4
5
```

How does `smallest` work? Two fingers begin at the leaves, and go up level by level. Here for the places 1 to 6 out of eight numbers. The numbers in the grid are the **places in the list**:

```algo
title smallest(1, 6): which nodes are taken?
grid 1 1 1 1 1 1 1 1 / 2 2 2 2 3 3 3 3 / 4 4 5 5 6 6 7 7 / 8 9 10 11 12 13 14 15
names root _ _ leaves
step left = 1 + 8 = 9, right = 6 + 8 + 1 = 15. The range is 9 to 14, the 15 is not included. | mark blue 3:1-3:6 | row taken:
step 9 is odd, so a right child. Its parent 4 also contains the 8, which does not belong. So take 9 itself, and left moves on to 10. | mark green 3:1; blue 3:2-3:6 | row taken: 9
step right = 15 is odd too. So 14 is a left child, and its parent 7 would also contain the 15. right moves back to 14, and 14 is taken. | mark green 3:1,3:6; blue 3:2-3:5 | row taken: 9 14
step One level up: left = 10 // 2 = 5, right = 14 // 2 = 7. The range is now the nodes 5 and 6. | mark green 3:1,3:6; blue 2:2-2:5 | row taken: 9 14
step 5 is odd: take it, left = 6. right = 7 is odd: right = 6, and take 6. | mark green 3:1,3:6,2:2-2:5 | row taken: 9 14 5 6
step left = 3 and right = 3: nothing is left between them. Finished. | mark green 3:1,3:6,2:2-2:5 | row taken: 9 14 5 6 | note four nodes for six numbers
```

If the left finger stands on a **right** child, the parent contains too much (its left child does not belong to the range). So take the node itself, and move one to the right. The same on the other side. Otherwise, the parent does the work of both. At most two nodes per level: O(log n).

:::tip[First visit?]
The picture, the table at the beginning and `RangeMin` are enough. In interviews, "I would take a segment tree or a Fenwick tree, O(log n) for both" is often already the wanted answer. The Fenwick tree is shorter to write. "Lazy" is for fans.
:::

## Why this matters

A monitoring system shows: "greatest load between 10:15 and 14:40". New values arrive all the time, and nobody wants to read a million rows for each diagram. It keeps summaries: per minute, per hour, per day. A query for a week takes six whole days, a few hours at the edges, and a few minutes. This is a segment tree with many children per node, on disk.

Database indexes that answer `SUM` or `COUNT` for ranges, places in ranking lists ("you are number 48,211 of 2 million"), free space in file systems: the same idea.

## Objectives

After this page you can:

- decide between a list, prefix sums and a tree
- build a segment tree in a list, change it and ask it
- explain and write a Fenwick tree
- change whole ranges with "lazy" markings
- count smaller elements behind each number

## Prerequisites

- [Prefix sums](/programming/dsa/10-prefix-sums/)
- [Heaps](/programming/dsa/23-heaps/): a tree in a list
- [Bits](/programming/dsa/38-bits/): `x & -x`

## Mental model

```mermaid
flowchart TB
  A["questions about ranges"] --> B{"Does the data change?"}
  B -->|no| C["sums: prefix sums"]
  B -->|yes| D{"What is asked?"}
  D --> E["sums, counting: Fenwick tree"]
  D --> F["minimum, maximum, anything else: segment tree"]
  D --> G["whole ranges are changed: segment tree with lazy"]
```

A company: each manager knows the total of their department. If an employee sells something, only their own superiors need to know, up to the boss. If you want the total of three departments, you ask three managers, and not 300 employees.

**How you recognise it:** "after each change", "any range", limits of about 10⁵ for changes **and** questions. Or "how many smaller ones are behind it".

## In depth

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

(With several kinds of brackets, two numbers are too few. What is left of a block is a row of closing ones, followed by a row of opening ones, and when joining, the kinds must fit.)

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

"The largest of a range" does not say **where**. Binary search with `highest(0, m)` would work, and costs O(log² n). But the tree itself is already a binary search. Each node knows the maximum of its range. Begin at the top, and ask the **left** child first:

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

**The signal:** "the first one from the left that is large enough", with changes in between. (Without changes: prefix maximum and binary search.) If you look for the first one from place a on, go up from the leaf a, until a right neighbour is large enough, and then down as above. In the same way, a tree of **counts** finds the k-th smallest: go to the left if there are at least k, otherwise subtract the left count, and go to the right.

### If nothing changes: the sparse table

Is there never a change, but very many questions about the minimum? Then even O(1) per question is possible. Calculate beforehand the minimum of each piece whose length is a **power of two**: 1, 2, 4, 8. Each piece is put together from two halves that are already known:

```algo
title The minimum of the places 1 to 6
array 5 2 8 4 7 3 9 6
step Six numbers. The greatest power of two that fits is 4. | mark blue 1-6
step One piece with length 4 from the front: places 1 to 4, minimum 2. | mark green 1-4
step One with length 4 from the back: places 3 to 6, minimum 3. | mark orange 3-6
step Together they cover everything. The places 3 and 4 are counted twice, but for a minimum that does no harm. | mark green 1,2; purple 3,4; orange 5,6 | note min(2, 3) = 2
```

```python title="FixedMin.py"
class FixedMin:
    def __init__(self, nums):
        self.table = [list(nums)]                       # table[k][i]: minimum of 2**k numbers from i on
        half = 1
        while 2 * half <= len(nums):
            last = self.table[-1]
            self.table.append([min(last[i], last[i + half]) for i in range(len(nums) - 2 * half + 1)])
            half *= 2

    def smallest(self, a, b):
        k = (b - a + 1).bit_length() - 1                # the greatest power of two that fits
        return min(self.table[k][a], self.table[k][b - 2 ** k + 1])

f = FixedMin([5, 2, 8, 4, 7, 3, 9, 6])
print(f.table)
print(f.smallest(1, 6), f.smallest(2, 4), f.smallest(6, 6))
```

```text
[[5, 2, 8, 4, 7, 3, 9, 6], [2, 2, 4, 4, 3, 3, 6], [2, 2, 3, 3, 3], [2]]
2 4 9
```

It needs n log n numbers. For sums it does not work, because the numbers in the middle would be counted twice. But for sums you have the prefix sums.

### The Fenwick tree

It can do less (only sums), but consists of two short loops, and needs only n numbers. The idea: place i (counted from 1) is responsible for as many numbers as the **lowest bit** of i is worth:

| Place | Binary | Lowest bit | Is responsible for |
| --- | --- | --- | --- |
| 1 | 0001 | 1 | 1 |
| 2 | 0010 | 2 | 1 to 2 |
| 3 | 0011 | 1 | 3 |
| 4 | 0100 | 4 | 1 to 4 |
| 6 | 0110 | 2 | 5 to 6 |
| 8 | 1000 | 8 | 1 to 8 |

As bars, it looks like this. Each bar covers the numbers for which its place is responsible:

```algo
title Who is responsible for what?
grid 8 8 8 8 8 8 8 8 / 4 4 4 4 _ _ _ _ / 2 2 _ _ 6 6 _ _ / 1 _ 3 _ 5 _ 7 _
cols 1 2 3 4 5 6 7 8
names bit_8 bit_4 bit_2 bit_1
step Place 8 covers all eight, place 4 the first four, place 6 the numbers 5 and 6. Odd places cover only themselves. | mark blue 0:0-0:7; green 1:0-1:3; orange 2:0,2:1,2:4,2:5; gray 3:0,3:2,3:4,3:6
step The sum of the first 7: place 7 covers the 7 ... | mark green 3:6 | row places: 7
step ... in front of it, place 6 covers 5 and 6 ... | mark green 3:6,2:4,2:5 | row places: 7 6
step ... and in front of that, place 4 covers 1 to 4. No gap, no overlap. | mark green 3:6,2:4,2:5,1:0-1:3 | row places: 7 6 4
step Now number 3 changes. Look straight up from column 3: whose bars lie above it? | mark orange 3:2,1:0-1:3,0:0-0:7 | row places: 3 4 8 | note places 3, 4 and 8
```

- **The sum of the first i: subtract the lowest bit,** again and again, until 0. For 7 (111): places 7, 6 (110), 4 (100). A place covers as many numbers as its lowest bit is worth, so by subtracting it you land exactly in front of its bar.
- **Change place i: add the lowest bit,** until the end of the list. For 3 (0011): places 3, 4 (0100), 8 (1000). Adding the lowest bit makes a carry, and the result has a larger lowest bit: that is the next longer bar that lies above you. All of these contain the number, and nobody else does.

```algo
title Fenwick tree over eight numbers
grid 3 1 4 1 5 9 2 6 / 3 4 4 9 5 14 2 31
cols 1 2 3 4 5 6 7 8
names numbers tree
step Place 4 contains the sum of 1 to 4, place 6 that of 5 to 6. | mark blue 0:0-0:3,1:3; orange 0:4,0:5,1:5
step The sum of the first 7: place 7 (2) ... | mark green 1:6; blue 0:6
step ... 7 - 1 = 6: plus 14 ... | mark green 1:6,1:5; blue 0:4-0:6
step ... 6 - 2 = 4: plus 9. Then 4 - 4 = 0: finished. | mark green 1:6,1:5,1:3; blue 0:0-0:6 | note 2 + 14 + 9 = 25
step Number 3 grows by 10: change place 3, then 3 + 1 = 4, then 4 + 4 = 8. | set 0:2=14 1:2=14 1:3=19 1:7=41 | mark orange 0:2,1:2,1:3,1:7 | note 3 places
```

> `change(i, value)` and `between(a, b)` for sums. (On LeetCode: 307, Range Sum Query - Mutable. Medium.)

```python title="ChangingSums.py"
class ChangingSums:
    def __init__(self, nums):
        self.nums = [0] * len(nums)
        self.tree = [0] * (len(nums) + 1)              # place 0 stays empty
        for i, value in enumerate(nums):
            self.change(i, value)

    def change(self, i, value):
        more = value - self.nums[i]
        self.nums[i] = value
        i += 1
        while i < len(self.tree):
            self.tree[i] += more
            i += i & -i

    def first(self, count):
        """Sum of the first `count` numbers."""
        total = 0
        while count:
            total += self.tree[count]
            count -= count & -count
        return total

    def between(self, a, b):
        return self.first(b + 1) - self.first(a)

s = ChangingSums([1, 3, 5])
print(s.between(0, 2))
s.change(1, 2)
print(s.between(0, 2), s.between(1, 1))
```

```text
9
8 2
```

`between` is the trick from lesson 10: a long piece minus the piece in front of it. That is why it works for sums, but not for the minimum: you cannot subtract a minimum.

### Counting smaller ones

> For each number: how many smaller ones are to its right? `[5, 2, 6, 1]` gives `[2, 1, 1, 0]`. (On LeetCode: 315, Count of Smaller Numbers After Self. Hard.)

Go through the list **from right to left**, and keep a table "how often have I seen value v?". The answer is then the sum of all entries below my value: a range question, with changes in between.

The values may be huge (10⁹). But only their **order** counts. So replace each with its rank among all: the smallest one becomes 1, the next 2, and so on. This is called "compressing coordinates":

```python title="smaller_behind.py"
def smaller_behind(nums):
    rank = {v: i for i, v in enumerate(sorted(set(nums)), 1)}
    tree = [0] * (len(rank) + 1)
    result = []
    for x in reversed(nums):
        i = rank[x] - 1                 # everything smaller than x
        count = 0
        while i:
            count += tree[i]
            i -= i & -i
        result.append(count)
        i = rank[x]                     # now I have seen x as well
        while i < len(tree):
            tree[i] += 1
            i += i & -i
    return result[::-1]

print(smaller_behind([5, 2, 6, 1]))
```

```text
[2, 1, 1, 0]
```

O(n log n). The same thing solves "wrong pairs" from lesson 18 (there with merge sort), and gives you the place in a ranking list.

**Triples: stand in the middle.** "How many triples i < j < k have a[i] < a[j] < a[k]?" (Relatives on LeetCode: 1395, 2179.) From the ends, it is a mess. But if I stand at the **middle** one, both sides are independent: (smaller ones on my left) · (larger ones on my right). Each factor is a question for the Fenwick tree:

```python title="rising_triples.py"
def rising_triples(nums):                            # all numbers different
    order = sorted(nums)
    rank = {x: i + 1 for i, x in enumerate(order)}
    n = len(nums)
    tree = [0] * (n + 1)
    total = 0
    for i, x in enumerate(nums):
        r = j = rank[x]
        smaller_left = 0
        while j:
            smaller_left += tree[j]
            j -= j & -j
        smaller_right = (r - 1) - smaller_left       # all smaller ones, minus those on the left
        larger_right = (n - 1 - i) - smaller_right
        total += smaller_left * larger_right
        while r <= n:
            tree[r] += 1
            r += r & -r
    return total

print(rising_triples([2, 1, 3, 5, 4]))
```

```text
4
```

**And if the middle one is not the one in between?** For "small, large, medium" (a[i] < a[k] < a[j]), stand at i. After i, there are g larger ones, and any two of them make a pair: g(g - 1)/2. Each pair is either in rising order or in falling order. The rising ones you can already count: added up over all i, they are exactly the result of `rising_triples`. So subtract them, and the falling ones are left. For `[2, 1, 3, 5, 4]`: g is 3, 3, 2, 0, 0. That gives 3 + 3 + 1 = 7 pairs. Minus 4 rising triples: 3. (They are 2 5 4, 1 5 4 and 3 5 4.) The trick is general: **count more than you want, then subtract what you can count.** (With equal values, their pairs must go out as well.)

**The k-th smallest from a Fenwick tree.** The tree counts how often each rank occurs, as in `smaller_behind`. Which rank is the k-th smallest one? Do not search with `first` again and again. Walk along the bars, from the longest step to the shortest. "Are there fewer than k under this bar? Then I jump over it, and subtract its number from k."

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

### Which tree when?

| | Fenwick | Segment tree |
| --- | --- | --- |
| Can do | sums, counting, XOR | everything that can be put together |
| Lines of code | about 10 | about 25, with lazy 40 |
| Memory | n | 2n to 4n |
| Change ranges | only with tricks | yes, with lazy |
| In the interview | quick to write | easier to explain |

## Worked example

**Problem: Whole ranges.** `add(a, b, value)` adds something to **all** places from a to b. `highest(a, b)` returns the maximum of a range. (Needed for the calendar problems on LeetCode: 732, My Calendar III. Hard.)

1. **Simple:** change each leaf separately. For a range of 100,000 places, that is 100,000 · log n. Too slow.
2. **Idea:** if a node lies **completely** in the range, then all its leaves grow by the value. So its maximum also grows by exactly this value. I need not tell the children. I **write a note**: "everything below me still gets +5".
3. **When do the children need to know?** Only when somebody walks past there. Whoever is lazy pays later, and often never. This is **lazy propagation**.
4. **For the maximum, it is even simpler:** the note can stay where it is. On the way back, each node calculates: `my maximum = larger of the two children + my note`. For a question, the notes on the way down are added.
5. **Recursively:** `go(node, low, high)` where the node is responsible for low to high. Three cases: completely outside, completely inside, partly.

```python title="RangeAdd.py"
class RangeAdd:
    def __init__(self, nums):
        self.n = len(nums)
        self.top = [0] * (4 * self.n)           # the maximum, notes of this node included
        self.note = [0] * (4 * self.n)          # everything below me gets this as well
        self._build(1, 0, self.n - 1, nums)

    def _build(self, node, low, high, nums):
        if low == high:
            self.top[node] = nums[low]
            return
        mid = (low + high) // 2
        self._build(2 * node, low, mid, nums)
        self._build(2 * node + 1, mid + 1, high, nums)
        self.top[node] = max(self.top[2 * node], self.top[2 * node + 1])

    def add(self, a, b, value):
        self._add(1, 0, self.n - 1, a, b, value)

    def _add(self, node, low, high, a, b, value):
        if b < low or high < a:                 # completely outside
            return
        if a <= low and high <= b:              # completely inside
            self.top[node] += value
            self.note[node] += value
            return
        mid = (low + high) // 2
        self._add(2 * node, low, mid, a, b, value)
        self._add(2 * node + 1, mid + 1, high, a, b, value)
        self.top[node] = max(self.top[2 * node], self.top[2 * node + 1]) + self.note[node]

    def highest(self, a, b):
        return self._highest(1, 0, self.n - 1, a, b)

    def _highest(self, node, low, high, a, b):
        if b < low or high < a:
            return float("-inf")
        if a <= low and high <= b:
            return self.top[node]
        mid = (low + high) // 2
        return self.note[node] + max(self._highest(2 * node, low, mid, a, b),
                                     self._highest(2 * node + 1, mid + 1, high, a, b))

r = RangeAdd([1, 2, 3, 4])
r.add(0, 1, 5)
print(r.highest(0, 3), r.highest(2, 2))
r.add(1, 3, -4)
print(r.highest(1, 3))
```

```text
7 3
3
```

Watch the notes at work, with `[1, 2, 3, 4]`. Each box shows the maximum of the node, the row below shows the notes that are not 0:

```algo
title add(0, 1, 5), then highest(2, 2), then add(1, 3, -4)
grid 4 4 4 4 / 2 2 4 4 / 1 2 3 4
cols 0 1 2 3
names all halves leaves
step At the beginning: the maximum of each range. | mark blue 0:0-0:3 | row notes: none
step add(0, 1, 5): the left half lies completely in the range. Its maximum becomes 7, and it gets the note +5. The leaves 1 and 2 are not touched. | set 1:0=7 1:1=7 | mark orange 1:0,1:1 | row notes: left_half:+5
step On the way back, the root takes the larger one of 7 and 4. | set 0:0=7 0:1=7 0:2=7 0:3=7 | mark orange 0:0-0:3 | row notes: left_half:+5
step highest(2, 2): root, right half, leaf 2. No note on this way. The answer is 3. | mark green 2:2; blue 1:2,1:3,0:0-0:3 | row notes: left_half:+5
step add(1, 3, -4): the right half lies completely in it: 4 - 4 = 0, note -4. | set 1:2=0 1:3=0 | mark orange 1:2,1:3 | row notes: left_half:+5 right_half:-4
step The left half lies in it only partly. So down to leaf 1: 2 - 4 = -2. (A leaf gets a note as well, but nobody ever reads it.) | set 2:1=-2 | mark orange 2:1 | row notes: left_half:+5 right_half:-4 leaf_1:-4
step Back up: max(1, -2) = 1, plus the own note 5 = 6. Then the root: max(6, 0) = 6. | set 1:0=6 1:1=6 0:0=6 0:1=6 0:2=6 0:3=6 | mark green 1:0,1:1,0:0-0:3 | row notes: left_half:+5 right_half:-4 leaf_1:-4 | note nobody told the leaves about the +5
```

6. **Cost:** O(log n) for both, since on each level at most two nodes are only "partly" in the range.
7. **For sums,** `max` becomes `+`. And three places change, because five more **for each leaf** is not five more in total. "Completely inside": `sum += value * (high - low + 1)`. On the way back in `_add`: `sum = left + right + note * (high - low + 1)`. And in a question that is only partly in the range, the note counts for those leaves that are asked for: `note * (min(b, high) - max(a, low) + 1)` instead of `note`. The whole program for sums comes in the next section.

8. **Why `4 * n` places?** The tree has at most one level more than a full one. If n is not a power of two, the lowest level can be nearly empty, but its places are numbered all the same. 4n is always enough.
9. **For My Calendar III,** the times go up to 10⁹, and nobody makes a list that long. Replace the times by their ranks (see above), if all of them are known beforehand. If they arrive one by one, keep `top` and `note` in dictionaries: only the nodes that were really visited exist. (For small numbers of appointments, the differences of lesson 10 (+1 at each beginning, -1 at each end, sorted by time) are enough.)

### Passing the notes on: set and add

> Now two commands: "add v to the whole range", and "**set** the whole range to v". And sums are asked for. (Relatives on LeetCode: 699, Falling Squares; 715.)

In `RangeAdd`, a note could stay where it was, because with adding, the order does not matter. With **setting**, it does: "set to 7, then add 2" gives 9, "add 2, then set to 7" gives 7. So an old note must never lie **below** a newer one and still come later. The way out: before you go below a node, **pass its note on** to both children, and clear it.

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
print(r.total(0, 3), r.total(1, 1))
r.change(0, 1, new=7)
r.change(1, 2, more=2)
print(r.total(0, 3), [r.total(i, i) for i in range(4)])
```

```text
30 7
35 [7, 9, 10, 9]
```

Follow the second part. After "+5 for all", the numbers are 6, 7, 8, 9, but only the root knows it: one note. "Set 0 to 1 to 7" goes below the root. So the +5 is first passed on to both halves, and then the left half gets "set 7", which clears its +5. "+2 for 1 to 2" goes below both halves, so their notes move down to the leaves. The result: 7, 9, 10, 9.

- **`_command` is the heart.** It is used for the command from outside, and for passing on. That is why the order can never be mixed up.
- **Only add?** Then leave out everything with `set`. **Maximum in place of the sum?** Then leave out `* size`.

**Only sums, but whole ranges change?** Then two Fenwick trees are enough, and the code is short. Let D be the differences (lesson 10). The number at place j is D[0] + ... + D[j]. In the sum of the places 0 to k, D[j] is contained k + 1 - j times. So: sum = (k + 1) · (sum of D[j]) - (sum of j · D[j]). One tree holds D[j], the other one j · D[j]. Adding v to the range a to b changes both at a, and at b + 1.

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

## For the second visit

### The area of overlapping rectangles

> Rectangles lie on a table, some of them on top of each other. How large is the covered area? (On LeetCode: 850, Rectangle Area II. Hard.)

Push a vertical line from left to right over the table (the sweep line from [lesson 19](/programming/dsa/19-sorting-to-solve/)). It only has to stop where a rectangle begins or ends. Between two stops, the picture does not change: the area is **width of the strip · covered height**.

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

### Good to know

- **Which operations fit the sparse table?** Those that do not mind counting something twice: minimum, maximum, greatest common divisor, `&` and `|`. Not: sum, product, XOR, number of.
- **What does an empty block report?** The value that changes nothing: 0 for a sum, infinity for a minimum, 0 for the greatest common divisor. And some things cannot be joined at all from small reports, such as the median.
- **The k-th smallest number in the range a to b,** for many ranges: build a tree of counts over the ranks, and keep **all its old versions**, one after each number. One more number changes only one way from the root to a leaf. So a new version needs only about log n new nodes, and shares all others with the old one. The version after b minus the version before a contains exactly the numbers of the range. (*Persistent segment tree*.)

## Demo lab

1. Solve `RangeMin` and `ChangingSums` with the judge.
2. Print `tree` of `RangeMin([5, 2, 8, 4, 7])`. The length is not a power of two. Does it still work? What does the root contain?
3. Compare three solutions with 20,000 numbers, 2,000 changes and 2,000 questions: a plain list with `sum`, prefix sums that are calculated anew, and the Fenwick tree.

<details>
<summary>What you should see</summary>

```python title="look.py"
from solutions.RangeMin import RangeMin

r = RangeMin([5, 2, 8, 4, 7])
print(r.tree)
print(all(r.smallest(a, b) == min([5, 2, 8, 4, 7][a:b + 1]) for a in range(5) for b in range(a, 5)))
```

```text
[0, 2, 4, 2, 4, 5, 2, 8, 4, 7]
True
```

With lengths that are not a power of two, some inner nodes put ranges together that are not neighbours. The two fingers never use these nodes wrongly, so the answers are right anyway. This only works if the order does not matter (minimum, sum). If it does matter (putting texts together, for example), fill up to a power of two, and collect two separate results in `smallest`: one from the left finger, to which you add on the right, and one from the right finger, to which you add on the left.

For step 3:

```python title="compare.py" norun
import random
import time
from itertools import accumulate
from ChangingSums import ChangingSums

for n in (100, 1_000, 20_000):
    nums = [random.randrange(1000) for _ in range(n)]
    calls = [(random.randrange(n), random.randrange(1000), *sorted((random.randrange(n), random.randrange(n))))
             for _ in range(2_000)]

    tree = ChangingSums(nums)
    start = time.perf_counter()
    for i, value, a, b in calls:
        tree.change(i, value)
        tree.between(a, b)
    print(f"{n:6} tree   {(time.perf_counter() - start) * 1000:8.1f} ms")

    plain = nums[:]
    start = time.perf_counter()
    for i, value, a, b in calls:
        plain[i] = value
        sum(plain[a:b + 1])
    print(f"{n:6} sum    {(time.perf_counter() - start) * 1000:8.1f} ms")

    plain = nums[:]
    start = time.perf_counter()
    for i, value, a, b in calls:
        plain[i] = value
        before = list(accumulate(plain, initial=0))
        before[b + 1] - before[a]
    print(f"{n:6} prefix {(time.perf_counter() - start) * 1000:8.1f} ms")
```

```text title="Example run"
   100 tree        2.0 ms
   100 sum         1.8 ms
   100 prefix      8.1 ms
  1000 tree        4.6 ms
  1000 sum         9.4 ms
  1000 prefix     56.3 ms
 20000 tree        7.6 ms
 20000 sum       181.2 ms
 20000 prefix   1144.3 ms
```

`calls` holds for each round a place, a new value, and the two ends of the question. The star in front of `sorted(...)` lays its two results into the tuple one by one.

With 100 numbers, `sum` is as good as the tree: it is written in C. With 1,000, the tree is ahead, and with 20,000, it is far ahead. Prefix sums that are calculated anew after each change are the worst choice. So for a few hundred numbers, or for a few questions, take the plain list. Measure before you make things complicated.

</details>

## Exercises

**Recall**

1. What does an inner node of a segment tree contain?
2. For which places is place 12 in a Fenwick tree responsible?
3. What does "lazy" mean?

**Apply**

4. **Hard: Smaller ones behind.** `python3 judge.py smaller_behind`.
5. **Hard: Whole ranges.** `python3 judge.py RangeAdd`.
6. A ranking list: `score(points)` enters a result, `place(points)` says how many are better, plus one. Points are between 0 and 10,000. Write it with a Fenwick tree.

**Troubleshoot**

7. A Fenwick tree goes on for ever when changing place 0. Why, and how is it avoided?
8. A colleague uses the Fenwick tree for minimums, with `between = first(b + 1) - first(a)`. What comes out?
9. `RangeAdd` for sums instead of the maximum returns much too small results. In the case "completely inside" there is `total += value`. What is missing?

**Design**

10. A monitoring system stores one value per second, for a year. The question: "maximum per pixel" for any period on a screen with 1,000 pixels. How do you store the data?
11. The numbers never change, and there are ten million questions about the minimum of any range. Can it be done in O(1) per question?
12. How do you calculate with one Fenwick tree the case "change ranges, ask for single places"? (Think of the differences from lesson 10.)

<details>
<summary>Solutions</summary>

1. The result (sum, minimum, ...) of its whole range, put together from its two children.
2. 12 is 1100, the lowest bit is worth 4. So for the four places 9 to 12.
3. A change is only noted down at the top, and passed on when somebody needs it.
4. See [Counting smaller ones](#counting-smaller-ones).
5. See [Worked example](#worked-example).
6. Count per number of points:

   ```python title="ranking.py"
   class Ranking:
       def __init__(self):
           self.tree = [0] * 10_002
           self.total = 0

       def score(self, points):
           self.total += 1
           i = points + 1
           while i < len(self.tree):
               self.tree[i] += 1
               i += i & -i

       def place(self, points):
           not_better, i = 0, points + 1
           while i:
               not_better += self.tree[i]
               i -= i & -i
           return self.total - not_better + 1

   r = Ranking()
   for p in (300, 500, 500, 120):
       r.score(p)
   print(r.place(500), r.place(300), r.place(120))
   ```

   ```text
   1 3 4
   ```

7. `0 & -0` is 0, so i stays 0 for ever. That is why the places are counted from 1.
8. The minimum of the first b + 1 minus the minimum of the first a: a meaningless number. Minimums cannot be subtracted. Take a segment tree.
9. The number of leaves: `total += value * (high - low + 1)`. Each of them grows by the value.
10. Summaries on several levels: maximum per minute, hour, day. For a period, take the level at which there are about 1,000 values. That is what Prometheus-like systems with "downsampling" do. It is a segment tree with only the useful levels.
11. Yes, with the [sparse table](#if-nothing-changes-the-sparse-table): calculate beforehand the minimum for each start and each length that is a power of two (n log n numbers). Each range is covered by two such pieces that may overlap. For the minimum, overlapping does no harm.
12. Store the differences: `add(a, b, v)` adds v at a, and subtracts it at b + 1. The value at place i is then the sum of the first i + 1 differences.

</details>

## Break-fix scenario

Time limit: 10 minutes. The sums are right at the beginning. After the first change, they are right too. When the **same** place is changed a second time, they are wrong.

```python title="broken.py"
class ChangingSums:
    def __init__(self, nums):
        self.nums = list(nums)
        self.tree = [0] * (len(nums) + 1)
        for i, value in enumerate(nums):
            self.add(i, value)

    def add(self, i, more):
        i += 1
        while i < len(self.tree):
            self.tree[i] += more
            i += i & -i

    def change(self, i, value):
        self.add(i, value - self.nums[i])

    def between(self, a, b):
        return self.first(b + 1) - self.first(a)

    def first(self, count):
        total = 0
        while count:
            total += self.tree[count]
            count -= count & -count
        return total
```

Test it with `python3 judge.py ChangingSums broken/41.py`. Which two things in the object must always fit together?

<details>
<summary>Solution</summary>

The tree is changed, `self.nums` is not. The next change calculates the difference from the **old** value. So: `self.nums[i] = value` in `change`.

The same fact (the current value) is stored in two places here, in `nums` and in the tree. Whoever stores something twice must always change both. This is the price of every index, every cache and every summary, and the most frequent reason for "the numbers do not add up".

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? A list never changes, and there are many questions about sums. What is best?
+ Prefix sums
- Fenwick tree
- Segment tree

? What is `40 & -40`? Type the number.
= 8

? A segment tree for 1,024 numbers: how many inner nodes change with one leaf? Type the number.
= 10

? Which places of the Fenwick tree are added for the sum of the first 6?
- 6, 5, 4, 3, 2, 1
+ 6 and 4
- 6 and 3

? A Fenwick tree has 8 places. Place 5 is changed. Which others must be changed too?
+ 6 and 8
- 4 and 1
- 6 and 7

? Minimum of a range, with changes. What fits?
- Fenwick tree with subtraction
+ Segment tree
- Prefix sums

? What does "compressing coordinates" mean?
+ Replacing the values with their rank
- Packing the list with gzip
- Rounding the values

? Where is the parent of node 13 in the list? Type the number.
= 6

? Why does nobody have to go down to the leaves for a node that lies completely in the range?
+ Its stored result already describes the whole range
- The leaves are empty
- It would be wrong

? What does the note in a lazy tree mean?
- This node is broken
+ All below me still get this value
- This node was deleted
```

## Common mistakes

- **Counting from 0 in a Fenwick tree.** Endless loop.
- **Forgetting to update the stored value.**
- **Subtracting minimums.**
- **Mixing up "b included" and "b not included".** Write it into the comment.
- **A tree where a list would do.** For a few hundred numbers, or a few questions, `sum` is quick enough.

## In production

- **Hardly anybody writes them by hand.** The idea is in time series databases, in ClickHouse ("projections", materialised views), and in every "summary per hour" table.
- **Redis sorted sets** answer "which place?" in O(log n): `ZRANK`. They use a skip list that also counts how many it jumps over (lesson 43).
- **Summaries must fit the data:** whoever corrects a value from yesterday must also correct the hour and the day.
- **Averages** cannot be put together from averages. Store the sum and the number.

## The same idea in other languages

- **[Go](/programming/go/05-slices/):** the Fenwick tree looks the same, `i += i & -i`.
- **[Rust](/programming/rust/16-collections/):** with `usize`, there is no `-i`. Write `i & i.wrapping_neg()`.
- **C++:** the usual choice in programming contests: `long long t[2 * N]`, and the loop from `RangeMin`.

## Oral questions

1. *Many changes, many sums over ranges. What do you do?* Strong answer: compare the three rows, tree with O(log n) for both. ([Between the extremes](#between-the-extremes))
2. *How does a segment tree answer a question about a range?* Strong answer: at most two nodes per level, completely inside is taken at once. ([The segment tree](#the-segment-tree))
3. *Explain the Fenwick tree.* Strong answer: lowest bit is the length; a sum subtracts it until 0, a change adds it until the end; only things that can be subtracted. ([The Fenwick tree](#the-fenwick-tree))
4. *How do you count smaller elements to the right?* Strong answer: from the right, ranks, count and ask; alternative merge sort. ([Counting smaller ones](#counting-smaller-ones))
5. *What is lazy propagation?* Strong answer: note at the topmost complete node, pass on only when needed; example +5. ([Worked example](#worked-example))

## Cheat sheet

| Need | Tool | Change | Ask |
| --- | --- | --- | --- |
| No changes, sums | prefix sums | - | O(1) |
| No changes, minimum | sparse table | - | O(1) |
| Sums, counting | Fenwick | O(log n) | O(log n) |
| Minimum, maximum | segment tree | O(log n) | O(log n) |
| Add to ranges | lazy | O(log n) | O(log n) |

| Fenwick | |
| --- | --- |
| Ask for the first i | `while i: total += t[i]; i -= i & -i` |
| Change i | `while i < len(t): t[i] += d; i += i & -i` |
| Counted from | 1 |

## Primary sources

- [cp-algorithms: segment tree](https://cp-algorithms.com/data_structures/segment_tree.html)
- [cp-algorithms: Fenwick tree](https://cp-algorithms.com/data_structures/fenwick.html)
- [Codeforces: efficient and easy segment trees](https://codeforces.com/blog/entry/18051), the version with two fingers

```next
You can change and ask at the same time, and neither of the two has to wait.
The guest puts a small box on the table. Five compartments, not one more. "These are the recipes that lie within reach. If a new one comes, the one goes that nobody has used for longest. And looking up, putting in, throwing out: all of it at once, without searching." Lena thinks of the dictionary. Then of the chain. Then of both at the same time.
/programming/dsa/42-design-problems/ | Design a data structure
```
