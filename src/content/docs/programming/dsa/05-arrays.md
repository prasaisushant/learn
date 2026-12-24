---
title: Arrays
description: How a list lies in memory, why reading is instant and inserting is not, how a list grows, and how to change it in place.
sidebar:
  label: Arrays
  order: 5
---

*Tested with Python 3.14.6. Time: about 90 minutes with the lab.*

```story
"Do you know what it costs to put a price at the front of your list?"
Lena keeps the last orders in a list, the newest at the front: `orders.insert(0, order)`. One line, one step, she thinks.
The guest from table 7 points at the coat rack at the wall: 20 hooks, 15 coats, all from the left without a gap. "Hang your coat on the **first** hook," she says. "And nobody may lose their order."
```

```guess
? 15 coats hang on hooks 0 to 14. Yours should go on hook 0, and the order must stay. How many coats do you have to move?
- None
- 1
+ 15
! Hook 0 must become free. So the last coat goes to hook 15, then the next one to 14, and so on. With 200,000 orders, one single `insert(0, x)` moves 200,000 entries.
```

## The basics first

### An array is a row of equal boxes

An **array** keeps its values in memory **side by side**, without gaps, in boxes of the same size. The memory of a computer is itself one long street of numbered houses, so each box has an address:

```boxes
title Four prices in memory: each box is 8 bytes wide
row Address
seg 1000 | | gray
seg 1008 | | gray
seg 1016 | | gray
seg 1024 | | gray
row Value
seg 350 | position 0 | blue
seg 420 | position 1 | blue
seg 290 | position 2 | blue
seg 510 | position 3 | blue
```

Where is position 3? The computer does not search. It calculates:

> address = start + position × size = 1000 + 3 × 8 = 1024

One multiplication, one addition, done. It makes no difference whether you want position 3 or position 3,000,000. **This is why reading and writing at a position is O(1).** It is also why counting starts at 0: the position says how many boxes lie **before** it.

### Inserting and removing

"Side by side, without gaps" has a price. If you put something into the middle, everything behind it must move:

```algo
title insert(1, 99): make room first
array 10 20 30 40 _
step 99 should go to position 1. There is one free box at the end. | mark blue 1
step Move from the back, or you overwrite values. First 40 goes one to the right. | array 10 20 30 _ 40 | mark orange 4
step Then 30. | array 10 20 _ 30 40 | mark orange 3
step Then 20. Now position 1 is free. | array 10 _ 20 30 40 | mark orange 2
step Put 99 in. Three values were moved for one new one. | array 10 99 20 30 40 | mark green 1
```

Removing is the same in the other direction: the gap must be closed. At the **end**, nothing has to move:

| Operation | Cost | Why |
| --- | --- | --- |
| Read or write `a[i]` | O(1) | Calculate the address |
| `a.append(x)`, `a.pop()` | O(1) | At the end, nothing moves |
| `a.insert(0, x)`, `a.pop(0)`, `del a[0]` | O(n) | Everything moves |
| In the middle | O(n) | Half of it moves, on average |
| Search for a value, `x in a` | O(n) | Look at each one |
| Slice `a[i:j]` | O(j - i) | The piece is copied |

Measure it, with the same work at both ends:

```python title="ends.py"
import time

def seconds(action):
    started = time.perf_counter()
    action()
    return time.perf_counter() - started

n = 100_000

def at_the_end():
    a = []
    for i in range(n):
        a.append(i)

def at_the_front():
    a = []
    for i in range(n):
        a.insert(0, i)

print(f"end:   {seconds(at_the_end):.3f} s")
print(f"front: {seconds(at_the_front):.3f} s")
```

```text title="Example run"
end:   0.007 s
front: 1.181 s
```

So Lena should append the newest order at the end, and read the list from behind: `reversed(orders)`. This makes no copy. It is only a small helper that walks backwards over the same list, with O(1) extra memory. `orders[::-1]` looks similar, but it builds a whole second list: O(n).

:::tip[First visit?]
Know the table above by heart, and why it is like this. Then learn to turn a list around in place. "The position as a memory" is a trick for later. Come back to it when you meet a Hard problem.
:::

## Why this matters

A small program read events from a queue: `event = events.pop(0)`, handle it, repeat. In all tests, there were a few hundred events. During an outage of the database, 400,000 events piled up. The database came back, but the program did not catch up: for each event it took out, it moved 400,000 others. New events came in faster than old ones went out. The team restarted it four times, each time with the same result.

