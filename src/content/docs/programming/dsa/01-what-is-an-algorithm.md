---
title: Algorithms and coding problems
description: What an algorithm and a data structure are, how a LeetCode-style problem is built, and how to test a solution on your own machine.
sidebar:
  label: Algorithms and coding problems
  order: 1
---

*Tested with Python 3.14.6. Time: about 70 minutes with the lab.*

```story
A new guest sits at table 7 each morning. She drinks one espresso, writes something on a paper napkin, leaves it and goes.
Today, Lena reads it: "I think of a number from 1 to 1000. After each guess, I say higher, lower or right. How many guesses do you need, **for certain**? Your coffee is free if you know it tomorrow."
Lena takes a pencil. "A thousand," she says. "Or luck." Is that true?
```

```guess
? A number from 1 to 1000. After each guess, you hear "higher", "lower" or "right". How many guesses are always enough?
- 1000
- About 100
+ 10
! Always guess the middle. Each answer removes half of what is left: 1000, 500, 250, 125, 62, 31, 15, 7, 3, 1. For a million numbers, 20 guesses are enough. You have just used your first famous algorithm.
```

## The basics first

### An algorithm is a way to do something

Look for "Lena" in a paper telephone book. You can do it in two ways:

- **Way 1:** read page 1, then page 2, then page 3, until you find her.
- **Way 2:** open the book in the middle. If the names there come after "Lena", throw away the right half, otherwise the left half. Repeat with what is left.

Both ways are **correct**: they find Lena. But one of them needs an evening.

An **algorithm** is such a way: a list of clear steps that takes some input, always comes to an end, and gives the right result. A cooking recipe is nearly one. "Add salt until it tastes good" is not, because a computer does not know what "good" is.

```algo
title Way 2 with the number 38: guess the middle and throw half away
array 2 5 8 12 16 23 38 56 72
step The number 38 is wanted. Everything is still possible. | mark blue 0-8
step Look at the middle: 16. It is too small. | at middle=4 | mark orange 4
step So 38 cannot be on the left. Half of the work is gone after one look. | mark gray 0-4; blue 5-8
step The middle of the rest is 38. Found, after two looks. Way 1 would have needed seven. | at middle=6 | mark gray 0-4; green 6 | note found
```

One thing is easy to miss. Way 2 works **only because the book is sorted.** If the names stood in any order, you could not throw anything away.

### A data structure is a way to keep something

How you keep your things decides what is quick. Think of the café:

```cards
list | A pile of receipts | Easy to add one on top. To find one, you go through the pile
key | Hooks with name tags | You go directly to the hook "Lena". But there is no order
folder | A sorted card box | Finding is quick, and the order is there. Adding needs a little care
```

An algorithm and its data structure belong together. Much of this course is one question, asked again and again: **what does this program do most often, and which structure makes exactly that cheap?**

### Where to put the programs

Keep all programs of this course in one folder, `dsa` in your home directory. Each program on these pages has its file name above it. Save it there under this name, and run it from there:

```bash norun
mkdir -p ~/dsa
cd ~/dsa
python3 best_day.py
```

The first command makes the folder (`-p`: no complaint if it exists), the second one goes into it, and the third one runs a program. One folder matters, because `from best_day import best_day` looks for `best_day.py` beside the program that you run.

### A first problem

> A list holds the sales of each day. On which day were they highest?

A person looks at `[910, 1240, 655, 1080]` and sees the answer. That is a trap. Ask yourself **how** you saw it, and imagine 10,000 numbers on cards, face down. You turn over one card at a time. What do you remember? Only one thing: which card was the best so far.

```algo
title Remember the position of the best value so far
array 910 1240 655 1080
row best: 0
step Begin with the first day. It is the best that you know. | at day=0 | mark green 0
step 1240 is more than 910. Day 1 is the new best. | at day=1 | mark green 1 | row best: 1
step 655 is less. Nothing changes. | at day=2 | mark green 1; orange 2
step 1080 is less than 1240, too. | at day=3 | mark green 1; orange 3
step No cards are left. The answer is 1. | mark green 1 | note best_day = 1
```

In Python:

```python title="best_day.py"
def best_day(sales):
    if not sales:
        return -1
    best = 0
    for day in range(1, len(sales)):
        if sales[day] > sales[best]:
            best = day
    return best

print(best_day([910, 1240, 655, 1080]))
```

```text
1
```

What happened:

1. An empty list has no best day. We decided to answer `-1`, and we did it first.
2. `best` holds a **position**, not a value. We begin with position 0.
3. The loop looks at each other position once. If the value there is larger, it becomes the new best.
4. At the end, `best` is the answer.

:::tip[First visit?]
You need three things from this page: the idea of "the best so far", how a problem text is built, and how to use the judge. The part about LeetCode itself can wait until you use it.
:::

## Why this matters

A company compared a list of 300,000 customer numbers from its shop with 300,000 from its bookkeeping each night. The script looked up every number of the first list by walking through the second one. With 1,000 customers, it had taken less than a second, and nobody thought about it again. With 300,000, it was still running when the shop opened, and the shop's database was locked. The team ordered a larger server. It did not help much. Then somebody put one of the lists into a `set`. The job needed less than a second.

The larger server made each step perhaps twice as quick. The other data structure made the number of steps 100,000 times smaller. **This is what the course is about.**

There is a second reason. Many companies ask such problems in interviews. They do not expect you to have seen the problem before. They watch how you think when you have not.

## Objectives

After this page you can:

- explain what an algorithm and a data structure are, with an example of each
- name the parts of a coding problem, and say what each part tells you
- write a solution as a function and test it with several inputs
- list the edge cases of a problem before you write code
- use the judge of this course, and explain each of its verdicts
- translate a function into the form that LeetCode wants

## Prerequisites

- [Functions](/programming/python/08-functions/), [lists](/programming/python/06-lists-and-tuples/) and [loops](/programming/python/05-decisions-and-loops/) in Python
- [Running Python](/programming/python/02-running-python/)

## Mental model

```mermaid
flowchart LR
  I["Input<br/>of any allowed size"] --> A["Algorithm:<br/>clear steps"]
  D["Data structure:<br/>how things are kept"] <--> A
  A --> O["Output<br/>right for every input"]
```

A coding problem is a machine with a hidden inside. You know what goes in and what must come out. You build the inside. "Right" means right for **every** allowed input: also the empty list, the list with one value, the one with all values equal, and the one with 100,000 values.

## In depth

### How a problem is built

All problems of this kind have the same parts. Here is a complete one, as you would see it on LeetCode or in this course:

> **Best day.** You get a list `sales` of whole numbers. `sales[i]` is the money of day `i`. Return the position of the largest value. If the largest value occurs several times, return the first position. If the list is empty, return `-1`.
>
> Example 1: `sales = [910, 1240, 655, 1080]`. Answer: `1`.
>
> Example 2: `sales = [700, 900, 900]`. Answer: `1`. Days 1 and 2 are equally good, and 1 is the first.
>
> Limits: `0 <= len(sales) <= 200000`, `-1000000000 <= sales[i] <= 1000000000`.

| Part | What it tells you |
| --- | --- |
| **The story** | Often you can delete it. Here: "find the position of the maximum" |
| **The input** | Names and types. Is it sorted? The word "sorted" is the most valuable one in a text |
| **The output** | A position or a value? One answer or all? What if there is none? |
| **The examples** | The second example often shows the trap. Here: equal values |
| **The limits** (constraints) | How large the input can be, so how slow you may be. The next page shows how to read this |

Read the limits for the edges, too. `0 <= len(sales)` says that an empty list **can** come. `-1000000000 <= sales[i]` says that values can be negative. So a program that starts with `best = 0` as the largest **value** would be wrong for `[-5, -2, -9]`.

### What the answer can look like

- **A value:** a number, a text, `True` or `False`.
- **A position.** Then ask whether counting starts at 0 or at 1.
- **A list**, sometimes in any order, sometimes sorted.
- **Nothing: change the input "in place".** The function returns `None`, and the judge looks at the list that it gave you. "In place" also means: do not build a second list.
- **A class** with several methods. The judge calls them in some order. Lesson 42 is about these.

### Edge cases: where solutions break

An **edge case** is an input at the border of what is allowed. Before you write code, go through this list. It takes a minute, and finds most mistakes:

