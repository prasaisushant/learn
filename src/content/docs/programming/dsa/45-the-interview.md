---
title: The coding interview
description: 45 minutes, minute by minute. What is really judged, what to say aloud, how to use hints, what to do when you are stuck, and a complete interview to read along.
sidebar:
  label: The coding interview
  order: 45
---

*Tested with Python 3.14.6. Time: about 80 minutes with the lab.*

```story
Table 7. Two cups, a sheet of paper, a watch.
"Before we begin," says the woman whom everybody in the café has only ever called "the guest", "what do you think I am going to judge?"
"Whether I solve it," says Lena.
"That too. But for weeks I have been reading your napkins, and I have never looked first at whether the result is right." She turns the watch over. "I look at whether I would like to solve a difficult thing together with you on a Tuesday afternoon."
```

```guess
? Two candidates. A writes the perfect solution without a word. B thinks aloud, needs one hint, and finds the last mistake by testing. Who is usually judged better?
- A, the result counts
+ B
- Both the same
! The interviewer must write down reasons. From A, they only know the result, perhaps learnt by heart. From B, they have seen how somebody thinks, takes a hint, and tests. Silence is a frequent reason why good people are turned down.
```

## The basics first

### What is judged

Most companies judge four things, each on its own:

```cards
question | Solving problems | Do you ask? Do you compare ways? Do you know what they cost?
terminal | Coding | Is it clear, idiomatic, right? Do you know your language?
yes | Checking | Do you find your own mistakes before others do?
person | Communicating | Can one follow you? Do you listen to hints?
```

Only one of the four is "knows the algorithm". And all four can be practised.

### 45 minutes

| Minute | What | What the other person should hear |
| --- | --- | --- |
| 0 to 5 | Introduction | two sentences about you |
| 5 to 10 | **Understand:** say it in your own words, ask, write down examples | "So the input is ... May it be empty?" |
| 10 to 15 | **Plan:** simple solution and its cost, then a better one | "All pairs would be n². The waste is ..." |
| 15 to 17 | **Agree** | "I would take two fingers, O(n + m). Shall I write it?" |
| 17 to 32 | **Write**, and talk while doing so | "This loop moves the one that ends first." |
| 32 to 38 | **Check:** follow an example, edge cases, cost | "With an empty list, we get here ..." |
| 38 to 45 | Follow-up question, your questions | "With 1,000 calendars, I would ..." |

Two things surprise nearly everybody: **you should not write any code in the first fifteen minutes.** And **testing has its own place**, it is not "if there is time left".

### Seven sentences that always help

- "Let me say it in my own words, to see whether I have understood it."
- "May the input be empty? Can there be equal values? How large can it get?"
- "A simple solution would be ... It costs ... I think we can do better."
- "The waste is that we calculate ... again and again."
- "Before I write: is this the direction you want?"
- "I will use a helper function here, and write it afterwards."
- "Let me go through it with an example, before I say that it is finished."

:::tip[First visit?]
Read the complete interview below, best of all aloud. Then do one yourself: a problem that you do not know, a watch, and your telephone recording you. Listening to it is unpleasant, and teaches more than ten further problems.
:::

## Why this matters

An interview is an artificial situation. Nobody at work writes a function in 20 minutes on a whiteboard while somebody watches. Complaining about it is justified, and does not help. What helps is knowing that it is a **skill of its own**. People who solve every problem at home fail there, because they have never practised talking and thinking at the same time.

And the core is not artificial at all: understanding before building, comparing two ways, saying what you are doing, checking your own work. Whoever does this in a review, or in the middle of an incident at night, is worth a lot to any team.

## Objectives

After this page you can:

- divide 45 minutes sensibly, and notice when you fall behind
- ask good questions, and make assumptions explicit
- think aloud without disturbing yourself
- use a hint, and get out of a dead end
- test your code without a computer
- answer follow-up questions, and ask good ones yourself

## Prerequisites

- [How to solve a problem](/programming/dsa/03-solving-method/) and [Find the right pattern](/programming/dsa/44-pattern-finder/)
- [Intervals](/programming/dsa/19-sorting-to-solve/), for the example

## Mental model

```mermaid
flowchart TB
  A["understand"] --> B["plan"] --> C["agree"] --> D["write"] --> E["check"] --> F["go further"]
  B -->|"hint, or an edge case"| A
  E -->|"mistake found"| D
```

