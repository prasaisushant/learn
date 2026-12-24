---
title: Prefix sums
description: Answer the sum of any range in one step, count pieces with a given sum although values are negative, and make many changes to ranges at once.
sidebar:
  label: Prefix sums
  order: 10
---

*Tested with Python 3.14.6. Time: about 115 minutes with the lab.*

```story
Mira asks for sums all day. "From the 3rd to the 17th? From the 5th to the 9th? From the 1st to the 30th?" Each time, Lena adds up again.
The guest from table 7 puts her taxi receipt on the table. The meter showed 12.40 when she passed the bridge and 19.90 when she passed the station. "What did the way from the bridge to the station cost?" she asks. "Did you have to look at each kilometre?"
```

```guess
? You write down once how much was sold **up to** each day. How many calculations do you need then for the sum of any span of days?
- As many as there are days in the span
- About log n
+ One subtraction
! Everything up to the end, minus everything up to the start. It is the taxi meter. After one walk through the list, each question costs a single step.
```

## The basics first

### The meter that only counts on

Beside the list, keep a second one that holds **the sum of everything before each position**:

```algo
title numbers above, the meter below
grid 3 1 4 1 5 _ / 0 3 4 8 9 14
cols 0 1 2 3 4 5
names value before
step before[0] is 0: before the first value, nothing has been added. | mark blue 1:0
step before[1] = 3. before[2] = 3 + 1 = 4. Each one is the last one plus one value. | mark blue 1:1,1:2; green 0:0,0:1
step before[5] = 14 is the sum of all five values. The meter has one place more than the list. | mark blue 1:5; green 0:0-0:4
step Sum of positions 1 to 3: everything before 4, minus everything before 1. | mark orange 1:1,1:4; green 0:1-0:3
step 9 - 3 = 6. Check: 1 + 4 + 1 = 6. | mark orange 1:1,1:4; green 0:1-0:3 | note 9 - 3 = 6
```

As two functions:

```python title="meter.py"
def build(numbers):
    before = [0]
    for x in numbers:
        before.append(before[-1] + x)     # the last reading plus one value
    return before

def between(before, i, j):
    return before[j + 1] - before[i]

before = build([3, 1, 4, 1, 5])
print(before)
print(between(before, 1, 3))
```

```text
[0, 3, 4, 8, 9, 14]
6
```

The list `before` has to be handed to `between` every time. A **class** keeps it for you. LeetCode asks for this form, and so does the judge:

```python title="RangeSum.py"
class RangeSum:
    def __init__(self, numbers):
        self.before = [0]
        for x in numbers:
            self.before.append(self.before[-1] + x)

    def between(self, i, j):
        return self.before[j + 1] - self.before[i]

r = RangeSum([3, 1, 4, 1, 5])
print(r.between(1, 3), r.between(0, 4), r.between(2, 2))
```

```text
6 14 4
```

(On LeetCode: 303, Range Sum Query, Immutable. Easy.)

What is new in it, if this is your first class:

- `RangeSum([3, 1, 4, 1, 5])` creates an **object** and calls `__init__` with the list. `__init__` does the work of `build`.
- `self` is this object. `self.before` is a variable that the object keeps for later.
- `r.between(1, 3)` calls `between` with `self = r`, `i = 1` and `j = 3`. You never write the `self` when you call it.

For a class, `python3 judge.py new RangeSum` writes only the line with `class` and the text of the problem. You write `__init__` and `between` yourself.
- Building costs O(n) once, and O(n) memory.
- Each question costs O(1), no matter how long the range is.

The list of these sums is called the **prefix sum**. A prefix is a beginning. The rule to remember: **`before[k]` is the sum of the first k values.** Then the sum from i up to, but not including, end is `before[end] - before[i]`, just as with a slice `[i:end]`.

### Why the extra zero?

Many books store the sum **including** position i. Then the range from 0 needs a special case, because there is nothing in front of it. With the zero at the front, there is no special case. Use it always, and you save yourself the most frequent mistake of this topic.

Python has it ready: `list(itertools.accumulate(numbers, initial=0))`.

:::tip[First visit?]
Learn `before` with the zero, and the subtraction. Then study "How many pieces have the sum k", slowly. It is the most important combination of two ideas in this stage. The sections up to "Many changes at once" belong to it. All that stands under "For the second visit" is for a month later: the median, the random numbers, the weights.
:::

## Why this matters

A dashboard showed the costs of the cloud for any span of days that the user marked with the mouse. For each movement of the mouse, the server added up up to 1,000 days for each of 4,000 projects. Four million additions, twenty times per second, for each user. The page was called "the heater".

Somebody added one more column to the table: the sum up to this day. Then each question was "row of the last day minus row before the first day". The load disappeared. The counters in Prometheus follow the same idea: a counter only counts on, and the **difference** of two moments says what happened in between.

## Objectives

After this page you can:

- build prefix sums and answer questions about ranges in O(1)
- count the pieces with a given sum, also with negative values
- turn "as many zeros as ones" into a question about sums
- use products, maxima and counts from the left and from the right
- change many ranges at once with a difference array
- say when prefix sums do not fit, and what you use then

## Prerequisites

- [Hash tables](/programming/dsa/06-hash-tables/): the partner pattern
- [Sliding window](/programming/dsa/09-sliding-window/): why negative values are a problem

