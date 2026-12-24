---
title: Heaps and priority queues
description: The smallest value at once, without sorting the rest. Top k, merging many lists, a median that moves, and planning by urgency.
sidebar:
  label: Heaps
  order: 23
---

*Tested with Python 3.14.6. Time: about 115 minutes with the lab.*

```story
Forty orders, and Mira only ever asks: "What next?" Lena puts the slips on the floor like a pyramid. On top lies the most urgent one. Below it two, below them four. There is only one rule: **nobody lies above someone more urgent.**
"But this is not sorted," says Mira. "The third row is a mess."
"It is," says Lena, "and that is why I am finished already."
```

```guess
? In this pyramid, the most urgent one is on top. Where can the **second** most urgent one be?
- Anywhere
+ Only directly below the top, left or right
- Only in the last row
! Above it, there may be only more urgent ones, and there is just one of those. The rest may be a mess. A heap knows exactly as much as it needs to know, and that is why it is quick.
```

## The basics first

### The rule

A **heap** is a binary tree with two properties:

- **Order:** each parent is at most as large as its children. So the smallest one is at the top. (This is a min-heap. With the largest one on top, it is a max-heap.)
- **Shape:** the levels are full, and the last one is filled from the left. So there are no gaps, and the height is always log n.

Nothing is said about left and right. It is **not** a search tree.

### Push and pop

```algo
title Push 1, then pop
tree 2 5 3 9 6 7
step A heap. Each parent is at most as large as its children. | mark blue 2
step Push 1: put it in the next free place, at the end. The rule is broken: 3 is above 1. | tree 2 5 3 9 6 7 1 | mark red 1; orange 3
step Swap with the parent, and look again. 2 is above 1. | tree 2 5 1 9 6 7 3 | mark red 1; orange 2
step Swap. Now it is at the top. At most log n swaps. | tree 1 5 2 9 6 7 3 | mark green 1
step Pop: take the 1. There is a hole at the top. Put the LAST one there, the 3. | tree 3 5 2 9 6 7 | mark red 3
step It sinks: swap with the smaller child, the 2. Then its child 7 is larger: finished. | tree 2 5 3 9 6 7 | mark green 2,3
```

- **Push:** put it at the end, let it **rise**. O(log n).
- **Pop:** take the top, put the last one there, let it **sink**. O(log n).
- **Look at the smallest:** it is at the top. O(1).

### In Python: heapq

```python title="with_heapq.py"
import heapq

heap = []
for urgency, order in [(3, "tea"), (1, "water, someone is choking"), (2, "coffee")]:
    heapq.heappush(heap, (urgency, order))

print(heap[0])
print(heapq.heappop(heap))
print(heapq.heappop(heap))

numbers = [9, 4, 7, 1, 8]
heapq.heapify(numbers)
print(numbers[0], heapq.nlargest(2, numbers))
```

```text
(1, 'water, someone is choking')
(1, 'water, someone is choking')
(2, 'coffee')
1 [9, 8]
```

- A heap in Python is a **normal list**, and the functions of `heapq` keep its rule. Never use `append` on it, and never change an entry directly. (`sort` does no harm: a sorted list is a heap, too.)
- `heapify` turns a list into a heap in O(n).
- `heap[0]` is the smallest one. The others are **not** sorted.
- Pairs are compared from left to right, as in lesson 19: first by urgency.

**The largest one on top?** Push negative numbers: `heappush(heap, -x)` and `-heappop(heap)`. This works in every version. Since Python 3.14, there are also `heappush_max`, `heappop_max` and `heapify_max`.

A line in which the most urgent one goes first is called a **priority queue**. The heap is how you build it.

