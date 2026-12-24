---
title: Knapsack problems
description: Take it or leave it. The table for budgets, equal halves, coins and signs, and why the direction of one loop decides everything.
sidebar:
  label: Knapsack problems
  order: 36
---

*Tested with Python 3.14.6. Time: about 80 minutes with the lab.*

```story
The coffee machine weighs 6 kilograms, and brings in 30 on the market. The box of cups weighs 5, and the cakes weigh 5 as well: 24 each. The box holds 10.
"The machine is the most valuable one," says Mira. "Per kilogram, too."
Lena fills in the last column. "If you take the machine, 4 kilograms stay empty. Leave it here. Cups and cakes: 48."
```

```guess
? 40 things, each one either in the box or not. How many selections are there?
- 1,600
- About a million
+ About a trillion
! 2 to the power of 40. With a box of 100 kilograms, however, a table with 40 times 100 = 4,000 numbers is enough. It asks: "How much space is left?" and not: "What did I take?"
```

## The basics first

### Take it or leave it

> Each thing has a weight and a value, exists once, and cannot be divided. Which selection fits, and is worth the most? (The "0/1 knapsack". On LeetCode, it comes in disguise: 416, 494, 1049.)

The four questions:

1. **State:** `f(i, w)`: the greatest value with the first i things and w kilograms of space.
2. **Decision** for the last thing: **leave it**: `f(i-1, w)`. **Take it** (if it fits): `f(i-1, w - weight) + value`. The larger one.
3. **Beginning:** without things, the value is 0.
4. **Answer:** `f(all, limit)`.

Things: a small bag (1 kg, value 1), a cup (3 kg, 4), a jug (4 kg, 5). The limit is 5 kg:

```algo
title Bag 1 kg (1), cup 3 kg (4), jug 4 kg (5)
grid 0 0 0 0 0 0 / _ _ _ _ _ _ / _ _ _ _ _ _ / _ _ _ _ _ _
cols 0 1 2 3 4 5
names none bag cup jug
step Without things, everything is 0. | mark blue 0:0-0:5
step The bag (1 kg): from 1 kg on, it fits. | set 1:0=0 1:1=1 1:2=1 1:3=1 1:4=1 1:5=1 | mark green 1:1-1:5
step The cup (3 kg), space for 4: leave it: 1. Take it: 1 kg is left, worth 1, plus 4. | set 2:0=0 2:1=1 2:2=1 2:3=4 2:4=5 2:5=5 | mark blue 1:1,1:4; green 2:4
step The jug (4 kg), space for 5: leave it: 5. Take it: 1 kg is left, worth 1, plus 5. | set 3:0=0 3:1=1 3:2=1 3:3=4 3:4=5 3:5=6 | mark blue 2:1,2:5; green 3:5 | note bag + jug = 6
```

Look at the blue cells: both numbers come from the row **above**. So one row is enough again. But now comes the trap that this page is really about.

### From right to left

If you have only one row, and go through it from left to right, then `best[w - weight]` has already been changed in this round. It may already contain the same thing. You would take it twice.

```algo
title One thing: 2 kg, value 3. Limit 6
grid 0 0 0 0 0 0 0
cols 0 1 2 3 4 5 6
step From left to right. Place 2: best[0] + 3 = 3. Right. | set 0:2=3 | mark blue 0:0; green 0:2
step Place 4: best[2] + 3 = 6. But best[2] already contains the thing! It is taken a second time. | set 0:3=3 0:4=6 | mark red 0:2,0:4
step At the end: 9 at place 6. Three times the same thing, although there is only one. | set 0:5=6 0:6=9 | mark red 0:2,0:4,0:6
step Now from right to left. Place 6: best[4] is still the old 0. 0 + 3 = 3. | grid 0 0 0 0 0 0 3 | mark blue 0:4; green 0:6
step Places 5, 4, 3 and 2 in the same way: each looks at a place that has not been changed yet. | grid 0 0 3 3 3 3 3 | mark green 0:2-0:6 | note 3, only once
```

