---
title: Binary search
description: Halve the work with each question. One form for all cases, first and last places, turned lists, peaks, and how never to be wrong by one again.
sidebar:
  label: Binary search
  order: 16
---

*Tested with Python 3.14.6. Time: about 95 minutes with the lab.*

```story
"Later than page 500?" asks Lena. "Later." "Later than 750?" "Not later."
With each question she opens the closed book in the middle of what is left. 625, 687, 656. At the tenth question, she says: "Page 641." The guest nods.
"One thousand pages, ten questions," says Mira. "And for a million pages?" Lena thinks. "Twenty," she says, and is surprised herself.
```

```guess
? A telephone book has one billion names, in order. How many looks do you need at most to find a name?
+ About 30
- About 1,000
- About 500 million
! Each look halves the rest. 1,000 becomes 1 after 10 halvings, a million after 20, a billion after 30. This is O(log n) from lesson 02.
```

## The basics first

### The idea

The list is **sorted**. Look at the middle. If the value there is too small, then everything to the left of it is too small as well: throw away the left half. Otherwise throw away the right one. Repeat.

```algo
title Where is 23?
array 2 5 8 12 16 23 38
step lo = 0 and hi = 6 are the borders. The middle is (0 + 6) // 2 = 3. | at lo=0 hi=6 mid=3 | mark blue 0-6; orange 3
step 12 is smaller than 23. So the places 0 to 3 are out. lo = 4. | at lo=4 hi=6 mid=5 | mark gray 0-3; blue 4-6; orange 5
step 23. Found, after two looks. | at mid=5 | mark gray 0-4,6; green 5 | note 5
```

```python title="look.py"
def search(nums, target):
    lo, hi = 0, len(nums) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if nums[mid] == target:
            return mid
        if nums[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1

print(search([2, 5, 8, 12, 16, 23, 38], 23))
```

```text
5
```

This is the classic form. It answers one question: "Where is exactly this value?" It is short, and yet famous for mistakes. `<` or `<=`? `mid` or `mid + 1`? In 2006 it became known that the version in the library of Java had contained an error for nine years.

So we will learn **one single form** which fits all cases, and which you can check by thinking instead of trying.

### One form for all: find the first True

Imagine a row of answers to a yes-no question. On the left all are False, and from some place on, all are True:

```text
False False False True True True True
                  ^ find this place
```

Any sorted list becomes such a row, if you ask "is the value at least 12?" for each place. Now search for the **first True**:

```python title="first_true.py"
def first_true(lo, hi, ok):
    while lo < hi:
        mid = (lo + hi) // 2
        if ok(mid):
            hi = mid              # mid could be the first True: keep it
        else:
            lo = mid + 1          # mid is False: out
    return lo

nums = [2, 5, 8, 12, 16, 23, 38]
print(first_true(0, len(nums), lambda i: nums[i] >= 12))
print(first_true(0, len(nums), lambda i: nums[i] >= 13))
print(first_true(0, len(nums), lambda i: nums[i] >= 99))
```

```text
3
4
7
```

`lambda i: nums[i] >= 12` is a small function without a name. It is the same as `def ok(i): return nums[i] >= 12`: it gets a place `i` and answers True or False. We hand it over to `first_true`, which calls it under the name `ok`. ([More about functions as values](/programming/python/08-functions/))

There are only four lines to remember, and each has a reason:

| Line | Why |
| --- | --- |
| `hi = len(nums)`, not `- 1` | The answer may be "nowhere". Then it is the place behind the end, 7 here |
| `while lo < hi` | As long as more than one place is possible |
| `hi = mid` | If mid is True, it can itself be the answer. Don't throw it away |
| `lo = mid + 1` | If mid is False, it cannot be the answer |

Does it always end? `mid` is rounded down, so it is always smaller than `hi`. So `hi = mid` makes the range smaller, and `lo = mid + 1` does so, too. After each round, less is left. At the end, `lo == hi`, and that is the answer. **No `-1`, no `<=`, no special case.**

