---
title: Backtracking
description: Choose, go deeper, take it back. Selections, orders, brackets, eight queens and sudoku, all with one skeleton, and how to cut off hopeless branches.
sidebar:
  label: Backtracking
  order: 32
---

*Tested with Python 3.14.6. Time: about 100 minutes with the lab.*

```story
Lena places the first queen in the corner. The second one in the next row, as far left as it is allowed. The third. For the fourth, there is no free place.
She does not begin again. She takes off only the last queen, moves it one further, and tries the fourth again. When that fails too, she takes off two.
"How do you know that you do not forget anything?" asks Mira.
"I always change the last decision," says Lena. "And only when it is used up, the one before."
```

```guess
? Eight queens on 64 cells: how many ways are there to choose 8 cells?
- 64
- About 40,000
+ About 4.4 billion
! Trying all of them would take a long time. But if you go row by row and stop at the first conflict, you look at only about 2,000 positions. This cutting off makes the difference between "impossible" and "at once".
```

## The basics first

### Choose, go deeper, take it back

> Return all orders of `[1, 2, 3]`. (On LeetCode: 46, Permutations. Medium.)

Imagine a tree of decisions. First place: 1, 2 or 3? Second place: one of the rest. And so on. You walk through this tree in depth (DFS), and you carry **one single list** with you, which always shows where you are:

```algo
title Orders of 1, 2, 3 (first branch)
node r 50,0 "[ ]"
node a 20,1 "1"
node b 50,1 "2"
node c 80,1 "3"
node d 10,2 "1 2"
node e 30,2 "1 3"
node f 10,3 "1 2 3"
node g 30,3 "1 3 2"
link r a
link r b
link r c
link a d
link a e
link d f
link e g
row way:
step Nothing is chosen yet. | mark blue r
step Choose 1. Go deeper. | mark blue r,a | row way: 1
step Choose 2, then 3. The list is full: write down a COPY of it. | mark blue r,a,d; green f | row way: 1 2 3
step Take back the 3. Nothing else is free here. Take back the 2 as well. | mark blue r,a; gray d,f | row way: 1
step Now choose 3 instead of 2, then 2. Full: write it down. | mark blue r,a,e; green g; gray d,f | row way: 1 3 2
step Take back everything, and begin with 2. Then with 3. In the end, there are six. | mark blue r,b; gray a,d,e,f,g | row way: 2 | note 3 * 2 * 1 = 6
```

```python title="orders.py"
def orders(nums):
    result, way = [], []
    used = [False] * len(nums)

    def go():
        if len(way) == len(nums):
            result.append(way[:])          # a copy!
            return
        for i, x in enumerate(nums):
            if not used[i]:
                used[i] = True             # choose
                way.append(x)
                go()                       # go deeper
                way.pop()                  # take it back
                used[i] = False

    go()
    return result

print(orders([1, 2, 3]))
```

```text
[[1, 2, 3], [1, 3, 2], [2, 1, 3], [2, 3, 1], [3, 1, 2], [3, 2, 1]]
```

This is **backtracking**. Two rules, and nearly every mistake is a violation of one of them:

1. **Undo exactly what you did**, in the opposite order. After `go()`, everything must be as before.
2. **Store a copy.** `way` is one single list which goes on changing. With `result.append(way)`, all results would be the same list, and empty at the end.

### The skeleton

```text
def go(where I am):
    if finished:
        write down a copy, return
    for each possible choice:
        if it is hopeless: continue
        choose
        go(one further)
        take it back
```

Three questions fill it for every problem: **What is a decision? When am I finished? What is hopeless?**

:::tip[First visit?]
`orders` and `subsets` are the two basic forms. Learn them, then brackets. Queens and sudoku look impressive, but use the same skeleton. Take them when the first two are easy. Under "For the second visit" wait the k-th order, signs between digits, and estimating the rest.
:::

## Why this matters

A tool must find a set of package versions that fit together. A needs B in version 2 or 3, B 3 needs C 1, but D forbids C 1. What does `pip` do? It chooses a version, goes on, meets a contradiction, takes the last decision back, and tries the next one. Its messages even say so: "pip is looking at multiple versions of ... This could take a while."

