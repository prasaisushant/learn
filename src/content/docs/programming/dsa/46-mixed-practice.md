---
title: Mixed practice
description: Ten problems without a title, from easy to hard. Hints in small portions, complete solutions, and a plan for the time after this course.
sidebar:
  label: Mixed practice
  order: 46
---

*Tested with Python 3.14.6. Time: 5 to 8 hours, spread over several days.*

```story
It is raining. Table 7 is free. Lena sits down there herself, for the first time.
Ten problems lie in front of her. No lesson stands above them, no picture beside them. She takes the red pen, underlines, writes down a word, crosses it out, writes another one.
At some point, a young man from the next table looks over. "What is that?"
Lena thinks for a moment. Then she takes a napkin, and writes: *I think of a number from 1 to 1000.*
```

```guess
? You have solved a problem with a hint. When do you know that you really can do it?
- Immediately
+ When you write it again after a week, from an empty file, without a hint
- When you have read the solution twice
! Recognising a solution feels like being able to do it. Only the empty file tells the truth. That is why the dates for repeating are part of the exercise.
```

## The basics first

### How to work with this page

For each problem: **35 minutes, a watch, an empty file.** Then:

```mermaid
flowchart TB
  A["35 minutes alone, talking aloud"] --> B{"Solved?"}
  B -->|yes| C["judge.py, then read the solution anyway"]
  B -->|no| D["open hint 1, 10 minutes more"]
  D --> E["hint 2, 10 minutes more"]
  E --> F["read the solution, close it, write it yourself"]
  C --> G["note one line: which thought opened it?"]
  F --> G
  G --> H["again after 1 day, 1 week, 1 month"]
```

The hints are arranged so that the first one only turns your head in the right direction, and the second one names the tool.

### The ten problems

