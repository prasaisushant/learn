---
title: Queues and deques
description: First in, first out. The deque, a ring in a fixed array, a queue made of two stacks, and the largest value of every window in one walk.
sidebar:
  label: Queues and deques
  order: 15
---

*Tested with Python 3.14.6. Time: about 80 minutes with the lab.*

```story
Saturday, eleven o'clock. The line reaches out to the street. Lena writes the orders on slips and sticks them on a nail. She takes the top one, makes it, takes the top one.
After twenty minutes, a man in the corner clears his throat. He was the first one today. His slip is at the very bottom.
"That is a stack," says the guest from table 7, without looking up. "Your customers would like a queue."
```

```guess
? You use a Python list as a queue: `append` at the end, `pop(0)` at the front. What does `pop(0)` do with a list of 100,000 values?
- It takes the first one, that is one step
+ It moves the 99,999 other values one place forward
- It creates an error
! A list has no hole at the front. So a "line" of 100,000 people costs 100,000 steps each time one is served. This page shows how to do it in one.
```

## The basics first

### First in, first out

A **queue** is a line of people: **add** at the end, **take** at the front. Who comes first goes first: FIFO, first in, first out. It is the opposite of a stack.

"Queue" is a **promise**, not a way of building: you can add at the end, take at the front, and it comes out in the order in which it went in. Such a promise is called an **abstract data type**. How the memory is arranged to keep it is another question, the **implementation**. A queue can be a ring in an array, a linked list or two stacks, as you will see in this lesson. Whoever uses it only needs to know the promise. The same is true for "stack", and for "priority queue" in lesson 23.

In Python, use a `deque` from `collections`. The word stands for "double-ended queue" and is pronounced "deck". It is quick at both ends:

```python title="line.py"
from collections import deque

line = deque()
line.append("Ana")
line.append("Ben")
line.append("Cem")
print(line.popleft(), "is served")
line.appendleft("a person in a hurry")
print(list(line))
print(line[0], "|", line[-1])
```

```text
Ana is served
['a person in a hurry', 'Ben', 'Cem']
a person in a hurry | Cem
```

| Action | `list` | `deque` |
| --- | --- | --- |
| `append`, `pop` at the end | O(1) | O(1) |
| at the front | `pop(0)`: O(n) | `popleft()`: O(1) |
| `x[i]` in the middle | O(1) | O(n) |
| turn by k places | | `rotate(k)`: O(k). With 1, the last one comes to the front. With -1, the first one goes to the end |

Inside, a deque is a chain of blocks with 64 places each: a linked list (lesson 12) whose nodes are small arrays. So nothing has to move at either end, but the way to the middle is long.

### How large is the difference?

```python title="front.py" norun
from collections import deque
from time import perf_counter

for n in (50_000, 100_000, 200_000):
    a, b = list(range(n)), deque(range(n))
    start = perf_counter()
    while a:
        a.pop(0)
    middle = perf_counter()
    while b:
        b.popleft()
    end = perf_counter()
    print(f"{n:>7}  list {(middle - start) * 1000:7.0f} ms   deque {(end - middle) * 1000:5.1f} ms")
```

```text title="Example run"
  50000  list     227 ms   deque   2.7 ms
 100000  list     920 ms   deque   7.3 ms
 200000  list    3723 ms   deque  14.5 ms
```

The list becomes four times slower when n doubles (or worse, when the data no longer fits into the fast memory of the processor). The deque only doubles.

### Only the last three seconds

> Each call has a time in milliseconds. After each call, say how many there were in the last 3,000 ms, both ends included. (On LeetCode: 933, Number of Recent Calls. Easy.)

New ones come at the end. Old ones become unimportant at the front:

```algo
title Calls at 1, 100, 3001, 3002
row line:
array 1 100 3001 3002
step 1 comes. From -2999 on, all count. | at t=0 | mark blue 0 | row line: 1
step 100 comes. | at t=1 | mark blue 1 | row line: 1 100
step 3001 comes. From 1 on, all count. The 1 is just still in. Three calls. | at t=2 | mark blue 2 | row line: 1 100 3001
step 3002 comes. From 2 on. The 1 at the front is too old and leaves. Three calls. | at t=3 | mark blue 3; gray 0 | row line: 100 3001 3002 | note 3
```