```python title="best_pack.py"
def best_pack(weights, values, limit):
    best = [0] * (limit + 1)
    for weight, value in zip(weights, values):
        for w in range(limit, weight - 1, -1):           # from right to left!
            best[w] = max(best[w], best[w - weight] + value)
    return best[limit]

print(best_pack([6, 5, 5], [30, 24, 24], 10), best_pack([1, 3, 4], [1, 4, 5], 5))
```

```text
48 6
```

`range(limit, weight - 1, -1)` counts down: limit, limit - 1, ..., weight. Below that, the thing does not fit.

**The rule to remember:**

- Each thing **once**: from **right to left**.
- Each thing **as often as you like**: from **left to right**.

One and the same line, and only the direction decides.

:::tip[First visit?]
Fill in the table above yourself once, on paper. Then learn the rule about the direction, and do "equal halves". The other problems are the same thing in disguise, and seeing through the disguise is the exercise.
:::

## Why this matters

You have servers with 64 GB of memory, and services that need different amounts. You have 10,000 euros for the year, and a list of improvements with cost and benefit. You have 20 minutes of maintenance time, and jobs of different length and importance. "What do I take, if not everything fits?" is one of the most frequent questions of all, at work and in interviews.

The best way to be surprised: nobody tells you that it is a knapsack. "Can these numbers be divided into two equal halves?" does not sound like a box at all.

## Objectives

After this page you can:

- explain and fill the knapsack table
- reduce it to one row, and give a reason for the direction of the loop
- recognise the disguises: equal halves, signs, stones
- tell apart "number of selections" and "number of orders" for coins
- say when the table is too large, and what to do then

## Prerequisites

- [Dynamic programming](/programming/dsa/34-dynamic-programming/): the coins
- [Dynamic programming in two dimensions](/programming/dsa/35-dp-grids-and-texts/): one row instead of a table

## Mental model

```mermaid
flowchart TB
  A["take it or leave it, with a limit"] --> B{"How often may each be taken?"}
  B -->|once| C["things outside, space inside, right to left"]
  B -->|as often as I like| D["things outside, space inside, left to right"]
  A --> E{"What is asked?"}
  E --> F["best value: max"]
  E --> G["is it possible: or"]
  E --> H["how many ways: +"]
```

You stand in front of the box, and hold **one** thing after the other in your hand. For each size of box, you ask: is it better with this thing? What you took before is no longer interesting. Only how much space is left.

**How you recognise it:** a list of things, a limit or an exact sum, and the order does not matter. The sum is small enough for a table (up to about a million boxes).

## In depth

### Two equal halves

> Can the numbers `[1, 5, 11, 5]` be divided into two groups with the same sum? Yes: 11 and 1 + 5 + 5. (On LeetCode: 416, Partition Equal Subset Sum. Medium.)

See through the disguise: the total is 22. So is there a selection with the sum **exactly 11**? The other half is then what is left. A knapsack with the question "is it possible":

```python title="equal_halves.py"
def equal_halves(nums):
    total = sum(nums)
    if total % 2:
        return False                         # an odd sum cannot be halved
    half = total // 2
    possible = [True] + [False] * half
    for x in nums:
        for s in range(half, x - 1, -1):
            possible[s] = possible[s] or possible[s - x]
    return possible[half]

print(equal_halves([1, 5, 11, 5]), equal_halves([1, 2, 3, 5]))
```

```text
True False
```

In Python, there is a shorter way with a set: `sums = {0}`, then for each x `sums |= {s + x for s in sums}`. It holds all sums that are possible. This is easy to read, and good enough in most cases.

### Signs in front of numbers

> Write + or - in front of each number. In how many ways is the result `target`? `[1, 1, 1, 1, 1]` and 3: 5 ways. (On LeetCode: 494, Target Sum. Medium.)