| | Name for the judge | Similar on LeetCode | Level |
| --- | --- | --- | --- |
| [1](#1-row-of-numbers) | `number_ranges` | 228 | Easy |
| [2](#2-only-from-the-ends) | `ends_only` | 1423 | Medium |
| [3](#3-whole-minutes) | `full_minutes` | 1010 | Medium |
| [4](#4-repair-the-brackets) | `repair_brackets` | 1249 | Medium |
| [5](#5-no-equal-neighbours) | `no_neighbours` | 767 | Medium |
| [6](#6-coins-in-a-tree) | `share_coins` | 979 | Medium |
| [7](#7-the-frog) | `frog` | 403 | Hard |
| [8](#8-paid-jobs) | `best_jobs` | 1235 | Hard |
| [9](#9-one-bridge) | `one_bridge` | 827 | Hard |
| [10](#10-the-outline-of-a-city) | `skyline` | 218 | Hard |

`python3 judge.py new ends_only` writes an empty file with the first line and the complete text of the problem.

:::tip[First visit?]
Problems 1 to 3 on the first day. One per day afterwards. Hard ones take an hour even for experienced people. That is not a sign that something is wrong with you.
:::

## Why this matters

You have learnt 45 lessons in order, and each time you knew which tool was wanted. From now on, nobody tells you. This gap between "I understand it" and "it occurs to me" cannot be closed by reading. Only problems that do not say what they are close it, and patience.

## Objectives

After this page you can:

- solve mixed problems without knowing the pattern beforehand
- use hints in portions, without spoiling the exercise for yourself
- find your own gaps, and connect them with the right lesson
- go on alone with a plan

## Prerequisites

- [Find the right pattern](/programming/dsa/44-pattern-finder/) and [The coding interview](/programming/dsa/45-the-interview/)

## Mental model

A musician does not practise pieces by reading notes. And they do not play the whole piece from beginning to end each time either. They play, notice the bar where they stumble, practise **this bar**, and play again. Your stumbling bars are in the list "which thought opened it?". Repeat these, and not what you can do already.

## In depth

### 1. Row of numbers

> A sorted list of different numbers. Write directly following ones as `"begin-end"`: `[0, 1, 2, 4, 5, 7]` gives `["0-2", "4-5", "7"]`.

<details>
<summary>Hint 1</summary>

When exactly does a range end? Say it in one sentence.

</details>

<details>
<summary>Hint 2</summary>

One finger at the beginning of the range, one running. It ends if the next number is not exactly larger by one, or if there is no next one.

</details>

<details>
<summary>Solution</summary>

```python title="number_ranges.py"
def number_ranges(nums):
    result = []
    begin = 0
    for i, x in enumerate(nums):
        if i + 1 == len(nums) or nums[i + 1] != x + 1:
            result.append(str(x) if i == begin else f"{nums[begin]}-{x}")
            begin = i + 1
    return result

print(number_ranges([0, 1, 2, 4, 5, 7]))
```

```text
['0-2', '4-5', '7']
```

O(n). The last range is the classic trap: whoever only writes when a **new** range begins, forgets it. The condition `i + 1 == len(nums)` closes it. (Lesson [05](/programming/dsa/05-arrays/).)

</details>

### 2. Only from the ends

> Cards with points lie in a row. You take exactly k of them, each time from the left or the right end. What is the greatest sum? `[1, 2, 3, 4, 5, 6, 1]`, k = 3: 1 + 6 + 5 = 12.

<details>
<summary>Hint 1</summary>

Does it matter in which order you take? What is certain about the cards that are **left** at the end?

</details>

<details>
<summary>Hint 2</summary>

The remaining n - k cards are one piece without gaps. If your sum is to be as large as possible, theirs must be as small as possible.

</details>

<details>
<summary>Solution</summary>

Turned round, it is a window of fixed length (lesson [09](/programming/dsa/09-sliding-window/)):

```python title="ends_only.py"
def ends_only(cards, k):
    rest = len(cards) - k
    window = sum(cards[:rest])
    smallest = window
    for i in range(rest, len(cards)):
        window += cards[i] - cards[i - rest]
        smallest = min(smallest, window)
    return sum(cards) - smallest

print(ends_only([1, 2, 3, 4, 5, 6, 1], 3), ends_only([9, 7, 7, 9, 7, 7, 9], 7))
```

```text
12 55
```

O(n). With `rest = 0`, the window is always empty: `cards[i] - cards[i - 0]` is 0. Greedy ("always the larger end") is wrong: for `[1, 100, 2, 3]` and k = 2 it takes 3 and then 2, whereas 1 + 100 would be possible.

</details>

### 3. Whole minutes

> Songs with lengths in seconds. How many pairs last a whole number of minutes together? `[30, 20, 150, 100, 40]`: 30 + 150, 20 + 100, 20 + 40, so 3.

<details>
<summary>Hint 1</summary>

Is the exact length important, or only a part of it?

</details>

<details>
<summary>Hint 2</summary>

Remainder modulo 60. Which remainder must the partner have? And how have you found partners before?

</details>

<details>
<summary>Solution</summary>

The oldest trick of the course (lesson [06](/programming/dsa/06-hash-tables/)), with remainders (lesson [39](/programming/dsa/39-mathematics/)):

```python title="full_minutes.py"
def full_minutes(songs):
    seen = [0] * 60
    pairs = 0
    for s in songs:
        pairs += seen[-s % 60]
        seen[s % 60] += 1
    return pairs

print(full_minutes([30, 20, 150, 100, 40]), full_minutes([60, 60, 60]))
```

```text
3 3
```

`-s % 60` is the missing remainder: for 20 it is 40, and for 60 it is 0 (and not 60: that is the trap with `60 - s % 60`). O(n), and a table with 60 numbers.

And if the **product** should be divisible, for example by 6? Then only the factors 2 and 3 count. Make four groups: divisible by neither, by 2, by 3, by both (that is `gcd(s, 6)`), and count which groups fit together.

</details>

### 4. Repair the brackets

> Remove as few brackets as possible so that all others fit. `"le(t(s)go"` → `"let(s)go"`.

<details>
<summary>Hint 1</summary>

Which brackets are certainly wrong? There are two kinds, and you notice them at different moments.

</details>

<details>
<summary>Hint 2</summary>

A closing one without a partner: noticed at once. An opening one without a partner: only at the end. Where do they lie until then?

</details>

<details>
<summary>Solution</summary>

The stack holds the **places** of the open ones (lesson [13](/programming/dsa/13-stacks/)):

```python title="repair_brackets.py"
def repair_brackets(text):
    letters = list(text)
    open_places = []
    for i, c in enumerate(text):
        if c == "(":
            open_places.append(i)
        elif c == ")":
            if open_places:
                open_places.pop()
            else:
                letters[i] = ""              # nobody opened it
    for i in open_places:
        letters[i] = ""                      # nobody closed it
    return "".join(letters)

print(repair_brackets("le(t(s)go"), repair_brackets("a)b(c)d"), repr(repair_brackets("))((")))
```

```text
let(s)go ab(c)d ''
```

O(n). Deleting from a list or text in the middle would cost O(n) each time. So only replace with nothing, and join at the end.

</details>

### 5. No equal neighbours

> Rearrange the letters so that no two equal ones stand side by side. `"aab"` → `"aba"`. Impossible: an empty text.

<details>
<summary>Hint 1</summary>

Which letter is the most dangerous one? When is it certainly impossible?

</details>

<details>
<summary>Hint 2</summary>

Always place the one that is still there most often, but not the one that you have just placed. "Always the largest", while the numbers change: which structure is that?

</details>

<details>
<summary>Solution</summary>

Greedy with a heap (lessons [23](/programming/dsa/23-heaps/), [33](/programming/dsa/33-greedy/)). Whoever has just been placed waits for one round outside:

```python title="no_neighbours.py"
import heapq
from collections import Counter

def no_neighbours(text):
    count = Counter(text)
    if max(count.values()) > (len(text) + 1) // 2:
        return ""
    heap = [(-n, c) for c, n in count.items()]
    heapq.heapify(heap)
    result = []
    waiting = None
    while heap:
        n, c = heapq.heappop(heap)
        result.append(c)
        if waiting:
            heapq.heappush(heap, waiting)
        waiting = (n + 1, c) if n + 1 < 0 else None
    return "".join(result)

print(no_neighbours("aab"), no_neighbours("aabbcc"), repr(no_neighbours("aaab")))
```

```text
aba abcabc ''
```

It is impossible exactly if one letter needs more than half of the places (rounded up). Why? k equal letters need at least k - 1 others between them. So with n places, k can be at most (n + 1) / 2. And as long as this holds, always taking the most frequent one keeps it true for the rest: the letter that is nearest to the limit is the one that becomes fewer. (And the waiting letter, which may not be taken? If it is the critical one, it has just used one of its places. It is allowed again directly afterwards.) A second way without a heap: sort by frequency, and fill the places 0, 2, 4, ... first, then 1, 3, 5.

</details>

### 6. Coins in a tree

> A tree with n nodes contains n coins altogether. One move brings one coin over one link. How few moves are needed until each node has exactly one? A root with 0 coins and two children with 3 and 0: 3 moves.

<details>
<summary>Hint 1</summary>

Do not think about where each coin goes. Look at **one link**. How many coins must cross it?

</details>

<details>
<summary>Hint 2</summary>

A subtree with 5 nodes and 2 coins needs 3 from above. What must a child report to its parent?

</details>

<details>
<summary>Solution</summary>

Each subtree reports its surplus (coins minus nodes). Exactly this many coins cross the link to the parent, in one direction or the other (lesson [21](/programming/dsa/21-tree-problems/)):

```algo
title 0 at the root, 3 on the left, 0 on the right
node r 50,0 "0"
node a 25,1 "3"
node b 75,1 "0"
link r a
link r b
step The left child has 3 coins, and needs 1. Surplus: +2. | mark orange a | label a=+2 | row moves: 0
step So 2 coins cross the left link, upwards. | mark blue r | label a=+2 | edge green r-a | row moves: 2
step The right child has 0 and needs 1. Surplus: -1. So 1 coin crosses the right link, downwards. | mark orange b | label a=+2 b=-1 | edge green r-b | row moves: 3
step The root: 0 + 2 - 1 - 1 = 0. Everything fits. | mark green r,a,b | label a=+2 b=-1 r=0 | row moves: 3 | note 2 + 1 = 3 moves
```

```python title="share_coins.py"
def share_coins(root):
    moves = 0

    def surplus(node):
        nonlocal moves
        if node is None:
            return 0
        left, right = surplus(node.left), surplus(node.right)
        moves += abs(left) + abs(right)
        return node.val + left + right - 1

    surplus(root)
    return moves

from structures import make_tree

print(share_coins(make_tree([0, 3, 0])), share_coins(make_tree([3, 0, 0])))
```

```text
3 2
```

O(n). The trick, "count per link and not per coin", is worth remembering: it turns a planning problem into a sum.

</details>

### 7. The frog

> Stones in a river. The first jump has length 1. After a jump of length k, the next one has length k - 1, k or k + 1. Does the frog reach the last stone? You get the places of the stones, sorted, beginning with 0. `[0, 1, 3, 5, 6, 8, 12, 17]`: yes, with the jumps 1, 2, 2, 3, 4, 5. `[0, 1, 2, 3, 4, 8, 9, 11]`: no, the gap from 4 to 8 is too wide.

<details>
<summary>Hint 1</summary>

The place alone does not say how it can go on. What else must you know?

</details>

<details>
<summary>Hint 2</summary>

State: (stone, length of the last jump). How many of these can there be? Remember them.

</details>

<details>
<summary>Solution</summary>

For each stone, a set of the jump lengths with which one can arrive there (lesson [34](/programming/dsa/34-dynamic-programming/)):

```python title="frog.py"
def frog(stones):
    arrive = {s: set() for s in stones}
    arrive[0].add(0)
    for s in stones:
        for k in arrive[s]:
            for jump in (k - 1, k, k + 1):
                if jump > 0 and s + jump in arrive:
                    arrive[s + jump].add(jump)
    return bool(arrive[stones[-1]])

print(frog([0, 1, 3, 5, 6, 8, 12, 17]), frog([0, 1, 2, 3, 4, 8, 9, 11]))
```

```text
True False
```

O(n²): on stone number i, a jump can be at most i long, since it only grows by one each time. From 0 with "length 0" only the jump 1 is possible, so the beginning needs no special case. And `arrive[s]` is not changed while it is being read, because all jumps go forward.

</details>

### 8. Paid jobs

> Each job has a beginning, an end and a pay. Only one at a time. What is the greatest pay? If one job ends at 3, the next one may begin at 3. You get three lists: `begins = [1, 2, 3, 3]`, `ends = [3, 4, 5, 6]`, `pays = [50, 10, 40, 70]`. The best is the first and the last one: 120.

<details>
<summary>Hint 1</summary>

"As many as possible" was greedy by the end. Why does this fail if the jobs pay different amounts?

</details>

<details>
<summary>Hint 2</summary>

Sort by the end. For each job: take it or leave it. If you take it, what is the last moment at which you must have been free?

</details>

<details>
<summary>Solution</summary>

"Take it or leave it" (lesson [36](/programming/dsa/36-knapsack/)), and the partner is found with binary search (lesson [16](/programming/dsa/16-binary-search/)):

```python title="best_jobs.py"
from bisect import bisect_right

def best_jobs(begins, ends, pays):
    jobs = sorted(zip(ends, begins, pays))
    finished = [end for end, _, _ in jobs]
    best = [0]                                       # best[i]: with the first i jobs
    for i, (end, begin, pay) in enumerate(jobs):
        before = bisect_right(finished, begin, 0, i)   # so many end at or before my beginning
        best.append(max(best[i], best[before] + pay))
    return best[-1]

print(best_jobs([1, 2, 3, 3], [3, 4, 5, 6], [50, 10, 40, 70]))
```

```text
120
```

O(n log n). `bisect_right(list, x, 0, i)` searches only among the first i. Three lessons in ten lines: sorting, binary search, DP. That is what "hard" often means: not one difficult idea, but three familiar ones at the same time.

</details>

### 9. One bridge

> Grid of water and land. You may turn one water cell into land. How large can the largest island become? 1 is land, 0 is water, and cells belong together if they touch at a side. `[[1, 0], [0, 1]]`: 3. If there is only land, nothing needs to be turned.

<details>
<summary>Hint 1</summary>

Trying each water cell with a new flood each time costs n⁴. What is calculated again and again?

</details>

<details>
<summary>Hint 2</summary>

Give each island a number, and write down its size once. What do you then need to look at for one water cell? And what must not be counted twice?

</details>

<details>
<summary>Solution</summary>

(Lesson [27](/programming/dsa/27-grid-graphs/).)

```python title="one_bridge.py"
def one_bridge(grid):
    n = len(grid)
    island = [[0] * n for _ in range(n)]
    size = {0: 0}

    def around(r, c):
        for y, x in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= y < n and 0 <= x < n:
                yield y, x

    for r in range(n):
        for c in range(n):
            if grid[r][c] and not island[r][c]:
                number = len(size)
                island[r][c] = number
                stack, count = [(r, c)], 0
                while stack:
                    cell = stack.pop()
                    count += 1
                    for y, x in around(*cell):
                        if grid[y][x] and not island[y][x]:
                            island[y][x] = number
                            stack.append((y, x))
                size[number] = count

    best = max(size.values())
    for r in range(n):
        for c in range(n):
            if not grid[r][c]:
                near = {island[y][x] for y, x in around(r, c)}      # a set: each only once
                best = max(best, 1 + sum(size[i] for i in near))
    return best

print(one_bridge([[1, 0], [0, 1]]), one_bridge([[1, 1], [1, 0]]))
```

```text
3 4
```

O(n²) cells, each looked at a few times. The set prevents an island that touches the water cell from two sides from being counted twice. Water has the number 0 and the size 0, so it needs no question.

</details>

### 10. The outline of a city

> Houses as `[left, right, height]`. Return the outline: a point `[x, height]` for each change of the height. The three houses `[2, 9, 10]`, `[3, 7, 15]` and `[5, 12, 12]` give `[[2, 10], [3, 15], [7, 12], [12, 0]]`: from 2 on it is 10 high, from 3 on 15, from 7 on 12, and from 12 on there is only the ground.

```algo
title The three houses. The column x2 means: from 2 up to the next column
grid 10 10 10 10 _ _ / _ 15 15 _ _ _ / _ _ 12 12 12 _
cols x2 x3 x5 x7 x9 x12
names 2-9 3-7 5-12
step One row for each house, with its height. | mark blue 0:0-0:3; green 1:1,1:2; orange 2:2-2:4
step What does one see from far away? In each column only the greatest height: 10, 15, 15, 12, 12, 0. | mark green 0:0,1:1,1:2,2:3,2:4 | note a new point only where it changes
```

<details>
<summary>Hint 1</summary>

At which places can the height change at all? Walk only along these.

</details>

<details>
<summary>Hint 2</summary>

You always need the greatest height of all houses standing at the moment. They come and go. How do you remove one from the middle of a heap? (You do not. When do you notice it?)

</details>

<details>
<summary>Solution</summary>

A walk over the events (lesson [19](/programming/dsa/19-sorting-to-solve/)) and a heap from which finished houses are removed only when they lie on top (lesson [23](/programming/dsa/23-heaps/)):

```algo
title Which height is the greatest one right now?
grid _ 15 15 _ _ _ / _ 15 15 12 12 _ / 10 15 15 12 12 _
cols x2 x3 x5 x7 x9 x12
names up_to_15 up_to_12 up_to_10
step At 2, a house with height 10 begins. | mark green 2:0 | row active: 10 | row outline: 2:10
step At 3, one with 15 begins. The greatest height changes. | mark green 0:1-2:1 | row active: 15 10 | row outline: 2:10 3:15
step At 5, one with 12 begins. The greatest one is still 15: no point. | mark blue 0:2-2:2 | row active: 15 12 10 | row outline: 2:10 3:15
step At 7, the 15 ends. Now 12 is the greatest. | mark orange 1:3,2:3 | row active: 12 10 | row outline: 2:10 3:15 7:12
step At 9, the 10 ends. Nobody sees that. | mark orange 1:4,2:4 | row active: 12 | row outline: 2:10 3:15 7:12
step At 12, the last one ends: the ground. | row active: | row outline: 2:10 3:15 7:12 12:0
```

```python title="skyline.py"
import heapq

def skyline(houses):
    houses = sorted(houses)
    places = sorted({x for left, right, _ in houses for x in (left, right)})
    heap = []                                       # (-height, right)
    result = []
    i = 0
    for x in places:
        while i < len(houses) and houses[i][0] == x:
            heapq.heappush(heap, (-houses[i][2], houses[i][1]))
            i += 1
        while heap and heap[0][1] <= x:             # it has ended already
            heapq.heappop(heap)
        height = -heap[0][0] if heap else 0
        if not result or result[-1][1] != height:
            result.append([x, height])
    return result

print(skyline([[2, 9, 10], [3, 7, 15], [5, 12, 12], [15, 20, 10], [19, 24, 8]]))
```

```text
[[2, 10], [3, 15], [7, 12], [12, 0], [15, 10], [20, 8], [24, 0]]
```

O(n log n). The lazy removal is the key: an ended house further down in the heap disturbs nobody, because only the top is asked. All special cases (same beginning, same height, touching houses) disappear, since at each place first everything is entered and removed, and only then one looks.

</details>

## Worked example

**How one of these looks in real life.** Problem 8, with the thoughts as they come, dead ends included:

1. "Jobs with beginning and end, so intervals. As many as possible: sort by the end. I have done that before." **Suspicion: greedy.**
2. "But here they pay. Counterexample? One long job for 100, and three short ones for 1 each within it. Greedy takes the short ones. **Dead.**"
3. "So there are decisions with consequences. Take it or leave it. **DP.** State: the first i jobs. But in which order? If I sort by the end, then all that could come before it are already finished."
4. "If I take job i, I may only take those that end before its beginning. In the sorted list, these are the **first** few. So one single number, and I find it with binary search."
5. "What does `best[before]` mean, `before` jobs or the job with the number `before`? The first `before` ones. So `best[0] = 0`."
6. "Example by hand: 50, 50, 90, 120. Right. Same end, same beginning? `bisect_right`, because ending at 3 and beginning at 3 is allowed."

It took four minutes to the wrong idea, and half a minute to refute it. **This half minute is what you have been practising for 45 lessons.**

## Demo lab

Choose one of these three ways, for the next four weeks:

- **You have an interview soon:** every day one mixed problem with a watch, and one repetition. Two complete interviews with another person each week. The lists "Blind 75" and "NeetCode 150" are good selections, and you know their patterns now.
- **You want to get better in general:** three problems a week, but each until you can explain it to somebody who does not program.
- **You want to use it at work:** search your own code base for `for` inside `for`, for `in list` inside a loop, and for a sort inside a loop. Measure. Improve one place.

## Exercises

**Recall**

1. What should you do directly after a solved problem?
2. When do you open a hint?
3. Which three ideas are in "Paid jobs"?

**Apply**

4. **Medium:** `ends_only`, but with the additional condition that you must take **at least one** card from each side. Change the solution.
5. **Hard:** `frog`: return the smallest number of jumps instead of True or False.
6. **Medium:** Solve `no_neighbours` without a heap (places 0, 2, 4, ... first).

**Troubleshoot**

7. `full_minutes` with `seen[60 - s % 60]` stops with an `IndexError`. For which songs?
8. `one_bridge` returns too much for `[[1, 1, 1], [1, 0, 1], [1, 1, 1]]`: 33 instead of 9. What was forgotten?
9. In `skyline`, a colleague removes ended houses with `heap.remove(...)`. The results are sometimes wrong. Why?

**Design**

10. The outline of the city is to be updated each time a house is built. How do you keep it up to date?
11. Combine "Paid jobs" with two workers instead of one. What does the state look like?
12. Invent a problem of your own that uses two patterns of this course. Write the text, two examples, a slow solution, and a quick one.

<details>
<summary>Solutions</summary>

1. Write down the thought that opened it, and the dates for repeating it.
2. After 35 minutes of honest work, and then only the first one.
3. Sorting by the end, binary search for the predecessor, and take it or leave it (DP).
4. The remaining window must not begin at the first card and not end at the last. So let it slide only over places 1 to n - 2:

   ```python title="both_ends.py"
   def both_ends(cards, k):
       rest = len(cards) - k
       window = sum(cards[1:1 + rest])
       smallest = window
       for i in range(1 + rest, len(cards) - 1):
           window += cards[i] - cards[i - rest]
           smallest = min(smallest, window)
       return sum(cards) - smallest

   print(both_ends([1, 2, 3, 4, 5, 6, 1], 3), both_ends([9, 9, 1, 1], 2))
   ```

   ```text
   8 10
   ```

5. In place of the set, each stone gets a dictionary "length of the last jump → fewest jumps to get here":

   ```python title="frog_jumps.py"
   def frog_jumps(stones):
       arrive = {s: {} for s in stones}
       arrive[0][0] = 0
       for s in stones:
           for k, count in arrive[s].items():
               for jump in (k - 1, k, k + 1):
                   if jump > 0 and s + jump in arrive:
                       there = arrive[s + jump]
                       there[jump] = min(there.get(jump, count + 1), count + 1)
       return min(arrive[stones[-1]].values(), default=-1)

   print(frog_jumps([0, 1, 3, 5, 6, 8, 12, 17]), frog_jumps([0, 1, 2, 3, 4, 8, 9, 11]))
   ```

   ```text
   6 -1
   ```

   `min(..., default=-1)` returns -1 if there is nothing to compare, so if the frog never arrives. A BFS over the states (stone, last jump) also works: the first time it reaches the last stone is the answer.
6. Sort by frequency, the most frequent one first, and lay them out:

   ```python title="without_heap.py"
   from collections import Counter

   def without_heap(text):
       order = [c for c, n in Counter(text).most_common() for _ in range(n)]
       if Counter(text)[order[0]] > (len(text) + 1) // 2:
           return ""
       result = [""] * len(text)
       place = 0
       for c in order:
           result[place] = c
           place += 2
           if place >= len(text):           # the places 0, 2, 4, ... are full
               place = 1                    # go on with 1, 3, 5, ...
       return "".join(result)

   print(without_heap("aabbcc"), without_heap("aab"))
   ```

   ```text
   abacbc aba
   ```

7. Those with whole minutes: `60 - 0` is 60, and the list only goes up to 59. `-s % 60` or `(60 - s % 60) % 60`.
8. The water cell touches the same island from four sides, 4 · 8 + 1 = 33. The set of island numbers is missing.
9. `list.remove` destroys the order of the heap (and costs O(n)). Remove lazily, or call `heapify` afterwards.
10. A sorted list of the points. A new house changes only the points between its left and right side. Or a segment tree over the places with "maximum of the range" (lesson 41).
11. The first i jobs, and until when the **other** one is busy. In full: sort the jobs by their beginning. State: (number of the next job, end of the first worker, end of the second one). For each job there are three ways: leave it, or give it to one of the two, if they are free. The order of the two does not matter, so sort the two ends, and remember the states with `@cache`. For k workers, there are too many ends. For this, one takes a network in which each way also has a price ("flow with costs"). It is a relative of the flow in lesson 31, but this course does not cover it. The program from lesson 31 only maximises **how much flows** (here: how many workers go through), and knows nothing about pay.
12. If you find no quick solution: you have invented a real problem. Those are allowed too.

</details>

## Break-fix scenario

Time limit: 15 minutes. A solution for "Paid jobs" that somebody posted in a forum, with 200 likes. All examples from the text are right.

```python title="broken.py"
from bisect import bisect_right

def best_jobs(begins, ends, pays):
    jobs = sorted(zip(ends, begins, pays))
    finished = [end for end, _, _ in jobs]
    best = [0]
    for i, (end, begin, pay) in enumerate(jobs):
        before = bisect_right(finished, begin, 0, i)
        best.append(best[before] + pay)
    return max(best)
```

Test it with `python3 judge.py best_jobs broken/46.py`. What does `best[i]` mean here, and what is it used as?

<details>
<summary>Solution</summary>

It is calculated as "the best, if job i is the **last one taken**". It is used as "the best with the **first i** jobs". Two different sentences for the same box. If the direct predecessor in the list pays little, but one further in front pays much, the good one is not found.

`best.append(max(best[i], best[before] + pay))`: also carry over "leave it".

This is lesson 34 in one sentence: **write down what the state means, and then check each line against this sentence.** Likes are no proof.

</details>

## Quiz

Ten signals. Which tool comes to your mind first? Aim for at least 9 of 10.

```quiz
? You take from both ends, and one piece without gaps is left.
+ Window over the remaining piece
- Greedy from both ends
- Trie

? Pairs whose sum is divisible by 60.
- Two loops
+ Count the remainders
- Heap

? "Remove as few brackets as possible."
+ Stack with places
- Queue
- Binary search

? "Always the most frequent one, but not the same twice in a row."
- Stack
+ Heap
- Prefix sums

? How many coins must cross this link in the tree?
+ The surplus of the subtree
- The depth of the node
- The number of leaves

? What does the frog need to know besides its place?
- The number of stones
+ The length of the last jump
- The width of the river

? Jobs with pay: why not greedy by the end?
+ A long job may pay more than several short ones
- Sorting is too slow
- The ends are not known

? "The greatest height at the moment, houses come and go."
- Sorted list, always newly sorted
+ Heap with lazy removal
- Union-find

? Someone solves "the largest sum without neighbours" greedily: always take the largest number that is still allowed. For `[8, 9, 8]`, what is their result? Type the number.
= 9
! The best is 8 + 8 = 16. Greedy fails, "take it or leave it" is right.

? When do you repeat a problem that you have solved with a hint?
- Never
- Only before the interview
+ After a day, a week, a month
```

## Common mistakes

- **Opening the solution after ten minutes.**
- **Only collecting new problems**, never repeating.
- **Only practising what you like.** Go to the list of your stumbling bars.
- **Skipping the easy ones.** Speed and few mistakes come from there.
- **Comparing yourself with others.** Numbers of solved problems say nothing about understanding.

## In production

Hardly any of these ten will ever stand in a ticket like this. But "removed only when it lies on top" is how Python's `asyncio` gets rid of cancelled timers. "Count per link and not per coin" is how one estimates traffic between data centres. "One sentence for what the box means" is what separates a table that everybody understands from one that nobody dares to touch.

## The same idea in other languages

Solve three of these problems again in your second language. Not because of the algorithm, but because you learn its lists, dictionaries and sorting quicker than from any book. Good starting points are [Go](/programming/go/05-slices/) and [Rust](/programming/rust/16-collections/).

## Oral questions

1. *Explain "Paid jobs" to me.* Strong answer: why not greedy, state in one sentence, sort by end, binary search, cost. ([Paid jobs](#8-paid-jobs))
2. *How do you delete from a heap?* Strong answer: lazily, when it is on top; why this is right; memory. ([The outline](#10-the-outline-of-a-city))
3. *Give an example of turning a question round.* Strong answer: cards from the ends, smallest remaining window. ([Only from the ends](#2-only-from-the-ends))
4. *Which problem did you find hardest, and why?* Strong answer: a real one, the thought that was missing, and how you repeated it. ([How to work with this page](#how-to-work-with-this-page))
5. *What does "hard" mean?* Strong answer: usually several known ideas at the same time. ([Paid jobs](#8-paid-jobs))

## Cheat sheet

| Problem | Thought that opens it |
| --- | --- |
| Ranges | It ends if the next one does not follow |
| From the ends | The rest is a window |
| Whole minutes | Only the remainder counts |
| Brackets | Two kinds of mistakes, places on the stack |
| No neighbours | The most frequent one first, wait one round |
| Coins in a tree | Count per link |
| Frog | State = place + last jump |
| Paid jobs | Sorted by end, predecessor by binary search |
| One bridge | Number the islands once, set of neighbours |
| Outline | Events, heap, remove lazily |

## Primary sources

- [LeetCode](https://leetcode.com/problemset/), for more problems
- [NeetCode: roadmap by pattern](https://neetcode.io/roadmap)
- [cp-algorithms](https://cp-algorithms.com/), for everything that goes deeper

```next
You have solved problems that did not say what they were. This is what it was all about.
The young man comes back the next morning, with a napkin. "Ten," he says. "Ten guesses are always enough." Lena puts an espresso in front of him. "It is on the house. And now tell me how you **know**."
/programming/dsa/95-interview-questions/ | Interview questions
```