And exactly finding a value? Search the first place with "at least target", then look whether it is there:

```python title="binary_search.py"
def binary_search(nums, target):
    lo, hi = 0, len(nums)
    while lo < hi:
        mid = (lo + hi) // 2
        if nums[mid] >= target:
            hi = mid
        else:
            lo = mid + 1
    return lo if lo < len(nums) and nums[lo] == target else -1

print(binary_search([2, 5, 8, 12, 16, 23, 38], 23), binary_search([2, 5, 8], 6))
```

```text
5 -1
```

(On LeetCode: 704, Binary Search. Easy. And without the last check it is 35, Search Insert Position.)

:::tip[First visit?]
Write `first_true` until your hand does it by itself. Then read "First and last place" and "A list that was turned". The median of two lists is one of the hardest problems on the whole site. Leave it for the second visit.
:::

## Why this matters

A program had worked for months. Since some day, it failed, and nobody knew which of the 3,000 changes was to blame. Testing one version took five minutes. All of them: ten days.

The answers form a row: good, good, good, bad, bad, bad. Find the first bad one! 12 tests, one hour. Git has this built in: `git bisect` ([Git course](/programming/git/)). It is LeetCode 278, First Bad Version, word for word.

In real life, two things are a bit different. Perhaps a version cannot be tested, because it does not even start. Then test a neighbour m instead (`git bisect skip` does this). The borders move as always: if m is good, `lo = m + 1`, if it is bad, `hi = m`. Only if the versions directly at the border cannot be tested, a few suspects are left at the end, and not a single one. And with three machines, you test three versions at the same time, at a quarter, a half and three quarters. Then only a quarter is left after each round.

And: every index of a database is a binary search with many branches (lesson 24). If somebody says "the query needs an index", they mean: "at present it looks at every row, instead of halving".

## Objectives

After this page you can:

- write a binary search without a mistake, with one form for all cases
- explain why it ends, and why it finds the right place
- find first and last places, and count how often a value occurs
- use Python's `bisect`
- search in a list that was turned, in a table, and for a peak
- recognise problems with a hidden row "False ... True"

## Prerequisites

- [Big O](/programming/dsa/02-big-o/): O(log n)
- [Arrays](/programming/dsa/05-arrays/): why reading any place costs the same

## Mental model

```mermaid
flowchart LR
  Q["a yes-no question with the answers F F F T T T"] --> M["ask in the middle"]
  M -->|True| L["the answer is here or to the left: hi = mid"]
  M -->|False| R["the answer is further right: lo = mid + 1"]
  L --> M
  R --> M
```

You do not search a value. You search a **border**. During the whole search, two sentences stay true:

- everything to the left of `lo` is False
- everything from `hi` on is True

Such a sentence that stays true in each round is called an **invariant**. When `lo` and `hi` meet, both together say: here is the border. This is the proof that the search is correct, and you can say it in an interview in two sentences.

**How you recognise it:** the input is sorted, or O(log n) is demanded, or you can ask a question whose answer changes only once.

## In depth

### First and last place

> `[1, 3, 3, 3, 7, 9]`, target 3: first place 1, last place 3. (On LeetCode: 34, Find First and Last Position. Medium.)

Two questions, two borders:

- "at least 3?" F **T** T T T T: the first True is 1
- "more than 3?" F F F F **T** T: the first True is 4. The place before it, 3, is the last 3.

```python title="first_and_last.py"
def first_and_last(nums, target):
    def first(ok):
        lo, hi = 0, len(nums)
        while lo < hi:
            mid = (lo + hi) // 2
            if ok(nums[mid]):
                hi = mid
            else:
                lo = mid + 1
        return lo

    begin = first(lambda x: x >= target)
    end = first(lambda x: x > target)
    return [begin, end - 1] if begin < end else [-1, -1]

print(first_and_last([1, 3, 3, 3, 7, 9], 3), first_and_last([1, 3], 2))
```

```text
[1, 3] [-1, -1]
```