Again a disguise. Let P be the sum of all numbers with +, and M the sum of those with -:

- P - M = target
- P + M = total

Add both: 2P = target + total. So P = (target + total) / 2. The question is: **how many selections have the sum P?**

```python title="plus_minus.py"
def plus_minus(nums, target):
    total = sum(nums)
    if abs(target) > total or (total + target) % 2:
        return 0
    goal = (total + target) // 2
    ways = [1] + [0] * goal
    for x in nums:
        for s in range(goal, x - 1, -1):
            ways[s] += ways[s - x]
    return ways[goal]

print(plus_minus([1, 1, 1, 1, 1], 3), plus_minus([0, 1], 1))
```

```text
5 2
```

If the calculation does not occur to you in the interview: a dictionary "sum so far → number of ways" also works, and needs no trick. Take each number, and make two new sums out of each old one.

### How many ways to pay?

> Coins 1, 2, 5, as many as you like. How many selections make 5? 5, 2+2+1, 2+1+1+1, 1+1+1+1+1: 4. (On LeetCode: 518, Coin Change II. Medium.)

As often as you like: from left to right. But mind the **order of the two loops**:

```python title="ways_to_pay.py"
def ways_to_pay(coins, amount):
    ways = [1] + [0] * amount
    for c in coins:                          # coins outside: the order does not count
        for a in range(c, amount + 1):
            ways[a] += ways[a - c]
    return ways[amount]

print(ways_to_pay([1, 2, 5], 5))
```

```text
4
```

What happens if you exchange the loops?

```python
def orders_to_pay(coins, amount):
    ways = [1] + [0] * amount
    for a in range(1, amount + 1):           # amount outside: each order counts
        for c in coins:
            if c <= a:
                ways[a] += ways[a - c]
    return ways[amount]

print(orders_to_pay([1, 2, 5], 5))
```

```text
9
```

Now 2+2+1, 2+1+2 and 1+2+2 count as three. That is LeetCode 377. Why? With the coins outside, all 1s are finished before the first 2 comes. So each selection arises in only one order. With the amount outside, every coin may be the last one each time.

With "fewest coins" (lesson 34), both orders give the same result, because the minimum does not care about duplicates.

### All four variants

| | Each once | As often as you like |
| --- | --- | --- |
| Best value | `max`, right to left | `max`, left to right |
| Possible? | `or`, right to left (416) | `or`, left to right |
| Selections | `+`, right to left (494) | `+`, left to right, coins outside (518) |
| Orders | (rare) | `+`, amount outside (377, stairs) |

### When the table is too large

The cost is O(things · limit). That sounds like n², but it is not harmless: with a limit of a billion (grams, cents), the table has a billion boxes. Two words for this:

- **Polynomial** means: n to a fixed power, such as n² or n³, where n is the **length** of the input. But the limit is a **value**. Written down, 1,000,000 is only 7 digits long. Add one more digit, and the table becomes ten times as large. So the cost grows exponentially with the length of this number. Such methods are called **pseudo-polynomial**: fine as long as the numbers are small.
- The knapsack problem is one of the **NP-complete** ones: nobody knows a method that is quick for **all** inputs.

What helps:

- **Coarser units:** kilograms instead of grams. The result is then nearly the best.
- **Few things** (up to about 40): meet in the middle. All sums of each half, then look for partners. The program is `two_halves.py` in the [solutions of lesson 32](/programming/dsa/32-backtracking/#exercises), number 11.
- **Small values, large weights:** turn the table round: "the smallest weight for the value v".
- **Good is enough:** greedy by value per kilogram, and the best single thing. The better one of the two is always at least half as good as the best.

## Worked example

**Problem: The last stone.** Take two stones, and knock them together. The difference is left. At the end, at most one stone remains. How light can it be? `[2, 7, 4, 1, 8, 1]` gives 1. (On LeetCode: 1049, Last Stone Weight II. Medium.)

1. **First idea:** always the two heaviest, with a heap. That was a different problem (1046), where this was the rule. Here you may choose, and it is not always the best: `[31, 26, 33, 21, 40]` gives 9 with this rule. Possible is 5.
2. **By hand with letters:** (a - b) - (c - d) = a + d - b - c. In the end, there is a **+ or -** in front of each stone! Some are added, some are subtracted.
3. **So:** divide the stones into two groups whose sums are as close together as possible. The result is the difference. (Can it really be reached by knocking? Yes. Always knock a stone of one group against one of the other. What is left goes back to the group of the heavier one. The difference of the two sums stays the same, until only one group has something left. At the end, that is the difference. For the **best** division, it is a single stone: if two were left in the same group, putting the lighter one into the other group would make the difference even smaller, and then the division would not have been the best.)
4. **Knapsack:** which sums up to half of the total are possible? Take the largest one, s. Result: `total - 2 * s`.

```python title="last_stone.py"
def last_stone(stones):
    total = sum(stones)
    sums = {0}
    for x in stones:
        sums |= {s + x for s in sums if s + x <= total // 2}
    return total - 2 * max(sums)

print(last_stone([2, 7, 4, 1, 8, 1]), last_stone([31, 26, 33, 21, 40]))
```

```text
1 5
```

5. **Say this in the interview:** "Whoever subtracts and may choose is distributing signs. Signs are two groups. Two groups are a knapsack." These three steps are the whole solution.

## Demo lab

1. Solve all five problems with the judge.
2. Let the loop in `best_pack` run from left to right. For which example does the result change, and what was taken twice?
3. Extend `best_pack` so that it also says **which** things to pack. For this, you need the whole table.

<details>
<summary>Solution for step 3</summary>

```python title="what_to_pack.py"
def what_to_pack(things, limit):
    table = [[0] * (limit + 1)]
    for name, weight, value in things:
        above = table[-1]
        table.append([max(above[w], above[w - weight] + value) if w >= weight else above[w]
                      for w in range(limit + 1)])
    chosen, w = [], limit
    for i in range(len(things), 0, -1):
        if table[i][w] != table[i - 1][w]:        # the value changed: so it was taken
            name, weight, value = things[i - 1]
            chosen.append(name)
            w -= weight
    return table[-1][limit], chosen[::-1]

things = [("machine", 6, 30), ("cups", 5, 24), ("cakes", 5, 24), ("napkins", 1, 1)]
print(what_to_pack(things, 10))
print(what_to_pack(things, 11))
print(what_to_pack(things, 12))
```

```text
(48, ['cups', 'cakes'])
(54, ['machine', 'cups'])
(55, ['machine', 'cups', 'napkins'])
```

</details>

## Exercises

**Recall**

1. What is the state of the knapsack, in words?
2. In which direction does the loop run, if each thing exists only once, and why?
3. What is the difference between "coins outside" and "amount outside"?

**Apply**

4. **Medium: Signs.** `python3 judge.py plus_minus`.
5. **Medium: Perfect squares.** How few square numbers (1, 4, 9, 16, ...) have the sum n? For 12: 4 + 4 + 4, so 3. (On LeetCode: 279)
6. **Medium: Two limits.** Texts of 0 and 1 are given. You may use at most m zeros and n ones. How many texts can you form at most? (On LeetCode: 474)

**Troubleshoot**

7. `equal_halves([1, 2, 4])` returns True, because someone wrote `half = sum(nums) // 2`, and nothing else. Explain.
8. `equal_halves([2, 6])` returns True. Two and six are not equal. What is the mistake?
9. A program for the budget needs 40 GB of memory. The amounts are in cents. What do you do?

**Design**

10. Distribute services among **several** servers of the same size, using as few as possible. Is this a knapsack? How would you go about it?
11. A thing exists k times (not once, not infinitely often). How do you deal with it?
12. The things depend on each other: "the lid only together with the pot". What changes?

<details>
<summary>Solutions</summary>

1. The greatest value with the first i things and w space.
2. From right to left, so that `best[w - weight]` still comes from the round before this thing.
3. Coins outside: each selection counts once. Amount outside: each order counts.
4. See [Signs in front of numbers](#signs-in-front-of-numbers).
5. "Fewest coins" with the coins 1, 4, 9, ...:

   ```python title="squares.py"
   from solutions.fewest_coins import fewest_coins

   def fewest_squares(n):
       return fewest_coins([k * k for k in range(1, int(n ** 0.5) + 1)], n)

   print(fewest_squares(12), fewest_squares(13))
   ```

   ```text
   3 2
   ```

6. A knapsack with two limits. The table gets one more dimension, and both loops run backwards:

   ```python title="two_limits.py"
   def most_texts(texts, m, n):
       best = [[0] * (n + 1) for _ in range(m + 1)]
       for text in texts:
           zeros, ones = text.count("0"), text.count("1")
           for a in range(m, zeros - 1, -1):
               for b in range(n, ones - 1, -1):
                   best[a][b] = max(best[a][b], best[a - zeros][b - ones] + 1)
       return best[m][n]

   print(most_texts(["10", "0001", "111001", "1", "0"], 5, 3))
   ```

   ```text
   4
   ```

7. The sum is 7, `7 // 2` is 3, and 1 + 2 = 3 is possible. But the other half is 4. So check first whether the sum is even.
8. The loop runs from left to right. So the 2 is taken twice: 2 + 2 = 4.
9. Calculate in larger units (whole euros, or tens of euros). Or use a dictionary with only the sums that really occur.
10. That is bin packing: several boxes. Even harder. In practice: largest first, into the first one that fits. For exact results, use a solver.
11. Copy it k times. Better: packages of 1, 2, 4, 8, ... pieces, and a last one with the rest, so that all together are exactly k. For k = 5: packages of 1, 2 and 2. Every number up to k can be put together from these (lesson 38), and never more. So about log k things instead of k.
12. Form groups: for each group, decide between "nothing", "only the pot", "pot and lid". One decision per group instead of one per thing.

</details>

## Break-fix scenario

Time limit: 10 minutes. The program is supposed to say whether two equal halves are possible. For `[1, 5, 11, 5]`, True, correct. For `[1, 2, 3, 5]`, False, correct. For `[2, 6]`, True.

```python title="broken.py"
def equal_halves(nums):
    total = sum(nums)
    if total % 2:
        return False
    half = total // 2
    possible = [True] + [False] * half
    for x in nums:
        for s in range(x, half + 1):
            possible[s] = possible[s] or possible[s - x]
    return possible[half]
```

Test it with `python3 judge.py equal_halves broken/36.py`. Write down `possible` after the first number.

<details>
<summary>Solution</summary>

After the 2: `possible` is True for 0, 2 **and 4**. But there is only one 2. The loop runs from left to right: first 2 becomes possible, and immediately afterwards 4 = 2 + 2 is built upon it.

`range(half, x - 1, -1)`. Then 4 is looked at before 2, and `possible[2]` is still False at that moment.

Many tests do not show the mistake. That is why the small case with two different numbers is worth so much.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Each thing exists once. In which direction does the loop over the space run?
+ From right to left
- From left to right
- It does not matter

? Things: 2 kg worth 3, 3 kg worth 4, 4 kg worth 5. The limit is 5 kg. What is the greatest value? Type the number.
= 7

? The same things, but as often as you like, limit 4 kg. What is the greatest value? Type the number.
= 6
! Twice the first one: 3 + 3. The third one alone gives only 5.

? Can `[3, 3, 3, 4, 5]` be divided into two equal halves?
+ Yes: 9 and 9
- No, 18 cannot be halved
- No, there are five numbers

? "In how many ways" means: how are leaving and taking combined?
- max
+ plus
- or

? Coins 1 and 2, amount 3. How many selections? Type the number.
= 2

? The same, but the order counts. How many? Type the number.
= 3

? What does the cost of the table depend on?
- Only on the number of things
+ On the number of things times the limit
- On the values

? `possible[0]` is True at the beginning. What does it mean?
+ The sum 0 is possible: take nothing
- The first number is 0
- It is a placeholder without meaning

? When is greedy (value per kilogram) right?
- Always
- With few things
+ If the things can be divided
```

## Common mistakes

- **The wrong direction.** One thing is used several times.
- **Forgetting `possible[0] = True` or `ways[0] = 1`.** Then everything stays empty.
- **The wrong order of the loops**, so that orders are counted instead of selections.
- **Not seeing the odd sum.**
- **A limit in the billions.** The table does not fit into memory.

## In production

- **Real planning problems** have more conditions than one limit. Use a solver: OR-Tools (CP-SAT) solves knapsacks with thousands of things, and you only describe the conditions.
- **Kubernetes** distributes pods greedily by requests for CPU and memory: two limits, and a decision within milliseconds.
- **Unit tests with small cases:** compare with trying everything (`itertools.combinations`). A mistake in the direction shows up at once.

## The same idea in other languages

- **[Go](/programming/go/05-slices/):** `for w := limit; w >= weight; w--`.
- **[Rust](/programming/rust/16-collections/):** `for w in (weight..=limit).rev()`. If `usize` goes below 0, the program panics in debug mode, so `rev()` is safer than counting down yourself.
- **C++:** `std::bitset` does "is it possible" for 64 sums at once: `b |= b << x`. In Python, one large integer does the same (lesson 38).

## Oral questions

1. *Explain the 0/1 knapsack.* Strong answer: state, take or leave, table, cost; why greedy fails. ([Take it or leave it](#take-it-or-leave-it))
2. *Why from right to left?* Strong answer: the value from the round before; small example with one thing. ([From right to left](#from-right-to-left))
3. *How is "equal halves" a knapsack?* Strong answer: sum exactly half; odd; possible instead of max. ([Two equal halves](#two-equal-halves))
4. *Selections or orders?* Strong answer: which loop is outside, with the example 1, 2 and 3. ([How many ways to pay](#how-many-ways-to-pay))
5. *Is O(n · limit) polynomial?* Strong answer: no, the limit is a value, and grows tenfold with each additional digit ("pseudo-polynomial"); NP-complete; ways out. ([When the table is too large](#when-the-table-is-too-large))

## Cheat sheet

| Task | Key |
| --- | --- |
| Each once | `for w in range(limit, weight - 1, -1)` |
| As often as you like | `for w in range(weight, limit + 1)` |
| Best | `best[w] = max(best[w], best[w-weight] + value)` |
| Possible | `possible[s] or possible[s-x]`, `possible[0] = True` |
| Ways | `ways[s] += ways[s-x]`, `ways[0] = 1` |
| Selections of coins | coins outside |
| Orders of coins | amount outside |
| Equal halves | sum even, goal is half |
| Signs | goal `(total + target) / 2` |
| Stones | `total - 2 * largest sum up to half` |

## Primary sources

- [Google OR-Tools: the knapsack problem](https://developers.google.com/optimization/pack/knapsack)
- [cp-algorithms: knapsack](https://cp-algorithms.com/dynamic_programming/knapsack.html)
- [Kubernetes: resource bin packing](https://kubernetes.io/docs/concepts/scheduling-eviction/resource-bin-packing/)

```next
You see a knapsack even if somebody has dressed it up as stones.
One last napkin of this kind lies at table 7, and it is written on both sides. Balloons that burst. A tree of houses. A courier who must visit 13 places, and be back in the evening. "Trying all orders takes six billion rounds," says Lena. The guest smiles. "And if you only remember **where** you have been, and not in which order?"
/programming/dsa/37-dp-advanced/ | Advanced dynamic programming
```