## Mental model

```mermaid
flowchart LR
  A["values<br/>3 1 4 1 5"] -->|"add up as you walk"| B["before<br/>0 3 4 8 9 14"]
  B -->|"difference of neighbours"| A
  B --> Q["sum of a range =<br/>before[end] - before[start]"]
```

The two lists hold the same information in two forms. In one of them, asking for a **range** is cheap. In the other, changing a **range** is cheap (you will see this at the end). Choose the form that makes the frequent thing cheap.

## In depth

### How many pieces have the sum k?

> Return how many pieces of the list have exactly the sum `goal`. Values may be negative. `[1, 2, 3]`, goal 3: two, namely `[1, 2]` and `[3]`. (On LeetCode: 560, Subarray Sum Equals K. Medium. Asked very often.)

The sliding window fails, because values may be negative. All pairs of start and end would be O(n²), even with prefix sums. Now combine two ideas.

A piece from i to end has the sum `before[end] - before[i]`. It should be `goal`. Rewrite it:

> before[i] = before[end] - goal

Stand at `end`. You know `before[end]`, it is your meter now. So you ask: **"How often did my meter show `now - goal` earlier?"** That is the question about the partner from Two Sum, with a count in place of a position:

```algo
title goal = 3: how often did the meter show now - 3?
array 1 2 3 -3 3
row now: 0
row seen: 0:1
step Before the first value, the meter shows 0. This counts as seen once! | row seen: 0:1
step +1: now 1. Was -2 seen? No. | at x=0 | mark blue 0 | row now: 1 | row seen: 0:1 1:1
step +2: now 3. Was 0 seen? Yes, once. The piece [1, 2] is found. | at x=1 | mark green 0,1 | row now: 3 | row seen: 0:1 1:1 3:1 | note total 1
step +3: now 6. Was 3 seen? Yes, once. The piece [3]. | at x=2 | mark green 2 | row now: 6 | row seen: 0:1 1:1 3:1 6:1 | note total 2
step -3: now 3. Was 0 seen? Yes: [1, 2, 3, -3]. The 3 has now been seen twice. | at x=3 | mark green 0-3 | row now: 3 | row seen: 0:1 1:1 3:2 6:1 | note total 3
step +3: now 6. Was 3 seen? Twice! Two pieces at once: [3, -3, 3] and [3]. | at x=4 | mark green 2-4 | row now: 6 | row seen: 0:1 1:1 3:2 6:2 | note total 5
```

```python title="count_sums.py"
def count_sums(numbers, goal):
    seen = {0: 1}
    now = total = 0
    for x in numbers:
        now += x
        total += seen.get(now - goal, 0)
        seen[now] = seen.get(now, 0) + 1
    return total

print(count_sums([1, 2, 3], 3), count_sums([1, 2, 3, -3, 3], 3))
```

```text
2 5
```

O(n) time, O(n) memory, and negative values are no problem. Three details decide whether it is right:

1. **`{0: 1}` at the start.** It stands for "before the first value". Without it, all pieces that begin at position 0 are missing.
2. **Ask first, then note.** As with Two Sum. Otherwise, for goal 0, each position finds itself.
3. **Count, do not only remember.** The same meter reading can occur several times.