The repair was one line: `collections.deque` in place of the list. Nobody had noticed that `pop(0)` is a loop, because it does not look like one.

## Objectives

After this page you can:

- explain with the address formula why reading a position is O(1)
- say what each list operation costs, and why
- explain how a list grows, and what amortised O(1) means there
- turn, rotate and clean a list in place, without a second one
- avoid the traps of copies and of changing a list while you walk through it
- use positions of the list itself as a memory

## Prerequisites

- [Big O: time and memory](/programming/dsa/02-big-o/)
- [Lists and tuples](/programming/python/06-lists-and-tuples/): slices, copies, two names for one list

## Mental model

```mermaid
flowchart LR
  A["Array: boxes side by side"] --> R["Read by position: O(1)"]
  A --> E["Change at the end: O(1)"]
  A --> M["Change elsewhere: O(n), others must move"]
  A --> S["Search: O(n), unless it is sorted"]
```

Think of the coat rack. "Whose coat is on hook 7?" is answered at a glance. "Where is Lena's coat?" needs a walk. "Hang this one at the front" is a lot of work.

## In depth

### How a list grows

An array has a fixed size. The box behind the last one may already belong to somebody else. So how can `append` be O(1)?

A Python list keeps **spare boxes** at the end. As long as one is free, `append` only writes into it. If none is left, the list asks for a larger piece of memory, copies everything over, and gives the old one back. Such an array is called a **dynamic array**. You can watch it:

```python title="grow.py"
import sys

a = []
before = sys.getsizeof(a)
for i in range(1, 41):
    a.append(None)
    size = sys.getsizeof(a)
    if size != before:
        print(f"entry {i:>2}: now {size} bytes, room for {(size - 56) // 8}")
        before = size
```

```text
entry  1: now 88 bytes, room for 4
entry  5: now 120 bytes, room for 8
entry  9: now 184 bytes, room for 16
entry 17: now 248 bytes, room for 24
entry 25: now 312 bytes, room for 32
entry 33: now 376 bytes, room for 40
```

(`sys.getsizeof` gives the size of the list itself. 56 bytes are its head, and each box takes 8.)

The new piece is always larger **in proportion** to the old one. This is the important idea. Suppose that we double the size: 1, 2, 4, 8, and so on. All copies together are 1 + 2 + 4 + ... up to the last size below n. Each number is one more than the sum of all before it (8 = 1 + 2 + 4 + 1), so the sum is less than twice the last one: **less than 2n**. So n appends cost fewer than 2n copies: on average less than two each. A single append can cost O(n), but the average over all of them is guaranteed to be O(1). This is **amortised O(1)**.

What if the list grew by 100 boxes each time? Then there would be n/100 copies, each of them up to n long. That is O(n²). A fixed factor of growth is what makes it work. (CPython takes about one eighth more, and not double. That saves memory and is still a proportion.) But the output above grows by 8 again and again! That is only because the list is short: one eighth of 40 is 5, and it is rounded up to a few boxes. Look at a longer one:

```python title="grow_long.py"
import sys

a = []
room = 0
for i in range(1, 20_001):
    a.append(None)
    now = (sys.getsizeof(a) - 56) // 8
    if now != room:
        if i > 10_000:
            print(f"entry {i}: room for {now}, {now - room} more")
        room = now
```

```text
entry 10641: room for 11976, 1336 more
entry 11977: room for 13480, 1504 more
entry 13481: room for 15172, 1692 more
entry 15173: room for 17072, 1900 more
entry 17073: room for 19212, 2140 more
entry 19213: room for 21620, 2408 more
```

The steps themselves grow. This is the proportion.

If you know the size beforehand, create the list at once: `[0] * n`. Then there is no copy at all.

**And shrinking?** If an array is halved as soon as it is only half full, there is a trap: at exactly this border, one append doubles it, the next pop halves it, the next append doubles it again, and each single step costs O(n). So wait: halve only when it is a **quarter** full. Then after each change of size, about n/4 cheap steps must follow before the next expensive one can come, and it stays O(1) on average.

### What is really in the boxes

In Python, the boxes do not hold the values. They hold **addresses** of the values, and each address is 8 bytes. So a list can mix numbers and texts, because all boxes stay equally wide. It costs memory and speed: for each value, the computer must follow an address.

If you have millions of plain numbers, there are tighter forms:

```python title="tight.py"
import sys
from array import array

n = 1_000_000
numbers = list(range(n))
print("list:     ", sys.getsizeof(numbers) + sum(sys.getsizeof(x) for x in numbers), "bytes")
print("array:    ", sys.getsizeof(array("q", numbers)), "bytes")
print("bytearray:", sys.getsizeof(bytearray(n)), "bytes")
```

```text
list:      36000056 bytes
array:     8000080 bytes
bytearray: 1000057 bytes
```

`array("q", ...)` holds whole numbers of 8 bytes each. A `bytearray` holds values from 0 to 255 in one byte each. It is a good list of yes and no for a million things. For calculations with large tables of numbers, people use the library NumPy, which is built on the same idea.

In [Go](/programming/go/05-slices/) and [Rust](/programming/rust/16-collections/), a slice or a `Vec` holds the values themselves, side by side.

### Turn a list around in place

"In place" means: O(1) extra memory, so no second list. The basic tool is to **swap** two values. Python does it in one line:

```python norun
a[i], a[j] = a[j], a[i]
```

The right side is read completely before anything is written, so nothing gets lost.

To turn a list around, swap the first with the last, the second with the last but one, and meet in the middle:

```python title="reverse_part.py"
def reverse_part(a, left, right):
    """Turn a[left] to a[right] around, both included."""
    while left < right:
        a[left], a[right] = a[right], a[left]
        left += 1
        right -= 1

a = [1, 2, 3, 4, 5]
reverse_part(a, 0, 4)
print(a)
reverse_part(a, 0, 1)
print(a)
```

```text
[5, 4, 3, 2, 1]
[4, 5, 3, 2, 1]
```

`left < right` also works for an even number of values, and for an empty part. With `!=`, the two would run past each other if the number is even.

### Problem: rotate a list

> Move each value k places to the right. What falls out at the end comes back at the front. Change the list in place. (On LeetCode: 189, Rotate Array. Medium.)
>
> `[1, 2, 3, 4, 5]`, k = 2 becomes `[4, 5, 1, 2, 3]`.

**Simple:** k times, take the last value and insert it at the front. O(k · n).

**Edges first.** k can be larger than the list. After n moves, everything is back where it was, so only the remainder counts: `k % n`. For an empty list, `% 0` is an error, so check this before.

**A better idea.** The result consists of two blocks: the last k, then the rest. Each block keeps its order. Now look at what happens if you turn everything around:

```algo
title Rotate by 2 with three turns
array 1 2 3 4 5
step The last two, 4 and 5, should come to the front. | mark orange 0-2; blue 3,4
step Turn the whole list around. The blocks are in the right place, but each of them is backwards. | array 5 4 3 2 1 | mark blue 0,1; orange 2-4
step Turn the first block around. | array 4 5 3 2 1 | mark green 0,1; orange 2-4
step Turn the second block around. Done. | array 4 5 1 2 3 | mark green 0-4
```

```python title="rotate_right.py"
def rotate_right(items, k):
    def turn(left, right):
        while left < right:
            items[left], items[right] = items[right], items[left]
            left += 1
            right -= 1

    n = len(items)
    if n == 0:
        return
    k %= n
    turn(0, n - 1)
    turn(0, k - 1)
    turn(k, n - 1)

a = [1, 2, 3, 4, 5]
rotate_right(a, 2)
print(a)
```

```text
[4, 5, 1, 2, 3]
```

Each value is moved twice: O(n) time, O(1) memory. If memory does not matter, Python has a shorter form: `items[:] = items[-k:] + items[:-k]`. Look at `items[:]` on the left. It writes **into** the existing list. `items = ...` would only give a new list to the local name, and the caller would see no change.

**Another way that people like to ask about:** carry each value directly to its new place `(i + k) % n`, take the value that lies there, carry it on, and so on, until you are back at the start. With n = 6 and k = 2, this circle is 0, 2, 4, 0: the places 1, 3 and 5 have not moved yet. One circle visits n / gcd(n, k) places (gcd: greatest common divisor, lesson 39), so you need gcd(n, k) circles, here 2. Simpler: count the moved values, and begin a new circle at the next place until n have moved.

### Read from behind

Sometimes the problem is easy from the other end. **A leader is a value that is larger than everything to its right.** From the left, you must look at the whole rest for each value: O(n²). From the right, you only remember the largest value so far:

```python title="leaders.py"
def leaders(numbers):
    result = []
    largest = None
    for value in reversed(numbers):
        if largest is None or value > largest:
            result.append(value)
            largest = value
    result.reverse()
    return result

print(leaders([16, 17, 4, 3, 5, 2]))
```

```text
[17, 5, 2]
```

The results come out in the wrong order. Append them all, and turn the list around **once** at the end. With `insert(0, value)` you would be back at O(n²). The rule: **if a question is about "everything to the right", walk from the right.**

### The next larger order

> The digits of a number, as a list: `[1, 3, 5, 4, 2]`. Which is the next larger number with the same digits? `[1, 4, 2, 3, 5]`. If there is none, return the smallest one. Change the list in place. (On LeetCode: 31, Next Permutation. Medium.)

How does one find this? Think of a counter for kilometres. To get the **next** number, you change something as far to the **right** as possible. So look from the right: which end piece is already as large as it can be? One that only falls, seen from left to right:

```algo
title The next larger order after 1 3 5 4 2
array 1 3 5 4 2
step The end 5 4 2 falls. With these three digits, nothing larger is possible. | mark gray 2-4
step So the digit in front of it must become larger: the 3. | mark orange 1; gray 2-4
step By how much? As little as possible. The smallest digit behind it that is larger than 3 is the 4. In a falling end, it is the first one from the right that is larger. | mark orange 1; green 3
step Swap both. The end still falls: 5 3 2. | set 1=4 3=3 | mark green 1; gray 2-4
step Behind the changed digit, everything shall be as small as possible, so rising. A falling row turned around is a rising one. | set 2=2 3=3 4=5 | mark green 1; blue 2-4 | note O(n), no sorting needed
```

```python title="next_order.py"
def next_order(nums):
    i = len(nums) - 2
    while i >= 0 and nums[i] >= nums[i + 1]:       # the falling end
        i -= 1
    if i >= 0:
        j = len(nums) - 1
        while nums[j] <= nums[i]:                  # the first larger one from the right
            j -= 1
        nums[i], nums[j] = nums[j], nums[i]
    nums[i + 1:] = nums[i + 1:][::-1]              # turn the end around

for a in ([1, 3, 5, 4, 2], [3, 2, 1], [1, 1, 5]):
    next_order(a)
    print(a)
```

```text
[1, 4, 2, 3, 5]
[1, 2, 3]
[1, 5, 1]
```

If the whole list falls, `i` ends at -1. Then the whole list is turned around, and that is the smallest order. The case needs no line of its own.

The last line of the function is short, but it builds a copy: up to O(n) extra memory. LeetCode asks for O(1). Then turn the end around with two fingers, as in the rotation above: `left = i + 1`, `right = len(nums) - 1`, and as long as `left < right`, exchange both and move them towards each other.

### The position as a memory

> Return the smallest whole number above 0 that is missing. `[3, 4, -1, 1]` gives 2. O(n) time, O(1) extra memory. (On LeetCode: 41, First Missing Positive. Hard.)

With a set, it is easy: put everything in, then ask for 1, 2, 3 and so on. But the set needs O(n) memory. Without it, where can we remember what we have seen? **In the list itself.**

First a thought about the answer. With n values, the answer lies between 1 and n + 1. (In the best case, the list holds exactly 1 to n, and then n + 1 is missing.) So all values outside of 1 to n are of no interest.

The list has n boxes. So box 0 can be the home of 1, box 1 the home of 2, and so on. Bring each value home. Then walk along: the first box with a wrong guest shows the answer.

```algo
title Each value goes to its home: value v belongs to position v - 1
array 3 4 -1 1
step Position 0 holds 3. Its home is position 2. Swap them. | at i=0 | mark orange 0,2
step Now it holds -1. This has no home. Go on. | array -1 4 3 1 | at i=0 | mark green 2; gray 0
step Position 1 holds 4. Its home is position 3. Swap. | at i=1 | mark orange 1,3 ; green 2
step Now it holds 1. Its home is position 0. Swap again, and stay at i = 1. | array -1 1 3 4 | at i=1 | mark orange 0,1; green 2,3
step It holds -1. Everything else is at home. | array 1 -1 3 4 | at i=1 | mark green 0,2,3; gray 1
step Walk along: 1 is there. At position 1, a 2 should be. It is missing. | at i=1 | mark green 0,2,3; red 1 | note first_missing = 2
```

