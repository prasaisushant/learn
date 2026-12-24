---
title: A method for every problem
description: Seven steps from a problem text to tested code, how to find the wasted work in a slow solution, and what to do when you are stuck.
sidebar:
  label: A method for every problem
  order: 3
---

*Tested with Python 3.14.6. Time: about 80 minutes with the lab.*

```story
The napkin says: "A trader sells the same coffee beans each day, but the price changes. You have a notebook with the prices of the past days. If you had bought one sack on one day and sold it on a later one, how much could you have earned at best?"
Lena opens her editor and types `for`. She deletes it. She types `if`. She deletes it.
"You are writing," says the guest behind her, "before you have thought." She turns the napkin over. On the back, there are seven words in a row.
```

```guess
? Two people get the same new problem and 45 minutes. One begins to write code after 2 minutes, the other after 15. Who has a working solution more often?
- The first one, who has more time to write
+ The second one
- There is no difference
! The code of most interview problems has 10 to 25 lines. Writing it takes five minutes, if you know what to write. The time goes into finding the idea and into searching for mistakes, and both become shorter with a good start.
```

## The basics first

Solving problems looks like talent. Mostly, it is an **order of steps** that good solvers follow without noticing. Here it is, slowly:

```cards
eye | 1. Understand | Say it in your own words: what goes in, what comes out?
file | 2. Examples | Solve two small ones by hand, on paper
shield | 3. Edges and limits | What is the nastiest input, and how large can it be?
hub | 4. Simple solution | Try everything. Say what it costs
question | 5. Find the waste | What is calculated twice? What can be remembered or thrown away?
terminal | 6. Write | First in words, then in code
yes | 7. Check | Follow the code by hand, then test, then say the cost
```

We solve the napkin with it.

**1. Understand.** Input: a list of prices, one for each day. Output: one number, the largest profit. Rule: buy first, sell later. The story about the trader is not needed any more.

**2. Examples.** For `[7, 2, 5, 1, 6, 4]`, buy at 1, sell at 6: profit 5. Not `7 - 1 = 6`, because 7 came **before** 1. This is the trap of the problem, and we found it only because we took a pencil.

**3. Edges and limits.** Prices only fall, `[9, 7, 4]`: then do not trade, profit 0. An empty list or one day: 0. The limit is 200,000 days, so O(n²) is too slow.

**4. Simple solution.** Try each pair of days:

```python title="best_profit_slow.py"
def best_profit_slow(prices):
    best = 0
    for buy in range(len(prices)):
        for sell in range(buy + 1, len(prices)):
            best = max(best, prices[sell] - prices[buy])
    return best

print(best_profit_slow([7, 2, 5, 1, 6, 4]))
```

```text
5
```

It is right, and O(n²). Do not write it down in an interview unless you need it. **Say** it: "I could try all pairs, that is n squared. Let me look for something better."

**5. Find the waste.** Stand on one day and imagine that you sell **today**. On which day should you have bought? On the cheapest day until now. The slow solution searches this cheapest day again and again. But when I go one day further, the cheapest price changes only if today is even cheaper. So I can **remember** it.

```algo
title Sell today: what was the cheapest price until now?
array 7 2 5 1 6 4
row cheapest:
row best: 0
step Day 0. The cheapest price so far is 7. | at today=0 | mark orange 0 | row cheapest: 7
step 2 is cheaper. Remember it. | at today=1 | mark orange 1 | row cheapest: 2
step Sell at 5, bought at 2: profit 3. The best until now. | at today=2 | mark orange 1; green 2 | row best: 3
step 1 is even cheaper. | at today=3 | mark orange 3 | row cheapest: 1
step Sell at 6, bought at 1: profit 5. Better than 3. | at today=4 | mark orange 3; green 4 | row best: 5
step Sell at 4: profit 3. The best stays 5. | at today=5 | mark orange 3; blue 5 | note best_profit = 5
```

