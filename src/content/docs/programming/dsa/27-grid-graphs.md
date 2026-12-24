---
title: Grids as graphs
description: "Each cell is a node, each neighbour a link. Islands, painting, fire that spreads, distances from everywhere at once, and mazes with extra rules."
sidebar:
  label: Grids as graphs
  order: 27
---

*Tested with Python 3.14.6. Time: about 95 minutes with the lab.*

```story
Lena puts her finger on a brown square. "Land. And here beside it, land as well. And below." When no brown square touches the last one any more, she says: "One." She looks for a square that she has not touched yet.
"Why don't you draw the links first?" asks the guest.
Lena shrugs. "I know the neighbours anyway. Up, down, left, right."
"Good," says the guest. "Many people draw them."
```

```guess
? A map has 1,000 × 1,000 squares. Do you need to build a list of neighbours first?
- Yes, with 4 million links
+ No, the neighbours of (r, c) can be calculated
- Only for the land
! (r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1). The only thing you have to check is whether you are still on the map.
```

## The basics first

### The four neighbours

You know the pattern from lesson 11:

```python title="four.py"
DIRECTIONS = [(1, 0), (-1, 0), (0, 1), (0, -1)]

def near(r, c, rows, cols):
    for dr, dc in DIRECTIONS:
        r2, c2 = r + dr, c + dc
        if 0 <= r2 < rows and 0 <= c2 < cols:
            yield r2, c2

print(list(near(0, 0, 3, 3)))
print(list(near(1, 1, 3, 3)))
```

```text
[(1, 0), (0, 1)]
[(2, 1), (0, 1), (1, 2), (1, 0)]
```

`yield` hands out one neighbour after the other. A corner has two, a cell in the middle four. If diagonal steps are allowed, there are eight directions.

### How many islands?

> 1 is land, 0 is water. Land that touches up, down, left or right belongs together. (On LeetCode: 200, Number of Islands. Medium. One of the most frequently asked problems of all.)

It is `groups` from lesson 26: for each piece of land without a tick, count one, and tick everything that is connected with it:

```algo
title Two islands
grid 1 1 0 0 / 1 0 0 1 / 0 0 1 1
step Go through all cells in order. (0,0) is land without a tick: island 1. | mark orange 0:0
step Spread from there. All land that touches it gets a tick. | mark green 0:0,0:1,1:0
step Go on. (0,1) and (1,0) have ticks already. Water does not count. | mark green 0:0,0:1,1:0; gray 0:2,0:3,1:1,1:2
step (1,3) is land without a tick: island 2. | mark green 0:0,0:1,1:0; orange 1:3
step Spread again. After that, no land without a tick is left. | mark green 0:0,0:1,1:0; blue 1:3,2:3,2:2 | note 2 islands
```

```python title="islands.py"
def islands(grid):
    rows, cols = len(grid), len(grid[0])
    count = 0
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] != 1:
                continue
            count += 1
            grid[r][c] = 0                      # the tick: land becomes water
            stack = [(r, c)]
            while stack:
                y, x = stack.pop()
                for y2, x2 in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                    if 0 <= y2 < rows and 0 <= x2 < cols and grid[y2][x2] == 1:
                        grid[y2][x2] = 0
                        stack.append((y2, x2))
    return count

print(islands([[1, 1, 0, 0], [1, 0, 0, 1], [0, 0, 1, 1]]))
```

```text
2
```

The tick is set in the grid itself: visited land becomes water. This saves memory, but **changes the input**. Ask in the interview whether you may do this. If not, take a set `seen` with pairs `(r, c)`.

**Cost:** each cell is visited a fixed number of times: O(rows × cols).

:::tip[First visit?]
Learn `islands` by heart, and the fire. With these two patterns, you solve about twenty well-known problems. The maze with broken walls is for the second visit, and so are the shapes, the two waves, and "exactly t steps" at the end of the page.
:::