Imagine that you are the pilot, and the other person sits beside you with a map. They want you to arrive. But they can only help if they know where you believe you are.

## In depth

### Which questions are worth it?

Only ask what changes the solution:

| Ask | Because |
| --- | --- |
| Size of the input? | It decides about the allowed cost |
| Empty? One element? | Edge cases |
| Equal values? Negative ones? | Sliding window, "strictly" or not |
| Sorted? | Saves n log n, or needs it |
| What if there is no solution? | -1, empty list, error |
| May I change the input? | Memory |
| Which one, if there are several? | Any of them, or the first |

Do not ask what you can decide yourself: "I assume that both lists are sorted, I will write that down. Correct me if it is not so." An assumption that has been said aloud is nearly as good as a question.

### Thinking aloud

Do not describe **what** you type ("now a for loop"), but **why** ("I go from the right, because then I already know all smaller ones"). If you need silence, say so: "Let me think for a minute." This is completely normal. But after two minutes, let the other person know where you are, even if it is "I am trying to understand why sorting does not help".

### Writing so that others can read it

- Names that say something: `begin`, `end`, `seen`. Not `x1`, `tmp2`.
- First the framework, and the difficult part as a function whose name says what it does.
- Leave space between the lines on a whiteboard. In an editor without running code: brackets and indentation with care.
- Do not repair things in passing. If you see a mistake, say it, correct it, and go on.

### Testing without a computer

1. **Read the code**, not your memory of it. Line by line, as if somebody else had written it.
2. **A small example** with a table of the variables (lesson 03). Small means 3 or 4 elements.
3. **Edges:** empty, one element, all equal, no solution, and the end of the loops.
4. Look at these places first: `<` or `<=`, the last round of a loop, what is returned at the end, an index that is one too large.

Finding your own mistake is not a minus. It is one of the four things on the list.

### When you are stuck

Do not fall silent. In this order:

1. Say what you know, and **where** it does not go on.
2. Take a smaller example, or a simpler version of the problem.
3. Go through the structures aloud: "With a hash table, I could ... With sorting ..."
4. Offer the simple solution: "I would write the n² version first, and then improve it." A slow one that works beats a quick one that is not finished.
5. Ask openly: "I am hesitating between two ways. Is one of them the right direction?"

**Hints are a gift.** If the interviewer asks "What if the list was sorted?", this is not a question, but a signpost. Stop, take it up, think it through aloud. Whoever defends their own idea against a hint loses twice.

### After the solution

Follow-up questions show how far you can see. Typical ones: "What if the data does not fit into memory?" (streams, external sorting, distributing by hash.) "What if it is asked a million times?" (Calculate beforehand, index.) "What if several do it at the same time?" (Locks, copies.) "How would you test it?" Answer in two or three sentences, and offer to go deeper.

Your own questions at the end: "What does a normal week look like in the team?" "What was the last thing that went wrong, and what did you change afterwards?" "What will the first task be?"

### If an AI is allowed, or forbidden

Some companies let you work with an assistant, and then judge whether you **check** its suggestions. Others forbid it. Ask beforehand. Secretly using one is fraud, and interviewers notice it: the answer is smooth, and the follow-up question "Why this line?" stays open.

## Worked example

A complete interview. Read it as a play, and note where Lena asks, decides, and checks.

**The problem:** *"Two people want to meet. Given are the free times of each, and a duration. Find the earliest time at which both can."* (On LeetCode: 1229, Meeting Scheduler. Medium.)

**Lena (understand):** "So I get two lists with pieces of time, and a length. I look for the earliest beginning, such that both are free for the whole length. Are the lists sorted?"

**Guest:** "Assume that they are."

**Lena:** "Can the pieces of one person overlap?" **Guest:** "No." **Lena:** "And if there is none?" **Guest:** "What would you suggest?" **Lena:** "An empty list. Is it all right if they are free exactly as long as needed?" **Guest:** "Yes."

**Lena (example):** "Mira: 10 to 50, and 60 to 120. I: 0 to 15, and 60 to 70. Length 8. Common are 10 to 15, that is only 5. And 60 to 70, that is 10. So 60 to 68."

