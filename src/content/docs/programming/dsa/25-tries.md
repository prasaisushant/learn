---
title: Tries
description: A tree of letters in which words share their beginnings. Completing, patterns with gaps, routing by the longest beginning, and searching many words at once.
sidebar:
  label: Tries
  order: 25
---

*Tested with Python 3.14.6. Time: about 70 minutes with the lab.*

```story
On the napkin stands a t. Below it an e and an o. Below the e an a, and below the a an m.
"tea," Lena reads down. "team. And over there ... toast." Each word is a way.
"5,000 articles," says the guest, "and how many letters can an article begin with? Twenty-six. After the first letter, most of them are out. After the third, nearly all."
"So it does not matter how many articles there are?" asks Lena. "Only how long the word is?"
```

```guess
? A dictionary (hash table) finds "tea" in one step. What can it **not** do quickly?
- Find "team"
+ Find all words that begin with "te"
- Store 5,000 words
! The hash of "te" has nothing to do with the hash of "tea". So a hash table must look at all words. A trie simply goes down to t, e, and everything below it is the answer.
```

## The basics first

### Words as ways

A **trie** (pronounced "try") is a tree in which each link carries a letter. A word is the way from the top down. Words with the same beginning share the way:

```algo
title tea, team, ten, to
node s 50,0 "."
node t 50,1 "t"
node e 28,2 "e"
node o 75,2 "o"
node a 12,3 "a"
node n 45,3 "n"
node m 12,4 "m"
link s t
link t e
link t o
link e a
link e n
link a m
step Add "tea": t, e, a. At the a, a mark: here a word ends. | mark blue t,e,a | label a=end
step Add "team": t, e and a are there already. Only the m is new. | mark blue t,e,a; green m | label m=end
step Add "ten" and "to". Each word uses as much of the old way as possible. | mark green n,o | label n=end | label o=end
step Is "te" a word? The way exists, but at the e there is no mark. So no. But something begins with "te". | mark orange t,e
```

**Two questions, two answers:** "Is there a way?" (a beginning), and "Is there a mark at its end?" (a whole word). Whoever forgets the mark can't tell "te" from "tea".

### In Python: dictionaries in dictionaries

A node needs to know: which letters go on from here, and where to? That is a dictionary. So the simplest trie is a dictionary full of dictionaries:

```python title="Trie.py"
class Trie:
    def __init__(self):
        self.root = {}

    def add(self, word):
        node = self.root
        for c in word:
            node = node.setdefault(c, {})
        node["end"] = True

    def walk(self, text):
        node = self.root
        for c in text:
            if c not in node:
                return None
            node = node[c]
        return node

    def has(self, word):
        node = self.walk(word)
        return node is not None and "end" in node

    def begins(self, start):
        return self.walk(start) is not None

if __name__ == "__main__":
    t = Trie()
    for word in ("tea", "team", "to"):
        t.add(word)
    print(t.has("tea"), t.has("te"), t.begins("te"))
    print(t.root)
```

```text
True False True
{'t': {'e': {'a': {'end': True, 'm': {'end': True}}}, 'o': {'end': True}}}
```

(On LeetCode: 208, Implement Trie. Medium.)

- `node.setdefault(c, {})` returns the value for `c`. If there is none, it first puts in a new empty dictionary. So the way is built while walking.
- `"end"` can't be confused with a letter, because it has three.

**Cost:** each action takes as many steps as the word has letters. The number of stored words does not matter.

:::tip[First visit?]
Learn to build the trie above from memory: that is the most frequent problem. Then read "Completing". The search in the table of letters is hard. Take it after lesson 27, if you like.
:::

## Why this matters

Each packet that crosses the internet must be sent on, billions of times per second. The router has a table with about a million entries: "addresses that begin with 10110... go there, those that begin with 1011000... go there". Several fit, and the **longest** one counts. A hash table can't do that, and looking through all of them is far too slow.

The answer is a trie over the bits of the address. The [networking course](/networking/) describes the rule, "longest prefix match". Here you build it, in twelve lines.

## Objectives

After this page you can:

- build a trie, and tell beginnings from words
- propose words while somebody types
- search with gaps (`t.a`)
- find the longest fitting beginning
- search thousands of words in a table of letters at once
- say when a sorted list or a dictionary is better