## Why this matters

A picture is a grid. The "magic wand" in a drawing program is `islands` from a single cell. A program that counts cells under a microscope counts islands. A robot that cleans your flat moves on a grid, and so does each figure in many games.

And there is a second reason: grid problems are the most popular graph problems in interviews, because nobody has to explain first what a graph is.

## Objectives

After this page you can:

- treat a grid as a graph, without building links
- count, measure and paint connected areas
- let something spread from many starting points at once
- calculate the distance to the nearest target for all cells
- find the shortest way through a maze, also with extra rules
- turn a problem around: begin at the edge

## Prerequisites

- [Graphs, BFS and DFS](/programming/dsa/26-graphs/)
- [Matrices](/programming/dsa/11-matrices/): rows, columns, borders

## Mental model

```mermaid
flowchart LR
  A["which area is connected?"] --> D["DFS or BFS, one start per area"]
  B["how many steps, how many minutes?"] --> E["BFS"]
  C["how far to the nearest ...?"] --> F["BFS with ALL targets as the start"]
```

Two questions decide everything: "Do I only want to know **what belongs together**, or **how far** something is?" And: "Is there **one** start, or are there many?"

## In depth

### Paint an area

> Paint a cell and everything of the same colour that is connected with it. (On LeetCode: 733, Flood Fill. Easy.)

```python title="paint.py"
def paint(image, r, c, colour):
    old = image[r][c]
    if old == colour:
        return image                         # otherwise: an endless loop
    rows, cols = len(image), len(image[0])
    image[r][c] = colour
    stack = [(r, c)]
    while stack:
        y, x = stack.pop()
        for y2, x2 in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
            if 0 <= y2 < rows and 0 <= x2 < cols and image[y2][x2] == old:
                image[y2][x2] = colour
                stack.append((y2, x2))
    return image

print(paint([[1, 1, 1], [1, 1, 0], [1, 0, 1]], 1, 1, 2))
```

```text
[[2, 2, 2], [2, 2, 0], [2, 0, 1]]
```

The new colour is the tick. If it is the same as the old one, there is no tick, and the program would run in circles for ever. The first check is the whole joke of this problem.

If you want the **largest** island (695), count the cells taken from the pile for each one, and remember the maximum.

### Fire: many starts at once

> 2 is a burning tree, 1 a tree, 0 is empty. Each minute, the fire jumps to all neighbours. After how many minutes does everything burn? (On LeetCode: 994, Rotting Oranges. Medium.)

Minutes are steps, so BFS. But the fire starts in **several** places at the same time. No problem: put **all** of them into the line at the beginning:

```algo
title Two fires, one line
grid 2 1 1 1 / 1 1 0 1 / 0 1 1 2
step Minute 0: both fires are in the line. | mark red 0:0,2:3
step Minute 1: everybody in the line infects the neighbours. | mark red 0:0,2:3; orange 0:1,1:0,1:3,2:2 | set 0:1=2 1:0=2 1:3=2 2:2=2
step Minute 2: the next ring. The two fires meet. | mark red 0:0,2:3,0:1,1:0,1:3,2:2; orange 0:2,1:1,0:3,2:1 | set 0:2=2 1:1=2 0:3=2 2:1=2 | note 2 minutes
```

```python title="fire_minutes.py"
from collections import deque

def fire_minutes(grid):
    rows, cols = len(grid), len(grid[0])
    line = deque()
    trees = 0
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == 2:
                line.append((r, c))
            elif grid[r][c] == 1:
                trees += 1

    minutes = 0
    while line and trees:
        minutes += 1
        for _ in range(len(line)):               # exactly one minute
            r, c = line.popleft()
            for r2, c2 in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if 0 <= r2 < rows and 0 <= c2 < cols and grid[r2][c2] == 1:
                    grid[r2][c2] = 2
                    trees -= 1
                    line.append((r2, c2))
    return minutes if trees == 0 else -1

print(fire_minutes([[2, 1, 1], [1, 1, 0], [0, 1, 1]]), fire_minutes([[2, 1, 1], [0, 1, 1], [1, 0, 1]]))
```