```cards
no | Nothing | An empty list, an empty text, zero
person | One | A list with one value
list | All the same | [5, 5, 5]
chart | Already done | Sorted, or sorted the wrong way round
bolt | Extreme values | Negative, zero, very large
question | No answer | What should the function return then?
```

### Test your function

A solution without a test is a guess. The simplest test is `assert`. It does nothing if the condition is true, and stops the program if it is false:

```python title="test_best_day.py"
from best_day import best_day

assert best_day([910, 1240, 655, 1080]) == 1
assert best_day([700, 900, 900]) == 1, "equal values: take the first"
assert best_day([-5, -2, -9]) == 1, "negative values"
assert best_day([42]) == 0, "one value"
assert best_day([]) == -1, "nothing"
print("all good")
```

```text
1
all good
```

(The `1` comes from the `print` in `best_day.py`, because importing a file runs it.) The text after the comma is shown if the test fails, so you know at once which case it was.

### The judge

A website such as LeetCode has a **judge**: a program that calls your function with many inputs, hidden ones too, and compares the answers. This course brings its own. It runs on your machine, needs no account and no network, and you find it in the repository of this site:

```bash norun
git clone https://github.com/prasaisushant/learn.git ~/learn
cd ~/learn/labs/programming/dsa
python3 judge.py list 01
```

```text
01  best_day
01  count_above
01  second_best
01  is_rising
```

`list 01` shows the problems of lesson 01. Now let it prepare a file:

```bash
cd ~/learn/labs/programming/dsa
python3 judge.py new best_day
cat ~/dsa/best_day.py
```

```text
/home/mira/dsa/best_day.py exists already, so nothing was changed
def best_day(sales):
    if not sales:
        return -1
    best = 0
    for day in range(1, len(sales)):
        if sales[day] > sales[best]:
            best = day
    return best

print(best_day([910, 1240, 655, 1080]))
```

It exists here because we wrote the solution above. For a new problem, it says `Wrote /home/mira/dsa/...`, and the file holds the first line of the function and the text. Then you test:

```bash
cd ~/learn/labs/programming/dsa
python3 judge.py best_day
```

```text title="Example run"
Accepted: 207 of 207 tests, the slowest took 5 ms
```

The judge ran the examples of the text, 200 small random lists, and three large ones.

### The verdicts, and what to do about them

| Verdict | Meaning | What to do |
| --- | --- | --- |
| **Accepted** | All tests are right, in time | Compare with the solution, there may be a shorter way |
| **Wrong answer** | One result is wrong. You see the input | Calculate this input by hand, step by step |
| **Runtime error** | Your program crashed | Read the line and the error. Often an edge case |
| **Time limit exceeded** | Too slow, or an endless loop | Small tests pass, large ones do not: you need a better algorithm |
| **Memory limit exceeded** | Too much memory (only on LeetCode) | Do not keep what you do not need |

Look at a wrong one. This function has two mistakes that you know by now:

```python title="wrong.py"
def best_day(sales):
    best = 0
    for day in range(len(sales)):
        if sales[day] >= sales[best]:
            best = day
    return best
```

```bash
cd ~/learn/labs/programming/dsa
python3 judge.py best_day ~/dsa/wrong.py
```

```text
Wrong answer in test 2 (example)
  sales = [700, 900, 900]
  expected: 1
  got:      2
```

`>=` takes the last of equal values, and the text wants the first. After you have repaired this, the judge finds the second one, the empty list. **A judge shows you one mistake at a time.** So think before each run, instead of changing something and hoping.

### How LeetCode wants it

LeetCode puts your function into a class. The same solution there looks like this:

```python title="leetcode_form.py"
from typing import List

class Solution:
    def bestDay(self, sales: List[int]) -> int:
        if not sales:
            return -1
        best = 0
        for day in range(1, len(sales)):
            if sales[day] > sales[best]:
                best = day
        return best

print(Solution().bestDay([700, 900, 900]))
```

```text
1
```

- `class Solution` is only a box around the function. You do not need to know classes to use it.
- `self` is always the first parameter. The judge fills it in. Ignore it.
- `sales: List[int]` says that `sales` is a list of whole numbers, and `-> int` that the function returns one. These are [type hints](/programming/python/16-type-hints/). Python does not check them.
- If you write a helper function in the class, call it with `self.helper(...)`. Or define it inside your function, then you need no `self`.