```python title="RecentCalls.py"
from collections import deque

class RecentCalls:
    def __init__(self):
        self.calls = deque()

    def ping(self, t):
        self.calls.append(t)
        while self.calls[0] < t - 3000:
            self.calls.popleft()
        return len(self.calls)
```

This is a real **rate limiter**: "at most 100 calls per minute for each customer" is one such line per customer.

:::tip[First visit?]
You need: FIFO, `deque` with `append` and `popleft`, and never `pop(0)`. Then the ring, because it is everywhere in real systems. "The largest value of each window" is the summit of this page. Read it after lesson 14.
:::

## Why this matters

A service took jobs from a list with `pop(0)`. In the test with 1,000 jobs, it was quick. One night, the database behind it was slow for ten minutes, and 400,000 jobs piled up. When the database was well again, the service did not recover: each `pop(0)` now moved 400,000 values. It became slower than new jobs came in, so the line grew, so it became even slower. Only a restart helped, and the jobs were lost.

Two lessons in one: use the right structure, and **give every queue a limit**. A line without a limit turns a short disturbance into a long one.

## Objectives

After this page you can:

- say what costs what in a `list` and a `deque`
- count events of the last seconds with a line
- build a ring in an array of fixed length
- build a queue from two stacks, and explain why it is O(1) on average
- find the largest value of every window in O(n)
- solve "shortest piece with a sum of at least k", even with negative numbers

## Prerequisites

- [Monotonic stacks](/programming/dsa/14-monotonic-stack/): throw out what can never be an answer
- [Sliding window](/programming/dsa/09-sliding-window/) and [Prefix sums](/programming/dsa/10-prefix-sums/) for the last part

## Mental model

```mermaid
flowchart LR
  A["add"] --> E["end"] --- M["..."] --- F["front: the oldest"] --> T["take"]
```

A stack asks: "What came **last**?" A queue asks: "What has waited **longest**?" A deque can do both, and can therefore forget at one end and improve at the other.

**How you recognise it:** "in the order in which they came", "the last n seconds", round by round, or level by level. The most important use comes later: in lesson 26, a queue walks through a graph and finds shortest paths.

## In depth

### A ring

> A queue with exactly `size` places, in one list of fixed length. If it is full, `add` says no. (On LeetCode: 622, Design Circular Queue. Medium.)

You remember where the front is, and how many are in it. Nobody moves. When you reach the end of the list, you go on at place 0, which has become free in the meantime:

```algo
title A ring with 4 places
grid _ _ _ _
cols 0 1 2 3
step Empty. Front is place 0, 0 values are in it.
step Add A, B, C. They go to front + count. | set 0:0=A 0:1=B 0:2=C | mark green 0:0-0:2
step Take: A. The front moves on to 1. Nothing else moves. | set 0:0=_ | mark blue 0:1
step Add D. Place 1 + 2 = 3. | set 0:3=D | mark green 0:3
step Add E. Place 1 + 3 = 4, and 4 % 4 = 0. Back to the beginning! | set 0:0=E | mark green 0:0
step 4 of 4 are in. Add F: full, it says no. | mark red 0:0-0:3 | note full
```

```python title="RingQueue.py"
class RingQueue:
    def __init__(self, size):
        self.places = [None] * size
        self.front = 0
        self.count = 0

    def add(self, x):
        if self.count == len(self.places):
            return False
        end = (self.front + self.count) % len(self.places)
        self.places[end] = x
        self.count += 1
        return True

    def take(self):
        if self.count == 0:
            return None
        x = self.places[self.front]
        self.places[self.front] = None
        self.front = (self.front + 1) % len(self.places)
        self.count -= 1
        return x
```

