---
title: Binary search on the answer
description: "\"What is the smallest speed that is enough?\" Guess the answer, check it, and halve the range of guesses."
sidebar:
  label: Search the answer
  order: 17
---

*Tested with Python 3.14.6. Time: about 95 minutes with the lab.*

```story
The napkin has a row on it now: no, no, no, yes, yes, yes.
"That looks familiar," says Mira. Lena looks at the row, and then at the book from yesterday. "We don't search in a list," she says slowly. "We search in the **possible answers**."
The guest leans back. "It took me two years to see this," she says.
```

```guess
? A machine packs 4 pieces per hour and is done in time. What about 5 pieces per hour?
+ It is done in time, too
- That depends on the boxes
- It is too fast
! Faster is never later. So the answers form the row no, no, no, yes, yes, yes. You know how to find the first yes.
```

## The basics first

### Checking is easier than finding

> A machine works on one box per hour and packs `speed` pieces from it. If the box is finished earlier, the rest of the hour is lost. Boxes: `[3, 6, 7, 11]`, 8 hours. What is the smallest speed? (On LeetCode: 875, Koko Eating Bananas. Medium.)

Calculating the answer directly is hard, because of the lost hours. But if somebody **tells** you a speed, you can check it easily:

```python title="check.py"
from math import ceil

boxes = [3, 6, 7, 11]
for speed in range(1, 7):
    hours = sum(ceil(b / speed) for b in boxes)
    print(speed, hours, "enough" if hours <= 8 else "too slow")
```

```text
1 27 too slow
2 15 too slow
3 10 too slow
4 8 enough
5 8 enough
6 6 enough
```

`ceil` rounds up: 7 pieces at speed 4 take 2 hours (4 and then 3).

There it is, F F F T T T. Find the first True, with exactly the form of lesson 16:

```algo
title The smallest speed that is enough
array 1 2 3 4 5 6 7 8 9 10 11
step The answer lies between 1 and 11 (the largest box: then each box takes one hour). | at lo=0 hi=10 mid=5 | mark blue 0-10; orange 5
step Speed 6: 6 hours. Enough. Everything above is out, 6 itself remains. The next try is the orange one, speed 3. | at lo=0 hi=5 mid=2 | mark gray 6-10; blue 0-5; orange 2
step Speed 3: 10 hours. Too slow. 1 to 3 are out. Next: speed 5. | at lo=3 hi=5 mid=4 | mark gray 0-2,6-10; blue 3-5; orange 4
step Speed 5: 8 hours. Enough. Next: speed 4. | at lo=3 hi=4 mid=3 | mark gray 0-2,5-10; blue 3,4; orange 3
step Speed 4: 8 hours. Enough. lo and hi meet. | mark green 3 | note speed 4
```

```python title="slowest_speed.py"
def slowest_speed(boxes, hours):
    def enough(speed):
        return sum((b + speed - 1) // speed for b in boxes) <= hours

    lo, hi = 1, max(boxes)
    while lo < hi:
        mid = (lo + hi) // 2
        if enough(mid):
            hi = mid
        else:
            lo = mid + 1
    return lo

print(slowest_speed([3, 6, 7, 11], 8))
```

```text
4
```

`(b + speed - 1) // speed` is "divide and round up" with whole numbers. It is exact, while `ceil(b / speed)` can be wrong for very large numbers, because `/` makes a float.

### The recipe

1. **What is the answer?** A number: a speed, a size, a time, a distance.
2. **Is it a one-way road?** If x is enough, then x + 1 is enough as well. If not, this method is not allowed.
3. **Write the check** `enough(x)`. This is the real work, and often a simple loop.
4. **From where to where?** `lo` = the smallest thinkable answer, `hi` = one that surely works.
5. **Search the first True.**

**Cost:** cost of one check, times log of the range. With 10,000 boxes and speeds up to a billion: 30 checks of 10,000 steps each. Trying all speeds: a billion checks.

**What if you do not know a `hi` that surely works?** Double: try 1, 2, 4, 8, ... until the check says yes. After log(answer) steps you have a border that is at most twice too large, and the last "no" is a good `lo`.
:::tip[First visit?]
Learn the recipe and solve "speed" and "truck". Then read "The other way round", because it needs one small change that everybody gets wrong once. "Cutting a circle" at the end of the page is much harder than all the rest, and can wait.
:::

