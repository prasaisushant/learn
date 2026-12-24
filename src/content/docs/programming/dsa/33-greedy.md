---
title: Greedy algorithms
description: Take what looks best now, and never regret it. When this is allowed, how to prove it, and how to find the counterexample when it is not.
sidebar:
  label: Greedy algorithms
  order: 33
---

*Tested with Python 3.14.6. Time: about 110 minutes with the lab.*

```story
Coins of 1, 3 and 4, and the sum is 6. Lena takes the largest one, 4. Two are left. 1, and 1 again. "Three coins."
The guest puts two threes on the counter.
Lena looks at them for a long time. "But with real coins, it has always worked."
"With real coins, yes. They were made like that. The question is never whether being greedy feels right. The question is whether you can **prove** it."
```

```guess
? When may you always take the best next step, without ever looking back?
- Always, if the step is really the best
- Never
+ If it can be shown that some best solution begins with this step
! It need not be the only best solution. It is enough that you do not lose anything by it. This sentence is the core of every proof on this page.
```

## The basics first

### Take the best, and never look back

A **greedy** algorithm decides step by step, takes what looks best at this moment, and does not look ahead. In its simple form it also never takes a decision back. So it is short and very quick. And it is often **wrong**. (There is a stronger form that **may** correct itself, with the help of a heap: [greedy with regret](#greedy-with-regret).)

You have already used it several times, where it is right:

- **As many meetings as possible:** take the one that ends first (lesson 19).
- **The cheapest network:** take the cheapest cable (lesson 30).
- **Shortest paths:** the nearest node is final (lesson 29).

### Jump to the end

> From place i, you may jump up to `jumps[i]` places forward. How few jumps are needed to the last place? `[2, 3, 1, 1, 4]` gives 2. (On LeetCode: 45, Jump Game II, and 55, Jump Game. Medium.)

You could try all jumps. But look at it like this: with the first jump, I can reach places 1 to 2. **Where** I land there, I need not decide yet. I only ask: "How far could I get from any of these places with the next jump?"

```algo
title How far do I get with each jump?
array 2 3 1 1 4
step I stand at 0. With one jump, I reach up to 2. | at i=0 | mark blue 0; green 1,2
step I look at all places I could be at: from 1, I get to 4. From 2, to 3. The best is 4. | at i=1 | mark blue 1,2; green 3,4
step I am at the end of what one jump reaches. So a second jump is needed now. It reaches up to 4: the end. | at i=2 | mark blue 1,2; orange 4 | note 2 jumps
```

```python title="fewest_jumps.py"
def fewest_jumps(jumps):
    count = 0
    border = 0                 # so far do I get with count jumps
    farthest = 0               # so far with one more
    for i in range(len(jumps) - 1):
        farthest = max(farthest, i + jumps[i])
        if i == border:
            if farthest == i:
                return -1      # stuck
            count += 1
            border = farthest
    return count

print(fewest_jumps([2, 3, 1, 1, 4]), fewest_jumps([3, 2, 1, 0, 4]))
```

```text
2 -1
```

**Why is it correct?** Greater reach is never a disadvantage: whoever gets as far as 4 also gets to every place before it. So for each number of jumps, only the greatest reach counts. It is a BFS in which each level is a piece of the list.

**The same thought for ranges.** "Clips cover pieces of a film, from second a to second b. How few clips cover the whole film from 0 to `end`?" (LeetCode 1024. Also 1326, taps along a garden.) I stand at the first second that is not covered yet. Some clip must cover it, so it must have begun by now. Of all those, take the one that reaches **farthest**. The jumps above were exactly this: from place i, the range from i to i + jump.

```python title="fewest_clips.py"
def fewest_clips(clips, end):
    clips = sorted(clips)
    count = here = i = 0
    while here < end:
        farthest = here
        while i < len(clips) and clips[i][0] <= here:     # all that have begun
            farthest = max(farthest, clips[i][1])
            i += 1
        if farthest == here:
            return -1                                     # a gap
        here = farthest
        count += 1
    return count

print(fewest_clips([[0, 4], [2, 8], [3, 6], [7, 10]], 10), fewest_clips([[0, 2], [3, 5]], 5))
```

```text
3 -1
```

**The signal:** "as few ranges as possible", and each place must be covered.

(And if each place needs **k** ranges at the same time? See [the end of the page](#and-if-each-place-needs-k-ranges).)

:::tip[First visit?]
Take `fewest_jumps`, the proof by exchange, and the habit of looking for a counterexample. The sweets and the short code are for the second visit. The first unfinished place, greedy with regret, and work on two machines come after that.
:::

## Why this matters

A scheduler distributes containers among servers. It takes each container, and puts it on the server with the most free space. That is greedy. It is not perfect: sometimes a container does not fit any more, although it would have with a better distribution. But it takes milliseconds and not years, and nobody has to know all containers in advance. Kubernetes works like this.

In practice, greedy methods are used for two reasons: because they are **proved** to be right, or because "good and quick" is enough. You should always know which of the two you are doing.

## Objectives

After this page you can:

- say what makes a greedy step safe
- prove it with an exchange argument, in three sentences
- find counterexamples systematically
- solve jumps, filling stations, cutting and sharing out
- explain how compression with short codes works
- decide between greedy, dynamic programming and trying everything

## Prerequisites

- [Sorting as a tool](/programming/dsa/19-sorting-to-solve/): intervals
- [Heaps](/programming/dsa/23-heaps/): always the smallest

## Mental model

```mermaid
flowchart TB
  A["idea: always take the ..."] --> B["look for a counterexample, 3 to 5 elements"]
  B -->|found| C["not greedy: dynamic programming or trying"]
  B -->|not found| D["proof: exchange the first step"]
  D -->|works| E["write it: usually sort, then one walk"]
  D -->|does not work| C
```

**The exchange argument, in three sentences:**

1. Take any best solution that does **not** begin with my step.
2. Exchange its first step for mine, and show that it stays allowed and gets no worse.
3. So there is a best solution that begins with my step. The same holds for the rest.

If you get stuck at sentence 2, you have usually just found the counterexample.

## In depth

### Coins: a warning

```python title="coins_greedy.py"
def greedy_coins(coins, amount):
    used = []
    for coin in sorted(coins, reverse=True):
        while amount >= coin:
            amount -= coin
            used.append(coin)
    return used if amount == 0 else None

print(greedy_coins([1, 2, 5, 10, 20, 50], 85))
print(greedy_coins([1, 3, 4], 6))
print(greedy_coins([3, 5], 9))
```

```text
[50, 20, 10, 5]
[4, 1, 1]
None
```

The second line should be `[3, 3]`, the third `[3, 3, 3]`. With euros or dollars, it works. In general, it is **wrong**, and for the coins 3 and 5 it does not even find a solution. The right way is in lesson 34.

**How to look for counterexamples:**

- Let the greedy step leave something behind that is hard to use (the remaining 2).
- Two medium ones against one large one.
- Equal values, and values at the edge.
- Best of all: a small program that tries everything, and compares with random small inputs: the stress test from [lesson 1](/programming/dsa/01-what-is-an-algorithm/).

### The filling station

> Filling stations stand in a circle. At station i, you get `fuel[i]`, and the way to the next one costs `cost[i]`. Where must you start to get all the way round? (On LeetCode: 134, Gas Station. Medium.)

First idea: try each start, O(n²). Two observations make one walk out of it:

1. **If there is less fuel than cost in total, it is impossible.** Otherwise there is always a start (the reason comes below).
2. **If I start at a and run dry on the way to b + 1, then no station between a and b is a good start either.** Why? I arrived at each of them with a tank that was not negative. Whoever starts there has an empty tank, and so gets no further than I did.

So jump at once behind the place where it failed:

```python title="where_to_start.py"
def where_to_start(fuel, cost):
    if sum(fuel) < sum(cost):
        return -1
    start = tank = 0
    for i in range(len(fuel)):
        tank += fuel[i] - cost[i]
        if tank < 0:
            start = i + 1
            tank = 0
    return start

print(where_to_start([1, 2, 3, 4, 5], [3, 4, 5, 1, 2]), where_to_start([2, 3, 4], [3, 4, 3]))
```

```text
3 -1
```


**Why is there always a start, if the total is enough?** Look at the differences `fuel - cost` of the first example: -2, -2, -2, +3, +3. The walk tears three times, and each piece that it throws away has a **negative** sum: together -6. The total is not negative, so the rest, from `start` to the end, must bring in at least what the thrown away pieces cost: +6. Beginning at `start`, the car first collects this +6 without ever running dry (otherwise the walk would have torn again), and then it pays for the -6. That is why one walk is enough, and nobody has to drive past the end and round again.

The code is trivial. The second observation is the solution. In an interview, say it aloud before you write.

### Cut as often as possible

> Cut a text into as many pieces as possible, so that no letter occurs in two pieces. (On LeetCode: 763, Partition Labels. Medium.)

If a piece begins with `a`, it must reach at least to the **last** `a`. And all letters on the way there push the end further out. As soon as you stand at the end, cut:

```python title="cut_text.py"
def cut_text(text):
    last = {c: i for i, c in enumerate(text)}
    result = []
    begin = end = 0
    for i, c in enumerate(text):
        end = max(end, last[c])
        if i == end:
            result.append(end - begin + 1)
            begin = i + 1
    return result

print(cut_text("ababcbacadefegdehijhklij"))
```

```text
[9, 7, 8]
```

`{c: i for i, c in enumerate(text)}` overwrites earlier places, so the last one remains. Why greedy? Cutting as early as possible never harms: what is left is longer, and can be cut at least as often.

### Pay every amount

> You have some coins. How few must you add, so that every amount from 1 to n can be paid? `[1, 5, 10]`, n = 20: 2. (On LeetCode: 330, Patching Array. Hard.)

Keep one sentence true: **every amount below `gap` can be paid.** If the next coin is at most as large as `gap`, then with it, every amount below `gap + coin` works. If it is larger, `gap` itself cannot be paid. Then add the coin with exactly this value. No other one reaches farther, and `gap` doubles.

```python title="add_coins.py"
def add_coins(coins, n):
    gap, i, added = 1, 0, 0
    while gap <= n:
        if i < len(coins) and coins[i] <= gap:        # coins are sorted
            gap += coins[i]
            i += 1
        else:
            gap += gap                                # add the coin `gap`
            added += 1
    return added

print(add_coins([1, 5, 10], 20), add_coins([1, 3], 6))
```

```text
2 1
```

### Sweets: from two sides

> Each child gets at least one sweet. Whoever has more points than a neighbour gets more sweets than this neighbour. How few are enough? (On LeetCode: 135, Candy. Hard.)

Looking at both neighbours at once is confusing. So **split the rule in two**: first only the left neighbour, then only the right one:

```algo
title Points 1 0 2 3 1
grid 1 0 2 3 1 / 1 1 1 1 1 / _ _ _ _ _
names points from_left final
step Everybody gets one. | mark blue 1:0-1:4
step From the left: whoever has more points than the left neighbour gets one more than them. | set 1:2=2 1:3=3 | mark green 1:2,1:3
step From the right: whoever has more than the right neighbour needs more than them. Take the larger of the two numbers. | set 2:4=1 2:3=3 2:2=2 2:1=1 2:0=2 | mark green 2:0; blue 2:1-2:4 | note 2 + 1 + 2 + 3 + 1 = 9
```

```python title="sweets.py"
def sweets(points):
    n = len(points)
    share = [1] * n
    for i in range(1, n):
        if points[i] > points[i - 1]:
            share[i] = share[i - 1] + 1
    for i in range(n - 2, -1, -1):
        if points[i] > points[i + 1]:
            share[i] = max(share[i], share[i + 1] + 1)
    return sum(share)

print(sweets([1, 0, 2, 3, 1]), sweets([1, 2, 2]))
```

```text
9 4
```

After the first walk, the left rule holds with as few as possible. The second one repairs the right rule, and `max` never destroys the left one. "From the left and from the right" is an old friend from lesson 10.

## Worked example

**Problem: A short code.** A text consists of letters with these frequencies: A 5, B 1, C 1, D 2. Each letter gets a code of 0 and 1. Frequent letters should have short codes. And no code may be the beginning of another one, otherwise the text cannot be read back. What is the shortest total length?

1. **A simple solution:** 2 bits for each letter. 9 letters, 18 bits.
2. **Idea:** A = `0`, D = `10`, B = `110`, C = `111`. 5 · 1 + 2 · 2 + 1 · 3 + 1 · 3 = 15 bits.
3. **How do you find this in general?** Draw it as a tree: left 0, right 1, letters only in the leaves. Rare letters may lie deep.

   ```algo
   title From the bottom up: always join the two rarest
   node B 58,3 "B 1"
   node C 88,3 "C 1"
   node D 45,2 "D 2"
   node A 22,1 "A 5"
   node x 73,2 "2"
   node y 58,1 "4"
   node z 40,0 "9"
   step Four letters with their frequencies. The two rarest are B and C. | mark blue A,B,C,D
   step Join them: a new "letter" with 1 + 1 = 2. | link x>B "0" ; x>C "1" | mark green x; gray B,C; blue A,D
   step The two rarest are now D (2) and the new one (2). Join them: 4. | link y>D "0" ; y>x "1" | mark green y; gray B,C,D,x; blue A
   step Only A (5) and the 4 are left. Join them: 9. This is the root. | link z>A "0" ; z>y "1" | mark green z; gray A,B,C,D,x,y
   step Read the codes from the top: A = 0, D = 10, B = 110, C = 111. No code is the beginning of another one, because letters are only at the ends. | mark blue A,B,C,D | note 2 + 4 + 9 = 15 bits
   ```

4. **Greedy step (Huffman, 1952):** the **two rarest** must lie at the very bottom, side by side. So put them together into one new "letter" with the sum of their frequencies. Repeat until one is left.
5. **Why is this allowed?** Exchange: if somebody else lay at the bottom, exchange them with the rarest one. The frequent one moves up, the rare one down, and the text becomes shorter, or stays the same.
6. **"Always the two smallest":** a heap.
7. **The length:** each time two are put together, all letters below get one bit longer. So simply add up the sums.

```python title="shortest_code.py"
import heapq

def shortest_code(counts):
    heap = list(counts)
    heapq.heapify(heap)
    total = 0
    while len(heap) > 1:
        both = heapq.heappop(heap) + heapq.heappop(heap)
        total += both
        heapq.heappush(heap, both)
    return total

print(shortest_code([5, 1, 1, 2]))
```

```text
15
```

By hand: 1 + 1 = 2. Then 2 + 2 = 4. Then 4 + 5 = 9. Together 15.

This code is in ZIP, gzip, PNG and JPEG. The same pattern "always the two smallest" solves: join ropes as cheaply as possible (1167).

**And if k pieces are joined at a time?** Each step takes k away and puts 1 back, so it removes k - 1. If this does not come out evenly at the end, one step must be a smaller one. It has to be the **first** one, where the pieces are cheapest. The trick: add pieces with 0 until `(n - 1) % (k - 1) == 0`. Then always join the k smallest.

**Two more orders worth knowing:**

- **Jobs with a length and an importance,** each waiting minute costs its importance. Which one first? Compare two **neighbours**: exchanging them changes nothing for all the others. A before B is better if `length_a * weight_b < length_b * weight_a`. So sort by weight / length, the largest first. This works for many questions of the form "in which order?": exchange two neighbours, and see when it gets better.
- **Rebuilding a queue** from "how many taller ones stand in front of me?" (406): the tallest first, see [lesson 19](/programming/dsa/19-sorting-to-solve/).

## For the second visit

- **As few sets as possible that together contain everything** ("which 5 of 100 languages reach all guests?"): always take the one that brings the most **new** ones. This is not always the best. But one can prove how bad it is at worst. If k sets are enough, one of them contains at least 1/k of what is still missing. So each step makes the rest smaller by this share, and after about k · ln(n) steps, everything is covered. Finding the exact answer is NP-hard.
- **As few exchanges of neighbours as possible until the text is a mirror text** (LeetCode 2193): take the leftmost letter, find its partner that stands furthest to the right, and bring it to the right end. Then both ends are finished. A letter without a partner belongs in the middle. The outermost pair first is right, because these two must pass all the others anyway.
- **Duels** (LeetCode 870): your strongest against their strongest, if you win. If not, sacrifice your weakest there.
- **From the goal back** (LeetCode 991, "double or subtract 1"): forwards, there are two choices at every step. Backwards, the step is forced as long as the goal is **larger** than the start: halve an even number, add 1 to an odd one. (An odd number cannot have been doubled.) As soon as it is not larger any more, only adding 1 is left: `start - goal` further steps.

### And if each place needs k ranges?

"In each hour, k people must be on duty. Here are the shifts that are offered. How few must be booked?" The thought is the same. Go from hour to hour. As long as this hour has too few people, book the shift that lasts **longest**, among all that have begun. Now a shift that was not booked can still become useful later, so the offers wait in a heap, the latest end on top (lesson 23):

```python title="fewest_shifts.py"
import heapq

def fewest_shifts(shifts, hours, k):                # shift [a, b]: on duty in the hours a to b - 1
    shifts = sorted(shifts)
    offers, i = [], 0                               # the ends, stored negative: the latest on top
    leaves = [0] * (hours + 1)                      # how many booked ones stop at this hour
    on_duty = booked = 0
    for hour in range(hours):
        on_duty -= leaves[hour]
        while i < len(shifts) and shifts[i][0] <= hour:
            heapq.heappush(offers, -shifts[i][1])
            i += 1
        while on_duty < k:
            if not offers or -offers[0] <= hour:
                return -1                           # nobody is left who is still here now
            end = -heapq.heappop(offers)
            leaves[min(end, hours)] += 1
            on_duty += 1
            booked += 1
    return booked

print(fewest_shifts([[0, 3], [0, 2], [1, 5], [2, 5], [3, 4]], 5, 2))
```

```text
4
```

```algo
title k = 2 people in each hour
grid _ _ _ _ _ / _ _ _ _ _ / _ _ _ _ _ / _ _ _ _ _ / _ _ _ _ _
cols h0 h1 h2 h3 h4
names 0-3 0-2 1-5 2-5 3-4
row on_duty: 0 0 0 0 0
step Hour 0: only the first two shifts have begun. Both are needed. | mark green 0:0-0:2,1:0,1:1 | row on_duty: 2 2 1 0 0
step Hour 1: two are here. The offer 1-5 goes into the heap. | mark green 0:0-0:2,1:0,1:1; gray 2:1-2:4 | row on_duty: 2 2 1 0 0
step Hour 2: only one is left. Book an offer that lasts longest: until 5. | mark green 0:0-0:2,1:0,1:1,2:1-2:4; gray 3:2-3:4 | row on_duty: 2 3 2 1 1
step Hour 3: again only one. The offers are 2-5 and 3-4. The longer one is better: it also covers hour 4. | mark green 0:0-0:2,1:0,1:1,2:1-2:4,3:2-3:4; gray 4:3 | row on_duty: 2 3 3 2 2 | note 4 shifts
```

### The first unfinished place decides

> A row of numbers must become all 0. One move subtracts 1 from k neighbours at once. How few moves? `[1, 2, 2, 1]`, k = 3: 2. (Relatives on LeetCode: 995, 1526.)

It looks as if many orders were possible. But look at the **first** place. Only one move can change it: the one that begins there. (A move that begins earlier does not exist.) So the number of these moves is **forced**. After that, the first place is finished, and the second one is the first: the same again. If a number falls below 0, or a move no longer fits into the row, it is impossible.

```algo
title [1, 2, 2, 1], k = 3
array 1 2 2 1
step Place 0 needs 1. Only the move from place 0 can do it: once. | mark orange 0; blue 1,2
step Then 1 and 1 are left behind it. | array 0 1 1 1 | mark green 0; blue 1,2
step Place 1 needs 1: once from here. | mark green 0; orange 1; blue 2,3
step Everything is 0. | array 0 0 0 0 | mark green 0-3 | note 2 moves
```

Subtracting from k numbers each time would cost n · k. But a move only affects places **further on**. So one variable says how much is being subtracted right now, and a list says where it ends. That is the difference array of lesson 10, written and read in the same walk:

```python title="fewest_presses.py"
def fewest_presses(nums, k):
    ends = [0] * (len(nums) + k + 1)          # how many moves stop working at this place
    now = moves = 0                           # now: so many moves work on the present place
    for i, x in enumerate(nums):
        now -= ends[i]
        need = x - now
        if need < 0 or need > 0 and i + k > len(nums):
            return -1
        now += need
        ends[i + k] += need
        moves += need
    return moves

print(fewest_presses([1, 2, 2, 1], 3), fewest_presses([1, 1, 1, 1], 3))
```

```text
2 -1
```

The two relatives: in 995, a move turns 0 into 1 and back, so a place is wrong if an odd number of moves works on it right now. In 1526, a move may have **any** length. Then only the rises cost something: where the row goes up from 2 to 5, three new moves must begin. So add up all rises.

**The signal:** the order of the moves does not matter, and only one of them can still repair the place at the edge. Then nothing has to be chosen: every step is forced.

### Greedy with regret

> Each course has a length in days and a last day by which it must be finished. You can only do one at a time. How many can you complete? `[[3, 4], [4, 7], [2, 8], [2, 9]]` (length, last day): 3. (On LeetCode: 630, Course Schedule III. Hard.)

In which order? By the last day, the earliest first: if a selection can be done at all, it can be done in this order. But **which ones** to take? "Always the shortest" and "always the next one" both have counterexamples. A choice that looks good today may block two others tomorrow.

The way out: **take each one first. If it becomes too much, throw out the worst of all taken so far.** The worst is the longest one, and a max-heap knows it:

```algo
title Courses (length, last day): (3, 4) (4, 7) (2, 8) (2, 9)
array 3 4 2 2
row last day: 4 7 8 9
step Take 3 days. The clock is at 3, allowed is 4. | mark green 0 | row last day: 4 7 8 9 | row clock: 3
step Take 4 days. The clock is at 7, allowed is 7. | mark green 0,1 | row last day: 4 7 8 9 | row clock: 7
step Take 2 days. The clock would be at 9, but only 8 is allowed. | mark green 0,1; red 2 | row last day: 4 7 8 9 | row clock: 9
step Regret: throw out the longest, the 4. Still two courses, but the clock is only at 5 now. | mark green 0,2; gray 1 | row last day: 4 7 8 9 | row clock: 5
step Take 2 days: 7, allowed is 9. | mark green 0,2,3; gray 1 | row last day: 4 7 8 9 | row clock: 7 | note three courses
```

```python title="most_courses.py"
import heapq

def most_courses(courses):
    taken, clock = [], 0                          # a max-heap of lengths
    for length, last_day in sorted(courses, key=lambda c: c[1]):
        heapq.heappush(taken, -length)
        clock += length
        if clock > last_day:
            clock += heapq.heappop(taken)         # the longest one goes out (it is stored negative)
    return len(taken)

print(most_courses([[3, 4], [4, 7], [2, 8], [2, 9]]))
```

```text
3
```

**Why is it right?** The invariant is: after each course, I have the **largest possible number**, and among all selections with this number the one with the **least time used**. Throwing out the longest keeps the number and saves the most time. More free time is never a disadvantage for what comes later. This is the proof by exchange again.

**How do you recognise it?** Three signs together:

- Things come in a **fixed order** (by time, by place, by last day).
- There is a **stock** that must not go below zero or above a limit (time, money, fuel, ladders).
- You ask for "as many as possible" or "as little as possible", and a choice may turn out wrong **later**.

Then ask: "Which of my earlier choices would I most like to exchange now?" This one must lie on top of a heap. Some relatives:

- **Fuel on the way** (871, Minimum Number of Refueling Stops. Hard.): drive past every station, but put its fuel into a max-heap: "I could have filled up there." Only when the tank is empty, do it afterwards, with the largest one.
- **Bricks and ladders** (1642): give each climb a ladder. If there are too few, exchange the smallest climb for bricks. (A min-heap of the climbs with ladders.)
- **Coupons:** each thing has a price and a cheaper price with a coupon, and there are k coupons. Always buy the next thing in the cheapest of two ways: the normal price, or the coupon price of something plus "one free coupon". A free coupon costs nothing at first. Later, it costs what it takes to give it back: price minus coupon price of something that uses one. So three heaps: normal prices, coupon prices, and costs of a coupon.
- **A certain stock before, a cost afterwards:** a room needs at least the strength `need`, and costs `cost`. In how many rooms can you win, beginning with the strength s? First take all rooms that **give** strength, the smallest need first. The others look like a new problem, but they have a hidden last day: this room can only be done if the cost of everything up to and including it is at most `s - need + cost`. So it is `most_courses` with the length `cost` and the last day `s - need + cost`.

**A share with regret.** Each day, you may buy one share, sell one, or do nothing. You may hold many. With 200,000 days, a DP over "how many do I have?" is too slow. So: remember all prices at which I **could** have bought, in a min-heap. If today is dearer than the smallest of them, take the profit. But perhaps tomorrow is even better? Then I want to undo today's sale. The trick: put today's price into the heap **a second time**. Whoever later "buys" at this price has in truth only taken back the sale: (6 - 2) + (9 - 6) = 9 - 2.

```python title="share_with_regret.py"
import heapq

def share_with_regret(prices):
    could_buy, profit = [], 0
    for price in prices:
        heapq.heappush(could_buy, price)
        if could_buy[0] < price:
            profit += price - heapq.heappop(could_buy)
            heapq.heappush(could_buy, price)          # so that this sale can be taken back
    return profit

print(share_with_regret([2, 6, 9]), share_with_regret([2, 3, 6, 9]))
```

```text
7 10
```

In the first list, 2 → 9 is 7, and the 6 was only a stop on the way. In the second one, (9 - 2) + (6 - 3) = 10.

### Two machines, one after the other

> Each cake must first be mixed, `m` minutes, and then baked, `b` minutes. There is one mixer and one oven. In which order is everything finished earliest? `[[3, 6], [5, 2], [1, 2]]` (mix, bake): 12.

The oven should get work early, and should not have to wait at the end. So: cakes that are **mixed quickly** go to the front, cakes that are **baked quickly** go to the back. This is *Johnson's rule*:

1. Cakes with m < b first, the smallest m first.
2. Then the others, the **largest** b first.

```python title="mix_and_bake.py"
def mix_and_bake(cakes):
    front = sorted(c for c in cakes if c[0] < c[1])
    back = sorted((c for c in cakes if c[0] >= c[1]), key=lambda c: -c[1])
    mixer = oven = 0
    for m, b in front + back:
        mixer += m                                 # the mixer never waits
        oven = max(oven, mixer) + b                # the oven waits for the mixer
    return oven

print(mix_and_bake([[3, 6], [5, 2], [1, 2]]))
```

```text
12
```

A trap: from exchanging two neighbours, one gets the comparison `min(m1, b2) < min(m2, b1)`. It is right, but as a sort order it contradicts itself when values are equal. The two groups do not have this problem.

**And with several machines of each kind?** n equal loads of laundry, washing machines with different speeds, then dryers with different speeds, and nobody has to wait in line. When is all of it dry?

- The washing alone is a heap: always give the next load to the machine that will be finished first. This gives n finishing times, from early to late.
- The drying is the same problem, **seen backwards from the end**. So the same program gives n times, how long before the end a load must be put into the dryer.
- Now pair them: the load that is washed **last** needs the **shortest** time after it. So the earliest with the longest, and so on. The largest sum is the answer.

```python title="laundry.py"
import heapq

def finish_times(n, speeds):
    heap = [(s, s) for s in speeds]                # (finished with the next load, speed)
    heapq.heapify(heap)
    times = []
    for _ in range(n):
        done, s = heap[0]
        times.append(done)
        heapq.heapreplace(heap, (done + s, s))
    return times

def laundry(n, washers, dryers):
    return max(w + d for w, d in zip(finish_times(n, washers), reversed(finish_times(n, dryers))))

print(finish_times(3, [2, 3]), finish_times(3, [4]), laundry(3, [2, 3], [4]))
```

```text
[2, 3, 4] [4, 8, 12] 14
```

**Pair the smallest with the largest** whenever the largest sum is to be as small as possible. (Exchange two pairs: the largest one never gets better if two large ones meet.)

## Demo lab

## Demo lab

1. Solve `fewest_jumps`, `where_to_start` and `cut_text` with the judge.
2. Write a program that looks for counterexamples: for the coins `[1, x, y]`, in which cases is greedy wrong? Compare with trying everything.
3. Print the codes for the letters of a text, not only the length. For this, put trees into the heap.

<details>
<summary>Solutions for steps 2 and 3</summary>

Step 3 first. An entry in the heap is `(count, number, tree)`. The running number decides if two counts are equal, so that Python never has to compare two trees. A tree is either one letter or a pair:

```python title="codes.py"
import heapq
from collections import Counter

def codes(text):
    heap = [(count, i, letter) for i, (letter, count) in enumerate(sorted(Counter(text).items()))]
    heapq.heapify(heap)
    number = len(heap)
    while len(heap) > 1:
        count1, _, left = heapq.heappop(heap)
        count2, _, right = heapq.heappop(heap)
        heapq.heappush(heap, (count1 + count2, number, (left, right)))
        number += 1

    result = {}
    def walk(tree, code):
        if isinstance(tree, str):
            result[tree] = code or "0"         # "0" if there is only one letter
        else:
            walk(tree[0], code + "0")
            walk(tree[1], code + "1")
    walk(heap[0][2], "")
    return result

print(codes("AAAAABCDD"))
```

```text
{'D': '00', 'B': '010', 'C': '011', 'A': '1'}
```

The codes can look different from those above (0 and 1 exchanged), but the total length is the same. Step 2:

```python title="hunt.py"
def best(coins, amount):
    few = [0] + [10**9] * amount
    for a in range(1, amount + 1):
        few[a] = min(few[a - c] for c in coins if c <= a) + 1
    return few[amount]

def greedy(coins, amount):
    count = 0
    for c in sorted(coins, reverse=True):
        count += amount // c
        amount %= c
    return count

for coins in ([1, 3, 4], [1, 5, 10], [1, 7, 10], [1, 2, 5, 10, 20, 50]):
    wrong = [a for a in range(1, 200) if greedy(coins, a) != best(coins, a)]
    print(coins, "first wrong at", wrong[0] if wrong else "none up to 199")
```

```text
[1, 3, 4] first wrong at 6
[1, 5, 10] first wrong at none up to 199
[1, 7, 10] first wrong at 14
[1, 2, 5, 10, 20, 50] first wrong at none up to 199
```

The function `best` is the topic of the next lesson. Such a hunt takes five minutes, and it saves you from an hour with a wrong idea.

</details>

## Exercises

**Recall**

1. What does a greedy algorithm never do?
2. How does the exchange argument go, in three sentences?
3. Why is greedy wrong with the coins 1, 3, 4?

**Apply**

4. **Hard: Sweets.** `python3 judge.py sweets`.
5. **Hard: A short code.** `python3 judge.py shortest_code`.
6. In a shop with lemonade for 5, customers come one after the other with 5, 10 or 20, and want change. You begin without money. Can you serve all? What is the greedy decision for a 20? (On LeetCode: 860. Easy.)

**Troubleshoot**

7. `fewest_jumps([1, 1, 1])` returns 3 in the version of a colleague, whose loop runs to `len(jumps)`. Why is it one too many?
8. "Take the item with the best value per kilogram first" for a backpack that holds 10 kg. Items: 6 kg worth 30, 5 kg worth 24, 5 kg worth 24. What does greedy take, and what is best?
9. A colleague proves their greedy method with 1,000 random tests on large inputs, without comparing with anything. What does this prove?

**Design**

10. Files of different sizes are to be distributed among 4 disks as evenly as possible. Propose a greedy method. Is it always the best? Is it good enough?
11. Share out n tasks with deadlines and penalties for being late, one unit of time each. Which order?
12. When would you deliberately take a greedy method in production, although it is not always the best one?

<details>
<summary>Solutions</summary>

1. In its simple form, it never takes a decision back. (The form with regret may exchange an earlier choice, with the help of a heap.)
2. Take a best solution with a different beginning. Exchange its first step for mine, and it gets no worse. So one with my beginning is also a best one, and so on for the rest.
3. The 4 leaves 2, which can only be paid with 1 + 1. Two threes are better.
4. See [Sweets](#sweets-from-two-sides).
5. See [Worked example](#worked-example).
6. For a 20, give back 10 + 5 if possible, and three fives only if not. The five is more flexible: it helps with 10 **and** 20. So keep it.

   ```python title="lemonade.py"
   def serve_all(notes):
       five = ten = 0
       for note in notes:
           if note == 5:
               five += 1
           elif note == 10:
               five, ten = five - 1, ten + 1
           elif ten:
               ten, five = ten - 1, five - 1
           else:
               five -= 3
           if five < 0:
               return False
       return True

   print(serve_all([5, 5, 5, 10, 20]), serve_all([5, 5, 10, 10, 20]))
   ```

   ```text
   True False
   ```

7. When you stand on the last place, you need no further jump. But here, the border of the second jump lies exactly on the last place, so the program counts one more. The loop must end one before it. (For `[1, 2, 3]`, the mistake does not show, because the border is somewhere else.)
8. Value per kilogram: 5.0, 4.8, 4.8. Greedy takes the 6 kg (30), and nothing else fits. The best is 5 + 5 kg, worth 48. If things can be **divided** (flour, gold dust), greedy is right.
9. Only that it does not crash. Without a comparison with the true best answer, nothing is shown.
10. Sort by size, largest first, and put each file on the disk that is emptiest at the moment (a heap). It is not always the best, but it is proved that it is never more than a third above the optimum. For most purposes, this is good enough.
11. Sort by penalty, largest first. Put each task as late as possible before its deadline. (Proof by exchange.) If no unit before the deadline is free, pay the penalty. Example: A (deadline 2, penalty 9), B (deadline 2, penalty 7), C (deadline 1, penalty 5). A gets unit 2, B gets unit 1, and for C nothing is left: pay 5. Union-find finds the free unit quickly: when a unit is taken, it gets the unit **before** it as its boss. `find(deadline)` then gives the last free one, and 0 means "none".
12. If the best solution takes too long to calculate, if the future is not known, or if the difference costs less than the calculation.

</details>

## Break-fix scenario

Time limit: 10 minutes. The program cuts texts into pieces. For `"ababcbacadefegdehijhklij"` it returns `[9, 7, 8]`, correct. `"aba"` gives `[3]`, also correct. But twelve times the letter a, `"aaaaaaaaaaaa"`, gives `[9, 3]`.

```python title="broken.py"
def cut_text(text):
    result = []
    begin = end = 0
    last = {}
    for i, c in enumerate(text):
        last[c] = i
        end = max(end, last[c], text.rfind(c, 0, begin + 9))
        if i == end:
            result.append(end - begin + 1)
            begin = i + 1
    return result
```

Test it with `python3 judge.py cut_text broken/33.py`. When is the last place of a letter known?

<details>
<summary>Solution</summary>

Only when the whole text has been read. Here, `last` is filled **during** the walk, so it holds only the last place until now. Somebody noticed that something was wrong, and "repaired" it with a strange `rfind` and a 9, until the example was right. (`text.rfind(c, 0, k)` returns the last place of `c` among the first k letters, or -1 if there is none. So this program looks a few letters ahead, but only up to `begin + 8`.) That is not a repair. It is a second mistake that hides the first.

`last = {c: i for i, c in enumerate(text)}` before the loop, and `end = max(end, last[c])`.

A greedy step needs reliable knowledge about the future. Get it first, in a walk of its own.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What is typical of a greedy algorithm?
- It tries all possibilities
+ It decides once and never takes it back
- It uses a table

? Coins 1, 3, 4, amount 6. How many coins does greedy use? Type the number.
= 3

? And how many are really enough? Type the number.
= 2

? How do you show that a greedy method is wrong?
+ With one counterexample
- With a long proof
- With large tests

? How do you show that it is right?
- With many examples
+ With an exchange argument
- With a faster program

? `[1, 1, 1, 1]`: how many jumps to the last place? Type the number.
= 3

? At the filling stations, you start at 2 and run dry after 5. Where do you try next?
- At 3
+ At 6
- At 0 again
! Nobody between 2 and 5 can get further.

? Huffman: the frequencies are 3, 1, 2. Which two are put together first?
+ 1 and 2
- 3 and 1
- 3 and 2

? And what is the length of the whole text? Type the number.
= 9
! 1 + 2 = 3, then 3 + 3 = 6. Together 9.

? A backpack, things that cannot be divided. Is "best value per kilogram first" always right?
- Yes
+ No
```

## Common mistakes

- **Taking a feeling for a proof.**
- **Not looking for a counterexample**, although three elements would be enough.
- **Sorting by the wrong thing** (lesson 19: beginning or end).
- **Using "until now" as if it was "at all"** (last place of a letter).
- **One step too many** at the end.

## In production

- **Kubernetes, load balancers, caches** (LRU: throw out what was not used for longest) decide greedily, because the future is unknown.
- **Compression:** Huffman in gzip and PNG.
- **Bin packing** (as few servers as possible) cannot be solved exactly in a short time. "Largest first, into the first one that fits" needs at most about 22% more servers than the best solution.
- **Write into the code whether it is proved or only good enough.** The next person will ask.

## The same idea in other languages

Greedy programs are mostly "sort, then one loop". So they look almost the same everywhere:

- **[Go](/programming/go/05-slices/):** `slices.SortFunc`, then `for`.
- **[Rust](/programming/rust/16-collections/):** `sort_by_key`, `BinaryHeap<Reverse<_>>` for Huffman.
- **Java:** `PriorityQueue` and `Comparator`.

## Oral questions

1. *When does a greedy algorithm give the best result?* Strong answer: some best solution begins with the greedy step, and the rest is the same problem, smaller. ([Mental model](#mental-model))
2. *Prove one.* Strong answer: exchange argument with meetings, Huffman or cutting. ([Worked example](#worked-example))
3. *Give an example where greedy fails.* Strong answer: coins 1, 3, 4 or the backpack, with numbers. ([Coins](#coins-a-warning))
4. *Explain the filling stations.* Strong answer: sum decides whether, jump behind the failure, why nobody between is better. ([The filling station](#the-filling-station))
5. *Greedy or dynamic programming?* Strong answer: try to prove, look for a counterexample; if past decisions limit the future in several ways, take the table. ([Mental model](#mental-model))

## Cheat sheet

| Problem | Greedy step |
| --- | --- |
| As many meetings as possible | Ends first |
| Fewest jumps | Greatest reach per level |
| Filling stations | Tank below 0: start behind it |
| Cut the text | End = largest last place, cut when reached |
| Sweets | From the left, from the right, maximum |
| Short code, ropes | Join the two smallest (heap) |
| Change for 20 | Give the inflexible note first |
| Coins in general, backpack | **Not** greedy |
| Proof | Exchange the first step |

## Primary sources

- [cp-algorithms: scheduling jobs on one machine](https://cp-algorithms.com/schedules/schedule_one_machine.html), a proof by exchange
- [RFC 1951: DEFLATE](https://www.rfc-editor.org/rfc/rfc1951), the format in gzip and ZIP
- [Kubernetes: scheduler](https://kubernetes.io/docs/concepts/scheduling-eviction/kube-scheduler/)

```next
You are greedy where it is proved, and suspicious everywhere else.
The coins 1, 3, 4 still lie on the counter. "For 6, there are two," says Lena. "And for 7?" She thinks. "If I knew the best for 6, for 4 and for 3 ..." She draws a row of boxes, and writes a 0 into the first. "Then it is just: look into three boxes, take the smallest number, plus one." The guest puts down her cup very slowly. "Do you know how many people are afraid of what you have just done?"
/programming/dsa/34-dynamic-programming/ | Dynamic programming
```