**6. Write.** First in words: "For each price: if it is cheaper than the cheapest, remember it. Otherwise look at the profit if I sell now, and keep the best." Then in code:

```python title="best_profit.py"
def best_profit(prices):
    if not prices:
        return 0
    cheapest = prices[0]
    best = 0
    for price in prices:
        cheapest = min(cheapest, price)
        best = max(best, price - cheapest)
    return best

print(best_profit([7, 2, 5, 1, 6, 4]))
print(best_profit([9, 7, 4]))
```

```text
5
0
```

**7. Check.** Falling prices give 0, because `price - cheapest` is 0 on each new cheapest day. One day gives 0. Time O(n), extra memory O(1).

(On LeetCode, this is 121, Best Time to Buy and Sell Stock. Millions of people have solved it, and most of them first wrote the loop in the loop.)

:::tip[First visit?]
Learn the seven steps by heart, and use them **in writing** for your next ten problems. The list [When you are stuck](#when-you-are-stuck) is for later. Keep it open while you practise.
:::

## Why this matters

A team wrote a script that should delete old backups: "keep the last seven of each server". Nobody asked what "last seven" means for a server that had been switched off three months ago. The script deleted everything older than seven **days**. For most servers, this was the same. For the switched-off one, it deleted all backups. It was the server with the archive of the bookkeeping.

The code had no bug. It solved another problem than the one that was meant. One example by hand, with one unusual server, would have shown it. Step 2 costs three minutes.

## Objectives

After this page you can:

- describe the seven steps, and say what comes out of each of them
- say a problem in one sentence, without its story
- find the wasted work in a slow solution with five questions
- write a plan in words before you write code
- follow code by hand in a table of variables
- use a list of ways out when you have no idea

## Prerequisites

- [Big O: time and memory](/programming/dsa/02-big-o/)
- [Dictionaries and sets](/programming/python/07-dictionaries-and-sets/)

## Mental model

```mermaid
flowchart TB
  U["1 Understand"] --> E["2 Examples by hand"] --> L["3 Edges and limits"] --> B["4 Simple solution"]
  B --> W{"5 Quick enough<br/>for the limits?"}
  W -->|no| Q["What is the waste?"] --> W
  W -->|yes| C["6 Words, then code"] --> T["7 Follow by hand, test, cost"]
  T -->|"an input fails"| E
```

Two arrows go back. This is normal. When a test fails, go back to an **example**, not into the code. Changing a `<` into a `<=` in the hope that it helps is a sign that step 2 was too short.

## In depth

### Step 1: say it in one sentence

Problem texts are long because they tell a story. Turn them into a form that you know:

| The text | In one sentence |
| --- | --- |
| "Each guest has a time of arrival and leaving. How many tables does the café need?" | Largest number of overlapping intervals |
| "A courier may cross each bridge only once ..." | A path through a graph that uses each edge once |
| "Which is the smallest speed with which all orders are ready by noon?" | Smallest number for which a condition is true |

At first, you can only do the first half: remove the story. The second half, "this is an interval problem", comes from this course.

Then ask questions, aloud in an interview, and in writing at home:

- Can the input be empty? Can values be negative, or equal?
- Is it sorted? May I sort it, or do I need the original positions?
- One answer or all? In which order? What if there is none?
- May I change the input?

### Step 2: use an example that can hurt

A good example has 5 to 8 values, no special pattern, and at least one trap. `[1, 2, 3]` is a bad example, because nearly every wrong idea works for it. `[7, 2, 5, 1, 6, 4]` is good. The largest value comes before the smallest, so the idea "maximum minus minimum" fails at once.

While you solve it by hand, **watch yourself**. What does your finger do? Does it go from left to right? Does it jump? What do you remember? People often find the quick algorithm by hand, and then write a slow one, because they did not notice what they did.

### Step 5: five questions that find the waste

A slow solution does unnecessary work. These questions find it. Behind each answer stands a pattern of this course:

1. **Do I search for something again and again?** Remember it in a set or a dictionary. (Hash tables, lesson 06)
2. **Do I calculate nearly the same thing again?** Take the old result and change only what is new. (Sliding window 09, prefix sums 10)
3. **Would it be easier if the data was sorted?** Sorting costs only O(n log n). (Two pointers 08, binary search 16, intervals 19)
4. **Can I throw something away for certain?** If one side can never contain the answer, do not look there. (Binary search 16, monotonic stack 14, greedy 33)
5. **Does the same smaller problem come up several times?** Solve it once, and write the result down. (Dynamic programming 34)

For the sack of beans, it was question 2: the cheapest price of yesterday helps to find the cheapest price of today.

There is also a lower limit. To find the largest of n unsorted numbers, you must look at each one, because the one that you skip could be it. So O(n) is the best possible, and you can **stop searching** for something better. Always ask yourself what the least amount of work is.

Sometimes you can even say it exactly. Think of a tournament: only the largest number has never lost a comparison. The other n - 1 have each lost at least once, and a comparison has only one loser. So at least n - 1 comparisons are needed, and the simple loop needs exactly that many. For the largest **and** the smallest number, two loops need about 2n. It goes with fewer: compare the numbers in pairs first. The largest is among the winners, the smallest among the losers. For 10 numbers: 5 pairs, then 4 comparisons among the winners and 4 among the losers. That is 13 in place of 18.

### Step 6: words before code

Write the plan as comments, then fill in the code. A plan that you cannot say in simple words is not ready:

```python title="plan.py"
def longest_streak_of_good_days(sales, goal):
    # remember the current streak and the best one
    current = best = 0
    for amount in sales:
        # a good day makes the streak longer, a bad day ends it
        if amount >= goal:
            current += 1
            best = max(best, current)
        else:
            current = 0
    return best

print(longest_streak_of_good_days([900, 700, 950, 910, 1000, 300], 900))
```

```text
3
```

Good names are part of the solution. With `cheapest`, `today` and `best`, you see a mistake at once. With `a`, `b` and `m`, you do not. For positions, `i`, `j`, `left` and `right` are fine, because everybody uses them.

### Step 7: be the computer

Before you run the code, follow it with a pencil. Make a table with one column for each variable, and one row for each round:

| Round | `amount` | `current` | `best` |
| --- | --- | --- | --- |
| before | | 0 | 0 |
| 1 | 900 | 1 | 1 |
| 2 | 700 | 0 | 1 |
| 3 | 950 | 1 | 1 |
| 4 | 910 | 2 | 2 |
| 5 | 1000 | 3 | 3 |
| 6 | 300 | 0 | 3 |

This is called a **dry run**. In an interview, you have often no computer that runs your code, and this table is your test. Do it with a small example, and with one edge.

What you really want to know is why the loop is right, not only that it is right for one example. There is a tool for this: a sentence that is **true after each round**. Here: "`current` is the length of the streak that ends at the last day I have seen, and `best` is the longest streak in all days I have seen".

- **At the start** it is true: no days, both are 0.
- **If it is true before a round, it is true after it.** A good day makes the streak that ends here one longer, so `current` grows by 1. A bad day ends it, so `current` is 0. A new longest streak must end today, so comparing `best` with `current` is enough.
- **So it is also true at the end**, when all days have been seen.

Such a sentence is called a **loop invariant**. With it, you prove that a solution is right, and it also shows you what a line has to do. It must speak about **every** variable that the round uses, here also about `current`.

### When you are stuck

Everybody gets stuck. Good solvers have a list for it:

1. **Solve a smaller problem.** Only two days? Only values 0 and 1? Only whether it is possible, not how much?
2. **Take a larger example by hand,** and watch what you do.
3. **Imagine that the data was sorted.** Does it help?
4. **Go through the structures:** what if I had a set, a dictionary, a stack, a heap of the values so far?
5. **Turn the question around.** In place of "for each buying day, the best selling day", ask "for each selling day, the best buying day". In our problem, this was the whole trick.
6. **Begin at the end.** What does the last step look like? What must be known before it? An example: a row of letters doubles in each of 60 steps, and you want to know the letter at one place. The finished row fits into no computer. But the last step only asks: does the place lie in the first or in the second half, and where was this letter **before** the step? After 60 such questions you are at the beginning. ([Where does one element end up?](/programming/dsa/04-recursion/#where-does-one-element-end-up))
7. **Look at the limits again.** They tell you the cost of the wanted solution.
8. **Guess the answer** and ask whether you can **check** it easily. (Lesson 17)

After 25 minutes without progress, take one hint, not the solution. Then go on alone.

### How to practise, so that it stays

Reading a solution feels like learning. After three days, it is gone. What works:

- **Write down one line per problem:** the pattern, and the thought that opened it. "Best profit: for each day of selling, remember the cheapest day before it."
- **Repeat after 1 day, 1 week and 1 month,** from an empty file. If you need the solution again, begin again with one day.
- **Learn pattern by pattern first, mixed later.** In a lesson about stacks, you know that the answer is a stack. In an interview, nobody tells you. So lesson 46 mixes them.
- **Ten problems that you understand completely are worth more than a hundred that you have seen.**

## Worked example

**Problem: Longest run.** You get a list of whole numbers in any order. Return the length of the longest run of numbers without a gap that you can build from them. `[50, 4, 7, 6, 90, 5]` gives 4, because of 4, 5, 6, 7. Limit: 100,000 numbers and more. (On LeetCode: 128, Longest Consecutive Sequence. Medium.)

1. **Understand.** The positions do not matter, only which values exist. The output is a length.
2. **Example by hand.** I look at 4. Is there a 5? Yes. A 6? Yes. A 7? Yes. An 8? No. Length 4. I noticed two things: I ask "is there an x?" all the time, and I **began at 4**, not at 5 or 6.
3. **Edges.** An empty list gives 0. Equal values: `[1, 2, 2, 3]` gives 3, because 2 counts once. Negative numbers are possible.
4. **Simple solution.** For each number, count upwards while the next one is in the list. The search in the list is O(n), so in the worst case it is O(n³).

   A second idea: sort, then walk. Equal neighbours are skipped, a gap starts a new run. O(n log n). This is a good solution. Say it.

5. **Find the waste.** Question 1: I search again and again. So put all values into a set, and each question costs O(1). It is still O(n²) for `1, 2, 3, ..., n`: from 1, I count n steps, from 2, n-1 steps, and so on.

   What did I do by hand? I began only at the **start** of a run. How does a computer know that 4 is a start? **Because 3 is missing.**

6. **Words, then code.** "Put everything into a set. For each number whose predecessor is missing, count upwards."

   ```python title="longest_run.py"
   def longest_run(numbers):
       values = set(numbers)
       best = 0
       for x in values:
           if x - 1 in values:
               continue            # not the start of a run
           end = x
           while end + 1 in values:
               end += 1
           best = max(best, end - x + 1)
       return best

   print(longest_run([50, 4, 7, 6, 90, 5]))
   print(longest_run([]))
   ```

   ```text
   4
   0
   ```

7. **Check, and the cost.** There is a loop in a loop. Is it O(n²)? No. Count what the inner loop does **in total**: each value belongs to one run, and only the start of this run walks over it. So all inner loops together do at most n steps. Time O(n), memory O(n).

```algo
title Only 4, 50 and 90 are starts
array 50 4 7 6 90 5
step 50: is there a 49? No, so a run begins here. Is there a 51? No. Length 1. | mark blue 0
step 4: there is no 3, so it is a start. Then 5, 6 and 7 are there, and 8 is not. Length 4. | mark blue 1; green 2,3,5
step 7: there is a 6. So 7 is not a start. Skip it at once. | mark gray 2
step 6 and 5 are skipped for the same reason. 90 is a run of length 1. | mark gray 2,3,5; blue 4 | note longest_run = 4
```

The lesson of the cost: **count how often a line runs in total**, not how deeply it is nested. You will need this for two pointers, sliding windows and stacks.

## Demo lab

You solve a new problem, and write down all seven steps. Take a sheet of paper.

**Most wanted.** You get a list of orders, for example `["latte", "tea", "latte"]`. One drink makes up **more than half** of the list. Return it. The list is never empty. (On LeetCode: 169, Majority Element. Easy.)

1. Write steps 1 to 3 on paper. Which example has a trap?
2. Write down the simple solution and its cost.
3. Improve it with question 1 (remember in a dictionary), and with question 3 (sort). For the second one, ask: where in the sorted list must the most wanted drink **always** stand?
4. Test each with `python3 judge.py most_wanted`.
5. For experts: it works in O(n) time with O(1) memory. Think of a fight, in which two **different** drinks knock each other out.

<details>
<summary>Solutions</summary>

With a dictionary, O(n) time and O(n) memory:

```python title="most_wanted_count.py"
def most_wanted(orders):
    count = {}
    for drink in orders:
        count[drink] = count.get(drink, 0) + 1
        if count[drink] > len(orders) // 2:
            return drink
```

Sorted, equal drinks stand side by side. A block of more than half of the length always covers the middle. So the answer is one line, O(n log n):

```python title="most_wanted_sorted.py"
def most_wanted(orders):
    return sorted(orders)[len(orders) // 2]

print(most_wanted(["latte", "tea", "latte"]))
```

```text
latte
```

With O(1) memory:

```python title="most_wanted.py"
def most_wanted(orders):
    candidate, strength = None, 0
    for drink in orders:
        if strength == 0:
            candidate = drink
        strength += 1 if drink == candidate else -1
    return candidate
```

Read the line with `strength` as: add 1 if the drink is the candidate, otherwise add -1.

```algo
title The vote for tea, milk, latte, latte, latte
array tea milk latte latte latte
row candidate:
row strength:
step strength is 0, so tea becomes the candidate. | mark blue 0 | row candidate: tea | row strength: 1
step milk is different: strength falls to 0. Think of it as a pair that leaves the room: one tea, one milk. | mark red 0,1 | row candidate: tea | row strength: 0
step strength is 0, so latte becomes the candidate. | mark gray 0,1; green 2 | row candidate: latte | row strength: 1
step Two more. Nobody is left to remove them. | mark gray 0,1; green 2-4 | row candidate: latte | row strength: 3 | note latte
```

Why does the wrong candidate at the start do no harm? Each time `strength` falls, a **pair of two different drinks** leaves the room. At most one of the two is the most wanted one. So it loses at most one of every two that leave, and as it had more than half before, it has more than half of the rest, too. At the end, only it can be left. This is the **Boyer-Moore majority vote**. It is right only because the text guarantees a majority. Without this promise, you must count the candidate once more at the end.

</details>

## Exercises

**Recall**

1. Name the seven steps in order, without looking.
2. What is a dry run? What is a loop invariant?
3. Why is `[1, 2, 3]` a bad example?

**Apply**

4. Write in one sentence, without the story: "Mira wants to hang up lamps on a wire. Each lamp has a brightness. She takes any number of neighbouring lamps, and wants the brightest total."
5. Make a dry run of `best_profit` for `[4, 6, 1, 3]`, as a table.
6. Give the loop invariant of `best_day` from lesson 01.

**Troubleshoot**

7. For the beans, somebody writes `return max(prices) - min(prices)`. Find the smallest list for which it is wrong.
8. In `longest_run`, somebody leaves out the lines with `continue`. The answers stay right. What changes? Test it with the judge.
9. A candidate says after 30 seconds: "That is dynamic programming!", and begins to write. What would you ask?

**Design**

10. A problem is about a list with up to 100,000 values, and your simple solution looks at all pairs. Which of the five questions do you ask first, and why?
11. You have 45 minutes in an interview. Divide them over the seven steps.
12. Design your own practice plan for one week with 5 hours. How much of it is new, and how much is repeated?

<details>
<summary>Solutions</summary>

1. Understand, examples, edges and limits, simple solution, find the waste, write (words, then code), check.
2. Following the code by hand with a table of variables. A sentence that is true before and after each round of a loop.
3. It is sorted, short and regular. Wrong ideas work for it by accident.
4. The largest sum of a piece of a list, without gaps. (It is a famous problem, and comes in lesson 34.)
5. | Round | `price` | `cheapest` | `best` |
   | --- | --- | --- | --- |
   | before | | 4 | 0 |
   | 1 | 4 | 4 | 0 |
   | 2 | 6 | 4 | 2 |
   | 3 | 1 | 1 | 2 |
   | 4 | 3 | 1 | 2 |

6. "`best` is the first position of the largest value among the days that were looked at."
7. `[2, 1]`. It gives 1, but there is no profit. The most expensive day comes before the cheapest.
8. Each value counts its run from its own place. For 100,000 numbers in a row, this is n + (n-1) + ... steps, O(n²), and the judge says `Time limit exceeded`.
9. "Say in one sentence what the input and the output are." Then: "What is your simple solution, and what is calculated twice?" Naming a pattern without a reason is guessing.
10. "Do I search again and again?" It is the most frequent waste, and a set or dictionary repairs it with one line. Then "would sorting help?".
11. For example: understand, examples and limits 8, simple solution and better idea 12, words 3, code 12, check 7, questions 3. Lesson 45 goes through it.
12. There is no single right answer. A good plan has more repeating than new material after the second week, and short sessions on several days in place of one long one.

</details>

## Break-fix scenario

Time limit: 15 minutes. This solution of `longest_run` sorts the numbers and walks through them. Most tests pass:

```python title="broken.py"
def longest_run(numbers):
    numbers = sorted(numbers)
    best = current = 1
    for i in range(1, len(numbers)):
        if numbers[i] == numbers[i - 1] + 1:
            current += 1
        else:
            best = max(best, current)
            current = 1
    return best
```

Test it with `python3 judge.py longest_run broken/03.py`. **Do not repair it by trying.** For each failure, make a dry run with the smallest input that shows it, and say in one sentence what is missing. There are three mistakes.

<details>
<summary>Solution</summary>

1. **The last run is never counted.** `best` is updated only when a run is interrupted. In `[4, 5, 6]`, nothing interrupts it. Update `best` in each round, or once more after the loop. This is one of the most frequent mistakes of all.
2. **Equal values interrupt a run.** For `[1, 2, 2, 3]`, the second 2 lands in `else`. Skip equal neighbours: `if numbers[i] == numbers[i - 1]: continue`, or sort `set(numbers)`.
3. **An empty list gives 1.** Return 0 at the start if there are no numbers.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What comes directly after "understand" in the seven steps?
- Write code
+ Examples by hand
- Name the pattern
! By hand, you find the traps, and often the idea.

? Why do you name the simple solution, although it is too slow?
+ It proves that you understand the problem, and shows where the waste is
- The judge accepts it
- It is always needed as a part of the final solution
! And you have an answer if you find nothing better.

? In the slow solution, you search a list again and again. What is the usual repair?
- A second loop
+ A set or a dictionary
- Recursion
! You remember what you have seen, and each question costs one step.

? What is following your code by hand with a table of variables called? Type two words.
~ dry run
! In an interview, it is your test.

? For the prices `[8, 3, 9, 1, 2]`, type the best profit.
= 6
! Buy at 3, sell at 9. The cheapest day, 1, comes too late.

? What is a loop invariant?
- A loop that never ends
- A variable that never changes
+ A sentence that is true after each round
! With it, you can argue that the result at the end is right.

? A loop contains another one. Is it always O(n²)?
- Yes
+ No, count how often the inner line runs in total
- Only in Python
! In `longest_run`, all inner loops together do at most n steps.

? How does `longest_run` know that x is the start of a run?
+ `x - 1` is missing
- `x + 1` is missing
- x is the smallest value
! So each run is counted once only.

? You find the largest of n unsorted numbers. Can it be quicker than O(n)?
- Yes, with binary search
+ No, each number must be looked at
- Yes, with a set
! The one that you skip could be the largest.

? You are stuck for 25 minutes. What is the best next step?
- Read the full solution
- Go on for two more hours
+ Take one hint, and go on alone
! The part that you find yourself is the part that stays.
```

## Common mistakes

- **Naming a pattern before you understand the problem.** You then bend the problem until it fits.
- **An example that is too friendly.** Take one with equal values, and with the maximum before the minimum.
- **Not saying anything.** In an interview, a silent candidate looks stuck, even with a brilliant idea.
- **Forgetting the last group.** Runs, blocks and streaks that reach the end of the list need one more look after the loop.
- **Collecting solved problems like stamps.** What counts is what you can write again tomorrow.

## In production

- **Tickets are problem texts.** "The report is wrong" is a story. Input, expected output, one real example: with these three, half of all tickets solve themselves.
- **Design documents** follow the same order: the problem, examples, limits ("how many per second?"), the simple solution, why it is not enough, the better one, how it is tested.
- **An incident** is the same method under stress: say what is wrong, take one example request, ask how large the problem is, choose the simple repair first.

## The same idea in other languages

The method does not depend on a language. The tests do:

- **[Go](/programming/go/16-testing/):** table tests hold your examples and edges in one list.
- **[Python](/programming/python/18-testing/):** `pytest.mark.parametrize` does the same.
- **Any language:** libraries for property-based testing, such as Hypothesis for Python, invent the nasty small inputs for you.

## Oral questions

1. *How do you begin with a problem that you have never seen?* Strong answer: the steps in order, with questions to the interviewer, and an example with a trap. ([The basics first](#the-basics-first))
2. *You have an O(n²) solution. How do you look for a better one?* Strong answer: the five questions about waste, the limits, the least possible work. ([Five questions](#step-5-five-questions-that-find-the-waste))
3. *Why is `longest_run` linear, although it has nested loops?* Strong answer: each value is walked over by the start of its own run only, so n steps in total. ([Worked example](#worked-example))
4. *How do you prove that a loop is right?* Strong answer: an invariant, true at the start, kept by each round, and at the end it gives the result. ([Be the computer](#step-7-be-the-computer))
5. *What do you do when you are stuck in an interview?* Strong answer: say so, smaller problem, larger example, sorted?, turn the question around; keep talking. ([When you are stuck](#when-you-are-stuck))

## Cheat sheet

| Step | Result |
| --- | --- |
| 1 Understand | One sentence, questions answered |
| 2 Examples | Two solved by hand, one with a trap |
| 3 Edges, limits | List of nasty inputs, allowed cost |
| 4 Simple solution | Said aloud, with its cost |
| 5 Waste | Search again? Calculate again? Sort? Throw away? Same small problem? |
| 6 Write | Plan in words, good names |
| 7 Check | Dry run, edges, cost in time and memory |
| Best so far with a memory | `cheapest = min(cheapest, x)`, `best = max(best, x - cheapest)` |

## Primary sources

- [George Pólya, How to Solve It: the four phases of solving a problem](https://en.wikipedia.org/wiki/How_to_Solve_It)
- [Boyer and Moore, MJRTY: a fast majority vote algorithm](https://www.cs.utexas.edu/~moore/best-ideas/mjrty/index.html)
- [Hypothesis: property-based testing for Python](https://hypothesis.readthedocs.io/)

```next
You have a plan for problems that you have never seen, and you can find the wasted work in a slow solution.
On the next morning, Lena brings the answer to the beans, with a dry run on the back. The guest reads the back first. Her next napkin shows a drawing: a guest at a table who holds a napkin, on which there is a drawing of a guest at a table who holds a napkin.
/programming/dsa/04-recursion/ | Recursion
```