## Prerequisites

- [Hash tables](/programming/dsa/06-hash-tables/)
- [Binary trees](/programming/dsa/20-binary-trees/): walking down
- [Recursion](/programming/dsa/04-recursion/)

## Mental model

```mermaid
flowchart LR
  H["Hash table: the key is one piece"] --> E["exact answers"]
  T["Trie: the key is a way, letter by letter"] --> P["beginnings, gaps, longest match"]
```

A trie is a **decision after each letter**. After three letters, everything that begins differently is out of the game.

**How you recognise it:** "begins with", "prefix", "complete", "many words at once in one text", "longest fitting beginning".

## In depth

### Completing

> After each letter, propose the three first words in the alphabet that begin with what was typed. (On LeetCode: 1268, Search Suggestions System. Medium.)

With a trie, you would store up to three words in each node: sort the words first, then add them, and each node keeps the first three that pass through it. Then the answer is there at once:

```python title="complete.py"
def complete(words, typed):
    root = {"words": []}
    for word in sorted(words):
        node = root
        for c in word:
            node = node.setdefault(c, {"words": []})
            if len(node["words"]) < 3:
                node["words"].append(word)

    result = []
    node = root
    for c in typed:
        node = node.get(c, {"words": []})
        result.append(node["words"])
    return result

print(complete(["tea", "team", "toast", "tart", "ten"], "tea"))
```

```text
[['tart', 'tea', 'team'], ['tea', 'team', 'ten'], ['tea', 'team']]
```

**Store in the nodes what you will be asked for.** Not only an end mark, but the best three, the number of words below, or the most frequent search. That is how search engines can answer after each key press.

An honest comparison: a **sorted list with binary search** solves this one, too. All words with "te" stand side by side, and `bisect_left(words, "te")` finds the first one. From there, go on as long as the word begins with "te" (here at most three steps). For a fixed list of words, this is simpler and smaller. In an interview, name both.

### With gaps

> `find("t.a")`: the dot stands for any letter. (On LeetCode: 211, Design Add and Search Words Data Structure. Medium.)

A normal letter leads one way down. A dot leads down **all** ways. That is recursion: "does the rest of the pattern fit from here on?"

```python title="WordBook.py"
class WordBook:
    def __init__(self):
        self.root = {}

    def add(self, word):
        node = self.root
        for c in word:
            node = node.setdefault(c, {})
        node["end"] = {}

    def find(self, pattern):
        def fits(node, i):
            if i == len(pattern):
                return "end" in node
            if pattern[i] != ".":
                return pattern[i] in node and fits(node[pattern[i]], i + 1)
            return any(fits(child, i + 1) for c, child in node.items() if c != "end")

        return fits(self.root, 0)

if __name__ == "__main__":
    book = WordBook()
    book.add("tea")
    book.add("milk")
    print(book.find("t.a"), book.find(".."), book.find("mil."))
```

```text
True False True
```

`any(...)` is True as soon as one of the ways fits. The more dots at the beginning, the more ways: in the worst case, everything is looked through. A dot at the end costs hardly anything.

### The longest beginning

> Rules: `""` → internet, `"10"` → office, `"1011"` → lab. Where does `10110001` go? To the lab: the longest fitting beginning counts.

Walk down as long as there is a way, and remember the **last** rule that you passed:

```python title="route.py"
def route(rules, address):
    root = {}
    for start, name in rules.items():
        node = root
        for bit in start:
            node = node.setdefault(bit, {})
        node["name"] = name

    node, best = root, root.get("name")
    for bit in address:
        if bit not in node:
            break
        node = node[bit]
        best = node.get("name", best)
    return best

rules = {"": "internet", "10": "office", "1011": "lab"}
print(route(rules, "10110001"), route(rules, "10010001"), route(rules, "01010101"))
```

```text
lab office internet
```

`node.get("name", best)` returns the name if there is one here, otherwise the old one. The empty beginning `""` is the default route: it fits everything.

The same thing decides in a web server which part of the program answers `/api/users/7`: the parts of the path between the slashes take the place of the letters.

### Many words at once in a table of letters