## Why this matters

"How many servers do we need so that 99 of 100 requests are answered within 200 ms?" There is no formula. But there is a **check**: a load test, or a simulation. And more servers are never worse. So you search: 8 are enough, 4 are not, 6 are enough, 5 are not. Four tests instead of fifteen.

Whoever has understood this page sees in many questions "find the best x" the easier question "is x enough?"

## Objectives

After this page you can:

- recognise problems in which checking is easy, and finding is hard
- check whether the answers form a one-way road
- write the check, and choose the borders
- search the smallest that is enough, and the largest that is still possible
- calculate roots, and search in decimal numbers
- find the k-th smallest value without listing all of them

## Prerequisites

- [Binary search](/programming/dsa/16-binary-search/): the form "first True"

## Mental model

```mermaid
flowchart LR
  A["hard: calculate the best x"] --> B["easy: is this x enough?"]
  B --> C["row of answers: F F F T T T"]
  C --> D["binary search for the border"]
```

**Signal words:** "the smallest ... so that ... is possible", "the largest ... that still fits", "**minimise the maximum**", "**maximise the minimum**". The last two sound terrible, and are almost always this pattern.

Second signal: the limits. If the values go up to a billion, but there are only 100,000 of them, then O(n log(largest value)) is wanted.

## In depth

### The smallest truck

> Parcels are loaded in the given order. One trip per day. How much must the truck be able to carry so that all are delivered within `days`? (On LeetCode: 1011, Capacity To Ship Packages. Medium. And 410, Split Array Largest Sum. Hard. It is the same problem.)

**Check:** with the load `limit`, how many trips do I need? Load as much as fits, and begin a new trip when it no longer fits.

**Borders:** the truck must carry at least the heaviest parcel. If it carries everything at once, it is surely enough.

```python title="smallest_truck.py"
def smallest_truck(weights, days):
    def trips(limit):
        count, load = 1, 0
        for w in weights:
            if load + w > limit:
                count += 1
                load = 0
            load += w
        return count

    lo, hi = max(weights), sum(weights)
    while lo < hi:
        mid = (lo + hi) // 2
        if trips(mid) <= days:
            hi = mid
        else:
            lo = mid + 1
    return lo

print(smallest_truck([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 5))
```

```text
15
```

If `lo` began at 1, `trips` would count nonsense for parcels that do not fit at all. The right borders make the check simple.

### The other way round: the largest that is still possible

> Places on a bench at the positions `[1, 2, 4, 8, 9]`. Three guests want to sit as far apart as possible. How large can the smallest distance be? Here 3: at 1, 4 and 8 (or 9). (On LeetCode: 1552, Magnetic Force Between Two Balls. Medium.)

Now a **small** distance is easy, and a large one is impossible: T T T F F F. We look for the **last True**.

Do not learn a second form. Search the first **impossible** one, and go one step back:

```python title="widest_distance.py"
def widest_distance(places, guests):
    places = sorted(places)

    def possible(distance):
        count, last = 1, places[0]
        for p in places:
            if p - last >= distance:
                count += 1
                last = p
        return count >= guests

    lo, hi = 1, places[-1] - places[0] + 1
    while lo < hi:
        mid = (lo + hi) // 2
        if not possible(mid):
            hi = mid
        else:
            lo = mid + 1
    return lo - 1

print(widest_distance([1, 2, 4, 8, 9], 3))
```

```text
3
```

| | First one that is enough | Last one that is possible |
| --- | --- | --- |
| Row | F F F **T** T T | T T **T** F F F |
| Search for | first True | first False |
| Result | `lo` | `lo - 1` |
| `hi` begins with | one that surely works | one that surely does **not** work |

Why may the check seat people greedily, each at the first possible place? Because sitting earlier leaves more room for the next ones. It never does harm.

### Roots

> The square root of n, cut off to a whole number, without a root function. (On LeetCode: 69, Sqrt(x). Easy.)

"Last x with x * x <= n" is the first x with x * x > n, minus 1:

