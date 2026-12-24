---
title: Matrices
description: Rows and columns, walking in every direction, turning a table in place, spirals, and searching a sorted table without looking at every value.
sidebar:
  label: Matrices
  order: 11
---

*Tested with Python 3.14.6. Time: about 80 minutes with the lab.*

```story
"Turn the board by a quarter. Without lifting it, and without a second board."
Lena moves the piece from the left corner to the right one. There stands another piece, which must go to the next corner. She has three pieces in one hand and loses the overview.
"You are trying to do everything at once," says the guest from table 7. "Do two **easy** things instead. First a mirror. Then another mirror."
```

```guess
? A square table should be turned by a quarter. Which two simple mirrors do this?
- Left and right, then top and bottom
+ Along the diagonal, then left and right
- Twice along the diagonal
! Left-right and top-bottom together make a **half** turn. Twice along the same diagonal gives the start again. Two different mirrors, one of them diagonal, make a quarter. Try it with a playing card.
```

## The basics first

### A table is a list of rows

A **matrix** is a table with rows and columns. In Python, it is a list of lists:

```python title="table.py"
table = [
    [1, 2, 3],
    [4, 5, 6],
]
rows, cols = len(table), len(table[0])
print(rows, "rows,", cols, "columns")
print(table[1][2])
```

```text
2 rows, 3 columns
6
```

`table[1][2]` means **row** 1, **column** 2. Read it in two steps: `table[1]` is the row `[4, 5, 6]`, and `[2]` takes its third value. First down, then right. In school, x (to the right) comes first. This causes many mistakes, so use the names `r` and `c`, never `x` and `y`.

```algo
title table[r][c]: first the row, then the column
grid 1 2 3 / 4 5 6
cols c=0 c=1 c=2
names r=0 r=1
step table[1] is the whole row 1. | mark blue 1:0-1:2
step table[1][2] is the value in column 2 of this row. | mark green 1:2
step A column does not exist as a list. You must collect it: table[0][2], table[1][2]. | mark orange 0:2,1:2
```

To visit all values, you need two loops. This is O(rows · cols). It is not "quadratic" in a bad sense, because it is simply the number of values.

### Neighbours

Many problems ask for the neighbours of a cell. Do not write four `if`. Write the **directions** as a list:

```python title="neighbours.py"
DIRECTIONS = [(-1, 0), (1, 0), (0, -1), (0, 1)]      # up, down, left, right

def neighbours(table, r, c):
    for dr, dc in DIRECTIONS:
        nr, nc = r + dr, c + dc
        if 0 <= nr < len(table) and 0 <= nc < len(table[0]):
            yield nr, nc

table = [[1, 2, 3], [4, 5, 6]]
print(list(neighbours(table, 0, 0)))
print([table[r][c] for r, c in neighbours(table, 1, 1)])
```

```text
[(1, 0), (0, 1)]
[2, 4, 6]
```

`dr` is the change of the row: -1 goes **up**, because row 0 is at the top. The check of the borders is necessary: `table[-1]` is no error in Python. It is the last row, and your program would silently look at the wrong place. For all 8 neighbours, add the four diagonals.

You will use these few lines in lesson 27 for islands and mazes, exactly as they are.

### Turn a table by a quarter

> Turn a table with n rows and n columns clockwise, in place. (On LeetCode: 48, Rotate Image. Medium.)

```algo
title Diagonal mirror, then left and right
grid 1 2 3 / 4 5 6 / 7 8 9
step The first row should become the last column. | mark blue 0:0-0:2
step Mirror along the diagonal: rows become columns. table[r][c] and table[c][r] are swapped. The diagonal itself stays. | grid 1 4 7 / 2 5 8 / 3 6 9 | mark blue 0:0,1:0,2:0; gray 1:1,2:2
step Now turn each row around. 1 2 3 stands in the last column, from top to bottom. | grid 7 4 1 / 8 5 2 / 9 6 3 | mark green 0:2,1:2,2:2
```