`end - begin` is **how often** the value occurs. If you find one 3 and then walk left and right, it is O(n) if everything is a 3. That is why the problem asks for two searches.

### Python has it: bisect

```python title="with_bisect.py"
from bisect import bisect_left, bisect_right, insort

nums = [1, 3, 3, 3, 7, 9]
print(bisect_left(nums, 3), bisect_right(nums, 3))

points = [60, 70, 80, 90]
print(["F", "D", "C", "B", "A"][bisect_right(points, 85)])

insort(nums, 5)
print(nums)
```

```text
1 4
B
[1, 3, 3, 3, 5, 7, 9]
```

- `bisect_left(nums, x)`: the first place with a value **at least** x.
- `bisect_right(nums, x)`: the first place with a value **more** than x.
- `insort` inserts in the right place. Finding it is O(log n), but moving the others is O(n).

With `key=`, `bisect` can search by a part of each entry: `bisect_left(people, 30, key=lambda p: p.age)`. In interviews you may usually use `bisect`, but first ask whether you should write it yourself.

**A trap with pairs.** In a list of `(time, value)`, you want the first entry **after** time 5. `bisect_right(a, (5,))` looks right, but it stops **before** the entry with time 5: a pair that ends earlier counts as smaller, so `(5,) < (5, "x")`. Search with `key=lambda p: p[0]` and the plain number 5, or keep the times in a list of their own.

### A list that was turned

> A sorted list was cut at one place, and the parts were exchanged: `[15, 18, 2, 3, 6, 12]`. Find 3 in O(log n). (On LeetCode: 33, Search in Rotated Sorted Array. Medium.)

The list is no longer sorted. But is there a question with F F T T T T? Yes: "Is the value at most as large as the **last** one?"

```algo
title At most 12?
array 15 18 2 3 6 12
row at most 12: F F T T T T
step The left part is larger than the last value, the right part is not. Find the first True. | at lo=0 hi=6 mid=3 | mark red 0,1; green 2-5
step The middle is place 3, the value 3: True. So hi = 3. The next look goes to the 18. | at lo=0 hi=3 mid=1 | mark gray 4,5; orange 1
step 18: False. lo = 2. The next look goes to the 2. | at lo=2 hi=3 mid=2 | mark gray 0,1,4,5; orange 2
step 2: True. hi = 2. The smallest value is at place 2, and here is the cut. | mark blue 0,1; green 2-5 | note cut = 2
```

So: find the cut. Then you have two normal sorted parts, and you know in which one the target must be:

```python title="find_rotated.py"
from bisect import bisect_left

def find_rotated(nums, target):
    lo, hi = 0, len(nums)
    while lo < hi:
        mid = (lo + hi) // 2
        if nums[mid] <= nums[-1]:
            hi = mid
        else:
            lo = mid + 1
    cut = lo
    if target <= nums[-1]:
        i = bisect_left(nums, target, cut, len(nums))
    else:
        i = bisect_left(nums, target, 0, cut)
    return i if i < len(nums) and nums[i] == target else -1

print(find_rotated([15, 18, 2, 3, 6, 12], 3), find_rotated([15, 18, 2, 3], 4))
```

```text
3 -1
```

The third and fourth value of `bisect_left` say from where to where it searches. Cost: two searches, O(log n). The smallest value alone, `nums[cut]`, is LeetCode 153.

**In one loop.** In solutions of others, you will usually see a different form. It rests on one observation: wherever you cut a turned list in the middle, **at least one half is sorted properly**. And in a sorted half, one look at its two ends tells you whether the value can be in it:

```python title="find_in_one.py"
def find_in_one(nums, target):
    lo, hi = 0, len(nums) - 1
    while lo <= hi:
        middle = (lo + hi) // 2
        if nums[middle] == target:
            return middle
        if nums[lo] <= nums[middle]:                     # the left half is sorted
            if nums[lo] <= target < nums[middle]:
                hi = middle - 1
            else:
                lo = middle + 1
        else:                                            # the right half is sorted
            if nums[middle] < target <= nums[hi]:
                lo = middle + 1
            else:
                hi = middle - 1
    return -1

print(find_in_one([15, 18, 2, 3, 6, 12], 3), find_in_one([15, 18, 2, 3], 4))
```