```python title="whole_root.py"
def whole_root(n):
    lo, hi = 0, n + 1
    while lo < hi:
        mid = (lo + hi) // 2
        if mid * mid > n:
            hi = mid
        else:
            lo = mid + 1
    return lo - 1

print(whole_root(17), whole_root(25), whole_root(0), whole_root(10**40))
```

```text
4 5 0 100000000000000000000
```

`int(n ** 0.5)` is wrong for large numbers, because a float has only about 16 exact digits. In Python, `math.isqrt(n)` is exact. Look at this:

```python title="float_root.py"
from math import isqrt
n = 10**32 - 1
print(int(n ** 0.5), isqrt(n))
```

```text
10000000000000000 9999999999999999
```

### Decimal numbers

For decimal numbers, there is no `mid + 1`. Take a fixed number of rounds instead. 100 halvings divide the range by about 10³⁰, so for ranges of a usual size, nothing more can be gained:

```python title="decimal_root.py"
def root(n):
    lo, hi = 0.0, max(1.0, n)
    for _ in range(100):
        mid = (lo + hi) / 2
        if mid * mid >= n:
            hi = mid
        else:
            lo = mid
    return hi

print(round(root(2), 6))
```

```text
1.414214
```

`while hi - lo > 0.000001` often works too, but for very large numbers it can run for ever, because two neighbouring floats are further apart than that.

**Averages.** "Which piece of at least k values has the greatest average?" (LeetCode 644. Hard.) Averages are hard to add up. But the question "is an average of **at least x** possible?" becomes simple if you subtract x from each value: the average is at least x exactly if the sum of these differences is at least 0. And "is there a piece of at least k values with a sum of at least 0?" is a walk with prefix sums, in which you remember the smallest one that lies at least k places back. Then search for x with the 100 rounds from above.

### The greatest median

> Among all pieces with **at least** `size` values: what is the greatest median? (For an even number of values, the lower one of the two in the middle.)

In [lesson 10](/programming/dsa/10-prefix-sums/), you saw how to test a guess x: write +1 for each value that is at least x, and -1 for each smaller one. If a piece has a sum greater than 0, its median is at least x. Now add the search. If a median of at least 3 is possible, then at least 2 is possible, too. So the answers look like yes, yes, yes, no, no, and we look for the **last yes**.

The check: is there a piece of at least `size` values with a sum greater than 0? For each end, take the **smallest** prefix sum that lies at least `size` places back, as with the averages above:

```python title="best_median.py"
def best_median(nums, size):
    def possible(x):
        total, smallest = [0], 0
        for i, value in enumerate(nums, 1):
            total.append(total[-1] + (1 if value >= x else -1))
            if i >= size:
                smallest = min(smallest, total[i - size])
                if total[i] - smallest > 0:
                    return True
        return False

    values = sorted(set(nums))                      # only values from the list can be the answer
    lo, hi = 0, len(values)                         # look for the first "no" ...
    while lo < hi:
        mid = (lo + hi) // 2
        if not possible(values[mid]):
            hi = mid
        else:
            lo = mid + 1
    return values[lo - 1]                           # ... the one before it is the last "yes"

print(best_median([3, 1, 4, 1, 5], 3), best_median([1, 2, 3, 2, 1], 2))
```

```text
4 2
```

O(n log n). The smallest value is always possible, so there is always a "yes" in front.

### The k-th smallest without a list

> A multiplication table with 20,000 rows and 30,000 columns has 600 million cells. What is the k-th smallest number in it? (On LeetCode: 668, Kth Smallest Number in Multiplication Table. Hard.)

You cannot list them. But a **counting question** is easy: "How many numbers are at most x?" In row i stand i, 2i, 3i and so on. Of these, `x // i` are at most x, but no more than there are columns:

```algo
title How many numbers are at most x?
grid 1 2 3 / 2 4 6 / 3 6 9
names i=1 i=2 i=3
step x = 3. Row 1: 3 // 1 = 3 numbers. Row 2: 3 // 2 = 1. Row 3: 3 // 3 = 1. Together 5. | mark green 0:0-0:2,1:0,2:0 | note 5 numbers are at most 3
step x = 2. Row 1: 2. Row 2: 1. Row 3: 2 // 3 = 0. Together 3. | mark blue 0:0,0:1,1:0 | note 3 numbers are at most 2
step Which is the 5th smallest? With 2, we have only 3 numbers. With 3, we have 5. So the 5th is a 3. | mark green 0:2,2:0; blue 0:0,0:1,1:0 | note 3
```