Why does this work for every table? Follow one cell. In a quarter turn, row 0 becomes the last column, so the cell (r, c) must go to row c, column n-1-r. The diagonal mirror brings it from (r, c) to (c, r). Turning the row around changes its column r into n-1-r. Together: (c, n-1-r). Exactly right. For a turn to the **other** side, the cell must go to (n-1-c, r). So mirror along the diagonal, to (c, r), and then swap the **rows** from top to bottom: row c becomes n-1-c.

```python title="quarter_turn.py"
def quarter_turn(table):
    n = len(table)
    for r in range(n):
        for c in range(r + 1, n):
            table[r][c], table[c][r] = table[c][r], table[r][c]
    for row in table:
        row.reverse()

table = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
quarter_turn(table)
for row in table:
    print(row)
```

```text
[7, 4, 1]
[8, 5, 2]
[9, 6, 3]
```

Look at `range(r + 1, n)`: only the cells **above** the diagonal. If you go through all cells, each pair is swapped twice, and nothing has changed at the end. This is the usual first mistake.

:::tip[First visit?]
Learn row and column, the list of directions, and the quarter turn. The spiral is an exercise in care, not in cleverness. The search in the sorted table is short and beautiful, so do not miss it.
:::

## Why this matters

A script created a heat map of 48 half hours × 7 days. The picture looked good. For three months, people planned maintenance with it, in the "quiet hours" on Wednesday. Then somebody noticed that Wednesday had exactly the same pattern as every other day. The table had been created with `[[0] * 48] * 7`: seven times the **same** row (lesson 05). Every day showed the sum of the whole week.

Tables are everywhere: pictures, spreadsheets, game boards, maps, costs from each server to each other. The mistakes are always the same three: rows and columns exchanged, borders missed, rows shared.

## Objectives

After this page you can:

- create a table correctly, and visit it by rows, columns and diagonals
- go to neighbours with a list of directions, with safe borders
- turn and mirror a table in place
- walk in a spiral with four borders
- use the first row and column as a memory
- search a sorted table in O(rows + columns)

## Prerequisites

- [Arrays](/programming/dsa/05-arrays/): in place, the trap of shared rows
- [Two pointers](/programming/dsa/08-two-pointers/): the argument "this can be ruled out"

## Mental model

```mermaid
flowchart TB
  M["Problem with a table"] --> Q{"What does it ask?"}
  Q -->|"walk in a strange order"| B["Borders or directions"]
  Q -->|"turn, mirror"| T["Two simple mirrors"]
  Q -->|"change in place"| S["Mark first, change later"]
  Q -->|"sorted table"| C["Begin in a corner, or binary search"]
  Q -->|"areas that belong together"| G["It is a graph: lesson 27"]
  Q -->|"best path to a cell"| D["Dynamic programming: lesson 35"]
```

## In depth

### Useful one-liners in Python

```python title="oneliners.py"
table = [[1, 2, 3], [4, 5, 6]]

print([list(col) for col in zip(*table)])          # rows become columns
print([row[::-1] for row in table])                # mirror left and right
print(table[::-1])                                 # mirror top and bottom
print([list(col) for col in zip(*table[::-1])])    # a quarter turn, clockwise
```

```text
[[1, 4], [2, 5], [3, 6]]
[[3, 2, 1], [6, 5, 4]]
[[4, 5, 6], [1, 2, 3]]
[[4, 1], [5, 2], [6, 3]]
```

`zip(*table)` hands the rows over as separate arguments, and `zip` takes the first of each, then the second of each: the columns. These lines create **new** tables, and they also work if the table is not square. In an interview, ask whether "in place" is wanted.

### Diagonals

On a chessboard, two cells lie on the same diagonal

- from the top left to the bottom right, if **r - c** is equal
- from the top right to the bottom left, if **r + c** is equal