```text
4 -1
```

- `for _ in range(len(line))`: exactly one level, as in the trees of lesson 20.
- `while line and trees`: without `trees`, one minute too many would be counted, in which nothing burns any more.
- `trees` tells at the end whether some were never reached.

This is called **multi-source BFS**. Imagine one invisible extra node that is connected with all fires. BFS from it is an ordinary BFS again. This is why it is correct.

### How far to the nearest water?

> For each cell: how many steps to the nearest 0? (On LeetCode: 542, 01 Matrix. Medium.)

The obvious way: a BFS from each cell until it finds water. For 400 × 400 cells, that can be 160,000 searches with 160,000 steps each. **Turn it around:** let the water spread. All zeros start at once, and each cell gets the number of the wave that reaches it first:

```python title="water_distance.py"
from collections import deque

def water_distance(grid):
    rows, cols = len(grid), len(grid[0])
    far = [[None] * cols for _ in range(rows)]
    line = deque()
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == 0:
                far[r][c] = 0
                line.append((r, c))
    while line:
        r, c = line.popleft()
        for r2, c2 in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= r2 < rows and 0 <= c2 < cols and far[r2][c2] is None:
                far[r2][c2] = far[r][c] + 1
                line.append((r2, c2))
    return far

print(water_distance([[0, 0, 0], [0, 1, 0], [1, 1, 1]]))
```

```text
[[0, 0, 0], [0, 1, 0], [1, 2, 1]]
```

One walk instead of 160,000. **"From each cell to the nearest target" always becomes "from all targets to each cell".**

### Turn it around: begin at the edge

> Surrounded areas (130): paint all areas of `O` that do **not** touch the edge. Water to both oceans (417): from which cells does the water flow to both edges?

Checking for each area whether it touches the edge is laborious. It is easier to begin **at the edge**: everything that can be reached from an `O` at the edge is safe. All the rest is painted.

```python title="surrounded.py"
def surrounded(board):
    rows, cols = len(board), len(board[0])
    stack = [(r, c) for r in range(rows) for c in range(cols)
             if (r in (0, rows - 1) or c in (0, cols - 1)) and board[r][c] == "O"]
    safe = set(stack)
    while stack:
        r, c = stack.pop()
        for r2, c2 in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= r2 < rows and 0 <= c2 < cols and board[r2][c2] == "O" and (r2, c2) not in safe:
                safe.add((r2, c2))
                stack.append((r2, c2))
    return ["".join("O" if (r, c) in safe else "X" for c in range(cols)) for r in range(rows)]

for line in surrounded(["XXXX", "XOOX", "XXOX", "XOXX"]):
    print(line)
```

```text
XXXX
XXXX
XXXX
XOXX
```

Whenever a problem contains "not", "surrounded" or "can't escape", try the opposite question.

**Water to both oceans** (417) uses the same trick twice. The rule: rain on a cell flows to neighbours that are **equally high or lower**. The left and the upper edge touch one ocean, the right and the lower edge the other. Following the water from each cell is slow. So go **up** from each ocean: from an edge cell to neighbours that are at least as high. Everything you reach can send its water to this ocean. The answer is what both walks have ticked:

```python title="both_oceans.py"
def both_oceans(heights):
    rows, cols = len(heights), len(heights[0])

    def climb(cells):
        seen, stack = set(cells), list(cells)
        while stack:
            r, c = stack.pop()
            for r2, c2 in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if (0 <= r2 < rows and 0 <= c2 < cols and (r2, c2) not in seen
                        and heights[r2][c2] >= heights[r][c]):          # uphill
                    seen.add((r2, c2))
                    stack.append((r2, c2))
        return seen

    first = [(0, c) for c in range(cols)] + [(r, 0) for r in range(rows)]
    second = [(rows - 1, c) for c in range(cols)] + [(r, cols - 1) for r in range(rows)]
    return sorted(climb(first) & climb(second))                         # in both sets

print(both_oceans([[1, 2, 3], [8, 9, 4], [7, 6, 5]]))
```

