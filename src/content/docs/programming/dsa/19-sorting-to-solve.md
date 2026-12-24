---
title: Sorting as a tool, intervals
description: Sort first, and the problem becomes easy. Own orders, merging ranges, how many rooms are needed, and which bookings to give up.
sidebar:
  label: Sorting as a tool
  order: 19
---

*Tested with Python 3.14.6. Time: about 105 minutes with the lab.*

```story
Seven slips for the back room lie on the counter, in no order. "Does 13 to 15 still fit?" asks Mira. Lena compares it with all seven. "And 10 to 11?" Again all seven.
Then she sorts the slips by their beginning and lays them in a row. Suddenly she **sees** the gaps. She does not need to compare anything any more.
"You have not solved a problem," says the guest. "You have made it disappear."
```

```guess
? The slips are sorted by their beginning. You look at one slip. With which others can it overlap **first**?
- With any of them
+ With its neighbours in the row
- Only with the longest one
! If it does not overlap the next one, then it surely does not overlap a later one, because those begin even later. Sorting has turned "each with each" into "each with its neighbour".
```

## The basics first

### Sort by what you want

`sorted` and `.sort()` take `key=`, a function that says for each element by what it is to be sorted:

```python title="by_key.py"
words = ["tea", "Coffee", "milk", "Cake"]
print(sorted(words))
print(sorted(words, key=str.lower))
print(sorted(words, key=len, reverse=True))

points = [("Ana", 80), ("Ben", 95), ("Cem", 80)]
print(sorted(points, key=lambda p: (-p[1], p[0])))
```

```text
['Cake', 'Coffee', 'milk', 'tea']
['Cake', 'Coffee', 'milk', 'tea']
['Coffee', 'milk', 'Cake', 'tea']
[('Ben', 95), ('Ana', 80), ('Cem', 80)]
```

The last line is the most useful trick of the page. `lambda p: (-p[1], p[0])` is a function without a name. It makes a pair from each entry. **Pairs are compared from left to right:** first by points, downwards because of the minus, and only if they are equal by name.

### Two ranges: do they overlap?

A **range** (or interval) has a beginning and an end: `[9, 11]`. When do two of them overlap? People draw six pictures for this. Turn it around, it is easier. They do **not** overlap if one is over before the other begins. So:

```text
a and b overlap:   a.begin < b.end  and  b.begin < a.end
```

`<` or `<=`? That depends on whether touching counts. If a meeting ends at 11 and the next begins at 11, there is no conflict: `<`. If both days of a hotel booking belong to the guest: `<=`. **Always ask this in an interview.**

### Merge ranges

> `[[1, 3], [2, 6], [8, 10], [15, 18]]` becomes `[[1, 6], [8, 10], [15, 18]]`. (On LeetCode: 56, Merge Intervals. Medium.)

Sort by the beginning. Then walk along. Does the next one begin before the last one is over? Then make the last one longer. Otherwise begin a new one:

```algo
title Sorted by the beginning
grid # # # _ _ _ _ _ _ _ / _ # # # # # _ _ _ _ / _ _ _ _ _ _ _ # # # / _ _ _ _ _ _ _ _ _ _
cols 1 2 3 4 5 6 7 8 9 10
names 1-3 2-6 8-10 result
step The first one goes into the result. | set 3:0=# 3:1=# 3:2=# | mark blue 0:0-0:2; green 3:0-3:2
step 2 is before the end 3. Overlap: the end becomes max(3, 6) = 6. | set 3:3=# 3:4=# 3:5=# | mark blue 1:1-1:5; green 3:0-3:5
step 8 is after the end 6. A gap. Begin a new one. | set 3:7=# 3:8=# 3:9=# | mark blue 2:7-2:9; green 3:0-3:5; orange 3:7-3:9
```

```python title="merge_ranges.py"
def merge_ranges(ranges):
    result = []
    for begin, end in sorted(ranges):
        if result and begin <= result[-1][1]:
            result[-1][1] = max(result[-1][1], end)
        else:
            result.append([begin, end])
    return result

print(merge_ranges([[1, 3], [2, 6], [8, 10], [15, 18]]))
```

```text
[[1, 6], [8, 10], [15, 18]]
```

Why `max`? Because of `[1, 9], [2, 3]`: the second one lies **inside** the first. Without `max`, the end would jump back from 9 to 3. This is the mistake that almost everybody makes in their first version.