**Lena (plan):** "The simple way is to compare each piece with each. n times m. The common part of two pieces goes from the **larger** beginning to the **smaller** end. If it is long enough, I am finished. The waste: my piece from 0 to 15 is compared with all of Mira's, although everything after 15 cannot fit any more. So if one piece ends **earlier**, I will never need it again. I go through both lists with one finger each, and always move the one whose piece ends earlier. n + m."

**Guest:** "Why the one that ends earlier, and not the one that begins earlier?"

**Lena:** "Because all others in the other list begin even later. Whoever ends first has no chance with them. The other one still has."

**Lena (agree):** "Shall I write it?" **Guest:** "Please."

```algo
title Two fingers over two calendars, length 8
grid 10–50 60–120 140–210 / 0–15 60–70 _
cols 0 1 2
names mira lena
step Common: 10 to 15. That is 5, too short. Lena's piece ends first: go on there. | mark blue 0:0; orange 1:0
step 10 to 50 and 60 to 70: nothing in common. Mira's piece ends first. | mark orange 0:0; blue 1:1
step 60 to 120 and 60 to 70: 10 in common, that is enough. | mark green 0:1,1:1 | note 60 to 68
```

```python title="common_gap.py"
def common_gap(a, b, length):
    i = j = 0
    while i < len(a) and j < len(b):
        begin = max(a[i][0], b[j][0])
        end = min(a[i][1], b[j][1])
        if end - begin >= length:
            return [begin, begin + length]
        if a[i][1] < b[j][1]:                # whoever ends first is finished
            i += 1
        else:
            j += 1
    return []

print(common_gap([[10, 50], [60, 120], [140, 210]], [[0, 15], [60, 70]], 8))
```

```text
[60, 68]
```

**Lena (check):** "I follow the example. i = 0, j = 0: begin 10, end 15, 5 is less than 8. 50 < 15 is not true, so j = 1. Begin 60, end 50: minus 10, not enough. 50 < 70, i = 1. Begin 60, end 70: 10, enough. Right. Empty list: the loop never runs, empty result. If both end at the same time, it does not matter who moves on, because the other one also has nothing more to give." She hesitates. "Is that true? Yes: everything that comes next begins later than this end."

**Lena (cost):** "Each round moves one finger. So n + m, and no additional memory."

**Guest (further):** "Now there are not two people, but a whole company. When is nobody busy?"

**Lena:** "Then I am given appointments instead of free times?" **Guest:** "Yes." (On LeetCode: 759, Employee Free Time. Hard.)

**Lena:** "It does not matter **whose** appointment it is. So I throw all of them into one list, sort by beginning, and walk along. I remember the latest end so far. If the next one begins later than that, there is a gap. n log n with n appointments. And since each calendar is sorted already, one could also merge with a heap: n log k."

```python title="all_free.py"
def all_free(calendars):
    busy = sorted(piece for calendar in calendars for piece in calendar)
    gaps = []
    if not busy:
        return gaps
    end = busy[0][1]
    for begin, stop in busy:
        if begin > end:
            gaps.append([end, begin])
        end = max(end, stop)
    return gaps

print(all_free([[[1, 3], [6, 7]], [[2, 4]], [[2, 5], [9, 12]]]))
```

```text
[[5, 6], [7, 9]]
```

```algo
title All appointments, sorted by beginning
grid x x _ _ _ _ _ _ _ _ _ / _ x x _ _ _ _ _ _ _ _ / _ x x x _ _ _ _ _ _ _ / _ _ _ _ _ x _ _ _ _ _ / _ _ _ _ _ _ _ _ x x x
cols 1 2 3 4 5 6 7 8 9 10 11
names 1-3 2-4 2-5 6-7 9-12
step 1 to 3: the latest end so far is 3. | mark blue 0:0,0:1 | row end: 3
step 2 to 4 and 2 to 5 begin before the end. No gap, and the end moves to 5. | mark blue 1:1,1:2,2:1-2:3 | row end: 5
step 6 to 7 begins after 5: a gap from 5 to 6. | mark blue 3:5; green 0:4,1:4,2:4,3:4,4:4 | row end: 7
step 9 to 12 begins after 7: a gap from 7 to 9. | mark blue 4:8-4:10; green 0:6,1:6,2:6,3:6,4:6,0:7,1:7,2:7,3:7,4:7 | row end: 12 | note [5, 6] and [7, 9]
```

