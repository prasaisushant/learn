---
title: "Big O: time and memory"
description: Count the steps of a program, compare solutions without a stopwatch, and read from the size of the input which algorithm you need.
sidebar:
  label: "Big O: time and memory"
  order: 2
---

*Tested with Python 3.14.6. Time: about 85 minutes with the lab.*

```story
"For a billion? And how did you know it without trying?"
Lena has a list of all 40,000 guests with a loyalty card, and wants to find double entries. Her program compares everybody with everybody. With the 400 guests of the station branch, it took less than a hundredth of a second.
She starts it with all 40,000, and goes to make a coffee. A hundred times as many guests, so a second at most. When she comes back, it is still running. When does it finish?
```

```guess
? A program compares everybody with everybody. 400 guests take 0.005 seconds. How long do 40,000 guests take, a hundred times as many?
- 0.5 seconds, 100 times as long
+ About 50 seconds, 10,000 times as long
- 5 seconds, 1,000 times as long
! Each of 100 times as many guests is compared with 100 times as many others: 100 × 100 = 10,000. If you can say this **before** you start a program, you understand Big O.
```

## The basics first

### Count steps, not seconds

A stopwatch tells you how quick a program is **on your machine, today, with this input**. That does not help you to compare ideas. So we count steps in place of seconds. A step is something small that always takes about the same time: add two numbers, compare two values, look at one place in a list.

```python title="first.py"
def first(items):
    return items[0]
```

1 step. For ten entries or ten million, it is the same.

```python title="total.py"
def total(items):
    result = 0
    for x in items:
        result += x
    return result
```

One addition for each entry. With `n` entries, there are `n` additions, plus a little before and after. **Twice the input, twice the work.**

```python title="pairs.py"
def equal_pairs(items):
    count = 0
    for a in items:
        for b in items:
            if a == b:
                count += 1
    return count
```

For **each** of the `n` entries, the inner loop runs `n` times: `n × n` comparisons. **Twice the input, four times the work.**

We always call the size of the input `n`. If you draw the comparisons for 4 entries, you see where the name "square" comes from:

```algo
title Everybody with everybody: n = 4 gives 4 × 4 = 16 comparisons
grid _ _ _ _ / _ _ _ _ / _ _ _ _ / _ _ _ _
cols Ana Ben Cem Dora
names Ana Ben Cem Dora
step The outer loop takes Ana. The inner loop compares her with all four. | mark blue 0:0-0:3
step Then Ben, again with all four. | mark gray 0:0-0:3; blue 1:0-1:3
step At the end, the whole square is full: 16 comparisons. | mark blue 0:0-3:3
step Below the diagonal, everything is done a second time: Ben with Ana is the same as Ana with Ben. | mark orange 1:0,2:0,2:1,3:0,3:1,3:2; blue 0:1-0:3,1:2-1:3,2:3
step If you save this half, 6 comparisons are left. Better, but for 8 guests it is 28, and for 16 it is 120. It still grows like a square. | mark blue 0:1-0:3,1:2-1:3,2:3
```

### The short way to say it: O

Instead of "the number of steps grows in proportion to n", we write **O(n)**, spoken "O of n". This is called **Big O**.

- `first` is **O(1)**: the number of steps does not depend on n. We say "constant".
- `total` is **O(n)**: "linear".
- `equal_pairs` is **O(n²)**: "quadratic".

Big O keeps only what matters when n becomes large. There are two rules:

1. **Drop fixed factors.** `3n` steps are O(n). Whether each step takes one or three nanoseconds depends on the machine and the language. The **way it grows** does not.
2. **Keep only the largest part.** `n² + 50n + 1000` is O(n²). For n = 10,000, these are 100,000,000 and 500,000 and 1,000. Nobody sees the small ones.

Strictly speaking, O is only an **upper limit**: "it grows at most like this". So "merge sort is O(n²)" is a true sentence, but a weak one, as if you said "the café is at most 500 km away". In interviews, everybody means the best limit you can name. If somebody wants to say "exactly like this, not more and not less", they write the Greek letter Theta: merge sort is Θ(n log n). A lower limit is written with Omega: Ω(n).