`% size` turns a straight list into a circle. Why do we store `count`, and not front and end? If front and end are at the same place, the ring is either empty **or** full, and you could not tell which.

Such a ring is called a **ring buffer** or circular buffer. Its memory is fixed, and it never has to ask the system for more. So network cards, sound cards, and the kernel's messages (`dmesg`) use it. Often, a full one does not say no, but writes over the oldest value. In Python: `deque(maxlen=4)`.

```python title="last_lines.py"
from collections import deque

last = deque(maxlen=3)
for line in ["start", "read", "slow", "error", "stop"]:
    last.append(line)
print(list(last))
```

```text
['slow', 'error', 'stop']
```

That is the command `tail -n 3`, in one line.

### A queue from two stacks

> Build a queue. You may use only stacks. (On LeetCode: 232, Implement Queue using Stacks. Easy.)

If you turn a pile of plates over plate by plate onto a second pile, the lowest one lies on top. So: one pile for coming in, one for going out. **Turn over only when the second one is empty:**

```algo
title The top of each pile is on the right
grid _ _ _ / _ _ _
names in out
step Add 1, 2, 3. They land on "in". | set 0:0=1 0:1=2 0:2=3 | mark blue 0:0-0:2
step Take: "out" is empty. So turn everything over: 3, 2, 1. Now the 1 is on top. | set 0:0=_ 0:1=_ 0:2=_ 1:0=3 1:1=2 1:2=1 | mark blue 1:0-1:2
step Take the 1. | set 1:2=_ | mark green 1:2
step Add 4. It goes on "in". "out" is not touched. | set 0:0=4 | mark blue 0:0
step Take the 2. "out" still has something, so nothing is turned over. | set 1:1=_ | mark green 1:1
```

```python title="TwoStackQueue.py"
class TwoStackQueue:
    def __init__(self):
        self.inbox = []
        self.outbox = []

    def add(self, x):
        self.inbox.append(x)

    def take(self):
        if not self.outbox:
            while self.inbox:
                self.outbox.append(self.inbox.pop())
        return self.outbox.pop()

    def empty(self):
        return not self.inbox and not self.outbox
```

A single `take` can cost n steps. But each value is moved exactly once from one pile to the other. So per value there are two pushes and two pops, whatever happens: O(1) **amortised**, as with the growing list in lesson 05.

If you turn over while there is still something in `outbox`, the order is destroyed. That is the usual mistake.

This is more than a riddle. Functional languages build their queues like this. And with the stack that knows its smallest value (lesson 13), you get a queue that knows its smallest value.

### The largest value of each window

> A window of length k moves over the list. What is the largest value each time? `[4, 2, 1, 5, 3, 2, 1]` with k = 3 gives `[4, 5, 5, 5, 3]`. (On LeetCode: 239, Sliding Window Maximum. Hard.)

With a sum, you could subtract what leaves the window (lesson 09). With a maximum, that does not work: if the largest one leaves, you don't know the second.

So keep the **candidates**. Who is a candidate? Look at 2 followed by 5. The 5 is larger **and** stays longer. The 2 can never become the maximum again. Away with it! What remains is a line that goes down. Its front is the maximum:

- **New one comes:** throw out all smaller ones at the **end** (that is lesson 14).
- **Window moves:** if the **front** is too old, it leaves.
- **Answer:** the front.

```algo
title k = 3
array 4 2 1 5 3 2 1
row candidates:
row maximum:
step 4, 2, 1: each later one is smaller, but stays longer. All three remain. | at i=2 | mark blue 0-2 | row candidates: 4 2 1 | row maximum: 4
step 5 comes. It throws out the 1, the 2 and the 4. They will never win again. | at i=3 | mark blue 1-3; green 3 | row candidates: 5 | row maximum: 4 5
step 3 sits down behind it. | at i=4 | mark blue 2-4; green 3 | row candidates: 5 3 | row maximum: 4 5 5
step 2 sits down behind it. | at i=5 | mark blue 3-5; green 3 | row candidates: 5 3 2 | row maximum: 4 5 5 5
step 1 comes. The 5 at the front is now outside of the window. It leaves. Now the 3 is the largest. | at i=6 | mark blue 4-6; green 4; gray 3 | row candidates: 3 2 1 | row maximum: 4 5 5 5 3
```