**Lena (check):** "What if an appointment lies completely inside another one? `[1, 10]` and `[2, 3]`: the end is 10, and then comes a 3. If I simply took the new end, I would report a gap from 3 on, although somebody is busy until 10. So `max`. And all empty: I return at once, because `busy[0]` would fail."

The guest looks at the watch. 41 minutes. She writes one last line in her notebook, tears out the page, and gives it to Lena. It says: *"Asks. Decides. Checks. When can she start?"*

Mira, behind the counter, has been polishing the same glass for 41 minutes.

## Demo lab

1. Take a problem from the [list of lesson 46](/programming/dsa/46-mixed-practice/) that you have not seen. 35 minutes, watch, talk aloud, no running code until minute 30.
2. Judge yourself with the table below, honestly, before you look at the solution.
3. Repeat it with a person who does not know the solution. They only have to ask "Why?"

| | 1 point | 2 points | 3 points |
| --- | --- | --- | --- |
| Understanding | began at once | asked something | examples and edges before the plan |
| Plan | one idea | simple way with its cost | compared two, gave a reason |
| Code | does not run | small mistakes | right and readable |
| Checking | none | one example | example, edges, cost |
| Talking | silent | partly | one could follow all the time |

12 points or more, three times in a row: you are ready.

## Exercises

**Recall**

1. Which four things are judged?
2. What should have happened by minute 15?
3. What are the first two steps when you are stuck?

**Apply**

4. **Medium: Two calendars.** Write it without looking: `python3 judge.py common_gap`.
5. **Hard: A whole company.** `python3 judge.py all_free`.
6. Write down the questions you would ask: "Write a function that finds the most frequent word in a text."

**Troubleshoot**

7. A candidate has been silent for four minutes. You are the interviewer. What do you say? And what should the candidate have said?
8. After 25 minutes you notice that your way is wrong. What do you do?
9. The interviewer says: "Are you sure about this line?" What do you do?

**Design**

10. You have four weeks, one hour a day. How do you divide it up?
11. You conduct interviews yourself. How do you make sure that two interviewers judge the same candidate in the same way?
12. A problem is known to you, down to the last line. What do you say?

<details>
<summary>Solutions</summary>