### In layman's terms

You invite n people to a party.

- **O(1):** you switch on the light. One movement, no matter how many come.
- **O(n):** you shake hands with everybody.
- **O(n²):** everybody shakes hands with everybody.
- **O(log n):** you look for one guest in a sorted list, always in the middle of what is left.
- **O(2ⁿ):** you try every possible group of guests to find out which one is the most fun. With 30 people, there are more than a billion groups.

:::tip[First visit?]
Learn O(1), O(log n), O(n), O(n log n) and O(n²), the two rules, and the table [How large is n?](#how-large-is-n). The parts about memory and about several cases can follow later.
:::

## Why this matters

An alarm rule compared every open alarm with every other to find duplicates. On a normal day there are 200 open alarms: 40,000 comparisons, nothing. Then a network switch failed, and 60,000 alarms came in at once. Now it was 3.6 **billion** comparisons. The monitoring system stopped answering, exactly in the minute in which it was needed.

O(n²) is dangerous because it hides. In every test, the program is quick. It becomes slow when the data has grown, and that is in production, on a bad day. Somebody who sees a loop in a loop and asks "how large can n become?" prevents this in five seconds.

## Objectives

After this page you can:

- name the Big O of a piece of code from its loops and calls
- explain why fixed factors are dropped, and when they matter after all
- put O(1), O(log n), O(n), O(n log n), O(n²), O(2ⁿ) and O(n!) in order, with an example of each
- say from the limits of a problem which solution is quick enough
- find hidden loops, such as `in` on a list
- give the memory that a solution needs

## Prerequisites

- [Algorithms and coding problems](/programming/dsa/01-what-is-an-algorithm/)
- [Dictionaries and sets](/programming/python/07-dictionaries-and-sets/): what a `set` is

## Mental model

```mermaid
flowchart LR
  A["O(1)<br/>constant"] --> B["O(log n)<br/>halve it"] --> C["O(n)<br/>look at each"] --> D["O(n log n)<br/>sort"] --> E["O(n²)<br/>all pairs"] --> F["O(2ⁿ)<br/>all groups"] --> G["O(n!)<br/>all orders"]
```

From left to right, it gets slower. Moving a solution **one place to the left** is what most interview problems are about.

## In depth

### The seven speeds, in numbers

If one step takes 10 nanoseconds (a hundred million steps in a second), this is how long the work takes:

| | n = 10 | n = 1,000 | n = 100,000 | n = 10,000,000 |
| --- | --- | --- | --- | --- |
| **O(1)** | 10 ns | 10 ns | 10 ns | 10 ns |
| **O(log n)** | 33 ns | 100 ns | 170 ns | 230 ns |
| **O(n)** | 100 ns | 10 µs | 1 ms | 0.1 s |
| **O(n log n)** | 330 ns | 100 µs | 17 ms | 2.3 s |
| **O(n²)** | 1 µs | 10 ms | 100 s | 11 days |
| **O(2ⁿ)** | 10 µs | longer than the universe exists | | |
| **O(n!)** | 36 ms | even longer | | |

Where do the last two come from?

- **2ⁿ groups.** Each guest is either in the group or not: 2 choices. For 3 guests that is 2 × 2 × 2 = 8 groups, the empty one included.
- **n! orders** (say "n factorial"). For the first place in a row there are 3 guests, for the second one 2 are left, for the last place 1: 3 × 2 × 1 = 6 orders. This is written 3!. And 10! is already 3,628,800.

Look at the column for 100,000. Between O(n log n) and O(n²) lies the difference between "at once" and "go for a coffee". Between O(n²) and O(2ⁿ) lies the difference between "coffee" and "never".

### What is a logarithm?

O(log n) comes up everywhere, and it is simple. **The logarithm says how often you can halve n until 1 is left.**

```python title="halve.py"
def halvings(n):
    count = 0
    while n > 1:
        n = n // 2
        count += 1
    return count

for n in [8, 1000, 1_000_000, 1_000_000_000]:
    print(f"{n:>13}: {halvings(n)}")
```

```text
            8: 3
         1000: 9
      1000000: 19
   1000000000: 29
```

In lesson 1, 1000 cards needed up to 10 guesses, and here it says 9. Both are right: after 9 halvings **one** card is left, and the last guess turns it over. Big O does not care about this one step.

A billion can be halved only 29 times. So if each step throws away half of the work, even a billion is nothing. This answers the question on the napkin: for the number game, 30 guesses are enough for a billion. In informatics, `log` always means this "logarithm to the base 2". As the base changes the result only by a fixed factor, nobody writes it.

You see O(log n) when something is **halved**, or **doubled**, in each round:

```python norun
i = 1
while i < n:
    i = i * 2      # 1, 2, 4, 8, ...: log n rounds
```

### Read Big O from code

**One after the other: add.** Two loops side by side are `n + n = 2n` steps, so O(n).

**One in the other: multiply.** A loop over n in a loop over n is O(n²). A loop over n with a halving inside is O(n log n).

**Two different inputs get two letters.** Comparing each of `a` guests with each of `b` bookings is O(a · b). Do not call both of them n.

Now four pieces that look alike:

```python norun
# A
for x in items:
    for k in range(10):
        work(x, k)

# B
for i in range(len(items)):
    for j in range(i + 1, len(items)):
        work(items[i], items[j])

# C
while n > 0:
    for x in items:
        work(x)
    n = n // 2

# D
for x in items:
    if x in other_items:
        work(x)
```

- **A is O(n).** The inner loop always runs 10 times. Fixed factors are dropped.
- **B is O(n²).** It does n-1, then n-2, then n-3 and so on, down to 1: together n(n-1)/2. Why? Put the first and the last number together, the second and the last but one, and so on: each pair gives n. For n = 5: 4 + 3 + 2 + 1 = (4 + 1) + (3 + 2) = 10 = 5 · 4 / 2. This is half of a square, and a half is a fixed factor.
- **C is O(n log n)**, if `n` is the length of the list: log n rounds with n steps each.
- **D has two inputs**, so it gets two letters: a for `items`, b for `other_items`. It is **O(a · b)** if `other_items` is a **list**, and O(a) if it is a **set**. If both have about n entries, that is O(n²) against O(n). You see only one loop. The second one hides in the word `in`.

**Loops with growing steps.** One more pattern surprises nearly everybody:

```python title="growing_steps.py"
def steps(n):
    count = 0
    for i in range(1, n + 1):
        for k in range(0, n, i):        # 0, i, 2i, 3i ...
            count += 1
    return count

for n in (100, 1_000, 10_000):
    print(n, steps(n), n * n)
```

```text
100 573 10000
1000 8053 1000000
10000 103643 100000000
```

It looks like n². But the inner loop makes n steps only in the first round. In the second it makes n/2, in the third n/3, and at the end 1. Together: n · (1 + 1/2 + 1/3 + ... + 1/n). The sum in brackets grows as slowly as a logarithm. You see it if you put the fractions into groups: 1/2, then 1/3 + 1/4, then 1/5 to 1/8. Each group is twice as long as the one before, its fractions are about half as large, so each group is at most 1. There are log n groups. So this is **O(n log n)**.

Do not mix it up with **halving**: n + n/2 + n/4 + n/8 + ... stays below 2n, however long you go on. That is O(n).

### Hidden loops in Python

Each of these looks like one step:

| You write | List | Dictionary or set |
| --- | --- | --- |
| Read at a position, `a[i]`, `d[k]` | O(1) | O(1) |
| `x in ...` | **O(n)** | O(1) |
| Add: `append`, `d[k] = v`, `add` | O(1) | O(1) |
| `insert(0, x)`, `pop(0)` | **O(n)** | |
| `pop()` at the end | O(1) | |
| `min`, `max`, `sum`, `len(set(a))` | O(n) | O(n) |
| `len` | O(1) | O(1) |
| Slice `a[i:j]`, copy, `a + b` | **O(length of the piece)** | |
| `sorted(a)`, `a.sort()` | O(n log n) | |
| Text: `s + "x"` in a loop | **O(n)** each time | |

You will learn the reasons in lessons 05 and 06. For now, take the table as a fact, and look at a measurement:

```python title="search.py"
import time

for n in [1_000, 10_000, 100_000]:
    as_list = list(range(n))
    as_set = set(as_list)
    line = f"n = {n:>7}: "
    for name, box in (("list", as_list), ("set", as_set)):
        started = time.perf_counter()
        for _ in range(200):
            -1 in box  # not there: the worst case for a list
        micros = (time.perf_counter() - started) / 200 * 1_000_000
        line += f"{name} {micros:9.3f} µs   "
    print(line)
```

```text title="Example run"
n =    1000: list     6.981 µs   set     0.034 µs   
n =   10000: list    66.699 µs   set     0.043 µs   
n =  100000: list   687.519 µs   set     0.055 µs
```

For the list, ten times as many entries mean ten times as much time. For the set, nothing changes. **You can see O(n) and O(1) with your own eyes.**

### Best, worst and average

`x in items` can be lucky: x is the first entry. Or it is not there at all, and everything was looked at.

- **Worst case:** the most unlucky input. If nobody says otherwise, Big O means this one.
- **Average case:** the typical input. A search in a list looks at n/2 entries on average, which is still O(n).
- **Best case:** hardly ever interesting. Every algorithm can be lucky.

For hash tables, the average is O(1), and the worst case O(n). For quicksort, the average is O(n log n), and the worst case O(n²). In both, the bad case is rare, but an attacker can try to cause it. Later lessons come back to this.

A fourth word is **amortised**. It means: a single step can be expensive, but over many steps, the average is guaranteed to be small. `append` on a list is like this. Think of a monthly ticket: expensive on the first day, but nearly nothing per ride.

### Memory counts, too

The same O describes how much **extra memory** a solution needs, besides its input:

```python norun
def total(items):              # O(1) memory: one number
    result = 0
    for x in items:
        result += x
    return result

def doubled(items):            # O(n) memory: a second list
    return [2 * x for x in items]
```

Often you can buy time with memory. A set makes a search quick, but the set itself needs O(n) memory. **This exchange is the most frequent idea of the whole course.** For 100,000 numbers, it is always worth it. For 10 billion rows of a log, the set does not fit into the memory, and you need another idea.

Calls that wait for each other also need memory. A function that calls itself n levels deep needs O(n) memory, even if it creates no list. Lesson 04 explains why.

### How large is n?

Problems tell you the largest input. This is a hint for the solution. A judge gives you about one to a few seconds. In that time, a quick language manages some 100 million simple steps, and Python some 10 to 50 million. So calculate backwards:

| Largest n | You may use | Typical idea |
| --- | --- | --- |
| up to 10 or 11 | O(n!) | Try all orders |
| up to 20 or 25 | O(2ⁿ) | Try all subsets, backtracking |
| up to 500 | O(n³) | Three loops, dynamic programming on intervals. In Python only with very simple steps: up to about 200 is safe |
| up to 5,000 | O(n²) | All pairs, a table |
| up to 100,000 or 1,000,000 | O(n log n) or O(n) | Sort, heap, binary search, hash table, two pointers |
| 1,000,000,000 and more | O(log n) or O(1) | Binary search on the answer, a formula |

Read it in both directions. If n is at most 20, nobody expects a clever linear solution, and "try everything" is probably **what is wanted**. If n is 100,000, a loop in a loop will fail, so do not even begin to write it.

```guess
? A problem says: `1 <= len(nums) <= 100000`. Your idea needs O(n²). What now?
- Write it, computers are quick
+ Look for another idea: sorting, a hash table, two pointers
- Write it in C
! 100,000² is 10 billion steps. That is about a hundred seconds even in C. The limit has told you that a better idea exists.
```

### When Big O is not the whole truth

- **For small n, simple wins.** For one or two searches among 20 entries, a walk through the list beats building a set first. Python's own sort uses the "slow" insertion sort for short pieces, for the same reason: less work per step.
- **The fixed factor can be large.** `sum(a)` runs in C, and is much quicker than your own loop. Both are O(n).
- **Memory is not equally quick everywhere.** Values that lie side by side are read much faster than values spread over the whole memory. The [Rust page on stack and heap](/programming/rust/07-stack-and-heap/) shows why.

So: use Big O to choose the idea, and a measurement to choose between two ideas with the same O.

## Worked example

**Problem: Is there a duplicate?** Return `True` if a value occurs at least twice. (On LeetCode: 217, Contains Duplicate.) We solve it three times, and improve it each time.

**First: everybody with everybody.**

```python title="has_duplicate_slow.py"
def has_duplicate_slow(numbers):
    for i in range(len(numbers)):
        for j in range(i + 1, len(numbers)):
            if numbers[i] == numbers[j]:
                return True
    return False
```

Time O(n²), extra memory O(1). For 100,000 numbers, it is 5 billion comparisons. Too slow.

**Second: sort.** Ask yourself: what would make duplicates easy to see? If equal values stood side by side! Sorting does this:

```python title="has_duplicate_sort.py"
def has_duplicate(numbers):
    ordered = sorted(numbers)
    for i in range(1, len(ordered)):
        if ordered[i] == ordered[i - 1]:
            return True
    return False

print(has_duplicate([3, 1, 4, 1]))
```

```text
True
```

Time: O(n log n) for the sort plus O(n) for the walk. The larger part wins: O(n log n). Memory O(n) for the sorted copy.

**Third: remember.** The slow part of the first solution is the question "have I seen this value before?". Which structure answers exactly this in one step? A set:

```python title="has_duplicate.py"
def has_duplicate(numbers):
    seen = set()
    for x in numbers:
        if x in seen:
            return True
        seen.add(x)
    return False
```

```algo
title The set remembers what was there
array 3 1 4 1
row seen:
step Is 3 in the set? No. Put it in. | at x=0 | mark blue 0 | row seen: 3
step Is 1 in the set? No. Put it in. | at x=1 | mark blue 1 | row seen: 3 1
step Is 4 in the set? No. Put it in. | at x=2 | mark blue 2 | row seen: 3 1 4
step Is 1 in the set? Yes! Stop at once. | at x=3 | mark green 1,3 | note True
```

Time O(n), memory O(n). We bought time with memory.

**Which one is the best?** It depends. If memory is short, sort in place. If the list is unsorted and memory is no problem, take the set. An interviewer wants to hear exactly this comparison, not just the code.

| Solution | Time | Extra memory |
| --- | --- | --- |
| All pairs | O(n²) | O(1) |
| Sort | O(n log n) | O(n), or less if you sort in place |
| Set | O(n) on average | O(n) |

## Demo lab

You measure how a program grows, without looking at its code. This works for any program, also for one at work.

1. Save this file as `~/dsa/measure.py`:

   ```python title="measure.py"
   import time

   def mystery(items):
       result = []
       for x in items:
           if x not in result:
               result.append(x)
       return result

   before = None
   for n in [500, 1000, 2000, 4000]:
       items = list(range(n))
       started = time.perf_counter()
       mystery(items)
       took = time.perf_counter() - started
       factor = "" if before is None else f"factor {took / before:.1f}"
       print(f"n = {n:>5}: {took * 1000:8.2f} ms  {factor}")
       before = took
   ```

   ```text title="Example run"
   n =   500:     0.81 ms  
   n =  1000:     3.31 ms  factor 4.1
   n =  2000:    13.38 ms  factor 4.0
   n =  4000:    52.36 ms  factor 3.9
   ```

2. Look at the factor each time n doubles. About **2** means O(n). About **4** means O(n²). About 8 means O(n³). If it stays near 1, it is O(1) or O(log n).
3. Where is the second loop? Replace one thing, so that the factor becomes 2.
4. Run `python3 judge.py has_duplicate` with each of the three solutions of the worked example (copy each one to `~/dsa/has_duplicate.py`, and call the function `has_duplicate` each time, because the judge looks for this name). What does the judge say to the first one?

<details>
<summary>Solution</summary>

The second loop is `x not in result`, a search in a list. Keep a set beside the list:

```python title="unique.py"
def unique(items):
    result = []
    seen = set()
    for x in items:
        if x not in seen:
            seen.add(x)
            result.append(x)
    return result

print(unique([3, 1, 3, 2, 1]))
```

```text
[3, 1, 2]
```

The list keeps the order, and the set answers the question. Two structures side by side are nothing unusual. The judge gives the slow solution `Time limit exceeded`, with the note that all answers were right.

</details>

## Exercises

**Recall**

1. Put in order from quick to slow: O(n²), O(1), O(n log n), O(2ⁿ), O(n), O(log n).
2. Simplify: `5n + 3`, `n² + 100n`, `2n log n + n`, `17`.
3. What does O(1) memory mean?

**Apply**

4. Give the Big O of each: (a) `max(items)`, (b) `items[-1]`, (c) `sorted(items)[0]`, (d) a loop over all items with `items.count(x)` in it.
5. **Easy: Missing ticket.** The list holds n different numbers from 0 to n, and exactly one is missing. Find it in O(n) time and with O(1) extra memory. Test: `python3 judge.py missing_ticket`. (On LeetCode: 268, Missing Number.)

   <details>
   <summary>Hint</summary>

   What would the sum of all numbers be if none was missing? Add 1 + 2 + ... + n in pairs from both ends: each pair gives n + 1.

   </details>

6. **Easy: Shared customers.** Return the sorted list of all numbers that occur in both lists, each one once. Both lists have up to 100,000 entries. (On LeetCode: 349, Intersection of Two Arrays.)

**Troubleshoot**

7. This program became slow when the file grew from 2,000 to 200,000 lines. Which line is guilty, and what is its O?

   ```python norun
   lines = open("app.log").read().splitlines()
   while lines:
       line = lines.pop(0)
       handle(line)
   ```

8. A colleague says: "My function has only one loop, so it is O(n)." The loop contains `text = text + char`. What do you answer?
9. Two solutions are both O(n). One needs 0.02 seconds, and the other 0.6. How can this be?

**Design**

10. The limits are `n <= 18`. Which kind of solution do you expect, and why?
11. You must find duplicates in a file with 500 GB of lines, on a machine with 16 GB of memory. A set does not fit. What do you do?
12. A service answers one search in O(n) with n = 1,000,000 products. It gets 200 searches a second. Building an index costs O(n log n) once, then each search is O(log n). Calculate both for one hour.

<details>
<summary>Solutions</summary>

1. O(1), O(log n), O(n), O(n log n), O(n²), O(2ⁿ).
2. O(n), O(n²), O(n log n), O(1).
3. The extra memory does not grow with the input. A few variables are fine, a second list is not.
4. (a) O(n). (b) O(1). (c) O(n log n), although `min` would do it in O(n). (d) O(n²), because `count` walks through the whole list each time.
5. The full sum from 0 to n is n · (n + 1) / 2. What is missing in the real sum is the ticket:

   ```python title="missing_ticket.py"
   def missing_ticket(tickets):
       n = len(tickets)
       return n * (n + 1) // 2 - sum(tickets)
   ```

   In a language with limited numbers, the sum could overflow. Lesson 38 shows a second way without a sum.

6. Two sets, and `&` for what is in both:

   ```python title="shared_customers.py"
   def shared_customers(first, second):
       return sorted(set(first) & set(second))
   ```

   Building the sets is O(a + b), and the sort at most O(m log m) for m shared customers.

7. `lines.pop(0)`. After the first entry is removed, all others move one place to the left: O(n) each time, O(n²) together. Write `for line in lines:`. If you really need to take things from the front, use a `deque` (lesson 15).
8. Texts in Python cannot be changed. `text + char` copies the whole text into a new one, so the loop is O(n²). CPython can sometimes avoid the copy, but do not rely on it. Collect the characters in a list, and use `"".join(parts)` at the end.
9. Big O drops fixed factors. One may run in C (`sum`) and the other in Python, or one does thirty small things per entry. Both grow in the same way.
10. Trying all subsets, O(2ⁿ) or O(n · 2ⁿ): 2¹⁸ is only 262,144. So small a limit is nearly an invitation.
11. Sort in pieces that fit into memory, write them to disk, and merge them (this is what `sort` on Linux does). Then duplicates stand side by side. Or split the lines by their hash into 100 files. Equal lines always land in the same file, and each file fits into memory.
12. Without an index: 200 × 3600 = 720,000 searches × 1,000,000 steps = 7.2 × 10¹¹ steps. With an index: 20 million steps to build it, and 720,000 × 20 = 14.4 million for the searches. That is about 20,000 times less.

</details>

## Break-fix scenario

Time limit: 10 minutes. This function finds shared customers. With the test data, it was fine. With the real lists, it never comes back:

```python title="broken.py"
def shared_customers(first, second):
    result = []
    for customer in first:
        if customer in second and customer not in result:
            result.append(customer)
    result.sort()
    return result
```

Test it with `python3 judge.py shared_customers broken/02.py`. Name each hidden loop and its Big O. Then repair it **by changing as few lines as possible**.

<details>
<summary>Solution</summary>

There are two hidden loops in one line. `customer in second` walks through the second list, O(b). `customer not in result` walks through the result. Together O(a · (b + a)).

The smallest repair: add `second = set(second)` as the first line, and make `result` a set with `add`. At the end, return `sorted(result)`. The structure of the program stays the same. Only the questions have become cheap.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? n doubles, and the time becomes four times as long. What is the Big O?
- O(n)
- O(n log n)
+ O(n²)
! 2 × 2 = 4. For O(n³), it would be 8 times.

? Simplify `3n² + 200n + 5000`. Type it as O(...), with ^ for a power.
~ O(n^2)
~ O(n²)
~ O(n**2)
! Only the largest part, without its factor.

? How many steps does `x in my_set` take on average?
+ O(1)
- O(log n)
- O(n)
! The set calculates where x must lie. A list has to look everywhere.

? A loop doubles `i` until it reaches n. How often does it run?
- n times
+ About log n times
- n / 2 times
! 1, 2, 4, 8 ... reaches a billion after 30 rounds.

? A loop over n contains a loop that always runs 26 times, once for each letter. What is the Big O?
+ O(n)
- O(n²)
- O(26ⁿ)
! 26 is a fixed factor.

? The limits say n is at most 200,000. Which solution is too slow?
- O(n)
- O(n log n)
+ O(n²)
! It would need 40 billion steps.

? The limits say n is at most 15. What is this a hint for?
- A formula
+ Trying all possibilities is fine
- Binary search
! 2¹⁵ is only 32,768.

? What is the Big O of `items.insert(0, x)` for a list with n entries?
- O(1)
+ O(n)
- O(log n)
! All entries move one place to the right.

? How often can you halve 1024 until 1 is left? Type the number.
= 10
! 2 to the power of 10 is 1024.

? You use a set to make a search quicker. What do you pay with?
+ O(n) extra memory
- A wrong result now and then
- O(n) time for each search
! Buying time with memory is the most frequent idea of all.
```

## Common mistakes

- **Counting loops instead of steps.** `in`, `count`, `index`, slices and `sorted` are loops, too.
- **Calling two inputs n.** With a small and a large list, O(a · b) can be harmless or terrible.
- **Saying "O(2n)" or "O(n/2)".** Factors are dropped.
- **Improving an O(n²) solution by a factor of two** instead of looking for another idea.
- **Forgetting the memory** of a sorted copy, or of recursive calls.

## In production

- **Slow queries:** a database without an index reads the whole table, O(n). With an index, it is O(log n). `EXPLAIN` shows you which one happens. ([Databases from Python](/programming/python/27-databases/))
- **The N+1 problem:** a page loads 100 orders and then sends one query for each customer. This is a loop, in which each step costs a trip over the network.
- **Load tests:** test with ten times the data of today, not only with ten times the users. Quadratic programs show themselves only then.
- **Regular expressions** can take O(n²), O(n³) or even O(2ⁿ) for unlucky texts. An expression whose work grew much faster than the text took down a large part of the [Cloudflare network in 2019](https://blog.cloudflare.com/details-of-the-cloudflare-outage-on-july-2-2019/).

## The same idea in other languages

Big O belongs to the algorithm, not to the language. What differs is the fixed factor, and which operations hide a loop:

- **[Go](/programming/go/17-benchmarks-and-fuzzing/):** `go test -bench` measures how a function grows. Go has no `in` for slices. You write `slices.Contains`, and the name reminds you that it searches.
- **[Rust](/programming/rust/16-collections/):** the documentation of the standard library has a table with the costs of each collection.
- **C++:** the language standard itself says how quick each operation must be. `std::map` is a tree, O(log n), and `std::unordered_map` a hash table.

## Oral questions

1. *Explain Big O to somebody who does not program.* Strong answer: how the work grows when the task grows, with an example such as shaking hands; no formulas. ([In layman's terms](#in-laymans-terms))
2. *Why may you drop factors?* Strong answer: they depend on machine and language, and lose against growth for large n; but they decide between two solutions of the same O. ([When Big O is not the whole truth](#when-big-o-is-not-the-whole-truth))
3. *How do you find the right algorithm from the limits of a problem?* Strong answer: about 10⁷ to 10⁸ steps are possible, calculate backwards, with two examples from the table. ([How large is n?](#how-large-is-n))
4. *What does amortised O(1) mean?* Strong answer: single steps may be expensive, the average over many is guaranteed; different from "average case", which depends on luck with the input. ([Best, worst and average](#best-worst-and-average))
5. *When would you choose the solution with the worse Big O?* Strong answer: small n, less memory, simpler code, data already sorted. ([When Big O is not the whole truth](#when-big-o-is-not-the-whole-truth))

## Cheat sheet

| Code | Cost |
| --- | --- |
| Fixed number of steps | O(1) |
| Halve or double in each round | O(log n) |
| One loop | O(n) |
| Sort; loop with a halving inside | O(n log n) |
| Loop in a loop, all pairs | O(n²) |
| All subsets | O(2ⁿ) |
| All orders | O(n!) |
| One after the other, one in the other | Add, multiply |
| n up to 20, 5,000, 100,000 | O(2ⁿ), O(n²), O(n log n) |
| Measure: n doubles, time times 2, 4, 8 | O(n), O(n²), O(n³) |

## Primary sources

- [Python wiki: time complexity of the built-in types](https://wiki.python.org/moin/TimeComplexity)
- [NIST: Big O notation](https://xlinux.nist.gov/dads/HTML/bigOnotation.html)
- [Cloudflare: details of the outage on July 2, 2019](https://blog.cloudflare.com/details-of-the-cloudflare-outage-on-july-2-2019/)

```next
You can say how slow a program will be before you start it, and what the limits of a problem want to tell you.
Lena's list of 40,000 guests is checked in a blink. She lays the napkin on table 7, with the answer 30 and a small drawing. The guest nods. The next napkin is full of text, without one number. Lena reads it three times and does not know where to begin.
/programming/dsa/03-solving-method/ | A method for every problem
```