**Cost:** O(n log n) for sorting, O(n) for the walk.

:::tip[First visit?]
Learn sorting with a pair as key, the overlap test, merging, and "how many rooms". Your own order with `cmp_to_key` is rarer. Read it on your second visit, together with "Side by side".
:::

## Why this matters

A team had three alerts within a night: "CPU high from 2:00 to 2:20", "2:15 to 2:40", "2:35 to 3:00". The report said: 70 minutes of disturbance. The customer said: 60. Both had added correctly. The team had forgotten that times overlap.

Whoever adds up times, blocks of addresses, or reserved places must merge first. For networks, it is the same: `10.0.0.0/25` and `10.0.0.128/25` together are `10.0.0.0/24`. Nearly every tool that shows "availability this month: 99.95%" has the function from above in it.

## Objectives

After this page you can:

- sort by several properties, upwards and downwards
- decide in one line whether two ranges overlap
- merge ranges, and insert one
- calculate how many things happen at the same time
- choose between "sort by the beginning" and "sort by the end"
- write an order of your own, and check that it is allowed

## Prerequisites

- [Sorting algorithms](/programming/dsa/18-sorting-algorithms/): cost, and stable
- [Two pointers](/programming/dsa/08-two-pointers/)

## Mental model

```mermaid
flowchart LR
  A["each with each, O(n²)"] -->|sort first| B["each only with its neighbour, O(n)"]
```

**Ask in each problem: "Would it be easier if it was sorted?"** If yes, sorting is nearly free, because O(n log n) is almost as quick as O(n). What you get:

- equal values stand side by side (duplicates, groups)
- the closest value is a neighbour (smallest difference)
- two pointers and binary search become possible
- time runs from left to right (ranges)

What you lose: the original places. If you need them, sort pairs of value and position.

## In depth

### Insert one range

> The ranges are already sorted and without overlaps. Insert a new one, in O(n). (On LeetCode: 57, Insert Interval. Medium.)

Everything falls into three parts: those entirely **before** the new one, those that **touch** it, and those entirely **after** it:

```python title="insert_range.py"
def insert_range(ranges, new):
    begin, end = new
    before = [r for r in ranges if r[1] < begin]
    after = [r for r in ranges if r[0] > end]
    for r in ranges[len(before):len(ranges) - len(after)]:
        begin, end = min(begin, r[0]), max(end, r[1])
    return before + [[begin, end]] + after

print(insert_range([[1, 3], [6, 9]], [2, 5]))
print(insert_range([[1, 2], [4, 5], [7, 8]], [2, 7]))
```

```text
[[1, 5], [6, 9]]
[[1, 8]]
```

### How many rooms?

> Meetings `[[0, 30], [5, 10], [15, 20]]`. How many rooms are needed at least? Here 2. (On LeetCode: 253, Meeting Rooms II. Medium.)

The question means: **how many run at the same time at most?** For this, it does not matter which meeting is which. Only moments count: at a beginning, one room more is in use. At an end, one less.

```algo
title Moments in order
array 0 5 10 15 20 30
names moment
row change: +1 +1 -1 +1 -1 -1
row in_use:
step 0: one begins. | at t=0 | mark blue 0 | row in_use: 1
step 5: another one begins, while the first still runs. | at t=1 | mark red 1 | row in_use: 1 2
step 10: one ends. | at t=2 | mark green 2 | row in_use: 1 2 1
step 15: one begins, and takes the room that has become free. | at t=3 | mark red 3 | row in_use: 1 2 1 2
step 20 and 30: the last ones end. The highest number was 2. | at t=5 | mark green 4,5 | row in_use: 1 2 1 2 1 0 | note 2 rooms
```

```python title="rooms_needed.py"
def rooms_needed(meetings):
    moments = []
    for begin, end in meetings:
        moments.append((begin, 1))
        moments.append((end, -1))
    most = in_use = 0
    for _, change in sorted(moments):
        in_use += change
        most = max(most, in_use)
    return most

print(rooms_needed([[0, 30], [5, 10], [15, 20]]), rooms_needed([[1, 5], [5, 8]]))
```

```text
2 1
```

Look at the second example: at 5, one ends and another one begins. Pairs are sorted by the second value if the first is equal, and -1 comes before 1. So the room is **first** given back, and then taken. If touching should count as an overlap, sort the other way round: `key=lambda m: (m[0], -m[1])`.