:::tip[First visit?]
Learn the rule, `heapq`, and "top k with a small heap". Those three are enough for most problems. Then read [merging many lists](#merge-many-sorted-lists), and go straight to the worked example. Building a heap yourself, the median, and the heap that corrects mistakes are for the second visit, and so are the Hard problems under this heading.
:::

## Why this matters

A monitoring system showed "the 10 slowest requests of the last hour". It collected 40 million times, sorted them all, and took the first 10. This took 50 seconds and 3 GB of memory, each minute.

With a heap that holds only 10 values, it is one walk: "Is this one slower than the least slow in my top 10?" Usually the answer is no, and nothing happens. One second, and memory for 10 values. **If you need only the top, do not sort the rest.**

## Objectives

After this page you can:

- explain the rule, and what push and pop cost
- build a heap yourself, in a list
- find the k largest, the k closest, the k most frequent
- merge many sorted lists
- know the median at every moment
- plan tasks by urgency

## Prerequisites

- [Binary trees](/programming/dsa/20-binary-trees/): height
- [Sorting as a tool](/programming/dsa/19-sorting-to-solve/): comparing pairs

## Mental model

```mermaid
flowchart LR
  S["Sorted: everybody knows their place. Expensive"] --- H["Heap: only the first place is certain. Cheap"] --- U["Unsorted: nobody knows anything. Free"]
```

A heap is **half sorted**, and exactly the half that you need.

**How you recognise it:** "the k largest/smallest/closest/most frequent", "always the next best one", "merge k sorted ...", "the median of a stream". And whenever you take the minimum in a loop, while new values arrive.

## In depth

### Build one yourself

A heap has no gaps, so it needs no nodes and no links. Write the levels one after the other into a list, and calculate where the relatives are:

```text
place:   0  1  2  3  4  5
value:   2  5  3  9  6  7

children of place i:  2*i + 1  and  2*i + 2
parent of place i:    (i - 1) // 2
```

```python title="MinHeap.py"
class MinHeap:
    def __init__(self):
        self.a = []

    def smallest(self):
        return self.a[0]

    def push(self, x):
        a = self.a
        a.append(x)
        i = len(a) - 1
        while i > 0 and a[(i - 1) // 2] > a[i]:          # rise
            parent = (i - 1) // 2
            a[parent], a[i] = a[i], a[parent]
            i = parent

    def pop(self):
        a = self.a
        top, last = a[0], a.pop()
        if a:
            a[0] = last
            i = 0
            while True:                                   # sink
                child = 2 * i + 1
                if child + 1 < len(a) and a[child + 1] < a[child]:
                    child += 1                            # the smaller child
                if child >= len(a) or a[i] <= a[child]:
                    break
                a[i], a[child] = a[child], a[i]
                i = child
        return top
```

Why must it swap with the **smaller** child? Because the one that rises becomes the parent of the other. With the larger one, the rule would be broken at once.

**Why the last one to the top?** Because the shape must stay without gaps. If the smaller child moved up into the hole, and its smaller child after it, there would be a gap somewhere at the bottom in the end.

**Why is `heapify` only O(n), and not O(n log n)?** It lets the nodes sink, beginning at the bottom. Half of all nodes are leaves: they don't sink at all. A quarter sinks at most one level, an eighth at most two. Added up, this is less than 2n steps.

### Heapsort

Build a heap with the **largest** on top. Exchange the top with the last place: now the largest one is where it belongs, at the end. The heap is one place shorter, and the new top must sink. Repeat:

```algo
title The heap shrinks, the sorted part grows
array 9 5 6 1 3
step A heap with the largest on top. | mark blue 0-4
step Exchange the first and the last place. The 9 is finished. | set 0=3 4=9 | mark orange 0; blue 1-3; green 4
step The 3 sinks: the larger child is the 6. | set 0=6 2=3 | mark blue 0-3; green 4
step Exchange the 6 with the last place of the heap, the 1. | set 0=1 3=6 | mark orange 0; blue 1,2; green 3,4
step The 1 sinks, below the 5. Then on in the same way. | set 0=5 1=1 | mark blue 0-2; green 3,4
step At the end, everything is sorted, in the same list. | array 1 3 5 6 9 | mark green 0-4
```

```python title="heap_sort.py"
def heap_sort(a):
    def sink(i, end):                       # the heap ends before `end`
        while 2 * i + 1 < end:
            child = 2 * i + 1
            if child + 1 < end and a[child + 1] > a[child]:
                child += 1                  # the larger one of the two children
            if a[i] >= a[child]:
                return
            a[i], a[child] = a[child], a[i]
            i = child

    for i in range(len(a) // 2 - 1, -1, -1):    # from the last place that has a child
        sink(i, len(a))                     # heapify, from the bottom
    for end in range(len(a) - 1, 0, -1):
        a[0], a[end] = a[end], a[0]
        sink(0, end)

numbers = [5, 9, 1, 3, 6]
heap_sort(numbers)
print(numbers)
```

```text
[1, 3, 5, 6, 9]
```

O(n log n), always, and without extra memory. In practice it is slower than quicksort, because it jumps far through the memory.

### Top k: the small heap

> Find the k points closest to (0, 0). (On LeetCode: 973, K Closest Points to Origin. Medium. With the same form: 215, 347, 692, 703.)

You keep a heap with only **k** entries. When a new one comes, the worst of the k must leave. So the **worst** one has to be on top:

- the k **smallest**: max-heap (the largest of them on top)
- the k **largest**: min-heap (the smallest of them on top)

That sounds the wrong way round, until you think of a club with k places: at the door, you must quickly find the one who is thrown out.

```algo
title The 2 smallest of 10, 8, 18, 5, 9. The largest one stands at the door
array 10 8 18 5 9
row club:
step The club has 2 places. The first two may simply go in. | mark blue 0,1 | row club: 10 8
step 18 comes. The worst one inside is the 10. 18 is worse than that: refused at the door. | mark red 2; blue 0,1
step 5 comes. It is better than the 10. So the 10 leaves, and the 5 goes in. | mark gray 0,2; blue 1; green 3 | row club: 8 5
step 9 comes. The worst one inside is now the 8. 9 is worse: refused. | mark gray 0,2; blue 1,3; red 4 | note 8 and 5
```

`heapq` always has the **smallest** on top, and we need the largest. So store the distances as negative numbers: -10 is smaller than -8, and stands on top. Then "8 is nearer than 10" becomes `-8 > -10`. This is the `item > heap[0]` in the program: the new one is better than the worst one inside.

```python title="closest_points.py"
import heapq

def closest_points(points, k):
    heap = []                                  # (-distance, x, y): the farthest on top
    for x, y in points:
        item = (-(x * x + y * y), x, y)
        if len(heap) < k:
            heapq.heappush(heap, item)
        elif item > heap[0]:
            heapq.heapreplace(heap, item)
    return [[x, y] for _, x, y in heap]

print(closest_points([[1, 3], [-2, 2]], 1))
print(sorted(closest_points([[3, 3], [5, -1], [-2, 4]], 2)))
```

```text
[[-2, 2]]
[[-2, 4], [3, 3]]
```

- The root is not necessary: if a distance is smaller, its square is smaller, too.
- `heapreplace` takes the top off and puts the new one in, in one step. It takes off **first**. So the `if` before it is necessary: a new one that is worse than all would come in otherwise.
- `heappushpop` does it the other way round: first in, then the worst one out. If the new one is the worst, it leaves again at once. So for "keep the k largest", `heappushpop(heap, x)` is right without any `if`.

**The k most frequent** (347): count first, then the same club with pairs `(count, value)`. Here the k **largest** are wanted, so no minus is needed:

```python title="most_frequent.py"
import heapq
from collections import Counter

def most_frequent(values, k):
    heap = []
    for value, count in Counter(values).items():
        heapq.heappush(heap, (count, value))
        if len(heap) > k:
            heapq.heappop(heap)              # the rarest one leaves
    return [value for count, value in heap]

print(sorted(most_frequent([1, 1, 1, 2, 2, 3], 2)))
```

```text
[1, 2]
```

For **words** (692) there is a trap: with equal counts, the word that comes **first** in the alphabet wins. The count should be large, the word small, and you cannot put a minus before a word. The simple way out is sorting: `sorted(count, key=lambda w: (-count[w], w))[:k]`.

| Way | Time | Space | When |
| --- | --- | --- | --- |
| Sort | O(n log n) | O(n) | Small n, simple |
| Heap with k entries | O(n log k) | **O(k)** | Values come one by one, or do not fit into memory |
| Quickselect (lesson 18) | O(n) on average | O(n) | Everything is in memory, once |

**Without a heap, in O(n):** how often can a value occur in a list with n entries? At most n times. So the counts lie between 1 and n, and that calls for boxes, as in counting sort (lesson 18). Put each value into the box with the number of its count, and walk through the boxes from the largest number down, until you have k values. Compare: sorting all d different values O(d log d), a small heap O(d log k), boxes O(n).

**Nearly sorted lists.** If each value stands at most k places away from its right place, a small heap is enough as well. The smallest value of all can only be among the first k + 1. So keep k + 1 values in the heap, give out the smallest, take in the next one: O(n log k).

### Merge many sorted lists

> k sorted lists become one. (On LeetCode: 23, Merge k Sorted Lists. Hard.)

With two lists, you compare the two on top (lesson 18). With k lists, you need the smallest of k heads, again and again. That is a heap with one entry per list:

```algo
title Merge three lists
grid 1 4 5 / 1 3 4 / 2 6 _
names A B C
row heap:
row result:
step The first of each list goes into the heap. | mark blue 0:0,1:0,2:0 | row heap: 1A 1B 2C
step Take 1 from A. Its follower 4 comes into the heap. | mark green 0:0; blue 0:1,1:0,2:0 | row heap: 1B 2C 4A | row result: 1
step Take 1 from B. Its follower 3 comes in. | mark green 0:0,1:0; blue 0:1,1:1,2:0 | row heap: 2C 3B 4A | row result: 1 1
step Take 2 from C. Its follower 6 comes in. | mark green 0:0,1:0,2:0; blue 0:1,1:1,2:1 | row heap: 3B 4A 6C | row result: 1 1 2
step And so on. The heap never holds more than three entries. | mark green 0:0-0:2,1:0-1:2,2:0-2:1 | row heap: | row result: 1 1 2 3 4 4 5 6
```

```python title="merge_sorted.py"
import heapq

def merge_sorted(lists):
    heap = [(values[0], which, 0) for which, values in enumerate(lists) if values]
    heapq.heapify(heap)
    result = []
    while heap:
        value, which, i = heap[0]
        result.append(value)
        if i + 1 < len(lists[which]):
            heapq.heapreplace(heap, (lists[which][i + 1], which, i + 1))
        else:
            heapq.heappop(heap)
    return result

print(merge_sorted([[1, 4, 5], [1, 3, 4], [2, 6]]))
```

```text
[1, 1, 2, 3, 4, 4, 5, 6]
```

n values, each goes in and out once, the heap has at most k entries: **O(n log k)**.

The number `which` in the middle has a second job. If two values are equal, Python compares the next part. Numbers can be compared. **List nodes or dictionaries can not**, and the program would crash with a `TypeError`. A running number between them prevents this. On LeetCode, this is the most frequent mistake in this problem.

This is how a 500 GB file is sorted: sorted pieces on the disk, and one heap that merges them. `heapq.merge` does it lazily.

**The k smallest values of a heap that already exists,** without destroying it: only the root can be the smallest. After that, only its two children come into question. So take a second small heap of candidates. It begins with the root. Whenever you take one out, put in its two children. O(k log k), however large the first heap is.

### A median that moves

> Numbers come one by one. After each one, you want to know the median. (On LeetCode: 295, Find Median from Data Stream. Hard.)

The median is the border between the smaller and the larger half. You only need the numbers **at the border**:

- `low`: the smaller half, a max-heap. On top: its largest one.
- `high`: the larger half, a min-heap. On top: its smallest one.

```algo
title Two heaps, face to face
grid _ _ _ _ _ _
cols low low low high high high
step 5 comes: into low. Median 5. | set 0:2=5 | mark blue 0:2
step 9 comes: it belongs to high. Both are equally large. Median (5 + 9) / 2 = 7. | set 0:3=9 | mark blue 0:2,0:3
step 2 comes: smaller than 5, so into low. Now low has one more. Median 5. | set 0:1=2 | mark blue 0:2
step 1 comes: into low as well. Now low has two more. Too many! | set 0:0=1 | mark red 0:0-0:2
step The largest one of low moves over to high. Balance again. Median (2 + 5) / 2 = 3.5. | set 0:0=_ 0:1=1 0:2=2 0:3=5 0:4=9 | mark blue 0:2,0:3 | note 3.5
```

```python title="RunningMedian.py"
import heapq

class RunningMedian:
    def __init__(self):
        self.low, self.high = [], []        # low holds negative numbers: largest on top

    def add(self, x):
        heapq.heappush(self.low, -x)
        heapq.heappush(self.high, -heapq.heappop(self.low))
        if len(self.high) > len(self.low):
            heapq.heappush(self.low, -heapq.heappop(self.high))

    def median(self):
        if len(self.low) > len(self.high):
            return -self.low[0]
        return (self.high[0] - self.low[0]) / 2
```

The three lines in `add` avoid every special case: each new number goes through `low`, its largest one goes to `high`, and if `high` has become larger, one comes back. So `low` always has the same number, or one more.

`(high[0] - low[0]) / 2` looks wrong, but `low` holds negative numbers: minus minus is plus.

### A heap that corrects mistakes

A heap can do one more thing: it can take back the worst of all earlier decisions. "Take everything first, and if it becomes too much, throw out the largest one." This is a pattern of its own, and it is in [lesson 33](/programming/dsa/33-greedy/#greedy-with-regret). Three relatives that work with "sort by one thing, heap for the other":

- **Who may start?** Tasks with a time of arrival: sort by arrival, put into the heap whoever has arrived, and let the shortest one run. If the heap is empty, jump to the next arrival. (LeetCode 1834.)
- **What can I afford?** Projects that need capital and bring profit: sort by capital, put everything affordable into the heap, and take the largest profit. The new money makes more affordable. (502.)
- **Hire k workers as cheaply as possible,** each with a quality and a lowest wage, all paid in proportion to quality (857. Hard.): the one with the largest ratio wage / quality sets the price for all. So sort by this ratio. For each worker as the "most expensive", take the k smallest qualities so far. A max-heap keeps them, and throws out the largest.

(Heaps with 4 or 8 children per node in place of 2 are flatter. Adding is quicker, taking out has to compare more children. They pay off when many more values go in than out.)

## Worked example

**Problem: Planning with pauses.** Tasks are letters. Between two tasks with the same letter, there must be at least `pause` units. `"AAABBB"`, pause 2: `A B _ A B _ A B`, 8 units. (On LeetCode: 621, Task Scheduler. Medium.)

1. **By hand:** which one first? The most frequent one, because it is the hardest to spread.
2. **Signal:** "always the most frequent one of those that may run". A max-heap by the number that is left.
3. And those that are pausing? They wait in a line, until their time comes. They become free in the order in which they entered: a normal queue (lesson 15).
4. **Write it:** a clock that goes from unit to unit:

| Time | Ready (letters left to do) | Runs | Pausing (free again at) |
| --- | --- | --- | --- |
| 0 | A 3, B 3 | A | A 2 (at 3) |
| 1 | B 3 | B | A 2 (at 3), B 2 (at 4) |
| 2 | nobody | pause | A 2 (at 3), B 2 (at 4) |
| 3 | A 2 | A | B 2 (at 4), A 1 (at 6) |
| 4 | B 2 | B | A 1 (at 6), B 1 (at 7) |
| 5 | nobody | pause | A 1 (at 6), B 1 (at 7) |
| 6, 7 | A 1, then B 1 | A, B | nobody. Finished after 8 units |

The numbers in the heap are negative, because the largest one should be on top. So `heappop(ready) + 1` turns -3 into -2: one less to do. At 0, the letter is finished and does not come back.

```python title="shortest_plan.py"
import heapq
from collections import Counter, deque

def shortest_plan(tasks, pause):
    ready = [-count for count in Counter(tasks).values()]
    heapq.heapify(ready)
    pausing = deque()                      # (free again at, how many are left)
    time = 0
    while ready or pausing:
        if pausing and pausing[0][0] <= time:
            heapq.heappush(ready, pausing.popleft()[1])
        if ready:
            left = heapq.heappop(ready) + 1    # negative: one less to do
            if left:
                pausing.append((time + pause + 1, left))
        time += 1
    return time

print(shortest_plan("AAABBB", 2), shortest_plan("AAA", 2), shortest_plan("ACABDB", 1))
```

```text
8 7 6
```

5. **Why does one `if` for `pausing` suffice, and no `while`?** In each unit, at most one task was started, so at most one becomes free.
6. **Cost:** O(units · log 26), so practically O(units).

There is also a formula: `max(len(tasks), (most - 1) * (pause + 1) + how many letters are that frequent)`. Draw it for `AAABBB` and pause 2, with rows of the width pause + 1:

```text
A B _
A B _
A B
```

The most frequent letter begins each row, 3 times. All rows except the last are full: (3 - 1) × 3 = 6 places. The last one holds only the letters that are as frequent as A: 2. Together 8. Other letters fill the gaps. If there are more letters than gaps, the rows simply become longer, nobody has to pause any more, and the answer is `len(tasks)`. The formula is shorter, but the plan with heap and queue also tells you **what** runs when. Schedulers in operating systems and clusters are built like this: a heap by urgency, and a line of those that have to wait.

## For the second visit

### The k smallest sums

> From a list of numbers (none negative), any selection may be added up. Which are the k smallest sums? `[1, 2, 5]`, k = 6: 0, 1, 2, 3, 5, 6. (Relative on LeetCode: 2386, Find the K-Sum of an Array. Hard.)

With 100,000 numbers, there are 2¹⁰⁰'⁰⁰⁰ selections. We only want the first k, in order. So walk with a heap: take out the smallest sum, and put in what can come directly **after** it. The difficulty: nothing may be forgotten, and nothing may come twice.

Sort the numbers. Look only at the **last** number of a selection, at place i. Two steps lead further:

- **Add** the next number: `sum + a[i + 1]`.
- **Exchange** the last one for the next: `sum - a[i] + a[i + 1]`.

Each selection arises in exactly one way like this, and never from a larger sum:

```algo
title [1, 2, 5]: add the next number, or exchange the last one for it
node a 50,0 "1"
node b 25,1 "1+2"
node c 75,1 "2"
node d 8,2 "1+2+5"
node e 38,2 "1+5"
node f 62,2 "2+5"
node g 92,2 "5"
link a>b "add"
link a>c "exch."
link b>d "add"
link b>e "exch."
link c>f "add"
link c>g "exch."
step Begin with the smallest number alone. | mark blue a
step Take out 1. Put in 1 + 2 = 3 and 2. | mark gray a; blue b,c
step Take out 2. Put in 2 + 5 = 7 and 5. | mark gray a,c; blue b,f,g
step Take out 3. Put in 8 and 6. And so on. The rest of the tree is never looked at. | mark gray a,c,b; blue d,e,f,g
```

```python title="smallest_sums.py"
import heapq

def smallest_sums(nums, k):
    a = sorted(nums)
    result, heap = [0], [(a[0], 0)]                  # (sum, place of its last number)
    while heap and len(result) < k:
        total, i = heapq.heappop(heap)
        result.append(total)
        if i + 1 < len(a):
            heapq.heappush(heap, (total + a[i + 1], i + 1))
            heapq.heappush(heap, (total - a[i] + a[i + 1], i + 1))
    return result

print(smallest_sums([5, 1, 2], 6))
```

```text
[0, 1, 2, 3, 5, 6]
```

**And LeetCode 2386?** There, the k-th **largest** sum is wanted, and numbers may be negative. The largest sum is easy: all positive numbers. Every other selection loses something: leaving out a positive number costs its value, and taking a negative one costs its absolute value. So the losses are the sums of a selection of the **absolute values**, and the k-th largest sum is "largest sum minus k-th smallest loss".

**The idea behind it:** give every candidate exactly **one** parent that is not larger. Then a heap can walk through a set that is much too large to be built.

### Rain on a map

> A table of heights. It rains. How much water stays on the map? (On LeetCode: 407, Trapping Rain Water II. Hard.)

In one dimension ([lesson 8](/programming/dsa/08-two-pointers/#problem-rain)), two fingers came from both ends, and the **lower** one was allowed to go on. Here, the "ends" are the whole border. All border cells go into a heap. The lowest one is the place where water would run out first, so it decides for its neighbours: a neighbour that is lower fills up to this height, and then becomes a wall itself, as high as the water.

**Why exactly to this height?** Higher is impossible: the water would run out over this wall. And could it run out somewhere lower? Every other way out leads over another cell of the border, and they are all at least as high, because this one is the **lowest**. If the neighbour is higher than the wall, it stays dry, and is a wall with its own height. So `max(wall, own height)`.

```algo
title A map with one low place in the border
grid 5 5 5 5 / 5 1 4 5 / 5 2 1 3 / 5 5 5 5
row water: 0
step The whole border goes into the heap. Its lowest cell is the 3 on the right. | mark blue 0:0-0:3,1:0,1:3,2:0,3:0-3:3; orange 2:3
step Its neighbour is 1, lower. It fills up to 3: 2 units of water. From now on it is a wall with the height 3. | set 2:2=3 | mark blue 0:0-0:3,1:0,1:3,2:0,3:0-3:3; gray 2:3; green 2:2 | row water: 2
step The lowest wall is now this new 3. Upwards lies a 4: higher, so it stays dry, and becomes a wall with the height 4. | mark blue 0:0-0:3,1:0,1:3,2:0,3:0-3:3; gray 2:3; orange 2:2; purple 1:2 | row water: 2
step To its left lies the 2. It fills up to 3: 1 more. | set 2:1=3 | mark blue 0:0-0:3,1:0,1:3,2:0,3:0-3:3; gray 2:3,2:2; purple 1:2; green 2:1 | row water: 3
step Again the lowest wall is a 3. Above it lies the 1: 2 more. The heap goes on, but nothing is left inside. | set 1:1=3 | mark blue 0:0-0:3,1:0,1:3,2:0,3:0-3:3; gray 2:3,2:2,2:1; purple 1:2; green 1:1 | row water: 5 | note 5
```

```python title="rain_on_map.py"
import heapq

def rain_on_map(height):
    rows, cols = len(height), len(height[0])
    heap, seen, water = [], set(), 0
    for r in range(rows):
        for c in range(cols):
            if r in (0, rows - 1) or c in (0, cols - 1):
                heapq.heappush(heap, (height[r][c], r, c))
                seen.add((r, c))
    while heap:
        wall, r, c = heapq.heappop(heap)                       # the lowest wall
        for r2, c2 in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= r2 < rows and 0 <= c2 < cols and (r2, c2) not in seen:
                seen.add((r2, c2))
                water += max(0, wall - height[r2][c2])
                heapq.heappush(heap, (max(wall, height[r2][c2]), r2, c2))
    return water

print(rain_on_map([[3, 3, 3, 3], [3, 1, 1, 2], [3, 3, 3, 3]]))
```

```text
2
```

Around the two ones, the lowest wall is the 2, so both fill up to 2: 1 + 1.

### Three short ones

- **Make a list never fall, with as few steps of 1 as possible.** The program stands directly below.

- **Two heaps become one.** As lists: put them together and `heapify`, O(n). Much less is not possible, because the result must lie in one list, so the values of one heap must move. If this happens often, always push the smaller one into the larger one. There are also heaps made of linked nodes that can be joined in O(log n). A *leftist heap*, for example, merges only along the right edges of the two trees, and keeps these edges short by exchanging children.
- **How large can a heap with old entries grow?** With "mark it and push the new one", one entry comes in with every change, and the old ones stay until they reach the top. If more than half are old, build the heap anew from the living ones with `heapify`. That is O(n), but rare.

### Make a list never fall

> One step changes one number by 1. How few steps make a list that never falls? `[3, 1, 2]`: 2 steps give `[2, 2, 2]`. (Relative on LeetCode: 2263. Hard.)

A new number x is a problem only if a larger one, t, came before it. Then the two must meet somewhere between x and t. That costs t - x **wherever** they meet: what the one saves, the other one pays. So pay now, and decide later. Note for both the **lowest** possible height, x. If a larger number follows, it does not disturb. If a smaller one, y, follows, both go down a little further, and the next round charges for exactly that.

```python title="never_fall.py"
import heapq

def never_fall(nums):
    heap, steps = [], 0                            # a max-heap, so with a minus
    for x in nums:
        heapq.heappush(heap, -x)
        largest = -heap[0]
        if largest > x:
            steps += largest - x
            heapq.heapreplace(heap, -x)            # the largest goes, x comes a second time
    return steps

print(never_fall([3, 1, 2]), never_fall([5, 4, 3]))
```

```text
2 2
```

| Number | Heap before | Largest | Cost | Heap afterwards |
| --- | --- | --- | --- | --- |
| 3 | empty | 3 itself | 0 | 3 |
| 1 | 3 | 3 | 2 | 1 1 |
| 2 | 1 1 | 2 itself | 0 | 2 1 1 |

### The smallest range

[Merging many lists](#merge-many-sorted-lists) with a heap answers another question, if you remember one number more. "What is the smallest range that contains at least one value from each of k sorted lists?" (LeetCode 632. Hard.) Keep one value of each list in the heap, as when merging, and also remember the **largest** of them. The range goes from the top of the heap to this largest one. How can it get smaller? Only by moving the **smallest** one up, to the next value of its list. Stop when this list is empty, because then the range can never contain a value from it again:

```algo
title One value from each list. Which range is the smallest?
grid 4 10 15 / 1 9 12 / 6 18 _
names list_1 list_2 list_3
step The first ones: 4, 1, 6. The range is 1 to 6, width 5. | mark blue 0:0,1:0,2:0 | row best: 1 6
step The smallest is 1. Move on to 9. Now 4, 9, 6: from 4 to 9, width 5. Not better. | mark blue 0:0,1:1,2:0 | row best: 1 6
step The smallest is 4. Move on to 10. Now 10, 9, 6: from 6 to 10, width 4. Better! | mark green 0:1,1:1,2:0 | row best: 6 10
step The smallest is 6. Move on to 18. Now 10, 9, 18: from 9 to 18, width 9. | mark blue 0:1,1:1,2:1 | row best: 6 10
step The smallest is 9. Move on to 12. Now 10, 12, 18: from 10 to 18, width 8. | mark blue 0:1,1:2,2:1 | row best: 6 10
step The smallest is 10. Move on to 15. Now 15, 12, 18: from 12 to 18, width 6. | mark blue 0:2,1:2,2:1 | row best: 6 10
step The smallest is 12, and its list has no more values. Stop. | mark blue 0:2,2:1; red 1:2 | row best: 6 10 | note 6 to 10
```

```python title="smallest_range.py"
import heapq

def smallest_range(lists):
    heap = [(row[0], which, 0) for which, row in enumerate(lists)]
    heapq.heapify(heap)
    largest = max(row[0] for row in lists)
    best = [heap[0][0], largest]
    while True:
        low, which, i = heap[0]
        if largest - low < best[1] - best[0]:
            best = [low, largest]
        if i + 1 == len(lists[which]):
            return best
        new = lists[which][i + 1]
        largest = max(largest, new)
        heapq.heapreplace(heap, (new, which, i + 1))       # take out the smallest, put in the next one

print(smallest_range([[4, 10, 15], [1, 9, 12], [6, 18]]))
```

```text
[6, 10]
```

### The median of a window

> A window of k values slides over a list. Return the median for each position. (On LeetCode: 480, Sliding Window Median. Hard.)

New values are no problem for the two heaps. But an old one must **leave**, and it lies somewhere in the middle of a heap, where nobody can find it. The way out: let it lie, and throw it away only when it comes to the **top**. Up there, it can do harm. Further down, nobody asks for it. This is called **lazy deletion**.

One thing changes with it: `len(heap)` now also counts the dead ones. So the two halves need counters of their own for the **living** values:

```algo
title nums = 5 2 8 1, k = 3. The 5 leaves
array 5 2 8 1
step The window 5 2 8. low holds 2 and 5, high holds 8. The top of low is the median: 5. | mark blue 0-2 | row low: 5 2 | row high: 8 | row living: 2 1
step The 5 leaves. It lies on top of low, so it can be thrown away at once. low has only one living value now. | mark gray 0; blue 1,2 | row low: 2 | row high: 8 | row living: 1 1
step 1 comes. It is not larger than the top of low, so it goes into low. | mark gray 0; blue 1-3 | row low: 2 1 | row high: 8 | row living: 2 1 | note median 2
```

```python title="window_medians.py"
import heapq

def window_medians(nums, k):
    low, high = [], []                              # (-value, place) and (value, place)
    where, living = {}, [0, 0]                      # place -> 0 (low) or 1 (high)
    result = []

    def clean(first):                               # dead ones may not lie on top
        while low and low[0][1] < first:
            heapq.heappop(low)
        while high and high[0][1] < first:
            heapq.heappop(high)

    for i, x in enumerate(nums):
        first = i - k + 1                           # where the window begins now
        if first > 0:
            living[where[first - 1]] -= 1           # this one leaves
        clean(first)
        side = 0 if low and x <= -low[0][0] else 1
        if side == 0:
            heapq.heappush(low, (-x, i))
        else:
            heapq.heappush(high, (x, i))
        where[i] = side
        living[side] += 1

        want = (sum(living) + 1) // 2               # so many belong into low
        while living[0] < want:                     # one over, from high to low
            value, place = heapq.heappop(high)
            heapq.heappush(low, (-value, place))
            where[place] = 0
            living[0] += 1; living[1] -= 1
            clean(first)
        while living[0] > want:
            value, place = heapq.heappop(low)
            heapq.heappush(high, (-value, place))
            where[place] = 1
            living[0] -= 1; living[1] += 1
            clean(first)
        if first >= 0:
            result.append(-low[0][0] if k % 2 else (high[0][0] - low[0][0]) / 2)
    return result

print(window_medians([5, 2, 8, 1, 4], 3), window_medians([1, 4, 2, 3], 2))
```

```text
[5, 2, 4] [2.5, 3.0, 2.5]
```

Three rules keep it right: **clean** the tops before you look at them, **count** only the living, and remember for each place **in which half** it lies, because one day it will leave there. O(n log n), since each entry goes in and out only a few times.

### The shortest interval around a moment

> Intervals, and many questions: "how long is the **shortest** interval that contains the time q?" (On LeetCode: 1851, Minimum Interval to Include Each Query. Hard.)

In [lesson 19](/programming/dsa/19-sorting-to-solve/#how-many-rooms), you sorted the questions as well, and answered them in one walk over time. Here, counting is not enough: at each moment, you need the **shortest** of all intervals that are running. "Always the smallest, and new ones keep coming" is a heap. In it lie pairs `(length, end)`. Python compares pairs by the first value, so the shortest is on top.

And intervals that have ended? Again lazy deletion: only the top is of interest. If it has ended, throw it away, for ever, because all later questions are even later. An ended one deeper in the heap does no harm until it comes to the top.

```python title="shortest_around.py"
import heapq

def shortest_around(intervals, questions):
    intervals = sorted(intervals)
    answers = [-1] * len(questions)
    running, i = [], 0                                         # (length, end)
    for place in sorted(range(len(questions)), key=lambda p: questions[p]):
        q = questions[place]
        while i < len(intervals) and intervals[i][0] <= q:     # all that have begun
            begin, end = intervals[i]
            heapq.heappush(running, (end - begin + 1, end))
            i += 1
        while running and running[0][1] < q:                   # over for ever
            heapq.heappop(running)
        if running:
            answers[place] = running[0][0]
    return answers

print(shortest_around([[1, 4], [2, 4], [3, 6], [4, 4]], [5, 2, 4, 9]))
```

```text
[4, 3, 1, -1]
```

The loop goes through the **places** of the questions, sorted by their time: 1 (time 2), 2 (time 4), 0 (time 5), 3 (time 9). So each answer lands where its question stood. O((n + q) log n).

## Demo lab

1. Solve `MinHeap`, `closest_points` and `RunningMedian` with the judge.
2. Print `heap` (the whole list) after each `heappush` of the numbers 5, 4, 3, 2, 1. Draw the trees.
3. Compare for 1,000,000 random numbers: `sorted(a)[:10]`, `heapq.nsmallest(10, a)`, and a small heap of your own.

<details>
<summary>Solution for step 2, and what you see in step 3</summary>

```python title="watch.py"
import heapq

heap = []
for x in [5, 4, 3, 2, 1]:
    heapq.heappush(heap, x)
    print(heap)
```

```text
[5]
[4, 5]
[3, 5, 4]
[2, 3, 4, 5]
[1, 2, 4, 5, 3]
```

The smallest one is always at the front. The rest is only half in order.

In step 3, `nsmallest` is clearly faster than sorting. It uses a heap with 10 entries itself. The smaller k, the greater the gain. For k close to n, sorting wins.

</details>

## Exercises

**Recall**

1. What are the two properties of a heap?
2. You want the 10 **largest**. Which heap, and which one lies on top?
3. Where in the list are the children of place 4? Where is its parent?

**Apply**

4. **Hard: Merge.** `python3 judge.py merge_sorted`.
5. **Medium: Planning.** `python3 judge.py shortest_plan`.
6. Stones have weights. You always take the two heaviest ones and hit them against each other. If they are equal, both are gone. Otherwise the difference is left. What is left at the end? `[2, 7, 4, 1, 8, 1]` gives 1. (On LeetCode: 1046. Easy.)

**Troubleshoot**

7. `heappush(heap, (3, {"name": "tea"}))` works. After a second order with urgency 3, a `TypeError` comes. Why? Repair it.
8. A colleague takes `heap[1]` as the second smallest value. Usually it is right. When not?
9. A program changes the urgency of an order which is already in the heap: `heap[5] = (0, "tea")`. What goes wrong?

**Design**

10. An order in the heap is cancelled. Searching it takes O(n). How do you solve this without searching?
11. A server must run actions at certain times ("in 5 seconds", "in 10 minutes"). How do you store them, and how long does it sleep?
12. You need the 100 largest from 50 servers, each with 20 million values. What does each server send?

<details>
<summary>Solutions</summary>

1. Each parent is at most as large as its children. No gaps: all levels are full, the last one from the left.
2. A min-heap with 10 entries. On top lies the smallest of the ten, the next one to be thrown out.
3. Children 9 and 10. Parent 1.
4. See [Merge many sorted lists](#merge-many-sorted-lists).
5. See [Worked example](#worked-example).
6. A max-heap, so negative numbers:

   ```python title="stones.py"
   import heapq

   def last_stone(stones):
       heap = [-s for s in stones]
       heapq.heapify(heap)
       while len(heap) > 1:
           a, b = -heapq.heappop(heap), -heapq.heappop(heap)
           if a > b:
               heapq.heappush(heap, -(a - b))
       return -heap[0] if heap else 0

   print(last_stone([2, 7, 4, 1, 8, 1]))
   ```

   ```text
   1
   ```

7. With equal urgency, Python compares the dictionaries, and these have no order. Put a running number between them: `(3, number, order)`. Then equally urgent orders also leave in the order in which they came.
8. The second smallest is at place 1 **or** 2.
9. The rule can be broken: the smallest is no longer at the top. After a change, the entry would have to rise or sink. `heapq` has no function for that.
10. **Mark it instead of deleting it:** remember its number in a set `cancelled`. When it comes to the top, throw it away. This is called lazy deletion. To change the urgency: mark the old entry, push a new one. You need this in lesson 29.
11. A heap with (time, action). Sleep until `heap[0]`, or until a new one comes that is earlier. Timers in programming languages and event loops work like this.
12. Each one sends its own 100 largest. The 100 largest of all are surely among these 5,000. Then take the 100 largest of them.

</details>

## Break-fix scenario

Time limit: 10 minutes. A heap written by hand works in short tests. After pushing 5, 2 and 8 and popping everything, the order is right. In longer runs, `pop` sometimes returns a value that is not the smallest.

```python title="broken.py"
class MinHeap:
    def __init__(self):
        self.a = []

    def smallest(self):
        return self.a[0]

    def push(self, x):
        a = self.a
        a.append(x)
        i = len(a) - 1
        while i > 0 and a[(i - 1) // 2] > a[i]:
            parent = (i - 1) // 2
            a[parent], a[i] = a[i], a[parent]
            i = parent

    def pop(self):
        a = self.a
        top, last = a[0], a.pop()
        if a:
            a[0] = last
            i = 0
            while 2 * i + 1 < len(a) and a[2 * i + 1] < a[i]:
                child = 2 * i + 1
                a[i], a[child] = a[child], a[i]
                i = child
        return top
```

Test it with `python3 judge.py MinHeap broken/23.py`. Write a function that checks the rule for the whole list, and call it after each step.

<details>
<summary>Solution</summary>

When sinking, only the **left** child is looked at. If the right one is smaller, the rule is broken: a parent is larger than its right child. Take the smaller of the two children.

The check:

```python title="check_heap.py"
def is_heap(a):
    return all(a[(i - 1) // 2] <= a[i] for i in range(1, len(a)))

print(is_heap([1, 3, 2]), is_heap([2, 3, 1]))
```

```text
True False
```

With it, you see the mistake at the moment when it happens, and not some hundred steps later, when a wrong value comes out.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What is always true in a min-heap?
- The list is sorted
+ Each parent is at most as large as its children
- Left children are smaller than right ones

? What does it cost to look at the smallest value?
+ O(1)
- O(log n)
- O(n)

? What does push cost?
- O(1), always
+ O(log n)
- O(n)

? In the list, at which place is the parent of place 9? Type the number.
= 4
! (9 - 1) // 2.

? You want the 5 smallest of a billion values. What do you keep?
+ A max-heap with 5 entries
- A min-heap with 5 entries
- A sorted list of all
! The largest of the five must be found quickly, because it is thrown out next.

? Merging k sorted lists with n values in total costs what?
- O(n * k)
+ O(n log k)
- O(k log n)

? `heapq` gives you the smallest one. How do you get the largest one in every Python version?
- `heap[-1]`
+ Push negative numbers
- `heapq.reverse`

? The running median: 3, 1, 8 have come. What is the median? Type the number.
= 3

? Where does the new value go first when you push?
- To the top
+ To the end, then it rises
- To its sorted place

? Two entries `(2, node1)` and `(2, node2)` are in the heap, and nodes can't be compared. What helps?
- Nothing
+ A running number between them
- Sorting the heap
```

## Common mistakes

- **Sorting again after each new value.**
- **The wrong direction in top k.** The one that is thrown out must be on top.
- **Expecting the list to be sorted.** Only `heap[0]` is certain.
- **Pairs whose second part cannot be compared.**
- **Changing entries in the heap** directly.
- **Forgetting the minus** when taking a value out.

## In production

- **Timers, event loops, schedulers:** the next action is on top.
- **`ORDER BY ... LIMIT 10`** in PostgreSQL: `EXPLAIN ANALYZE` shows `top-N heapsort`.
- **Kubernetes** keeps the pods that wait for a node in a queue ordered by priority, inside a heap.
- **Starvation:** if urgent ones keep coming, unimportant ones never get their turn. Let the urgency grow with the waiting time.

## The same idea in other languages

- **[Go](/programming/go/10-interfaces/):** `container/heap` keeps the rule, you write `Len`, `Less`, `Swap`, `Push`, `Pop`. `heap.Fix` handles a changed entry.
- **[Rust](/programming/rust/16-collections/):** `BinaryHeap` has the **largest** on top. For the smallest, use `Reverse(x)`.
- **Java:** `PriorityQueue`, the smallest on top.
- **C++:** `std::priority_queue`, the largest on top.

## Oral questions

1. *What is a heap, and how is it stored?* Strong answer: order and shape, list without links, formulas for the places. ([Build one yourself](#build-one-yourself))
2. *Top k of a stream?* Strong answer: heap with k entries, worst on top, O(n log k), compare with sorting and quickselect. ([Top k](#top-k-the-small-heap))
3. *Why is building a heap O(n)?* Strong answer: most nodes are at the bottom and sink little. ([Build one yourself](#build-one-yourself))
4. *How do you keep the median?* Strong answer: two heaps, border, sizes differ by at most one. ([A median that moves](#a-median-that-moves))
5. *How do you change or delete an entry?* Strong answer: mark and push a new one; or a dictionary with places. ([Exercises](#exercises), number 10)

## Cheat sheet

| Task | Code |
| --- | --- |
| Add, take, look | `heappush(h, x)`, `heappop(h)`, `h[0]` |
| List to heap | `heapify(a)`, O(n) |
| Take and add | `heapreplace(h, x)` |
| Largest on top | `-x`, or `heappush_max` since 3.14 |
| k largest | Min-heap with k entries, or `nlargest(k, a)` |
| k smallest | Max-heap with k entries, or `nsmallest(k, a)` |
| Merge | Heap of `(value, which, i)`, or `heapq.merge` |
| Median | `low` as max-heap, `high` as min-heap |
| Equal urgency | `(urgency, number, thing)` |
| Places | Children `2i+1`, `2i+2`, parent `(i-1)//2` |

## Primary sources

- [Python: `heapq`](https://docs.python.org/3/library/heapq.html), with a good explanation of the theory
- [Go: `container/heap`](https://pkg.go.dev/container/heap)
- [Kubernetes: pod priority](https://kubernetes.io/docs/concepts/scheduling-eviction/pod-priority-preemption/)

```next
You always know the most important one, and you leave the rest in peace.
In the evening, Lena inserts the new dishes into her tree on the floor, sorted by price. Card after card lands on the right. After twenty cards, the tree is a long line up to the door. The guest pulls at one card in the middle, turns the whole thing a little, and suddenly it is a tree again. "How did you do that?" asks Lena.
/programming/dsa/24-balanced-trees/ | Balanced trees and B-trees
```