```text
3 -1
```

With duplicates (LeetCode 81 and 154), the question can fail: in `[3, 1, 3, 3, 3]`, you cannot see from the middle 3 on which side the cut is. If the first, the middle and the last value are all equal, only one thing is certain: neither end is the target (otherwise the middle would be, too). So throw away one value on each side, `lo += 1` and `hi -= 1`, and go on. In the worst case, with nearly all values equal, this is O(n).

### A table

> Each row is sorted, and each row begins with a larger number than the one above ends with. Is the target in it? (On LeetCode: 74, Search a 2D Matrix. Medium.)

Read it row by row, and it is **one** sorted list. Place `i` in this list is the cell in row `i // cols`, column `i % cols` (lesson 11):

```python title="in_table.py"
def in_table(table, target):
    cols = len(table[0])
    lo, hi = 0, len(table) * cols
    while lo < hi:
        mid = (lo + hi) // 2
        if table[mid // cols][mid % cols] >= target:
            hi = mid
        else:
            lo = mid + 1
    return lo < len(table) * cols and table[lo // cols][lo % cols] == target

print(in_table([[1, 3, 5], [7, 9, 11], [20, 30, 40]], 9))
```

```text
True
```

You don't build the long list. You only calculate as if it was there.

### A peak in an unsorted list

> Neighbours are never equal. Find any place that is higher than its neighbours. Outside, everything is lower. (On LeetCode: 162, Find Peak Element. Medium.)

Not sorted, and still O(log n)? Stand in the middle and look at your right neighbour. If it goes **up**, there must be a peak on the right: it goes up until it goes down again, at the latest at the end. If it goes **down**, there is one on the left, or you are standing on it:

```python title="find_peak.py"
def find_peak(nums):
    lo, hi = 0, len(nums) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if nums[mid] > nums[mid + 1]:
            hi = mid
        else:
            lo = mid + 1
    return lo

print(find_peak([1, 4, 6, 3]))
```

```text
2
```

`hi` begins at `len(nums) - 1`, because "nowhere" is impossible: there is always a peak. So `mid + 1` always exists, too.

This shows what binary search really needs. Not "sorted", but: **after one look, I may throw away one half, because the answer surely exists in the other.**

### The median of two sorted lists

> Two sorted lists. What is the median (the middle value) of all numbers together? In O(log n). (On LeetCode: 4, Median of Two Sorted Arrays. Hard.)

Imagine a cut through both lists, so that on the left are exactly half of all numbers, and each number on the left is at most as large as each on the right. Then the median lies at the cut.

```text
a:  1  1 | 9            left:  1 1 2 3    (4 of 7 numbers)
b:  2  3 | 4 10         right: 9 4 10     the median is 3
```

If you take `i` numbers from a, you **must** take `half - i` from b. So there is only one unknown, i. If you take too few from a, then the next one of a is smaller than the last one that you took from b. So the question is: "Is `a[i]` at least `b[half - i - 1]`?" F F T T again:

```algo
title Move the cut. Blue: the left half, always 4 numbers
grid 1 1 9 _ / 2 3 4 10
names a b
step i = 1: one number from a, three from b. The next one of a is 1, the last blue one of b is 4. 1 is smaller than 4, but stands on the right. Too few from a. | mark blue 0:0,1:0-1:2; red 0:1
step i = 2: two from each. The next one of a is 9, the last blue one of b is 3. Good: 9 is at least 3. | mark blue 0:0-0:1,1:0-1:1; green 0:2
step The other direction: the next one of b is 4, the last blue one of a is 1. Good as well. The largest blue number is the median. | mark blue 0:0,0:1,1:0; green 1:1 | note 3
```