This method is called a **sweep line**: a line sweeps over time and stops only at the moments when something changes. It is the sister of the difference array in lesson 10. There, each place had its own cell. Here, the times can be as large as they like, because only the events count.

(One warning: the line counts **meetings**, not people. If somebody has two meetings at the same time, they count twice. So if the question is "at least 3 people are busy", first merge the ranges of each person.)

Another solution uses a heap with the ends of the running meetings (lesson 23). It can also tell **which** room each meeting gets.

**And for how long are they all in use?** Between two neighbouring event times, nothing changes. So when the count is at the maximum, add the distance to the next event time.

**Questions that are known in advance.** Here is a trick that saves whole data structures:

> Guests come and go: `[1, 4]`, `[2, 4]`, `[3, 6]` (first and last minute, both included). Many questions: "how many are in the café at minute q?"

You may answer the questions in **any order**, as long as you give out the answers in the right one. So a question is simply one more event on the line. At the same minute, first the arrivals, then the questions, then the departures:

```python title="guests_at.py"
def guests_at(visits, questions):
    events = []
    for begin, end in visits:
        events.append((begin, 0, None))          # 0: arrives
        events.append((end, 2, None))            # 2: leaves, but only after the questions
    for place, q in enumerate(questions):
        events.append((q, 1, place))             # 1: a question, and its place in the list
    answers, now = [0] * len(questions), 0
    for time, kind, place in sorted(events, key=lambda e: (e[0], e[1])):
        if kind == 0:
            now += 1
        elif kind == 2:
            now -= 1
        else:
            answers[place] = now
    return answers

print(guests_at([[1, 4], [2, 4], [3, 6]], [5, 2, 4, 9]))
```

```text
[1, 2, 3, 0]
```

Why `key=lambda e: (e[0], e[1])`, although tuples sort by themselves? The third entry is `None` for a beginning or an end, and a number for a question. If the first two entries were equal, Python would compare the third ones, and `None < 3` is a `TypeError`. The key leaves them out.