```algo
title r + c is the number of the diagonal
grid 0 1 2 3 / 1 2 3 4 / 2 3 4 5
step All cells with r + c = 2 lie on one diagonal. | mark blue 0:2,1:1,2:0
step All cells with r + c = 3 on the next one. | mark green 0:3,1:2,2:1
```

So for "group by diagonal", the key is `r + c` or `r - c` (pattern 2 of lesson 06). And for the queens on a chessboard (lesson 32), three sets are enough to see in O(1) whether a queen is attacked: columns, `r + c`, `r - c`.

### A spiral

> Return all values in the order of a spiral. (On LeetCode: 54, Spiral Matrix. Medium.)

Keep four borders: `top`, `bottom`, `left`, `right`. Walk along one side, and move its border to the inside:

```python title="spiral.py"
def spiral(table):
    top, bottom = 0, len(table) - 1
    left, right = 0, len(table[0]) - 1
    result = []
    while top <= bottom and left <= right:
        for c in range(left, right + 1):              # top row, to the right
            result.append(table[top][c])
        top += 1
        for r in range(top, bottom + 1):              # last column, down
            result.append(table[r][right])
        right -= 1
        if top <= bottom:
            for c in range(right, left - 1, -1):      # bottom row, to the left
                result.append(table[bottom][c])
            bottom -= 1
        if left <= right:
            for r in range(bottom, top - 1, -1):      # first column, up
                result.append(table[r][left])
            left += 1
    return result

print(spiral([[1, 2, 3], [4, 5, 6], [7, 8, 9]]))
print(spiral([[1, 2, 3]]))
```

```text
[1, 2, 3, 6, 9, 8, 7, 4, 5]
[1, 2, 3]
```

Why the two `if`? After the first two walks, the borders have moved. If the table had only one row, there is no bottom row any more. Without the check, it would be read a second time, backwards. **Test a spiral with one row, one column, and one cell.** These three find all mistakes.

There is a lazy solution, too: take the first row off, turn the rest counter-clockwise, repeat. It is three lines long, but it copies a lot. Good for an exercise, not for an interview.

### Mark first, change later

> If a value is 0, set its whole row and column to 0. In place. (On LeetCode: 73, Set Matrix Zeroes. Medium.)

The obvious way is wrong. You see a 0, and set the row and the column to 0. Then you go on and see these **new** zeros, and set even more. At the end, everything is 0. So separate the two steps: first find out **which** rows and columns, then change:

```python title="clear_lines_sets.py"
def clear_lines(table):
    rows, cols = set(), set()
    for r, row in enumerate(table):
        for c, value in enumerate(row):
            if value == 0:
                rows.add(r)
                cols.add(c)
    for r, row in enumerate(table):
        for c in range(len(row)):
            if r in rows or c in cols:
                row[c] = 0
```

O(rows + cols) memory. This is a good answer. "And with O(1) memory?" Then the marks must go **into the table**: the first cell of a row notes "this row", the first cell of a column notes "this column". The first row and the first column themselves need two extra variables, because the cell (0, 0) would have to stand for both: is it the mark of row 0 or of column 0?

```algo
title The border as a notebook
grid 1 0 1 1 / 1 1 1 1 / 1 1 0 1
step Before anything else: is there a zero in the first row? Yes. In the first column? No. Note both in variables. | mark orange 0:1
step Look only at the inside. The 0 at (2, 2) notes itself at the start of its row and at the top of its column. | set 2:0=0 0:2=0 | mark red 2:2; blue 2:0,0:2
step Clear the inside: a cell becomes 0 if its row or its column has a mark. | set 1:1=0 1:2=0 2:1=0 2:3=0 | mark blue 2:0,0:1,0:2; green 1:1,1:2,2:1-2:3
step Only now the first row, because its variable says so. The first column stays: nobody asked for it. | set 0:0=0 0:3=0 | mark green 0:0-0:3
```

This is why both loops over the inside begin at 1: the border is the notebook, and must not be overwritten while it is still being read.