```python title="kth_product.py"
def kth_product(rows, cols, k):
    lo, hi = 1, rows * cols
    while lo < hi:
        mid = (lo + hi) // 2
        if sum(min(mid // i, cols) for i in range(1, rows + 1)) >= k:
            hi = mid
        else:
            lo = mid + 1
    return lo

print(kth_product(3, 3, 5))
```

```text
3
```

The table 3 × 3 sorted: 1, 2, 2, 3, 3, 4, 6, 6, 9. The fifth is 3. Correct.

But is the found `lo` really **in** the table? Yes: it is the first x with at least k numbers up to it. At x - 1 there were fewer. So at x, at least one was added, and that one is x itself.

Remember the sentence "**find the first x with at least k values up to it**". It also solves: the k-th smallest in a table with sorted rows and columns (LeetCode 378), and the k-th smallest distance of all pairs (719). Only the counting is different:

- **378:** begin in the lower left corner, as in `find_in_table` of lesson 11. If the number there is at most x, then so are all above it in this column: add them all, and go one to the right. Otherwise go one up. O(rows + columns) for one count.
- **719:** sort. For each right end, move the left end until the distance is at most x (lesson 9). Then add `right - left` pairs.

## Worked example

**Problem: Trips.** Several buses drive the same round. Bus i needs `times[i]` minutes and starts again at once. When have all together finished `total` trips? `[1, 2, 3]` and 5 trips: after 3 minutes (3 + 1 + 1). (On LeetCode: 2187, Minimum Time to Complete Trips. Medium.)

1. **First idea:** play it minute by minute. The limits say: up to 10 million trips, with up to 10 million minutes each. Impossible.
2. **Check easier than find?** After t minutes, bus i has done `t // times[i]` trips. Add them up. Yes.
3. **One-way road?** More time, never fewer trips. Yes.
4. **Borders:** at least 1. At most: the fastest bus does all alone, `min(times) * total`.
5. **Write it:**

```python title="time_for_trips.py"
def time_for_trips(times, total):
    lo, hi = 1, min(times) * total
    while lo < hi:
        mid = (lo + hi) // 2
        if sum(mid // t for t in times) >= total:
            hi = mid
        else:
            lo = mid + 1
    return lo

print(time_for_trips([1, 2, 3], 5), time_for_trips([2], 1))
```

```text
3 2
```

6. **Edges:** one bus and one trip: `lo = 1, hi = 2`. After 1 minute 0 trips, so 2. Correct.
7. **Cost:** at most 47 checks (log of 10^14) times the number of buses.

**What to say in an interview:** "Calculating it directly is hard, but I can check a given time in O(n), and more time is never worse. So I search the time."

## For the second visit

### Cutting a circle

> The parcels lie in a **circle**. Divide them into k groups of neighbours, so that the heaviest group is as light as possible. `[3, 6, 3]`, k = 2: as a row, 9 (`[3, 6]`, `[3]`). As a circle, 6: `[6]` and `[3, 3]` over the end.

Searching the answer stays the same. Only the check is harder: "are k groups enough with this limit?" In a row, one begins on the left and fills greedily. In a circle, **nobody knows where the first cut must be**. Trying all n beginnings, with up to n groups each, costs n² for every single check.

Two ideas. First: write the list **twice**. Then every circle is a piece of length n: `3 6 3 3 6 3`. Now write down, for each place, where the next cut would be if a group begins here:

```algo
title [3, 6, 3] twice, limit 6. Where does the group end that begins here?
grid 3 6 3 3 6 3 / 1 2 4 4 5 6
cols 0 1 2 3 4 5
names weight next_cut
step From place 0, only the 3 fits. The next group begins at 1. | mark blue 0:0; green 1:0
step From place 2, two parcels fit: 3 + 3. The next group begins at 4. | mark blue 0:2,0:3; green 1:2
step Begin at 0: 0, 1, 2. After two groups I am at 2. A whole circle would be 3. Not enough. | mark orange 1:0,1:1
step Begin at 1: 1, 2, 4. After two groups I am at 4 = 1 + 3. Once round: it works. | mark green 1:1,1:2 | note limit 6 is enough
```