Timetables, rosters, puzzles, tests with all combinations, regular expressions with `(a+)+`: all of these try, and go back. And all of them can suddenly become extremely slow. When you know this pattern, you know why, and where to cut.

## Objectives

After this page you can:

- write the skeleton, and fill it for a new problem
- return all selections, orders and sums, without duplicates
- cut off hopeless branches early
- solve the queens and sudoku
- estimate how large the tree is, and whether it is feasible

## Prerequisites

- [Recursion](/programming/dsa/04-recursion/)
- [Solving tree problems](/programming/dsa/21-tree-problems/): walking down with a list

## Mental model

```mermaid
flowchart LR
  A["choose"] --> B["go deeper"] --> C["take it back"] --> D{"another choice?"}
  D -->|yes| A
  D -->|no| E["back to the one who called me"]
```

A maze with a thread of wool: at each fork, you go into the first way. Dead end? Back along the thread to the last fork, and into the next way. You never forget anything, and you never go the same way twice.

**How you recognise it:** "return **all** ...", "in how many ways", small limits (n up to about 20), puzzles with rules. If only the **number** or the **best** is wanted, and not the list, dynamic programming (lesson 34) is often better.

| Kind | Number of results | Feasible up to about |
| --- | --- | --- |
| Selections (each: yes or no) | 2ⁿ | n = 20 |
| Orders | n! | n = 9 or 10 |
| k of n | n! / (k! (n-k)!) | depends |

## In depth

### Selections

> Return all selections. Equal numbers may occur, but no selection twice. (On LeetCode: 78, Subsets, and 90, Subsets II. Medium.)

For an order, every free number may come next. For a selection, order does not matter: `[1, 2]` and `[2, 1]` are the same. So make a rule: **choose only forward.** Whoever has taken the number at place i, goes on with i + 1:

```python title="subsets.py"
def subsets(nums):
    nums = sorted(nums)
    result, way = [], []

    def go(start):
        result.append(way[:])                      # every state is a result
        for i in range(start, len(nums)):
            if i > start and nums[i] == nums[i - 1]:
                continue                           # the same choice on the same level
            way.append(nums[i])
            go(i + 1)
            way.pop()

    go(0)
    return result

print(subsets([1, 2, 3]))
print(subsets([1, 1]))
```

```text
[[], [1], [1, 2], [1, 2, 3], [1, 3], [2], [2, 3], [3]]
[[], [1], [1, 1]]
```

The line with `continue` is the famous trick against duplicates. After sorting, equal ones stand side by side. `i > start` means: "it is not the first choice on this level". So the second 1 may come **after** the first (`[1, 1]`), but not **instead of** it (that would be `[1]` a second time). With `[1, 2, 2]`, you see the difference between "on the same level" and "one level lower":

```algo
title The selections of 1, 2, 2
node r 45,0 "[]"
node a 18,1 "1"
node b 58,1 "2"
node x 90,1 "2'"
node ab 8,2 "1 2"
node ax 34,2 "1 2'"
node bx 62,2 "2 2'"
node abx 8,3 "1 2 2'"
link r>a
link r>b
link r>x
link a>ab
link a>ax
link b>bx
link ab>abx
step First level: begin with 1, with the first 2, or with the second one (2'). | mark blue a,b,x
step The second 2 INSTEAD OF the first one: this branch would give the same selections once more. Strike it out: i > start, and equal to the one before. | mark red x; blue a,b
step Below the first 2, the second one is allowed: it comes AFTER it. Here i is equal to start. | mark green bx; blue b; red x
step The same below the 1: 2 is fine, 2' instead of it is not. And below "1 2", the 2' is allowed again. | mark green ab,abx,bx; red x,ax | note [] 1, 1 2, 1 2 2, 2, 2 2
```

### Pay an exact amount

> Prices `[2, 3, 6, 7]`, money 7. Which selections cost exactly 7, if each may be bought several times? `[2, 2, 3]` and `[7]`. (On LeetCode: 39, Combination Sum. Medium.)