```python title="clear_lines.py"
def clear_lines(table):
    rows, cols = len(table), len(table[0])
    first_row = any(value == 0 for value in table[0])
    first_col = any(row[0] == 0 for row in table)

    for r in range(1, rows):
        for c in range(1, cols):
            if table[r][c] == 0:
                table[r][0] = table[0][c] = 0
    for r in range(1, rows):
        for c in range(1, cols):
            if table[r][0] == 0 or table[0][c] == 0:
                table[r][c] = 0

    if first_row:
        for c in range(cols):
            table[0][c] = 0
    if first_col:
        for r in range(rows):
            table[r][0] = 0

table = [[1, 1, 1], [1, 0, 1], [1, 1, 1]]
clear_lines(table)
print(table)
```

```text
[[1, 0, 1], [0, 0, 0], [1, 0, 1]]
```

The order matters. First save the state of the first row and column, then use them as a memory, and only at the end clear them. You know the thought from "the position as a memory" in lesson 05.

### Two states in one number

> The game of life: all cells change **at the same time**. A living cell with 2 or 3 living neighbours stays alive. A dead one with exactly 3 becomes alive. In place. (On LeetCode: 289, Game of Life. Medium.)

If you change a cell at once, its neighbours see the new state in place of the old one. So write a value that holds **both**: the old state in the ones, the new state in the tens... or simply, the old one as the remainder of 2, and the new one as half:

```python title="next_day.py"
def next_day(field):
    rows, cols = len(field), len(field[0])
    for r in range(rows):
        for c in range(cols):
            alive = 0
            for nr in range(max(0, r - 1), min(rows, r + 2)):
                for nc in range(max(0, c - 1), min(cols, c + 2)):
                    if (nr, nc) != (r, c):
                        alive += field[nr][nc] % 2          # the old state
            if alive == 3 or (alive == 2 and field[r][c] % 2):
                field[r][c] += 2                            # note the new state
    for row in field:
        for c in range(cols):
            row[c] //= 2                                    # keep only the new one

field = [[0, 1, 0], [0, 1, 0], [0, 1, 0]]
next_day(field)
print(field)
```

```text
[[0, 0, 0], [1, 1, 1], [0, 0, 0]]
```

0 = dead and stays dead, 1 = alive and dies, 2 = dead and becomes alive, 3 = alive and stays alive. `% 2` reads the old state, `// 2` the new one. `max(0, r - 1)` and `min(rows, r + 2)` cut the 3 × 3 square at the borders.

### The first row decides everything

> A board of 0 and 1. A move turns round a **whole row** or a **whole column** (0 becomes 1, 1 becomes 0). How few moves make everything 0? (Relatives on LeetCode: 2128, 861.)

With 20 rows and 20 columns, there are 2⁴⁰ selections of moves. But look at how little freedom there really is:

- The order of the moves does not matter, and turning the same row twice changes nothing. So for each row and column, there is only the question **yes or no**.
- Decide this for the **first row**. Then every column is decided as well: where a 1 is left in the first row, the column must be turned.
- And then every other row is decided: it is now all 0 (leave it) or all 1 (turn it). If it is mixed, there is no solution.

So there are only **two** possibilities. Try both:

```algo
title First possibility: leave row 0 as it is
grid 0 1 0 / 1 0 1 / 0 1 0
names 0 1 2
step Row 0 stays. There is a 1 in column 1. Only turning this column can repair it. | mark blue 0:0-0:2; orange 0:1
step Column 1 is turned. Now the other rows are fixed. | set 0:1=0 1:1=1 2:1=0 | mark green 0:0-0:2; orange 1:1,2:1
step Row 1 is all 1: turn it. Row 2 is all 0. | set 1:0=0 1:1=0 1:2=0 | mark green 0:0-2:2 | note 2 moves
```

The second possibility: turn row 0 first. It becomes `1 0 1`, so the columns 0 and 2 must be turned. Then row 1 is all 0, and row 2 is all 1, so it must be turned as well. That is 1 + 2 + 1 = 4 moves. So 2 is the answer.