```text
[(0, 2), (1, 0), (1, 1), (1, 2), (2, 0), (2, 1), (2, 2)]
```

**Which cells lie on some way from A to B?** With arrows, and if a way may visit a cell twice: exactly those that A can reach **and** that can reach B. So one walk from A, one backwards from B, and take what both have ticked. This also works for "on some **shortest** way": there, the two distances must add up to the whole distance. (For ways that visit no cell twice, it is not enough: in an ordinary grid, a dead end can be reached from A and can reach B, but nobody comes through it.)

## Worked example

**Problem: A maze with a hammer.** 0 is free, 1 a wall. From the upper left to the lower right corner, with as few steps as possible. You may break through at most `breaks` walls. (On LeetCode: 1293, Shortest Path in a Grid with Obstacles Elimination. Hard.)

1. **Without a hammer** it is a plain BFS.
2. **What changes?** You can come to the same cell twice: once with 0 broken walls after a long way, once with 1 broken wall after a short one. Which one is better? Nobody can say. The short one could lack the hammer later.
3. **So the cell alone is not the whole state.** The state is **(row, column, how many breaks are left)**. This is the node.
   Think of a building with two floors. Both have the same plan. Upstairs, you still have your hammer. If you break a wall, you fall to the floor below, where you have none. The same place on two floors is two different places:

   ```algo
   title Left: one break left. Right: no break left. # is a wall
   grid . . . _ . . . / # # . _ # # . / . . . _ . . . / # # # _ # # # / . # # _ . # # / . . . _ . . .
   step Start at the upper left, with the hammer. The goal is at the lower right. | mark blue 0:0
   step Break the wall below at once. You are now on the right floor, and at the left end of the third row after only 2 steps. | mark blue 0:0; orange 1:4,2:4
   step But the next wall is closed for you. Without a hammer, this floor ends here. | mark orange 2:4; red 3:4-3:6
   step The long way on the left floor needs no hammer, but 6 steps to the same place. It already has a tick on the right floor, but not on this one. | mark blue 0:0-0:2,1:2,2:0-2:2; gray 2:4
   step Now break the wall below: step 7. Four more free steps, and you are at the goal after 11 steps. With only one tick per place, this way would have been refused. | mark blue 0:0-0:2,1:2,2:0-2:2; green 3:4,4:4,5:4-5:6 | note 11 steps
   ```

4. **Links:** to a free neighbour: the same number is left. To a wall: one less, if there is one left.
5. **Everything else** stays an ordinary BFS:

```python title="maze.py"
from collections import deque

def maze(grid, breaks):
    rows, cols = len(grid), len(grid[0])
    start = (0, 0, breaks)
    seen = {start}
    line = deque([(start, 0)])
    while line:
        (r, c, left), steps = line.popleft()
        if (r, c) == (rows - 1, cols - 1):
            return steps
        for r2, c2 in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= r2 < rows and 0 <= c2 < cols:
                state = (r2, c2, left - grid[r2][c2])
                if state[2] >= 0 and state not in seen:
                    seen.add(state)
                    line.append((state, steps + 1))
    return -1

print(maze([[0, 0, 0], [1, 1, 0], [0, 0, 0], [0, 1, 1], [0, 0, 0]], 1), maze([[0, 1, 1], [1, 1, 1], [1, 0, 0]], 1))
print(maze([[0, 0, 0], [1, 1, 0], [0, 0, 0], [1, 1, 1], [0, 1, 1], [0, 0, 0]], 1))        # the picture
```

```text
6 -1
11
```