One trap in the exchange: Python first reads everything on the **right** of `=`, but works out the places on the **left** one after the other. After `numbers[i]` has its new value, `numbers[numbers[i] - 1]` would be a different place. So calculate `home` first and keep it.

```python title="first_missing.py"
def first_missing(numbers):
    n = len(numbers)
    for i in range(n):
        while 1 <= numbers[i] <= n and numbers[numbers[i] - 1] != numbers[i]:
            home = numbers[i] - 1
            numbers[i], numbers[home] = numbers[home], numbers[i]
    for i in range(n):
        if numbers[i] != i + 1:
            return i + 1
    return n + 1

print(first_missing([3, 4, -1, 1]))
print(first_missing([1, 1]))
```

```text
2
2
```

There is a loop in a loop, but each swap brings one value home **forever**. So there are at most n swaps: O(n). The condition `numbers[home] != numbers[i]` is important for duplicates. Without it, two equal values would be swapped without end.

The idea "**use positions as a memory**" works when the values themselves lie between 0 and n, or 1 and n. Remember this sentence. Without it, the problem is Hard. With it, it is a loop.

### Three traps

**Changing a list while a loop walks through it.** The loop counts positions. If you remove an entry, the next one slides under the counter and is skipped:

```python title="skip.py"
numbers = [1, 2, 2, 3]
for x in numbers:
    if x == 2:
        numbers.remove(x)
print(numbers)
```

```text
[1, 2, 3]
```

One 2 is still there. Build a new list (`[x for x in numbers if x != 2]`), or use the writing pointer from the lesson on two pointers.

**Rows that are the same row.** `[[0] * 3] * 2` puts **one** row in twice:

```python title="rows.py"
wrong = [[0] * 3] * 2
wrong[0][0] = 7
right = [[0] * 3 for _ in range(2)]
right[0][0] = 7
print(wrong, right)
```

```text
[[7, 0, 0], [7, 0, 0]] [[7, 0, 0], [0, 0, 0]]
```

**Negative positions.** `a[-1]` is the last value in Python. This is handy, but it also hides mistakes: if your calculation gives -1 by accident, you get no error, but the wrong value.

## Worked example

**Problem: Add one.** A large number is given as a list of digits, `[1, 2, 9]`. Return the digits of the number plus one: `[1, 3, 0]`. (On LeetCode: 66, Plus One. Easy.)

1. **Understand.** As on paper: add 1 at the right. If a 9 becomes a 10, write 0 and carry 1 to the left.
2. **Examples:** `[1, 2, 9]` gives `[1, 3, 0]`. The nasty one: `[9, 9]` gives `[1, 0, 0]`. The result is **longer** than the input.
3. **Limits:** thousands of digits. Python could calculate with such a number, but other languages cannot, and the problem is about the carry.
4. **Plan:** walk from the right. A digit below 9: add 1, and finished, because nothing is carried any more. A 9: becomes 0, go on. If the loop comes to its end, all were nines, and a 1 goes to the front.

```python title="add_one.py"
def add_one(digits):
    digits = digits[:]
    for i in range(len(digits) - 1, -1, -1):
        if digits[i] < 9:
            digits[i] += 1
            return digits
        digits[i] = 0
    return [1] + digits

print(add_one([1, 2, 9]))
print(add_one([9, 9]))
```

```text
[1, 3, 0]
[1, 0, 0]
```

`range(len(digits) - 1, -1, -1)` counts down from the last position to 0. The end, -1, is not included. `digits[:]` makes a copy, so the list of the caller stays as it was. Time O(n), memory O(n) for the copy.

5. **What is amortised here?** If you call it again and again, most calls change one digit. Only every tenth call carries once, every hundredth twice. The average is about 1.1 digits per call.

## For the second visit

### How few exchanges sort a list?