```python title="fewest_flips.py"
def fewest_flips(board):
    best = None
    for turn_first in (0, 1):
        columns = [cell ^ turn_first for cell in board[0]]       # 1: this column must be turned
        moves = turn_first + sum(columns)
        for row in board[1:]:
            now = {cell ^ c for cell, c in zip(row, columns)}
            if len(now) == 2:
                break                                            # mixed: impossible
            moves += now.pop()                                   # all 1: one more move
        else:
            best = moves if best is None else min(best, moves)
    return best

print(fewest_flips([[0, 1, 0], [1, 0, 1], [0, 1, 0]]), fewest_flips([[0, 1], [1, 1]]))
```

```text
2 None
```

`cell ^ 1` turns a 0 into a 1 and back. (`^` gives 1 if the two are different.) So `now` holds the values of this row as they look **after** the columns have been turned. It is a set, so equal values count only once: two elements mean "mixed", one element means "all equal". `pop()` then takes out this only element, 0 or 1, and this is also the number of moves for the row. The `else` belongs to the `for`: it only runs if there was no `break`. If "all 1" is allowed as well, ask the same question for the board with all cells turned round, and take the better answer.

**The signal:** "whole rows and columns", or moves that influence each other. Ask: **if I fix the first line, is the rest forced?**

**Very many turns of the same table.** A million commands, each one "turn right", "turn left" or "mirror", on a large picture. Do not move the pixels a million times. There are only **8** possible results: four directions, each mirrored or not. So carry out all commands on a tiny 2 × 2 table with the numbers 1 to 4, see which of the 8 it is, and move the large picture once at the end.

### Search in a sorted table

> Each row is sorted from left to right, and each column from top to bottom. Is `wanted` in the table? (On LeetCode: 240, Search a 2D Matrix II. Medium.)

At the top left, both ways make the value larger. So you do not know where to go. But at the **top right**, there is a real choice: left makes it smaller, down makes it larger.

```algo
title Search for 14, beginning at the top right
grid 1 4 7 11 / 2 5 8 12 / 3 6 9 16 / 10 13 14 17
step 11 is too small. Everything to its left is even smaller. The whole row is out. Go down. | mark orange 0:3
step 12 is too small. This row is out, too. | mark gray 0:0-0:3; orange 1:3
step 16 is too large. Everything below it is even larger. The whole column is out. Go left. | mark gray 0:0-1:3; orange 2:3
step 9 is too small. Down. | mark gray 0:0-1:3,2:3,3:3; orange 2:2
step 14. Found. | mark gray 0:0-2:3,3:3; green 3:2 | note True
```

```python title="find_in_table.py"
def find_in_table(table, wanted):
    r, c = 0, len(table[0]) - 1
    while r < len(table) and c >= 0:
        if table[r][c] == wanted:
            return True
        if table[r][c] < wanted:
            r += 1
        else:
            c -= 1
    return False

table = [[1, 4, 7, 11], [2, 5, 8, 12], [3, 6, 9, 16], [10, 13, 14, 17]]
print(find_in_table(table, 14), find_in_table(table, 15))
```

```text
True False
```

Each step rules out a whole row or column: O(rows + cols). It is two pointers again, on a table. Begin where the two possible steps change the value in **different** directions. The bottom left corner works as well.

If each row even begins with a larger value than the row above ends (LeetCode 74), the table is one long sorted list. Then binary search is possible (lesson 16), with `table[i // cols][i % cols]`.

## Worked example

**Problem: Sudoku check.** A board with 9 × 9 cells is partly filled with digits, and `"."` stands for an empty cell. Is there no digit twice in any row, column or 3 × 3 box? (It does not have to be solvable.) (On LeetCode: 36, Valid Sudoku. Medium.)