Second: do not make k single jumps. **Two jumps, one after the other, are again a table of jumps:** `next[next[i]]`. From it come 4 jumps, 8 jumps, and k is put together from these, as in `power` from lesson 4. For k = 5, which is 4 + 1:

| `left` | What happens | `jump` now makes | Everybody has made |
| --- | --- | --- | --- |
| 5, odd | everybody makes the jump once | 1 jump | 1 |
| 2, even | nothing, only double the table | 2 jumps | 1 |
| 1, odd | everybody makes the jump once | 4 jumps | 1 + 4 = 5 |

In the program, `place[i]` says where somebody stands who began at place i. At first, everybody stands at their own beginning. `[jump[p] for p in place]` lets all of them jump at the same time.

```python title="lightest_circle.py"
def lightest_circle(weights, k):
    n, twice = len(weights), weights * 2

    def works(limit):
        jump, end, total = [], 0, 0
        for i in range(2 * n):                       # a window: where does the group from i end?
            while end < 2 * n and total + twice[end] <= limit:
                total += twice[end]
                end += 1
            jump.append(end)
            total -= twice[i]
        jump.append(2 * n)                           # behind the end, nobody moves any more
        place, left = list(range(2 * n + 1)), k
        while left:
            if left % 2:
                place = [jump[p] for p in place]
            jump = [jump[j] for j in jump]           # twice as many jumps at once
            left //= 2
        return any(place[i] >= i + n for i in range(n))

    low, high = max(weights), sum(weights)
    while low < high:
        middle = (low + high) // 2
        if works(middle):
            high = middle
        else:
            low = middle + 1
    return low

print(lightest_circle([3, 6, 3], 2), lightest_circle([1, 2, 3, 4, 5], 3))
```

```text
6 6
```

One check costs O(n · log k) for the doubling. The search needs log(sum) checks. Together O(n · log k · log(sum)), in place of n² for each check.

**The signal:** "circle" together with "divide into k parts" or "cover with as few as possible". (The heaviest part can also be searched for in a **tree** that is cut into k pieces: guess the limit, walk from the leaves up, and let each child report the weight that still hangs on it. As long as a node is too heavy, cut off its heaviest child, and count the cuts.)

(Another way out for the circle, if the parts are short: every division has a cut inside or at the end of any piece that is too heavy for one group. So take the shortest such piece, and try only the beginnings in it.)

## Demo lab

1. Solve `slowest_speed`, `smallest_truck` and `widest_distance` with the judge.
2. Count the checks: let `slowest_speed` print each speed that it tries, for boxes of up to a billion pieces. How many lines are there?
3. In `widest_distance`, exchange `lo - 1` for `lo` and see what the judge says.

<details>
<summary>What you should see</summary>

Step 2: at most 30 lines, because 2 multiplied 30 times is about a billion. If you make the numbers a thousand times larger, only 10 lines are added.

Step 3: the answer is one too large, always. If your result is wrong by exactly one everywhere, you have found the first False, but returned it as if it was the last True.

</details>

## Exercises

**Recall**

1. What must be true so that you may search the answer?
2. What does `lo - 1` mean when you search the last possible one?
3. Which two signal words almost always mean this pattern?

**Apply**

4. **Easy: Root.** `python3 judge.py whole_root`.
5. **Hard: k-th in the table.** `python3 judge.py kth_product`.
6. `bloom[i]` is the day on which flower i opens. For one bunch you need `size` open flowers side by side. On which day can you make `bunches` bunches, at the earliest? `[1, 10, 3, 10, 2]`, 3 bunches of 1 flower: day 3. (On LeetCode: 1482. Medium.)

**Troubleshoot**

7. The truck search returns 9, but the heaviest parcel weighs 10. Which border is wrong?
8. A search in decimal numbers with `while hi - lo > 1e-9` never ends for numbers of about 10^12. Why?
9. A colleague wants to find the best price: a price that is too low brings little, one that is too high, too. They search with "is the profit at least x?" over the price. Why does this not work?

**Design**

