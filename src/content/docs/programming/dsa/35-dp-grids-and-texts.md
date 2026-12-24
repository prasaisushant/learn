---
title: Dynamic programming in two dimensions
description: Paths through a grid, the largest square, the longest common part of two texts, and the edit distance behind diff and "did you mean".
sidebar:
  label: DP in grids and texts
  order: 35
---

*Tested with Python 3.14.6. Time: about 125 minutes with the lab.*

```story
Lena writes KITTEN down the side of the squared paper, and SITTING along the top. Into each cell goes a number.
Mira looks over her shoulder. "That looks like the map with the station."
"It is the same map," says Lena. "To the right means: add a letter. Down means: delete one. And diagonally: keep it, or replace it. I am looking for the cheapest way from the top left to the bottom right."
```

```guess
? How few changes turn KITTEN into SITTING? (Insert, delete or replace one letter each time.)
- 2
+ 3
- 5
! K becomes S, E becomes I, and a G is added. It is easy to find by eye. But how would you **prove** that two are not enough? The table does it, as a by-product.
```

## The basics first

### A number in each cell

> You stand at the upper left, and want to get to the lower right. Only right and down are allowed. Some cells are walls. In how many ways? (On LeetCode: 62 and 63, Unique Paths. Medium.)

The four questions from [lesson 34](/programming/dsa/34-dynamic-programming/#the-four-steps):

1. **State:** `f(r, c)`: number of ways to the cell in row r, column c. **Two** numbers describe where I am, so the table has two dimensions.
2. **Decision:** where did I come from last? From above or from the left. `f(r, c) = f(r-1, c) + f(r, c-1)`. A wall: 0.
3. **Beginning:** the first cell: 1.
4. **Answer:** the last cell. Order: row by row, then everything above and to the left is already finished.

```algo
title Ways to the station (X is a wall)
grid 1 _ _ _ / _ _ X _ / _ _ _ _
step One way leads to the beginning. | mark green 0:0
step The first row: only from the left. One way each. | set 0:1=1 0:2=1 0:3=1 | mark green 0:1-0:3
step Second row: the first cell only from above. The second one: 1 from above + 1 from the left. | set 1:0=1 1:1=2 | mark blue 0:1,1:0; green 1:1
step The wall: 0 ways. To the right of it: 1 from above + 0. | set 1:3=1 | mark red 1:2; blue 0:3; green 1:3
step Third row: 1, then 2 + 1 = 3, then 0 + 3 = 3. | set 2:0=1 2:1=3 2:2=3 | mark green 2:0-2:2; red 1:2
step The last cell: 1 from above + 3 from the left. | set 2:3=4 | mark blue 1:3,2:2; green 2:3 | note 4 ways
```

```python title="count_paths.py"
def count_paths(grid):
    rows, cols = len(grid), len(grid[0])
    ways = [[0] * (cols + 1) for _ in range(rows + 1)]
    ways[0][1] = 1                                  # so that the first cell becomes 1
    for r in range(1, rows + 1):
        for c in range(1, cols + 1):
            if grid[r - 1][c - 1] == 0:
                ways[r][c] = ways[r - 1][c] + ways[r][c - 1]
    return ways[rows][cols]

print(count_paths([[0, 0, 0, 0], [0, 0, 1, 0], [0, 0, 0, 0]]))
```

```text
4
```

**The border trick:** the table has one more row at the top and one more column on the left, all 0. So the first row and column need no special case. The price: `grid[r - 1][c - 1]` belongs to `ways[r][c]`. You know this from the prefix sums (lesson 10).

:::tip[First visit?]
Do the paths and the edit distance with pencil and paper: draw the table, and fill in every number yourself. After that, the code is only a copy. The largest square is for later.
:::

## Why this matters

- `git diff` shows which lines were deleted and which were added. It looks for a small number of changes between two texts (with `--minimal`, for the smallest one).
- "Did you mean `status`?" Git and Python compare your typing mistake with the words that they know, and take the closest one.
- In biology, two pieces of DNA are compared like this: where have letters been added, lost or exchanged?
- Search engines find "Restaurnat" as well.

All of these are the table on this page. With words, it is one of the most frequent hard questions in interviews.

## Objectives

After this page you can:

- solve problems on grids with DP: number, cheapest, largest
- compare two texts with a table, and explain what each of the three neighbours means
- read the changes themselves from the finished table
- reduce the memory to one row
- recognise "two texts" or "two positions" as a two-dimensional state

## Prerequisites

- [Dynamic programming](/programming/dsa/34-dynamic-programming/)
- [Matrices](/programming/dsa/11-matrices/)

## Mental model

```mermaid
flowchart TB
  A["What do I need to know to go on?"] --> B["one place: f(i)"]
  A --> C["row and column: f(r, c)"]
  A --> D["place in text 1 and in text 2: f(i, j)"]
  A --> E["beginning and end of a piece: f(i, j), lesson 37"]
```

Comparing two texts is a walk through a grid. In each cell, i letters of the first text and j letters of the second are finished.

**How you recognise it:** a grid with only two directions. Two texts or lists: "common", "similar", "turn one into the other", "fits the pattern". (If all four directions are allowed, it is a graph: then BFS or Dijkstra.)

## In depth

### The cheapest path

> Each cell costs something. What is the cheapest way from the upper left to the lower right? (On LeetCode: 64, Minimum Path Sum. Medium.)

Instead of adding, take the smaller of the two, plus my own cost. And since only the row above is ever needed, **one row** is enough:

```python title="cheapest_path.py"
def cheapest_path(grid):
    best = [float("inf")] * len(grid[0])
    best[0] = 0
    for row in grid:
        for c, cost in enumerate(row):
            left = best[c - 1] if c > 0 else float("inf")
            best[c] = min(best[c], left) + cost      # best[c] is still the value from above
    return best[-1]

print(cheapest_path([[1, 3, 1], [1, 5, 1], [4, 2, 1]]))
```

```text
7
```

Look at the line with `min`: on the right side, `best[c]` is still the old number, so the one from **above**. `best[c - 1]` is already new, so the one from the **left**. O(rows · columns) time, O(columns) memory.

In the interview: write the full table first. Then say "I only need the row above", and change it if asked.

### The largest square

> A table of 0 and 1. How large is the largest square of only 1s? (On LeetCode: 221, Maximal Square. Medium.)

The trick from lesson 34: "ends exactly here". `f(r, c)` is the side of the largest square whose **lower right corner** is this cell. When can it have side 3? If there is a square of side 2 above, on the left, **and** diagonally above. So the smallest of the three decides:

```algo
title The largest square (number = side of the square that ends here)
grid 1 1 1 0 / 1 1 1 1 / 1 1 1 1 / _ _ _ _ / 1 _ _ _ / _ _ _ _ / _ _ _ _
names 0 1 2 _ f0 f1 f2
step Above the table with 0 and 1, below the numbers. First row and first column: at most 1. | set 4:0=1 4:1=1 4:2=1 4:3=0 5:0=1 6:0=1 | mark blue 0:0-0:3
step (1, 1): above 1, left 1, diagonally 1. The smallest is 1, plus one. | set 5:1=2 | mark blue 4:0,4:1,5:0; green 5:1
step (1, 2): 1, 2, 1: the smallest is 1. Plus one. (1, 3): above is 0, so only 1. | set 5:2=2 5:3=1 | mark blue 4:1,4:2,5:1; green 5:2
step (2, 1): 2, 1, 1. Gives 2. (2, 2): above 2, left 2, diagonally 2. Gives 3! | set 6:1=2 6:2=3 | mark blue 5:1,5:2,6:1; green 6:2,0:0-2:2
step (2, 3): above 1. Gives 2. The largest was 3, so the area is 9. | set 6:3=2 | mark green 6:2,0:0-2:2 | note 3 * 3 = 9
```

```python title="largest_square.py"
def largest_square(grid):
    side = 0
    above = [0] * (len(grid[0]) + 1)
    for row in grid:
        now = [0]
        for c, cell in enumerate(row, 1):
            now.append(min(above[c], now[c - 1], above[c - 1]) + 1 if cell else 0)
        side = max(side, max(now))
        above = now
    return side * side

print(largest_square([[1, 1, 1, 0], [1, 1, 1, 1], [1, 1, 1, 1]]))
```

```text
9
```

`enumerate(row, 1)` begins to count at 1, which fits the extra column.

### What two texts have in common

> Strike out letters in both texts until the same is left in both. How long can it be? "abcde" and "ace": 3. (On LeetCode: 1143, Longest Common Subsequence. Medium.)

1. **State:** `f(i, j)`: the longest common rest of the first i letters of a and the first j of b.
2. **Decision:** look at the last two letters.
   - **Equal:** both belong to it. `f(i-1, j-1) + 1`: diagonally. (May I always take this pair? Yes, by exchange: if a best solution uses one of the two letters with another partner further in front, let these two be partners instead. It is just as long.)
   - **Different:** at least one of them must go. `max(f(i-1, j), f(i, j-1))`: from above or from the left.
3. **Beginning:** an empty text has nothing in common with anything: 0.
4. **Answer:** `f(len(a), len(b))`.

```algo
title The longest common rest of abcde and ace
grid _ _ _ / _ _ _ / _ _ _ / _ _ _ / _ _ _
cols a c e
names a b c d e
step Row a: a and a are equal: 1. The other cells take the 1 from the left. | set 0:0=1 0:1=1 0:2=1 | mark green 0:0; blue 0:1,0:2
step Row b: nothing is equal. Take the larger one from above or from the left. | set 1:0=1 1:1=1 1:2=1 | mark blue 1:0-1:2
step Row c: c and c are equal: the diagonal 1, plus 1. | set 2:0=1 2:1=2 2:2=2 | mark orange 1:0; green 2:1
step Row d: nothing is equal. | set 3:0=1 3:1=2 3:2=2 | mark blue 3:0-3:2
step Row e: e and e are equal: the diagonal 2, plus 1. | set 4:0=1 4:1=2 4:2=3 | mark orange 3:1; green 4:2
step The way back from the last cell. Where the letters were equal, go diagonally and write the letter down. Otherwise go to the larger neighbour. | mark green 0:0,2:1,4:2; gray 1:0,3:1 | note a c e
```

```python title="common_letters.py"
def common_letters(a, b):
    above = [0] * (len(b) + 1)
    for x in a:
        now = [0]
        for j, y in enumerate(b, 1):
            now.append(above[j - 1] + 1 if x == y else max(above[j], now[j - 1]))
        above = now
    return above[-1]

print(common_letters("abcde", "ace"), common_letters("abc", "def"))
```

```text
3 0
```

`diff` does exactly this with **lines** instead of letters: common lines stay, the rest of the old file is `-`, the rest of the new one is `+`.

| Similar problem | Change |
| --- | --- |
| Longest common piece **without gaps** (718) | Different: 0. The answer is the largest of all cells |
| Fewest letters to delete until both are equal (583) | `len(a) + len(b) - 2 * common` |
| Longest palindrome with gaps (516) | Common letters of the text and its mirror image |

Two warnings about these relatives:

- The trick with the mirror image works only **with gaps**. "abcxyzcba" and its mirror image "abczyxcba" have the piece "abc" in common, but "abc" is no palindrome. For the longest palindrome without gaps, go outwards from each middle ([lesson 7](/programming/dsa/07-strings/)).
- **If each piece must have at least k letters,** one number per cell is not enough. Keep a second table "how long is the equal piece that ends exactly here?", as for 718, and a second value "the best, if a chosen piece ends exactly here". When a piece has reached k letters, it may be opened. After that, it grows by one letter at a time.

### A pattern with a star

> Does the whole text fit the pattern? `.` stands for any letter. `x*` stands for **any number of x**, also none. "aab" and `c*a*b`: yes. (On LeetCode: 10, Regular Expression Matching. Hard.)

The star belongs to the letter **in front of it**. (In exercise 11, `*` alone stands for anything. This is a different problem.) `f(i, j)`: does the text from i on fit the pattern from j on?

- **A star follows at j + 1.** Two possibilities: take none, `f(i, j + 2)`. Or, if the letter fits, use up one letter and **stay** at the star: `f(i + 1, j)`.
- **Otherwise** the letter must fit: `f(i + 1, j + 1)`.

```python title="fits_pattern.py"
from functools import cache

def fits_pattern(text, pattern):
    @cache
    def f(i, j):
        if j == len(pattern):
            return i == len(text)
        fits = i < len(text) and pattern[j] in (text[i], ".")
        if j + 1 < len(pattern) and pattern[j + 1] == "*":
            return f(i, j + 2) or (fits and f(i + 1, j))
        return fits and f(i + 1, j + 1)
    return f(0, 0)

print(fits_pattern("aab", "c*a*b"), fits_pattern("aa", "a*a"), fits_pattern("ab", ".*c"))
```

```text
True True False
```

Why not simply let the star take as much as it can? For "aa" and `a*a`, it would eat both letters, and nothing would be left for the last `a`. So both possibilities must be tried, and since only (i, j) counts, each pair only once.

## Worked example

**Problem: Edit distance.** (On LeetCode: 72, Edit Distance. Medium, formerly Hard.) How few steps (insert, delete, replace) turn "kitten" into "sitting"?

1. **State:** `f(i, j)`: how few steps turn the first i letters of a into the first j of b.
2. **Decision:** what happens to the last letter?
   - Equal: nothing. `f(i-1, j-1)`.
   - **Replace:** `f(i-1, j-1) + 1` (diagonally).
   - **Delete** the last one of a: `f(i-1, j) + 1` (from above).
   - **Insert** the last one of b: `f(i, j-1) + 1` (from the left).
3. **Beginning:** turning i letters into an empty text: delete i times. An empty text into j letters: insert j times.
4. **Answer:** lower right.

Small example, "tea" into "eat":

```algo
title tea into eat
grid 0 1 2 3 / 1 _ _ _ / 2 _ _ _ / 3 _ _ _
cols _ e a t
names _ t e a
step The border: delete everything (down), or insert everything (to the right). | mark blue 0:0-0:3,1:0-3:0
step t and e are different: smallest neighbour 0, plus 1. t and a: 1 + 1. | set 1:1=1 1:2=2 | mark blue 0:0,0:1,1:0; green 1:1,1:2
step t and t are equal: take the diagonal number without adding anything. | set 1:3=2 | mark blue 0:2; green 1:3
step Row e: e and e are equal: 1. Then 2, and then 3. | set 2:1=1 2:2=2 2:3=3 | mark blue 1:0; green 2:1-2:3
step Row a: 2. Then a and a are equal: 1. Then 1 + 1. | set 3:1=2 3:2=1 3:3=2 | mark blue 2:1; green 3:1-3:3
step The way back: 2 comes from the left (insert t), 1 from the diagonal (a stays), 1 from the diagonal (e stays), 1 from above (delete t). | mark green 0:0,1:0,2:1,3:2,3:3 | note delete t, insert t: 2 steps
```

```python title="edit_distance.py"
def edit_distance(a, b):
    above = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        now = [i]
        for j, y in enumerate(b, 1):
            if x == y:
                now.append(above[j - 1])
            else:
                now.append(1 + min(above[j - 1], above[j], now[j - 1]))
        above = now
    return above[-1]

print(edit_distance("kitten", "sitting"), edit_distance("tea", "eat"))
```

```text
3 2
```

5. **Cost:** O(n · m). For two texts with 1,000 letters, a million cells: well below a second. For two books, too much.
6. **Which changes?** Keep the whole table, and walk back from the lower right. At each cell, ask: from which neighbour did this number come?

```python title="edits.py"
def edits(a, b):
    f = [[i + j if i == 0 or j == 0 else 0 for j in range(len(b) + 1)] for i in range(len(a) + 1)]
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            if a[i - 1] == b[j - 1]:
                f[i][j] = f[i - 1][j - 1]
            else:
                f[i][j] = 1 + min(f[i - 1][j - 1], f[i - 1][j], f[i][j - 1])

    changes = []
    i, j = len(a), len(b)
    while i or j:
        if i and j and a[i - 1] == b[j - 1]:
            i, j = i - 1, j - 1                                   # nothing to do
        elif i and j and f[i][j] == f[i - 1][j - 1] + 1:
            changes.append(f"replace {a[i - 1]} by {b[j - 1]}")
            i, j = i - 1, j - 1
        elif i and f[i][j] == f[i - 1][j] + 1:
            changes.append(f"delete {a[i - 1]}")
            i -= 1
        else:
            changes.append(f"insert {b[j - 1]}")
            j -= 1
    return changes[::-1]

print(edits("kitten", "sitting"))
print(edits("tea", "eat"))
```

```text
['replace k by s', 'replace e by i', 'insert g']
['delete t', 'insert t']
```

The first line of the function writes the border: `i + j`, where one of them is 0. In the lab, you do the same for the simpler table of `diff`.

## For the second visit

**The common letters themselves, with little memory.** One row is enough for the length. For the letters, you need the way back, so the full table. For two texts of a million letters, that would be 10¹² cells. *Hirschberg's* trick: cut the first text in the middle. Calculate the last row for its first half forwards, and for its second half backwards. Where the sum of both rows is largest, the best way crosses the middle. Now the problem is split into two smaller ones, with together half as many cells. All in all, this takes twice the time, and memory for only one row. `git diff` uses a relative of this idea.

**A price for opening a gap.** When comparing texts, one long gap is often more likely than ten short ones. So **opening** a gap costs much, and **going on** with it costs little. Then the cell must also know in which situation it is: "the last letters are a pair", "a gap is open in the first text", "a gap is open in the second text". So you have three tables, and the arrows between them are a picture of situations, as for the shares in [lesson 37](/programming/dsa/37-dp-advanced/).

### When every cell of the row above is allowed

> Take one number from each row. Between two rows, you may change the column as far as you like, but each column further costs 1. What is the greatest total? (On LeetCode: 1937, Maximum Number of Points with Cost. Medium.)

`f(r, c) = grid[r][c] + max over all columns k of f(r - 1, k) - |c - k|`. If each cell looks at the whole row above, this costs O(rows · columns²). For 100,000 cells in two rows, that is too slow.

Look at the row above from the **left** first. The best value that arrives at c from the left is either the one standing exactly above, or the one that has arrived at my left neighbour, minus 1. One walk is enough for the whole row. Then the same from the right:

```algo
title The row above is 9 0 0 5
grid 9 0 0 5 / _ _ _ _ / _ _ _ _ / _ _ _ _
names above from_left from_right best
step From the left: 9 arrives at column 0. One further costs 1: 8. Then 7. | set 1:0=9 1:1=8 1:2=7 | mark blue 0:0; green 1:0-1:2
step Column 3: 6 arrives from the left, and 5 stands above. The 6 is larger. | set 1:3=6 | mark blue 1:2,0:3; green 1:3
step From the right in the same way: 5, 4, 3. In column 0, the 9 above is larger than 2. | set 2:3=5 2:2=4 2:1=3 2:0=9 | mark green 2:0-2:3; blue 0:0,0:3
step The larger of the two is the answer for each column. Three short walks in place of a loop in a loop. | set 3:0=9 3:1=8 3:2=7 3:3=6 | mark green 3:0-3:3
```

```python title="most_points.py"
def most_points(grid):
    above = [0] * len(grid[0])
    for row in grid:
        n = len(row)
        left, right = above[:], above[:]
        for c in range(1, n):
            left[c] = max(left[c], left[c - 1] - 1)
        for c in range(n - 2, -1, -1):
            right[c] = max(right[c], right[c + 1] - 1)
        above = [x + max(a, b) for x, a, b in zip(row, left, right)]
    return max(above)

print(most_points([[9, 0, 0], [0, 0, 10], [0, 8, 0]]))
```

```text
24
```

9 + 10 + 8 = 27, minus 2 for the first change and 1 for the second: 24.

**The signal:** in the decision stands "over the whole row above". Then ask which **running** minimum or maximum says the same. If a cell may come from the ranges "0 to c" and "c to the end" of the row above, keep the smallest value of all beginnings and of all ends. If only the **same column** is forbidden (LeetCode 1289), the smallest and the second smallest value of the row above are enough.

### Backwards, if there is a limit on the way

> Each cell gives or takes health. You go right or down. Your health must never fall below 1. With how much must you start at least? (On LeetCode: 174, Dungeon Game. Hard.)

From the **start**, this does not work. Two ways lead to a cell. One has the higher total now, the other one was never so deep in the red before. Which one is better? You cannot say, two numbers compete. From the **end**, one number is enough: **how much health do I need when I enter this cell, in order to reach the goal alive?**

`need = max(1, min(need below, need on the right) - cell)`

```algo
title Health: what must I have when I enter?
grid -2 -3 3 / -5 -10 1 / 10 30 -5
step The goal takes 5. To still have 1 afterwards, you need 6. | mark blue 2:2 | array 6
step Table of the needs, from the back. In the bottom row, 30 gives more than enough, but at least 1 is always needed. | grid _ _ _ / _ _ 5 / 1 1 6 | mark green 1:2,2:0,2:1,2:2
step Top right: only the way down is left, so 5 - 3 = 2. In the middle: the smaller one of 1 and 5, plus 10, is 11. | grid _ _ 2 / _ 11 5 / 1 1 6 | mark green 0:2,1:1
step The rest: 6 on the left, 5 above the middle, and 7 at the start. | grid 7 5 2 / 6 11 5 / 1 1 6 | mark green 0:0; blue 0:1,0:2,1:2,2:2 | note start with 7
```

```python title="needed_health.py"
def needed_health(grid):
    cols = len(grid[0])
    need = [float("inf")] * (cols + 1)
    need[cols - 1] = 1                            # behind the goal: 1 must be left
    for row in reversed(grid):
        for c in range(cols - 1, -1, -1):
            # need[c] is still the value from below, need[c + 1] already the one on the right
            need[c] = max(1, min(need[c], need[c + 1]) - row[c])
    return need[0]

print(needed_health([[-2, -3, 3], [-5, -10, 1], [10, 30, -5]]))
```

```text
7
```

**The signal:** a limit that must hold **at every moment on the way** ("never below ..."). Then ask from the end: "what do I need from here on?"

### Two ways at once

> Go from the top left to the bottom right and pick up cherries, and then back again (up and left). Each cherry can be picked only once. How many at most? (On LeetCode: 741, Cherry Pickup. Hard. Relative: 1463.)

The obvious idea is wrong: the best way there, and then the best way through what is left. The first one may take cherries in such a way that the second one gets nothing at all. The two ways must be planned **together**. So let **two walkers start at the same time**, both from the top left. (The way back, read backwards, is also a way there.) They always take a step at the same moment:

```algo
title Two walkers at once (1: cherry, x: thorns)
grid 0 1 x / 1 0 x / 1 1 1
step Both begin at the top left. | mark green 0:0; red 0:2,1:2
step One goes right, one goes down. Each picks a cherry: 2. | mark blue 0:1; orange 1:0; red 0:2,1:2
step The first goes down to the middle (nothing), the second down to the corner: 3. | mark blue 1:1; orange 2:0; red 0:2,1:2
step The first goes down, the second to the right. They stand in the same cell, so this cherry counts once: 4. | mark green 2:1; red 0:2,1:2
step Both go to the goal: 5. | mark green 2:2; blue 0:1,1:1; orange 1:0,2:0; red 0:2,1:2 | note all 5 cherries
```

After each move, both have made the same number of steps, so `r1 + c1` and `r2 + c2` are equal. If I know r1, c1 and r2, I also know c2 = r1 + c1 - r2. Three numbers are enough for the state:

```python title="two_walkers.py"
from functools import cache

def two_walkers(grid):                               # 1: cherry, 0: nothing, -1: thorns
    n = len(grid)

    @cache
    def f(r1, c1, r2):
        c2 = r1 + c1 - r2
        if max(r1, c1, r2, c2) == n or grid[r1][c1] == -1 or grid[r2][c2] == -1:
            return float("-inf")
        if r1 == c1 == n - 1:
            return grid[r1][c1]
        here = grid[r1][c1] + (grid[r2][c2] if r1 != r2 else 0)      # the same cell counts once
        return here + max(f(r1 + 1, c1, r2 + 1),                     # both go down
                          f(r1 + 1, c1, r2),                         # the first down, the second right
                          f(r1, c1 + 1, r2 + 1),                     # the first right, the second down
                          f(r1, c1 + 1, r2))                         # both go right

    return max(0, f(0, 0, 0))

print(two_walkers([[0, 1, -1], [1, 0, -1], [1, 1, 1]]))
```

```text
5
```

O(n³) states with four decisions each. Can they meet at the same cell only at the same time? Yes: each cell is always reached after r + c steps. That is why counting once is as simple as `r1 != r2`.

Two small things in the program:

- **`-inf` means "this is impossible":** outside the field, or in the thorns. Whatever you add to it, it stays `-inf`, so `max` never chooses it as long as another way exists.
- **`max(0, ...)` at the end:** if thorns block every way, the result is `-inf`. The problem wants 0 then.

## Demo lab

1. Solve `count_paths`, `common_letters` and `edit_distance` with the judge.
2. Fill in the table for "horse" and "ros" by hand, and compare it with a program that prints it.
3. Write a small `diff`: for two lists of lines, print the common ones with a space in front, deleted ones with `-`, new ones with `+`.

<details>
<summary>Solution for step 3</summary>

```python title="small_diff.py"
def diff(old, new):
    n, m = len(old), len(new)
    same = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            if old[i - 1] == new[j - 1]:
                same[i][j] = same[i - 1][j - 1] + 1
            else:
                same[i][j] = max(same[i - 1][j], same[i][j - 1])
    result = []
    i, j = n, m
    while i or j:
        if i and j and old[i - 1] == new[j - 1]:
            i, j = i - 1, j - 1
            result.append("  " + old[i])
        elif j and (i == 0 or same[i][j - 1] >= same[i - 1][j]):
            j -= 1
            result.append("+ " + new[j])
        else:
            i -= 1
            result.append("- " + old[i])
    return result[::-1]

old = ["port 80", "user web", "timeout 30", "log on"]
new = ["port 443", "user web", "log on", "log level info"]
print("\n".join(diff(old, new)))
```

```text
- port 80
+ port 443
  user web
- timeout 30
  log on
+ log level info
```

It walks from the lower right to the beginning, and at each cell asks where the number came from. `git diff` uses a quicker way for texts that are nearly equal (the algorithm by Myers), but the result means the same.

</details>

## Exercises

**Recall**

1. What do the three neighbours mean in the edit distance?
2. Why may the memory be reduced to one row?
3. What does the extra row and column do?

**Apply**

4. **Medium: The largest square.** `python3 judge.py largest_square`.
5. **Medium:** A triangle of numbers: from each one, you go down to one of the two below it. What is the smallest sum from the top to the bottom? `[[2], [3, 4], [6, 5, 7], [4, 1, 8, 3]]` gives 11. (On LeetCode: 120)
6. **Hard:** In how many ways can "bag" be found in "babgbag" (strike out the rest)? The answer is 5. (On LeetCode: 115)

**Troubleshoot**

7. For a grid, a colleague writes `ways = [[0] * cols] * rows`. All rows are always equal. Why? (Lesson 11)
8. `common_letters` returns more than the shorter text has letters. In the line for equal letters, there is `now[j - 1] + 1`. Explain.
9. The cheapest path is calculated with DP, although going up and left is also allowed. Why is the result sometimes wrong? What is right?

**Design**

10. A search field should forgive typing mistakes, with 100,000 products. Calculating the edit distance to each one takes too long. How can it be quicker?
11. A pattern with `*` (any letters, or none) and `?` (exactly one letter) is to be compared with a file name. What are state and decision? (LeetCode 44)
12. Two versions of a file with 50,000 lines each: the table would have 2.5 billion cells. What can you do?

<details>
<summary>Solutions</summary>

1. Diagonally: keep or replace. From above: delete. From the left: insert.
2. Each cell needs only the row above and its own row. (If you want the way as well, you need the whole table.)
3. They stand for "nothing yet" (empty text, outside the grid), and save special cases.
4. See [The largest square](#the-largest-square).
5. From the bottom up, no border problems arise:

   ```python title="triangle.py"
   def smallest_way(triangle):
       best = triangle[-1][:]
       for row in triangle[-2::-1]:
           best = [x + min(best[i], best[i + 1]) for i, x in enumerate(row)]
       return best[0]

   print(smallest_way([[2], [3, 4], [6, 5, 7], [4, 1, 8, 3]]))
   ```

   ```text
   11
   ```

6. `f(i, j)`: ways to find the first j letters of the pattern in the first i of the text. The last letter of the text is not used: `f(i-1, j)`. If it fits, also: `f(i-1, j-1)`. Add both.

   ```python title="ways_to_find.py"
   def ways_to_find(text, pattern):
       ways = [1] + [0] * len(pattern)
       for x in text:
           for j in range(len(pattern), 0, -1):
               if pattern[j - 1] == x:
                   ways[j] += ways[j - 1]
       return ways[-1]

   print(ways_to_find("babgbag", "bag"))
   ```

   ```text
   5
   ```

   The inner loop runs **backwards**, so that `ways[j - 1]` is still the value from the row above. This is important for the next lesson.
7. `* rows` does not copy the row, but writes down the same one several times.
8. `now[j - 1]` is on the left: there, the letter x may already have been used. Equal letters use up **both**, so diagonally.
9. With four directions, there is no order in which all neighbours are finished before me. That is a graph with weights: Dijkstra (lesson 29).
10. First choose a few candidates cheaply: similar length, common groups of three letters (an index), or a trie which is searched with one row of the table per node and stops when the whole row is too large. Then calculate exactly only for these.
11. `f(i, j)`: do the first i letters of the name fit the first j of the pattern? Letter or `?`: diagonally. `*`: it stands for nothing (`f(i, j-1)`), or for one more letter (`f(i-1, j)`).
12. First cut off the same beginning and the same end, which is nearly everything in most cases. Then calculate only a band around the diagonal, or use the algorithm by Myers, whose cost depends on the number of differences. That is what Git does.

</details>

## Break-fix scenario

Time limit: 10 minutes. The program calculates the edit distance. For "kitten" and "sitting" it returns 3, correct. For "horse" and "ros", 3 as well, correct. But for `""` and `"abc"`, it returns 0, and for "tea" and "green tea", also 0.

```python title="broken.py"
def edit_distance(a, b):
    above = [0] * (len(b) + 1)
    for i, x in enumerate(a, 1):
        now = [i]
        for j, y in enumerate(b, 1):
            if x == y:
                now.append(above[j - 1])
            else:
                now.append(1 + min(above[j - 1], above[j], now[j - 1]))
        above = now
    return above[-1]
```

Test it with `python3 judge.py edit_distance broken/35.py`. What does the first row of the table mean?

<details>
<summary>Solution</summary>

`above[j]` in row 0 means: "turn the empty text into the first j letters of b". That takes j insertions, and not 0. So `list(range(len(b) + 1))`.

With zeros, the program solves a **different** problem: "how well does a fit somewhere at the end of b", because skipping letters of b at the beginning costs nothing. That is useful too, for searching with typing mistakes. The border decides which question is answered. So always ask what your first row and column mean, in words.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? A free grid with 2 rows and 3 columns, only right and down. How many ways? Type the number.
= 3

? And with 3 rows and 3 columns? Type the number.
= 6

? In the edit distance, what does the step from the left mean?
+ Insert a letter
- Delete a letter
- Replace a letter

? The longest common rest of "abcd" and "acbd" has how many letters? Type the number.
= 3

? The edit distance of "cat" and "cut"? Type the number.
= 1

? The edit distance of "abc" and an empty text? Type the number.
= 3

? Two letters are equal in the common rest. Where does the number come from?
- From above
- From the left
+ Diagonally, plus one

? In the largest square: above 2, left 3, diagonally 1, and the cell is 1. Which number does it get? Type it.
= 2

? How much memory does the edit distance need, if only the number is wanted?
+ One row
- The whole table
- Nothing

? All four directions are allowed in the grid, and each cell costs something. What do you use?
- DP row by row
+ Dijkstra
- Greedy
```

## Common mistakes

- **Not thinking about the border** (first row, first column).
- **`grid[r][c]` instead of `grid[r-1][c-1]`** with the extra row.
- **`[[0] * m] * n`**, which gives the same row n times.
- **Taking the neighbour on the left instead of the diagonal** for equal letters.
- **DP with four directions.** There is no order for it.

## In production

- **Ready-made:** Python has `difflib` (`unified_diff`, `get_close_matches`). For the edit distance of many words, use a library such as `rapidfuzz`, which is written in C++.
- **Databases:** PostgreSQL offers `levenshtein` (extension `fuzzystrmatch`), and `pg_trgm` for the index with groups of three letters.
- **Elasticsearch** forgives one or two mistakes per word (`fuzziness`), and builds an automaton for it instead of the table.
- **Beware of long inputs from users:** O(n · m) with two texts of a million letters stops your server. Limit the length.

## The same idea in other languages

- **[Go](/programming/go/05-slices/):** two rows, `above, now = now, above`, without allocating new ones.
- **[Rust](/programming/rust/16-collections/):** `std::mem::swap(&mut above, &mut now)`. For letters beyond ASCII, first `chars().collect::<Vec<_>>()`.
- **C:** an array `int f[n+1][m+1]`, and mind the size of the stack.

## Oral questions

1. *Explain the edit distance.* Strong answer: state in words, three neighbours, border, cost; example. ([Worked example](#worked-example))
2. *How does `diff` work?* Strong answer: longest common subsequence of lines, way back through the table; Myers for few differences. ([What two texts have in common](#what-two-texts-have-in-common))
3. *How do you reduce the memory?* Strong answer: only the row above; the way itself is then lost. ([The cheapest path](#the-cheapest-path))
4. *Why the smallest of three for the square?* Strong answer: the lower right corner needs three squares; the weakest limits it. ([The largest square](#the-largest-square))
5. *When is a grid a graph, and when DP?* Strong answer: an order without cycles (right, down) allows DP; four directions need BFS or Dijkstra. ([Mental model](#mental-model))

## Cheat sheet

| Problem | Cell (i, j) |
| --- | --- |
| Number of ways | above + left, wall 0 |
| Cheapest way | `min(above, left) + cost` |
| Largest square | `min(above, left, diagonal) + 1` |
| Common rest | equal: `diagonal + 1`, else `max(above, left)` |
| Common piece without gaps | equal: `diagonal + 1`, else 0, answer = maximum |
| Edit distance | equal: `diagonal`, else `1 + min(all three)` |
| Border of the edit distance | 0, 1, 2, 3, ... |
| One row is enough | if you do not need the way itself |
| Library | `difflib` |

## Primary sources

- [Python: `difflib`](https://docs.python.org/3/library/difflib.html)
- [Git: `--diff-algorithm`](https://git-scm.com/docs/git-diff#Documentation/git-diff.txt---diff-algorithm)
- [PostgreSQL: `fuzzystrmatch`](https://www.postgresql.org/docs/current/fuzzystrmatch.html)

```next
You know what `git diff` does, and could write it.
In the evening, Mira packs a box for the market: 10 kilograms, no more. Coffee, cups, cakes, the small machine. "The most valuable thing first?" Lena shakes her head. "The most valuable per kilogram?" She shakes it again, and takes a sheet of paper. "Give me ten columns."
/programming/dsa/36-knapsack/ | Knapsack problems
```