**The signal:** all questions are given at once as a list, and they would be easy if they came sorted. This is called answering **offline**. Always keep the old place of each question with it: that is the third entry of the event here. (In [lesson 23](/programming/dsa/23-heaps/#the-shortest-interval-around-a-moment), the same thought solves a hard problem together with a heap.)

### By the beginning or by the end?

> How many ranges must be removed at least so that no two of the rest overlap? (On LeetCode: 435, Non-overlapping Intervals. Medium.)

In other words: **keep as many as possible.** One room, and as many meetings as possible. Which one do you take first?

- The one that begins first? Bad: it could last the whole day.
- The shortest one? Bad: it could lie exactly between two others and destroy both.
- **The one that ends first.** It leaves the most room for everything that follows.

(`float("-inf")` is minus infinity, a number smaller than every other. So the first meeting always fits.)

```python title="fewest_removed.py"
def fewest_removed(ranges):
    kept = 0
    free_from = float("-inf")
    for begin, end in sorted(ranges, key=lambda r: r[1]):
        if begin >= free_from:
            kept += 1
            free_from = end
    return len(ranges) - kept

print(fewest_removed([[1, 2], [2, 3], [3, 4], [1, 3]]), fewest_removed([[1, 100], [2, 3], [4, 5]]))
```

```text
1 1
```

**Why is this correct?** Take any best plan. Replace its first meeting by the one that ends first of all. That one ends no later, so it disturbs nothing after it. The plan has as many meetings as before. So there is always a best plan that begins like ours. The same is then true for the rest. This way of proving is called an **exchange argument**. You will need it again in lesson 33.

| Question | Sort by |
| --- | --- |
| Merge, find gaps, insert | beginning |
| How many at the same time | all moments |
| Choose as many as possible | **end** |

**And with k rooms?** As many meetings as possible in k rooms: again in the order of their ends. If several rooms are free, which one do you take? The one that became free **last**. A room that has been free for longer is more valuable: it also fits a later meeting that begins earlier.

### An order of your own

> Put the numbers `[3, 30, 34, 5, 9]` in such an order that, written side by side, they form the largest number: 9534330. (On LeetCode: 179, Largest Number. Medium.)

By size does not work: 30 is larger than 3, but 330 is better than 303. By text does not work either: "30" comes after "3" for a computer. So ask directly: **what is better, a before b, or b before a?** Compare `a + b` with `b + a` as texts:

```python title="largest_number.py"
from functools import cmp_to_key

def largest_number(nums):
    def compare(a, b):
        if a + b == b + a:
            return 0
        return -1 if a + b > b + a else 1      # -1 means: a comes first

    texts = sorted(map(str, nums), key=cmp_to_key(compare))
    return "".join(texts).lstrip("0") or "0"

print(largest_number([3, 30, 34, 5, 9]), largest_number([0, 0]))
```

```text
9534330 0
```

- `compare(a, b)` returns a negative number if a comes first, a positive one if b comes first, and 0 if it does not matter. `cmp_to_key` makes a key out of it.
- `"0"`: with two zeros, "00" would come out.
- `map(str, nums)` uses `str` on each number, like `[str(x) for x in nums]`.

An order of your own must be **free of contradictions**: if a comes before b, and b before c, then a must come before c. Rock, paper, scissors is not an order. With it, `sorted` returns nonsense, without an error.

Is our order free of contradictions? Yes, and you can see it if you write each text again and again: 3 becomes 3333..., 34 becomes 343434..., 30 becomes 303030.... The larger of these endless numbers comes first. (`a + b > b + a` asks exactly this.) So each text has **one fixed value**, and values that are compared as numbers cannot run in a circle.

**A value that breaks every order:** `float("nan")`, "not a number". Each comparison with it is False, so `sorted([3.0, nan, 1.0])` simply stays as it is, without an error. Throw such values out first, or give them a fixed place: `key=lambda x: (x != x, x)`. (nan is the only value that is not equal to itself.)

### Rebuild a queue

> Each person says `[height, k]`: "I am this tall, and k people in front of me are at least as tall." Rebuild the queue. (On LeetCode: 406, Queue Reconstruction by Height. Medium.)

Who is easiest to place? The tallest ones, because only equally tall ones count for them. And whoever is smaller can be put anywhere **later**, without disturbing the tall ones: for them, small people do not count. So sort from tall to small, and with equal height by k. Then put each person at place k:

```algo
title [7,0] [4,4] [7,1] [5,0] [6,1] [5,2], sorted from tall to small
array 7,0 7,1 _ _ _ _
step The two tallest: 7,0 at place 0, and 7,1 at place 1. | mark green 0,1
step 6,1 wants one taller person in front: place 1. The 7,1 moves on. It does not notice the 6. | array 7,0 6,1 7,1 _ _ _ | mark orange 1; blue 0,2
step 5,0 at place 0, then 5,2 at place 2. | array 5,0 7,0 5,2 6,1 7,1 _ | mark orange 0,2
step 4,4 at place 4. Everybody who stands there already is taller, so exactly 4 count. | array 5,0 7,0 5,2 6,1 4,4 7,1 | mark orange 4 | note finished
```

```python title="rebuild_queue.py"
def rebuild_queue(people):
    queue = []
    for height, k in sorted(people, key=lambda p: (-p[0], p[1])):
        queue.insert(k, [height, k])
    return queue

print(rebuild_queue([[7, 0], [4, 4], [7, 1], [5, 0], [6, 1], [5, 2]]))
```

```text
[[5, 0], [7, 0], [5, 2], [6, 1], [4, 4], [7, 1]]
```

O(n²) because of `insert`. **The thought to remember:** in which order can I place things so that the later ones do not disturb the earlier ones?

### Sort, then two pointers

Many problems become short with this pair:

- **Smallest difference between any two numbers:** sort, compare only neighbours. O(n log n) instead of O(n²).
- **Children and biscuits** (LeetCode 455): each child wants at least a certain size. Sort both. Give the smallest biscuit that is enough.
- **Boats for two people** (LeetCode 881): sort. The heaviest one goes with the lightest one, if both fit. Otherwise alone. Why the lightest, and not the heaviest that still fits? Exchange again: suppose that in the best plan the heaviest H goes with X, and the lightest L with Y. Swap X and L. H with L fits, because L is at most as heavy as X. X with Y fits, because Y is at most as heavy as H, and H with X did fit. So it costs nothing.

```python title="boats.py"
def boats(weights, limit):
    weights = sorted(weights)
    light, heavy = 0, len(weights) - 1
    count = 0
    while light <= heavy:
        if weights[light] + weights[heavy] <= limit:
            light += 1
        heavy -= 1
        count += 1
    return count

print(boats([3, 2, 2, 1], 3), boats([3, 5, 3, 4], 5))
```

```text
3 4
```

If not even the lightest one fits with the heaviest one, nobody does. So the heaviest one must go alone.

**As many teams of three as possible.** In a team, the largest and the smallest value may differ by at most d. Sort, and look at the smallest one. If it does not fit with the next two, it fits with nobody: leave out only this one, and go on. If it fits, take the three.

### Where do we meet?

> Friends live along a street, at the places 1, 2, 6, 9 and 10. Where should they meet, so that they walk as little as possible **altogether**? (On LeetCode: 462, 296. Medium and Hard.)

The average would be 5.6. But try it with small steps. Suppose the meeting point is 5, and we move it to 6. The two on the left must walk 1 further each. The three on the right save 1 each. So moving is worth it, **as long as more people are on that side**. It stops being worth it where both sides are equally strong: at the **median**, the middle one in the sorted list.

```algo
title Move the meeting point
grid _ A B _ _ _ C _ _ D E
cols 0 1 2 3 4 5 6 7 8 9 10
names friends
step The meeting point is 5. Altogether: 4 + 3 + 1 + 4 + 5 = 17. | mark orange 0:5; blue 0:1,0:2,0:6,0:9,0:10
step One step to the right: A and B walk 1 more each, C, D and E save 1 each. 17 + 2 - 3 = 16. | mark orange 0:6; blue 0:1,0:2; green 0:9,0:10
step Another step: now A, B and C walk more, only D and E save. 16 + 3 - 2 = 17. Worse. | mark red 0:7; blue 0:1,0:2,0:6; green 0:9,0:10 | note the best place is the middle one, 6
```

How far away somebody lives does not matter at all: if E moves to 1,000, the best place stays 6. With an even number of people, every place between the two middle ones is equally good. In a city with streets like a chessboard, solve x and y separately: the median of all x, and the median of all y. (The **average** is the answer to another question: the smallest sum of the **squares** of the distances.)

"Make all values equal, one move changes one value by 1" is the same question, only in other words.

**The signal:** "everybody moves to one place", "make all equal", the smallest **sum** of ways.

## Worked example

**Problem: Common free time.** Several people have their meetings. When are **all** of them free, between the first and the last meeting? `[[[1, 2], [5, 6]], [[1, 3]], [[4, 10]]]` gives `[[3, 4]]`. (On LeetCode: 759, Employee Free Time. Hard.)

1. **Clarify:** does it matter who has the meeting? No. Free means that **nobody** has one.
2. So throw all into one pot: `[1,2], [1,3], [4,10], [5,6]`.
3. **Signal:** ranges, gaps. Sort by the beginning, and merge: `[1,3], [4,10]`. The gaps between them are the answer: `[3,4]`.
4. You don't even need to build the merged list. It is enough to remember how far everything is occupied until now:

```python title="common_free.py"
def common_free(people):
    free = []
    busy_until = None
    everything = []
    for meetings in people:
        everything += meetings           # one common list
    for begin, end in sorted(everything):
        if busy_until is not None and begin > busy_until:
            free.append([busy_until, begin])
        busy_until = end if busy_until is None else max(busy_until, end)
    return free

print(common_free([[[1, 2], [5, 6]], [[1, 3]], [[4, 10]]]))
```

```text
[[3, 4]]
```

5. **Edges:** no meetings at all: an empty list. One lies inside another: `max`. They touch, 3 and 3: no gap, because of `>`.
6. **Cost:** O(n log n). Each person's list is already sorted, so merging with a heap would be O(n log people). Say it, but don't build it unless asked.

It is marked as "hard". With the right order, it is ten lines.

## For the second visit

Two more uses of the sweep line, each with its program in another lesson, and a small question about rectangles:

- **The area covered by overlapping rectangles:** the line stops at every left and right side. In between, the area is the width of the strip times the covered height. Simple with O(n²), quick with a [segment tree](/programming/dsa/41b-segment-trees-advanced/#the-area-of-overlapping-rectangles).
- **The two closest points:** let the line go by x. Throw away points that lie further than d behind it, and compare each new point only with those that are at most d above or below. There are never more than about 8 of them. The [divide and conquer version](/programming/dsa/39b-geometry/#the-two-closest-points) uses the same argument.
- **Do two rectangles overlap?** They overlap if their x ranges overlap **and** their y ranges overlap. The common area is `(min of the right ends - max of the left ends)` times the same for the heights, or 0 if one of them is not positive.

### One move raises all but one

> One move adds 1 to **all numbers except one**. How few moves make all numbers equal? `[1, 2, 3, 9]`: 11. (On LeetCode: 453, Minimum Moves to Equal Array Elements. Medium.)

Only the **differences** count. And for them, "all others go up by 1" is the same as "this one goes down by 1". So each number is lowered to the smallest one: sum - n · minimum = 15 - 4 · 1 = 11. Compare it with the meeting point: there, one move changes one number, up **or** down, and the median is best. Here it can only go down, so the minimum is the goal.

### Side by side

At the [meeting point](#where-do-we-meet), all people wanted to go to the same place. Now they do not want to meet at one point, but to stand next to each other: at p, p + 1, p + 2, and so on. In sorted order, person i goes to `p + i`. The distance is `|a[i] - (p + i)|`, and this is the same as `|(a[i] - i) - p|`. So **subtract its number from each place**, and it is the old question again.

> A row of 0 and 1. One move exchanges two neighbours. How few moves bring k ones side by side? (On LeetCode: 1703. Hard.)

The best k ones are neighbours in the list of ones, so go through all windows of k. In each, the median is the middle one, and prefix sums give the total of the distances in O(1): on the right "sum minus median", on the left "median minus sum". For `[1, 0, 0, 0, 1, 1]` and k = 3:

| | | |
| --- | --- | --- |
| `ones` | 0 4 5 | the places of the ones |
| `a` | 0 3 3 | each minus its number: 0 - 0, 4 - 1, 5 - 2 |
| `before` | 0 0 3 6 | prefix sums of `a` |
| the middle one | `a[1]` = 3 | all three want to go there |
| `left` | 3 · 1 - (0 - 0) = 3 | one person on the left, at 0 instead of 3 |
| `right` | (6 - 0) - 3 · 2 = 0 | the two from the middle on are at 3 already |

Together 3 moves.

```python title="side_by_side.py"
from itertools import accumulate

def shortest_total(places):
    middle = sorted(places)[len(places) // 2]
    return sum(abs(x - middle) for x in places)

def side_by_side(row, k):
    ones = [p for p, x in enumerate(row) if x == 1]
    a = [p - i for i, p in enumerate(ones)]                # never falls, so it is sorted
    before = [0] + list(accumulate(a))
    best = float("inf")
    for l in range(len(a) - k + 1):
        m, r = l + k // 2, l + k                           # the middle one, and the end
        left = a[m] * (m - l) - (before[m] - before[l])
        right = (before[r] - before[m]) - a[m] * (r - m)
        best = min(best, left + right)
    return best

print(shortest_total([1, 2, 6, 9, 10]), side_by_side([1, 0, 0, 1, 0, 1], 2), side_by_side([1, 0, 0, 0, 1, 1], 3))
```

```text
16 1 3
```

## Demo lab

1. Solve `merge_ranges`, `rooms_needed` and `fewest_removed` with the judge.
2. In `fewest_removed`, sort by the beginning and look at the example which the judge shows you. Draw it.
3. Calculate the real time of disturbance: alerts from 120 to 140, 135 to 160 and 155 to 180 (minutes after midnight). First add them up, then merge them.

<details>
<summary>Solution for step 3</summary>

```python title="downtime.py"
from solutions.merge_ranges import merge_ranges

alerts = [[120, 140], [135, 160], [155, 180]]
print(sum(end - begin for begin, end in alerts))
print(sum(end - begin for begin, end in merge_ranges(alerts)))
```

```text
70
60
```

Save it in `labs/programming/dsa`, next to `judge.py`. The first line takes the function from the directory `solutions`.

</details>

## Exercises

**Recall**

1. When do two ranges overlap, if touching does not count?
2. Why does the merged end need `max`?
3. By what do you sort if you want to keep as many meetings as possible in one room?

**Apply**

4. **Medium: Insert.** `python3 judge.py insert_range`.
5. **Medium: Largest number.** `python3 judge.py largest_number`.
6. Balloons hang on a wall, each covers the range `[begin, end]`. An arrow at place x bursts all that contain x, the borders too. How few arrows are enough? `[[10, 16], [2, 8], [1, 6], [7, 12]]` gives 2. (On LeetCode: 452. Medium.)

**Troubleshoot**

7. `merge_ranges` returns `[[1, 3]]` for `[[1, 9], [2, 3]]`. Which word is missing?
8. `rooms_needed([[5, 8], [1, 5]])` returns 2 in the version of a colleague. They sort only by time: `key=lambda m: m[0]`. Explain.
9. After calling `merge_ranges(data)`, a program finds that the lists in `data` have changed. In our version this does not happen. Which line would cause it?

**Design**

10. A calendar must answer thousands of times a day: "Is 14:00 to 15:00 still free?", and new meetings are added all the time. Which structure?
11. You sort 10 million records by a key which is expensive to calculate (one millisecond). How often is the key calculated with `key=`? And with `cmp_to_key`?
12. A cloud bill: machines run from a begin to an end time, with 1 to 64 cores each. What was the highest number of cores at the same time?

<details>
<summary>Solutions</summary>

1. `a.begin < b.end and b.begin < a.end`.
2. The next one may lie entirely inside the last one.
3. By the end.
4. See [Insert one range](#insert-one-range).
5. See [An order of your own](#an-order-of-your-own).
6. Sort by the end. Shoot at the end of the first one: as far right as possible, without missing it. All that begin at or before it burst as well:

   ```python title="arrows.py"
   def arrows(balloons):
       count = 0
       last = float("-inf")
       for begin, end in sorted(balloons, key=lambda b: b[1]):
           if begin > last:
               count += 1
               last = end
       return count

   print(arrows([[10, 16], [2, 8], [1, 6], [7, 12]]))
   ```

   ```text
   2
   ```

   It is the same as "keep as many as possible", only with `>` instead of `>=`.

7. `max`.
8. The key looks only at the time. `sort` is stable, so equal times stay as they came. There, the +1 of one meeting could stand before the -1 of the other. The pair sorts -1 first.
9. `result.append(r)` with the original list, and then `result[-1][1] = ...`: this changes the caller's data. We build a new list, `[begin, end]`.
10. A sorted list with binary search: find the place in O(log n), and compare only the two neighbours. Inserting moves the others, which is fine up to some 100,000 entries. Beyond that, a balanced tree (lesson 24), or an index in the database.
11. With `key=` once per element: 10 million times. Python stores the results. With `cmp_to_key`, for each comparison twice: about 23 comparisons per element, more than 400 million times. So use `key` whenever it is possible.
12. A sweep line: `(begin, +cores)`, `(end, -cores)`. Sort, add up, and remember the maximum.

</details>

## Break-fix scenario

Time limit: 10 minutes. The booking program of a hotel chooses as many bookings as possible for one room. For three short ones it works. For `[[1, 100], [2, 3], [4, 5]]`, it wants to refuse two bookings, although one is enough.

```python title="broken.py"
def fewest_removed(ranges):
    kept = 0
    free_from = float("-inf")
    for begin, end in sorted(ranges):
        if begin >= free_from:
            kept += 1
            free_from = end
    return len(ranges) - kept
```

Test it with `python3 judge.py fewest_removed broken/19.py`. Which booking does the program take first, and why is that a bad idea?

<details>
<summary>Solution</summary>

It takes the one that **begins** first, 1 to 100, and blocks the room for all others. `key=lambda r: r[1]` sorts by the end.

There is a second repair. Keep sorting by the beginning, but if two overlap, throw out the one that ends **later**: `free_from = min(free_from, end)`, without counting it as kept. Both are correct. Whoever finds the second one has understood why the end is what counts.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? `[3, 7]` and `[7, 9]` are meetings. Do they disturb each other?
- Yes
+ No, they only touch
! For meetings. For hotel nights or numbers it may be different, so ask.

? What does `sorted(points, key=lambda p: (-p[1], p[0]))` do?
+ Second value downwards, then first value upwards
- First value downwards, then second value upwards
- It sorts by the difference

? Merge `[1, 4]` and `[2, 3]`. What is the end of the result? Type the number.
= 4
! max(4, 3).

? Meetings `[1, 4]`, `[2, 5]`, `[3, 6]`, `[6, 8]`. How many rooms are needed? Type the number.
= 3

? By what do you sort when merging?
+ By the beginning
- By the end
- By the length

? One room, as many meetings as possible. Which do you take first?
- The shortest
- The one that begins first
+ The one that ends first

? In the sweep line, a meeting ends at 5 and another one begins at 5. What must come first if touching is allowed?
+ The end (-1)
- The beginning (+1)
- It does not matter

? `[9, 91]`: which is the largest number that you can write with them? Type it.
= 991

? How often is the function for `key=` called for n elements?
+ n times
- About n log n times
- n² times

? Why does sorting help to find the smallest difference of two numbers?
+ The two closest ones are neighbours after sorting
- The smallest number is then in front
- Because the differences are sorted as well
```

## Common mistakes

- **Forgetting `max` when merging.**
- **Not asking whether touching counts.**
- **Sorting by the beginning when the end is needed.**
- **Losing the original positions.** Sort pairs, or `sorted(range(n), key=lambda i: a[i])`.
- **A comparison that contradicts itself.** Test it with three values.
- **Changing the caller's lists.**

## In production

- **Times of disturbance** are merged before they are added. Otherwise the percentage is wrong.
- **Firewalls and networks:** address blocks are ranges. Tools merge them so that the lists stay short.
- **PostgreSQL** has types for ranges (`tstzrange`), the overlap operator `&&`, and can forbid double bookings itself, with an `EXCLUDE` constraint. This is safer than a check in the program, because two requests may come at the same time.
- **Highest load at the same time** decides about sizes and licences: that is the sweep line.

## The same idea in other languages

- **[Go](/programming/go/05-slices/):** `slices.SortFunc(a, func(x, y T) int {...})` with `cmp.Compare`. Always a comparison, not a key.
- **[Rust](/programming/rust/16-collections/):** `sort_by_key(|r| r.1)`, or `sort_by(|a, b| ...)`. For downwards, `Reverse(x)`.
- **Java:** `Comparator.comparingInt(...).thenComparing(...)`. Never write `a - b` as a comparison: it overflows for large numbers.
- **SQL:** `ORDER BY points DESC, name` is exactly our pair.

## Oral questions

1. *When does sorting first help?* Strong answer: neighbours instead of all pairs, groups, two pointers, time; loses positions. ([Mental model](#mental-model))
2. *Merge ranges. Which mistake is typical?* Strong answer: sort by beginning, compare with the last end, `max`. ([Merge ranges](#merge-ranges))
3. *How many rooms are needed, and why?* Strong answer: most at the same time, moments with +1 and -1, order when equal. ([How many rooms](#how-many-rooms))
4. *Why does "ends first" give the most meetings?* Strong answer: exchange argument. ([By the beginning or by the end](#by-the-beginning-or-by-the-end))
5. *How do you write your own order, and what must it fulfil?* Strong answer: negative, 0, positive; no contradictions; prefer keys because of the cost. ([An order of your own](#an-order-of-your-own))

## Cheat sheet

| Task | Code |
| --- | --- |
| Several properties | `key=lambda p: (-p.points, p.name)` |
| Positions instead of values | `sorted(range(n), key=lambda i: a[i])` |
| Overlap | `a0 < b1 and b0 < a1` |
| Merge | Sort by beginning, `last[1] = max(last[1], end)` |
| At the same time | `(begin, +1)`, `(end, -1)`, sort, add up, maximum |
| As many as possible | Sort by end, take if `begin >= free_from` |
| Gaps | `begin > busy_until` |
| Own comparison | `cmp_to_key`, -1 means "a first" |
| Smallest difference | Sort, compare neighbours |

## Primary sources

- [Python: Sorting techniques](https://docs.python.org/3/howto/sorting.html)
- [Python: `functools.cmp_to_key`](https://docs.python.org/3/library/functools.html#functools.cmp_to_key)
- [PostgreSQL: range types](https://www.postgresql.org/docs/current/rangetypes.html)

```next
You search by halving, and you bring order into things before you begin. The second toolbox is full.
On the wall of the café hangs a new sign: the family tree of the owners, five generations. "Who is the oldest one without children?" asks the guest. "And how many generations are there?" Lena begins at the top, and at the first branch she stops. Left or right first?
/programming/dsa/20-binary-trees/ | Binary trees
```