1. **Understand.** 27 groups: 9 rows, 9 columns, 9 boxes. Each may hold no digit twice.
2. **Idea:** "seen before?" is a set. One set for each group. A single walk over the board puts each digit into three sets.
3. **The hard point:** to which box does cell (r, c) belong? Rows 0 to 2 give 0, rows 3 to 5 give 1: `r // 3`. The same with columns. So the key is `(r // 3, c // 3)`.
4. **Code:** one single set is enough, if each entry says what kind of group it belongs to:

```python title="sudoku.py"
def is_valid_sudoku(board):
    seen = set()
    for r in range(9):
        for c in range(9):
            digit = board[r][c]
            if digit == ".":
                continue
            for entry in (("row", r, digit), ("col", c, digit), ("box", r // 3, c // 3, digit)):
                if entry in seen:
                    return False
                seen.add(entry)
    return True

board = ["53..7....", "6..195...", ".98....6.", "8...6...3", "4..8.3..1",
         "7...2...6", ".6....28.", "...419..5", "....8..79"]
print(is_valid_sudoku(board))
board[0] = "55..7...."
print(is_valid_sudoku(board))
```

```text
True
False
```

5. **Cost:** 81 cells, so O(1) in the strict sense. For a board with n × n cells, O(n²), which is the size of the input.
6. **Remember:** `r // 3` turns a position into the number of its block. The same division makes pages out of lines and hours out of minutes.

## Demo lab

1. Solve `quarter_turn`, `spiral` and `find_in_table` with the judge.
2. Turn a table by a quarter **counter-clockwise**. Which two mirrors do you need now? Check with paper first.
3. Let a "glider" run in the game of life:

   ```python title="glider.py"
   from next_day import next_day

   field = [[0] * 6 for _ in range(6)]
   for r, c in [(0, 1), (1, 2), (2, 0), (2, 1), (2, 2)]:
       field[r][c] = 1

   for day in range(5):
       if day % 4 == 0:
           print("day", day)
           for row in field:
               print("".join("#" if x else "." for x in row))
       next_day(field)
   ```

   ```text
   [[0, 0, 0], [1, 1, 1], [0, 0, 0]]
   day 0
   .#....
   ..#...
   ###...
   ......
   ......
   ......
   day 4
   ......
   ..#...
   ...#..
   .###..
   ......
   ......
   ```

   Save the function above as `next_day.py` in the same directory (its last three lines print a field first). After four days, the same figure stands one step further to the right and down.

<details>
<summary>Solutions</summary>

2. Diagonal mirror, then top and bottom (`table.reverse()`). Or first turn each row around, then the diagonal. The other solutions are on this page.

</details>

## Exercises

**Recall**

1. What is `len(table)`, and what is `len(table[0])`?
2. Why does the diagonal mirror use `range(r + 1, n)`?
3. Which two cells lie on the same diagonal: (1, 4), (3, 2), (2, 4)?

**Apply**

4. **Medium: Clear the lines.** `python3 judge.py clear_lines`.
5. **Medium: Next day.** `python3 judge.py next_day`.
6. Reshape: turn a table with r × c values into one with r2 × c2, in the order of reading. (On LeetCode: 566, Reshape the Matrix. Easy.) Where does value number i stand?

**Troubleshoot**

7. A program reads `table[c][r]` in place of `table[r][c]`. All tests with square tables pass, although many results are wrong. Which test would find it at once?
8. `neighbours` without the check `0 <= nr`: what happens in Python for a cell in row 0? What happens in row `rows - 1`?
9. The spiral returns `[1, 2, 3, 2, 1]` for `[[1, 2, 3]]`. What is missing?

**Design**

10. A table with a million rows and a million columns has only 5 million values that are not 0. How do you store it?
11. A program adds up all values of a large table once by rows, and once by columns. In C, one of them is several times quicker. Which one, and why?
12. How would you store a chessboard so that "is this square attacked by a rook?" is answered in O(1)?

<details>
<summary>Solutions</summary>

