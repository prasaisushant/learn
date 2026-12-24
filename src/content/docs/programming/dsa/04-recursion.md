---
title: Recursion
description: Functions that call themselves, what the computer keeps in mind meanwhile, how to trust a recursion, and how to stop it from becoming slow.
sidebar:
  label: Recursion
  order: 4
---

*Tested with Python 3.14.6. Time: about 110 minutes with the lab.*

```story
Lena looks at the drawing: a guest with a napkin, on which a guest sits with a napkin, on which a guest sits with a napkin ...
"Where does it end?" she asks. "Look with a magnifying glass," says the guest from table 7. In the smallest picture, the guest holds an **empty** napkin.
"If the last one was not empty," the guest says, "I would still be drawing."
```

```guess
? You stand in a long queue and want to know your position. You can only talk to the person in front of you. What is the easiest way?
- Leave the queue and count
+ Ask the person in front for their position, and add one
- It is impossible
! The person in front does exactly the same: asks the next one, and adds one. The first person in the queue simply says "one". Then the answers come back from the front to you. Nobody had to count, and everybody did the same small thing. This is recursion.
```

## The basics first

### A function that calls itself

The queue as a program. To keep it simple, the function gets your position from the front and answers how many people there are up to you:

```python title="queue_position.py"
def people_until(place):
    if place == 1:
        return 1
    return people_until(place - 1) + 1

print(people_until(4))
```

```text
4
```

A function that calls itself is **recursive**. It always has two parts:

1. **The base case:** a question so small that the answer is known at once. The first person in the queue. The empty napkin. Without it, the calls never end.
2. **The step:** make the question a little **smaller**, let somebody else answer it, and build your own answer from theirs.

### Going down and coming back

The most important thing about recursion is that it has two directions. Click through it:

```algo
title people_until(4): calls go down, answers come back
node a 10,0 "f(4)"
node b 37,0 "f(3)"
node c 64,0 "f(2)"
node d 91,0 "f(1)"
link a>b
link b>c
link c>d
row waiting:
step You ask for place 4. The function does not know the answer. It asks for place 3, and **waits**. | mark orange a; blue b | edge blue a>b | row waiting: f(4)
step f(3) does not know it either. It asks f(2), and waits. | mark orange a,b; blue c | edge blue b>c | row waiting: f(4) f(3)
step f(2) asks f(1), and waits. Three calls are now waiting at the same time. | mark orange a,b,c; blue d | edge blue c>d | row waiting: f(4) f(3) f(2)
step f(1) is the base case. It answers at once: 1. | mark orange a,b,c; green d | label d=1
step f(2) wakes up, adds 1, and answers 2. | mark orange a,b; green c,d | label c=2 | row waiting: f(4) f(3)
step f(3) adds 1 and answers 3. | mark orange a; green b,c,d | label b=3 | row waiting: f(4)
step f(4) answers 4. Nobody is waiting any more. | mark green a,b,c,d | label a=4 | row waiting:
```

You can also make both directions visible with `print`:

```python title="trace.py"
def countdown(n):
    if n == 0:
        print("start!")
        return
    print("down", n)
    countdown(n - 1)
    print("back in", n)

countdown(3)
```

```text
down 3
down 2
down 1
start!
back in 1
back in 2
back in 3
```

What stands **before** the inner call happens on the way down. What stands **after** it happens on the way back, in the opposite order. Look at this output until it is clear. Trees and graphs later need nothing more than this.

### The trick: trust

Beginners try to follow every call in their head, and get lost after the third one. Do not do this. Use the **leap of faith** in its place:

> Assume that the function already works for every **smaller** input. Then write only one step.

An example: the sum of a list. "If somebody gives me the sum of everything after the first value, what do I do?" I add the first value. And the smallest list? It is empty, sum 0:

```python title="total.py"
def total(items):
    if not items:
        return 0
    return items[0] + total(items[1:])

print(total([3, 5, 2]))
```

```text
10
```

Two questions are enough to check it: Is the base case right? Is the step right, **if** the inner answer is right? Then it is right for all lists. For 0 values because of the base case, for 1 because of 0, for 2 because of 1, and so on, like a row of dominoes.

(You would not write a sum like this at work. A loop is quicker and easier. It is a small example to practise on.)