A right cut needs **both** directions, but we only search for the first one. Why is the second one always right, too? We take the **first** i with True. For i - 1, the answer was False: `a[i - 1] < b[half - i]`. And this says exactly: the last one from a is smaller than the next one of b.

```python title="median_of_two.py"
def median_of_two(a, b):
    if len(a) > len(b):
        a, b = b, a
    half = (len(a) + len(b) + 1) // 2
    lo, hi = 0, len(a)
    while lo < hi:
        i = (lo + hi) // 2
        if a[i] >= b[half - i - 1]:
            hi = i
        else:
            lo = i + 1
    i, j = lo, half - lo
    left = max(a[i - 1:i] + b[j - 1:j])
    if (len(a) + len(b)) % 2:
        return left
    right = min(a[i:i + 1] + b[j:j + 1])
    return (left + right) / 2

print(median_of_two([1, 1, 9], [2, 3, 4, 10]), median_of_two([1, 2], [3, 4]))
```

```text
3 2.5
```

- `half` rounds up, so with an odd number of values, the middle one is on the left.
- We search in the shorter list. So `half - i - 1` is always a valid place in b.
- `a[i - 1:i]` is a list with the last value on the left, or an empty one if i is 0. (`a[-1:0]` is empty.) The same holds for b and j. That saves many `if`.

If you need fifteen minutes for this section, that is normal. Take the two short lists, a pencil, and move the cut.

### Draw with different chances

> Three prizes with the weights 1, 3 and 6. Draw one by chance, so that the prize with weight 6 comes six times as often as the first. (On LeetCode: 528, Random Pick with Weight. Medium.)

Lay the weights side by side on a line from 1 to 10. The prefix sums 1, 4, 10 are the ends of the pieces. Now throw a dart: a random whole number from 1 to 10. In which piece did it land? "The first end that is at least as large as the number":

```python title="draw.py"
import random
from bisect import bisect_left
from collections import Counter
from itertools import accumulate

def draw(weights, rnd):
    ends = list(accumulate(weights))            # [1, 3, 6] -> [1, 4, 10]
    return bisect_left(ends, rnd.randint(1, ends[-1]))

rnd = random.Random(7)              # a generator of its own. With the start number 7, each run gives the same
print(sorted(Counter(draw([1, 3, 6], rnd) for _ in range(10_000)).items()))
```

```text
[(0, 998), (1, 3109), (2, 5893)]
```

Calculate `ends` only once in real life. If the weights change all the time, take a Fenwick tree (lesson 41).

### The k nearest values

> A sorted list and a number x that need not be in it. Return the k values that are nearest to x, sorted. With equal distances, the smaller one wins. (On LeetCode: 658, Find K Closest Elements. Medium.)

The k nearest ones stand side by side, so they are a block. Do not search for x, search for the **beginning of the block**. Compare the block at m with the one that lies one further to the right. They share all values but two: the first one has `nums[m]`, the second one has `nums[m + k]`. Whichever is nearer decides:

```python title="nearest.py"
def nearest(nums, k, x):
    lo, hi = 0, len(nums) - k
    while lo < hi:
        m = (lo + hi) // 2
        if x - nums[m] > nums[m + k] - x:       # the one on the right is nearer: move the block
            lo = m + 1
        else:
            hi = m
    return nums[lo:lo + k]

print(nearest([1, 2, 3, 4, 5], 4, 3), nearest([1, 1, 2, 2, 2, 9], 2, 8))
```

```text
[1, 2, 3, 4] [2, 9]
```

Do not write `abs(...)` here. If both values are equal, and x lies far to the right of them, their distances are equal, too, and the search would stop on the left. Without `abs`, `nums[m + k] - x` becomes negative, and the block rightly moves on. O(log(n - k) + k).

## Worked example

**Problem: The value at a time.** A sensor sends `(time, value)`, always with growing times. Build `add(time, value)` and `at(time)`: the last value that was known at that time. (On LeetCode in similar form: 981, Time Based Key-Value Store. Medium.)