1. Solving problems, coding, checking, communicating.
2. Understood, with examples and edge cases, a simple solution and its cost said, a better way proposed.
3. Say where it does not go on. Take a smaller example.
4. See [Worked example](#worked-example).
5. See the second part of the example.
6. What is a word (hyphens, apostrophes)? Upper and lower case? What if several are equally frequent? Empty text? How large, does it fit into memory? Everything else, you can decide yourself and say so.
7. "Where are you at the moment?" or "What are you hesitating between?" The candidate: "I need a minute, I am considering whether sorting helps."
8. Say it calmly: "I see that this fails with ..., because ... I would go back to ..." Keep what is still usable. If time is short, make the simple solution complete, and describe the better one.
9. Do not change it at once, and do not defend it. Go through it with an example, aloud. Sometimes there is a mistake, sometimes they want to hear the reason.
10. Weeks 1 and 2: one pattern a day, two problems each, repeat those of yesterday. Week 3: mixed ones, with a watch. Week 4: four complete interviews with other people, and only repeat what went wrong there. (Repeating after 1 day and 1 week, see lesson 03.)
11. The same problem, a table with descriptions of each level as above, notes with quotations instead of impressions, and each one judges alone before they talk to each other.
12. "I know this one." It is honest, and it is noticed anyway. Either there is another one, or you show it as an explanation, and the follow-up questions become harder.

</details>

## Break-fix scenario

Time limit: 8 minutes, without running it. Then test. Lena's first version, on the back of a napkin. For the example, it returns the right answer.

```python title="broken.py"
def common_gap(a, b, length):
    i = j = 0
    while i < len(a) and j < len(b):
        begin = max(a[i][0], b[j][0])
        end = min(a[i][1], b[j][1])
        if end - begin >= length:
            return [begin, begin + length]
        if a[i][0] < b[j][0]:
            i += 1
        else:
            j += 1
    return []
```

Test it with `python3 judge.py common_gap broken/45.py`. Find an example with at most two pieces per person for which it fails, before you look.

<details>
<summary>Solution</summary>

It moves the one that **begins** earlier. A long piece that began early is thrown away, although it could still fit with later ones: a = `[[0, 100]]`, b = `[[1, 2], [50, 90]]`, length 10. First common part: 1 to 2, too short. a began earlier, so it is dropped, and nothing is left. Right would be 50 to 60.

`if a[i][1] < b[j][1]`. The interviewer had asked exactly this: "Why the one that ends earlier?" Such questions are seldom an accident.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? When do you write the first line of code?
- After one minute
+ After understanding, plan and agreement, around minute 15
- After 30 minutes

? You do not find the quick solution. What is best?
- To say nothing until it comes
+ To offer the simple one with its cost, and to improve it from there
- To give up

? What is a good question at the beginning?
- "Is this difficult?"
+ "May the list be empty, and how large can it be?"
- "Which language do you like?"

? The interviewer asks: "What would change if the list was sorted?" That is most likely ...
+ a hint
- a trap
- small talk

? What do you say while writing?
- Each character
+ The reasons for the decisions
- Nothing

? You find a mistake in your own code. What does this mean for the judgement?
+ Usually something good: checking is part of it
- It is over
- One should hide it

? Two pieces 10 to 50 and 40 to 90. How long is the common part? Type the number.
= 10

? Which finger moves on when comparing two calendars?
- The one whose piece begins first
+ The one whose piece ends first
- Always both

? How do you test without a computer?
- By looking at it again briefly
+ With a small example and a table of the variables, then the edges
- Not at all

? You already know the problem. What do you do?
+ Say so
- Act as if you were thinking
- Leave
```

## Common mistakes

- **Beginning at once.** The most frequent one, and the most expensive.
- **Silence.**
- **Defending an idea against a hint.**
- **No time for checking.** Set yourself a mark at minute 32.
- **Apologising.** "I am so bad at this" helps nobody. Say what you are doing next.
- **Only solving problems alone** and never practising aloud.

## In production

- The same order fits every larger task: understand, plan with alternatives, agree, build, check. "Agree" is called a design document there.
- **Reviews:** "Why the one that ends earlier?" is a better comment than "I would do it differently".
- **Incidents:** thinking aloud in the shared channel ("I am looking at the queue, because ...") saves others from asking, and finds mistakes earlier.

## The same idea in other languages

Take the language in which you are **quickest and safest**, unless the job says otherwise. For most people, this is Python: short, with heap, dictionary and sorting built in. In [Go](/programming/go/) or [Rust](/programming/rust/), you should have prepared a heap and a queue, since they take more lines there. Know the costs of the built-in functions of your language. `x in list` in a loop is a popular follow-up question.

## Oral questions

1. *Tell me about a problem that you solved.* Strong answer: situation, your part, two alternatives, result, what you would do differently. ([What is judged](#what-is-judged))
2. *How do you divide up 45 minutes?* Strong answer: understand, plan, agree, write, check, with times. ([45 minutes](#45-minutes))
3. *What do you do when you do not get any further?* Strong answer: say where, smaller example, structures, simple solution, ask. ([When you are stuck](#when-you-are-stuck))
4. *How do you know that your code is right?* Strong answer: invariant, dry run, edges, comparing with a slow solution. ([Testing without a computer](#testing-without-a-computer))
5. *Do you have questions for us?* Strong answer: yes, two real ones about work and team. ([After the solution](#after-the-solution))

## Cheat sheet

| Phase | Remember |
| --- | --- |
| Understand | own words, input, output, edges, size |
| Example | 5 elements, one trap |
| Plan | simple + cost, name the waste, better + cost |
| Agree | "Shall I write it?" |
| Write | framework first, good names, say reasons |
| Check | read, dry run, edges, cost |
| Stuck | say where, smaller, structures, simple one, ask |
| Hint | stop, take it up |
| At the end | two questions of your own |

## Primary sources

- [Tech Interview Handbook: coding interview rubrics](https://www.techinterviewhandbook.org/coding-interview-rubrics/)
- [Google: how we hire](https://www.google.com/about/careers/applications/how-we-hire/)
- [interviewing.io](https://interviewing.io/), recorded interviews to listen to

```next
You know what the other person writes down while you are thinking.
"One question," says Lena at the door. "Why did you leave the napkins here, and not simply put an advertisement in the paper?" The Head of Hiring laughs. "Because then you would have practised for me. And not for yourself." She takes one last sheet out of her bag. "Ten problems. No titles. This time, there is nobody at table 7."
/programming/dsa/46-mixed-practice/ | Mixed practice
```
