---
title: Points in the plane
description: Left or right, crossing lines, the rubber band around all points, inside or outside, and the two closest points. Geometry with whole numbers.
sidebar:
  label: Points in the plane
  order: 39.5
---

*Tested with Python 3.14.6. Time: about 90 minutes with the lab.*

```story
Lena has pinned the city map to the wall, with a nail for each café that they deliver to. Mira hands her a rubber band.
"What is this for?"
"Put it around all of them, and let go."
It snaps together, and touches seven nails. The other forty lie inside. "So this is the area that we have to know," says Lena. She steps back. "And how do I explain a rubber band to a computer? It cannot see the wall. It has only pairs of numbers."
```

```guess
? How does a program find out whether three points make a left turn or a right turn?
- With angles, sine and cosine
+ With two multiplications and a comparison
- By drawing them
! It compares two slopes, and does it without dividing. So it is exact, and there is no special case for a vertical line.
```

## The basics first

### Left or right?

You walk from a to b, and then on to c. Do you turn left or right?

```algo
title a, b and two possible points c on squared paper
grid _ _ c _ _ / _ _ _ b _ / _ _ _ _ _ / a _ _ _ d
names 3 2 1 0
cols 0 1 2 3 4
step From a, go 3 to the right and 2 up: this is b. | mark blue 3:0,1:3
step c is 2 to the right and 3 up. Its way is steeper than the one to b, so c lies to the left. | mark blue 3:0,1:3; green 0:2
step d is 4 to the right and 0 up. Its way is flatter than the one to b, so d lies to the right. | mark blue 3:0,1:3; orange 3:4
```

