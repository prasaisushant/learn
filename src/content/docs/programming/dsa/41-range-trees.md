---
title: Fenwick and segment trees
description: Sums and minimums of any range, while the data keeps changing. Two trees in a plain list, and what "lazy" means.
sidebar:
  label: Fenwick and segment trees
  order: 41
---

*Tested with Python 3.14.6. Time: about 110 minutes with the lab.*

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

As in the heap (lesson 23), the tree lies in a plain list, without nodes: the children of `i` are at `2 * i` and `2 * i + 1`, the parent is at `i // 2`. The root is at 1, and the leaves are at n to 2n - 1.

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

How does `smallest` work? Two fingers begin at the leaves, and go up level by level. If the left finger stands on a **right** child, the parent contains too much (its left child does not belong to the range). So take the node itself, and move one to the right. The same on the other side. Otherwise, the parent does the work of both. At most two nodes per level: O(log n).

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

- **The sum of the first i:** take place i, then jump to the front by the lowest bit, until 0. For 7 (111): places 7, 6, 4. That is 7, 5 to 6, 1 to 4. Complete!
- **Change place i:** all who are responsible for it must know. Jump **backwards** by the lowest bit. For 3: places 3, 4, 8.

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

6. **Cost:** O(log n) for both, since on each level at most two nodes are only "partly" in the range.
7. **For sums,** the note must be multiplied by the number of leaves: `sum += value * (high - low + 1)`.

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

With lengths that are not a power of two, some inner nodes put ranges together that are not neighbours. The two fingers never use these nodes wrongly, so the answers are right anyway. This only works if the order does not matter (minimum, sum). For other cases, fill up to a power of two.

In step 3, `sum` is surprisingly good: it is written in C, and 20,000 numbers take about a tenth of a millisecond. The tree wins clearly only from some 100,000 numbers on. Measure before you make things complicated.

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
11. Yes: calculate beforehand the minimum for each start and each length that is a power of two (n log n numbers, "sparse table"). Each range is covered by two such pieces that may overlap. For the minimum, overlapping does no harm.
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
- **A tree where a list would do.** For a few thousand numbers, `sum` is quicker.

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
3. *Explain the Fenwick tree.* Strong answer: lowest bit is the length, forwards and backwards, only things that can be subtracted. ([The Fenwick tree](#the-fenwick-tree))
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