LeetCode sorts its problems into **Easy**, **Medium** and **Hard**. Easy means one idea and a short loop. Medium means that you must know a pattern, or combine two ideas. Hard means a rare idea, or several steps in a row. Interviews are mostly Medium. This course uses the same three words.

### Correct first, quick second

There is often a simple way that tries everything. It is called **brute force**. Do not be ashamed of it. It has three uses:

1. It shows that you have understood the problem.
2. It is an answer if you find nothing better.
3. It **checks** your quick solution. You run both on thousands of small random inputs and compare. This is called a **stress test**, and it is what the judge does with its small tests.

```python title="stress.py"
import random
from best_day import best_day

def best_day_slow(sales):
    """Try each day: is there no larger one?"""
    for day in range(len(sales)):
        if all(sales[day] >= other for other in sales):
            return day
    return -1

for _ in range(10_000):
    sales = [random.randint(-3, 3) for _ in range(random.randint(0, 6))]
    assert best_day(sales) == best_day_slow(sales), sales
print("10000 tests, no difference")
```

```text
1
10000 tests, no difference
```

The trick is to use **small** lists with **few different** values. Then equal values, empty lists and all other edges come up by themselves. If the two functions differ, you see a list of three numbers, which you can follow by hand.

Three things in this program are new:

- `random.randint(-3, 3)` gives a random whole number from -3 to 3, **both** included. The inner `random.randint(0, 6)` chooses how many of them the list gets. 0 is possible, so empty lists are tested, too.
- `all(... for other in sales)` is `all([... for other in sales])` without the square brackets. It does not build the list first, and stops at the first `False`.
- `assert test, sales` shows the list if the test fails. This is the example that you then go through by hand.

### Python that you will meet

Most lessons need only the first stage of the Python course. A few forms from later stages save a lot of typing, and return all the time. Do not learn them now. Come back when you meet one.

| Form | Meaning | Longer way to write it |
| --- | --- | --- |
| `sum(x * x for x in a)` | Values handed over one by one, without a list | `sum([x * x for x in a])` |
| `[x for row in table for x in row]` | Two loops in one line, read from left to right | `for row in table:`, inside it `for x in row:`, inside it take `x` |
| `map(len, words)` | Use a function on each value | `len(w) for w in words` |
| `a if test else b` | `a` if the test is true, otherwise `b` | `if` and `else` on four lines |
| `divmod(17, 5)` | Quotient and remainder together: `(3, 2)` | `17 // 5, 17 % 5` |
| `float("inf")`, `float("-inf")` | Larger, or smaller, than every number. A good start for "the smallest until now" | |
| `max(a, default=0)` | 0 if `a` is empty, in place of an error | `max(a) if a else 0` |
| `time.perf_counter()` | A stopwatch in seconds. Read it before and after: the difference is the time | |

**Trying something that may fail.** `try` runs its lines. If the named error comes, `except` catches it, and the program goes on. `error` holds the message ([more](/programming/python/10-errors/)).

**A function that hands out values one by one.** `yield` gives one value to the caller and waits. For the next value, the function goes on from there ([more](/programming/python/12-generators/)).

**A class: values and functions that belong together.** `__init__` runs when you create the object. `self` is this one object, and `self.count` is a variable that it keeps ([more](/programming/python/13-classes/)).

```python title="toolbox.py"
try:
    print([10, 20][5])
except IndexError as error:
    print("caught:", error)

def countdown(n):
    while n > 0:
        yield n
        n -= 1

for x in countdown(3):
    print(x)

class Tally:
    def __init__(self, start):
        self.count = start

    def add(self, n):
        self.count += n

cups = Tally(5)
cups.add(2)
print(cups.count)
```

```text
caught: list index out of range
3
2
1
7
```

`Tally(5)` makes an object and calls `__init__` with `start = 5`. `cups.add(2)` calls `add` with `self = cups` and `n = 2`. You never hand over `self` yourself. A name that begins with an underscore, such as `self._place`, or a method `_grow`, means: only for use inside the class.

## Worked example

**Problem: Second best.** Return the second largest **different** value of a list, or `None` if there is none. `[900, 900, 700]` gives `700`.