So compare two slopes, "up per step to the right". To b: 2/3. To c: 3/2. c is on the left if `3/2 > 2/3`. [Fractions can be compared without dividing](/programming/dsa/39-mathematics/#the-remainder): multiply crosswise, `3 * 3 > 2 * 2`. In general:

`(right to b) * (up to c) - (up to b) * (right to c)`

is larger than 0 if c is on the left, smaller than 0 if it is on the right, and 0 if all three lie on one line. Here 3 · 3 - 2 · 2 = 5: left. For d: 3 · 0 - 2 · 4 = -8: right. We have looked at ways to the right only, but the formula is right in all directions, also straight up, where a slope would divide by 0. It is called the **cross product**.

:::tip[First visit?]
`turn` is the tool behind nearly everything on this page. Try it with five triples of points on squared paper. Then read the worked example, the points on a line: it is the geometry problem that is asked most often. The rest is good to know.
:::

## Why this matters

A delivery app asks "is this address in our area?" A game asks "did the ball hit the wall?" A robot asks "is there something in my way?" Maps, games, chip design and image editing all consist of these few small questions, asked a million times per second.

In interviews, geometry is rare. When it comes, most people reach for angles and decimal numbers, and then lose the points at the edges. With whole numbers and one formula, you are already ahead.

## Objectives

After this page you can:

- decide with whole numbers whether a turn goes left or right
- find the convex hull of many points
- test whether two sections cross
- decide whether a point lies inside a polygon, and calculate its area
- count points on a common line without rounding
- explain how the two closest of 100,000 points are found

## Prerequisites

- [The remainder](/programming/dsa/39-mathematics/#the-remainder): comparing fractions without dividing
- [The greatest common divisor](/programming/dsa/39-mathematics/#the-greatest-common-divisor)
- [Monotonic stack](/programming/dsa/14-monotonic-stack/), for the hull. [Halve and combine](/programming/dsa/18-sorting-algorithms/), for the closest points

## Mental model

```mermaid
flowchart TB
  A["a question about points"] --> B["which side? turn"]
  B --> C["the outside of all points: hull"]
  B --> D["do two sections cross?"]
  A --> E["inside or outside: count crossings"]
  A --> F["same line: direction as a key"]
  A --> G["nearest: sort, and look only close by"]
```

You stand in a dark field with a torch. You do not see the whole map. You can only say of one post whether it is to the left or to the right of the way ahead. That is enough: every question on this page is answered with many small "left or right".

**How you recognise it:** pairs of coordinates, "line", "area", "fence", "inside", "nearest". And ask at once: are they whole numbers? Then stay with whole numbers as long as you can.

## In depth

### The rubber band

Hammer a nail into the board for each point, and put a rubber band around all of them. The nails that it touches at its corners are the **convex hull**. How do you find them? Go through the nails from left to right, and build the lower half of the band. On its way, it may only turn **left**:

```algo
title The lower half of the band, from left to right
node a 5,2 "a"
node b 30,4 "b"
node c 50,2 "c"
node d 72,4 "d"
node e 95,2 "e"
node f 45,1 "f"
step From a to b, and on to f. That is a turn to the left. Fine so far. | mark green a,b,f | link a>b ; b>f
step The next one is c. From b over f to c is a turn to the right: f lies above the line from b to c. So f cannot be on the lower band. Take it away. | cut b>f | link b>c | mark red f; green a,b,c
step The next one is d. From b over c to d: to the right again. Take c away. From a over b to d: to the left. Good. | cut b>c | link b>d | mark red c; green a,b,d
step e: to the left. The lower half is finished: a, b, d, e. | link d>e | mark green a,b,d,e
step The same from right to left gives the upper half. | link e>f ; f>a | mark green a,b,d,e,f
```

Why is a point that was taken away never needed again? It lies above a line between two other points, so the band runs below it, whatever comes later.

```python title="convex_hull.py"
def turn(a, b, c):
    """> 0: to the left, < 0: to the right, 0: straight on."""
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

def convex_hull(points):
    points = sorted(set(points))
    if len(points) < 3:
        return points

    def half(row):
        stack = []
        for p in row:
            while len(stack) >= 2 and turn(stack[-2], stack[-1], p) <= 0:
                stack.pop()                             # this corner is not on the outside
            stack.append(p)
        return stack[:-1]                               # the last one begins the other half

    return half(points) + half(points[::-1])

print(turn((0, 0), (2, 0), (2, 1)), turn((0, 0), (1, 1), (2, 2)))
print(convex_hull([(0, 0), (4, 0), (4, 3), (2, 1), (0, 3), (2, 3), (2, 0)]))
```

```text
2 0
[(0, 0), (4, 0), (4, 3), (0, 3)]
```

Only whole numbers, no division, no special case for vertical lines. The value (without its sign) is twice the area of the triangle a, b, c.

`convex_hull` is LeetCode 587, Erect the Fence. (Hard. There, points on the edge count too: then `< 0` instead of `<= 0`, and remove duplicates at the end.) Whoever makes a right turn is thrown off the pile, exactly as in the monotonic stack (lesson 14). Then the same backwards for the upper half. O(n log n) for the sorting.

### Do two sections cross?

Section a-b and section c-d cross if c and d lie on **different sides** of the line through a and b, **and** a and b on different sides of the line through c and d. That is four times `turn`. If a turn is 0, the point lies on the line, but perhaps far outside the section. So also check whether it is within the box of the section:

```python title="sections.py"
def turn(a, b, c):                                         # as above
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

def side(a, b, c):
    t = turn(a, b, c)
    return (t > 0) - (t < 0)                               # 1 left, -1 right, 0 on the line

def on_section(a, b, p):
    return (side(a, b, p) == 0 and min(a[0], b[0]) <= p[0] <= max(a[0], b[0])
            and min(a[1], b[1]) <= p[1] <= max(a[1], b[1]))

def cross(a, b, c, d):
    if side(a, b, c) * side(a, b, d) < 0 and side(c, d, a) * side(c, d, b) < 0:
        return True
    return on_section(a, b, c) or on_section(a, b, d) or on_section(c, d, a) or on_section(c, d, b)

print(cross((0, 0), (4, 4), (0, 4), (4, 0)), cross((0, 0), (1, 1), (0, 4), (4, 0)), cross((0, 0), (1, 1), (2, 2), (3, 3)))
```

```text
True False False
```

### Inside or outside?

**Is a point inside a polygon?** Go from the point straight to the right, to infinity, and count how many edges you cross. Each crossing changes between inside and outside, and at the end you are outside. So: **odd means inside.**

```algo
title A room in the form of an L. Each cell is one square metre
grid . . . . . . / . # # . . . / . # # . . . / . # # # # . / . # # # # . / . . . . . .
step The room. The point p stands in the upper part. | set 2:2=p | mark blue 1:1-2:2,3:1-4:4; orange 2:2
step From p to the right: one wall, then only outside. One crossing, odd: inside. | set 2:2=p | mark blue 1:1-2:2,3:1-4:4; orange 2:2; green 2:3-2:5
step q stands further right, in the corner that is missing. To the right there is no wall at all. 0 crossings, even: outside. | set 2:2=# 2:4=q | mark blue 1:1-2:2,3:1-4:4; orange 2:4; red 2:5
step r stands on the left of the house. In and out again: 2 crossings, even: outside. | set 2:4=. 3:0=r | mark blue 1:1-2:2,3:1-4:4; orange 3:0; red 3:5 | note odd: inside, even: outside
```

**How large is a polygon?** Add `x1 * y2 - x2 * y1` for all edges, in order around the border, and take half of it without the sign. This is right for all polygons that do not cross themselves. (It is the cross product again: triangles with the origin, those on the far side count minus.)

```python title="polygon.py"
def edges(polygon):
    return zip(polygon, polygon[1:] + polygon[:1])          # each corner with the next one

def inside(polygon, x, y):
    odd = False
    for (x1, y1), (x2, y2) in edges(polygon):
        if (y1 > y) != (y2 > y):                            # the edge goes through the height y
            if x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):   # and crosses it on the right of x
                odd = not odd
    return odd

def area(polygon):
    return abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in edges(polygon))) / 2

corner = [(0, 0), (4, 0), (4, 2), (2, 2), (2, 4), (0, 4)]    # a room in the form of an L
print(inside(corner, 1, 3), inside(corner, 3, 3), area(corner))
```

```text
True False 12.0
```

- **`(y1 > y) != (y2 > y)`:** one end of the edge is above the height y, and the other one is not. So the edge goes through this height.
- **Where exactly?** `(y - y1) / (y2 - y1)` says how much of the way up the edge I have gone, for example one half. Then I have also gone one half of the way to the side, `(x2 - x1)`. Together with the beginning `x1`, that is the x at which the edge has the height y. If my point lies to the left of it, the ray meets the edge.

`(y1 > y) != (y2 > y)` also solves the ugly case in which the ray hits a corner exactly: of the two edges at a corner, each one counts "above" or "not above" in the same way, so nothing is counted twice, and horizontal edges are left out. Points exactly **on** the border can come out either way. Test them with `on_section` first if they matter.

## Worked example

**Problem: One line.** Return how many points lie on one straight line at most. (On LeetCode: 149, Max Points on a Line. Hard.)

1. **Simple:** each pair of points gives a line. For each line, count all points with `turn(...) == 0`: O(n³).
2. **Stand at one point,** and look at all others. The same **direction** means the same line. So count directions in a dictionary: O(n²).
3. **What is the key?** `dy / dx` is tempting. But it divides by 0 for vertical lines, and rounds. Better: keep the two whole numbers, divided by their greatest common divisor. (2, 4) and (3, 6) both become (1, 2).
4. **One spelling only.** (1, 2) and (-1, -2) are the same line. So fix the sign: dx is positive, or it is 0 and dy is positive.

```python title="on_one_line.py"
from collections import Counter
from math import gcd

def on_one_line(points):
    best = min(len(points), 1)
    for i, (x, y) in enumerate(points):
        directions = Counter()
        for x2, y2 in points[i + 1:]:
            dx, dy = x2 - x, y2 - y
            g = gcd(dx, dy)                               # never negative
            dx, dy = dx // g, dy // g
            if dx < 0 or (dx == 0 and dy < 0):            # one of the two spellings
                dx, dy = -dx, -dy
            directions[dx, dy] += 1
        best = max(best, max(directions.values(), default=0) + 1)
    return best

print(on_one_line([(1, 1), (2, 2), (3, 3), (0, 4), (2, 0), (1, 2)]))
```

```text
3
```

(All points must be different.) Why are the points **behind** place i enough? On the best line, one point comes first in the list. When we stand at it, all others of this line are still to come. O(n²). The general idea: **a key needs exactly one spelling for everything that is the same.**

## For the second visit

### The two closest points

> 100,000 cafés on a map. Which two are closest to each other?

All pairs would be 5 billion. Divide and conquer: sort by x, cut in the middle, and solve both halves. Let d be the smaller of the two results. Now only pairs with one point on **each** side are left, and they matter only if they are closer than d. So both lie in a **strip** of width d on each side of the cut.

The strip can still contain all points. But go through it from bottom to top. For each point, only those less than d higher are interesting. How many can that be? They all lie in a box with the width 2d and the height d. Divide this box into 8 small squares:

```algo
title The box above a point: 2d wide, d high, 8 squares with the side d/2
grid _ _ _ _ / _ p _ _
cols left left right right
names d d/2
step The point p. All that can be closer than d lies in this box. The cut runs down the middle. | mark orange 1:1
step One small square on the left. Its longest way, the diagonal, is about 0.7 · d. | mark orange 1:1; blue 0:0
step Two points in the same square would be closer than d. But both lie on the left, and there no two are closer than d. So at most one point per square. | mark orange 1:1; red 0:0
step The same on the right. 8 squares, at most 8 points, one of them is p itself. | mark orange 1:1; green 0:0-0:3,1:0,1:2,1:3 | note at most 7 others
```

So each point is compared with at most 7 others:

```python title="closest_pair.py"
from math import dist, inf

def closest_pair(points):
    def solve(by_x):
        """The smallest distance, and the same points sorted by y"""
        if len(by_x) <= 1:
            return inf, by_x
        middle = len(by_x) // 2
        cut = by_x[middle][0]
        d1, low = solve(by_x[:middle])
        d2, high = solve(by_x[middle:])
        d = min(d1, d2)
        by_y = sorted(low + high, key=lambda p: p[1])
        strip = [p for p in by_y if abs(p[0] - cut) < d]
        for i, p in enumerate(strip):
            for k in range(i + 1, len(strip)):               # no slice: it would copy the whole rest
                q = strip[k]
                if q[1] - p[1] >= d:
                    break                                    # all further ones are too high
                d = min(d, dist(p, q))
        return d, by_y

    return solve(sorted(points))[0]

print(closest_pair([(0, 0), (5, 1), (9, 9), (6, 2), (2, 7)]))
```

```text
1.4142135623730951
```

O(n log n): Python's sort recognises that `low + high` consists of two sorted parts, and only merges them. `math.dist` is the distance between two points.

## Demo lab

1. Solve `convex_hull`, `on_one_line` and `closest_pair` with the judge.
2. Take 1,000 random points in a square, and 1,000 in a circle. How many are on the hull? Guess first.
3. Compare `dy / dx` as a key with the pair of whole numbers, for the points (0, 0), (10¹⁷, 10¹⁷ + 1) and (10¹⁷ + 1, 10¹⁷ + 2). Are they on one line?

<details>
<summary>What you should see</summary>

```python title="hull_sizes.py"
import random
from solutions.convex_hull import convex_hull

random.seed(1)
size = 1_000_000
square = [(random.randint(-size, size), random.randint(-size, size)) for _ in range(4_000)]
circle = [(x, y) for x, y in square if x * x + y * y <= size * size]
print(len(convex_hull(square[:1000])), len(convex_hull(circle[:1000])))

a, b = 10**17, 10**17 + 1
print((a + 1) / a == (b + 1) / b, (a + 1) * b == (b + 1) * a)
```

```text
20 34
True False
```

Only a few points are on the hull. In the square, they collect at the four corners. A circle has no corners, so there are more. That is why the hull is a good first step for "the two points that are farthest apart": both are on the hull, and there are few.

The decimal numbers say "the same slope". The whole numbers say that this is wrong.

</details>

## Exercises

**Recall**

1. What does it mean if `turn(a, b, c)` is 0?
2. Why is an odd number of crossings "inside"?
3. Why must a direction be divided by the greatest common divisor?

**Apply**

4. **Hard: The fence.** `python3 judge.py convex_hull`.
5. **Hard: One line.** `python3 judge.py on_one_line`.
6. **Easy: Is it a square?** Four points in any order. Do they form a square? (On LeetCode: 593, Valid Square. Medium there.) Think of the six distances.

**Troubleshoot**

7. A hull program works for random points, but for `[(0, 0), (1, 1), (2, 2), (0, 2)]` it also returns (1, 1). Which comparison is it?
8. "Is the point in the polygon?" is right nearly always. Only when a corner has exactly the height of the point, it is sometimes wrong. The test is `min(y1, y2) <= y <= max(y1, y2)`. What happens?
9. Two sections lie on the same line, one behind the other, and do not touch. The program says that they cross. Why?

**Design**

10. A delivery area is a polygon with 2,000 corners, and 10,000 addresses per second must be tested. What do you do before the exact test?
11. Millions of cafés, and again and again: "which ones are at most 1 km away?" Is `closest_pair` the right tool?
12. Positions on the earth are given as degrees. What is wrong with `dist` there?

<details>
<summary>Solutions</summary>

1. The three points lie on one line.
2. Far away you are outside. Each wall changes the side. Going back an odd number of walls ends inside.
3. So that (2, 4) and (3, 6) become the same key.
4. See [The rubber band](#the-rubber-band).
5. See [Worked example](#worked-example).
6. A square has four equal sides, and two equal diagonals that are longer. Compare the squares of the distances, then everything stays a whole number:

   ```python title="is_square.py"
   from itertools import combinations

   def is_square(points):
       d = sorted((x1 - x2) ** 2 + (y1 - y2) ** 2 for (x1, y1), (x2, y2) in combinations(points, 2))
       return 0 < d[0] == d[3] and d[4] == d[5] == 2 * d[0]

   print(is_square([(0, 0), (1, 1), (1, 0), (0, 1)]), is_square([(0, 0), (2, 1), (2, 0), (0, 1)]))
   ```

   ```text
   True False
   ```

7. `< 0` in place of `<= 0`. Then points that lie exactly on an edge stay.
8. A corner belongs to two edges. With `<=` on both sides, a ray through a corner is counted at both of them. `(y1 > y) != (y2 > y)` counts each edge with only one of its ends.
9. All four turns are 0. Then the turns alone say nothing, and one must look whether an end lies within the box of the other section.
10. First the box around the polygon: four comparisons throw out most addresses. Then a grid: for each cell, note once "completely inside", "completely outside" or "on the border". Only the last ones need the exact test.
11. No. It answers one question about all points, once. For many questions about a neighbourhood, take a [grid](/programming/dsa/43-structures-in-systems/#who-is-near-me).
12. One degree of longitude is 111 km at the equator, and 0 km at the pole. For short distances, multiply the difference in longitude by the cosine of the latitude. For long ones, there is the haversine formula.

</details>

## Break-fix scenario

Time limit: 10 minutes. The program counts points on one line. `[(1, 1), (2, 2), (3, 3)]` gives 3, correct. But `[(2, 2), (1, 1), (3, 3)]` gives 2.

```python title="broken.py"
from collections import Counter
from math import gcd

def on_one_line(points):
    best = min(len(points), 1)
    for i, (x, y) in enumerate(points):
        directions = Counter()
        for x2, y2 in points[i + 1:]:
            dx, dy = x2 - x, y2 - y
            g = gcd(dx, dy)
            directions[dx // g, dy // g] += 1
        best = max(best, max(directions.values(), default=0) + 1)
    return best
```

Test it with `python3 judge.py on_one_line broken/39b.py`. Print the keys for the point (2, 2).

<details>
<summary>Solution</summary>

From (2, 2), the point (1, 1) has the direction (-1, -1), and (3, 3) has (1, 1). It is the same line, but there are two keys. With sorted points, the mistake never shows itself, because then all others lie on the same side.

Whatever is used as a key needs **exactly one spelling**. Turn the sign, so that dx is positive, or dx is 0 and dy is positive. And test with the points in mixed order.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? You go from (0, 0) to (2, 0) and on to (2, 5). Which turn is it?
+ Left
- Right
- Straight on

? What is `turn((0, 0), (1, 2), (3, 6))`? Type the number.
= 0

? The value of `turn` for three points is 10. How large is the triangle? Type the number.
= 5

? Why does the hull program sort the points first?
+ So that it can build the band from left to right
- So that equal points disappear
- Because dictionaries need it

? How many corners does the hull of the points (0,0), (4,0), (4,4), (0,4), (2,2) have? Type the number.
= 4

? A ray from a point crosses 3 edges of a polygon. Where is the point?
+ Inside
- Outside
- On the border

? Which key stands for the direction from (1, 1) to (5, 3)?
- (4, 2)
+ (2, 1)
- 0.5

? Two sections: c and d lie on different sides of the line through a and b. Is this enough for a crossing?
- Yes
+ No, a and b must also lie on different sides of the line through c and d

? What is the area of a polygon with the corners (0,0), (3,0), (3,2), (0,2)? Type the number.
= 6

? In the strip of the closest points, why is each point compared with only a few others?
+ Points on the same side are at least d apart, so only few fit into the box
- The strip contains only 7 points
- The rest was deleted
```

## Common mistakes

- **Slopes as decimal numbers.** They round, and vertical lines divide by 0.
- **Forgetting points on one line.** Most programs fail there, not at random points.
- **Equal points.** They have no direction, and `gcd(0, 0)` is 0.
- **The square root too early.** To compare distances, the squares are enough.
- **Mixing up the direction of y.** On a screen, y grows downwards. Then left and right are exchanged.

## In production

- **Databases can do it:** PostGIS for PostgreSQL answers "which points lie in this area?" with an index (`ST_Contains`, `ST_DWithin`).
- **First the box, then the exact test.** Every game and every map does it in this order.
- **Borders:** decide whether a point on the border counts, and write it down. Two neighbouring delivery areas must not both have it, and not both lack it.
- **Big coordinates:** in languages with 64 bits, the product of two differences can overflow if they are larger than about 2 billion.

## The same idea in other languages

- **[Go](/programming/go/):** `image.Point` for whole numbers. Use `int64` for the products.
- **[Rust](/programming/rust/):** the crate `geo` has hull, area and "contains". `i128` helps with large products.
- **JavaScript:** all numbers are decimal numbers there. Whole numbers are exact up to 2⁵³.

## Oral questions

1. *How do you test whether c is to the left of the way from a to b?* Strong answer: compare slopes, multiply crosswise, sign of the cross product, exact with whole numbers. ([Left or right?](#left-or-right))
2. *Explain the convex hull.* Strong answer: sort by x, lower half with a stack, only left turns, then backwards; O(n log n). ([The rubber band](#the-rubber-band))
3. *Is a point in a polygon?* Strong answer: ray to the right, count crossings, odd; what happens at corners and on the border. ([Inside or outside?](#inside-or-outside))
4. *How do you count the most points on one line?* Strong answer: stand at a point, direction as a reduced pair with a fixed sign, dictionary, O(n²). ([Worked example](#worked-example))
5. *How do you find the two closest points without all pairs?* Strong answer: halve by x, strip of width d, sorted by y, only a few neighbours each. ([The two closest points](#the-two-closest-points))

## Cheat sheet

| Question | Tool |
| --- | --- |
| Left or right | `(bx-ax)*(cy-ay) - (by-ay)*(cx-ax)`: > 0 is left |
| On one line | the same is 0 |
| Area of a triangle | half of it, without the sign |
| Hull | sort, stack, pop while the turn is `<= 0`, then backwards |
| Sections cross | different sides, twice; if 0, look at the box |
| Inside a polygon | crossings to the right, odd |
| Area of a polygon | half of the sum of `x1*y2 - x2*y1` |
| Direction as a key | divide by the gcd, fix the sign |
| Compare distances | squares, no root |

## Primary sources

- [Python: `math.dist`, `math.gcd`](https://docs.python.org/3/library/math.html)
- [cp-algorithms: convex hull](https://cp-algorithms.com/geometry/convex-hull.html)
- [PostGIS documentation](https://postgis.net/documentation/)

```next
Whole numbers, one formula, and a rubber band: more geometry is hardly ever asked.
"In my novel," says the guest, and opens a file of 400 pages, "the word 'nevertheless' occurs too often. Your program compares it at each place from the beginning, doesn't it?" Lena nods. "And when it has already read 'neverthe', and then an x comes?" Lena is silent. "Then it knows quite a lot, and throws everything away."
/programming/dsa/40-string-search/ | Searching in texts
```