One small change: after choosing i, go on with **i** again instead of i + 1. And cut off: if the price is larger than the money that is left, all later ones are too large as well, because the list is sorted:

```python title="pay_exactly.py"
def pay_exactly(prices, money):
    prices = sorted(prices)
    result, way = [], []

    def go(start, left):
        if left == 0:
            result.append(way[:])
            return
        for i in range(start, len(prices)):
            if prices[i] > left:
                break                              # all later ones are too large
            way.append(prices[i])
            go(i, left - prices[i])                # i, not i + 1: again allowed
            way.pop()

    go(0, money)
    return result

print(pay_exactly([2, 3, 6, 7], 7))
```

```text
[[2, 2, 3], [7]]
```

| Problem | Go on with | Equal ones |
| --- | --- | --- |
| Each once (78, 77) | `i + 1` | there are none |
| Each as often as you like (39) | `i` | there are none |
| Equal ones in the input (90, 40) | `i + 1` | `if i > start and a[i] == a[i-1]: continue` |
| Orders (46) | all that are free | 47: sort, then `if i > 0 and a[i] == a[i-1] and not used[i-1]: continue` |

The last line needs a word. Orders have no `start`, only ticks in `used`. If the equal number before me is **free**, then it stood in this place a moment ago and was taken back. So with me, the same orders would come again: skip. If it is **used**, it stands further in front, and I may follow it.

### Brackets that fit

> Return all texts with n pairs of brackets that fit. (On LeetCode: 22, Generate Parentheses. Medium.)

You could create all 2²ⁿ texts and check each. It is better not to let wrong ones arise at all. At each place, ask: may I open? (If fewer than n are open.) May I close? (If more have been opened than closed.)

```python title="all_brackets.py"
def all_brackets(n):
    result = []

    def go(text, opened, closed):
        if closed == n:
            result.append(text)
            return
        if opened < n:
            go(text + "(", opened + 1, closed)
        if closed < opened:
            go(text + ")", opened, closed + 1)

    go("", 0, 0)
    return result

print(all_brackets(3))
```

```text
['((()))', '(()())', '(())()', '()(())', '()()()']
```

Where is "take it back"? It is not needed. `text + "("` makes a **new** text, and the old one stays unchanged. This is convenient for short texts. With lists, it is cheaper to change one and take it back.

### Queens

> In how many ways can n queens stand on the board without attacking each other? (On LeetCode: 52, N-Queens II, and 51. Hard.)

**Decision:** in row r, which column? So there is never more than one per row. **Hopeless:** the column or one of the two diagonals is taken.

How do you check a diagonal at once? Remember from lesson 11: on a diagonal down to the right, `r - c` is always the same. On one down to the left, `r + c` is. So three sets are enough:

```algo
title 4 queens
grid _ _ _ _ / _ _ _ _ / _ _ _ _ / _ _ _ _
cols 0 1 2 3
names 0 1 2 3
step Row 0: the first free place is column 0. | set 0:0=Q | mark blue 0:0
step Row 1: columns 0 and 1 are attacked. Column 2. | set 1:2=Q | mark blue 0:0,1:2; red 1:0,1:1
step Row 2: all four are attacked. A dead end! | mark blue 0:0,1:2; red 2:0-2:3
step Take back the last one, and move it on: column 3. | set 1:2=_ 1:3=Q | mark blue 0:0,1:3
step Row 2: column 1. Row 3: all attacked. Back again. Row 1 is used up, so move the queen in row 0. | set 2:1=Q | mark blue 0:0,1:3,2:1; red 3:0-3:3
step With column 1 in row 0, it works: 1, 3, 0, 2. | set 0:0=_ 0:1=Q 2:1=_ 2:0=Q 3:2=Q | mark green 0:1,1:3,2:0,3:2 | note first solution
```