```python title="window_max.py"
from collections import deque

def window_max(nums, k):
    line = deque()                         # positions, their values go down
    result = []
    for i, x in enumerate(nums):
        while line and nums[line[-1]] <= x:
            line.pop()                     # smaller and older: useless
        line.append(i)
        if line[0] == i - k:
            line.popleft()                 # too old
        if i >= k - 1:
            result.append(nums[line[0]])
    return result

print(window_max([4, 2, 1, 5, 3, 2, 1], 3))
```

```text
[4, 5, 5, 5, 3]
```

Positions, not values, are in the line, otherwise you would not know when the front is too old. Each position comes in once and goes out once: O(n), no matter how large k is.

**The smallest selection in order.** "Choose k values without changing their order, so that the resulting list comes first in a dictionary." The first value counts most, so make it as small as possible. But enough values must be left behind it: the first one may stand at most at place n - k, the second at most at n - k + 1, and so on. Among the allowed ones, take the smallest, and of equal ones the leftmost. That is a window whose right end moves by one each time, and whose left end jumps behind the last choice: the window minimum from above, with a deque, O(n). (On LeetCode: 1673, Find the Most Competitive Subsequence. Medium.)

An example: `[3, 5, 2, 6]`, k = 2. The first one may stand at the places 0 to 2: the smallest there is the 2. The second one may stand behind it up to place 3: only the 6 is left. Result: `[2, 6]`. Did you notice? "Choose k of n" is the same as "remove n - k", and this was [Remove digits](/programming/dsa/14-monotonic-stack/) with the monotonic stack. The program there is shorter.

## Worked example

**Problem: The shortest piece with a sum of at least `target`. Numbers may be negative.** `[4, -3, 5, 2]` with 6 gives 2 (5 + 2). (On LeetCode: 862, Shortest Subarray with Sum at Least K. Hard.)

1. **What do we have already?** Without negative numbers, a sliding window does it (lesson 09). With them, it does not. The window stops shrinking as soon as the sum is too small. But with negative numbers, a **shorter** piece inside it can still be large enough: in `[5, -10, 8]` with goal 8, the whole sum is only 3, and the 8 alone would do.
2. **Which tool makes sums simple?** Prefix sums (lesson 10). The sum from i to j is `total[j] - total[i]`. Totals here: `0, 4, 1, 6, 8`.
3. **New question:** for each j, find the latest i before it with `total[j] - total[i] >= target`.
4. **Who can never be a good i again?**
   - If a later total is **smaller or equal**, the older one is useless: the later one gives a larger sum and a shorter piece. Here, the 4 dies when the 1 comes. So the line goes up.
   - If i has just given an answer for j, then every later j gives a longer piece with it. So it leaves at the front.

5. **Whom do we ask?** The line goes up from front to back, so the front holds the smallest total: with it, the sum is the largest. If the front does not reach the target, nobody does. If it does, take it out, note the length, and ask the next one, who gives a shorter piece. The last one that is large enough is the latest i, the one we wanted.

```algo
title Totals, target 6. The line holds places
grid 0 4 1 6 8
cols 0 1 2 3 4
names total
row line:
row best:
step Total 0 at place 0 goes into the line. | mark blue 0:0 | row line: 0
step Total 4: 4 - 0 is less than 6. Put it in line. | mark blue 0:0,0:1 | row line: 0 1
step Total 1: 1 - 0 is less than 6. But the 4 behind is larger than 1: it is useless now. Out. | mark blue 0:0,0:2; gray 0:1 | row line: 0 2
step Total 6: 6 - 0 = 6. Enough! Length 3 - 0 = 3. Place 0 leaves at the front. Next: 6 - 1 = 5 is not enough. | mark gray 0:0,0:1; blue 0:2; green 0:3 | row line: 2 3 | row best: 3
step Total 8: 8 - 1 = 7. Enough! Length 4 - 2 = 2. Place 2 leaves. Next: 8 - 6 = 2 is not enough. | mark gray 0:0-0:2; blue 0:3; green 0:4 | row line: 3 4 | row best: 2 | note 2
```