`left - grid[r2][c2]` subtracts 1 for a wall and 0 for a free cell. No `if` is needed.

6. **Cost:** cells × (breaks + 1).

**Remember this:** if a problem has extra rules (keys and doors, one free ticket, fuel, day and night), put them **into the state**. The algorithm stays the same, only the graph grows.

## For the second visit

### How many different shapes?

(LeetCode 694, Number of Distinct Islands. Medium.) Two islands have the same shape if one can be pushed onto the other. So write down all cells **relative to the first one**: `(r - r0, c - c0)`. Equal shapes give equal lists, and a set counts them:

```python title="island_shapes.py"
def island_shapes(grid):
    rows, cols, seen, shapes = len(grid), len(grid[0]), set(), set()
    for r0 in range(rows):
        for c0 in range(cols):
            if grid[r0][c0] == 0 or (r0, c0) in seen:
                continue
            seen.add((r0, c0))
            stack, shape = [(r0, c0)], []
            while stack:
                r, c = stack.pop()
                shape.append((r - r0, c - c0))
                for r2, c2 in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                    if 0 <= r2 < rows and 0 <= c2 < cols and grid[r2][c2] == 1 and (r2, c2) not in seen:
                        seen.add((r2, c2))
                        stack.append((r2, c2))
            shapes.add(tuple(sorted(shape)))
    return len(shapes)

print(island_shapes([[1, 1, 0, 1, 1], [1, 0, 0, 1, 0], [0, 0, 0, 0, 0], [0, 1, 1, 0, 1]]))
```

```text
3
```

The first cell is always the topmost one, and of these the one on the left, since the two loops arrive there first. So it is the same corner for equal shapes. In the same walk, you can also keep the smallest and largest row and column. Then you know the frame of the island: if it has as many cells as its frame, it is a rectangle.

### Two waves, one after the other

> The fire spreads by one cell per minute. You walk by one cell per minute. Can you get from the top left to the bottom right? A cell is only allowed if you are there **before** the fire. (Relative on LeetCode: 2258, Escape the Spreading Fire. Hard.)