:::note[In layman's terms]
You walk along a road, and your phone shows the height. You want to know how often you have been exactly 3 metres lower than now. You do not have to remember the way. You only need a list of how often you were at each height.
:::

### Turn zeros into minus ones

> A list holds only 0 and 1. Return the length of the longest piece with as many zeros as ones. (On LeetCode: 525, Contiguous Array. Medium.)

Count a 1 as +1 and a 0 as -1. Then "as many" means: **the sum is 0**. And a sum of 0 means that the meter shows the same value at the start and at the end. For the longest piece, remember the **first** position of each reading:

```algo
title Up for a 1, down for a 0
grid 0 0 1 1 0 _ / 0 _ _ _ _ _
cols 0 1 2 3 4 5
names day before
row first:
step The meter begins at 0. Reading 0 was first seen before position 0. | mark blue 1:0 | row first: 0:0
step Two zeros: down to -1, then to -2. Both readings are new, so note where. | set 1:1=-1 1:2=-2 | mark blue 1:1,1:2 | row first: 0:0 -1:1 -2:2
step A 1: up to -1. This reading is known from place 1. What lies between is balanced: length 3 - 1 = 2. | set 1:3=-1 | mark green 1:1,1:3,0:1,0:2
step Another 1: up to 0. Known from place 0. Length 4 - 0 = 4. | set 1:4=0 | mark green 1:0,1:4,0:0-0:3
step A 0: down to -1. Known from place 1. Length 5 - 1 = 4. Not better. | set 1:5=-1 | mark gray 1:1,1:5 | note 4
```

```python title="longest_balance.py"
def longest_balance(days):
    first = {0: 0}
    now = best = 0
    for i, day in enumerate(days, start=1):
        now += 1 if day == 1 else -1
        if now in first:
            best = max(best, i - first[now])
        else:
            first[now] = i
    return best

print(longest_balance([0, 0, 1, 1, 0]))
```

```text
4
```

The positions here count "how many values were read", so `first = {0: 0}`, and the length is a simple difference. Note `else`: never overwrite the first position, because an earlier start gives a longer piece.

The same trick solves "a sum that can be divided by k": two readings with the **same remainder** differ by a multiple of k. So put `now % k` into the table (LeetCode 974, and 523). The question is always: **what must be equal or known about two readings, so that the piece between them is good?**

(More of these readings, for medians and for values that occur a certain number of times, wait [at the end of the page](#more-readings-for-the-table).)

### From the left and from the right

> Return for each position the product of all **other** values, without division. `[1, 2, 3, 4]` gives `[24, 12, 8, 6]`. (On LeetCode: 238, Product of Array Except Self. Medium.)

Everything except me = everything to my left × everything to my right. One walk from each side:

```python title="product_of_others.py"
def product_of_others(numbers):
    n = len(numbers)
    result = [1] * n
    left = 1
    for i in range(n):
        result[i] = left           # product of everything before i
        left *= numbers[i]
    right = 1
    for i in range(n - 1, -1, -1):
        result[i] *= right         # times everything after i
        right *= numbers[i]
    return result

print(product_of_others([1, 2, 3, 4]), product_of_others([0, 5]))
```

```text
[24, 12, 8, 6] [5, 0]
```

| | 1 | 2 | 3 | 4 |
| --- | --- | --- | --- | --- |
| Product to the left | 1 | 1 | 2 | 6 |
| Product to the right | 24 | 12 | 4 | 1 |
| Together | 24 | 12 | 8 | 6 |

Why not the total product divided by each value? Because of zeros. One zero in the list, and you divide by zero.

You used this idea already in "rain" (lesson 08): the highest wall to the left and to the right. It works with sums, products, minima, maxima and counts.

But the **subtraction** works only for sums, products without zeros, counts and the XOR of lesson 38, because these can be taken back. A maximum cannot: if you know the maximum of days 1 to 9 and of days 1 to 4, you do not know the one of days 5 to 9.

### Many changes at once: the difference array

Now the other direction. You get many commands of the form "add 1 to all hours from start to end", and only at the end somebody wants to see the result. Doing it directly costs O(length) for each command.

> Each person works from hour `start` up to, but not including, hour `end`. How many people are there in each hour? (On LeetCode in similar form: 1109, Corporate Flight Bookings; 1094, Car Pooling. Medium.)

Note only the **changes**: at `start`, one person more. At `end`, one person fewer. Then walk through once and add up:

```algo
title Shifts 0-3 and 1-4: note only where something changes
grid 0 0 0 0 0 / _ _ _ _ _
cols h0 h1 h2 h3 h4
names change people
step Shift 0-3: +1 at hour 0, -1 at hour 3. | set 0:0=+1 0:3=-1 | mark blue 0:0,0:3
step Shift 1-4: +1 at hour 1, -1 at hour 4. Two notes for each shift, no matter how long it is. | set 0:1=+1 0:4=-1 | mark blue 0:1,0:4
step Now add up from the left: 1. | set 1:0=1 | mark green 1:0
step 1 + 1 = 2, then + 0 = 2. | set 1:1=2 1:2=2 | mark green 1:1,1:2
step 2 - 1 = 1, then 1 - 1 = 0. | set 1:3=1 1:4=0 | mark green 1:3,1:4 | note [1, 2, 2, 1, 0]
```

```python title="busiest_hour.py"
def busiest_hour(shifts, hours):
    change = [0] * (hours + 1)
    for start, end in shifts:
        change[start] += 1
        change[end] -= 1
    people = []
    now = 0
    for hour in range(hours):
        now += change[hour]
        people.append(now)
    return people

print(busiest_hour([(0, 3), (1, 4)], 5))
```

```text
[1, 2, 2, 1, 0]
```

`hours + 1` places, because `end` may be equal to `hours`. O(1) for each command, O(n) at the end. If the hours are huge numbers (times in seconds), use a dictionary for the changes, and walk through its sorted keys.

**What if each command adds something that grows?** For example "add 1, 2, 3 to the places 2, 3, 4". Then the note "from here on +1" is not enough, because the amount itself changes. But write down the differences of the wanted result: 1, 1, 1, and then -3, to come down again. **The differences are constant on a range.** And for constant values on a range you already have a tool: the difference array. So note the differences of the differences, and add up **twice**:

```algo
title Add 1, 2, 3 to the places 2, 3 and 4
grid 0 0 1 0 0 -4 3 / _ _ _ _ _ _ _ / _ _ _ _ _ _ _
cols 0 1 2 3 4 5 6
names notes once twice
step Three notes for one ramp of length 3: +1 at its start, -(3 + 1) one place behind its end, +3 one place later. | mark blue 0:2; red 0:5; green 0:6
step Add up once: this is by how much the result changes from place to place. | set 1:0=0 1:1=0 1:2=1 1:3=1 1:4=1 1:5=-3 1:6=0 | mark blue 1:2-1:4; red 1:5
step Add up again: the ramp. Behind it, everything is 0 again. | set 2:0=0 2:1=0 2:2=1 2:3=2 2:4=3 2:5=0 2:6=0 | mark green 2:2-2:4 | note each ramp costs three notes, however long it is
```

```python title="ramps.py"
from itertools import accumulate

def ramps(n, orders):                       # [start, length]: add 1, 2, ..., length from start on
    notes = [0] * (n + 2)
    for start, length in orders:
        notes[start] += 1
        notes[start + length] -= length + 1
        notes[start + length + 1] += length
    return list(accumulate(accumulate(notes)))[:n]

print(ramps(7, [[2, 3], [0, 4]]))
```

```text
[1, 2, 4, 6, 3, 0, 0]
```

(`accumulate` gives the running totals of a list.) How do you find the three notes? Write the wanted result for one small example, then its differences, then the differences of these. What is not 0 are the notes. If a range begins **before** place 0, put everything that has been collected until then into the first places.

### Count places with a property

Prefix sums do not need numbers. They also answer yes-or-no questions: write a **1** at each place that has a property, and a 0 everywhere else. Then the sum of a range is "how many such places are in it?", and "is there one at all?" means: is the sum larger than 0?

> Shifts `[from, to]`, both included. Which of them could be cancelled without leaving an hour empty that is covered now?

Trying each shift would mean checking all its hours. Think in three steps, each of which you already know:

1. **How many people are there in each hour?** The difference array from above.
2. **Which hours are critical?** Those with **exactly one** person. Write a 1 there.
3. **A shift can be cancelled exactly if it contains no critical hour.** That is one subtraction in the prefix sums of these ones.

```algo
title Shifts 0-3, 2-5, 4-5
grid 1 1 2 2 2 2 / 1 1 0 0 0 0 / 1 2 2 2 2 2
cols 0 1 2 3 4 5
names people alone sum
step The people in each hour, from the difference array. | mark blue 0:0-0:5
step A 1 where exactly one person is there: hours 0 and 1. Below, the running total. | mark orange 1:0,1:1; blue 2:0-2:5
step Shift 0 to 3 contains two critical hours. It must stay. | mark red 1:0,1:1; blue 0:0-0:3
step Shift 2 to 5: 2 - 2 = 0 critical hours. It can be cancelled. | mark green 0:2-0:5
step Shift 4 to 5: also 0. (But not both of them at the same time.) | mark green 0:4-0:5
```

```python title="can_be_cancelled.py"
from itertools import accumulate

def can_be_cancelled(hours, shifts):
    change = [0] * (hours + 1)
    for a, b in shifts:
        change[a] += 1
        change[b + 1] -= 1
    people = list(accumulate(change))[:hours]
    alone = [0] + list(accumulate(1 if p == 1 else 0 for p in people))
    return [i for i, (a, b) in enumerate(shifts) if alone[b + 1] - alone[a] == 0]

print(can_be_cancelled(6, [[0, 3], [2, 5], [4, 5]]))
```

```text
[1, 2]
```

**The signal:** "which one is superfluous?", "what if exactly this one is left out?"

### Two dimensions

For a table, `before[r][c]` holds the sum of the rectangle from the top left corner to there. The sum of any rectangle needs four numbers:

> whole - top - left + corner

The corner was subtracted twice, so it is added once:

```algo
title The sum of 5, 6, 8 and 9
grid 1 2 3 / 4 5 6 / 7 8 9
step We want the green part. | mark green 1:1-2:2
step The whole, from the top left corner to the 9: 45. That is too much. | mark blue 0:0-2:2
step Take away the top, all rows above: 1 + 2 + 3 = 6. | mark red 0:0-0:2; green 1:1-2:2
step Take away the left, all columns before: 1 + 4 + 7 = 12. | mark red 0:0,1:0,2:0; green 1:1-2:2
step The 1 in the corner was in both, so it is gone twice. Put it back once. | mark orange 0:0; green 1:1-2:2 | note 45 - 6 - 12 + 1 = 28
```

The table itself is built with the same thought, the other way round. The rectangle that ends at a cell is **own cell + area above + area to the left - the part that both of them hold**. For the 5: 5 + (1 + 2) + (1 + 4) - 1 = 12, and indeed 1 + 2 + 4 + 5 = 12. So `before` gets a row and a column of zeros in front, as in one dimension:

```python title="table_sum.py"
def prepare(table):
    rows, cols = len(table), len(table[0])
    before = [[0] * (cols + 1) for _ in range(rows + 1)]
    for r in range(rows):
        for c in range(cols):
            before[r + 1][c + 1] = table[r][c] + before[r][c + 1] + before[r + 1][c] - before[r][c]
    return before

def area(before, r1, c1, r2, c2):
    """Sum from row r1, column c1 to row r2, column c2, all included."""
    return before[r2 + 1][c2 + 1] - before[r1][c2 + 1] - before[r2 + 1][c1] + before[r1][c1]

before = prepare([[1, 2, 3], [4, 5, 6], [7, 8, 9]])
print(area(before, 1, 1, 2, 2), area(before, 0, 0, 2, 2))
```

```text
28 45
```

Check the first one: 5 + 6 + 8 + 9 = 28. (On LeetCode: 304, Range Sum Query 2D. Medium.)

**From a table to a list.** Many problems about rectangles are a list problem in disguise. Fix the top and the bottom row. Then a rectangle between them is only a piece "from column a to column b", and each column is one number: its sum between the two rows.

> How many rectangles in the table have the sum k? (On LeetCode: 1074, Number of Submatrices That Sum to Target. Hard.)

```algo
title Top row 0, bottom row 0, then 1
grid 1 2 -1 / 0 1 3 / _ _ _
names row_0 row_1 columns
step Top = 0, bottom = 0. The column sums are the row itself. How many pieces of 1 2 -1 have the sum k? That is count_sums from above. | set 2:0=1 2:1=2 2:2=-1 | mark blue 0:0-0:2; green 2:0-2:2
step Bottom = 1. Add the new row to the column sums. The old work is not lost. | set 2:0=1 2:1=3 2:2=2 | mark blue 0:0-1:2; green 2:0-2:2
step One piece of this list is a rectangle of the table: 3 2 is the block with 2 -1 1 3. | mark orange 2:1,2:2,0:1-1:2 | note 2 - 1 + 1 + 3 = 5
```

```python title="count_rectangles.py"
def count_rectangles(table, k):
    found = 0
    for top in range(len(table)):
        columns = [0] * len(table[0])
        for row in table[top:]:                          # the bottom row moves down
            columns = [c + x for c, x in zip(columns, row)]
            seen, total = {0: 1}, 0                      # from here on: the list problem
            for c in columns:
                total += c
                found += seen.get(total - k, 0)
                seen[total] = seen.get(total, 0) + 1
    return found

print(count_rectangles([[1, 2, -1], [0, 1, 3]], 5), count_rectangles([[0, 1, 0], [1, 1, 1], [0, 1, 0]], 0))
```

```text
1 4
```

O(rows² · columns). If there are more rows than columns, turn the table by a quarter first. **The signal:** "rectangle with ...", and you can solve the same question for a list. It works for each list problem: the greatest sum (Kadane, lesson 34), the largest sum that is at most k (LeetCode 363), the shortest one.

**The difference array in a table** works like this, too: for "add v to the whole rectangle", note +v at its top left corner, -v to the right of the top right corner, -v below the bottom left one, and +v diagonally behind the bottom right one. At the end, one walk with the formula for prefix sums. If a command runs along a diagonal, note its start and the place diagonally behind its end, and add up along the diagonal.

### When the data changes

Prefix sums have one weak point. If one value changes, all sums behind it are wrong: O(n) per change.

| | Question about a range | Change one value |
| --- | --- | --- |
| Plain list | O(n) | O(1) |
| Prefix sums | O(1) | O(n) |
| Fenwick tree, segment tree (lesson 41) | O(log n) | O(log n) |

(There is a simple step in between: cut the list into blocks of about √n values, and store one sum per block. A question takes the whole blocks in the middle and single values at both ends, O(√n). A change touches one value and one block, O(1).)

So: many questions and no changes, prefix sums. Many of both, lesson 41.

## Worked example

**Problem: Balance point.** Return the first position where the sum of everything to the left equals the sum of everything to the right, or -1. `[1, 7, 3, 6, 5, 6]` gives 3, because 1 + 7 + 3 = 5 + 6. (On LeetCode: 724, Find Pivot Index. Easy.)

1. **Simple:** for each position, add up both sides: O(n²).
2. **Waste:** the left sum of the next position is the old one plus one value.
3. **And the right side?** right = total - left - own value. So no second list is needed.
4. **Edges:** for position 0, the left side is empty, and its sum is 0. `[2, -2, 7]`: position 2? Left is 0, right is 0: yes.

```python title="balance_point.py"
def balance_point(numbers):
    total = sum(numbers)
    left = 0
    for i, x in enumerate(numbers):
        if left == total - left - x:
            return i
        left += x
    return -1

print(balance_point([1, 7, 3, 6, 5, 6]), balance_point([2, -2, 7]), balance_point([1, 2]))
```

```text
3 2 -1
```

5. **What did we learn?** Often you do not need the whole list of prefix sums. If you walk from left to right anyway, **one running number** is enough. Build the list only if somebody asks for ranges in any order.

## For the second visit

### More readings for the table

The plus and minus ones from [above](#turn-zeros-into-minus-ones) can do more.

**A warning first.** In a list with other values, too, the ones that are neither + nor - count 0. "As many 3s as 7s" then also holds for a piece without any 3 or 7. If both must occur, subtract those pieces: a stretch of g places without a 3 or 7 contains g(g + 1)/2 of them.

**The same trick finds a median.** The median (the middle value after sorting) of a piece looks as if you had to sort each piece. But turn the question round: "Is the median **at least x**?" Write +1 for each value that is at least x, and -1 for each smaller one. If the sum of a piece is greater than 0, then more than half of its values are at least x, so its middle one is, too:

```algo
title Is the median of 3 1 4 1 5 at least 3? And at least 4?
grid 3 1 4 1 5 / 1 -1 1 -1 1
names value sign
step Guess x = 3: 3, 4 and 5 are at least 3, so +1. The two ones get -1. | mark green 1:0,1:2,1:4; red 1:1,1:3
step The sum is 1, greater than 0. So the median is at least 3. (Sorted: 1 1 3 4 5.) | mark green 0:0,0:2,0:4
step Guess x = 4: now the 3 gets -1, too. The sum is -1. So no. | set 1:0=-1 | mark green 1:2,1:4; red 1:0,1:1,1:3 | note the median is 3
```

So the question "is there a piece whose median is at least x?" becomes "is there a piece with a sum greater than 0?", and this you can do with prefix sums. Finding the **best** x is then a second step. It needs the search over the answer, so this problem waits for you in [lesson 17](/programming/dsa/17-search-the-answer/#the-greatest-median).

**The signal:** "median", "at least half of them", "more ... than ...". You do not need the values any more, only on which side of a border they lie.

**Two more things about the table of readings.** If the pieces must have a certain length, say between 3 and 10: an old reading enters the table only 3 steps later, and is taken out again after 10. And a reading need not be a number. "Equally many zeros and ones, **and** the number of twos divisible by 3" has the reading `(balance, twos % 3)`, a pair. Equal pairs, good piece.

**Many values at once, as one number.** 

> How many pieces are there in which **every** value occurs a multiple of 3 times? (Also: an even number of times.) `[1, 1, 1, 2, 2, 2]`: 3 pieces.

The meter would now have to show, for each value, its count modulo 3. Two equal readings mean: between them, each value came a multiple of 3 times. But a reading with 100,000 numbers is much too long as a key for a dictionary.

So give each value a **large random number**, and as the reading take only one sum: count modulo 3, times the random number, added up over all values. When a value comes in, only its own part changes. Equal readings give equal sums. And different readings give the same sum only by an incredible coincidence, because the numbers are so large.

With the numbers 500 for the 1 and 70 for the 2 (much too small, but easy to read):

| Values so far | How often modulo 3 | Reading |
| --- | --- | --- |
| nothing | 1: 0, 2: 0 | **0** |
| 1 | 1: 1, 2: 0 | 500 |
| 1 1 | 1: 2, 2: 0 | 1000 |
| 1 1 1 | 1: 0, 2: 0 | **0** |
| 1 1 1 2 | 1: 0, 2: 1 | 70 |
| 1 1 1 2 2 | 1: 0, 2: 2 | 140 |
| 1 1 1 2 2 2 | 1: 0, 2: 0 | **0** |

The reading 0 comes three times. Any two of them enclose a good piece: 3 pairs, 3 pieces.

```python title="multiples_of.py"
import random

def multiples_of(nums, m):
    number = {x: random.getrandbits(60) for x in set(nums)}
    count = dict.fromkeys(nums, 0)
    reading, result = 0, 0
    seen = {0: 1}
    for x in nums:
        reading -= count[x] * number[x]              # take the old part out
        count[x] = (count[x] + 1) % m
        reading += count[x] * number[x]              # and put the new one in
        result += seen.get(reading, 0)
        seen[reading] = seen.get(reading, 0) + 1
    return result

print(multiples_of([1, 1, 1, 2, 2, 2], 3), multiples_of([1, 2, 1, 2], 2))
```

```text
3 1
```

`random.getrandbits(60)` returns a random whole number below 2⁶⁰, about a billion billions. `dict.fromkeys(nums, 0)` makes a dictionary with all values as keys, and 0 for each.

**The signal:** "every value occurs ... times", any number of different values, all pieces. Such a short number in place of a long description is called a **fingerprint** or a hash.

### When the weight begins at 1 in every question

> Many questions l, r: what is `1 * a[l] + 2 * a[l + 1] + 3 * a[l + 2] + ...` up to place r?

The weights begin anew for each question, so they do not fit into a fixed table. But look at the fixed weights `i * a[i]`. For l = 2, they are 2, 3, 4 in place of 1, 2, 3 (if places count from 0). So each number has been counted **l - 1 times too often**, all by the same amount. And "the same amount for all" is a plain sum:

`wanted = (sum of i * a[i]) - (l - 1) * (sum of a[i])`

```algo
title a = 5 1 4 2, question l = 2, r = 3
grid 5 1 4 2 / 0 1 2 3 / _ _ 1 2
cols 0 1 2 3
names a fixed_weight wanted
step The fixed weights are the places. The table holds 2 * 4 + 3 * 2 = 14 for this piece. | mark blue 0:2,0:3,1:2,1:3
step The weights 1 and 2 are wanted. Each number was counted 1 time too often: that is l - 1. | mark blue 0:2,0:3; orange 1:2,1:3; green 2:2,2:3
step So subtract the plain sum once: 14 - 1 * (4 + 2). | mark green 2:2,2:3 | note 8
```

And at the beginning of the list? For l = 1, the fixed weights fit already: l - 1 is 0. For l = 0, they are 0, 1, 2 in place of 1, 2, 3. So each number was counted once too **few**. l - 1 is -1, and subtracting -1 times the sum adds it. The formula is right there, too.

```python title="weighted_sums.py"
from itertools import accumulate

def weighted_sums(a, questions):
    plain = [0] + list(accumulate(a))
    weighted = [0] + list(accumulate(i * x for i, x in enumerate(a)))
    return [weighted[r + 1] - weighted[l] - (l - 1) * (plain[r + 1] - plain[l]) for l, r in questions]

print(weighted_sums([5, 1, 4, 2], [(0, 3), (2, 3), (1, 1)]))
```

```text
[27, 8, 1]
```

Check the second one: 1 · 4 + 2 · 2 = 8. **The trick in general:** split a weight such as `i - l + 1` into a part with i, which goes into the table, and a part with l, which waits until the question comes.

## Demo lab

1. Solve `RangeSum` with the judge. (It is a class. The judge shows the calls if something is wrong.)
2. Solve `count_sums`. Then remove `{0: 1}`, and see which test fails.
3. Solve `busiest_hour`.
4. Use it for real data: how many of your processes were running at each moment? As an exercise, take these sessions of a server and find the largest number at the same time:

   ```python title="sessions.py"
   sessions = [("08:00", "09:30"), ("08:15", "08:45"), ("08:30", "10:00"), ("09:30", "11:00")]

   change = {}
   for start, end in sessions:
       change[start] = change.get(start, 0) + 1
       change[end] = change.get(end, 0) - 1

   now = best = 0
   for moment in sorted(change):
       now += change[moment]
       best = max(best, now)
       print(moment, now)
   print("most at the same time:", best)
   ```

   ```text
   08:00 1
   08:15 2
   08:30 3
   08:45 2
   09:30 2
   10:00 1
   11:00 0
   most at the same time: 3
   ```

5. At 09:30, one session ends and one begins. What does this program assume? When would that be wrong?

<details>
<summary>Solutions</summary>

2. The first example `[1, 1, 1]` with goal 2: the piece `[1, 1]` from position 0 is not found, and the answer is 1 in place of 2.
5. It assumes that the end is not included, so the one is gone before the other one comes. If both still count at 09:30, end times must be handled after start times at the same moment.

</details>

## Exercises

**Recall**

1. What is `before[0]`, and why does it exist?
2. How do you calculate the sum from position i to position j, both included?
3. For which operations does the subtraction trick **not** work?

**Apply**

4. **Medium: Product of others.** `python3 judge.py product_of_others`.
5. **Medium: Longest balance.** `python3 judge.py longest_balance`.
6. How many pieces have a sum that can be divided by k? `[4, 5, 0, -2, -3, 1]`, k = 5: 7. (On LeetCode: 974, Subarray Sums Divisible by K. Medium.)

**Troubleshoot**

7. `count_sums` with goal 0 gives far too large numbers. The two lines in the loop were exchanged. Explain it.
8. `between(0, j)` crashes or is wrong in the program of a colleague. Which form of the prefix sum do they use?
9. `busiest_hour` crashes with `IndexError` for a shift that ends at the last hour. What is the repair?

**Design**

10. An application must answer "how many errors between two moments" for a log with 2 billion lines. Design it.
11. Why does Prometheus store counters that only go up, and not the number per minute?
12. A picture has 4,000 × 3,000 points. A program needs the average brightness of many rectangles of different sizes. What do you do?

<details>
<summary>Solutions</summary>

1. 0, the sum of nothing. It stands for the start before the first value, so that ranges from position 0 need no special case.
2. `before[j + 1] - before[i]`.
3. For those that cannot be taken back: minimum, maximum, "and", "or", greatest common divisor. For a product, zeros are the problem.
4. See [From the left and from the right](#from-the-left-and-from-the-right).
5. See [Turn zeros into minus ones](#turn-zeros-into-minus-ones).
6. Two readings with the same remainder:

   ```python title="divisible.py"
   def divisible_pieces(numbers, k):
       seen = {0: 1}
       now = total = 0
       for x in numbers:
           now = (now + x) % k
           total += seen.get(now, 0)
           seen[now] = seen.get(now, 0) + 1
       return total

   print(divisible_pieces([4, 5, 0, -2, -3, 1], 5))
   ```

   ```text
   7
   ```

   In Python, `%` always gives a remainder from 0 to k - 1, also for negative numbers. In Go, Java and C, add k and take the remainder once more.

7. The current reading is noted before the question. For goal 0, each position finds itself, an empty piece. That is n too many.
8. The one without the zero: `sum_until[i]` includes position i. Then `sum_until[i - 1]` for i = 0 is the **last** entry in Python, a wrong value without an error message.
9. `change` needs `hours + 1` places.
10. One counter per second (or minute), and prefix sums over it. A year has 31.5 million seconds, 250 MB with 8 bytes each. A question is then one subtraction. For parts of a second at both ends, look into the log itself.
11. If a query is missed, nothing is lost: the next reading contains everything. And any span can be calculated afterwards from two readings. With numbers per minute, a missed minute is gone forever.
12. Two-dimensional prefix sums: one walk over the 12 million points, then four accesses per rectangle. In image processing, this is called an **integral image**. Early face recognition was built on it.

</details>

## Break-fix scenario

Time limit: 15 minutes. This function should count the pieces with the sum `goal`:

```python title="broken.py"
def count_sums(numbers, goal):
    seen = set()
    now = total = 0
    for x in numbers:
        now += x
        seen.add(now)
        if now - goal in seen:
            total += 1
    return total
```

Test it with `python3 judge.py count_sums broken/10.py`. There are three mistakes. For each, find a list with at most three values.

<details>
<summary>Solution</summary>

1. The start is missing: `seen` must know the 0 from the beginning. `[2]` with goal 2 gives 0 in place of 1.
2. It notes first and asks afterwards. With goal 0, each position finds itself: `[5]` with goal 0 gives 1 in place of 0.
3. A set does not know how often a reading occurred. `[0, 0, 5]` with goal 5 has three pieces (`[5]`, `[0, 5]`, `[0, 0, 5]`), but a set finds one. Use a dictionary with counts.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? `numbers = [2, 5, 1]`. Type `before`, with commas and without spaces or brackets.
= 0,2,7,8
! It begins with 0 and has one place more.

? `before = [0, 4, 9, 10, 16]`. Type the sum of positions 1 to 2, both included.
= 6
! before[3] - before[1] = 10 - 4.

? What does one question about a range cost with prefix sums?
+ O(1)
- O(log n)
- O(n)
! One subtraction. The work was done once at the start.

? Why does `count_sums` begin with `{0: 1}`?
- To avoid a `KeyError`
+ For pieces that begin at the first value
- For the goal 0 only
! Before the first value, the meter shows 0.

? The meter shows 12, and the goal is 5. For which earlier reading do you ask? Type the number.
= 7
! 12 - 7 = 5.

? Why is `count_sums` better than a sliding window here?
- It needs less memory
+ It also works with negative values
- It is easier to read
! It makes no assumption about how the sum grows.

? For the LONGEST piece, which position of a reading do you keep?
+ The first one
- The last one
- All of them
! An earlier start gives a longer piece.

? For which of these can you NOT use "everything up to the end, minus everything up to the start"?
- Sum
- Number of errors
+ Maximum
! A maximum cannot be taken back.

? In a difference array, how many places change for "add 1 to hours 3 to 8000"? Type the number.
= 2
! +1 at the start, -1 behind the end.

? One value of the list changes. What does it cost to repair the prefix sums?
- O(1)
- O(log n)
+ O(n)
! All sums behind it change. For frequent changes, see lesson 41.
```

## Common mistakes

- **Leaving out the zero at the front**, and then repairing the borders with `if`.
- **Noting before asking** in the table of readings.
- **Overwriting the first position** when the longest piece is wanted.
- **Remainders of negative numbers** in other languages.
- **Building a list when one running number is enough.**

## In production

- **Counters in Prometheus** are prefix sums over time. `increase()` is the subtraction. After a restart, the counter begins at 0 again, and Prometheus takes care of this.
- **Billing by meters:** power, water and traffic are stored as readings, not as consumption.
- **Databases:** `SUM(x) OVER (ORDER BY day)` calculates prefix sums.
- **Calendars and capacity:** "how many are there at the same time" is a difference array. Lesson 19 comes back to it.

## The same idea in other languages

- **[Python](/programming/python/12-generators/):** `itertools.accumulate(a, initial=0)`.
- **[Go](/programming/go/05-slices/):** a loop over a slice with `make([]int, len(a)+1)`. Use `int64` thinking: sums can become large.
- **[Rust](/programming/rust/20-iterators/):** `scan` on an iterator.
- **C++:** `std::partial_sum`. In languages with `int` of 32 bits, 200,000 values of up to a billion overflow. Use 64 bits.

## Oral questions

1. *How do you answer many questions about sums of ranges?* Strong answer: prefix sums with a zero, O(n) once, O(1) each, and what happens with changes. ([The meter](#the-meter-that-only-counts-on))
2. *Count the pieces with the sum k. Why does a sliding window fail?* Strong answer: negative values; table of earlier readings; the role of `{0: 1}`. ([How many pieces](#how-many-pieces-have-the-sum-k))
3. *Product of all others without division.* Strong answer: left and right products, two walks, O(1) extra memory besides the result, zeros. ([From the left and from the right](#from-the-left-and-from-the-right))
4. *You get a million commands "add x to a range". Then the final list is wanted.* Strong answer: difference array, two notes per command, one walk at the end. ([The difference array](#many-changes-at-once-the-difference-array))
5. *Why can you not do this with a maximum?* Strong answer: it cannot be taken back; sparse table or segment tree as alternatives. ([From the left and from the right](#from-the-left-and-from-the-right))

## Cheat sheet

| Task | Code |
| --- | --- |
| Build | `before = [0]`, `before.append(before[-1] + x)` |
| Sum i to j, both included | `before[j + 1] - before[i]` |
| Count pieces with sum k | `seen = {0: 1}`; `total += seen.get(now - k, 0)`; note `now` |
| Longest piece with sum 0 | `first = {0: 0}`, keep the first position |
| Divisible by k | Use `now % k` as the key |
| Zeros and ones in balance | 0 counts as -1 |
| All others | Product from the left × product from the right |
| Add to a range | `change[start] += x`, `change[end] -= x`, then add up |
| Rectangle | whole - top - left + corner |

## Primary sources

- [Python: `itertools.accumulate`](https://docs.python.org/3/library/itertools.html#itertools.accumulate)
- [Prometheus: metric types, counter](https://prometheus.io/docs/concepts/metric_types/#counter)
- [PostgreSQL: window functions](https://www.postgresql.org/docs/current/tutorial-window.html)

```next
You answer any question about a range with one subtraction, and negative days do not frighten you.
Mira asks, and Lena answers before the sentence ends. For the next puzzle, the guest does not use a napkin. She points at the chessboard in the corner: "Turn it by a quarter. Without lifting it, and without a second board."
/programming/dsa/11-matrices/ | Matrices
```
