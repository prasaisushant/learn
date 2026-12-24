---
title: Stacks
description: Last in, first out. Brackets, undo, paths, calculators and nested texts, and a stack that always knows its smallest value.
sidebar:
  label: Stacks
  order: 13
---

*Tested with Python 3.14.6. Time: about 115 minutes with the lab.*

```story
Mira types a recipe into the till: `({coffee [large} + milk])`. The till says "error" and nothing more.
Lena counts the brackets. Three open ones, three closed ones. "It should be right," she says.
The guest from table 7 takes three sugar cubes. For each bracket that opens, she puts one on the pile. For each one that closes, she takes the top one off and looks at it. At the fourth movement, she stops: "Here."
```

```guess
? You read `( [ { }` from left to right. Which bracket must close next?
- `)`, because it was opened first
+ `]`
- Any of them
! The one that was opened **last** and is still open. The `{` is closed already, so it is the `[`. "Last opened, first closed": this is exactly what a pile does.
```

## The basics first

### A pile with one open end

A **stack** is a pile. You may only touch the top:

- **push:** put something on top
- **pop:** take the top one off
- **top** (or peek): look at the top one

What came last goes out first: **last in, first out**, LIFO. In Python, a normal list is a stack:

```python title="stack.py"
stack = []
stack.append("plate 1")
stack.append("plate 2")
stack.append("plate 3")
print(stack[-1])
print(stack.pop())
print(stack.pop())
print(stack)
```

```text
plate 3
plate 3
plate 2
['plate 1']
```

All three are O(1), because at the end of a list nothing has to move (lesson 05). If the stack may be empty, ask before you look: `if stack and stack[-1] == ...`.

### Why is a pile useful?

Because it **remembers what is still open**. You begin something, and in the middle of it something new. When the new one is finished, you go back to the last thing that was interrupted. Calls of functions work like this (lesson 04), and so does nearly everything that is nested.

### Do the brackets fit?

> A text contains only `()[]{}`. Is each bracket closed by one of the same kind, in the right order? (On LeetCode: 20, Valid Parentheses. Easy.)

```algo
title Check ([)]
array ( [ ) ]
row open:
step ( opens. Put it on the pile. | at i=0 | mark blue 0 | row open: (
step [ opens. Put it on top. | at i=1 | mark blue 1 | row open: ( [
step ) closes. On top lies a [. That does not fit. Stop. | at i=2 | mark red 1,2 | note False
```

```python title="brackets_fit.py"
def brackets_fit(text):
    partner = {")": "(", "]": "[", "}": "{"}
    stack = []
    for c in text:
        if c not in partner:
            stack.append(c)
        elif not stack or stack.pop() != partner[c]:
            return False
    return not stack

print(brackets_fit("([]){}"), brackets_fit("([)]"), brackets_fit("("), brackets_fit(")"))
```

```text
True False False False
```

There are three ways to be wrong, and each has its place in the code:

1. **The wrong kind** closes: `stack.pop() != partner[c]`.
2. **Something closes that was never opened:** `not stack`. This check must come first, otherwise `pop` crashes.
3. **Something stays open:** at the end, the pile must be empty. `return not stack` is forgotten most often.

If there was only one kind of bracket, a counter would do. With several kinds, the pile is needed, because the **order** counts.

In real files, brackets inside a quoted text do not count: `{"smile": ":-)"}` is correct JSON. So keep a note "am I inside a text?", which every `"` switches. While it is on, skip everything else. (And skip the character behind a backslash, because `\"` does not end the text.)

:::tip[First visit?]
Learn push, pop, top, and the brackets. Then "unpack a text", slowly, because it contains the whole idea. The [calculator](#a-calculator) is a favourite in interviews. Take it on your second visit, together with the two general methods at the end of the page. One of these two is enough: choose the one that you find easier.
:::

## Why this matters

A tool that processed templates called itself for each nested block. A customer had a file with 1,400 nested blocks. It had been created by another program with a mistake. The tool crashed with a `RecursionError`, in the middle of a rollout, with half of the servers configured.

The repair was to keep the open blocks in a stack of its own, in a list, with a clear limit and a clear message: "more than 200 levels at line 5120". A stack is the tool with which you take recursion into your own hands. And whenever you see something nested, such as JSON, HTML, YAML, brackets, or directories, a stack is somewhere inside.

## Objectives

After this page you can:

- say what a stack is good for, and recognise it from the text of a problem
- check brackets, with all three kinds of mistakes
- build a stack that knows its smallest value in O(1)
- shorten paths, and unpack nested texts
- calculate a term with "multiplication first"
- replace recursion by a stack of your own

## Prerequisites

- [Recursion](/programming/dsa/04-recursion/): the call stack
- [Arrays](/programming/dsa/05-arrays/): why the end of a list is cheap

## Mental model

```mermaid
flowchart LR
  N["new thing"] -->|push| T["top"]
  T -->|pop| O["out: the newest"]
  T --- M["..."] --- B["bottom: the oldest, waits longest"]
```

**How you recognise it:** nesting, matching pairs, "undo", "the last one before", or when the newest open thing must be handled first. If you catch yourself thinking "now I must go back to where I was", it is a stack.

## In depth

### Undo

> A text contains letters and `#`, which deletes the letter before it. What remains? `"ab#c"` gives `"ac"`. (On LeetCode: 844, Backspace String Compare. Easy.)

```python title="typed.py"
def typed(keys):
    stack = []
    for key in keys:
        if key != "#":
            stack.append(key)
        elif stack:
            stack.pop()
    return "".join(stack)

print(typed("ab#c"), typed("a##b"))
```

```text
ac b
```

The stack holds "what is valid now", and the newest is on top. The same form solves LeetCode 1047 (remove equal neighbours until none are left), and 735 (Asteroid Collision): a new thing comes, meets the top, and one of them, or both, disappear.

**Can this order come from a stack?** 1, 2, 3, 4, 5 are put on in this order, and in between, somebody may take from the top at any time. Is it possible that they come off as 4, 5, 3, 2, 1? And as 4, 3, 5, 1, 2? (On LeetCode: 946, Validate Stack Sequences. Medium.) Just play it: put the next one on, and take off **as long as the top is the one that is wanted next**. Taking it at once never does harm: later, only new things would lie above it.

```python title="possible_order.py"
def possible_order(on, off):
    stack, i = [], 0
    for x in on:
        stack.append(x)
        while stack and stack[-1] == off[i]:
            stack.pop()
            i += 1
    return not stack                     # what is left lies in the wrong order

print(possible_order([1, 2, 3, 4, 5], [4, 5, 3, 2, 1]), possible_order([1, 2, 3, 4, 5], [4, 3, 5, 1, 2]))
```

```text
True False
```

**Two stacks around a cursor.** In a text field, one stack holds everything to the left of the cursor, the other one everything to its right. Moving the cursor is one `pop` here and one `push` there. Typing and deleting are O(1). (LeetCode 2296, Design a Text Editor.)

### The longest valid block of brackets

> A text of `(` and `)`. How long is the longest piece without gaps in which all brackets fit? `")()())"`: 4. (On LeetCode: 32, Longest Valid Parentheses. Hard.)

The pile of open brackets knows whether everything fits. For a **length**, you need places. So put the positions on the pile. And one more idea: at the bottom lies a **barrier**, the last place that can never belong to a block:

```algo
title ")()())"
array ) ( ) ( ) )
step At the beginning, the barrier is the place before the text: -1. | row pile: -1
step 0 is a ")". Take the top away: the barrier itself. So this bracket has no partner, and becomes the new barrier. | mark red 0 | row pile: 0
step 1 opens: onto the pile. | mark blue 1 | row pile: 0 1
step 2 closes: take away the 1. Now 0 is on top. The block reaches from behind 0 to 2: length 2 - 0 = 2. | mark green 1,2; red 0 | row pile: 0
step 3 opens, 4 closes. On top is 0 again: 4 - 0 = 4. Both blocks have grown together by themselves. | mark green 1-4; red 0 | row pile: 0 | note the longest: 4
step 5 closes without a partner: a new barrier. | mark red 5 | row pile: 5
```

```python title="longest_block.py"
def longest_block(text):
    pile, best = [-1], 0
    for i, c in enumerate(text):
        if c == "(":
            pile.append(i)
        else:
            pile.pop()
            if pile:
                best = max(best, i - pile[-1])
            else:
                pile.append(i)                 # a new barrier
    return best

print(longest_block(")()())"), longest_block("(()"), longest_block(""))
```

```text
4 2 0
```

**What is on top after taking away?** The last place that is **not** covered. So the distance to it is the length of the block that ends here. You will meet the same sentence again in the next lesson.

### Brackets with a joker

> The text contains `(`, `)` and `*`. A star may be `(`, `)` or nothing at all. Can the text be correct? `"(*))"`: yes. (On LeetCode: 678, Valid Parenthesis String. Medium.)

With one kind of bracket, a counter is enough: how many are open? But with a star, the counter could be one more, one less, or the same. After three stars, there are already many possibilities. Do not try them all. Look at which **numbers** are possible. They always lie side by side: from `lo` to `hi`. So carry only these two borders along.

| Character | lo | hi | Why |
| --- | --- | --- | --- |
| `(` | +1 | +1 | one more is open in every case |
| `)` | -1 | -1 | one fewer |
| `*` | -1 | +1 | at worst it closes, at best it opens |

- If `hi` falls below 0, there are too many closing ones, even if every star opens: impossible.
- If `lo` falls below 0, set it to 0. Fewer than 0 open brackets is not allowed, so these possibilities drop out.
- At the end, 0 must be among the possible numbers: `lo == 0`.

```algo
title "(*))"
array ( * ) )
row possible: 0
step ( opens: exactly 1 is open. | mark blue 0 | row possible: 1
step * may close, do nothing, or open: 0, 1 or 2. | mark orange 1 | row possible: 0 1 2
step ) closes one: -1, 0 or 1. Less than 0 is not allowed. | mark blue 2 | row possible: 0 1
step ) again: -1 or 0. What is left is 0. | mark green 3 | row possible: 0 | note 0 is possible: correct
```

```python title="joker_fits.py"
def joker_fits(text):
    lo = hi = 0
    for c in text:
        lo += 1 if c == "(" else -1
        hi += -1 if c == ")" else 1
        if hi < 0:
            return False
        lo = max(lo, 0)
    return lo == 0

print(joker_fits("(*))"), joker_fits("(*)("), joker_fits(")*"))
```

```text
True False False
```

**The idea to keep:** if a choice stays open, carry the **range of everything that is possible** along, in place of trying every choice.

### Shorten a path

> `/home//mira/./x/../logs/` becomes `/home/mira/logs`. (On LeetCode: 71, Simplify Path. Medium.)

Cut at `/`. Then each piece is a command: nothing or `.` means "stay", `..` means "one up", so pop, everything else is a name, so push:

```python title="clean_path.py"
def clean_path(path):
    stack = []
    for part in path.split("/"):
        if part == "..":
            if stack:
                stack.pop()
        elif part and part != ".":
            stack.append(part)
    return "/" + "/".join(stack)

print(clean_path("/home//mira/./x/../logs/"), clean_path("/../"))
```

```text
/home/mira/logs /
```

This has to do with security. If a web server ties the name from a request to its directory, `../../etc/passwd` leads out of it. This attack is called **path traversal**. Clean the path first, and then check whether it still lies in the allowed directory. (With symbolic links, only `realpath` tells the truth.)

### A stack that knows its smallest value

> `push`, `pop`, `top` and `smallest`, all in O(1). (On LeetCode: 155, Min Stack. Medium.)

A single variable for the minimum is not enough. When the smallest one is taken off, which is the next? You would have to search. The idea: **write beside each plate what the smallest one is up to here.** What lies below a plate cannot change as long as the plate lies on it:

```algo
title Each entry knows the minimum of everything below it and itself
grid _ _ _ / _ _ _
names value smallest
step push 3. The smallest up to here is 3. | set 0:0=3 1:0=3 | mark blue 0:0; green 1:0
step push 1. The smallest up to here is 1. | set 0:1=1 1:1=1 | mark blue 0:1; green 1:1
step push 5. The smallest up to here is still 1. | set 0:2=5 1:2=1 | mark blue 0:2; green 1:2
step pop. The 5 goes, with its note. The top says: 1. | set 0:2=_ 1:2=_ | mark green 1:1
step pop. The 1 goes, with its note. Now the top says: 3. No search was needed. | set 0:1=_ 1:1=_ | mark green 1:0
```

```python title="MinStack.py"
class MinStack:
    def __init__(self):
        self.stack = []

    def push(self, x):
        low = min(x, self.stack[-1][1]) if self.stack else x
        self.stack.append((x, low))

    def pop(self):
        self.stack.pop()

    def top(self):
        return self.stack[-1][0]

    def smallest(self):
        return self.stack[-1][1]
```

The pattern is general: **store with each entry what you need to know when it is on top again.** It works for the maximum, the sum, or the greatest common divisor.

**Can it be done with one number in place of the second pile?** Yes, with a trick that interviewers like. Keep the smallest value `m` in a variable. If a new smallest value x comes, the old m would be lost. So push a **code** in place of x, from which the old m can be calculated later: `2x - m`.

```algo
title push 5, push 3, push 8, pop, pop
array 5 _ _
row m: 5
step push 5: the first one. m = 5. | mark blue 0 | row m: 5
step push 3: smaller than m. Push the code 2 * 3 - 5 = 1, and set m = 3. | set 1=1 | mark blue 0; orange 1 | row m: 3
step push 8: not a new smallest one, so push it as it is. | set 2=8 | mark blue 0,2; orange 1 | row m: 3
step pop: 8 is not smaller than m = 3. So it is a real value. | set 2=_ | mark blue 0; orange 1 | row m: 3
step pop: 1 is smaller than m = 3. So it is a code! The real value is m, 3. And the old m was 2 * 3 - 1 = 5. | set 1=_ | mark green 0 | row m: 5 | note no second pile
```

How can one be sure that a code is always smaller than m? x is smaller than the old m, so `x - m` is negative, and `2x - m = x + (x - m)` is smaller than x, the new m. Real values are never smaller than m. So `top` must look, too: if a code lies on top (it is smaller than m), the real value is m, and `top` returns m. In languages with 32 bits, `2x - m` can overflow. That is why the second pile is the better answer in real life.

### Unpack a text

> `3[ab]c` means `abababc`, and `2[a3[b]]` means `abbbabbb`. (On LeetCode: 394, Decode String. Medium.)

When you meet `[`, you must interrupt what you are doing. What must you remember to go on later? Two things: the text that you had until now, and the number. Both go on the pile. At `]`, you come back:

```algo
title 2[a3[b]]
array 2 [ a 3 [ b ] ]
row current:
row waiting:
step 2[ : put away the text until now (empty) and the number 2. Begin anew. | at i=1 | mark blue 0,1 | row waiting: ""_x2
step a : a letter. Add it. | at i=2 | mark blue 2 | row current: a
step 3[ : put away "a" and the number 3. Begin anew. | at i=4 | mark blue 3,4 | row current: | row waiting: ""_x2 "a"_x3
step b : add it. | at i=5 | mark blue 5 | row current: b
step ] : take the top. "a" + 3 times "b" = "abbb". | at i=6 | mark green 6 | row current: abbb | row waiting: ""_x2
step ] : take the top. "" + 2 times "abbb". | at i=7 | mark green 7 | row current: abbbabbb | row waiting: | note abbbabbb
```

```python title="unpack.py"
def unpack(text):
    stack = []
    current = []
    number = 0
    for c in text:
        if c.isdigit():
            number = number * 10 + int(c)
        elif c == "[":
            stack.append((current, number))
            current, number = [], 0
        elif c == "]":
            before, times = stack.pop()
            current = before + current * times
        else:
            current.append(c)
    return "".join(current)

print(unpack("3[ab]c"), unpack("2[a3[b]]"))
```

```text
abababc abbbabbb
```

In the program, `current` is not a text but a **list of letters** that is joined at the end (lesson 7). For lists, `["b"] * 3` gives `["b", "b", "b"]`, and `+` ties two lists together. The empty text in the picture is the empty list `[]` in the program.

You see what a function call does: it puts away its variables, begins with empty ones, and picks them up again when the inner one returns. You could write it with recursion just as well. Do it as an exercise.

If the unpacked text would be gigantic, and only its **length** is asked for (or the number of a certain letter), put pairs `(count so far, times)` on the pile in place of texts. The program stays the same.

### A calculator

> `3 + 2 * 4` gives 11. Whole numbers, `+ - * /`, no brackets. (On LeetCode: 227, Basic Calculator II. Medium.)

The problem: when you see `3 + 2`, you may not add yet, because a `*` could follow. So put aside what may have to **wait**. Plus and minus wait. Times and divided by are done at once, with the top of the pile:

```algo
title sign is the operator BEFORE the number
array 3 + 2 * 4 +
row sign: +
row number:
row pile:
step Read the 3. The sign before it: we begin with a plus. | mark blue 0 | row number: 3
step A + comes, so the 3 is complete. The OLD sign was +: put 3 on the pile. Remember the new sign. | mark orange 1 | row pile: 3 | row number: | row sign: +
step Read the 2, then a * comes. The old sign was +: the 2 goes on the pile, and waits. | mark blue 2; orange 3 | row pile: 3 2 | row sign: *
step Read the 4. | mark blue 4 | row number: 4
step The extra + at the end comes. The old sign was *: take the 2 from the pile, 2 * 4 = 8, put it back. | mark orange 5 | row pile: 3 8 | row number: | row sign: +
step Add up the pile. | mark green 0-4 | note 3 + 8 = 11
```

```python title="calculate.py"
def calculate(text):
    stack = []
    number, sign = 0, "+"
    for c in text + "+":                 # the extra + finishes the last number
        if c.isdigit():
            number = number * 10 + int(c)
        elif c in "+-*/":
            if sign == "+":
                stack.append(number)
            elif sign == "-":
                stack.append(-number)
            elif sign == "*":
                stack.append(stack.pop() * number)
            else:
                top = stack.pop()
                whole = abs(top) // number
                stack.append(whole if top >= 0 else -whole)
            number, sign = 0, c
    return sum(stack)

print(calculate("3 + 2 * 4"), calculate("14 - 3 / 2"))
```

```text
11 13
```

Follow `3 + 2 * 4`. The variable `sign` always holds the operator **before** the current number. When `+` comes, 3 is put on the pile. When `*` comes, the 2 is put on it (sign was `+`). At the end, `*` is due: take the 2, times 4, put 8 back. The pile holds 3 and 8, together 11.

In Python, `-7 // 2` is -4, because it rounds down. The problem wants "cut off towards zero", -3. So divide with the positive number, and put the sign back.

With brackets (LeetCode 224 and 772), at `(` you put the whole state away, as in `unpack`, and at `)` you pick it up. In real programming languages, this is done by a **parser**, and there is a stack in it, too.

(With brackets and more operators, there are two general methods. Both wait [at the end of the page](#brackets-and-more-operators-two-piles).)

### Turned notation

`3 2 4 * +` means the same as `3 + 2 * 4`. The operator stands **behind** its numbers. In this notation, no brackets are ever needed, and calculating is simple: put numbers on the pile, and for each operator take the two top ones (LeetCode 150, Evaluate Reverse Polish Notation):

```python title="turned.py"
def evaluate(parts):
    stack = []
    for part in parts:
        if part in ("+", "-", "*"):
            b = stack.pop()              # the second number is on top!
            a = stack.pop()
            if part == "+":
                stack.append(a + b)
            elif part == "-":
                stack.append(a - b)
            else:
                stack.append(a * b)
        else:
            stack.append(int(part))
    return stack.pop()

print(evaluate(["3", "2", "4", "*", "+"]), evaluate(["5", "8", "-"]))
```

```text
11 -3
```

The order of the two `pop` matters for `-` and `/`: the top one is the **second** number. The bytecode of Python works like this. `import dis; dis.dis("3 + x * 4")` shows it.

## Worked example

**Problem: Who worked how long?** One processor runs functions. The log has lines such as `("a", "start", 0)`, `("b", "start", 2)`, `("b", "end", 5)`, `("a", "end", 7)`. While b runs, a waits. How long did each run **itself**? (On LeetCode in similar form: 636, Exclusive Time of Functions. Medium.)

1. **By hand:** a runs from 0 to 2, then b from 2 to 5, then a again from 5 to 7. So a: 4, b: 3.
2. **Signals:** one thing interrupts the other, and later the old one goes on. A stack.
3. **What do I need?** Who is on top (running now), and since when.
4. **At each line** the time since the last line belongs to the one that was on top. Then the line changes the stack.

```python title="run_times.py"
def run_times(log):
    spent, stack, last = {}, [], 0
    for name, what, time in log:
        if stack:
            spent[stack[-1]] = spent.get(stack[-1], 0) + time - last
        last = time
        if what == "start":
            stack.append(name)
        else:
            stack.pop()
    return spent

log = [("a", "start", 0), ("b", "start", 2), ("b", "end", 5), ("a", "end", 7)]
print(run_times(log))
```

```text
{'a': 4, 'b': 3}
```

5. **Edges:** a function that calls itself: `a, a, a, a`. It works, because the name is counted, and the stack holds it twice. An empty log: an empty dictionary.
6. **In real life:** a profiler does exactly this, and calls it "own time". The time including all inner calls is the "total time".

## For the second visit

- **The value of brackets.** `()` is worth 1, neighbours are added, and a bracket around something doubles it. What is `(()(()))` worth? 6. (LeetCode 856.) With a stack: begin with one 0 on it, for the result. At `(` put another 0 on it. At `)` take the value v off, and add `max(2 * v, 1)` to the new top. Here is the pile after each character:

  | | ( | ( | ) | ( | ( | ) | ) | ) |
  | --- | --- | --- | --- | --- | --- | --- | --- | --- |
  | Pile | 0 0 | 0 0 0 | 0 1 | 0 1 0 | 0 1 0 0 | 0 1 1 | 0 3 | 6 |

  Without a stack: only the pairs `()` that are closed at once count, each with 2 to the power of the number of brackets around it. Here, `()` with one around it gives 2, the other one with two around it gives 4.

- **Two stacks in one array.** One grows from the left end to the right, the other one from the right end to the left. The array is only full when they meet. So each can use the space that the other one does not need.

### A stack that remembers all its old versions

In [lesson 12](/programming/dsa/12-linked-lists/#two-lists-with-a-common-tail), two chained lists had a common tail. This is not only a puzzle. Common tails can be built on purpose:

> `put(version, x)` and `take(version)` each return the number of a **new** version. All old versions can still be used.

Copying the whole stack for each version would be expensive. With links, it costs O(1). Putting something on creates **one** node that points to the old top. The old version does not notice anything. Taking away changes nothing at all: the new version simply points one node lower.

```algo
title Versions share their lower nodes
node n 10,2 "empty"
node a 35,2 "a"
node b 62,2 "b"
node c 62,1 "c"
step Version 1: put a on the empty stack. | link a>n | mark blue a | row top_of_version: 1:a
step Version 2: put b on version 1. | link b>a | mark blue a,b | row top_of_version: 1:a 2:b
step Version 3: take from version 2. No node is created. It points to a. | mark green a | row top_of_version: 1:a 2:b 3:a
step Version 4: put c on version 3. Now b and c both point to a, and version 2 still exists as before. | link c>a | mark orange c; blue a,b | row top_of_version: 1:a 2:b 3:a 4:c | note four versions, three nodes
```

```python title="VersionStack.py"
class VersionStack:
    def __init__(self):
        self.tops = [None]                         # version 0: empty. A node is (value, below)

    def put(self, version, x):
        self.tops.append((x, self.tops[version]))
        return len(self.tops) - 1

    def take(self, version):
        self.tops.append(self.tops[version][1])
        return len(self.tops) - 1

    def look(self, version):
        return self.tops[version][0]

s = VersionStack()
one = s.put(0, "a")
two = s.put(one, "b")
three = s.take(two)
four = s.put(three, "c")
print(s.look(two), s.look(three), s.look(four))
```

```text
b a c
```

The picture is a **tree**: every node knows only the one below it. So "the k-th element from the top" is the question "who is my k-th ancestor?", and lesson 21 answers it in O(log n) with [jumps](/programming/dsa/21-tree-problems/). Structures that keep all old versions like this are called *persistent*. Git stores its commits in the same way.

### Brackets and more operators: two piles

With more operators and brackets, one uses two piles: one for numbers, and one for operators that **still wait**. An operator must wait, because a stronger one may follow: at `2 + 3`, nobody knows yet whether a `*` comes next. The rules:

- **A number** goes onto the pile of numbers.
- **A new operator** first carries out all waiting ones on top that bind **at least as strongly**. Then it waits itself.
- **An opening bracket** is a wall on the pile of operators.
- **A closing bracket** carries out everything down to the wall, and takes the wall away.
- **At the end,** carry out whatever still waits.

```algo
title 2 * (3 + 4) - 1
array 2 * ( 3 + 4 ) - 1
row numbers:
row waiting:
step 2 is a number. * must wait. ( is a wall. 3 is a number. + waits, too: the wall protects the *. | mark blue 0-4 | row numbers: 2 3 | row waiting: * ( +
step 4 is a number. | mark gray 0-4; blue 5 | row numbers: 2 3 4 | row waiting: * ( +
step ) carries out everything down to the wall: 3 + 4 = 7. | mark gray 0-5; green 6 | row numbers: 2 7 | row waiting: *
step - comes. The waiting * binds at least as strongly, so it is carried out: 2 * 7 = 14. Then - waits. | mark gray 0-6; orange 7 | row numbers: 14 | row waiting: -
step 1 is a number. The end: 14 - 1 = 13. | mark gray 0-7; green 8 | row numbers: 13 | row waiting: _ | note 13
```

```python title="two_piles.py"
def two_piles(text):
    strength = {"+": 1, "-": 1, "*": 2}
    numbers, waiting = [], []

    def carry_out():
        b, a, op = numbers.pop(), numbers.pop(), waiting.pop()       # b was pushed last
        if op == "+":
            numbers.append(a + b)
        elif op == "-":
            numbers.append(a - b)
        else:
            numbers.append(a * b)

    for x in text.split():                       # here everything is separated by spaces
        if x.isdigit():
            numbers.append(int(x))
        elif x == "(":
            waiting.append(x)
        elif x == ")":
            while waiting[-1] != "(":
                carry_out()
            waiting.pop()
        else:
            while waiting and waiting[-1] != "(" and strength[waiting[-1]] >= strength[x]:
                carry_out()
            waiting.append(x)
    while waiting:
        carry_out()
    return numbers[0]

print(two_piles("2 * ( 3 + 4 ) - 1"), two_piles("8 - 3 - 2"))
```

```text
13 3
```

Why "at least as strongly" and not only "more strongly"? Because of 8 - 3 - 2: minus works from the left, (8 - 3) - 2 = 3. A power works from the right, 2 ^ 3 ^ 2 is 2 ^ (3 ^ 2). For it, an equally strong old one must go on waiting. (This method is called the shunting yard.)

### The same with functions that call each other

Many people find this other method easier to read. Say what a calculation consists of, in three sentences:

- An **expression** is a sum of terms: `term + term - term`.
- A **term** is a product of factors: `factor * factor`.
- A **factor** is a number, or an expression in brackets.

Who asks whom, for `2 + 3 * 4`:

```mermaid
flowchart TB
  A["expression: 2 + 12 = 14"] --> B["term: 2"]
  A --> C["term: 3 * 4 = 12"]
  B --> D["factor: 2"]
  C --> E["factor: 3"]
  C --> F["factor: 4"]
```

Each sentence becomes a function. That is all:

```python title="with_functions.py"
def with_functions(text):
    parts, place = text.split() + ["end"], 0

    def take():                              # the next part, and go one further
        nonlocal place
        place += 1
        return parts[place - 1]

    def expression():
        value = term()
        while parts[place] in ("+", "-"):
            if take() == "+":                # take the sign first, then ask for the next term
                value += term()
            else:
                value -= term()
        return value

    def term():
        value = factor()
        while parts[place] == "*":
            take()
            value *= factor()
        return value

    def factor():
        part = take()
        if part != "(":
            return int(part)
        value = expression()                 # everything inside, with all its rules
        take()                               # the closing bracket
        return value

    return expression()

print(with_functions("2 * ( 3 + 4 ) - 1"), with_functions("8 - 3 - 2"), with_functions("2 + 3 * 4"))
```

```text
13 3 14
```

The part `"end"` is there so that `parts[place]` always exists, also behind the last number.

Why does `*` bind more strongly here, although no strength is written anywhere? At `2 + 3 * 4`, `expression` asks for a term. `term` takes the 3, sees the `*`, and does not come back before it has finished the whole product. Only then can the `+` add anything. And a bracket simply begins again at the top. The pile is still there: it is the call stack, and it is as deep as the brackets are nested. This is called *recursive descent*, and many real compilers are built like this.

## Demo lab

1. Solve `brackets_fit`, `MinStack` and `unpack` with the judge.
2. Take the brackets and make the function useful: for wrong input, return the **position** of the first mistake, and a message. (What must lie on the pile now, besides the bracket?)
3. Write `unpack` with recursion. Then test both with 2,000 nested brackets.

<details>
<summary>Solutions</summary>

2. Put pairs of bracket and position on the pile:

   ```python title="find_mistake.py"
   def find_mistake(text):
       partner = {")": "(", "]": "[", "}": "{"}
       stack = []
       for i, c in enumerate(text):
           if c in partner.values():
               stack.append((c, i))
           elif c in partner:
               if not stack:
                   return f"position {i}: {c} closes, but nothing is open"
               opened, where = stack.pop()
               if opened != partner[c]:
                   return f"position {i}: {c} closes, but {opened} from position {where} is open"
       return f"position {stack[-1][1]}: {stack[-1][0]} is never closed" if stack else "fine"

   print(find_mistake("({coffee [large} + milk])"))
   print(find_mistake("(a"))
   ```

   ```text
   position 15: } closes, but [ from position 9 is open
   position 0: ( is never closed
   ```

   Now Mira's till can say more than "error".

3. ```python title="unpack_recursive.py"
   def unpack(text):
       def read(i):
           result, number = "", 0
           while i < len(text) and text[i] != "]":
               if text[i].isdigit():
                   number = number * 10 + int(text[i])
               elif text[i] == "[":
                   inner, i = read(i + 1)
                   result += inner * number
                   number = 0
               else:
                   result += text[i]
               i += 1
           return result, i
       return read(0)[0]

   print(unpack("2[a3[b]]"))
   ```

   ```text
   abbbabbb
   ```

   With 2,000 levels, this one ends with a `RecursionError`. Your own stack does not care.

</details>

## Exercises

**Recall**

1. What does LIFO mean? Name three things in a computer that work like this.
2. Which three kinds of mistakes can brackets have?
3. Why is one variable not enough for the minimum of a stack?

**Apply**

4. **Medium: Calculator.** `python3 judge.py calculate`.
5. **Medium: Clean path.** `python3 judge.py clean_path`.
6. What is the smallest number of brackets that must be added so that a text of `(` and `)` fits? `"())("` needs 2. Is a stack necessary? (On LeetCode: 921. Medium.)

**Troubleshoot**

7. `if stack[-1] == "(" and stack:` crashes with an `IndexError`. Repair it, and explain why the order matters.
8. A calculator returns -3 for `8 5 -`. What was exchanged?
9. In `unpack`, somebody writes `number = int(c)`. Which input shows the mistake?

**Design**

10. An editor has "undo" and "redo". How many stacks do you need? What happens to them when the user types something new after an undo?
11. A web server must serve only files below `/srv/www`. A request asks for `/../../etc/passwd`. Which steps do you take before you open the file?
12. The browser has a "back" button, and it is a stack. Is it, really? What about "forward"?

<details>
<summary>Solutions</summary>

1. Last in, first out. The call stack, undo, the open tags of an HTML page, the back button.
2. The wrong kind closes, something closes without being open, something stays open.
3. After the smallest one is gone, nobody knows the next smallest. With a note at each entry, the top always knows it.
4. See [A calculator](#a-calculator).
5. See [Shorten a path](#shorten-a-path).
6. There is only one kind, so a counter is enough. Count the open ones. If something closes and nothing is open, one `(` must be added. At the end, each open one needs a `)`:

   ```python title="to_add.py"
   def to_add(text):
       is_open = added = 0
       for c in text:
           if c == "(":
               is_open += 1
           elif is_open:
               is_open -= 1
           else:
               added += 1
       return added + is_open

   print(to_add("())("))
   ```

   ```text
   2
   ```

7. `if stack and stack[-1] == "(":`. Python reads from left to right and stops at the first part that is false. So `stack[-1]` is read only if there is something.
8. The order of the two `pop`. The top one is the second number: `b = pop()`, `a = pop()`, `a - b`.
9. `12[x]`: only the last digit counts, 2.
10. Two. Typing puts the change on "undo". Undo moves it to "redo", and redo moves it back. After typing something new, "redo" must be **emptied**, because its changes no longer fit.
11. Decode the URL first (`%2e%2e` is `..`, too), join it to `/srv/www`, let `realpath` resolve `..` and symbolic links, then check that the result still begins with `/srv/www/`. Otherwise answer 404. And let the server run with a user who may not read other files.
12. Back and forward together are two stacks, as with undo and redo. When you click a new link, "forward" is emptied.

</details>

## Break-fix scenario

Time limit: 10 minutes. The bracket check of a colleague is in use. A customer sends the text `"())"`, and the program crashes. For `"(("`, it says "fine".

```python title="broken.py"
def brackets_fit(text):
    pairs = ["()", "[]", "{}"]
    stack = []
    for c in text:
        if c in "([{":
            stack.append(c)
        else:
            last = stack.pop()
            if last + c not in pairs:
                return False
    return True
```

Test it with `python3 judge.py brackets_fit broken/13.py`. Repair both mistakes with as little change as possible. Which test would you write for each of them?

<details>
<summary>Solution</summary>

1. `stack.pop()` on an empty pile: `if not stack: return False` before it. Test: `")"`.
2. Brackets that stay open: `return not stack` at the end. Test: `"("`.

The two shortest texts of all would have found both. **Test a stack with one opening and one closing thing.**

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? You push 1, 2, 3, then pop once, then push 4. What is on top? Type the number.
= 4
! Below it lie 2 and 1.

? What is the cost of push and pop at the end of a Python list?
+ O(1)
- O(log n)
- O(n)
! Amortised O(1), nothing moves.

? Which text has brackets that fit?
- `(]`
- `([)]`
+ `{[]()}`
! The last opened one is always closed first.

? You read `)` and the stack is empty. What does it mean?
- Everything is fine
+ Something closes that was never opened
- Something was never closed
! Check for the empty stack before `pop`.

? What must be true at the end of the text, if all brackets fit?
+ The stack is empty
- The stack has one entry
- The stack holds all brackets
! Otherwise something is still open.

? Type what is left of `"abc##d"`, if `#` deletes the letter before it.
= ad
! c and b are deleted.

? In a min stack, the values 5, 2, 7 are pushed, then pop twice. What is the minimum? Type the number.
= 5
! 7 and 2 are gone.

? In turned notation, what is `7 2 -`? Type the number.
= 5
! The second number was on top: 7 - 2.

? In the calculator, which operators have to wait on the pile?
+ `+` and `-`
- `*` and `/`
- All of them
! A `*` could still follow, and it comes first.

? What can you replace by a stack of your own?
- Sorting
+ Recursion
- Hashing
! The call stack is a stack, too. With your own one, you control the depth.
```

## Common mistakes

- **`stack[-1]` or `pop()` on an empty stack.**
- **Not asking at the end whether something is left.**
- **Taking the two numbers in the wrong order.**
- **Using `pop(0)`.** This takes from the front, is O(n), and is not a stack.
- **A stack where a counter is enough:** only one kind of bracket.

## In production

- **Parsers** for JSON, YAML, HTML and every programming language keep the open things in a stack. "Unexpected end of file" means: the stack was not empty.
- **Stack traces** show the call stack at the moment of the error. Read them from the last call.
- **Flame graphs** are pictures of many call stacks. The width shows how often a function was in it.
- **Transactions and `defer`:** in Go, the actions of `defer` run in the opposite order, the last one first. What was opened last is closed first.

## The same idea in other languages

- **[Go](/programming/go/05-slices/):** a slice: `s = append(s, x)`, `x := s[len(s)-1]`, `s = s[:len(s)-1]`.
- **[Rust](/programming/rust/16-collections/):** `Vec` with `push` and `pop`. `pop` returns an `Option`, so you cannot forget the empty stack.
- **Java:** use `ArrayDeque`, not the old class `Stack`.
- **[Python](/programming/python/14-data-model/):** a `with` block inside another one is a stack, too: the inner one is closed first.

## Oral questions

1. *What is a stack, and where does your computer use one right now?* Strong answer: LIFO, push, pop, top in O(1); call stack. ([A pile with one open end](#a-pile-with-one-open-end))
2. *How do you check nested brackets, and why is counting not enough?* Strong answer: order of different kinds, `([)]` as the example, three kinds of mistakes. ([Do the brackets fit](#do-the-brackets-fit))
3. *Design a stack with the minimum in O(1).* Strong answer: minimum with each entry; why it stays right; memory. ([A stack that knows its smallest value](#a-stack-that-knows-its-smallest-value))
4. *How would you write a calculator with `*` before `+`?* Strong answer: operator before the number, waiting sums, multiply at once; brackets by putting the state away. ([A calculator](#a-calculator))
5. *How do you turn a recursion into a loop?* Strong answer: put away what the call would remember, `while stack`, no limit of depth. ([Unpack a text](#unpack-a-text))

## Cheat sheet

| Task | Code |
| --- | --- |
| Push, pop, top | `s.append(x)`, `s.pop()`, `s[-1]` |
| Safe look | `if s and s[-1] == x:` |
| Brackets | Opening: push. Closing: empty or wrong partner means False. End: `not s` |
| Minimum | Push `(x, min(x, s[-1][1]))` |
| Path | `..` pops, names push |
| Nested | At `[` push the state and begin anew, at `]` pop and combine |
| Calculator | `+ -` push, `* /` with the top, at the end `sum(s)` |
| Turned notation | `b = s.pop(); a = s.pop()` |
| Signal words | Nested, matching, undo, last, back to |

## Primary sources

- [Python tutorial: using lists as stacks](https://docs.python.org/3/tutorial/datastructures.html#using-lists-as-stacks)
- [OWASP: path traversal](https://owasp.org/www-community/attacks/Path_Traversal)
- [Python: `dis`, the bytecode](https://docs.python.org/3/library/dis.html)

```next
You check what is nested, take things back, calculate, and take recursion into your own hands.
It is a warm afternoon. The guest looks at the forecast for the next days: 18, 21, 20, 17, 19, 24. "For each day: how long until it gets **warmer**? You have a pile. But it is a special one. Nobody may lie on it who is smaller than the one above."
/programming/dsa/14-monotonic-stack/ | Monotonic stacks
```