1. The number of rows, and the number of columns.
2. Each pair must be swapped once. With all cells, each pair is swapped twice.
3. (1, 4) and (3, 2): both have r + c = 5. (2, 4) has 6, and its r - c is -2, as with no other one.
4. See [Mark first, change later](#mark-first-change-later).
5. See [Two states in one number](#two-states-in-one-number).
6. Value number i stands in row `i // cols`, column `i % cols`. (Read the line with two `for` from left to right: for each row in the table, for each x in this row, take x.)

   ```python title="reshape.py"
   def reshape(table, rows, cols):
       flat = [x for row in table for x in row]
       if len(flat) != rows * cols:
           return table
       return [flat[i * cols:(i + 1) * cols] for i in range(rows)]

   print(reshape([[1, 2, 3], [4, 5, 6]], 3, 2))
   ```

   ```text
   [[1, 2], [3, 4], [5, 6]]
   ```

7. A table with different numbers of rows and columns, such as 2 × 5, gives an `IndexError`. Never test only with squares.
8. In row 0, -1 is the **last** row, without any error. In the last row, there is an `IndexError`. So the program crashes at one border, and is silently wrong at the other.
9. The check `if top <= bottom` before the bottom row.
10. As a dictionary from (r, c) to the value, or as a list of the filled columns for each row. This is called a **sparse** matrix. The full one would have 10¹² cells.
11. By rows. In C, the rows lie one behind the other in memory, so the next value is already in the cache of the processor. By columns, each step jumps far away. In Python, the effect is smaller, because the boxes hold only addresses.
12. Two lists: the number of rooks per row and per column. A square is attacked if one of the two is larger than 0. (Rooks standing in between, or on the square itself, need extra thought. Say this aloud.)

</details>

## Break-fix scenario

Time limit: 15 minutes. A colleague turns the table by a quarter. The result looks turned, but wrong:

```python title="broken.py"
def quarter_turn(table):
    n = len(table)
    for r in range(n):
        for c in range(n):
            table[r][c], table[c][r] = table[c][r], table[r][c]
    table = [row[::-1] for row in table]
```

Test it with `python3 judge.py quarter_turn broken/11.py`. What does the table look like afterwards, and why? There are two mistakes.

<details>
<summary>Solution</summary>

The table is **unchanged**.

1. The loop over all `c` swaps each pair twice. After it, everything is where it was. Use `range(r + 1, n)`.
2. `table = [...]` creates a new list and ties only the local name to it. The caller sees nothing of it. Turn each row in place: `row.reverse()`, or write `table[:] = [...]`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? `table = [[1, 2], [3, 4], [5, 6]]`. Type `table[2][0]`.
= 5
! Row 2, column 0.

? In which direction does `dr = -1` go?
+ Up
- Down
- To the left
! Row 0 is at the top.

? A quarter turn clockwise is a mirror along the diagonal, and then ...
+ each row turned around
- the order of the rows turned around
- another diagonal mirror
! Turning the order of the rows gives a turn counter-clockwise.

? Which cells lie on the same diagonal from the top right to the bottom left?
- Equal r - c
+ Equal r + c
- Equal r × c
! One step down and one to the left leave the sum unchanged.

? In which box of a Sudoku lies row 7, column 4? Type row and column of the box, with a comma and without spaces.
= 2,1
! 7 // 3 = 2 and 4 // 3 = 1.

? You see a 0 and at once set its row and column to 0. What goes wrong?
- Nothing
+ The new zeros are taken for old ones, and too much is cleared
- The program is too slow
! Mark first, then change.

? You search a table with sorted rows and columns. Where do you begin?
- Top left
+ Top right
- In the middle
! There, one direction makes the value smaller, and the other one larger.

? What does this search cost for r rows and c columns?
- O(r · c)
+ O(r + c)
- O(log r)
! Each step rules out a whole row or column.

? What does `table[-1][0]` do in Python?
- It raises an `IndexError`
+ It reads the first value of the last row
- It gives `None`
! Therefore the borders must be checked by hand.

? A table with 6 columns is stored as one list. In which row is value number 20? Type the number.
= 3
! 20 // 6 = 3, and its column is 20 % 6 = 2.
```

## Common mistakes

- **Exchanging rows and columns.** Use the names `r` and `c`, and test with 2 × 5.
- **`[[0] * c] * r`:** all rows are the same list.
- **Going over the border with -1**, without an error message.
- **Changing cells while the neighbours still need the old value.**
- **Testing a spiral only with squares.** One row, one column, one cell.

## In production

- **Heat maps** in Grafana, tables of latency from each region to each other, and seats in a cinema are matrices.
- **Kernel and memory:** the order of the loops decides about speed. Go along the memory, not across it.
- **Graphics cards** are machines for matrices. Turning a picture, and most of what artificial intelligence does, is multiplying large tables.
- **Spreadsheets** and exports: "rows and columns exchanged" is a daily request. In `pandas`, it is `df.T`.

## The same idea in other languages

- **[Go](/programming/go/05-slices/):** `[][]int` is a slice of slices, and you must create each row with `make`. `[3][3]int` is one solid block.
- **[Rust](/programming/rust/16-collections/):** `Vec<Vec<i32>>`, or one flat `Vec` with `r * cols + c`. Swapping two cells of different rows needs care because of the borrow checker.
- **C:** `int t[3][4]` lies in memory row by row. **Fortran, R and MATLAB:** column by column.

## Oral questions

1. *Turn a table by a quarter in place, and explain why it works.* Strong answer: two mirrors make a turn, only above the diagonal, O(n²) time and O(1) memory. ([Turn a table](#turn-a-table-by-a-quarter))
2. *How do you search a table with sorted rows and columns?* Strong answer: from the top right, each step rules out a row or a column, O(r + c), and why not from the top left. ([Search in a sorted table](#search-in-a-sorted-table))
3. *How do you change a table in place if all cells depend on their neighbours?* Strong answer: both states in one number, or marks first and changes later. ([Two states](#two-states-in-one-number))
4. *How do you avoid mistakes at the borders?* Strong answer: list of directions, one check for all, -1 in Python, tests with one row and one column. ([Neighbours](#neighbours))
5. *Why can the order of two loops change the speed?* Strong answer: layout in memory, cache, by rows in C. ([Exercises](#exercises), number 11)

## Cheat sheet

| Task | Code |
| --- | --- |
| Create | `[[0] * cols for _ in range(rows)]` |
| Neighbours | `for dr, dc in [(-1,0),(1,0),(0,-1),(0,1)]`, check `0 <= nr < rows` |
| Rows become columns | `[list(c) for c in zip(*t)]`; in place: swap above the diagonal |
| Turn clockwise | Diagonal, then each row around |
| Turn counter-clockwise | Diagonal, then the order of the rows around |
| Half turn | Left-right, then top-bottom |
| Diagonals | `r - c` and `r + c` |
| Box | `(r // 3, c // 3)` |
| Flat position | `i = r * cols + c`, `r, c = divmod(i, cols)` |
| Sorted table | Begin at the top right, O(r + c) |

## Primary sources

- [Python FAQ: how do I create a multidimensional list?](https://docs.python.org/3/faq/programming.html#how-do-i-create-a-multidimensional-list)
- [Python: `zip`](https://docs.python.org/3/library/functions.html#zip)
- [NumPy: internal organization of arrays, row order and column order](https://numpy.org/doc/stable/dev/internals.html)

```next
You walk through tables in every direction, turn them, and change them without losing the old state.
With this, you have finished the arrays: everything that lies side by side. The guest takes a pack of sugar cubes, and lays them all over the café: one on the counter, one on the window sill, one under the coffee machine. On each lies a note with **where the next one is**. "This is a list, too," she says. "Now put one in the middle, without moving the others."
/programming/dsa/12-linked-lists/ | Linked lists
```