> A table of letters. Which of these words can be read by going from neighbour to neighbour? No cell twice in one word. (On LeetCode: 212, Word Search II. Hard.)

**One word** (LeetCode 79): begin at each cell with its first letter. From there, try each neighbour with the next letter, and so on. Mark the cells on your way, so that you don't use them twice. When you go back, remove the mark:

```python title="one_word.py"
def one_word(grid, word):
    def walk(r, c, k):                             # can word[k:] begin at (r, c)?
        if not (0 <= r < len(grid) and 0 <= c < len(grid[0])) or grid[r][c] != word[k]:
            return False
        if k == len(word) - 1:
            return True
        grid[r][c] = "#"                           # used on this way
        found = (walk(r + 1, c, k + 1) or walk(r - 1, c, k + 1)
                 or walk(r, c + 1, k + 1) or walk(r, c - 1, k + 1))
        grid[r][c] = word[k]                       # free again
        return found
    return any(walk(r, c, 0) for r in range(len(grid)) for c in range(len(grid[0])))

table = [["t", "e", "a"], ["o", "n", "m"], ["x", "x", "s"]]
print(one_word(table, "team"), one_word(table, "tee"))
```

```text
True False
```

`tee` is not there: the only e would be used twice. If "mark, try, unmark" is still hard, read on and come back after lesson 32, which is all about it.

**Thousands of words:** searching each one alone repeats the same ways again and again: "tea", "team", "teas" all begin with the same steps. So put all words into a trie, and walk through table and trie **at the same time**. If the trie has no way on, stop: no word at all goes on like this.

```algo
title t e a m, in the table and in the trie at once
grid t e a / o n m / x x s
step Begin at t. The trie has words with t. | mark blue 0:0
step The neighbours are e and o. The trie knows both, because of "tea" and "toe". First the e. | mark blue 0:0,0:1
step From e: a and n. The trie knows both. First a: "tea" has an end mark. Found! | mark green 0:0-0:2
step From a down to m: "team" has an end mark. Found! | mark green 0:0-0:2,1:2
step Below "team" the trie has nothing. Go back to e, and take the n: "ten". Found! | mark green 0:0,0:1,1:1
step Go back to t, and take the o. The trie wants an e now, but there is none beside the o. "toe" cannot be read. | mark orange 0:0,1:0 | note tea, team, ten
```

```python title="find_words.py"
def find_words(grid, words):
    root = {}
    for word in words:
        node = root
        for c in word:
            node = node.setdefault(c, {})
        node["word"] = word

    found = []
    def walk(r, c, node):
        letter = grid[r][c]
        if letter not in node:
            return
        child = node[letter]
        if "word" in child:
            found.append(child.pop("word"))          # each word only once
        grid[r][c] = "#"                             # used on this way
        for r2, c2 in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= r2 < len(grid) and 0 <= c2 < len(grid[0]):
                walk(r2, c2, child)
        grid[r][c] = letter                          # free again
        if not child:
            del node[letter]                         # nothing left to find here

    for r in range(len(grid)):
        for c in range(len(grid[0])):
            walk(r, c, root)
    return sorted(found)

table = [["t", "e", "a"], ["o", "n", "m"], ["x", "x", "s"]]
print(find_words(table, ["tea", "ten", "team", "toe", "mat"]))
```

```text
['tea', 'team', 'ten']
```

Two details make it quick:

- `child.pop("word")` returns the word **and** removes it. So it is not found a second time.
- `del node[letter]`: if nothing is left below, the branch is cut off. The trie shrinks while you search.

"Mark, try, unmark" is called **backtracking**. Lesson 32 is all about it.

### Three variations