1. **Delete the story.** Find the second largest, but equal values count once.
2. **Edges.** An empty list: `None`. One value: `None`. All the same: `None`. Negative values are possible, so `0` must not be a start value.
3. **By hand.** I turn the cards over one by one. What do I remember? The best and the second best so far.
4. **What can a new card do?** Four cases:
   - larger than the best: the old best becomes the second, and the new card becomes the best
   - equal to the best: ignore it
   - between the two: it becomes the second
   - smaller than or equal to the second: ignore it
5. **Code.** `None` means "nothing yet":

   ```python title="second_best.py"
   def second_best(sales):
       best = second = None
       for value in sales:
           if best is None or value > best:
               second = best
               best = value
           elif value < best and (second is None or value > second):
               second = value
       return second

   print(second_best([910, 1240, 655, 1080]))
   print(second_best([900, 900, 700]))
   print(second_best([5, 5]))
   ```

   ```text
   1080
   700
   None
   ```

6. **Follow it once with a pencil:**

```algo
title best and second for [910, 1240, 655, 1080]
array 910 1240 655 1080
row best: none
row second: none
step 910 is the first card, so it is the best. | at value=0 | mark green 0 | row best: 910
step 1240 is larger. 910 moves down to second. | at value=1 | mark green 1; blue 0 | row best: 1240 | row second: 910
step 655 is smaller than both. | at value=2 | mark orange 2
step 1080 lies between them, so it becomes the second. | at value=3 | mark blue 3; green 1 | row second: 1080 | note second_best = 1080
```

The order of the two lines `second = best` and `best = value` matters. The other way round, the old best is already lost. You will meet this mistake again with linked lists.

## Demo lab