1. **Example:** at 10 comes "warm", at 20 comes "hot". `at(15)` is "warm", `at(20)` is "hot", `at(5)` is nothing.
2. **First idea:** go through all from the end. O(n) for each question.
3. **Signal:** the times come sorted. So O(log n) is possible.
4. **Which question gives F F T T?** "Is this time **later** than the one asked for?" The first True is the first one that is too late. The one before it is the answer.

```python title="timeline.py"
from bisect import bisect_right

class Timeline:
    def __init__(self):
        self.times, self.values = [], []

    def add(self, time, value):
        self.times.append(time)
        self.values.append(value)

    def at(self, time):
        i = bisect_right(self.times, time)
        return self.values[i - 1] if i else None

t = Timeline()
t.add(10, "warm")
t.add(20, "hot")
print(t.at(15), t.at(20), t.at(5))
```

```text
warm hot None
```

5. **Edges:** before the first time, `i` is 0. Without the check, `values[-1]` would come, the **newest** value. That would be a mistake that raises no error. Exactly at a time: `bisect_right` lets it count.
6. **Cost:** `add` O(1), `at` O(log n).

Prometheus, and each database that can show you "the state as of yesterday at noon", works with this question.

## Demo lab

1. Solve `binary_search`, `first_and_last` and `find_rotated` with the judge. In this lesson, it does not only measure the time. In the large tests it also counts how many places of the list you read, and allows 200. So whoever finds one 7 and then walks to the left and right, gets "Too many reads".
2. Write a game: the computer guesses your number between 1 and 1,000. Count its questions. It must never need more than 10.
3. Write a binary search with a mistake on purpose: `lo = mid` instead of `lo = mid + 1`. Search for 3 in `[1, 3]`. What happens? Stop it with `Ctrl` + `C`.

<details>
<summary>Solutions for steps 2 and 3</summary>

```python title="guess_game.py"
def questions(secret, top=1000):
    lo, hi, count = 1, top, 0
    while lo < hi:
        mid = (lo + hi) // 2
        count += 1
        if secret <= mid:
            hi = mid
        else:
            lo = mid + 1
    return count

print(max(questions(s) for s in range(1, 1001)))
```

```text
10
```

In step 3, `lo` is 0 and `hi` is 1, so `mid` is 0. `nums[0]` is too small, so `lo = 0`. Nothing has changed, and the loop runs for ever. **Whenever a binary search hangs, look for a branch that does not make the range smaller.**

</details>

## Exercises

**Recall**

1. What two sentences stay true during the search for the first True?
2. Why `hi = mid`, but `lo = mid + 1`?
3. What do `bisect_left` and `bisect_right` return for `[2, 2, 2]` and the value 2?

**Apply**

4. **Medium: Peak.** `python3 judge.py find_peak`.
5. **Medium: Table.** `python3 judge.py in_table`.
6. In a sorted list, each number occurs twice, only one occurs once: `[1, 1, 2, 3, 3]`. Find it in O(log n). (On LeetCode: 540. Medium.)

**Troubleshoot**

7. `at(5)` returns the newest value, although nothing was known at time 5. Why?
8. A colleague runs a binary search over a list of names in capital and small letters, sorted for people: Ana, ben, Cem. It does not find "Cem". Why?
9. In Java, C or Go, `(lo + hi) / 2` can be wrong for very long arrays. Why, and how do you write it instead? Why not in Python?

**Design**

10. You search a list once. It is unsorted. Is it worth sorting it for a binary search? And if you search it 10,000 times?
11. You have a sorted file of 200 GB, one line per event, beginning with the time. How do you find all lines between 14:00 and 14:05?
12. When is a dictionary better than a sorted list with binary search, and when worse?

<details>
<summary>Solutions</summary>