- **"Ends with ..."** in place of "begins with": put all words in **turned round**. For questions about both ends ("begins with `ap` **and** ends with `le`"), put both into one key: store `apple` as `e#apple`, `le#apple`, `ple#apple` and so on, each ending in front of the whole word. Then the question is a simple beginning: `le#ap`. (LeetCode 745.)
- **How many?** Keep two numbers in each node: how many words go **through** it, and how many **end** in it. "How many words begin with te?" is then one look. Deleting a word goes along its way and subtracts 1 everywhere. Nodes at 0 can be cut off. (LeetCode 1804.)
- **"... but only among the numbers up to m"** (LeetCode 1707, Maximum XOR With an Element From Array. Hard.): if all questions are known beforehand, sort them by m. Before answering each one, put in all numbers up to its m. Then the trie contains exactly the permitted ones. (What XOR is, and how a trie of bits finds the largest one, comes in [lesson 38](/programming/dsa/38-bits/). Here, only the order of the questions matters.) You know this trick as [answering offline](/programming/dsa/19-sorting-to-solve/#how-many-rooms). If the questions come one by one, put in all numbers beforehand, and store in each node the **smallest** number below it. Then a branch may be entered only if this number is at most m.

### What it costs

| | Dictionary or set | Sorted list | Trie |
| --- | --- | --- | --- |
| Exact word | **O(L)** | O(L log n) | O(L) |
| All with a beginning | O(n) | **O(L log n)** + hits | O(L) + hits |
| Longest beginning of a text | O(L) attempts | difficult | **O(L)** |
| Pattern with gaps | O(n) | O(n) | often few ways |
| Memory | small | smallest | **large** |

L is the length of the word, n the number of words. (A dictionary must read the whole word to calculate its hash, so O(L) as well.)

The memory is the price: in Python, each letter can become a dictionary of its own, with 64 bytes and more. To save, ways without branches are put together into one link: "te" → "am breakfast". This is called a **radix tree** or compressed trie. Linux and many web servers use it. For addresses of 32 bits, there is a second way to be quicker: take 8 bits per step. Then a node has 256 children, and 4 steps are enough in place of 32. This costs memory.

## Worked example

**Problem: Shorten words.** A list of roots, such as `["cat", "bat", "rat"]`, and a sentence. Replace each word by the shortest root with which it begins. `"the cattle was rattled by the battery"` becomes `"the cat was rat by the bat"`. (On LeetCode: 648, Replace Words. Medium.)

1. **Signal:** "begins with", for many words against many roots.
2. **First idea:** each word against each root: words × roots × length.
3. **Trie of the roots.** For each word, walk down. At the **first** end mark, stop: that is the shortest root. If there is no way on, keep the word.
4. **What is different from routing?** There, the **last** mark counted. Here, the first one does.

```python title="replace_words.py"
def replace_words(roots, sentence):
    trie = {}
    for root in roots:
        node = trie
        for c in root:
            node = node.setdefault(c, {})
        node["end"] = root

    def replace(word):
        node = trie
        for c in word:
            if c not in node:
                return word
            node = node[c]
            if "end" in node:
                return node["end"]
        return word

    return " ".join(replace(word) for word in sentence.split())

print(replace_words(["cat", "bat", "rat"], "the cattle was rattled by the battery"))
```

```text
the cat was rat by the bat
```

5. **Alternative:** put the roots into a set, and look up `word[:1]`, `word[:2]`, `word[:3]`, ... Simpler, and for short words just as good. Say this in an interview: "A set with all beginnings would do, but the trie stops as soon as no root fits any more."

## Demo lab

1. Solve `Trie` and `WordBook` with the judge.
2. Build a small completer for the names of your commands: read all file names in `/usr/bin` with `os.listdir`, and print the first five for a given beginning.
3. How much memory does a trie of these names need, compared with the list? Count the dictionaries.

<details>
<summary>Solution for steps 2 and 3</summary>

```python title="commands.py" norun
import os
import sys

root, nodes = {}, 1
for name in sorted(os.listdir("/usr/bin")):
    node = root
    for c in name:
        if c not in node:
            node[c] = {}
            nodes += 1
        node = node[c]
    node["end"] = name

def below(node):
    if "end" in node:
        yield node["end"]
    for c, child in node.items():
        if c != "end":
            yield from below(child)

node = root
for c in sys.argv[1]:
    node = node.get(c, {})
print(list(below(node))[:5])
print(nodes, "dictionaries")
```

Start it with `python3 commands.py gi`. You will see some thousand dictionaries, most of them with a single entry. A radix tree would put these together. (`yield from` hands on everything which the inner call produces.)

When you press the `Tab` key in the shell, it answers the same question.

</details>

## Exercises

**Recall**

1. What is the end mark for?
2. On what does the time of `has` depend, and on what not?
3. In routing: which rule counts, if several fit?

**Apply**

4. **Medium: Completing.** `python3 judge.py complete`.
5. **Medium: Route.** `python3 judge.py route`.
6. How many stored words begin with a certain text? Change the trie so that it answers in O(length). (On LeetCode in similar form: 2416. Hard.)

**Troubleshoot**

7. After `add("team")`, `has("tea")` returns True, although it was never stored. What is wrong?
8. `find_words` returns some words twice. Why can this happen, and which line prevents it?
9. `WordBook.find("....")` crashes with an error, because it looks for a letter in the value of `"end"`. In our version it does not. Why do we store `{}` and skip `"end"`?

**Design**

10. A search field with 10 million possible words. Would you send a request to the server after each letter? What do you do in addition?
11. You have a million forbidden words, and a text of 10 pages. How do you find all forbidden words in it?
12. When would you use a sorted list instead of a trie for completing?

<details>
<summary>Solutions</summary>

1. It says that a word ends here, and not only that a way leads through here.
2. On the length of the word. Not on the number of stored words.
3. The longest one.
4. See [Completing](#completing).
5. See [The longest beginning](#the-longest-beginning).
6. Each node counts how many words pass through it:

   ```python title="count_begins.py"
   class CountingTrie:
       def __init__(self):
           self.root = {"count": 0}

       def add(self, word):
           node = self.root
           node["count"] += 1               # each word begins with the empty text
           for c in word:
               node = node.setdefault(c, {"count": 0})
               node["count"] += 1

       def how_many(self, start):
           node = self.root
           for c in start:
               if c not in node:
                   return 0
               node = node[c]
           return node["count"]

   t = CountingTrie()
   for word in ("tea", "team", "ten", "to"):
       t.add(word)
   print(t.how_many("te"), t.how_many("x"))
   ```

   ```text
   3 0
   ```

7. `has` only asks whether the way exists, and not whether there is an end mark.
8. A word can be read in several ways in the table. `child.pop("word")` removes it after the first time.
9. The dot goes through all children. `"end"` is no child, so it must be skipped. If its value were `True`, `fits(True, ...)` would fail with a `TypeError` where somebody forgets to skip it.
10. Wait until the person has not typed for about 200 ms, keep answers in the browser, and throw away late answers to old requests. On the server: the best ten for each beginning calculated in advance.
11. A trie of the forbidden words. From each place of the text, walk down. It is quicker with links that say where to go on after a mismatch, without going back in the text: the **Aho-Corasick** algorithm, which virus scanners and `grep -F` with many words use.
12. If the words seldom change. A sorted list with `bisect` needs much less memory and only a few lines.

</details>

## Break-fix scenario

Time limit: 10 minutes. A router of your own has the three rules from above: `""` → internet, `10` → office, `1011` → lab. `10110001` goes correctly to the lab, and `10010001` to the office. But `10100000` goes to the internet, although it begins with `10`.

```python title="broken.py"
def route(rules, address):
    root = {}
    for start, name in rules.items():
        node = root
        for bit in start:
            node = node.setdefault(bit, {})
        node["name"] = name

    node = root
    for bit in address:
        if bit not in node:
            break
        node = node[bit]
    return node.get("name", root.get("name"))
```

Test it with `python3 judge.py route broken/25.py`. Follow the address `10100000` through the trie. At which node does the walk end? Which rule did it pass on its way?

<details>
<summary>Solution</summary>

The walk goes through 1, 10 and 101. The last node exists only because the lab has the rule `1011`. It has no name of its own. The next bit is 0, there is no way on, and the walk ends here. No name, so the program takes the default route. But on its way, it had passed the office at `10`.

Remember the last name that you passed: `best = node.get("name", best)`.

The same mistake is made with every "longest fitting" search: **the end of the way is not the last match.**

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What do "tea" and "team" share in a trie?
+ The way t, e, a
- Only the letter t
- Nothing

? The words are "a", "ab", "abc". How many letter nodes does the trie have? Type the number.
= 3
! All of them lie on one way.

? On what does the time for finding a word depend?
- On the number of words
+ On the length of the word
- On both

? "te" was not stored, but "tea" was. What does `begins("te")` return?
+ True
- False

? The rules are `1` → A, `10` → B, `1000` → C. Where does `1001` go? Type the letter.
= B
! 1000 does not fit. The longest fitting one is 10.

? What does a dot in the pattern mean for the walk through the trie?
- Stop
+ Try all children
- Take the first child

? What is the main disadvantage of a trie?
- It is slow for long words
+ It needs much memory
- It can't store long words

? Why is a trie better than searching each word alone in the table of letters?
+ Common beginnings are walked only once, and dead ends are seen at once
- The table is sorted
- It uses less memory

? `node.setdefault("a", {})`: what does it return if "a" is there already?
+ The value that is stored for "a"
- A new empty dictionary
- None

? For exact words only, without any beginnings, what do you take?
- A trie
+ A set
- A heap
```

## Common mistakes

- **Forgetting the end mark**, or not asking for it.
- **Taking the end of the way as the longest match.**
- **Confusing the mark with a letter.** Use a name with several characters.
- **Not removing the mark** in the table when going back.
- **A trie where a set is enough.**

## In production

- **Routers and the Linux kernel** find routes in compressed tries. `ip route get 10.1.2.3` shows the result.
- **Web frameworks** store paths such as `/api/users/{id}` in a radix tree.
- **Search engines** build similar structures for terms, with common beginnings **and** common ends (Lucene calls it FST).
- **etcd, Kubernetes:** "all keys that begin with `/pods/default/`" is a prefix query, there with a B-tree.

## The same idea in other languages

- **[Go](/programming/go/06-maps/):** `type Node struct { next map[rune]*Node; end bool }`. For only small letters, `[26]*Node`, which is faster.
- **[Rust](/programming/rust/16-collections/):** `struct Node { next: HashMap<char, Node>, end: bool }`, with `entry(c).or_default()`.
- **Java, C++:** an array with 26 places per node, index `c - 'a'`.

## Oral questions

1. *What is a trie, and when is it better than a hash table?* Strong answer: way of letters, beginnings, longest match, patterns; memory as the price. ([Words as ways](#words-as-ways))
2. *Build one.* Strong answer: dictionaries, `setdefault`, end mark, common walk for word and beginning. ([In Python](#in-python-dictionaries-in-dictionaries))
3. *How does a completion with the best proposals work?* Strong answer: store the best k in each node, or a sorted list with binary search; update costs. ([Completing](#completing))
4. *How does a router find the right route?* Strong answer: bits, remember the last rule passed, default route at the top. ([The longest beginning](#the-longest-beginning))
5. *Search 10,000 words in a table of letters.* Strong answer: trie and table together, mark and unmark, cut off empty branches. ([Many words at once](#many-words-at-once-in-a-table-of-letters))

## Cheat sheet

| Task | Code |
| --- | --- |
| Add | `for c in word: node = node.setdefault(c, {})`, then `node["end"] = True` |
| Walk | `if c not in node: return None`, `node = node[c]` |
| Whole word | Way exists **and** end mark |
| Beginning | Way exists |
| Proposals | Best k in each node |
| Gap `.` | `any(fits(child, i + 1) ...)` |
| Longest match | Remember the last name passed |
| Shortest match | Stop at the first mark |
| Cost | O(length) per action, much memory |

## Primary sources

- [Linux kernel: `fib_trie`](https://docs.kernel.org/networking/fib_trie.html), the route table as a trie
- [Python: `dict.setdefault`](https://docs.python.org/3/library/stdtypes.html#dict.setdefault)
- [Aho and Corasick, "Efficient string matching" (1975)](https://dl.acm.org/doi/10.1145/360825.360855)

```next
You know trees in all their shapes: search trees, heaps, tries, B-trees. The third toolbox is full.
A new guest asks the way to the station. Lena draws the streets of the quarter: crossings, and lines between them. It looks almost like a tree. Then she draws one more street, and her finger goes round in a circle. "Now it is no longer a tree," says the guest from table 7. "Now it gets interesting."
/programming/dsa/26-graphs/ | Graphs, BFS and DFS
```