```python title="shortest_with_sum.py"
from collections import deque

def shortest_with_sum(nums, target):
    best = len(nums) + 1
    total = 0
    line = deque([(0, 0)])                 # (total, how many numbers are in it)
    for j, x in enumerate(nums, start=1):
        total += x
        while line and total - line[0][0] >= target:
            best = min(best, j - line.popleft()[1])
        while line and line[-1][0] >= total:
            line.pop()
        line.append((total, j))
    return best if best <= len(nums) else 0

print(shortest_with_sum([4, -3, 5, 2], 6))
```

```text
2
```

6. **By hand:** totals 0, 4. Then 1 throws out the 4: the line is 0, 1. Then 6: 6 - 0 is at least 6, length 3, the 0 leaves. Then 8: 8 - 1 = 7, length 4 - 2 = 2. The best is 2.
7. **Cost:** O(n). Each total goes in once and out once.

It is a hard problem, but you had every part: prefix sums, "throw out the useless ones", and a line with two ends. **Hard problems are often two or three known ideas in a row.**

## Demo lab

1. Solve `RecentCalls`, `RingQueue` and `TwoStackQueue` with the judge.
2. Run `front.py` on your computer. From which length on does the list become a problem?
3. Solve `window_max`. Then write it the slow way, with `max(nums[i:i+k])`, and compare both for 20,000 numbers and k = 10, 1,000 and 10,000.

<details>
<summary>What you should see in step 3</summary>

For k = 10, the slow way is about as quick, because `max` runs in C. For k = 1,000 it is far behind. The fast one takes about the same time for every k. If k is always tiny, the simple solution is good enough. Say this in an interview, it shows that you think about real use.

</details>

## Exercises

**Recall**

1. What is the difference between a stack and a queue? Which question does each one answer?
2. Why is `pop(0)` slow, and what do you take instead?
3. Why does the ring store `count` as well?

**Apply**

4. **Hard: Largest value of each window.** `python3 judge.py window_max`.
5. **Hard: Shortest piece.** `python3 judge.py shortest_with_sum`.
6. People stand in a line for tickets. Each wants a number of them, but may buy only one at a time. Then they go to the end of the line. How many steps until the person at place k has all of theirs? `[2, 3, 2]`, k = 2 gives 6. Solve it with a queue first, then with one formula. (On LeetCode: 2073. Easy.)

**Troubleshoot**

7. A ring with 4 places raises an `IndexError` after the fifth `add`, although two values were taken out before. What was forgotten?
8. In `window_max`, somebody stores values in the line instead of positions. Which question can no longer be answered?
9. A queue from two stacks returns 1, 3, 2 after add 1, add 2, take, add 3, take, take. What happened?

**Design**

10. Your service takes jobs from a queue. What should happen when the queue is full? Name three possibilities, and one example where each is right.
11. A rate limiter allows 1,000 calls per minute for each of a million customers. How much does the line of times need, in the worst case? What could you store instead?
12. How do you calculate the average of the last 10 minutes from values that come at irregular times?

<details>
<summary>Solutions</summary>