1. Everything left of `lo` is False. Everything from `hi` on is True.
2. A True place may be the answer, so it stays. A False place cannot be, so it goes.
3. 0 and 3. The difference is the number of twos.
4. See [A peak](#a-peak-in-an-unsorted-list).
5. See [A table](#a-table).
6. Look at the pairs. Before the single number, each pair begins at an even place, after it at an odd one. Question for pair k: "Are the places 2k and 2k + 1 different?" F F T T:

   ```python title="single.py"
   def single(nums):
       lo, hi = 0, len(nums) // 2
       while lo < hi:
           mid = (lo + hi) // 2
           if nums[2 * mid] != nums[2 * mid + 1]:
               hi = mid
           else:
               lo = mid + 1
       return nums[2 * lo]

   print(single([1, 1, 2, 3, 3]))
   ```

   ```text
   2
   ```

7. `bisect_right` gives 0, and `values[0 - 1]` is the last entry. Check `if i`.
8. The computer orders by character numbers: all capital letters come before all small ones. For it, "Ana", "Cem", "ben" is sorted. The list must be sorted by the **same** order with which you compare. Use `key=str.lower` in both.
9. `lo + hi` can become larger than the largest number of the type, and then it turns negative. Write `lo + (hi - lo) / 2`. Whole numbers in Python grow as needed. This was exactly the error in Java's library.
10. Once: no. Sorting is O(n log n), a simple walk O(n). 10,000 times: yes, or a set.
11. Binary search in the file: jump to the byte in the middle (`seek`), read up to the next line end, compare the time of the next line. About 38 jumps. Then read on from there until 14:05. Several tools for logs do this.
12. Dictionary: exact search, O(1). Sorted list: ranges ("from 10 to 20"), the next larger one, the smallest, output in order. A dictionary can do none of these.

</details>

## Break-fix scenario

Time limit: 10 minutes. This function should find the first and last place. For `[1, 3, 3, 3, 7, 9]` and 3, it returns `[1, 3]`, correct. For `[5, 5]` and 5, it returns `[0, 0]`.

```python title="broken.py"
def first_and_last(nums, target):
    def first(ok):
        lo, hi = 0, len(nums) - 1
        while lo < hi:
            mid = (lo + hi) // 2
            if ok(nums[mid]):
                hi = mid
            else:
                lo = mid + 1
        return lo

    begin = first(lambda x: x >= target)
    end = first(lambda x: x > target)
    return [begin, end - 1] if begin < end else [-1, -1]
```

Test it with `python3 judge.py first_and_last broken/16.py`. What does `first` return if **no** value answers True? What should it return?

<details>
<summary>Solution</summary>

`hi` begins at `len(nums) - 1`. So the search can never say "nowhere". It returns the last place, although the answer there is False. It must begin at `len(nums)`.

Our `find_peak` begins at `len(nums) - 1`, and there it is right, because a peak always exists. Ask each time: **is "nowhere" a possible answer?** Then the place behind the end belongs to the range.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? How many looks do you need at most for a sorted list with 1,000,000 values, about? Type the number.
= 20
! 2 multiplied 20 times is a bit more than a million.

? What must be true so that you can throw away one half?
- The list has an even length
+ One look tells you in which half the answer is
- All values are different

? `lo = 4`, `hi = 7`. What is `mid`? Type the number.
= 5
! 11 // 2 = 5, rounded down.

? The question for `mid` was answered with True, and you look for the first True. What do you do?
+ `hi = mid`
- `hi = mid - 1`
- `lo = mid + 1`
! mid itself may be the first True.

? What does `bisect_left([1, 4, 4, 6], 4)` return? Type the number.
= 1

? What does `bisect_right([1, 4, 4, 6], 4)` return? Type the number.
= 3

? A binary search never ends. What is the most likely reason?
- The list is too long
+ In one branch, the range does not get smaller
- The value is not in the list
! For example `lo = mid` when `lo` and `mid` are the same.

? You begin with `hi = len(nums)`. What does the result `len(nums)` mean?
- An error
- The last value is the answer
+ No place answers True

? In which list was the cut found with "at most as large as the last one"?
+ In one that was turned
- In one with a peak
- In a table

? Which is not possible with a binary search?
- Finding the first value of at least 50 in a sorted list
- Finding a peak in an unsorted list
+ Finding the value 7 in an unsorted list
! One look says nothing about the other places.
```

## Common mistakes

- **The input is not sorted**, or sorted by a different order.
- **`lo = mid`:** endless loop, if `lo` and `hi` stand side by side. Then `mid` is `lo`, and nothing moves.
- **`hi = len(nums) - 1` although "nowhere" is possible.**
- **Not checking at the end** whether the value was really found.
- **Mixing two forms.** Either `lo <= hi` with `mid ± 1`, or the one from this page. Never half of each.

## In production

- **`git bisect run ./test.sh`** finds the bad change by itself, if the script returns 0 for good.
- **Indexes, SSTables, and Go's `sort.Search`** are binary searches over something sorted.
- **Finding a limit by trying:** "With how many users does the page become slow?" Double until it fails, then halve between the last good one and the first bad one.
- **For short lists** (up to about 50), a simple walk is as quick, because the processor reads neighbouring values very fast.

## The same idea in other languages

- **[Go](/programming/go/05-slices/):** `sort.Search(n, func(i int) bool {...})` is exactly our "first True". For slices, there is `slices.BinarySearch`.
- **[Rust](/programming/rust/16-collections/):** `partition_point` finds the border. `binary_search` returns `Ok(place)` or `Err(place where it would belong)`.
- **Java:** `Arrays.binarySearch` returns `-(place) - 1` if nothing is found.
- **C++:** `lower_bound` (at least) and `upper_bound` (more than).

## Oral questions

1. *Write a binary search and prove that it is correct.* Strong answer: first True, the two sentences, the range gets smaller each round. ([One form for all](#one-form-for-all-find-the-first-true))
2. *How often does a value occur in a sorted list?* Strong answer: two borders, right minus left, not walking from a hit. ([First and last place](#first-and-last-place))
3. *Search in a turned list.* Strong answer: compare with the last value, find the cut, search one part; duplicates destroy the guarantee. ([A list that was turned](#a-list-that-was-turned))
4. *Does the input have to be sorted?* Strong answer: no, one look must exclude one half; peak as the example. ([A peak](#a-peak-in-an-unsorted-list))
5. *Which bug was in Java's library for years?* Strong answer: `lo + hi` overflows; `lo + (hi - lo) / 2`. ([Exercises](#exercises), number 9)

## Cheat sheet

| Task | Code |
| --- | --- |
| First True | `while lo < hi: mid = (lo + hi) // 2`, True: `hi = mid`, False: `lo = mid + 1` |
| Range | `lo = 0`, `hi = len(nums)` if "nowhere" is possible |
| At least x | `bisect_left(a, x)` |
| More than x | `bisect_right(a, x)` |
| Last one that is at most x | `bisect_right(a, x) - 1`, check for -1 |
| How often | `bisect_right - bisect_left` |
| Turned list | First place with `a[i] <= a[-1]` is the cut |
| Table | `table[i // cols][i % cols]` |
| Peak | `a[mid] > a[mid + 1]`: `hi = mid` |
| Cost | O(log n) time, O(1) space |

## Primary sources

- [Python: `bisect`](https://docs.python.org/3/library/bisect.html)
- [Joshua Bloch: "Nearly All Binary Searches and Mergesorts are Broken"](https://research.google/blog/extra-extra-read-all-about-it-nearly-all-binary-searches-and-mergesorts-are-broken/)
- [Git: `git bisect`](https://git-scm.com/docs/git-bisect)

```next
You halve what is sorted, and you know a form that is never wrong by one.
"Now without a list," says the guest. "The bakery must pack 27 boxes by eight o'clock. How fast must the machine run **at least**?" There is nothing to search in. Or is there? Lena writes on the napkin: speed 1: no. Speed 2: no. Speed 3: no. Speed 4: yes. Speed 5: yes.
/programming/dsa/17-search-the-answer/ | Binary search on the answer
```