Files are in
[`labs/programming/dsa`](https://github.com/prasaisushant/learn/tree/main/labs/programming/dsa).

1. Clone the repository and go to the directory, as shown [above](#the-judge).
2. Run `python3 judge.py new count_above` and look at `~/dsa/count_above.py`.
3. Write the function: how many values are **larger** than `limit`?
4. Run `python3 judge.py count_above`. Expected: `Accepted: 206 of 206 tests`.
5. Now make a mistake on purpose. Write `>=` in place of `>`, run it again, and read the output. Which edge case is it?
6. Write an endless loop into it (`while True: pass`). What is the verdict, and how long did it take?

<details>
<summary>Solution</summary>

```python title="count_above.py"
def count_above(temperatures, limit):
    count = 0
    for value in temperatures:
        if value > limit:
            count += 1
    return count
```

With `>=`, values that are exactly equal to the limit are counted. The judge stops at the first example that contains such a value. The endless loop gives `Time limit exceeded` after 2 seconds.

</details>

## Exercises

**Recall**

1. What is the difference between an algorithm and a data structure?
2. Which parts does a coding problem have? What do the limits tell you?
3. Name five edge cases for a function that gets a list.

**Apply**

4. **Easy: Is it rising?** `is_rising(numbers)` returns `True` if each value is larger than the one before it. An empty list and a list with one value count as rising. Test with `python3 judge.py is_rising`.
5. Write `best_day` so that it returns the **last** of equal days, and three `assert` lines that prove it.
6. Use a stress test to compare your `second_best` with this slow version: sort the different values, and take the last but one. (`sorted(set(sales))` gives the different values in order.)

**Troubleshoot**

7. This function should return the largest value. For which inputs is it wrong?

   ```python norun
   def largest(numbers):
       best = 0
       for x in numbers:
           if x > best:
               best = x
       return best
   ```

8. A solution is accepted for all small tests, and gets `Time limit exceeded` for the large ones. Is there a bug? What do you do?
9. Your function prints the right answer, but the judge says `Wrong answer ... got: None`. What is missing?

**Design**

10. A problem says: "Return any two positions whose values add up to the target." How must a judge compare the answers? Why is `answer == expected` not enough?
11. You write a judge for a function that sorts a list in place. What do you check, besides the order?
12. Take a task from your own work, such as "find the servers without a backup". Write it as a coding problem: input, output, two examples, limits, edge cases.

<details>
<summary>Solutions</summary>

1. An algorithm is a list of clear steps from an input to a result. A data structure is a way to keep data so that certain steps are cheap.
2. Story, input, output, examples, limits. The limits tell how large the input can be, so how slow you may be, and which edge cases can come.
3. Empty, one value, all equal, sorted or reversed, negative or very large values. Also: the wanted thing is at the first or last position, or is missing.
4. Compare each value with its neighbour on the left. The first pair that does not fit decides:

   ```python title="is_rising.py"
   def is_rising(numbers):
       for i in range(1, len(numbers)):
           if numbers[i] <= numbers[i - 1]:
               return False
       return True
   ```

   Begin at position 1, because position 0 has no neighbour on the left. For lists with zero or one value, the loop does not run at all, and the answer is `True`. No special case is needed.

5. Change `>` into `>=`. Tests: `[700, 900, 900]` gives 2, `[5]` gives 0, `[3, 3, 3]` gives 2.
6. ```python title="stress2.py"
   import random
   from second_best import second_best

   def slow(sales):
       values = sorted(set(sales))
       return values[-2] if len(values) >= 2 else None

   for _ in range(10_000):
       sales = [random.randint(-3, 3) for _ in range(random.randint(0, 6))]
       assert second_best(sales) == slow(sales), sales
   print("no difference")
   ```

   ```text
   1080
   700
   None
   no difference
   ```

7. For lists with only negative values it gives 0, a number that is not even in the list. For an empty list, it gives 0 too, which looks like a real result. Begin with `numbers[0]`, and decide what "empty" should mean.
8. The results are right, so it is not a bug in the usual sense. The algorithm does too many steps. Find out how the number of steps grows with the input. This is the next lesson.
9. A `return`. `print` shows something to a person. `return` gives it to the caller. A function without `return` gives `None`.
10. Several answers are right, so the judge must check the answer itself: two different positions, both in the list, and the sum fits.
11. That the list holds the same values as before. A function that fills the list with zeros also leaves it "sorted". And that it is the same list object, not a new one.
12. For example: input `servers`, a list of names, and `backups`, a list of pairs of name and hour. Output: the sorted list of servers without a backup in the last 24 hours. Edges: no servers, no backups at all, a backup of a server that does not exist any more, two backups of the same server.

</details>

## Break-fix scenario

Time limit: 10 minutes. A colleague has written `second_best`. It passes their three tests:

```python title="broken.py"
def second_best(sales):
    best = second = 0
    for value in sales:
        if value > best:
            second = best
            best = value
        elif value > second:
            second = value
    return second
```

**What the colleague reports:** "It works for all normal weeks. But for `[900, 900, 700]`, it says 900."

Test it with `python3 judge.py second_best broken/01.py`. Find **three** mistakes. The judge shows them one after the other.

<details>
<summary>Solution</summary>

1. `elif value > second` also accepts a value that is equal to `best`. The second must also be smaller than `best`.
2. The start value 0 is wrong for negative numbers: `[-3, -1]` gives 0. Use `None`.
3. The value for "there is none" must be `None`, not 0. The new start value solves this, too, but now you need the questions `best is None` and `second is None`.

The colleague's tests did not find this because they used what everybody uses: positive, different numbers.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What is an algorithm?
- A quick program
+ Clear steps that end and give the right result
- A formula from mathematics
! It can also be slow. Correct and quick are two different things.

? "Guess the middle" finds one of 1000 numbers with at most 10 guesses. How many guesses for 2000 numbers? Type the number.
= 11
! One guess more halves 2000 to 1000.

? What must be true so that you can throw away half of a list after one look?
- The list is short
+ The list is sorted
- All values are different
! Only then do you know that everything on one side is too small or too large.

? The limits say `0 <= len(sales)`. What follows?
- The list has at least one value
+ The list can be empty
- The values are positive
! Limits are the best place to find edge cases.

? Your solution is right for small inputs. For large ones, the judge stops it. What is the verdict?
- Wrong answer
- Runtime error
+ Time limit exceeded
! You need fewer steps, not a different result.

? A function should change a list "in place". What does it usually return? Type the Python value.
= None
! The judge looks at the list that it handed over.

? What does `assert x == 5` do if `x` is 5?
- It prints "ok"
+ Nothing
- It returns `True`
! It speaks only if something is wrong.

? Why do stress tests use small lists with few different values?
+ Edge cases come up often, and you can follow them by hand
- Large lists are not allowed
- Python is too slow for others
! With values from -3 to 3, equal values and empty lists appear all the time.

? What is a solution called that simply tries everything? Type two words.
~ brute force
! It is a good start, and a good check for your quick solution.

? For the largest value of `[-5, -2, -9]`, which start value for `best` is wrong?
- The first value of the list
- `None`
+ 0
! 0 is larger than all of them, so the answer would be a value that is not in the list.
```

## Common mistakes

- **Writing code before reading to the end.** The last sentence of the text often changes everything ("return the first one", "each value only once").
- **Testing only the examples.** They are chosen to explain, not to find your mistakes.
- **Returning a value when a position is wanted**, or the other way round.
- **Printing instead of returning.**
- **Looking at the solution after three minutes.** The thinking that hurts is the part that teaches.

## In production

- **Real tasks hide the same problems.** "Which pods run on nodes that no longer exist?" is a comparison of two lists. "Which alarm came first in each group?" is grouping and a minimum.
- **Real input breaks limits.** On LeetCode, the limits are guaranteed. In a real system, somebody sends an empty file or a negative number. Check the input at the border of your program.
- **Prefer what exists.** At work, write `max(sales)` and `sorted(...)`. You learn how they work inside so that you know what they cost, and what to do when nothing ready fits.

## The same idea in other languages

The algorithms are the same everywhere, only the words change. The judge of this course reads Python, because Python is closest to plain English. LeetCode accepts all of these:

- **[Go](/programming/go/05-slices/):** `for day, value := range sales`. `None` does not exist for numbers, so you return a second value `ok`.
- **[Rust](/programming/rust/16-collections/):** the result "nothing" is a type of its own, `Option<i32>`. The compiler makes you think of the empty list.
- **Java and C++:** an `int` is limited to about 2.1 billion. A sum can overflow and become negative. In Python, whole numbers have no limit.

## Oral questions

1. *What do you do in the first two minutes of a coding problem?* Strong answer: say it in your own words, input, output, limits, edge cases, ask about what is unclear; no code yet. ([How a problem is built](#how-a-problem-is-built))
2. *How do you know that your solution is right?* Strong answer: an argument why it works, edge cases, comparison with a simple solution on random input. ([Correct first, quick second](#correct-first-quick-second))
3. *Why does a better algorithm often help more than a better computer?* Strong answer: the computer divides the time by a fixed number, the algorithm changes how the number of steps grows. ([Why this matters](#why-this-matters))
4. *What is an edge case? Name some for a text as input.* Strong answer: empty, one character, all the same, spaces, capital letters, characters outside ASCII. ([Edge cases](#edge-cases-where-solutions-break))
5. *When do you write a brute force solution on purpose?* Strong answer: to understand, as a fallback, as a check. ([Correct first, quick second](#correct-first-quick-second))

## Cheat sheet

| Task | How |
| --- | --- |
| Best so far | `best = 0`, loop from 1, `if a[i] > a[best]: best = i` |
| Best and second | Move the old best down **before** you overwrite it |
| Nothing found yet | `None`, never 0 |
| Quick test | `assert f([1, 2]) == 3, "why"` |
| Stress test | Small random lists, slow against quick version |
| Problems of a lesson | `python3 judge.py list 01` |
| Start, test | `python3 judge.py new NAME`, `python3 judge.py NAME` |
| Edges | Nothing, one, all equal, already done, extreme values, no answer |

## Primary sources

- [Dictionary of Algorithms and Data Structures: algorithm](https://xlinux.nist.gov/dads/HTML/algorithm.html)
- [Python: the `assert` statement](https://docs.python.org/3/reference/simple_stmts.html#the-assert-statement)
- [Python tutorial: data structures](https://docs.python.org/3/tutorial/datastructures.html)

```next
You can take a problem text apart, write a solution as a function, and let a judge attack it.
Next morning, Lena says "Ten." The guest smiles, pays for the coffee herself after all, and writes only one line on the new napkin: "And for a **billion**? And how did you know it without trying?"
/programming/dsa/02-big-o/ | Big O: time and memory
```