1. Stack: last in, first out, "what came last?" Queue: first in, first out, "what has waited longest?"
2. All other values move one place. `collections.deque` with `popleft`.
3. If front and end meet, the ring could be empty or full. The count decides.
4. See [The largest value of each window](#the-largest-value-of-each-window).
5. See [Worked example](#worked-example).
6. With a formula: each one before or at place k buys at most `tickets[k]`, each one behind at most `tickets[k] - 1`:

   ```python title="tickets.py"
   from collections import deque

   def steps_queue(tickets, k):
       line = deque(enumerate(tickets))
       steps = 0
       while line:
           who, wants = line.popleft()
           steps += 1
           if wants > 1:
               line.append((who, wants - 1))
           elif who == k:
               return steps

   def steps_formula(tickets, k):
       want = tickets[k]
       return sum(min(t, want if i <= k else want - 1) for i, t in enumerate(tickets))

   print(steps_queue([2, 3, 2], 2), steps_formula([2, 3, 2], 2))
   ```

   ```text
   6 6
   ```

7. `% size` when the end is calculated.
8. Whether the front is still inside the window.
9. It was turned over while `outbox` still had the 2 in it. The 3 landed on top of it.
10. **Say no** (the caller gets an error and tries again later): web requests, status 429 or 503. **Let the sender wait** (this is called backpressure): a program that reads a large file. **Throw away the oldest one:** measured values, a live picture, where only the newest counts. What is almost never right is to grow without a limit. And one trap: if people wait longer in the line than they have patience, the server only works on requests that nobody waits for any more. It is always busy and helps nobody, and it does not recover by itself. So throw away expired requests when taking them out. Or, during an overload, serve the **newest** first: unfair, but at least these answers are still useful.
11. 1,000 times per customer, one million customers, 8 bytes each: 8 GB. Instead, count per minute, and mix the current and the last minute according to time (two numbers per customer). Or a **token bucket**: a number of tokens and the time of the last call. Not exact to the call, but 500 times smaller.
12. A deque of pairs of time and value, and a running sum. New value: add it. Then remove at the front what is older than 10 minutes, and subtract it. Average = sum / length. With floats, recalculate the sum now and then, because small rounding errors add up.

</details>

## Break-fix scenario

Time limit: 10 minutes. This function should return the largest value of each window. For `[4, 2, 1, 5, 3, 2, 1]` with k = 3 it returns five numbers, but the last one is wrong: 5 instead of 3.

```python title="broken.py"
from collections import deque

def window_max(nums, k):
    line = deque()
    result = []
    for i, x in enumerate(nums):
        while line and nums[line[-1]] <= x:
            line.pop()
        line.append(i)
        if line[0] < i - k:
            line.popleft()
        if i >= k - 1:
            result.append(nums[line[0]])
    return result
```

Test it with `python3 judge.py window_max broken/15.py`. Which positions belong to the window that ends at i = 6 with k = 3? Write them down before you change anything.

<details>
<summary>Solution</summary>

The window at i = 6 has the positions 4, 5, 6. So the first one inside is `i - k + 1`, and `i - k` is already outside. The condition must be `line[0] <= i - k`, or `== i - k`, because the front can never be older by more than one step.

This is the famous "off by one". Against it helps only one thing: write down the positions of one real window, and check the condition against them.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Add 1, 2, 3 to a queue and take one. Which number do you get? Type it.
= 1
! First in, first out.

? Which method takes a value from the front of a `deque`?
- `pop()`
- `pop(0)`
+ `popleft()`

? What is slower in a `deque` than in a list?
- `append`
+ Reading a value in the middle
- `popleft`
! It has to walk from block to block.

? A ring has 5 places, front is 3, count is 4. At which place does the next value go? Type the number.
= 2
! (3 + 4) % 5 = 2.

? In a ring, front and end are at the same place. What is it?
- Always empty
- Always full
+ Empty or full, you need the count
! That is why the number is stored.

? What does `deque(maxlen=3)` do when a fourth value is appended?
- It raises an error
+ It throws out the value at the other end
- It ignores the new value
! That is how you keep "the last 3".

? A queue from two stacks: when do you turn over the "in" pile?
- At each `take`
- At each `add`
+ Only when the "out" pile is empty
! Otherwise the order is destroyed.

? The candidates are 9, 6, 4. Now 7 comes. How many candidates are there after that? Type the number.
= 2
! 9 and 7.

? What is the time of `window_max` for n numbers and a window of length k?
+ O(n)
- O(n * k)
- O(n log k)
! Each position goes in once and out once.

? A queue grows without a limit while the database is slow. What do you lack?
- A faster list
+ A limit, and a decision about what happens when it is full
- A second queue
! Say no, let the sender wait, or throw away old ones.
```

## Common mistakes

- **`pop(0)` in a loop.** It is correct, and slow. In interviews, it is the most frequent remark about Python solutions.
- **Reading `line[0]` of an empty deque.** `IndexError`. Ask `while line and ...`.
- **Forgetting `%` in the ring**, in one of the two places.
- **Being wrong by one at the window border.** Write down one real window.
- **Values instead of positions** in the line of candidates.

## In production

- **Message queues** (RabbitMQ, Kafka, SQS) are queues between programs. Always watch the length, and even more the **age of the oldest message**.
- **Between threads:** in Python take [`queue.Queue(maxsize=...)`](/programming/python/28-threads/), in Go a [channel with a buffer](/programming/go/21-channels/). Both let the sender wait when they are full.
- **Network:** each router has queues. If they are too long, everything is delayed without being lost. That is called bufferbloat.
- **Kernel ring buffer:** `dmesg` shows it. After many messages, the oldest are gone, because the ring has gone round.

## The same idea in other languages

- **[Go](/programming/go/21-channels/):** a slice with `q = q[1:]` is short to write, and good enough for interviews. The memory at the front is only freed when the slice grows and is copied.
- **[Rust](/programming/rust/16-collections/):** `VecDeque`, a ring that grows. `x[i]` is O(1) here, unlike in Python.
- **Java:** `ArrayDeque`, also a ring that grows.
- **C++:** `std::deque`, or `std::queue` around it.

## Oral questions

1. *Stack or queue: when do you take which?* Strong answer: last one versus the one that waited longest; examples; cost at both ends. ([First in, first out](#first-in-first-out))
2. *Build a ring buffer. How do you tell empty from full?* Strong answer: modulo, count, or one place left free; fixed memory. ([A ring](#a-ring))
3. *Build a queue from two stacks. What does it cost?* Strong answer: turn over only when empty; each value moves once; amortised O(1), one call O(n). ([A queue from two stacks](#a-queue-from-two-stacks))
4. *The maximum of each window in O(n)?* Strong answer: line of candidates that goes down, who is thrown out at the end and who at the front. ([The largest value of each window](#the-largest-value-of-each-window))
5. *Your queue is growing. What do you do?* Strong answer: compare arrival and service rate, age of the oldest, limit, backpressure or dropping. ([Why this matters](#why-this-matters))

## Cheat sheet

| Task | Code |
| --- | --- |
| Queue | `q = deque()`, `q.append(x)`, `q.popleft()` |
| Look | `q[0]` is the front, `q[-1]` the end |
| Last n | `deque(maxlen=n)` |
| Last t seconds | Append, then `while q[0] < now - t: q.popleft()` |
| Ring | End `(front + count) % size`, front `(front + 1) % size` |
| Two stacks | Turn over only if `out` is empty |
| Window maximum | Pop smaller ones at the end, `popleft` if `q[0] == i - k`, answer `nums[q[0]]` |
| Sum at least k, with negatives | Prefix sums plus a line that goes up |

## Primary sources

- [Python: `collections.deque`](https://docs.python.org/3/library/collections.html#collections.deque)
- [CPython source: `_collectionsmodule.c`](https://github.com/python/cpython/blob/main/Modules/_collectionsmodule.c), with the comment about the blocks
- [AWS Builders' Library: avoiding insurmountable queue backlogs](https://aws.amazon.com/builders-library/avoiding-insurmountable-queue-backlogs/)

```next
You know lists, chains, piles and lines, and who may leave at which end. The first toolbox is full.
The line is gone, the café is quiet. The guest puts a book on the counter, 1,000 pages, closed. "I am thinking of a page. You may ask ten times, and I say 'earlier' or 'later'." Lena smiles. For ten questions, that is an awful lot of pages. Or is it?
/programming/dsa/16-binary-search/ | Binary search
```