Do not let both run at the same time. The fire does not care about you. So first calculate for each cell **when the fire arrives**. That is the [program for the fire](#fire-many-starts-at-once), only with the times written down. (Here, 1 is fire and 2 is a wall.) Then run a second BFS for yourself, with one more condition: my time must be smaller.

```algo
title Fire times in the lower table. A step is allowed only before the fire
grid 0 _ _ _ / _ _ _ _ / f _ _ _ / 2 3 4 5 / 1 2 3 4 / 0 1 2 3
cols 0 1 2 3
names r0 r1 r2 fire0 fire1 fire2
step First wave: the fire starts at the bottom left. The lower table shows its time for each cell. | mark red 2:0,3:0-5:3
step Second wave: you. At (0, 1) you arrive after 1 minute, the fire after 3. Allowed. At (1, 0) both arrive after 1 minute: too late. | set 0:1=1 | mark green 0:0,0:1; red 1:0,2:0
step Along the top: 2 before 4, 3 before 5. | set 0:2=2 0:3=3 | mark green 0:0-0:3; red 1:0,2:0
step Down on the right: at (1, 3) after 4 minutes, but the fire is there after 4 as well. At (1, 1) and (1, 2), both also arrive at the same time. No way out. | mark green 0:0-0:3; red 1:3,1:0,2:0 | note not possible
```

```python title="escape.py"
from collections import deque

def escape(grid):                                     # 0 free, 1 fire, 2 wall
    rows, cols, far = len(grid), len(grid[0]), float("inf")

    def wave(starts, before):
        time = {cell: 0 for cell in starts}
        line = deque(starts)
        while line:
            r, c = line.popleft()
            for cell in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if (0 <= cell[0] < rows and 0 <= cell[1] < cols and cell not in time
                        and grid[cell[0]][cell[1]] != 2 and time[r, c] + 1 < before.get(cell, far)):
                    time[cell] = time[r, c] + 1
                    line.append(cell)
        return time

    fire = wave([(r, c) for r in range(rows) for c in range(cols) if grid[r][c] == 1], {})
    me = wave([(0, 0)], fire)
    return (rows - 1, cols - 1) in me

print(escape([[0, 0, 0, 0], [0, 0, 0, 0], [1, 0, 0, 0]]), escape([[0, 0, 0], [2, 2, 0], [1, 0, 0]]))
print(escape([[0, 0, 0], [2, 2, 0], [1, 2, 0]]))
```

```text
False False
True
```

In the last example, walls enclose the fire, so you escape.

- **`wave` is used twice.** It is a BFS with many starts, and returns a dictionary: cell → time of arrival.
- **`before`** says for each cell until when one must have arrived. For the fire, it is empty: nothing stops it. `before.get(cell, far)` then always returns `far`, which is infinite, and the condition is always true. For me, it holds the times of the fire. A cell that the fire never reaches is again "infinite".
- **`time[r, c]`** is the same as `time[(r, c)]`: the key is the pair.

**The signal:** something spreads by itself, and somebody moves. Calculate first what does not depend on the other one.

### Exactly t steps

In the [worked example](#worked-example), a place was not enough as a state. Here is a second example of this. "Is there a walk from A to B with **exactly** t steps? t is up to 10⁹." Counting off the steps is hopeless. But you may walk a road there and back again as often as you like, and that wastes exactly **2** steps. So only two numbers matter for each place: the shortest walk with an **even** number of steps, and the shortest one with an **odd** number. If the right one of the two is at most t, the rest can be wasted. So the state is (place, steps modulo 2):

```python title="exact_steps.py"
from collections import deque

def exact_steps(n, roads, start, goal, t):
    near = [[] for _ in range(n)]
    for a, b in roads:
        near[a].append(b)
        near[b].append(a)
    if not near[start]:                              # nowhere to go, not even there and back
        return t == 0 and start == goal
    best = {(start, 0): 0}
    line = deque([(start, 0)])
    while line:
        node, odd = line.popleft()
        for other in near[node]:
            if (other, 1 - odd) not in best:
                best[other, 1 - odd] = best[node, odd] + 1
                line.append((other, 1 - odd))
    return best.get((goal, t % 2), float("inf")) <= t

square = [[0, 1], [1, 2], [2, 3], [3, 0]]
print(exact_steps(4, square, 0, 2, 10**9), exact_steps(4, square, 0, 2, 7))
```

```text
True False
```

In a square, you can only get to the opposite corner with an even number of steps.

## Demo lab

1. Solve `islands`, `fire_minutes` and `water_distance` with the judge.
2. Write `islands` with recursion. Try it with a map of 400 × 400 land. What happens?
3. Print the wave: let `fire_minutes` print the grid after each minute.

<details>
<summary>What you should see in step 2</summary>

On your computer, a `RecursionError`: the way goes through up to 160,000 cells in a row. On LeetCode, the grids go up to 300 × 300. There, the limit is set higher, so that recursion passes. The version with a pile works everywhere, and it is not longer.

</details>

## Exercises

**Recall**

1. What is a node in a grid, and what is a link?
2. What do you do so that something spreads from many places at once?
3. When does `paint` run for ever, without the first check?

**Apply**

4. **Easy: Paint.** `python3 judge.py paint`.
5. **Hard: Hammer.** `python3 judge.py maze`.
6. How long is the coast of an island? Each side of a piece of land that touches water or the edge of the map counts 1. `[[1, 1], [1, 0]]` gives 8. Do you need a walk? (On LeetCode: 463. Easy.)

**Troubleshoot**

7. `fire_minutes` returns 1 for `[[2, 2]]`, instead of 0. Which condition is missing?
8. On some maps, `islands` finds too many. The program compares `if 0 <= y2 < cols and 0 <= x2 < rows`. Explain.
9. A maze solver with a hammer has ticks only for `(r, c)`. Why can it answer -1 although a way exists?

**Design**

10. A map of 100,000 × 100,000 cells comes row by row from a file. How do you count the islands without having all of it in memory?
11. In a game, 500 figures walk to the same goal. How do you avoid 500 searches?
12. A maze has doors `A`, `B` and keys `a`, `b`. What is the state? How many states are there for 30 × 30 cells and 6 keys?

<details>
<summary>Solutions</summary>

1. A node is a cell, a link leads to a neighbouring cell (that is allowed).
2. Put all of them into the line at the beginning, with the distance 0.
3. If the new colour is the same as the old one. Then no cell ever looks "done".
4. See [Paint an area](#paint-an-area).
5. See [Worked example](#worked-example).
6. No walk. Look at each piece of land, and count its sides without a land neighbour:

   ```python title="coast.py"
   def coast(grid):
       rows, cols = len(grid), len(grid[0])
       total = 0
       for r in range(rows):
           for c in range(cols):
               if grid[r][c]:
                   for r2, c2 in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                       if not (0 <= r2 < rows and 0 <= c2 < cols and grid[r2][c2]):
                           total += 1
       return total

   print(coast([[1, 1], [1, 0]]))
   ```

   ```text
   8
   ```

7. `while line and trees`. With `while line`, one more round is counted, in which nobody new catches fire.
8. Rows and columns are exchanged. On square maps, nobody notices. On others, the walk does not spread into a part of the map, so one island is counted several times, or an `IndexError` comes. Always test with a grid that is not square.
9. A cell is reached first by the short way with a broken wall, and gets a tick. The longer way without a broken wall is then refused, although only this one could still break the next wall.
10. Two rows are enough: give each piece of land in the new row the number of the land above or to the left. If both have different numbers, these islands are one. To put them together, you need union-find, lesson 30.
11. One BFS from the **goal**. It gives each cell its distance. Each figure then goes to the neighbour with the smallest number. This is called a flow field.
12. `(r, c, which keys I have)`. 30 × 30 × 2⁶ = 57,600 states. The keys are best stored as bits in one number, lesson 38.

</details>

## Break-fix scenario

Time limit: 10 minutes. The fire takes 4 minutes in the first example, and the program says 4. For the map `[[1, 1], [1, 1], [2, 2]]` with two fires, it says 3 instead of 2.

```python title="broken.py"
from collections import deque

def fire_minutes(grid):
    rows, cols = len(grid), len(grid[0])
    best = 0
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == 2:
                line = deque([(r, c, 0)])
                while line:
                    y, x, minute = line.popleft()
                    best = max(best, minute)
                    for y2, x2 in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                        if 0 <= y2 < rows and 0 <= x2 < cols and grid[y2][x2] == 1:
                            grid[y2][x2] = 2
                            line.append((y2, x2, minute + 1))
    if any(1 in row for row in grid):
        return -1
    return best
```

Test it with `python3 judge.py fire_minutes broken/27.py`. What does the first fire do, before the second one may begin?

<details>
<summary>Solution</summary>

The first fire burns down **everything** that it can reach, alone. The second one comes too late. All fires must start in the same line, at minute 0.

The first example has only one fire, so it could not show this. Test "many starts" with at least two.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? How many neighbours does a cell in the corner have, without diagonals? Type the number.
= 2

? How many islands are in `[[1, 0, 1], [1, 0, 0], [0, 0, 1]]`? Type the number.
= 3

? "After how many minutes ...?" Which method?
+ BFS
- DFS
- Sorting

? There are 50 fires at the beginning. How do you begin?
- With 50 searches, one after the other
+ With all 50 in the line at once
- With the one in the middle

? You want for each house the distance to the nearest school. Where does the search begin?
- At each house
+ At all schools at once
- In the middle of the map

? How can you save the memory for the ticks in `islands`?
+ Turn visited land into water
- Use recursion
- Visit each cell only once
! But only if the input may be changed.

? What does counting the islands cost for a map with n cells?
+ O(n)
- O(n log n)
- O(n²)

? In the maze with a hammer, what is a state?
- The cell
+ The cell and the number of breaks left
- The number of steps

? Areas that do not touch the edge are wanted. What is the trick?
+ Begin at the edge and mark everything that touches it
- Begin in the middle
- Sort the cells

? A map has 3 rows and 5 columns. Which condition for column `c` is right?
- `0 <= c < 3`
+ `0 <= c < 5`
- `0 < c < 5`
```

## Common mistakes

- **Rows and columns exchanged.** Test with a grid that is not square.
- **Border check after the access.** `grid[-1][c]` is no error in Python: it reads the last row!
- **Fires one after the other** instead of at once.
- **One round too many** when counting minutes.
- **Ticks without the whole state.**

## In production

- **Pictures:** areas of the same colour, objects, regions. Libraries call it "connected components".
- **Maps and delivery areas:** "the nearest branch for each street" is a search from all branches at once.
- **Games and robots** use A*, a search that prefers cells in the direction of the goal. See lesson 29.
- **Large maps** are cut into tiles, which are handled in parallel, and then joined at the borders with union-find.

## The same idea in other languages

- **[Go](/programming/go/05-slices/):** `dirs := [4][2]int{{1,0},{-1,0},{0,1},{0,-1}}`. A struct `{r, c int}` can be used directly as the key of a map.
- **[Rust](/programming/rust/16-collections/):** indexes are `usize` and cannot be negative. Use `wrapping_add` or `checked_add_signed`, or calculate with `i32`.
- **Java, C++:** put the pair into one number, `r * cols + c`. It is faster than small objects.

## Oral questions

1. *How many islands? Explain your way.* Strong answer: cell = node, one walk per area, tick, cost; ask whether the input may be changed. ([How many islands](#how-many-islands))
2. *What is multi-source BFS, and why is it correct?* Strong answer: all starts at distance 0, an extra node before them. ([Fire](#fire-many-starts-at-once))
3. *For each cell the nearest target: how?* Strong answer: turn around, one walk instead of n. ([How far to the nearest water](#how-far-to-the-nearest-water))
4. *What do you do with extra rules in a maze?* Strong answer: extend the state, count the states. ([Worked example](#worked-example))
5. *Recursion or a loop in large grids?* Strong answer: depth up to the number of cells, own stack. ([Demo lab](#demo-lab))

## Cheat sheet

| Task | Way |
| --- | --- |
| Neighbours | `((r+1,c), (r-1,c), (r,c+1), (r,c-1))`, `0 <= r2 < rows and 0 <= c2 < cols` |
| Count areas | For each cell without a tick: +1, spread |
| Largest area | Count the cells per area |
| Paint | Colour is the tick, check `old == new` first |
| Minutes | BFS level by level, all sources in the line |
| Distance to the nearest | BFS from all targets |
| Enclosed | Begin at the edge |
| Extra rules | State `(r, c, extra)` |
| Cost | O(cells), times the number of extra values |

## Primary sources

- [Red Blob Games: introduction to pathfinding](https://www.redblobgames.com/pathfinding/a-star/introduction.html), with pictures that move
- [scikit-image: `label`](https://scikit-image.org/docs/stable/api/skimage.measure.html#skimage.measure.label), connected areas in pictures

```next
You see graphs in maps and pictures, and let waves run from all sides at once.
In the kitchen hangs a list for the wedding cake: "Ice it after baking. Bake after mixing. Buy eggs before mixing. Decorate after icing." 23 lines like these, in no order. "Where do I begin?" asks Mira. "And what if one line says: buy eggs after decorating?"
/programming/dsa/28-topological-sort/ | Order and circles
```