10. You want to find the largest number of users which your service can stand. One test takes 10 minutes and gives slightly different results each time. How do you proceed?
11. A list of files must be split among 8 workers, in the given order, so that the slowest is done as early as possible. Which problem of this page is it?
12. When is it better not to search, but to sort all possible answers and take the right one?

<details>
<summary>Solutions</summary>

1. If x is enough, everything larger must be enough as well (or everything smaller, in the other direction). And the check must be quick.
2. `lo` is the first impossible one. The one before it is the last possible.
3. "Minimise the maximum" and "maximise the minimum".
4. See [Roots](#roots).
5. See [The k-th smallest](#the-k-th-smallest-without-a-list).
6. Search the day. Check: count open flowers in a row, and after `size` of them begin a new bunch:

   ```python title="flowers.py"
   def earliest_day(bloom, bunches, size):
       if bunches * size > len(bloom):
           return -1

       def enough(day):
           made = row = 0
           for b in bloom:
               row = (row + 1) if b <= day else 0
               if row == size:
                   made += 1
                   row = 0
           return made >= bunches

       lo, hi = min(bloom), max(bloom)
       while lo < hi:
           mid = (lo + hi) // 2
           if enough(mid):
               hi = mid
           else:
               lo = mid + 1
       return lo

   print(earliest_day([1, 10, 3, 10, 2], 3, 1), earliest_day([1, 10, 3, 10, 2], 3, 2))
   ```

   ```text
   3 -1
   ```

7. The lower one. `lo` must be `max(weights)`.
8. Near 10^12, neighbouring floats are about 0.0001 apart. The distance can never become smaller than that. Use a fixed number of rounds.
9. The answers are F F T T T F F: not a one-way road, but a mountain. If there is exactly one summit, search it as in `find_peak` (lesson 16), or with a so-called ternary search.
10. Double first: 100, 200, 400, until it fails. Then halve in between. Repeat each test, for example three times, and take the median, because one wrong answer sends the search into the wrong half for good. And stop when the range is small enough: "between 700 and 750" is a good answer.
11. The smallest truck. The parcels are the files, the days are the workers, and the load is the time.
12. When there are only few possible answers, for example the values of the list. Then sort them and do a binary search over this list. This also guarantees that the result is a value that exists.

</details>

## Break-fix scenario

Time limit: 10 minutes. The bench program works in the test: places `[1, 2, 4, 8, 9]` with 3 guests gives 3. For the places `[1, 5]` and 2 guests, it says 3 instead of 4.

```python title="broken.py"
def widest_distance(places, guests):
    places = sorted(places)

    def possible(distance):
        count, last = 1, places[0]
        for p in places:
            if p - last >= distance:
                count += 1
                last = p
        return count >= guests

    lo, hi = 1, places[-1] - places[0]
    while lo < hi:
        mid = (lo + hi) // 2
        if not possible(mid):
            hi = mid
        else:
            lo = mid + 1
    return lo - 1
```

Test it with `python3 judge.py widest_distance broken/17.py`. What does this search assume about the first `hi`? Is it true?

<details>
<summary>Solution</summary>

When you look for the first **impossible** distance, `hi` must be one that is surely impossible. `places[-1] - places[0]` is still possible for two guests. So `hi` must be larger by one.

The example did not show it, because its answer lies in the middle. **Test with an answer that lies at the border:** two guests take the two outermost places.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What is searched on this page?
- A value in a sorted list
+ The answer itself, in a range of possible answers
- The best algorithm

? Boxes `[4, 4]`, 4 hours. What is the smallest speed? Type the number.
= 2
! Each box takes 2 hours.

? What must the check `enough(x)` be like?
- It must return the best x
+ It says yes or no, and after the first yes it stays yes
- It must be O(1)

? Parcels `[7, 2, 5]`, 1 day. What must the truck carry? Type the number.
= 14
! Everything at once.

? What is the lowest sensible `lo` for the truck?
- 1
- The average
+ The heaviest parcel
! It has to fit in somehow.

? The row is T T T F F. You search the first False and get place `lo`. Where is the last True?
- At `lo`
+ At `lo - 1`
- At `lo + 1`

? The answers lie between 1 and 1,000,000, one check costs n steps. What is the cost?
+ About 20 * n
- About 1,000,000 * n
- About n²

? `whole_root(30)` returns what? Type the number.
= 5
! 5 * 5 = 25, 6 * 6 = 36.

? How do you write "a divided by b, rounded up" with whole numbers?
- `a // b`
+ `(a + b - 1) // b`
- `a // b + 1`
! `a // b + 1` is wrong if it divides evenly.

? "Seat the guests so that the smallest distance is as large as possible." What do you check?
- All ways to seat them
+ Whether a given distance is possible for all guests
- The average distance
```

## Common mistakes

- **Searching without a one-way road.** Try three values in your head: does it really stay "yes"?
- **Wrong borders.** `hi` must surely work (first True) or surely not work (last True).
- **`lo` instead of `lo - 1`** when looking for the last possible one.
- **Rounding with floats**: `ceil(a / b)` is wrong for very large numbers.
- **A check that is too slow.** It runs 30 to 50 times.

## In production

- **Capacity:** the smallest number of servers, the largest batch, the shortest interval that a system still stands.
- **Compression and pictures:** "the best quality with a file below 200 KB" is a search over the quality.
- **Percentiles from histograms:** monitoring systems do not store all times, but counts "at most x". They find the 99th percentile with "the first x with at least 99% up to it". And beware with several servers: the average of their 99th percentiles means nothing. **Histograms can be added, percentiles cannot.** So add the counts of all servers, border by border, and ask the sum. This only works if all use the same borders. If each border is 1.1 times the one before, the answer is at most 10% too high (or about 5% off, if you name the middle of the last step), and about 120 borders reach from 1 millisecond to 100 seconds.
- **Real tests waver.** Repeat them, and don't trust one measurement.

## The same idea in other languages

- **[Go](/programming/go/05-slices/):** `sort.Search(n, enough)` does it in one line, for answers from 0 to n - 1.
- **[Rust](/programming/rust/16-collections/):** there is no function for ranges of numbers, so write the four lines. Take `u64`, because sums get large.
- **Java, C, C++:** `mid * mid` and the sum in the check overflow easily. Use 64-bit numbers (`long`).

## Oral questions

1. *What does "search the answer" mean?* Strong answer: check easier than find, one-way road, borders, first True. ([The recipe](#the-recipe))
2. *How do you know that it is allowed?* Strong answer: monotony, if x is enough then x + 1 too; a counterexample is a mountain. ([Exercises](#exercises), number 9)
3. *Explain "maximise the minimum" with an example.* Strong answer: guests on a bench, greedy check, last possible one. ([The other way round](#the-other-way-round-the-largest-that-is-still-possible))
4. *The k-th smallest of 600 million numbers, without storing them?* Strong answer: count how many are at most x, first x with at least k, why x occurs. ([The k-th smallest](#the-k-th-smallest-without-a-list))
5. *What is the cost?* Strong answer: cost of the check times log of the range, not of n. ([The recipe](#the-recipe))

## Cheat sheet

| Task | Code |
| --- | --- |
| Smallest that is enough | First True, `hi` surely enough, result `lo` |
| Largest that is possible | First False, `hi` surely impossible, result `lo - 1` |
| Round up | `(a + b - 1) // b` |
| Truck, split a list | `lo = max(w)`, `hi = sum(w)`, count the trips |
| Smallest distance | Sort, seat greedily, count |
| Root | First x with `x * x > n`, minus 1, or `math.isqrt` |
| Decimal numbers | 100 rounds, `lo = mid` or `hi = mid` |
| k-th smallest | First x with "how many are at most x" >= k |
| Cost | Check * log(range) |

## Primary sources

- [cp-algorithms: binary search](https://cp-algorithms.com/num_methods/binary_search.html)
- [Python: `math.isqrt`](https://docs.python.org/3/library/math.html#math.isqrt)
- [Prometheus: `histogram_quantile`](https://prometheus.io/docs/prometheus/latest/querying/functions/#histogram_quantile)

```next
You turn "find the best" into "is this enough?", and thirty questions replace a billion.
All of this needs order. And who makes the order? Mira tips a box of 200 old receipts onto the table. "By date, please," she says. Lena begins to push them around, and after ten minutes she has 30. "There are at least six ways to do this," says the guest. "You have chosen the oldest one."
/programming/dsa/18-sorting-algorithms/ | Sorting algorithms
```