```python title="queens.py"
def queens(n):
    columns, falling, rising = set(), set(), set()

    def go(r):
        if r == n:
            return 1
        count = 0
        for c in range(n):
            if c in columns or r - c in falling or r + c in rising:
                continue
            columns.add(c)
            falling.add(r - c)
            rising.add(r + c)
            count += go(r + 1)
            columns.remove(c)
            falling.remove(r - c)
            rising.remove(r + c)
        return count

    return go(0)

print([queens(n) for n in range(1, 9)])
```

```text
[1, 0, 0, 2, 10, 4, 40, 92]
```

Three times added, three times removed. If you forget one `remove`, you get too few solutions, and no error.

### Orders with equal values

> All **different** orders of `[1, 1, 2]`. (On LeetCode: 47, Permutations II. Medium.)

The simple program gives each order twice, because it tells the two ones apart. The remedy is a rule: **equal values are only taken from left to right.** So the second 1 is not allowed as long as the first one is still free. For this, sort first, so that equal ones stand side by side:

```python title="different_orders.py"
def different_orders(nums):
    nums, used, way, result = sorted(nums), [False] * len(nums), [], []

    def go():
        if len(way) == len(nums):
            result.append(way[:])
            return
        for i, x in enumerate(nums):
            if used[i] or (i > 0 and nums[i - 1] == x and not used[i - 1]):
                continue
            used[i] = True
            way.append(x)
            go()
            way.pop()
            used[i] = False

    go()
    return result

print(different_orders([1, 2, 1]))
```

```text
[[1, 1, 2], [1, 2, 1], [2, 1, 1]]
```

### Cut early

The size of the tree decides. Six means, in the order in which you should try them:

1. **Check before going deeper**, and not at the bottom.
2. **Sort**, so that `break` cuts off all the rest.
3. **Begin with the most difficult decision:** the one with the fewest possibilities. If one cell in the sudoku has only one possible number, take it first.
4. **Remember** states that already failed (then it turns into lesson 34).
5. **Count what is still possible.** If exactly k things are wanted, stop as soon as fewer are left than are still needed. In `subsets`, this is one line at the beginning of `go`: `if len(way) + len(nums) - start < k: return`. Without it, "38 of 40" walks through about a trillion hopeless ways to find 780 answers.
6. **If the best is wanted, estimate the rest optimistically.** If even the most beautiful dream cannot beat the best result so far, go back. This is called **branch and bound**. A program waits [at the end of the page](#estimate-the-rest).

## Worked example

**Problem: Sudoku.** (On LeetCode: 37, Sudoku Solver. Hard.)

1. **Decision:** one empty cell, which number? **Finished:** no empty cell is left. **Hopeless:** the number is already in the row, the column, or the box.
2. **Which cell first?** The one with the fewest possible numbers (means 3). A person does it in the same way.
3. **Check quickly:** a set for each row, column and box. The box of cell (r, c) has the number `r // 3 * 3 + c // 3`.
4. **One solution is enough:** so `go` returns True as soon as it is finished, and everybody stops at once.

```python title="sudoku.py"
def sudoku(board):
    rows = [set() for _ in range(9)]
    cols = [set() for _ in range(9)]
    boxes = [set() for _ in range(9)]
    empty = []
    for r in range(9):
        for c in range(9):
            x = board[r][c]
            if x:
                rows[r].add(x)
                cols[c].add(x)
                boxes[r // 3 * 3 + c // 3].add(x)
            else:
                empty.append((r, c))

    def possible(cell):
        r, c = cell
        return set(range(1, 10)) - rows[r] - cols[c] - boxes[r // 3 * 3 + c // 3]

    def go():
        if not empty:
            return True
        cell = min(empty, key=lambda x: len(possible(x)))
        r, c = cell
        b = r // 3 * 3 + c // 3
        empty.remove(cell)
        for x in possible(cell):
            board[r][c] = x
            for group in (rows[r], cols[c], boxes[b]):
                group.add(x)
            if go():
                return True
            for group in (rows[r], cols[c], boxes[b]):
                group.remove(x)
        board[r][c] = 0
        empty.append(cell)
        return False

    go()
    return board

if __name__ == "__main__":
    puzzle = ["530070000", "600195000", "098000060", "800060003", "400803001",
              "700020006", "060000280", "000419005", "000080079"]
    for row in sudoku([[int(x) for x in row] for row in puzzle])[:3]:
        print(row)
```

```text
[5, 3, 4, 6, 7, 8, 9, 1, 2]
[6, 7, 2, 1, 9, 5, 3, 4, 8]
[1, 9, 8, 3, 4, 2, 5, 6, 7]
```

5. **Cost:** in theory 9 to the power of 60. In practice some milliseconds, because nearly every decision excludes many others. Backtracking is hard to estimate, and depends on how well you cut.

The difference between "return **one**" and "return **all**" is only `if go(): return True`. There is a third question: "is there **exactly one** solution?" (A good sudoku must have only one.) Then count, and stop at the **second** one.

## For the second visit

### Only the k-th order?

(LeetCode 60, Permutation Sequence. Hard.) For n = 20, nobody can go through all orders. But they come in blocks: with 4 numbers, 6 orders begin with 1, then 6 with 2, and so on, because the other three can be arranged in 3! = 6 ways. So a division says in which block the k-th one lies, and the remainder goes on inside the block:

```python title="kth_order.py"
from math import factorial

def kth_order(n, k):
    left, k, result = list(range(1, n + 1)), k - 1, []        # count from 0
    for size in range(n - 1, -1, -1):
        block, k = divmod(k, factorial(size))
        result.append(left.pop(block))
    return result

print(kth_order(4, 9), kth_order(20, 10**18))
```

```text
[2, 3, 1, 4] [9, 5, 4, 11, 17, 8, 14, 7, 18, 10, 19, 13, 3, 6, 20, 2, 15, 12, 16, 1]
```

For n = 4 and k = 9: 8 = 1 · 6 + 2, so the second block: the 2. From the numbers 1, 3, 4: 2 = 1 · 2 + 0, the 3. Then 1 and 4.

**And with equal letters?** Three different letters have 3! = 6 orders. In `aab`, exchanging the two a changes nothing, so each order has been counted 2! times: 3!/2! = 3. In general: **n! divided by the factorial of each count.** So blocks can also be skipped here, only they have different sizes:

```python title="kth_text.py"
from collections import Counter
from math import factorial

def orders(count):
    ways = factorial(sum(count.values()))
    for c in count.values():
        ways //= factorial(c)
    return ways

def kth_text(letters, k):
    """The k-th different order of the letters, counted from 1"""
    count, result = Counter(letters), ""
    for _ in letters:
        for c in sorted(count):
            if count[c]:
                count[c] -= 1                       # suppose that c comes here
                size = orders(count)                # so large is its block
                if k <= size:
                    result += c
                    break
                k -= size                           # skip the whole block
                count[c] += 1
    return result

print([kth_text("aab", k) for k in (1, 2, 3)], kth_text("mississippi", 10_000))
```

```text
['aab', 'aba', 'baa'] ispipisssmi
```

If some orders are forbidden, subtract them in each block: count the completions, minus the forbidden completions.

### Signs between digits

> Put `+`, `-` or `*` between the digits of `"232"`, or nothing, so that the result is 8. `2*3+2` and `2+3*2`. (On LeetCode: 282, Expression Add Operators. Hard.)

Between any two digits there are four possibilities. The skeleton is clear. What is difficult is only the `*`, because it binds more strongly: after `2+3` the value is 5, but `2+3*2` is not 10. The 3 has been added too early, and must be **taken back**. So carry not only the value along, but also the **last term**:

| Next | New value | New last term |
| --- | --- | --- |
| `+ n` | value + n | n |
| `- n` | value - n | -n |
| `* n` | value - last + last · n | last · n |

For `2+3*2`: the value is 5, the last term 3. So 5 - 3 + 3 · 2 = 8.

```python title="put_signs.py"
def put_signs(digits, target):
    result = []

    def go(i, text, value, last):
        if i == len(digits):
            if value == target:
                result.append(text)
            return
        for j in range(i + 1, len(digits) + 1):
            part = digits[i:j]
            if len(part) > 1 and part[0] == "0":      # 05 is no number
                break
            n = int(part)
            if i == 0:
                go(j, part, n, n)
            else:
                go(j, f"{text}+{part}", value + n, n)
                go(j, f"{text}-{part}", value - n, -n)
                go(j, f"{text}*{part}", value - last + last * n, last * n)

    go(0, "", 0, 0)
    return result

print(put_signs("232", 8), put_signs("105", 5))
```

```text
['2+3*2', '2*3+2'] ['1*0+5', '10-5']
```

**The general idea:** if a later step can change an earlier one, carry along exactly the part that may still change.

### Estimate the rest

The last of the [six means](#cut-early), branch and bound, as a program: things with a weight and a value, a bag with a limit. The dream: things may be **cut into pieces**. Then the best filling is easy (greedy, the best value per kilogram first), and it is never worse than the real one:

```python title="pack_with_bound.py"
def pack_with_bound(things, limit):                        # (weight, value)
    things = sorted(things, key=lambda t: t[1] / t[0], reverse=True)
    best = visited = 0

    def dream(i, room):                                    # the rest, cut into pieces if necessary
        total = 0
        for weight, value in things[i:]:
            if weight > room:
                return total + value * room / weight
            total, room = total + value, room - weight
        return total

    def go(i, room, value):
        nonlocal best, visited
        visited += 1
        best = max(best, value)
        if i == len(things) or value + dream(i, room) <= best:
            return                                         # not even the dream is better
        weight, worth = things[i]
        if weight <= room:
            go(i + 1, room - weight, value + worth)
        go(i + 1, room, value)

    go(0, limit, 0)
    return best, visited

things = [(12, 24), (7, 13), (11, 23), (8, 15), (9, 16), (6, 11), (5, 9), (14, 28), (10, 19), (4, 7)] * 2
print(pack_with_bound(things, 60), 2 ** (len(things) + 1) - 1)
```

```text
(122, 11) 2097151
```

The second number says how many points of the tree were visited, the third how many there would be without any cutting. If something is to become as **small** as possible, turn it round: way so far + a lower limit for the rest (for a round trip, for example, the cheapest road out of each city that must still be left). Is this at least as much as the best so far? Then back.

## Demo lab

1. Solve `subsets`, `pay_exactly` and `queens` with the judge.
2. In `orders`, write `result.append(way)` without `[:]`. What do you get? Explain it.
3. Count how often `go` is called in the queens for n = 8. Then check the diagonals only at the end, when all queens stand. How many calls are there now?

<details>
<summary>What you should see in step 3</summary>

```python title="count_go.py"
def count(n, early):
    calls = 0
    def fits(way, c):
        r = len(way)
        return all(abs(c - d) != r - i for i, d in enumerate(way))
    def go(way):
        nonlocal calls
        calls += 1
        for c in range(n):
            if c not in way and (not early or fits(way, c)):
                go(way + [c])
    go([])
    return calls

print("check early:", count(8, True), " check at the end:", count(8, False))
```

```text
check early: 2057  check at the end: 109601
```

And if you also allowed two queens in the same column, there would be 8⁸, about 17 million. Each rule that you check early takes away whole branches.

</details>

## Exercises

**Recall**

1. What are the three questions with which you fill the skeleton?
2. Why must you store a copy?
3. What does `i > start` mean in the trick against duplicates?

**Apply**

4. **Medium: Brackets.** `python3 judge.py all_brackets`.
5. **Hard: Sudoku.** `python3 judge.py sudoku`.
6. On a telephone, 2 stands for abc, 3 for def, 4 for ghi, and so on. Return all texts that `"23"` can mean. (On LeetCode: 17. Medium.)

**Troubleshoot**

7. A program for the queens finds no solution for n = 4 instead of 2. There are three `add` and two `remove`. Explain.
8. `pay_exactly` returns `[2, 2, 3]`, `[2, 3, 2]` and `[3, 2, 2]`. What must be changed?
9. A word search in a table of letters (lesson 25) finds words that use the same cell twice. Which step is missing?

**Design**

10. Cut the text `"aab"` into pieces that all read the same backwards: `a|a|b` and `aa|b`. What is a decision, when are you finished, what is hopeless? (LeetCode 131)
11. n = 40 numbers, is there a selection with the sum exactly s? 2⁴⁰ is too much. Is there a trick with two halves?
12. A regular expression such as `^(a+)+$` takes minutes for `aaaaaaaaaaaaaaaaaaaaaaaaaaaaaa!`. (`a+` means one or more a. `( )+` means the group one or more times. `^` and `$` are the beginning and the end of the text.) Why?

<details>
<summary>Solutions</summary>

1. What is a decision? When am I finished? What is hopeless?
2. There is only one list `way`, and it is emptied again at the end.
3. An equal number was already tried as the choice at this place. It may only follow after it, not replace it.
4. See [Brackets that fit](#brackets-that-fit).
5. See [Worked example](#worked-example).
6. One decision per digit:

   ```python title="telephone.py"
   def telephone(digits):
       letters = {"2": "abc", "3": "def", "4": "ghi", "5": "jkl", "6": "mno", "7": "pqrs", "8": "tuv", "9": "wxyz"}
       result = []

       def go(i, text):
           if i == len(digits):
               result.append(text)
               return
           for c in letters[digits[i]]:
               go(i + 1, text + c)

       if digits:
           go(0, "")
       return result

   print(telephone("23"))
   ```

   ```text
   ['ad', 'ae', 'af', 'bd', 'be', 'bf', 'cd', 'ce', 'cf']
   ```

7. One set keeps places that are free again. So later positions are wrongly refused.
8. Choose only forward: hand on `start`, and let the loop begin there.
9. Mark the cell before going deeper, and remove the mark afterwards.
10. Decision: how long is the next piece? Finished: the text is used up. Hopeless: the piece is not a palindrome.
11. "Meet in the middle": calculate all 2²⁰ sums of the first half and all of the second, about a million each. Put one into a set, and look for `s - x` for each x of the other. Two million steps instead of a trillion. **The signal is n of about 40.**

    ```python title="two_halves.py"
    def all_sums(numbers):
        sums = {0}                                   # take nothing
        for x in numbers:
            sums |= {s + x for s in sums}            # each old sum, without x and with x
        return sums

    def can_reach(numbers, goal):
        middle = len(numbers) // 2
        left, right = all_sums(numbers[:middle]), all_sums(numbers[middle:])
        return any(goal - s in right for s in left)

    print(can_reach([3, 34, 4, 12, 5, 2], 9), can_reach([3, 34, 4, 12, 5, 2], 30))
    ```

    ```text
    True False
    ```

    `sums |= ...` adds all values of the second set to the first one.
12. The engine tries every way to divide the a's among the inner and outer `+`. That is backtracking without cutting, 2 to the power of the length. It is a known attack: ReDoS. Engines without going back (Go, Rust, RE2) do not have this problem.

</details>

## Break-fix scenario

Time limit: 10 minutes. This function should return all selections without duplicates. For `[1, 2, 3]` everything is fine. For `[2, 1, 2]`, `[2]` appears twice, and so does the selection of 1 and 2: as `[2, 1]` and as `[1, 2]`.

```python title="broken.py"
def subsets(nums):
    result, way = [], []

    def go(start):
        result.append(way[:])
        for i in range(start, len(nums)):
            if i > start and nums[i] == nums[i - 1]:
                continue
            way.append(nums[i])
            go(i + 1)
            way.pop()

    go(0)
    return result
```

Test it with `python3 judge.py subsets broken/32.py`. On what does the line with `continue` rely?

<details>
<summary>Solution</summary>

It only compares with the **neighbour**. So equal numbers must stand side by side: `nums = sorted(nums)` is missing at the beginning. In `[2, 1, 2]`, the two 2s are not neighbours.

A second way without sorting: a set for each level, `seen = set()` at the beginning of `go`, and `if nums[i] in seen: continue`. But then `[2, 1]` and `[1, 2]` would both be found as selections. So sorting is needed in any case.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? How many orders do 4 different things have? Type the number.
= 24

? How many selections (with the empty one) do 5 different things have? Type the number.
= 32

? What comes directly after the recursive call?
- `return`
+ Taking the choice back
- The next copy

? Why `way[:]` and not `way`?
+ The list goes on changing, so the result needs a copy
- To sort it
- It saves memory

? Each number may be used several times. With what do you go on after choosing i?
+ i
- i + 1
- 0

? What makes backtracking quick?
- A faster computer
+ Seeing early that a branch is hopeless
- More recursion

? Two queens stand at (1, 2) and (3, 4). Do they attack each other?
+ Yes, r - c is the same
- No

? Which cell of a sudoku is best to fill first?
- The one in the upper left corner
+ The one with the fewest possible numbers
- Any of them

? Only the number of solutions is wanted, and it is huge. What is probably better?
- Backtracking
+ Dynamic programming
- Sorting

? For which n is it still feasible to list all orders?
+ n = 8
- n = 20
- n = 50
```

## Common mistakes

- **Not taking back everything.**
- **Storing the list instead of a copy.**
- **Checking only at the very end.**
- **Duplicates**, because the input was not sorted or `start` was not used.
- **Not estimating the size.** For n = 30, no trick with `continue` helps.

## In production

- **Dependencies:** pip and Cargo search with backtracking for versions that fit together. uv and Poetry combine it with learning from conflicts ("PubGrub").
- **Rosters and planning:** use a solver (OR-Tools, Z3) that cuts much more cleverly than anything you could write in an afternoon.
- **Tests:** `itertools.product`, `permutations` and `combinations` give you all cases without your own code.
- **Set a time limit** for everything that tries. In the worst case, it never comes back.

## The same idea in other languages

- **[Go](/programming/go/05-slices/):** beware when copying: `append(result, way)` shares the memory. Write `slices.Clone(way)`.
- **[Rust](/programming/rust/16-collections/):** `way.clone()`. The compiler does not let you store the shared list.
- **Java:** `new ArrayList<>(way)`.

## Oral questions

1. *What is backtracking?* Strong answer: DFS through decisions, choose, deeper, take back; one shared state. ([Choose, go deeper, take it back](#choose-go-deeper-take-it-back))
2. *How do you avoid duplicate selections?* Strong answer: only forward, sort, skip equal ones on the same level; example. ([Selections](#selections))
3. *How do you check a queen in O(1)?* Strong answer: three sets, r - c and r + c. ([Queens](#queens))
4. *What does it cost?* Strong answer: size of the tree, 2ⁿ or n!, times copying; cutting; limits. ([Mental model](#mental-model))
5. *When not backtracking?* Strong answer: only number or best wanted, states repeat: dynamic programming; large n: solver, approximation. ([Mental model](#mental-model))

## Cheat sheet

| Task | Key line |
| --- | --- |
| Orders | `used[i]`, all free ones, finished when full |
| Selections | `for i in range(start, n)`, `go(i + 1)`, every state counts |
| With repetition | `go(i)` |
| Equal inputs | Sort, `if i > start and a[i] == a[i-1]: continue` |
| Sum | Sort, `if a[i] > left: break` |
| Brackets | Open if `opened < n`, close if `closed < opened` |
| Queens | Sets for `c`, `r - c`, `r + c` |
| One solution | `if go(): return True` |
| Library | `itertools.permutations, combinations, product` |

## Primary sources

- [Python: `itertools`](https://docs.python.org/3/library/itertools.html)
- [pip: dependency resolution](https://pip.pypa.io/en/stable/topics/dependency-resolution/)
- [OWASP: ReDoS](https://owasp.org/www-community/attacks/Regular_expression_Denial_of_Service_-_ReDoS)

```next
You try everything that makes sense, and nothing twice.
"Nice," says the guest. "But you don't always have to try." She puts coins on the counter: 50, 20, 10, 5. "Give me 85." Lena takes 50, 20, 10, 5, without thinking. "And if the coins were 1, 3 and 4, and I wanted 6?" Lena takes the 4, and hesitates.
/programming/dsa/33-greedy/ | Greedy algorithms
```