[The position as a memory](#the-position-as-a-memory) brought each value home by exchanging. For a list with all values different, this is not only simple. It is also the best possible. Draw an arrow from each place to the home of the value that lies there. The arrows form **circles**:

```algo
title [4, 3, 1, 2, 5]: where does each value want to go?
node a 10,1 "place 0: 4"
node d 35,1 "place 3: 2"
node b 60,1 "place 1: 3"
node c 85,1 "place 2: 1"
node e 48,2 "place 4: 5"
step The 4 wants to go to place 3. There lies the 2. | link a>d | mark blue a,d
step The 2 wants to go to place 1. There lies the 3. The 3 wants to go to place 2. | link d>b ; b>c | mark blue a,d,b,c
step The 1 there wants to go to place 0: the circle is closed. Four places, and three exchanges bring all four home. | link c>a | mark orange a,b,c,d
step The 5 is at home already: a circle of its own, no exchange. | mark orange a,b,c,d; green e | note 5 places, 2 circles: 3 exchanges
```

In the end, each value is at home: n circles with one place each. An exchange can split **one** circle into two at best, never more. So you need at least n minus the number of circles, and bringing the values home reaches exactly this:

```python title="fewest_swaps.py"
def fewest_swaps(nums):                                   # all values different
    home = {value: i for i, value in enumerate(sorted(nums))}
    seen, circles = [False] * len(nums), 0
    for i in range(len(nums)):
        if not seen[i]:
            circles += 1
            place = i
            while not seen[place]:                        # once round the circle
                seen[place] = True
                place = home[nums[place]]
    return len(nums) - circles

print(fewest_swaps([4, 3, 1, 2, 5]), fewest_swaps([1, 2, 3]))
```

```text
3 0
```

(If only **neighbours** may be exchanged, the answer is different: then it is the number of pairs in the wrong order, see [lesson 18](/programming/dsa/18-sorting-algorithms/).)

## Demo lab

1. Go to `~/learn/labs/programming/dsa`, and make files for two problems: `python3 judge.py new rotate_right` and `python3 judge.py new first_missing`.
2. Write `rotate_right` in the simplest way: k times `items.insert(0, items.pop())`. What does the judge say?
3. Write it with three turns. Test again.
4. Write `first_missing` with a set first. It will be accepted, because the judge does not measure memory. Then write it in place.
5. Build your own dynamic array, to see that there is no magic. It is a class, because the boxes and the counter belong together. `__init__` runs at `MyList()`, `self` is the object itself, and `a.append(i)` calls `append` with `self = a`. ([Classes in short](/programming/dsa/01-what-is-an-algorithm/#python-that-you-will-meet))

   ```python title="my_list.py"
   class MyList:
       def __init__(self):
           self.boxes = [None]     # stands for a piece of memory with a fixed size
           self.count = 0
           self.copies = 0

       def append(self, value):
           if self.count == len(self.boxes):
               larger = [None] * (2 * len(self.boxes))
               for i in range(self.count):
                   larger[i] = self.boxes[i]
                   self.copies += 1
               self.boxes = larger
           self.boxes[self.count] = value
           self.count += 1

   a = MyList()
   for i in range(1000):
       a.append(i)
   print(a.count, "values,", len(a.boxes), "boxes,", a.copies, "copies")
   ```

   ```text
   1000 values, 1024 boxes, 1023 copies
   ```

6. Change `2 * len(...)` into `len(...) + 10`. How many copies are needed now? Why?

<details>
<summary>Solutions</summary>

The simple rotation first gets a `Runtime error`: `pop from empty list`, for the example `[]`. Return at once if the list is empty. Then it gets `Time limit exceeded`: up to 100,000 rounds, each of which moves 200,000 entries. The solutions with three turns and with bringing values home are on this page.

With 10 more boxes each time, there are 100 enlargements with 1, 11, 21, ..., 991 copies, together 49,600. The number of copies grows like a square. With 10,000 values, it is about 5 million, while doubling needs about 16,000.

</details>

## Exercises

**Recall**

1. Why is `a[5000]` as quick as `a[0]`?
2. What does `append` do when no spare box is left? Why is it still O(1) on average?
3. What does "in place" mean, and how does a judge see your result?

**Apply**

4. **Easy: Leaders.** Write `leaders` without looking. Test with `python3 judge.py leaders`.
5. Rotate to the **left** by k with `turn`. What changes?
6. **Easy:** given a list and a position, remove the value there in O(1), if the order does **not** matter.

**Troubleshoot**

7. This function should empty the caller's list of negative values. The caller sees no change. Why?

   ```python norun
   def clean(items):
       items = [x for x in items if x >= 0]
   ```

8. A program builds a report with `rows.insert(0, row)` for 300,000 rows, so that the newest comes first. It takes minutes. Give a repair with two changed lines.
9. Somebody creates a table with `[[None] * 8] * 8`, and each figure appears in eight rows. Explain it.

**Design**

10. You must store "present or not" for 10 million user numbers. Compare a set, a list and a `bytearray`.
11. A text editor keeps the text in one large array. Each typed letter in the middle moves the rest. Think of a structure that makes typing at one place cheap. (Hint: where could you keep spare boxes?)
12. When does an array beat a structure with a better Big O?

<details>
<summary>Solutions</summary>

1. The address is calculated: start + position × size. The computer goes there directly.
2. It gets a larger piece of memory, in proportion to the old size, and copies everything. This happens rarely: with doubling, n appends cause fewer than 2n copies.
3. O(1) extra memory: the input itself is changed. The function returns nothing, and the judge looks at the list that it handed over.
4. See [Read from behind](#read-from-behind).
5. Turn the first k around, then the rest, then the whole list. Or rotate right by `n - k % n`.
6. Copy the last value to this position, then `pop()` the last box. The gap is filled, and nothing else moves:

   ```python title="swap_remove.py"
   def swap_remove(items, i):
       items[i] = items[-1]
       items.pop()

   a = [10, 20, 30, 40]
   swap_remove(a, 1)
   print(a)
   ```

   ```text
   [10, 40, 30]
   ```

   You will need this trick again in lesson 42.

7. The name `items` in the function is tied to a new list. The caller still has the old one. Write `items[:] = [...]`, or return the new list.
8. `rows.append(row)` in the loop, and `rows.reverse()` once at the end.
9. The outer list holds the same inner list eight times. Use `[[None] * 8 for _ in range(8)]`.
10. A set needs roughly 60 bytes or more per number that is present, a list 8 bytes per number in any case, a `bytearray` 1 byte, 10 MB in all. With single bits, it would be 1.25 MB (lesson 38). If only a few hundred are present, the set wins.
11. Keep the spare boxes **at the cursor**: the text before it on the left, the text behind it on the right, and a gap between them. Typing fills the gap. Moving the cursor moves letters over the gap. This is called a **gap buffer**, and Emacs works like this. Another good answer is the **piece table**: the original text is never changed. Everything that is typed is put at the end of a second text. A short list says: "letters 0 to 99 from the original, then 0 to 4 from the second one, then 100 to 500 from the original". An insertion only splits one entry of this list, and "undo" puts the old entry back.
12. For small n, and for simple walks, because values side by side are read very quickly by the processor. Often an array beats a linked list by far, although both are O(n).

</details>

## Break-fix scenario

Time limit: 15 minutes. A colleague has written the rotation from memory, and the judge disagrees:

```python title="broken.py"
def rotate_right(items, k):
    def turn(left, right):
        while left != right:
            items[left], items[right] = items[right], items[left]
            left += 1
            right -= 1

    n = len(items)
    turn(0, n - 1)
    turn(0, k - 1)
    turn(k, n - 1)
```

Test it with `python3 judge.py rotate_right broken/05.py`. Find all three mistakes, and name a small input for each.

<details>
<summary>Solution</summary>

1. `left != right`: with an even number of values, the two positions pass each other and never become equal. They run out of the list. Use `left < right`. Small input: `[1, 2]`, k = 0.
2. `k` can be larger than n. `k %= n` is missing. Small input: `[1, 2]`, k = 3.
3. An empty list: after adding `k %= n`, this is a division by zero. Return at once if n is 0. Small input: `[]`, k = 4.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? An array starts at address 2000, and each value takes 4 bytes. At which address is position 5?
= 2020
! 2000 + 5 × 4.

? Which operation on a Python list is O(n)?
- `a.append(x)`
+ `a.pop(0)`
- `a[7] = x`
! All others move one place to the left.

? Why does a list grow in proportion to its size, and not by a fixed number of boxes?
- To save memory
+ Then all copies together stay below a fixed multiple of n
- Because the memory is organised in powers of two
! With a fixed number, the copies would add up to O(n²).

? What does "amortised O(1)" say about a single `append`?
- It is always quick
+ It can be slow, but the average over many is quick
- It is quick with luck
! It is a guarantee for the sum, not a matter of luck.

? You must build a list in the opposite order. What is best?
- `insert(0, x)` in the loop
+ `append(x)` in the loop, and `reverse()` once at the end
- `result = [x] + result` in the loop
! The other two copy or move everything each time.

? What is `k` after `k %= n` for k = 12 and n = 5? Type the number.
= 2
! Twelve moves in a list of five are two full rounds and two more.

? Rotate to the right with turns: whole list, then the first k, then ...?
- the whole list again
+ the rest
- nothing more
! Each block is turned back on its own.

? For each value, you need the maximum of everything to its right. How do you walk?
- From the left
+ From the right
- Twice from the left
! Then one variable remembers the maximum.

? `rows = [[0] * 2] * 3`, then `rows[0][0] = 1`. What is `rows[2][0]`?
- 0
+ 1
- An error
! All three rows are the same list.

? You may use the positions of a list as a memory if the values ...
- are sorted
- are all different
+ lie between 0 and about n
! Then each value has a position as its home.
```

## Common mistakes

- **`insert(0, x)`, `pop(0)` and slices in a loop.** Three hidden loops.
- **`items = ...` in a function that should change the caller's list.** Write `items[:] = ...`.
- **Running over the end:** `a[i + 1]` in a loop up to `len(a)`. Stop one earlier.
- **Removing while walking forward.** Build a new list, or walk from behind.
- **Forgetting that k can be larger than n**, and that n can be 0.

## In production

- **Queues:** take `collections.deque` (lesson 15), never `list.pop(0)`.
- **Ring buffers:** logs in memory, metrics and network cards use an array of fixed size and start again at the front. Nothing moves, and nothing grows.
- **Memory that does not shrink:** a list that once held ten million entries keeps much of its room for a while. After a peak, build a new one.
- **Columns:** databases for analysis, such as ClickHouse, and the file format Parquet store all values of one column side by side. Reading one column is then a quick walk through an array.

## The same idea in other languages

- **[Go](/programming/go/05-slices/):** a slice shows you the spare boxes: `len` is what you use, `cap` is what is there. `append` returns the new slice, because it may have moved.
- **[Rust](/programming/rust/16-collections/):** `Vec` works in the same way. `swap_remove` is ready in the library. The compiler refuses to change a `Vec` while you walk through it.
- **Java:** `int[]` has a fixed size, `ArrayList` grows. **C++:** `std::vector`.
- **JavaScript:** `shift()` and `unshift()` work at the front, and are as expensive as `pop(0)`.

## Oral questions

1. *Why is access by position O(1)?* Strong answer: equal size, side by side, the address is calculated. ([An array is a row of equal boxes](#an-array-is-a-row-of-equal-boxes))
2. *How does a dynamic array grow, and what does this cost?* Strong answer: spare room, new piece in proportion, copy, sum below a multiple of n, amortised O(1). ([How a list grows](#how-a-list-grows))
3. *Rotate an array in place. Explain why the three turns work.* Strong answer: the whole turn brings the blocks to the right side, and the two small ones repair the order in each. ([Rotate](#problem-rotate-a-list))
4. *Find the first missing positive number with O(1) memory.* Strong answer: the answer is at most n + 1, each value has a home, at most n swaps. ([The position as a memory](#the-position-as-a-memory))
5. *A service that reads from a list with `pop(0)` cannot catch up after an outage. Explain.* Strong answer: O(n) per event with a large n, quadratic, a vicious circle, `deque`. ([Why this matters](#why-this-matters))

## Cheat sheet

| Task | Code |
| --- | --- |
| Swap | `a[i], a[j] = a[j], a[i]` |
| Turn around | `left, right` from both ends, `while left < right` |
| Rotate right by k | `k %= n`, turn all, turn first k, turn the rest |
| Remove without order | `a[i] = a[-1]`, `a.pop()` |
| Walk from behind | `for i in range(n - 1, -1, -1):` or `reversed(a)` |
| Write into the same list | `a[:] = new` |
| Table with r rows, c columns | `[[0] * c for _ in range(r)]` |
| Value v at home | Position v - 1, for values 1 to n |
| Cost | Read O(1), end O(1), front and middle O(n) |

## Primary sources

- [Python FAQ: how are lists implemented?](https://docs.python.org/3/faq/design.html#how-are-lists-implemented-in-cpython)
- [CPython source: `list_resize`](https://github.com/python/cpython/blob/main/Objects/listobject.c)
- [Python: `array`](https://docs.python.org/3/library/array.html)

```next
You know what each operation on a list costs, and you can turn, rotate and tidy it without a second one.
Lena hangs her coat on the last hook. "Good," says the guest. "And now tell me whose coat hangs here twice, without walking along the rack for each of them." There is a drawing on the napkin: a rack on which the hook is chosen by the **name** on the coat.
/programming/dsa/06-hash-tables/ | Hash tables
```