:::tip[First visit?]
You need the two parts, the two directions, and the leap of faith. All that stands under "For the second visit" can wait. [One call becomes two](#one-call-becomes-two) is important for later. The formula in "Halve and combine" can wait until the lesson on sorting.
:::

## Why this matters

A tool should calculate the size of each directory. It called itself for every directory inside. On one server, it ran for some minutes and then crashed with `RecursionError`. Somebody had created a symbolic link in a directory that pointed to its own parent. So the directory contained itself, and the tool went down and down, and never met a base case.

`find` and `du` have solved this problem for decades. They do not follow such links, or they remember what they have visited. Directories, JSON, menus with submenus, organisations with departments, and the replies to a comment are all built in the same way: **a thing that contains things of its own kind.** For such data, recursion is not a trick for clever people. It is the simplest program there is.

## Objectives

After this page you can:

- write a recursive function with a base case and a step
- explain what the call stack holds, and why too deep a recursion fails
- draw the tree of calls, and read the cost from it
- repair a recursion that calculates the same thing many times
- turn a recursion into a loop with your own stack
- decide between a loop and recursion

## Prerequisites

- [Big O: time and memory](/programming/dsa/02-big-o/)
- [Functions](/programming/python/08-functions/), above all: each call has its own variables

## Mental model

```mermaid
flowchart TB
  Q["f(big question)"] --> B{"small enough?"}
  B -->|"yes: base case"| K["answer directly"]
  B -->|no| S["make it smaller"]
  S --> F["f(smaller question)<br/>trust it"]
  F --> C["build my answer<br/>from that answer"]
```

A manager with a large task gives a slightly smaller one to an assistant, and waits. The assistant does the same. Somewhere, there is a person whose task is so small that they just do it. Then the results travel back, and each person adds their own small part.

## In depth

### The call stack

When a function calls another one, the computer must remember where to go on later, and which values the variables had. It writes this on a card, a **frame**, and puts it on a pile: the **call stack**. When the called function returns, the top card is taken off, and the work goes on there.

Each call of a recursive function has **its own card**, with its own `n`. That is why `back in 1` and `back in 3` still know their numbers, although it is the same function.

The pile costs memory. A recursion that is n levels deep needs O(n) memory, even if it creates no list. And the pile is limited. Python stops at about 1000 levels:

```python title="too_deep.py"
import sys

def people_until(place):
    if place == 1:
        return 1
    return people_until(place - 1) + 1

print("limit:", sys.getrecursionlimit())
try:
    people_until(5000)
except RecursionError as error:
    print("RecursionError:", error)
```

```text
limit: 1000
RecursionError: maximum recursion depth exceeded
```

The same error comes if the base case is missing or is never reached. So with a `RecursionError`, ask in this order:

1. Is there a base case, and does **every** input reach it? (`people_until(0)` jumps over `place == 1` and goes on to -1, -2 and so on.)
2. Does the question become smaller in each step?
3. If both are right: is it simply too deep? Then use a loop, or raise the limit with `sys.setrecursionlimit(20_000)` if you know how deep it can get.

LeetCode sets a much higher limit for Python itself. On your own machine and at work, you must think of it.

### One call becomes two

Until now, each call made one new call. That is a chain. It becomes exciting when a call makes **two**.

**How many ways lead up a staircase**, if you take 1 or 2 steps each time? (On LeetCode: 70, Climbing Stairs.) Think of your **last** move. It was either a 1-step or a 2-step. So:

> ways(n) = ways(n - 1) + ways(n - 2)

```python title="climb_ways_slow.py"
def climb_ways_slow(steps):
    if steps <= 1:
        return 1     # one step: one way. No step: also one way, to stand still
    return climb_ways_slow(steps - 1) + climb_ways_slow(steps - 2)

print([climb_ways_slow(n) for n in range(8)])
```

```text
[1, 1, 2, 3, 5, 8, 13, 21]
```

Two lines, and right. (These are the famous Fibonacci numbers.) Now draw the calls for 5 steps:

```algo
title The tree of calls for climb_ways(5)
node 5 50,0
node 4 27,0.9
node 3b 78,0.9 "3"
node 3 13,1.8
node 2b 42,1.8 "2"
node 2c 68,1.8 "2"
node 1e 92,1.8 "1"
node 2 5,2.7
node 1b 20,2.7 "1"
node 1c 36,2.7 "1"
node 0b 49,2.7 "0"
node 1d 62,2.7 "1"
node 0c 75,2.7 "0"
link 5 4
link 5 3b
link 4 3
link 4 2b
link 3b 2c
link 3b 1e
link 3 2
link 3 1b
link 2b 1c
link 2b 0b
link 2c 1d
link 2c 0c
step Each node is one call. 5 asks 4 and 3. 4 asks 3 and 2. (Below the 2 on the far left, two more calls are left out.) | mark blue 5,4,3b
step Look for the 3. It is calculated twice, with everything below it. | mark orange 3,3b
step And the 2 three times. For larger numbers, this explodes. | mark red 2,2b,2c
```

Each level has up to twice as many calls as the one above it. This makes about O(2ⁿ) calls. (More exactly, it grows by a factor of 1.6 with each step.) For 30 steps, it is more than a million calls. For 100, you would wait for millions of years.

**The repair: write down what you have calculated.** The tree has many nodes, but only n **different** questions:

```python title="climb_ways.py"
def climb_ways(steps):
    known = {0: 1, 1: 1}

    def ways(n):
        if n not in known:
            known[n] = ways(n - 1) + ways(n - 2)
        return known[n]

    return ways(steps)

print(climb_ways(5), climb_ways(100))
```

```text
8 573147844013817084101
```

Each question is now answered once: O(n) time. This is called **memoization** (without an r: you write a memo). Python has it ready as a decorator, `functools.cache`:

```python title="climb_cache.py"
from functools import cache

@cache
def ways(n):
    return 1 if n <= 1 else ways(n - 1) + ways(n - 2)

print(ways(100))
```

```text
573147844013817084101
```

The [Python page on decorators](/programming/python/15-decorators/) shows how `@cache` works. Remember this moment. Recursion plus a memo is already **dynamic programming**, the topic that people fear most. Lesson 34 begins exactly here.

### Halve and combine

**Problem: Power.** Calculate x to the power of n, without `**`. (On LeetCode: 50, Pow(x, n). Medium.)

The step "x · x^(n-1)" makes n calls. For n = 1,000,000,000 this is hopeless. But look:

> 3⁸ = 3⁴ · 3⁴, and 3⁴ is needed only **once**

So halve n each time. If n is odd, one more x is left over:

```python title="power.py"
def power(x, n):
    if n < 0:
        return 1 / power(x, -n)
    if n == 0:
        return 1
    half = power(x, n // 2)
    if n % 2 == 0:
        return half * half
    return half * half * x

print(power(2, 10), power(3, 5), power(2, -2))
```

```text
1024 243 0.25
```

Follow it for n = 10: 10, 5, 2, 1, 0. Four halvings, so five calls: O(log n). For a billion, 30 halvings are enough.

:::caution[One small change makes it slow]
Write `return power(x, n // 2) * power(x, n // 2)`, and it is O(n) again. Each call then makes two calls, and all savings are lost. Call once, keep the result in a variable.
:::

This idea, **cut the problem into parts, solve each of them, and combine the results**, is called **divide and conquer**. To find its cost, ask how much work is done on each level, and how many levels there are:

| Form | Example | Work per level | Cost |
| --- | --- | --- | --- |
| One half, little work | Binary search, `power` | O(1) | O(log n) |
| Two halves, little work | Sum of a tree | Grows: 1, 2, 4, ..., n | O(n) |
| Two halves, and O(n) to combine | Merge sort | O(n) on each of log n levels | O(n log n) |
| Three halves, and O(n) to combine | Multiplying long numbers (below) | Grows by 3/2 per level | O(n^1.58) |
| Two calls that are smaller by one | `climb_ways_slow` | Doubles, n levels | O(2ⁿ) |

**How do you find such a cost yourself?** Write down the work of the first levels, and look at how it changes from level to level:

- **It gets less:** the top level decides. Example: one half, and O(n) work: n + n/2 + n/4 + ... < 2n, so O(n).
- **It stays the same:** one level times the number of levels. Example: merge sort, n · log n.
- **It grows:** the lowest level decides, so count the smallest questions. With 3 calls of half the size there are 3 · 3 · 3 ... = 3^(log₂ n) of them. This is the same as n^(log₂ 3), about n^1.58. (Why the same? Take the logarithm of both: log₂ n · log₂ 3, only the order is different.)

This is the **master theorem**, told without formulas.

A famous case is the multiplication of two very long numbers. By hand, each digit meets each other one: n². If you split both numbers into halves, you need four products of half the size, and that is n² again. In 1960, Karatsuba found that **three** products are enough: `a·c`, `b·d` and `(a+b)·(c+d)`, because the last one minus the other two gives exactly the missing middle part. One call less on each level, and n² becomes n^1.58. Python does this with very long numbers.

### Data that contains itself

The best place for recursion is data with a depth that you do not know. A list in lists, for example:

```python title="flatten.py"
def flatten(items):
    result = []
    for item in items:
        if isinstance(item, list):
            result.extend(flatten(item))
        else:
            result.append(item)
    return result

print(flatten([1, [2, [3, 4]], 5]))
```

```text
[1, 2, 3, 4, 5]
```

Where is the base case? There is no `if` for it. If a list contains no more lists, the function makes no more calls. The base case is hidden, but it is there. With only loops, you would need one loop per level, and you do not know how many levels there are.

In the same way, you find a key somewhere in a deeply nested JSON document:

```python title="find_key.py"
def find_all(data, key):
    """Return all values that belong to this key, at any depth."""
    found = []
    if isinstance(data, dict):
        for k, v in data.items():
            if k == key:
                found.append(v)
            found += find_all(v, key)
    elif isinstance(data, list):
        for item in data:
            found += find_all(item, key)
    return found

pod = {"spec": {"containers": [{"image": "web:1.4"}, {"image": "proxy:2.0"}],
                "initContainers": [{"image": "setup:1.0"}]}}
print(find_all(pod, "image"))
```

```text
['web:1.4', 'proxy:2.0', 'setup:1.0']
```

### Results on the way down, results on the way back

There are two styles. Both count how deep a nested list is:

```python title="depth.py"
def depth_back(items):
    """Ask the children, then build the answer from their answers."""
    return 1 + max((depth_back(x) for x in items if isinstance(x, list)), default=0)

def depth_down(items):
    """Take the level along on the way down, and note the best."""
    best = 0
    def walk(items, level):
        nonlocal best
        best = max(best, level)
        for x in items:
            if isinstance(x, list):
                walk(x, level + 1)
    walk(items, 1)
    return best

print(depth_back([1, [2, [3]], []]), depth_down([1, [2, [3]], []]))
```

```text
3 3
```

The one line in `depth_back` is short for this:

```python norun
deepest = 0
for x in items:
    if isinstance(x, list):
        deepest = max(deepest, depth_back(x))
return 1 + deepest
```

For `[]`, nothing is deeper, so the answer is 1 + 0. This is what `default=0` does in the short form.
- **On the way back:** the function **returns** its result. The parent combines. Often shorter.
- **On the way down:** the function gets extra **parameters** that say what has happened above. A variable outside collects the result. `nonlocal` says that `best` belongs to the outer function. You need it only if the inner function gives the **name** a new value (`best = ...`). Reading it needs nothing. Changing a list or a dictionary in place (`known[n] = ...`, as in `climb_ways`) needs nothing either, because the name still belongs to the same object.

If you are stuck with a tree problem later, ask: "Does the parent need something from the child, or the child something from the parent?" The answer chooses the style.

### Every recursion can become a loop

The computer keeps waiting calls on a pile. So you can keep the pile yourself, in a list, and use a loop:

```python title="flatten_loop.py"
def flatten(items):
    result = []
    todo = list(reversed(items))
    while todo:
        item = todo.pop()
        if isinstance(item, list):
            todo.extend(reversed(item))
        else:
            result.append(item)
    return result

print(flatten([1, [2, [3, 4]], 5]))
```

```text
[1, 2, 3, 4, 5]
```

`todo` holds what is still to be done. `reversed` is needed because `pop` takes from the end, and the first item should come first. Now the depth is limited only by the memory, not by 1000 levels. Do this when the data comes from outside, and somebody could send you something very deep.

| Take recursion | Take a loop |
| --- | --- |
| Trees, nested data, all combinations | One simple walk through a list |
| The depth is small, such as log n | The depth can be n, and n is large |
| Two or more calls per step | One call at the end of the function |

In some languages, a function whose last action is the call to itself costs no stack ("tail call"). Python does **not** do this, on purpose, so that error messages stay complete.

(The next part uses a class of its own. The short explanation is in [lesson 1](/programming/dsa/01-what-is-an-algorithm/#python-that-you-will-meet). You can also leave it out for now, and come back after lesson 13.)

**The same as an iterator.** On LeetCode, there is this variant: do not unpack everything at once, but give out one number each time you are asked. (341, Flatten Nested List Iterator. Medium.) The pile becomes part of an object:

```python title="NestedWalk.py"
class NestedWalk:
    def __init__(self, items):
        self.todo = list(reversed(items))

    def has_next(self):
        while self.todo and isinstance(self.todo[-1], list):
            self.todo.extend(reversed(self.todo.pop()))      # unpack until a number is on top
        return bool(self.todo)

    def next(self):
        self.has_next()
        return self.todo.pop()

w = NestedWalk([1, [[], [2, 3]], []])
while w.has_next():
    print(w.next(), end=" ")
print()
```

```text
1 2 3
```

The unpacking must happen in `has_next`, and not only in `next`. The last entry is an empty list: the pile is not empty, and still nothing comes any more. Whoever only looks at `len(todo)` promises a number that does not exist.

## Worked example

**Problem: The tower.** Three poles. On the first stand n discs, the largest at the bottom. Bring them all to the third pole. You may move one disc at a time, and never put a larger one on a smaller one. Print the moves.

1. **Try it by hand** with 2 discs: small to the middle, large to the right, small to the right. 3 moves. With 3 discs, it is already tiring. With 10, impossible to keep in mind.
2. **Think of the largest disc.** At some time, it must move from pole 1 to pole 3. At this moment, all others must be on pole 2, because they may be neither above it nor on its target.
3. **So there are three steps:** bring n-1 discs to pole 2. Move the largest. Bring the n-1 discs on top of it.
4. **Leap of faith:** "bring n-1 discs" is the same problem, only smaller, and with other poles. Trust it. The larger disc below does not disturb, because everything may lie on it.
5. **Base case:** 0 discs, nothing to do.

```algo
title Three discs from A to C
grid 1 _ _ / 2 _ _ / 3 _ _
cols A B C
step The start. 3 is the largest disc and lies at the bottom of A. | mark blue 0:0-2:0
step First job: discs 1 and 2 to B. C is the spare pole here. (Three moves, but we trust that they work.) | set 0:0=_ 1:0=_ 1:1=1 2:1=2 | mark green 1:1,2:1
step Now the way is free. Move the largest disc from A to C. | set 2:0=_ 2:2=3 | mark orange 2:2
step Last job: discs 1 and 2 from B to C, on top of it. Now A is the spare pole. | set 1:1=_ 2:1=_ 0:2=1 1:2=2 | mark green 0:2,1:2,2:2 | note 3 + 1 + 3 = 7 moves
```

In the program, the pole names change their roles. For the first call, the target is the pole that was the spare one: `tower(n - 1, start, spare, target)`. For the second one, the start is this pole: `tower(n - 1, spare, target, start)`.

```python title="tower.py"
def tower(n, start, target, spare):
    if n == 0:
        return 0
    moves = tower(n - 1, start, spare, target)
    print(f"disc {n}: {start} -> {target}")
    return moves + 1 + tower(n - 1, spare, target, start)

print("moves:", tower(3, "A", "C", "B"))
```

```text
disc 1: A -> C
disc 2: A -> B
disc 1: C -> B
disc 3: A -> C
disc 1: B -> A
disc 2: B -> C
disc 1: A -> C
moves: 7
```

6. **The cost:** moves(n) = 2 · moves(n-1) + 1. This gives 1, 3, 7, 15: always 2ⁿ - 1. Here, the exponential cost is no mistake. It is the length of the answer, and nobody can do it in fewer moves.

Without recursion, most people cannot solve this at all. With it, there are three sentences. **This is what recursion is for: you describe the solution, and the computer keeps the details in mind.**

## For the second visit

### A row in which neighbours differ in one bit

> All rows of n zeros and ones, ordered so that from one to the next only **one** character changes. For n = 2: 00, 01, 11, 10. (On LeetCode: 89, Gray Code. Medium.)

Trust the smaller answer: somebody gives me such a list for n - 1. If I put a 0 in front of all, it is still a good list. If I put a 1 in front of all, that is a second good list, with all rows that are missing. But may they be joined? The last one of the first and the first one of the second would differ in more than the front. The trick: use the second list **backwards**. Then the same old row stands on both sides of the joint, and only the front character changes.

```python title="gray.py"
def gray(n):
    if n == 0:
        return [""]
    smaller = gray(n - 1)
    return ["0" + row for row in smaller] + ["1" + row for row in reversed(smaller)]

print(gray(2), gray(3))
```

```text
['00', '01', '11', '10'] ['000', '001', '011', '010', '110', '111', '101', '100']
```

### Make the parts alike first

> A board with 8 × 8 cells has one hole somewhere. Cover all other cells with pieces in the form of an L (three cells). Is this always possible?

Cut the board into four quarters. Only one of them has a hole, the other three do not. So the smaller questions are not of the same kind. **Make them alike:** put one L in the middle, so that it covers one corner of each of the three quarters without a hole. These corners now count as holes. So there are four boards with one hole each, and trust does the rest. Here it is on a small board, 4 × 4:

```algo
title The first L makes four equal questions
grid x _ _ _ / _ _ _ _ / _ _ _ _ / _ _ _ _
step The hole is in the quarter at the top left. | mark red 0:0; blue 0:0-1:1
step Put an L in the middle. It takes one corner of each of the other three quarters. | set 1:2=L 2:1=L 2:2=L | mark red 0:0; green 1:2,2:1,2:2
step Now each quarter has exactly one cell that must not be covered. For 2 x 2 cells, that is exactly one L. | mark red 0:0; green 1:2,2:1,2:2; orange 0:1,1:0,1:1 | note 5 pieces for 15 cells
```

It is always possible for boards with 2ᵏ cells on each side, with (4ᵏ - 1) / 3 pieces.

### Two halves, and something between them

The **closest pair** of many points is found by cutting them in two halves, as merge sort does (lesson 18): solve both halves, and then look only at the pairs that cross the border. Why there are only few of these is an idea of its own. You will find it, with the program, in the lesson [Points in the plane](/programming/dsa/39b-geometry/#the-two-closest-points).

### Where does one element end up?

> Words are built from smaller words. Word 1 is "a", word 2 is "b". Each further word is **the word before the last one, followed by the last one written backwards**. Which letter stands at place k of word 60? (Relatives on LeetCode: 779, 1545, 880.)

| Word | Built from | Result | Length |
| --- | --- | --- | --- |
| 1 | | a | 1 |
| 2 | | b | 1 |
| 3 | "a" + "b" backwards | ab | 2 |
| 4 | "b" + "ab" backwards | bba | 3 |
| 5 | "ab" + "bba" backwards | ababb | 5 |

Word 60 has more than a thousand billion letters. Nobody can build it. But we do not want the word. We want **one** letter, so we follow only this one. For this, the **lengths** are enough, and they are quickly calculated: each is the sum of the two before.

Trust the smaller answer again: "if somebody can tell me every letter of the smaller words, what do I ask?" I only have to find out in which part my place lies, and which place it has there:

```algo
title Which letter stands at place 4 of word 5?
grid a b a b b / b b a _ _ / b _ _ _ _
cols 0 1 2 3 4
names word_5 word_4 word_2
step Word 5 begins with word 3, which has length 2. Place 4 lies behind it, so in word 4. | mark gray 0:0-0:1; blue 0:2-0:4; orange 0:4
step There it would be place 4 - 2 = 2, counted from the left. But this part was written backwards. So count from its end: 3 - 1 - 2 = 0. | mark orange 0:4,1:0
step Word 4, place 0. It begins with word 2, which has length 1. Place 0 lies in it. | mark green 1:0; gray 1:1-1:2
step Word 2 is "b". Finished. | mark green 2:0,0:4 | note b
```

Written down exactly like this, the function calls itself:

```python title="letter_at_trust.py"
length = [0, 1, 1]
while len(length) <= 60:
    length.append(length[-2] + length[-1])

def letter_at(n, place):
    if n <= 2:
        return "ab"[n - 1]
    first = length[n - 2]
    if place < first:                                          # in the first part
        return letter_at(n - 2, place)
    return letter_at(n - 1, length[n - 1] - 1 - (place - first))   # counted from its end

print("".join(letter_at(5, k) for k in range(5)))
```

```text
ababb
```

There is only one call, and it is the very last thing that the function does. Nothing waits for its result. Then the call can be replaced with a loop: instead of calling with new values, change `n` and `place`, and go round again:

```python title="letter_at.py"
def letter_at(n, place):
    length = [0, 1, 1]
    while len(length) <= n:
        length.append(length[-2] + length[-1])
    while n > 2:
        first = length[n - 2]                       # so many letters come from the first part
        if place < first:
            n -= 2                                  # in the first part, the same place
        else:
            n -= 1
            place = length[n] - 1 - (place - first) # in the second one, counted from its end
    return "a" if n == 1 else "b"

print("".join(letter_at(5, k) for k in range(5)), letter_at(60, 10**12))
```

```text
ababb b
```

At most 60 steps. Each step asks three things: **In which part does my element lie? Which place does it have there** (minus those that come before the part)**? And was the part turned round** (then length - 1 - place)?

**The signal:** the row is far too large to build, but each step is a simple rule, and only one place is asked for.

## Demo lab

1. Write `digit_sum(n)` with recursion, and test it with `python3 judge.py digit_sum`. The sum of the digits of 4096 is 19. Which digit do you get with `n % 10`, and what is left with `n // 10`?
2. Draw the calls for `digit_sum(4096)` as a chain, with the answers on the way back.
3. Write `climb_ways` without a memo and test it with the judge. At which test does it fail?
4. Repair it in two ways: with a dictionary, and with a loop that keeps only the last two values.
5. Build a directory with a loop in it, and look at how `du` handles it:

   ```bash
   mkdir -p ~/dsa/box/inner
   ln -sfn .. ~/dsa/box/inner/back
   ls ~/dsa/box/inner/back/inner/back/inner
   ```

   ```text
   back
   ```

   You could go on forever. Which base case or which memory would a program need here?

<details>
<summary>Solutions</summary>

```python title="digit_sum.py"
def digit_sum(n):
    if n < 10:
        return n
    return n % 10 + digit_sum(n // 10)
```

The loop for the staircase needs only O(1) memory:

```python title="climb_loop.py"
def climb_ways(steps):
    before, now = 1, 1
    for _ in range(steps - 1):
        before, now = now, before + now
    return now

print(climb_ways(5))
```

```text
8
```

For the directory: do not follow symbolic links (`path.is_symlink()`), or remember the real address of each visited directory in a set. The second way is the one that you need for graphs in lesson 26.

</details>

## Exercises

**Recall**

1. Which two parts does each recursion have?
2. What does the computer keep on the call stack?
3. What is memoization, and when does it help?

**Apply**

4. Write `reverse(text)` with recursion. What is its cost, if you use slices?
5. **Easy: Flatten.** Write `flatten` without looking, in both forms: with recursion, and with your own stack. Test: `python3 judge.py flatten`.
6. Write `count_files(tree)`. A directory is a dictionary from names to directories, or to `None` for a file. `{"a.txt": None, "logs": {"b.log": None}}` has 2 files.

**Troubleshoot**

7. What is wrong?

   ```python norun
   def countdown(n):
       if n == 0:
           return
       countdown(n - 2)
   ```

8. This function should return whether x is in a sorted list. It gives `None` for some inputs. Which line is the reason?

   ```python norun
   def contains(items, x):
       if not items:
           return False
       middle = len(items) // 2
       if items[middle] == x:
           return True
       if x < items[middle]:
           contains(items[:middle], x)
       else:
           return contains(items[middle + 1:], x)
   ```

9. A recursion with `@cache` crashes with `RecursionError` for `ways(5000)`, although each value is calculated only once. Why? Give two repairs.

**Design**

10. An API sends you comments with replies, which have replies, and so on. Recursion or your own stack? Give a reason that has to do with security.
11. How would you stop the program for directory sizes from running in circles, even with hard cases such as a network drive that is mounted twice?
12. `ways(n)` for a staircase where you may take 1, 2 or 3 steps, but never step on the broken stairs in a given set. Write only the formula and the base cases.

<details>
<summary>Solutions</summary>

1. The base case with a known answer, and the step that makes the question smaller and uses the answer.
2. For each waiting call: where to go on, its parameters and its variables.
3. Results of earlier calls are written down and used again. It helps when the same question comes up several times. For `total` or `flatten`, it is useless, because each question is asked once.
4. ```python title="reverse.py"
   def reverse(text):
       if not text:
           return ""
       return reverse(text[1:]) + text[0]

   print(reverse("napkin"))
   ```

   ```text
   nikpan
   ```

   Each slice copies up to n characters, so it is O(n²). `text[::-1]` does it in O(n).

5. See [above](#data-that-contains-itself), and [the loop](#every-recursion-can-become-a-loop).
6. ```python title="count_files.py"
   def count_files(tree):
       if tree is None:
           return 1
       return sum(count_files(child) for child in tree.values())

   print(count_files({"a.txt": None, "logs": {"b.log": None}}))
   ```

   ```text
   2
   ```

   An empty directory gives a sum of nothing, 0. No special case is needed.

7. For odd numbers, it jumps over 0: 3, 1, -1, -3 and so on. Write `if n <= 0:`.
8. `contains(items[:middle], x)` without `return`. The inner call finds the answer, and nobody hands it on. This is the most frequent mistake in recursive functions.
9. Each value is calculated once, but the first call goes 5000 levels deep before the first one returns. Use a loop from small to large, or call it for growing numbers (`for i in range(n): ways(i)`), so that each call finds its answers in the cache. Raising the limit is the third way.
10. Your own stack, or a limit for the depth. Somebody could send 100,000 nested replies and crash your service with one request. Python's own `json` module also raises a `RecursionError` for input that is nested too deep.
11. Remember the pair of device number and inode number of each visited directory (`st_dev`, `st_ino` of `path.stat()`) in a set, and skip known ones. Different names of the same directory on one mounted file system have the same pair. A network drive that is mounted twice can show two device numbers. So also set a limit for the depth, or stay on one file system, as `du -x` does.
12. ways(n) = 0 if n is broken or negative. ways(0) = 1. Otherwise ways(n-1) + ways(n-2) + ways(n-3), with a memo.

</details>

## Break-fix scenario

Time limit: 15 minutes. A colleague wrote `power` in the quick form, they say. The judge disagrees:

```python title="broken.py"
def power(x, n):
    if n == 0:
        return 0
    if n % 2 == 0:
        return power(x, n // 2) * power(x, n // 2)
    return x * power(x, n - 1)
```

Test it with `python3 judge.py power broken/04.py`. Find three mistakes. For each of them, say whether it belongs to the base case, to the step, or to the cost.

<details>
<summary>Solution</summary>

1. **Base case:** x to the power of 0 is 1, not 0. With 0, every product becomes 0.
2. **Base case:** negative n never reaches 0. -2 becomes -1, then -2, then -1, without end. Turn it into `1 / power(x, -n)` at the start.
3. **Cost:** two calls for the same half. Write `half = power(x, n // 2)` and `return half * half`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What happens if a recursion has no base case?
- It returns `None`
+ It calls itself until the call stack is full
- Python finds the end itself
! In Python, you see a `RecursionError` after about 1000 levels.

? What does the leap of faith say?
- Recursion is always right
+ Assume that the function works for smaller inputs, and write only one step
- Do not test recursive functions
! Then only the base case and one step must be checked.

? `print("a")` stands before the inner call, `print("b")` after it. The function goes 3 levels deep, and prints nothing in the base case. What is the output?
- ababab
- bbbaaa
+ aaabbb
! First all the way down, then all the way back.

? How much memory does a recursion need that is n levels deep, without any lists?
- O(1)
+ O(n)
- O(log n)
! Each waiting call has its own frame on the stack.

? What is the cost of a function that calls itself twice with n - 1, without a memo?
- O(n)
- O(n²)
+ O(2ⁿ)
! The number of calls doubles on each level.

? What is it called when you write down results so that you do not calculate them again?
~ memoization
~ memoisation
~ memo
! In Python: `functools.cache`.

? `power(x, n)` halves n each time and calls itself once. What is the cost?
+ O(log n)
- O(n)
- O(n log n)
! 30 calls for a billion.

? A recursive search returns `None` in some cases, although the value is there. What is the most likely reason?
- The list is empty
+ `return` is missing before the inner call
- The base case is wrong
! The answer comes back one level, and is dropped there.

? Type the error that Python raises if a recursion becomes too deep.
= RecursionError
! Look at the base case first, then at the depth.

? What do you use to turn a recursion into a loop?
+ Your own stack, for example a list
- A second function
- A set
! It holds what is still to be done, as the call stack did.
```

## Common mistakes

- **Forgetting `return` before the inner call.**
- **A base case that can be jumped over.** Prefer `n <= 0` to `n == 0`.
- **Making the same call twice** instead of keeping the result in a variable.
- **One list for all calls.** If you hand on the same list and change it, all levels see the change. Lesson 32 uses this on purpose, and takes each change back.
- **Slicing in each step.** It is short, but copies O(n) each time. Hand on positions (`start`, `end`) when n is large.

## In production

- **Tools you know are recursive:** `du`, `find`, `rm -r`, `chmod -R`, `git` when it walks through directories, and Terraform when it resolves dependencies.
- **Attacks:** deeply nested JSON or XML can crash a parser. XML has a famous attack in which a few lines unfold to billions ("billion laughs"). Limit the depth and the size of what comes from outside.
- **DNS** speaks of recursion, too: a recursive resolver asks one server after the other until it has the answer, as in the [Networking lesson on DNS](/networking/21-dns/).

## The same idea in other languages

- **[Go](/programming/go/04-functions/):** the stack of a goroutine starts small and grows by itself, up to 1 GB on 64-bit systems. So a depth of a million is possible, but an endless recursion ends the whole program.
- **[Rust](/programming/rust/04-functions/):** the main thread has the stack that the system gives it, 8 MB on Linux as a rule. If it is full, the program is aborted. It cannot be caught.
- **[Python](/programming/python/08-functions/):** a limit of 1000 levels, which you can change, and an error that you can catch.

## Oral questions

1. *Explain recursion with an example from daily life.* Strong answer: the queue, or nested boxes; base case and step are named. ([The basics first](#the-basics-first))
2. *What happens in memory when a function calls itself?* Strong answer: one frame per call with its own variables, limited size, O(depth) memory. ([The call stack](#the-call-stack))
3. *Why is the simple Fibonacci function so slow, and how do you repair it?* Strong answer: the same subproblems come up again and again, tree of calls, memo or loop. ([One call becomes two](#one-call-becomes-two))
4. *When do you avoid recursion?* Strong answer: large depth, input from outside, simple walks; own stack as the way out. ([Every recursion can become a loop](#every-recursion-can-become-a-loop))
5. *How do you find the cost of a divide-and-conquer algorithm?* Strong answer: work per level times number of levels, with merge sort and `power` as examples. ([Halve and combine](#halve-and-combine))

## Cheat sheet

| Task | How |
| --- | --- |
| Frame | `if small: return answer`, then `return combine(f(smaller))` |
| Before the call, after the call | On the way down, on the way back |
| Same questions again | `@cache` from `functools`, or a dictionary |
| Halve | `half = f(n // 2)`, once |
| Nested data | Loop over the parts, call yourself for those with depth |
| Without recursion | `todo = [start]`, `while todo: x = todo.pop()` |
| Depth in Python | `sys.setrecursionlimit(20_000)`, only if you know the depth |
| Cost | Number of calls × work in each; memory: depth |

## Primary sources

- [Python: `sys.getrecursionlimit`](https://docs.python.org/3/library/sys.html#sys.getrecursionlimit)
- [Python: `functools.cache`](https://docs.python.org/3/library/functools.html#functools.cache)
- [Jeff Erickson, Algorithms, chapter 1: recursion](https://jeffe.cs.illinois.edu/teaching/algorithms/book/01-recursion.pdf)
- [NIST: master theorem](https://xlinux.nist.gov/dads/HTML/masterTheorem.html)

```next
You can hand a problem to a smaller copy of itself, trust the answer, and stop it from doing work twice.
Lena draws a tower with 64 discs on the next napkin and asks how long the guest needs, with one move per second. "585 billion years," says the guest, without looking up. "Now something practical. You keep your prices in a list. Do you know what it costs to put one at the front?"
/programming/dsa/05-arrays/ | Arrays
```
